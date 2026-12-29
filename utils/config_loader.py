"""Shared configuration and path resolution utilities for CareBridge Lakehouse."""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Dict

import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent


def load_yaml(rel_or_abs_path: str | Path) -> Dict[str, Any]:
    path = Path(rel_or_abs_path)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    with open(path, "r", encoding="utf-8") as fh:
        return yaml.safe_load(fh)


def load_json(rel_or_abs_path: str | Path) -> Dict[str, Any]:
    path = Path(rel_or_abs_path)
    if not path.is_absolute():
        path = PROJECT_ROOT / path
    with open(path, "r", encoding="utf-8") as fh:
        return json.load(fh)


def get_project_config() -> Dict[str, Any]:
    return load_yaml(PROJECT_ROOT / "config" / "project_config.yaml")


def get_dq_rules() -> Dict[str, Any]:
    return load_yaml(PROJECT_ROOT / "config" / "data_quality_rules.yaml")


def get_source_metadata(metadata_path: str | Path | None = None) -> Dict[str, Any]:
    target = metadata_path or (PROJECT_ROOT / "config" / "source_metadata.json")
    return load_json(target)


def get_env_config(env: str = "dev") -> Dict[str, Any]:
    return load_yaml(PROJECT_ROOT / "config" / f"environment_{env}.yaml")


def resolve_path(rel_path: str | Path) -> Path:
    p = Path(rel_path)
    return p if p.is_absolute() else PROJECT_ROOT / p


def ensure_directories() -> None:
    cfg = get_project_config()
    for _, rel in cfg["paths"].items():
        if rel.endswith(".db"):
            resolve_path(rel).parent.mkdir(parents=True, exist_ok=True)
        else:
            resolve_path(rel).mkdir(parents=True, exist_ok=True)


def configure_java_env() -> None:
    """Ensure JAVA_HOME points to an existing JDK on Windows before PySpark starts."""
    current = os.environ.get("JAVA_HOME", "")
    if current and Path(current).exists():
        return
    fallback = get_project_config().get("spark", {}).get("java_home_fallback", "")
    if fallback and Path(fallback).exists():
        os.environ["JAVA_HOME"] = fallback
    os.environ.setdefault("PYSPARK_PYTHON", os.sys.executable)
    os.environ.setdefault("PYSPARK_DRIVER_PYTHON", os.sys.executable)
