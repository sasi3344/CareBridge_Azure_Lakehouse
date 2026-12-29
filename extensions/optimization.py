"""Extension D: Delta Lake File Compaction (OPTIMIZE) & Z-ORDER Optimization."""
from __future__ import annotations

from typing import Any, Dict

import pandas as pd
from deltalake import DeltaTable

from pyspark.delta_merge import write_delta_table
from utils.config_loader import get_project_config, resolve_path


def run_optimization_extension() -> Dict[str, Any]:
    """Demonstrate small-file compaction via `optimize.compact()` & `optimize.z_order()`."""
    demo_path = resolve_path(get_project_config()["paths"]["silver"]) / "_ext_optimize_demo"

    # Intentionally create 8 small Parquet files to simulate streaming/micro-batch fragmentation
    for i in range(8):
        chunk = pd.DataFrame({
            "appointment_id": [f"APT-OPT-{i}-{j:03d}" for j in range(100)],
            "clinic_id": [f"CLN-{(j % 12) + 1:03d}" for j in range(100)],
            "city": ["Bengaluru" if j % 2 == 0 else "Hyderabad" for j in range(100)],
            "seq": list(range(100)),
        })
        write_delta_table(chunk, demo_path, mode="overwrite" if i == 0 else "append")

    dt_before = DeltaTable(str(demo_path))
    files_before = len(dt_before.file_uris())

    compact_metrics = dt_before.optimize.compact()
    dt_mid = DeltaTable(str(demo_path))
    files_after_compact = len(dt_mid.file_uris())

    zorder_metrics = dt_mid.optimize.z_order(["clinic_id"])
    dt_after = DeltaTable(str(demo_path))
    files_after_zorder = len(dt_after.file_uris())

    return {
        "extension": "D - Delta Lake OPTIMIZE & Z-ORDER",
        "demo_table": str(demo_path),
        "files_before_optimization": files_before,
        "files_after_compact": files_after_compact,
        "files_after_zorder": files_after_zorder,
        "total_rows_preserved": dt_after.count(),
        "compact_summary": str(compact_metrics)[:300],
        "zorder_summary": str(zorder_metrics)[:300],
        "benefit": "Reduces small-file metadata overhead and improves data-skipping locality on `clinic_id` filters.",
    }
