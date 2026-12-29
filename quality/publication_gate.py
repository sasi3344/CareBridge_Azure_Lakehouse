"""Gold Publication Gate (Mission E).

Blocks Gold table publication whenever:
  - Any Silver critical invariant fails (null PK, duplicate PK, invalid financials)
  - Source-to-target count or financial reconciliation fails
"""
from __future__ import annotations

from typing import Any, Dict, List


def evaluate_publication_gate(
    critical_checks: List[Dict[str, Any]],
    reconciliation_result: Dict[str, Any],
    batch_id: str,
) -> Dict[str, Any]:
    failed_checks = [c for c in critical_checks if not c.get("passed", False)]
    recon_ok = bool(reconciliation_result.get("overall_reconciled", False))

    approved = (len(failed_checks) == 0) and recon_ok
    reasons: List[str] = []
    if failed_checks:
        reasons.append(f"{len(failed_checks)} critical Silver DQ check(s) failed.")
    if not recon_ok:
        reasons.append("Source-to-target count or financial reconciliation mismatch detected.")

    return {
        "batch_id": batch_id,
        "gate_decision": "APPROVED" if approved else "BLOCKED",
        "publication_approved": approved,
        "failed_critical_checks": failed_checks,
        "reconciliation_passed": recon_ok,
        "reasons": reasons,
    }
