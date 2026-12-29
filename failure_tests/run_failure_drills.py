"""Executes all 6 mandatory failure-injection & recovery drills and writes evidence."""
from __future__ import annotations

import json
from typing import Any, Dict, List

from failure_tests.test_duplicate_cdc import run_duplicate_cdc_drill
from failure_tests.test_financial_mismatch import run_financial_mismatch_drill
from failure_tests.test_out_of_order_updates import run_out_of_order_drill
from failure_tests.test_partial_failure import run_partial_failure_drill
from failure_tests.test_schema_drift import run_schema_drift_drill
from failure_tests.test_watermark_failure import run_watermark_failure_drill
from utils.config_loader import get_project_config, resolve_path


def run_all_failure_drills() -> Dict[str, Any]:
    evidence_dir = resolve_path(get_project_config()["paths"]["evidence"])
    evidence_dir.mkdir(parents=True, exist_ok=True)

    drills: List[Dict[str, Any]] = [
        run_watermark_failure_drill(),
        run_duplicate_cdc_drill(),
        run_out_of_order_drill(),
        run_schema_drift_drill(),
        run_partial_failure_drill(),
        run_financial_mismatch_drill(),
    ]
    passed_count = sum(1 for d in drills if d["status"] == "PASSED")
    summary = {
        "total_scenarios": len(drills),
        "passed": passed_count,
        "failed": len(drills) - passed_count,
        "all_passed": passed_count == len(drills),
        "scenarios": drills,
    }
    (evidence_dir / "failure_drills_results.json").write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


if __name__ == "__main__":
    res = run_all_failure_drills()
    print(f"Failure Drills: {res['passed']}/{res['total_scenarios']} PASSED")
    for s in res["scenarios"]:
        print(f"  - {s['scenario']}: {s['status']}")
