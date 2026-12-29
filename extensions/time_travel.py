"""Extension B: Delta Lake Time Travel (Inspect, Query Past Version & Restore)."""
from __future__ import annotations

from typing import Any, Dict

import pandas as pd
from deltalake import DeltaTable

from pyspark.delta_merge import write_delta_table
from utils.config_loader import get_project_config, resolve_path


def run_time_travel_extension() -> Dict[str, Any]:
    """Demonstrate real Delta Lake versioning, historical inspection, and restore on a sandbox table."""
    cfg = get_project_config()
    demo_path = resolve_path(cfg["paths"]["silver"]) / "_ext_time_travel_demo"

    # Version 0: initial load
    v0_df = pd.DataFrame([
        {"clinic_id": "CLN-001", "target_revenue": 100000.0},
        {"clinic_id": "CLN-002", "target_revenue": 120000.0},
    ])
    write_delta_table(v0_df, demo_path, mode="overwrite")

    # Version 1: accidental bad overwrite
    v1_df = pd.DataFrame([
        {"clinic_id": "CLN-001", "target_revenue": 0.0},
    ])
    write_delta_table(v1_df, demo_path, mode="overwrite")

    dt_before = DeltaTable(str(demo_path))
    ver_v0 = DeltaTable(str(demo_path), version=0).to_pandas()
    ver_v1 = dt_before.to_pandas()
    history_before = len(dt_before.history())

    # Restore Version 0
    dt_before.restore(0)
    dt_after = DeltaTable(str(demo_path))
    restored_df = dt_after.to_pandas()

    # Also capture history of real silver_billing table
    real_bil_path = resolve_path(cfg["paths"]["silver"]) / "silver_billing"
    real_hist = []
    if DeltaTable.is_deltatable(str(real_bil_path)):
        rb = DeltaTable(str(real_bil_path))
        real_hist = [{"version": h.get("version"), "operation": h.get("operation")} for h in rb.history(limit=5)]

    return {
        "extension": "B - Delta Lake Time Travel",
        "demo_table": str(demo_path),
        "version_0_rows": len(ver_v0),
        "version_1_bad_rows": len(ver_v1),
        "history_entries_before_restore": history_before,
        "restored_to_version": 0,
        "current_version_after_restore": dt_after.version(),
        "restored_rows": len(restored_df),
        "restore_verified": len(restored_df) == len(ver_v0),
        "real_silver_billing_history": real_hist,
        "retention_limitations": (
            "Default VACUUM retention is 168 hours (7 days). Running VACUUM with shorter retention "
            "permanently deletes old Parquet files, breaking Time Travel beyond that threshold."
        ),
    }
