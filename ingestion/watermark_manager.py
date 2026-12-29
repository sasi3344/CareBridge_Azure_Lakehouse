"""Transactional Watermark Manager.

Maintains separate extraction state (pending/in-flight) and committed state so that
a failed batch NEVER advances the committed watermark.
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional

from utils.config_loader import get_project_config, resolve_path


class WatermarkManager:
    def __init__(self, store_path: str | Path | None = None) -> None:
        default_rel = get_project_config()["ingestion"]["watermark_store"]
        self.store_path = resolve_path(store_path or default_rel)
        self.store_path.parent.mkdir(parents=True, exist_ok=True)
        if not self.store_path.exists():
            self._save({})

    def _load(self) -> Dict[str, Any]:
        with open(self.store_path, "r", encoding="utf-8") as fh:
            return json.load(fh)

    def _save(self, data: Dict[str, Any]) -> None:
        tmp = self.store_path.with_suffix(".tmp")
        with open(tmp, "w", encoding="utf-8") as fh:
            json.dump(data, fh, indent=2)
        tmp.replace(self.store_path)

    def get_committed_watermark(self, source_name: str) -> Optional[str]:
        state = self._load()
        entry = state.get(source_name, {})
        return entry.get("committed_watermark")

    def get_state(self, source_name: str) -> Dict[str, Any]:
        return self._load().get(source_name, {
            "committed_watermark": None,
            "extracted_watermark": None,
            "status": "NEVER_RUN",
            "last_batch_id": None,
            "updated_at": None,
        })

    def record_extraction_start(self, source_name: str, batch_id: str, candidate_watermark: Optional[str]) -> None:
        """Record candidate watermark extracted during ingestion without committing it."""
        state = self._load()
        existing = state.get(source_name, {})
        state[source_name] = {
            "committed_watermark": existing.get("committed_watermark"),
            "previous_committed_watermark": existing.get("previous_committed_watermark"),
            "extracted_watermark": candidate_watermark,
            "status": "EXTRACTED_PENDING_COMMIT",
            "last_batch_id": batch_id,
            "updated_at": datetime.utcnow().isoformat() + "Z",
        }
        self._save(state)

    def commit_watermark(self, source_name: str, batch_id: str, new_watermark: Optional[str]) -> None:
        """Advance committed watermark ONLY after successful write & validation."""
        state = self._load()
        existing = state.get(source_name, {})
        prev = existing.get("committed_watermark")
        if new_watermark and prev and str(new_watermark) < str(prev):
            # Never move watermark backwards silently during normal commits
            effective = prev
        else:
            effective = new_watermark or prev
        state[source_name] = {
            "committed_watermark": effective,
            "previous_committed_watermark": prev,
            "extracted_watermark": new_watermark,
            "status": "COMMITTED",
            "last_batch_id": batch_id,
            "updated_at": datetime.utcnow().isoformat() + "Z",
        }
        self._save(state)

    def mark_failed(self, source_name: str, batch_id: str, error_message: str) -> None:
        """Mark run failed while holding committed watermark unchanged."""
        state = self._load()
        existing = state.get(source_name, {})
        state[source_name] = {
            "committed_watermark": existing.get("committed_watermark"),
            "previous_committed_watermark": existing.get("previous_committed_watermark"),
            "extracted_watermark": existing.get("extracted_watermark"),
            "status": "FAILED_HOLDING_WATERMARK",
            "last_batch_id": batch_id,
            "error_message": error_message,
            "updated_at": datetime.utcnow().isoformat() + "Z",
        }
        self._save(state)

    def force_set_for_recovery(self, source_name: str, watermark: Optional[str], reason: str) -> None:
        """Explicit admin recovery method (used in Failure Drill 1 recovery)."""
        state = self._load()
        existing = state.get(source_name, {})
        state[source_name] = {
            "committed_watermark": watermark,
            "previous_committed_watermark": existing.get("committed_watermark"),
            "extracted_watermark": watermark,
            "status": f"MANUALLY_RESET: {reason}",
            "last_batch_id": existing.get("last_batch_id"),
            "updated_at": datetime.utcnow().isoformat() + "Z",
        }
        self._save(state)

    def snapshot_all(self) -> Dict[str, Any]:
        return self._load()
