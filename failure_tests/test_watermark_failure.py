"""Scenario 1: Watermark Failure & Recovery Drill.

Simulates:
  1. Initial batch commits watermark at T0.
  2. New source batch arrives, extraction starts, watermark is erroneously advanced
     or batch fails mid-flight.
  3. Recovery resets committed watermark back to T0, replays the failed batch,
     and verifies zero skipped records and zero duplicates.
"""
from __future__ import annotations

import shutil
import tempfile
from pathlib import Path
from typing import Any, Dict

import pandas as pd

from ingestion.incremental_ingestion import ingest_source
from ingestion.ingestion_logger import IngestionLogger
from ingestion.watermark_manager import WatermarkManager
from pyspark.deduplication import deduplicate_deterministic


def run_watermark_failure_drill() -> Dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        src_file = root / "billing_sim.csv"
        wm_store = root / "watermarks.json"
        audit_log = root / "audit.jsonl"

        # Initial batch (T0)
        batch1 = pd.DataFrame([
            {"bill_id": "BIL-100", "net_amount": "500.00", "updated_at": "2025-06-01 10:00:00"},
            {"bill_id": "BIL-101", "net_amount": "700.00", "updated_at": "2025-06-02 10:00:00"},
        ])
        batch1.to_csv(src_file, index=False)

        wm_mgr = WatermarkManager(wm_store)
        logger = IngestionLogger(audit_log)
        src_cfg = {
            "source_name": "billing_drill",
            "source_path": str(src_file),
            "source_format": "csv",
            "target_path": str(root / "raw" / "source=billing_drill"),
            "load_type": "incremental",
            "watermark_column": "updated_at",
            "source_system": "BILLING_ERP",
        }
        r1 = ingest_source(src_cfg, "DRILL-B1", "RUN-1", "2025-06-02", wm_mgr, logger, max_retries=1)
        t0_wm = wm_mgr.get_committed_watermark("billing_drill")

        # Batch 2 arrives with 2 NEW records (T1, T2)
        batch2 = pd.concat([
            batch1,
            pd.DataFrame([
                {"bill_id": "BIL-102", "net_amount": "900.00", "updated_at": "2025-06-03 10:00:00"},
                {"bill_id": "BIL-103", "net_amount": "1100.00", "updated_at": "2025-06-04 10:00:00"},
            ]),
        ], ignore_index=True)
        batch2.to_csv(src_file, index=False)

        # Inject post-extraction failure: watermark MUST remain held at T0
        r2_fail = ingest_source(src_cfg, "DRILL-B2-FAIL", "RUN-2", "2025-06-04", wm_mgr, logger, max_retries=1, simulate_failure=True)
        wm_after_fail = wm_mgr.get_committed_watermark("billing_drill")
        held_ok = (wm_after_fail == t0_wm)

        # Also simulate an erroneous manual watermark jump to T2 (skipping BIL-102 & BIL-103)
        wm_mgr.force_set_for_recovery("billing_drill", "2025-06-04 10:00:00", "SIMULATED_BAD_JUMP")
        r_skipped = ingest_source(src_cfg, "DRILL-B2-BAD", "RUN-3", "2025-06-04", wm_mgr, logger, max_retries=1)

        # RECOVERY: restore committed watermark to T0 & replay failed batch
        wm_mgr.force_set_for_recovery("billing_drill", t0_wm, "RESTORE_LAST_GOOD_COMMIT")
        r_recovered = ingest_source(src_cfg, "DRILL-B2-RECOVERED", "RUN-4", "2025-06-04", wm_mgr, logger, max_retries=1)

        # Validate combined recovered dataset has exact 4 unique bills
        df1 = pd.read_csv(Path(r1["raw_target_dir"]) / "billing_drill.csv", dtype=str)
        df_rec = pd.read_csv(Path(r_recovered["raw_target_dir"]) / "billing_drill.csv", dtype=str)
        combined, _ = deduplicate_deterministic(pd.concat([df1, df_rec], ignore_index=True), ["bill_id"], updated_col="updated_at")
        passed = (
            r2_fail["status"] == "FAILED"
            and held_ok
            and r_skipped["rows_written"] == 0
            and r_recovered["rows_written"] == 2
            and len(combined) == 4
            and int(combined.duplicated(subset=["bill_id"]).sum()) == 0
        )

    return {
        "scenario": "1 - Watermark Failure",
        "initial_watermark_t0": t0_wm,
        "failure_injected": "Simulated post-extraction crash + erroneous watermark jump to 2025-06-04 10:00:00",
        "watermark_held_on_failure": held_ok,
        "rows_written_during_bad_jump": r_skipped["rows_written"],
        "recovery_action": "Restored committed watermark to T0 and replayed failed batch",
        "rows_recovered": r_recovered["rows_written"],
        "final_unique_bills": len(combined),
        "duplicate_count": int(combined.duplicated(subset=["bill_id"]).sum()),
        "status": "PASSED" if passed else "FAILED",
    }


def test_watermark_failure() -> None:
    res = run_watermark_failure_drill()
    assert res["status"] == "PASSED", res
