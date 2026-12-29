"""Dataset-level & Batch-level Data Quality Scorecard Builder (Mission E)."""
from __future__ import annotations

from typing import Any, Dict, List

import pandas as pd


def build_quality_scorecard(
    batch_id: str,
    entity_metrics: Dict[str, Dict[str, Any]],
) -> pd.DataFrame:
    """Produce scorecard with exact required columns:
    dataset_name, batch_id, total_records, accepted_records, rejected_records,
    duplicate_records, late_arriving_records, quality_status
    """
    rows: List[Dict[str, Any]] = []
    for ds_name, m in entity_metrics.items():
        total = int(m.get("total_records", 0))
        accepted = int(m.get("accepted_records", 0))
        rejected = int(m.get("rejected_records", 0))
        dupes = int(m.get("duplicate_records", 0))
        late = int(m.get("warning_late_arriving", 0))
        unusual = int(m.get("warning_unusual_status", 0))
        opt_null = int(m.get("warning_optional_null", 0))
        accept_rate = round((accepted / max(total - dupes, 1)) * 100.0, 2)
        if rejected > 0:
            status = "PASS_WITH_QUARANTINE"
        elif late > 0 or unusual > 0 or opt_null > 0:
            status = "PASS_WITH_WARNINGS"
        else:
            status = "PASS"
        rows.append({
            "dataset_name": ds_name,
            "batch_id": batch_id,
            "total_records": total,
            "accepted_records": accepted,
            "rejected_records": rejected,
            "duplicate_records": dupes,
            "late_arriving_records": late,
            "unusual_status_warnings": unusual,
            "optional_null_warnings": opt_null,
            "acceptance_rate_pct": accept_rate,
            "quality_status": status,
        })
    return pd.DataFrame(rows)
