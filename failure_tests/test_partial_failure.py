"""Scenario 5: Partial Pipeline Failure & Checkpoint Recovery Drill."""
from __future__ import annotations

import tempfile
from pathlib import Path
from typing import Any, Dict

from orchestration.recovery_manager import RecoveryManager


def run_partial_failure_drill() -> Dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmp:
        ckpt = Path(tmp) / "checkpoint.json"
        mgr = RecoveryManager(ckpt)
        batch_id = "BATCH-PARTIAL-DRILL"
        execution_log = []

        def run_attempt(fail_transform: bool):
            if not mgr.is_stage_succeeded(batch_id, "ingestion"):
                execution_log.append("ingestion")
                mgr.save_checkpoint(batch_id, "ingestion", "SUCCEEDED")
            if not mgr.is_stage_succeeded(batch_id, "silver_transform"):
                execution_log.append("silver_transform")
                if fail_transform:
                    mgr.save_checkpoint(batch_id, "silver_transform", "FAILED", {"error": "Injected Spark OOM"})
                    raise RuntimeError("Injected Spark OOM")
                mgr.save_checkpoint(batch_id, "silver_transform", "SUCCEEDED")
            if not mgr.is_stage_succeeded(batch_id, "gold_publish"):
                execution_log.append("gold_publish")
                mgr.save_checkpoint(batch_id, "gold_publish", "SUCCEEDED")

        # Attempt 1: ingestion succeeds, transform fails, gold MUST NOT run
        failed_caught = False
        try:
            run_attempt(fail_transform=True)
        except RuntimeError:
            failed_caught = True
        gold_blocked_on_fail = not mgr.is_stage_succeeded(batch_id, "gold_publish")

        # Attempt 2 (Resume from checkpoint): MUST skip ingestion, re-run transform & publish gold
        execution_log.clear()
        run_attempt(fail_transform=False)

        passed = (
            failed_caught
            and gold_blocked_on_fail
            and execution_log == ["silver_transform", "gold_publish"]
            and mgr.is_stage_succeeded(batch_id, "gold_publish")
        )
        return {
            "scenario": "5 - Partial Pipeline Failure",
            "attempt_1_failure_caught": failed_caught,
            "gold_blocked_before_recovery": gold_blocked_on_fail,
            "attempt_2_resumed_stages": list(execution_log),
            "ingestion_not_duplicated": "ingestion" not in execution_log,
            "gold_published_after_recovery": mgr.is_stage_succeeded(batch_id, "gold_publish"),
            "status": "PASSED" if passed else "FAILED",
        }


def test_partial_pipeline_failure() -> None:
    res = run_partial_failure_drill()
    assert res["status"] == "PASSED", res
