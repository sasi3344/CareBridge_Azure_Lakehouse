"""Scenario 2: Duplicate CDC Delivery Drill."""
from __future__ import annotations

from typing import Any, Dict

import pandas as pd

from cdc.cdc_processor import PATIENT_TRACKED_COLS
from cdc.scd_type2 import (
    apply_cdc_events_scd2,
    initialize_scd2_dimension,
    validate_single_current_row,
)


def run_duplicate_cdc_drill() -> Dict[str, Any]:
    base = pd.DataFrame([
        {
            "patient_id": "PAT-90001",
            "full_name": "Synth Test",
            "date_of_birth": "1990-05-10",
            "city": "Pune",
            "registration_date": "2024-01-01",
            "source_system": "EHR_CORE",
            "updated_at": "2024-01-01 09:00:00",
        }
    ])
    dim0 = initialize_scd2_dimension(base, "patient_id", PATIENT_TRACKED_COLS)
    update_ev = {
        "entity": "patients",
        "business_key": "PAT-90001",
        "operation": "UPDATE",
        "source_sequence": 10,
        "event_timestamp": "2025-07-01 10:00:00",
        "payload": {
            "patient_id": "PAT-90001",
            "full_name": "Synth Test",
            "date_of_birth": "1990-05-10",
            "city": "Bengaluru",
            "registration_date": "2024-01-01",
            "source_system": "EHR_CORE",
        },
    }

    # Apply event ONCE
    dim1, stats1, applied = apply_cdc_events_scd2(dim0, [update_ev], "patient_id", PATIENT_TRACKED_COLS)
    # Replay the EXACT SAME event TWICE more
    dim2, stats2, applied = apply_cdc_events_scd2(dim1, [update_ev, update_ev], "patient_id", PATIENT_TRACKED_COLS, applied)
    inv = validate_single_current_row(dim2, "patient_id")
    curr_city = dim2[dim2["current_flag"] == True]["city"].iloc[0]

    passed = (
        len(dim1) == 2
        and len(dim2) == 2
        and stats2["skipped_duplicate"] == 2
        and inv["valid_single_current_invariant"]
        and curr_city == "Bengaluru"
    )
    return {
        "scenario": "2 - Duplicate CDC Delivery",
        "rows_after_first_delivery": len(dim1),
        "rows_after_duplicate_replay": len(dim2),
        "duplicates_skipped_on_replay": stats2["skipped_duplicate"],
        "single_current_row_invariant": inv["valid_single_current_invariant"],
        "final_city": curr_city,
        "status": "PASSED" if passed else "FAILED",
    }


def test_duplicate_cdc_delivery() -> None:
    res = run_duplicate_cdc_drill()
    assert res["status"] == "PASSED", res
