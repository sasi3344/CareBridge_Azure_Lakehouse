"""Tests for SCD Type 2 history, soft delete, duplicate & out-of-order protection."""
from __future__ import annotations

import pandas as pd

from cdc.cdc_processor import PATIENT_TRACKED_COLS
from cdc.scd_type2 import (
    apply_cdc_events_scd2,
    initialize_scd2_dimension,
    query_scd2_as_of,
    validate_single_current_row,
)


def test_scd2_full_lifecycle_and_point_in_time():
    base = pd.DataFrame([{
        "patient_id": "P1", "full_name": "Test User", "date_of_birth": "1990-01-01",
        "city": "Delhi", "registration_date": "2024-01-01", "source_system": "EHR",
        "updated_at": "2024-01-01 00:00:00",
    }])
    dim = initialize_scd2_dimension(base, "patient_id", PATIENT_TRACKED_COLS)
    events = [
        {"entity": "patients", "business_key": "P1", "operation": "UPDATE", "source_sequence": 10, "event_timestamp": "2025-05-01 00:00:00",
         "payload": {"patient_id": "P1", "full_name": "Test User", "date_of_birth": "1990-01-01", "city": "Mumbai", "registration_date": "2024-01-01", "source_system": "EHR"}},
        # Duplicate replay
        {"entity": "patients", "business_key": "P1", "operation": "UPDATE", "source_sequence": 10, "event_timestamp": "2025-05-01 00:00:00",
         "payload": {"patient_id": "P1", "full_name": "Test User", "date_of_birth": "1990-01-01", "city": "Mumbai", "registration_date": "2024-01-01", "source_system": "EHR"}},
        # Out-of-order older seq
        {"entity": "patients", "business_key": "P1", "operation": "UPDATE", "source_sequence": 5, "event_timestamp": "2025-03-01 00:00:00",
         "payload": {"patient_id": "P1", "full_name": "Test User", "date_of_birth": "1990-01-01", "city": "STALE", "registration_date": "2024-01-01", "source_system": "EHR"}},
        # Soft DELETE
        {"entity": "patients", "business_key": "P1", "operation": "DELETE", "source_sequence": 11, "event_timestamp": "2025-09-01 00:00:00",
         "payload": {"patient_id": "P1", "deletion_reason": "OPT_OUT"}},
    ]
    dim2, stats, _ = apply_cdc_events_scd2(dim, events, "patient_id", PATIENT_TRACKED_COLS)
    assert len(dim2) == 3
    assert stats["skipped_duplicate"] == 1
    assert stats["skipped_out_of_order"] == 1
    assert stats["deleted_soft"] == 1
    assert validate_single_current_row(dim2, "patient_id")["valid_single_current_invariant"]

    # Point-in-time checks
    assert query_scd2_as_of(dim2, "2025-02-01")["city"].iloc[0] == "Delhi"
    assert query_scd2_as_of(dim2, "2025-06-01")["city"].iloc[0] == "Mumbai"
    assert bool(query_scd2_as_of(dim2, "2025-10-01")["is_deleted"].iloc[0]) is True
