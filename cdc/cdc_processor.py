"""CDC Processor orchestrating patients & clinics SCD Type 2 dimensions (Mission D)."""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

from cdc.delete_handler import explain_delete_strategy
from cdc.scd_type2 import (
    apply_cdc_events_scd2,
    initialize_scd2_dimension,
    persist_scd2_delta,
    query_scd2_as_of,
    validate_single_current_row,
)
from pyspark.delta_merge import read_delta_table
from utils.config_loader import get_project_config, resolve_path


PATIENT_TRACKED_COLS = ["patient_id", "full_name", "date_of_birth", "city", "registration_date", "source_system"]
CLINIC_TRACKED_COLS = ["clinic_id", "clinic_name", "city", "region", "active_flag"]


def run_cdc_processing(cdc_events_override: List[Dict[str, Any]] | None = None) -> Dict[str, Any]:
    """Process `bronze_cdc_changes` into SCD Type 2 Silver/Gold dimension Delta tables."""
    cfg = get_project_config()
    bronze_root = resolve_path(cfg["paths"]["raw"]) / "delta"
    silver_root = resolve_path(cfg["paths"]["silver"])
    gold_root = resolve_path(cfg["paths"]["gold"])
    state_dir = resolve_path(cfg["paths"]["state"])
    state_dir.mkdir(parents=True, exist_ok=True)
    applied_file = state_dir / "cdc_applied_tokens.json"

    if cdc_events_override is not None:
        all_events = cdc_events_override
    else:
        cdc_df = read_delta_table(bronze_root / "bronze_cdc_changes")
        all_events = []
        for _, r in cdc_df.iterrows():
            payload = r["payload"]
            if isinstance(payload, str):
                try:
                    payload = json.loads(payload)
                except Exception:
                    payload = {}
            all_events.append({
                "entity": r["entity"],
                "business_key": r["business_key"],
                "operation": r["operation"],
                "source_sequence": int(r["source_sequence"]),
                "event_timestamp": r["event_timestamp"],
                "payload": payload,
            })

    # Load or initialize patients SCD2
    pat_scd_path = silver_root / "dim_patients_scd2"
    if (pat_scd_path / "_delta_log").exists() and applied_file.exists():
        pat_dim = read_delta_table(pat_scd_path)
        applied_tokens = set(json.loads(applied_file.read_text(encoding="utf-8")))
    else:
        pat_silver = read_delta_table(silver_root / "silver_patients")
        pat_dim = initialize_scd2_dimension(pat_silver, "patient_id", PATIENT_TRACKED_COLS, "updated_at")
        applied_tokens = set()

    # Load or initialize clinics SCD2
    cln_scd_path = silver_root / "dim_clinics_scd2"
    if (cln_scd_path / "_delta_log").exists() and applied_file.exists():
        cln_dim = read_delta_table(cln_scd_path)
    else:
        cln_silver = read_delta_table(silver_root / "silver_clinics")
        cln_dim = initialize_scd2_dimension(cln_silver, "clinic_id", CLINIC_TRACKED_COLS)

    pat_events = [e for e in all_events if str(e["entity"]).lower() == "patients"]
    cln_events = [e for e in all_events if str(e["entity"]).lower() == "clinics"]

    pat_dim, pat_stats, applied_tokens = apply_cdc_events_scd2(
        pat_dim, pat_events, "patient_id", PATIENT_TRACKED_COLS, applied_tokens
    )
    cln_dim, cln_stats, applied_tokens = apply_cdc_events_scd2(
        cln_dim, cln_events, "clinic_id", CLINIC_TRACKED_COLS, applied_tokens
    )

    # Persist Silver SCD2 (contains PII — restricted to TRANSFORMATION role!)
    persist_scd2_delta(pat_dim, pat_scd_path)
    persist_scd2_delta(cln_dim, cln_scd_path)
    applied_file.write_text(json.dumps(sorted(applied_tokens), indent=2), encoding="utf-8")

    # Persist Gold analytics-safe SCD2 (PII masked/excluded!)
    from security.data_masking import mask_patients_dataframe
    gold_pat_dim = mask_patients_dataframe(pat_dim)
    persist_scd2_delta(gold_pat_dim, gold_root / "gold_dim_patients_scd2")
    persist_scd2_delta(cln_dim, gold_root / "gold_dim_clinics_scd2")

    # Capture rich history sample for PAT-00001
    sample_hist = pat_dim[pat_dim["patient_id"] == "PAT-00001"].sort_values("version_number").to_dict(orient="records")
    as_of_june = query_scd2_as_of(pat_dim, "2025-06-15")
    pat_00001_june = as_of_june[as_of_june["patient_id"] == "PAT-00001"][["patient_id", "city", "effective_from", "effective_to", "version_number"]].to_dict(orient="records")

    return {
        "delete_strategy": explain_delete_strategy(),
        "patients_cdc_stats": pat_stats,
        "clinics_cdc_stats": cln_stats,
        "patients_invariant": validate_single_current_row(pat_dim, "patient_id"),
        "clinics_invariant": validate_single_current_row(cln_dim, "clinic_id"),
        "pat_00001_history": sample_hist,
        "pat_00001_as_of_2025_06_15": pat_00001_june,
    }
