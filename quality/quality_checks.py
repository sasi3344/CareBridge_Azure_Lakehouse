"""Reusable Data Quality Checks Framework (Mission E)."""
from __future__ import annotations

from typing import Any, Dict, List

import pandas as pd


def check_silver_invariants(silver_tables: Dict[str, pd.DataFrame]) -> List[Dict[str, Any]]:
    """Verify zero critical violations remain in curated Silver tables."""
    checks: List[Dict[str, Any]] = []

    pk_map = {
        "clinics": "clinic_id",
        "patients": "patient_id",
        "appointments": "appointment_id",
        "visits": "visit_id",
        "billing": "bill_id",
        "payments": "payment_id",
    }
    for name, pk in pk_map.items():
        if name not in silver_tables:
            continue
        df = silver_tables[name]
        null_pks = int((df[pk].isna() | (df[pk].astype(str).str.strip() == "")).sum())
        dupe_pks = int(df.duplicated(subset=[pk]).sum())
        checks.append({
            "dataset": name,
            "rule_id": "CRIT_01_NULL_PK",
            "severity": "CRITICAL",
            "passed": null_pks == 0,
            "violations": null_pks,
        })
        checks.append({
            "dataset": name,
            "rule_id": "CRIT_02_DUPLICATE_PK",
            "severity": "CRITICAL",
            "passed": dupe_pks == 0,
            "violations": dupe_pks,
        })

    if "billing" in silver_tables:
        bdf = silver_tables["billing"]
        g = pd.to_numeric(bdf["gross_amount"], errors="coerce")
        d = pd.to_numeric(bdf["discount_amount"], errors="coerce")
        n = pd.to_numeric(bdf["net_amount"], errors="coerce")
        neg_or_bad = int(((g < 0) | (d < 0) | (n < 0) | ((g - d - n).abs() > 0.01)).sum())
        checks.append({
            "dataset": "billing",
            "rule_id": "CRIT_03_INVALID_FINANCIAL",
            "severity": "CRITICAL",
            "passed": neg_or_bad == 0,
            "violations": neg_or_bad,
        })

    if "payments" in silver_tables:
        pdf = silver_tables["payments"]
        amt = pd.to_numeric(pdf["payment_amount"], errors="coerce")
        neg_pay = int((amt < 0).sum())
        checks.append({
            "dataset": "payments",
            "rule_id": "CRIT_03_NEGATIVE_PAYMENT",
            "severity": "CRITICAL",
            "passed": neg_pay == 0,
            "violations": neg_pay,
        })

    return checks
