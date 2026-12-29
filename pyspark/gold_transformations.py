"""Gold Layer Curated Analytical Delta Tables.

Builds business-ready, PII-free Gold Delta tables from validated Silver + SCD2 tables:
  - gold_daily_appointments
  - gold_clinic_performance
  - gold_monthly_revenue
  - gold_billing_reconciliation
  - gold_patient_visit_frequency (synthetic patient_id ONLY — NO full_name / DOB!)
  - gold_clinic_scorecard
  - gold_dim_patients_scd2 (masked analytics view metadata excluded/masked)
  - gold_dim_clinics_scd2
"""
from __future__ import annotations

from datetime import datetime
from typing import Any, Dict

import numpy as np
import pandas as pd

from pyspark.delta_merge import read_delta_table, write_delta_table
from utils.config_loader import get_project_config, resolve_path


def build_gold_tables(batch_id: str, publication_approved: bool = True) -> Dict[str, Any]:
    """Compute and publish Gold Delta tables ONLY if publication gate approves."""
    if not publication_approved:
        return {
            "layer": "gold",
            "batch_id": batch_id,
            "published": False,
            "reason": "Blocked by Data Quality / Reconciliation Publication Gate.",
            "tables": {},
        }

    cfg = get_project_config()
    silver_root = resolve_path(cfg["paths"]["silver"])
    gold_root = resolve_path(cfg["paths"]["gold"])
    gold_root.mkdir(parents=True, exist_ok=True)

    clinics = read_delta_table(silver_root / "silver_clinics")
    appts = read_delta_table(silver_root / "silver_appointments")
    visits = read_delta_table(silver_root / "silver_visits")
    billing = read_delta_table(silver_root / "silver_billing")
    payments = read_delta_table(silver_root / "silver_payments")

    # Convert numeric columns cleanly
    for c in ("gross_amount", "discount_amount", "net_amount"):
        billing[c] = pd.to_numeric(billing[c], errors="coerce").fillna(0.0)
    payments["payment_amount"] = pd.to_numeric(payments["payment_amount"], errors="coerce").fillna(0.0)

    # Enrich appointments with clinic city & region
    appts_cln = appts.merge(clinics[["clinic_id", "clinic_name", "city", "region"]], on="clinic_id", how="left")
    appts_cln["appointment_date"] = appts_cln["appointment_datetime"].astype(str).str[:10]
    appts_cln["booking_channel_clean"] = appts_cln["booking_channel"].fillna("UNSPECIFIED")

    # 1. gold_daily_appointments
    gold_daily = (
        appts_cln.groupby(["appointment_date", "clinic_id", "clinic_name", "city", "booking_channel_clean"], as_index=False)
        .agg(
            total_appointments=("appointment_id", "count"),
            completed_count=("appointment_status", lambda s: int((s == "COMPLETED").sum())),
            cancelled_count=("appointment_status", lambda s: int((s == "CANCELLED").sum())),
            no_show_count=("appointment_status", lambda s: int((s == "NO_SHOW").sum())),
            scheduled_count=("appointment_status", lambda s: int((s == "SCHEDULED").sum())),
        )
        .rename(columns={"booking_channel_clean": "booking_channel"})
    )
    gold_daily["_published_batch_id"] = batch_id

    # 2. gold_clinic_performance
    gold_perf = (
        appts_cln.groupby(["clinic_id", "clinic_name", "city", "region"], as_index=False)
        .agg(
            total_appointments=("appointment_id", "count"),
            completed_appointments=("appointment_status", lambda s: int((s == "COMPLETED").sum())),
            cancelled_appointments=("appointment_status", lambda s: int((s == "CANCELLED").sum())),
            no_show_appointments=("appointment_status", lambda s: int((s == "NO_SHOW").sum())),
        )
    )
    denom = gold_perf["total_appointments"].replace(0, np.nan)
    gold_perf["completion_rate_pct"] = (gold_perf["completed_appointments"] / denom * 100.0).round(2).fillna(0.0)
    gold_perf["cancellation_rate_pct"] = (gold_perf["cancelled_appointments"] / denom * 100.0).round(2).fillna(0.0)
    gold_perf["no_show_rate_pct"] = (gold_perf["no_show_appointments"] / denom * 100.0).round(2).fillna(0.0)
    gold_perf["_published_batch_id"] = batch_id

    # 3. gold_monthly_revenue (billing joined to visits -> clinics)
    bil_vst = billing.merge(visits[["visit_id", "clinic_id", "patient_id"]], on="visit_id", how="left")
    bil_cln = bil_vst.merge(clinics[["clinic_id", "clinic_name", "city", "region"]], on="clinic_id", how="left")
    bil_cln["revenue_month"] = bil_cln["bill_date"].astype(str).str[:7]
    gold_rev = (
        bil_cln.groupby(["revenue_month", "clinic_id", "clinic_name", "city"], as_index=False)
        .agg(
            total_bills=("bill_id", "count"),
            gross_revenue=("gross_amount", "sum"),
            total_discounts=("discount_amount", "sum"),
            net_revenue=("net_amount", "sum"),
        )
    )
    for c in ("gross_revenue", "total_discounts", "net_revenue"):
        gold_rev[c] = gold_rev[c].round(2)
    gold_rev["_published_batch_id"] = batch_id

    # 4. gold_billing_reconciliation (only successful payments count as paid)
    succ_pay = payments[payments["payment_status"] == "SUCCESS"].copy()
    pay_agg = (
        succ_pay.groupby("bill_id", as_index=False)
        .agg(total_paid=("payment_amount", "sum"), payment_count=("payment_id", "count"))
    )
    recon = billing[["bill_id", "visit_id", "bill_date", "gross_amount", "discount_amount", "net_amount", "bill_status", "updated_at"]].merge(
        visits[["visit_id", "clinic_id", "patient_id"]], on="visit_id", how="left"
    ).merge(pay_agg, on="bill_id", how="left")
    recon["total_paid"] = recon["total_paid"].fillna(0.0).round(2)
    recon["payment_count"] = recon["payment_count"].fillna(0).astype(int)
    recon["balance_due"] = (recon["net_amount"] - recon["total_paid"]).round(2)

    def _classify_pay(row) -> str:
        paid = float(row["total_paid"])
        net = float(row["net_amount"])
        if paid <= 0.0:
            return "UNPAID"
        if paid < net - 0.01:
            return "PARTIALLY_PAID"
        if abs(paid - net) <= 0.01:
            return "FULLY_PAID"
        return "OVERPAID"

    recon["reconciliation_status"] = recon.apply(_classify_pay, axis=1)
    recon["_published_batch_id"] = batch_id

    # 5. gold_patient_visit_frequency (NO PII: synthetic patient_id ONLY)
    gold_pv = (
        visits.groupby("patient_id", as_index=False)
        .agg(
            total_visits=("visit_id", "count"),
            unique_clinics_visited=("clinic_id", "nunique"),
            first_visit_date=("visit_datetime", lambda s: str(s.min())[:10]),
            last_visit_date=("visit_datetime", lambda s: str(s.max())[:10]),
        )
    )
    gold_pv["_published_batch_id"] = batch_id

    # 6. gold_clinic_scorecard
    vst_agg = visits.groupby("clinic_id", as_index=False).agg(
        total_visits=("visit_id", "count"),
        completed_visits=("visit_status", lambda s: int((s == "COMPLETED").sum())),
    )
    bil_agg = bil_cln.groupby("clinic_id", as_index=False).agg(
        total_bills=("bill_id", "count"),
        gross_revenue=("gross_amount", "sum"),
        total_discounts=("discount_amount", "sum"),
        net_revenue=("net_amount", "sum"),
    )
    pay_cln = recon.groupby("clinic_id", as_index=False).agg(
        total_collected=("total_paid", "sum"),
        unpaid_bills=("reconciliation_status", lambda s: int((s == "UNPAID").sum())),
        overpaid_bills=("reconciliation_status", lambda s: int((s == "OVERPAID").sum())),
    )
    scorecard = (
        gold_perf.merge(vst_agg, on="clinic_id", how="left")
        .merge(bil_agg, on="clinic_id", how="left")
        .merge(pay_cln, on="clinic_id", how="left")
    )
    for c in ("total_visits", "completed_visits", "total_bills", "unpaid_bills", "overpaid_bills"):
        scorecard[c] = scorecard[c].fillna(0).astype(int)
    for c in ("gross_revenue", "total_discounts", "net_revenue", "total_collected"):
        scorecard[c] = scorecard[c].fillna(0.0).round(2)
    scorecard["collection_rate_pct"] = (
        scorecard["total_collected"] / scorecard["net_revenue"].replace(0, np.nan) * 100.0
    ).round(2).fillna(0.0)
    scorecard["_published_batch_id"] = batch_id

    # Persist all Gold Delta tables
    table_map = {
        "gold_daily_appointments": gold_daily,
        "gold_clinic_performance": gold_perf,
        "gold_monthly_revenue": gold_rev,
        "gold_billing_reconciliation": recon,
        "gold_patient_visit_frequency": gold_pv,
        "gold_clinic_scorecard": scorecard,
    }
    meta: Dict[str, Any] = {}
    for tname, df in table_map.items():
        res = write_delta_table(df, gold_root / tname, mode="overwrite", enable_cdf=cfg["delta"]["enable_cdf"])
        meta[tname] = res

    return {
        "layer": "gold",
        "batch_id": batch_id,
        "published": True,
        "published_at": datetime.utcnow().isoformat() + "Z",
        "tables": meta,
    }
