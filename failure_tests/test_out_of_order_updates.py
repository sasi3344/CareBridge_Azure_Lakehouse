"""Scenario 3: Out-of-Order CDC Updates Drill."""
from __future__ import annotations

from typing import Any, Dict

import pandas as pd

from cdc.cdc_processor import PATIENT_TRACKED_COLS
from cdc.scd_type2 import (
    apply_cdc_events_scd2,
    initialize_scd2_dimension,
    validate_single_current_row,
)


def run_out_of_order_drill() -> Dict[str, Any]:
    base = pd.DataFrame([
        {
            "patient_id": "PAT-90002",
            "full_name": "Synth Order",
            "date_of_birth": "1988-03-15",
            "city": "Delhi",
            "registration_date": "2024-02-01",
            "source_system": "EHR_CORE",
            "updated_at": "2024-02-01 08:00:00",
        }
    ])
    dim0 = initialize_scd2_dimension(base, "patient_id", PATIENT_TRACKED_COLS)
    # Newer seq=20 arrives FIRST, older seq=15 arrives AFTER
    newer = {
        "entity": "patients",
        "business_key": "PAT-90002",
        "operation": "UPDATE",
        "source_sequence": 20,
        "event_timestamp": "2025-09-01 12:00:00",
        "payload": {"patient_id": "PAT-90002", "full_name": "Synth Order", "date_of_birth": "1988-03-15", "city": "Hyderabad", "registration_date": "2024-02-01", "source_system": "EHR_CORE"},
    }
    older = {
        "entity": "patients",
        "business_key": "PAT-90002",
        "operation": "UPDATE",
        "source_sequence": 15,
        "event_timestamp": "2025-07-01 12:00:00",
        "payload": {"patient_id": "PAT-90002", "full_name": "Synth Order", "date_of_birth": "1988-03-15", "city": "STALE_MUMBAI", "registration_date": "2024-02-01", "source_system": "EHR_CORE"},
    }

    dim_after, stats, _ = apply_cdc_events_scd2(dim0, [newer, older], "patient_id", PATIENT_TRACKED_COLS)
    inv = validate_single_current_row(dim_after, "patient_id")
    curr_city = dim_after[dim_after["current_flag"] == True]["city"].iloc[0]

    passed = (
        curr_city == "Hyderabad"
        and stats["skipped_out_of_order"] == 1
        and len(dim_after) == 2
        and inv["valid_single_current_invariant"]
    )
    return {
        "scenario": "3 - Out-of-Order Updates",
        "events_order": "seq=20 (Hyderabad) arrived BEFORE seq=15 (STALE_MUMBAI)",
        "stale_updates_rejected": stats["skipped_out_of_order"],
        "final_current_city": curr_city,
        "total_versions": len(dim_after),
        "single_current_row_invariant": inv["valid_single_current_invariant"],
        "status": "PASSED" if passed else "FAILED",
    }


def test_out_of_order_updates() -> None:
    res = run_out_of_order_drill()
    assert res["status"] == "PASSED", res
