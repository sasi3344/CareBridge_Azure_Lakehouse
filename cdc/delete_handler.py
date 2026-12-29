"""Delete Handling Strategy for CareBridge CDC (Mission D).

Selected strategy: **Soft Delete** (with tombstone metadata).
Justification:
  - Preserves referential integrity for historical billing, visits, and payments.
  - Maintains complete healthcare audit trails (who/when/why deleted).
  - Supports regulatory right-to-be-forgotten masking in Gold while retaining
    financial ledger accuracy.
  - Prevents accidental permanent data loss from upstream CDC glitches.
"""
from __future__ import annotations

from typing import Any, Dict

DELETE_STRATEGY = "soft_delete"
DELETE_JUSTIFICATION = (
    "Soft delete marks `is_deleted=True`, records `deleted_at` and `deletion_reason`, "
    "and closes the active SCD Type 2 row (`current_flag=False`, `effective_to=event_timestamp`). "
    "Unlike hard deletes, it preserves historical billing/visit foreign keys and audit lineage."
)


def apply_soft_delete_attributes(record: Dict[str, Any], event_ts: str, reason: str = "CDC_DELETE") -> Dict[str, Any]:
    updated = dict(record)
    updated["is_deleted"] = True
    updated["deleted_at"] = event_ts
    updated["deletion_reason"] = reason
    if "active_flag" in updated:
        updated["active_flag"] = "N"
    return updated


def explain_delete_strategy() -> Dict[str, str]:
    return {
        "strategy": DELETE_STRATEGY,
        "alternatives_considered": "hard_delete, tombstone_table",
        "justification": DELETE_JUSTIFICATION,
    }
