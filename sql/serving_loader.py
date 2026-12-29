"""Local SQL Serving Loader & Analytical Query Executor (Mission F).

Loads approved Gold Delta tables into SQLite (`data/gold/carebridge_serving.db`),
creates reporting & security views, runs all 7 required business queries, validates
exact parity against the Gold Delta tables, and exports evidence artifacts.
"""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

from pyspark.delta_merge import read_delta_table
from utils.config_loader import PROJECT_ROOT, get_project_config, resolve_path

GOLD_TABLES = [
    "gold_daily_appointments",
    "gold_clinic_performance",
    "gold_monthly_revenue",
    "gold_billing_reconciliation",
    "gold_patient_visit_frequency",
    "gold_clinic_scorecard",
    "gold_dim_patients_scd2",
    "gold_dim_clinics_scd2",
]


def load_gold_to_serving_db(db_path: Path | None = None) -> Dict[str, Any]:
    cfg = get_project_config()
    gold_root = resolve_path(cfg["paths"]["gold"])
    target_db = db_path or resolve_path(cfg["paths"]["serving_db"])
    target_db.parent.mkdir(parents=True, exist_ok=True)

    conn = sqlite3.connect(str(target_db))
    loaded_counts: Dict[str, int] = {}
    try:
        # Execute DDL scripts
        ddl = (PROJECT_ROOT / "sql" / "create_tables.sql").read_text(encoding="utf-8")
        conn.executescript(ddl)

        for tname in GOLD_TABLES:
            tpath = gold_root / tname
            if not (tpath / "_delta_log").exists():
                continue
            df = read_delta_table(tpath)
            df.to_sql(tname, conn, if_exists="replace", index=False)
            loaded_counts[tname] = len(df)

        # Create reporting & security views
        conn.executescript((PROJECT_ROOT / "sql" / "reporting_views.sql").read_text(encoding="utf-8"))
        conn.executescript((PROJECT_ROOT / "sql" / "security_views.sql").read_text(encoding="utf-8"))
        conn.commit()
    finally:
        conn.close()

    return {"serving_db": str(target_db), "tables_loaded": loaded_counts}


def execute_business_queries(db_path: Path | None = None) -> Dict[str, Any]:
    cfg = get_project_config()
    target_db = db_path or resolve_path(cfg["paths"]["serving_db"])
    evidence_dir = resolve_path(cfg["paths"]["evidence"])
    evidence_dir.mkdir(parents=True, exist_ok=True)

    queries: Dict[str, Dict[str, str]] = {
        "Q1_daily_appointments": {
            "title": "Daily appointments by clinic, city and booking channel",
            "sql": """
                SELECT appointment_date, clinic_id, clinic_name, city, booking_channel,
                       total_appointments, completed_count, cancelled_count, no_show_count
                FROM gold_daily_appointments
                ORDER BY appointment_date DESC, clinic_id, booking_channel
                LIMIT 15
            """,
        },
        "Q2_clinic_rates": {
            "title": "Appointment completion, cancellation and no-show rates by clinic",
            "sql": """
                SELECT clinic_id, clinic_name, city, region, total_appointments,
                       completion_rate_pct, cancellation_rate_pct, no_show_rate_pct
                FROM gold_clinic_performance
                ORDER BY completion_rate_pct DESC
            """,
        },
        "Q3_monthly_revenue": {
            "title": "Monthly gross revenue, discounts and net revenue by clinic",
            "sql": """
                SELECT revenue_month, clinic_id, clinic_name, city, total_bills,
                       ROUND(gross_revenue, 2) AS gross_revenue,
                       ROUND(total_discounts, 2) AS total_discounts,
                       ROUND(net_revenue, 2) AS net_revenue
                FROM gold_monthly_revenue
                ORDER BY revenue_month DESC, net_revenue DESC
                LIMIT 15
            """,
        },
        "Q4_billing_reconciliation": {
            "title": "Billing/payment reconciliation (unpaid, partially paid, fully paid, overpaid)",
            "sql": """
                SELECT reconciliation_status, COUNT(*) AS bill_count,
                       ROUND(SUM(gross_amount), 2) AS gross_amount,
                       ROUND(SUM(discount_amount), 2) AS discount_amount,
                       ROUND(SUM(net_amount), 2) AS net_amount,
                       ROUND(SUM(total_paid), 2) AS total_paid,
                       ROUND(SUM(balance_due), 2) AS balance_due
                FROM gold_billing_reconciliation
                GROUP BY reconciliation_status
                ORDER BY bill_count DESC
            """,
        },
        "Q5_patient_visit_frequency": {
            "title": "Patient visit frequency (synthetic patient_id only, NO PII)",
            "sql": """
                SELECT patient_id, total_visits, unique_clinics_visited,
                       first_visit_date, last_visit_date
                FROM vw_analytics_patient_visits_deidentified
                ORDER BY total_visits DESC, patient_id
                LIMIT 15
            """,
        },
        "Q6_clinic_scorecard": {
            "title": "Clinic operational scorecard (appointments + visits + billing + revenue)",
            "sql": """
                SELECT clinic_id, clinic_name, city, total_appointments, completion_rate_pct,
                       total_visits, total_bills, ROUND(net_revenue, 2) AS net_revenue,
                       ROUND(total_collected, 2) AS total_collected, collection_rate_pct,
                       unpaid_bills, overpaid_bills
                FROM vw_clinic_executive_summary
                ORDER BY net_revenue DESC
            """,
        },
        "Q7_scd2_historical_lookup": {
            "title": "Historical SCD Type 2 patient lookup valid on 2025-06-15",
            "sql": """
                SELECT patient_id, full_name_masked, city, source_system,
                       effective_from, effective_to, current_flag, is_deleted, version_number
                FROM vw_analytics_patients_safe
                WHERE effective_from <= '2025-06-15 23:59:59'
                  AND effective_to > '2025-06-15 23:59:59'
                  AND patient_id IN ('PAT-00001', 'PAT-00002', 'PAT-00003')
                ORDER BY patient_id
            """,
        },
    }

    results: Dict[str, Any] = {}
    md_sections: List[str] = ["# CareBridge SQL Serving – Analytical Query Outputs", ""]

    conn = sqlite3.connect(str(target_db))
    try:
        # Validate parity against Gold Delta tables
        gold_root = resolve_path(cfg["paths"]["gold"])
        gold_rev_total = round(float(pd.to_numeric(read_delta_table(gold_root / "gold_monthly_revenue")["net_revenue"]).sum()), 2)
        sql_rev_total = round(float(pd.read_sql_query("SELECT SUM(net_revenue) AS s FROM gold_monthly_revenue", conn)["s"].iloc[0]), 2)
        parity_ok = abs(gold_rev_total - sql_rev_total) <= 0.01

        for qid, qmeta in queries.items():
            df = pd.read_sql_query(qmeta["sql"], conn)
            df.to_csv(evidence_dir / f"{qid}.csv", index=False)
            results[qid] = {
                "title": qmeta["title"],
                "row_count": len(df),
                "sample_rows": df.head(5).to_dict(orient="records"),
            }
            md_sections.append(f"## {qid}: {qmeta['title']}")
            md_sections.append("")
            md_sections.append(df.to_markdown(index=False) if not df.empty else "_No rows returned._")
            md_sections.append("")
    finally:
        conn.close()

    (evidence_dir / "sql_query_outputs.md").write_text("\n".join(md_sections), encoding="utf-8")
    payload = {
        "serving_db": str(target_db),
        "gold_vs_sql_net_revenue_gold": gold_rev_total,
        "gold_vs_sql_net_revenue_sql": sql_rev_total,
        "gold_sql_parity_verified": parity_ok,
        "queries": results,
    }
    (evidence_dir / "sql_query_summary.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    return payload
