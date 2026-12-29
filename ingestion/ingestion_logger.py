"""Structured JSONL audit logger for ingestion runs."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

from utils.config_loader import get_project_config, resolve_path


class IngestionLogger:
    def __init__(self, log_path: str | Path | None = None) -> None:
        default_rel = get_project_config()["ingestion"]["audit_log"]
        self.log_path = resolve_path(log_path or default_rel)
        self.log_path.parent.mkdir(parents=True, exist_ok=True)

    def log_event(self, record: Dict[str, Any]) -> None:
        enriched = {
            "logged_at": datetime.utcnow().isoformat() + "Z",
            **record,
        }
        with open(self.log_path, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(enriched) + "\n")

    def read_all(self) -> List[Dict[str, Any]]:
        if not self.log_path.exists():
            return []
        with open(self.log_path, "r", encoding="utf-8") as fh:
            return [json.loads(line) for line in fh if line.strip()]
