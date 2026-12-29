"""Extension G: Cost & Performance Comparison (Full Reload vs Incremental Processing)."""
from __future__ import annotations

import time
from typing import Any, Dict

from ingestion.incremental_ingestion import run_metadata_driven_ingestion
from ingestion.watermark_manager import WatermarkManager
from utils.config_loader import get_project_config, resolve_path


def run_cost_performance_extension() -> Dict[str, Any]:
    """Measure runtime, rows read, and rows written for Full Reload vs Incremental Processing."""
    cfg = get_project_config()
    state_dir = resolve_path(cfg["paths"]["state"])
    bench_wm = state_dir / "bench_watermarks.json"
    bench_audit = state_dir / "bench_audit.jsonl"
    if bench_wm.exists():
        bench_wm.unlink()
    if bench_audit.exists():
        bench_audit.unlink()

    targets = ["patients", "appointments", "billing"]

    # 1. Full Reload
    t0 = time.perf_counter()
    full_res = run_metadata_driven_ingestion(
        batch_id="BATCH-BENCH-FULL",
        only_sources=targets,
        override_load_type="full",
        watermark_store=bench_wm,
        audit_log_path=bench_audit,
    )
    full_ms = round((time.perf_counter() - t0) * 1000, 2)
    full_rows_written = sum(r["rows_written"] for r in full_res["results"])

    # Seed committed watermarks from baseline incremental run
    run_metadata_driven_ingestion(
        batch_id="BATCH-BENCH-SEED",
        only_sources=targets,
        override_load_type="incremental",
        watermark_store=bench_wm,
        audit_log_path=bench_audit,
    )

    # 2. Steady-state Incremental run (only delta > committed watermark)
    t1 = time.perf_counter()
    inc_res = run_metadata_driven_ingestion(
        batch_id="BATCH-BENCH-INC",
        only_sources=targets,
        override_load_type="incremental",
        watermark_store=bench_wm,
        audit_log_path=bench_audit,
    )
    inc_ms = round((time.perf_counter() - t1) * 1000, 2)
    inc_rows_written = sum(r["rows_written"] for r in inc_res["results"])

    reduction_pct = round((1.0 - (inc_rows_written / max(full_rows_written, 1))) * 100.0, 2)

    return {
        "extension": "G - Cost & Performance Comparison",
        "sources_benchmarked": targets,
        "full_reload": {"runtime_ms": full_ms, "rows_written": full_rows_written},
        "incremental_steady_state": {"runtime_ms": inc_ms, "rows_written": inc_rows_written},
        "write_volume_reduction_pct": reduction_pct,
        "cloud_cost_implication": (
            "In Azure (ADF DIUs + Databricks DBUs + ADLS write ops), incremental loading "
            "drastically lowers compute runtime, Delta MERGE shuffle volume, and daily egress costs."
        ),
    }
