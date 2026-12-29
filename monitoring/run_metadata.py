"""Pipeline Run Metadata Store (ADF Monitor / Log Analytics local equivalent)."""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict, List

from utils.config_loader import get_project_config, resolve_path


def record_pipeline_run(run_info: Dict[str, Any]) -> None:
    store = resolve_path(get_project_config()["monitoring"]["run_metadata_store"])
    store.parent.mkdir(parents=True, exist_ok=True)
    enriched = {"recorded_at": datetime.utcnow().isoformat() + "Z", **run_info}
    with open(store, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(enriched) + "\n")


def read_pipeline_runs() -> List[Dict[str, Any]]:
    store = resolve_path(get_project_config()["monitoring"]["run_metadata_store"])
    if not store.exists():
        return []
    with open(store, "r", encoding="utf-8") as fh:
        return [json.loads(line) for line in fh if line.strip()]
