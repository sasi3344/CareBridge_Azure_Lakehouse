"""Metadata loader for CareBridge metadata-driven ingestion pipeline."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List

from utils.config_loader import get_source_metadata


def load_pipeline_metadata(metadata_path: str | Path | None = None) -> Dict[str, Any]:
    return get_source_metadata(metadata_path)


def get_enabled_sources(
    metadata_path: str | Path | None = None,
    only_sources: List[str] | None = None,
) -> List[Dict[str, Any]]:
    meta = load_pipeline_metadata(metadata_path)
    sources = [s for s in meta.get("sources", []) if s.get("enabled", True)]
    if only_sources:
        allowed = set(only_sources)
        sources = [s for s in sources if s["source_name"] in allowed]
    return sources


def get_source_config(source_name: str, metadata_path: str | Path | None = None) -> Dict[str, Any]:
    meta = load_pipeline_metadata(metadata_path)
    for src in meta.get("sources", []):
        if src["source_name"] == source_name:
            return src
    raise KeyError(f"Source '{source_name}' not found in metadata configuration.")
