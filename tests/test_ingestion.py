"""Tests for synthetic data generation, metadata-driven full/incremental load & watermarks."""
from __future__ import annotations

import pandas as pd

from ingestion.incremental_ingestion import ingest_source
from ingestion.ingestion_logger import IngestionLogger
from ingestion.watermark_manager import WatermarkManager


def test_full_and_incremental_ingestion(tmp_path):
    src_file = tmp_path / "appts.csv"
    df1 = pd.DataFrame([
        {"appointment_id": "A1", "updated_at": "2025-05-01 10:00:00"},
        {"appointment_id": "A2", "updated_at": "2025-05-02 10:00:00"},
    ])
    df1.to_csv(src_file, index=False)

    wm = WatermarkManager(tmp_path / "wm.json")
    lg = IngestionLogger(tmp_path / "audit.jsonl")
    cfg = {
        "source_name": "appts_test",
        "source_path": str(src_file),
        "source_format": "csv",
        "target_path": str(tmp_path / "raw" / "source=appts_test"),
        "load_type": "incremental",
        "watermark_column": "updated_at",
    }

    r1 = ingest_source(cfg, "B1", "R1", "2025-05-02", wm, lg)
    assert r1["status"] == "SUCCEEDED"
    assert r1["rows_written"] == 2
    assert wm.get_committed_watermark("appts_test") == "2025-05-02 10:00:00"

    # Incremental run with 1 new row
    df2 = pd.concat([df1, pd.DataFrame([{"appointment_id": "A3", "updated_at": "2025-05-03 10:00:00"}])], ignore_index=True)
    df2.to_csv(src_file, index=False)
    r2 = ingest_source(cfg, "B2", "R2", "2025-05-03", wm, lg)
    assert r2["rows_written"] == 1
    assert wm.get_committed_watermark("appts_test") == "2025-05-03 10:00:00"

    # Negative test: failure MUST NOT advance watermark
    df3 = pd.concat([df2, pd.DataFrame([{"appointment_id": "A4", "updated_at": "2025-05-04 10:00:00"}])], ignore_index=True)
    df3.to_csv(src_file, index=False)
    r_fail = ingest_source(cfg, "B3", "R3", "2025-05-04", wm, lg, max_retries=1, simulate_failure=True)
    assert r_fail["status"] == "FAILED"
    assert wm.get_committed_watermark("appts_test") == "2025-05-03 10:00:00"
