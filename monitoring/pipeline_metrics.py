"""Pipeline Metrics Aggregator."""
from __future__ import annotations

from typing import Any, Dict, List

from monitoring.run_metadata import read_pipeline_runs


def summarize_pipeline_metrics(stage_timings: List[Dict[str, Any]] | None = None) -> Dict[str, Any]:
    runs = read_pipeline_runs()
    succeeded = sum(1 for r in runs if r.get("status") == "SUCCEEDED")
    failed = sum(1 for r in runs if r.get("status") == "FAILED")
    return {
        "total_recorded_runs": len(runs),
        "succeeded_runs": succeeded,
        "failed_runs": failed,
        "success_rate_pct": round((succeeded / max(len(runs), 1)) * 100.0, 2),
        "latest_stage_timings": stage_timings or [],
    }
