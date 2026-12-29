"""Tests for data quality validation, quarantine routing & Gold publication gate."""
from __future__ import annotations

import pandas as pd

from pyspark.data_validation import validate_entity
from quality.publication_gate import evaluate_publication_gate
from security.data_masking import AccessDeniedError, authorize_access, mask_patients_dataframe


def test_validation_quarantines_invalid_financials_and_null_keys():
    df = pd.DataFrame([
        {"bill_id": "B1", "visit_id": "V1", "gross_amount": "100", "discount_amount": "10", "net_amount": "90", "_source_file": "b.csv", "_batch_id": "X"},
        {"bill_id": "", "visit_id": "V1", "gross_amount": "100", "discount_amount": "0", "net_amount": "100", "_source_file": "b.csv", "_batch_id": "X"},
        {"bill_id": "B3", "visit_id": "V1", "gross_amount": "-50", "discount_amount": "0", "net_amount": "-50", "_source_file": "b.csv", "_batch_id": "X"},
        {"bill_id": "B4", "visit_id": "V1", "gross_amount": "100", "discount_amount": "10", "net_amount": "50", "_source_file": "b.csv", "_batch_id": "X"},
    ])
    valid, q, _ = validate_entity("billing", df, "bill_id", "X", valid_visit_ids={"V1"}, financial_check=True)
    assert len(valid) == 1
    assert len(q) == 3


def test_publication_gate_blocks_on_critical_failure():
    gate = evaluate_publication_gate(
        [{"rule_id": "CRIT_01", "passed": False}],
        {"overall_reconciled": True},
        "B-TEST",
    )
    assert gate["publication_approved"] is False
    assert gate["gate_decision"] == "BLOCKED"


def test_pii_masking_and_rbac_denied():
    df = pd.DataFrame([{"patient_id": "P1", "full_name": "Aarav Sharma", "date_of_birth": "1985-04-12"}])
    masked = mask_patients_dataframe(df)
    assert "full_name" not in masked.columns
    assert "date_of_birth" not in masked.columns
    assert "full_name_masked" in masked.columns
    assert masked["birth_year"].iloc[0] == "1985"

    try:
        authorize_access("ANALYTICS", "raw", request_pii=True)
        assert False, "Expected AccessDeniedError"
    except AccessDeniedError:
        pass
