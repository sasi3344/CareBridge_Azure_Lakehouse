"""Checkpoint & Partial-Failure Recovery Manager (Scenario 5 support)."""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from utils.config_loader import get_project_config, resolve_path


class RecoveryManager:
    def __init__(self, checkpoint_path: str | Path | None = None) -> None:
        state_dir = resolve_path(get_project_config()["paths"]["state"])
        state_dir.mkdir(parents=True, exist_ok=True)
        self.checkpoint_path = Path(checkpoint_path) if checkpoint_path else (state_dir / "pipeline_checkpoint.json")

    def save_checkpoint(self, batch_id: str, stage: str, status: str, details: Optional[Dict[str, Any]] = None) -> None:
        data = self.load_checkpoint()
        if data.get("batch_id") != batch_id:
            data = {"batch_id": batch_id, "stages": {}}
        data["stages"][stage] = {
            "status": status,
            "updated_at": datetime.utcnow().isoformat() + "Z",
            "details": details or {},
        }
        tmp = self.checkpoint_path.with_suffix(".tmp")
        tmp.write_text(json.dumps(data, indent=2), encoding="utf-8")
        tmp.replace(self.checkpoint_path)

    def load_checkpoint(self) -> Dict[str, Any]:
        if not self.checkpoint_path.exists():
            return {"batch_id": None, "stages": {}}
        return json.loads(self.checkpoint_path.read_text(encoding="utf-8"))

    def is_stage_succeeded(self, batch_id: str, stage: str) -> bool:
        data = self.load_checkpoint()
        if data.get("batch_id") != batch_id:
            return False
        return data.get("stages", {}).get(stage, {}).get("status") == "SUCCEEDED"

    def clear(self) -> None:
        if self.checkpoint_path.exists():
            self.checkpoint_path.unlink()
