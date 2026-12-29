"""Source-to-Target Count & Financial Reconciliation Engine (Mission E)."""
from __future__ import annotations

from typing import Any, Dict, List

import pandas as pd


def reconcile_counts_and_financials(
    entity_metrics: Dict[str, Dict[str, Any]],
    silver_tables: Dict[str, pd.DataFrame],
    gold_tables: Dict[str, pd.DataFrame] | None = None,
    financial_tolerance: float = 0.01,
) -> Dict[str, Any]:
    """Compare raw source counts vs (accepted + rejected + duplicates) and financial totals."""
    count_rows: List[Dict[str, Any]] = []
    all_balanced = True

    for name, m in entity_metrics.items():
        total = int(m["total_records"])
        accepted = int(m["accepted_records"])
        rejected = int(m["rejected_records"])
        dupes = int(m["duplicate_records"])
        accounted = accepted + rejected + dupes
        diff = total - accounted
        balanced = (diff == 0)
        if not balanced:
            all_balanced = False
        silver_row_count = len(silver_tables[name]) if name in silver_tables else 0
        count_rows.append({
            "dataset_name": name,
            "source_total_records": total,
            "deduped_duplicates": dupes,
            "silver_accepted": accepted,
            "quarantined_rejected": rejected,
            "accounted_total": accounted,
            "count_variance": diff,
            "silver_table_rows": silver_row_count,
            "balanced": balanced,
        })

    financial_checks: List[Dict[str, Any]] = []
    if "billing" in silver_tables:
        sb = silver_tables["billing"]
        s_gross = round(float(pd.to_numeric(sb["gross_amount"], errors="coerce").sum()), 2)
        s_disc = round(float(pd.to_numeric(sb["discount_amount"], errors="coerce").sum()), 2)
        s_net = round(float(pd.to_numeric(sb["net_amount"], errors="coerce").sum()), 2)
        net_match = abs((s_gross - s_disc) - s_net) <= financial_tolerance
        if not net_match:
            all_balanced = False
        entry = {
            "metric": "silver_billing_totals",
            "gross_amount": s_gross,
            "discount_amount": s_disc,
            "net_amount": s_net,
            "expected_net": round(s_gross - s_disc, 2),
            "variance": round(s_net - (s_gross - s_disc), 2),
            "matched": net_match,
        }
        financial_checks.append(entry)

        if gold_tables and "gold_monthly_revenue" in gold_tables:
            gm = gold_tables["gold_monthly_revenue"]
            g_net = round(float(pd.to_numeric(gm["net_revenue"], errors="coerce").sum()), 2)
            diff = round(s_net - g_net, 2)
            matched = abs(diff) <= financial_tolerance
            if not matched:
                all_balanced = False
            financial_checks.append({
                "metric": "silver_vs_gold_net_revenue",
                "silver_net_revenue": s_net,
                "gold_net_revenue": g_net,
                "variance": diff,
                "matched": matched,
            })

    return {
        "overall_reconciled": all_balanced,
        "count_reconciliation": count_rows,
        "financial_reconciliation": financial_checks,
    }
