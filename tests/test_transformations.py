"""Tests for standardization and deterministic deduplication."""
from __future__ import annotations

import pandas as pd

from pyspark.deduplication import deduplicate_deterministic
from pyspark.standardization import parse_mixed_timestamp, standardize_clinic_id, standardize_status


def test_standardize_status_and_clinic_aliases():
    s, unusual = standardize_status(pd.Series(["COMP", "done", "CANCELED", "NS", "BOGUS_X"]), "appointment_status")
    assert list(s) == ["COMPLETED", "COMPLETED", "CANCELLED", "NO_SHOW", "UNKNOWN"]
    assert unusual == 1

    c, mapped = standardize_clinic_id(pd.Series(["CLN01", "C001", "CLN-005"]))
    assert list(c) == ["CLN-001", "CLN-001", "CLN-005"]
    assert mapped == 2


def test_mixed_timestamp_parsing():
    ts, bad = parse_mixed_timestamp(pd.Series([
        "2025-06-01 10:30:00",
        "2025-06-02T14:15:00Z",
        "03/06/2025 09:00",
        "2025-13-45 99:99:00",
    ]))
    assert ts.iloc[0] == "2025-06-01 10:30:00"
    assert ts.iloc[1] == "2025-06-02 14:15:00"
    assert ts.iloc[3] is None
    assert bad == 1


def test_deterministic_deduplication_prefers_latest():
    df = pd.DataFrame([
        {"appointment_id": "A1", "status": "SCHEDULED", "updated_at": "2025-01-01 10:00:00"},
        {"appointment_id": "A1", "status": "COMPLETED", "updated_at": "2025-01-02 10:00:00"},
        {"appointment_id": "A2", "status": "CANCELLED", "updated_at": "2025-01-01 12:00:00"},
    ])
    out, dupes = deduplicate_deterministic(df, ["appointment_id"], updated_col="updated_at")
    assert dupes == 1
    assert len(out) == 2
    assert out[out["appointment_id"] == "A1"]["status"].iloc[0] == "COMPLETED"
