"""Scenario 6: Financial Mismatch & Late Billing Correction Drill."""
from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any, Dict

import pandas as pd

from pyspark.delta_merge import merge_delta_table, read_delta_table, write_delta_table


def run_financial_mismatch_drill() -> Dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        bil_tbl = root / "silver_billing"

        # Initial bill: gross=1000, discount=100, net=900
        initial_bill = pd.DataFrame([
            {"bill_id": "BIL-DRILL-1", "gross_amount": 1000.0, "discount_amount": 100.0, "net_amount": 900.0, "bill_status": "ISSUED", "updated_at": "2025-06-01 10:00:00"}
        ])
        payment_amount = 900.0  # Customer initially paid in full (900.0)
        write_delta_table(initial_bill, bil_tbl, mode="overwrite")

        # Corrected bill arrives: gross reduced to 750, discount 100, net=650 -> customer is now OVERPAID by 250!
        correction = pd.DataFrame([
            {"bill_id": "BIL-DRILL-1", "gross_amount": 750.0, "discount_amount": 100.0, "net_amount": 650.0, "bill_status": "CORRECTED", "updated_at": "2025-06-15 10:00:00"}
        ])
        before_net = float(read_delta_table(bil_tbl)["net_amount"].sum())
        merge_delta_table(correction, bil_tbl, ["bill_id"])
        after_df = read_delta_table(bil_tbl)
        after_net = float(after_df["net_amount"].sum())

        balance_due = round(after_net - payment_amount, 2)
        recon_status = "OVERPAID" if payment_amount > after_net + 0.01 else ("FULLY_PAID" if abs(balance_due) <= 0.01 else "PARTIALLY_PAID")
        delta = round(after_net - before_net, 2)

        passed = (
            len(after_df) == 1
            and after_net == 650.0
            and delta == -250.0
            and balance_due == -250.0
            and recon_status == "OVERPAID"
        )
        return {
            "scenario": "6 - Financial Mismatch",
            "bill_id": "BIL-DRILL-1",
            "initial_net_amount": before_net,
            "payment_received": payment_amount,
            "corrected_net_amount": after_net,
            "revenue_delta": delta,
            "final_balance_due": balance_due,
            "reconciliation_status_after_correction": recon_status,
            "row_count_after_merge": len(after_df),
            "no_double_counting": len(after_df) == 1,
            "status": "PASSED" if passed else "FAILED",
        }


def test_financial_mismatch() -> None:
    res = run_financial_mismatch_drill()
    assert res["status"] == "PASSED", res
