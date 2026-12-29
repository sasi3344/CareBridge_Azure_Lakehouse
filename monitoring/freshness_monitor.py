"""Data Freshness Monitor (checks Delta tables against SLA hours)."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List

from deltalake import DeltaTable
from utils.config_loader import get_project_config, resolve_path


def check_freshness(max_age_hours: float | None = None) -> Dict[str, Any]:
    cfg = get_project_config()
    sla_hours = max_age_hours if max_age_hours is not None else float(cfg["monitoring"]["freshness_sla_hours"])
    gold_root = resolve_path(cfg["paths"]["gold"])
    now = datetime.now(timezone.utc)
    checks: List[Dict[str, Any]] = []
    stale_count = 0

    for tbl_dir in sorted(gold_root.glob("gold_*")):
        if not DeltaTable.is_deltatable(str(tbl_dir)):
            continue
        dt = DeltaTable(str(tbl_dir))
        hist = dt.history(limit=1)
        if not hist:
            continue
        ts_ms = hist[0].get("timestamp", 0)
        last_dt = datetime.fromtimestamp(ts_ms / 1000.0, tz=timezone.utc)
        age_hours = round((now - last_dt).total_seconds() / 3600.0, 3)
        is_stale = age_hours > sla_hours
        if is_stale:
            stale_count += 1
        checks.append({
            "table_name": tbl_dir.name,
            "last_modified_utc": last_dt.isoformat(),
            "age_hours": age_hours,
            "sla_hours": sla_hours,
            "is_stale": is_stale,
        })

    return {
        "checked_at_utc": now.isoformat(),
        "sla_hours": sla_hours,
        "tables_checked": len(checks),
        "stale_tables": stale_count,
        "tables": checks,
    }
