"""Tests for count and financial reconciliation."""
from __future__ import annotations

import pandas as pd

from quality.reconciliation import reconcile_counts_and_financials


def test_reconciliation_balanced_and_imbalanced():
    metrics = {"billing": {"total_records": 10, "accepted_records": 7, "rejected_records": 2, "duplicate_records": 1}}
    silver = {"billing": pd.DataFrame([{"gross_amount": 100.0, "discount_amount": 10.0, "net_amount": 90.0}] * 7)}
    gold = {"gold_monthly_revenue": pd.DataFrame([{"net_revenue": 630.0}])}
    ok = reconcile_counts_and_financials(metrics, silver, gold)
    assert ok["overall_reconciled"] is True

    bad_gold = {"gold_monthly_revenue": pd.DataFrame([{"net_revenue": 500.0}])}
    bad = reconcile_counts_and_financials(metrics, silver, bad_gold)
    assert bad["overall_reconciled"] is False
