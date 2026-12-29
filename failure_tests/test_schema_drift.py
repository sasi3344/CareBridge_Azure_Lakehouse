"""Scenario 4: Schema Drift Detection, Compatibility & Quarantine Drill."""
from __future__ import annotations

import json
import tempfile
from pathlib import Path
from typing import Any, Dict

import pandas as pd

from utils.config_loader import get_project_config, get_source_metadata, resolve_path


def detect_and_handle_schema_drift(
    incoming_df: pd.DataFrame,
    expected_columns: list[str],
    rename_map: dict[str, str],
    quarantine_dir: Path,
) -> Dict[str, Any]:
    raw_cols = list(incoming_df.columns)
    missing = [c for c in expected_columns if c not in raw_cols]
    unexpected = [c for c in raw_cols if c not in expected_columns]

    # Detect type drift on appointment_status (expected string labels, got integers)
    type_drift_detected = False
    if "appointment_status" in incoming_df.columns:
        non_null = incoming_df["appointment_status"].dropna().astype(str)
        if not non_null.empty and non_null.str.isdigit().all():
            type_drift_detected = True

    drift_detected = bool(missing or unexpected or type_drift_detected)

    # Preserve raw source verbatim to quarantine before compatibility remediation
    quarantine_dir.mkdir(parents=True, exist_ok=True)
    preserved_path = quarantine_dir / "raw_schema_drift_payload.csv"
    incoming_df.to_csv(preserved_path, index=False)

    # Apply documented compatibility mapping
    remediated = incoming_df.rename(columns=rename_map).copy()
    if type_drift_detected:
        code_map = {"1": "COMPLETED", "2": "CANCELLED", "3": "NO_SHOW", "0": "SCHEDULED"}
        remediated["appointment_status"] = remediated["appointment_status"].astype(str).map(code_map).fillna("UNKNOWN")

    extra_cols_captured = [c for c in remediated.columns if c not in expected_columns]
    # Keep extra columns in metadata JSON bag instead of silently dropping data
    if extra_cols_captured:
        remediated["_extra_attributes_json"] = remediated[extra_cols_captured].apply(
            lambda r: json.dumps(r.to_dict()), axis=1
        )
        remediated = remediated.drop(columns=extra_cols_captured)

    aligned_ok = all(c in remediated.columns for c in expected_columns)
    return {
        "drift_detected": drift_detected,
        "missing_columns": missing,
        "unexpected_columns": unexpected,
        "type_drift_detected": type_drift_detected,
        "raw_preserved_at": str(preserved_path),
        "remediated_columns": list(remediated.columns),
        "extra_columns_preserved_in_json": extra_cols_captured,
        "aligned_to_contract": aligned_ok,
        "rows_preserved": len(remediated),
    }


def run_schema_drift_drill() -> Dict[str, Any]:
    cfg = get_project_config()
    drift_file = resolve_path(cfg["paths"]["synthetic"]) / "appointments_schema_drift.csv"
    if not drift_file.exists():
        from ingestion.generate_data import generate_all_datasets
        generate_all_datasets()

    df = pd.read_csv(drift_file)
    meta = get_source_metadata()
    expected = next(s["expected_columns"] for s in meta["sources"] if s["source_name"] == "appointments")

    with tempfile.TemporaryDirectory() as tmp:
        res = detect_and_handle_schema_drift(
            incoming_df=df,
            expected_columns=expected,
            rename_map={"appt_id": "appointment_id"},
            quarantine_dir=Path(tmp),
        )

    passed = (
        res["drift_detected"]
        and "appointment_id" in res["missing_columns"]
        and "appt_id" in res["unexpected_columns"]
        and "triage_priority" in res["unexpected_columns"]
        and res["type_drift_detected"]
        and res["aligned_to_contract"]
        and res["rows_preserved"] == len(df)
    )
    return {
        "scenario": "4 - Schema Drift",
        **res,
        "status": "PASSED" if passed else "FAILED",
    }


def test_schema_drift() -> None:
    res = run_schema_drift_drill()
    assert res["status"] == "PASSED", res
