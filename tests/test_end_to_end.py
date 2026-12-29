"""End-to-End Integration Assertions verifying live CareBridge Lakehouse artifacts."""
from __future__ import annotations

import json
import sqlite3

from utils.config_loader import get_project_config, resolve_path


def test_end_to_end_outputs_exist_and_are_valid():
    cfg = get_project_config()
    evidence = resolve_path(cfg["paths"]["evidence"])
    summary_file = evidence / "master_pipeline_summary.json"
    assert summary_file.exists(), "Run scripts/run_all.py before running end-to-end tests."

    summary = json.loads(summary_file.read_text(encoding="utf-8"))
    assert summary["status"] == "SUCCEEDED"
    assert summary["stages"]["quality_gate"]["publication_approved"] is True
    assert summary["stages"]["post_gold_reconciliation"] is True
    assert summary["stages"]["sql_serving"]["gold_sql_parity_verified"] is True
    assert summary["stages"]["security"]["pii_removed_verified"] is True
    assert summary["stages"]["billing_corrections"]["no_double_counting_verified"] is True
    assert summary["stages"]["billing_corrections"]["delta_exact_match"] is True
    assert summary["stages"]["cdc_scd2"]["patients_invariant"]["valid_single_current_invariant"] is True
    assert summary["stages"]["cdc_scd2"]["clinics_invariant"]["valid_single_current_invariant"] is True

    # Verify target synthetic scale
    prof = json.loads((evidence / "data_profiling_report.json").read_text(encoding="utf-8"))
    row_map = {d["dataset"]: d["row_count"] for d in prof["datasets"]}
    assert row_map["appointments.csv"] >= 15000
    assert row_map["visits.csv"] >= 10000
    assert row_map["billing.csv"] >= 5000
    assert row_map["payments.csv"] >= 5000

    # Verify serving SQL DB contains zero raw PII in analytics view
    conn = sqlite3.connect(str(resolve_path(cfg["paths"]["serving_db"])))
    try:
        cols = [r[1] for r in conn.execute("PRAGMA table_info(vw_analytics_patients_safe)").fetchall()]
        assert "full_name" not in cols
        assert "date_of_birth" not in cols
        assert "full_name_masked" in cols
    finally:
        conn.close()
