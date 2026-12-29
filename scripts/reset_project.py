"""Safely resets generated runtime zones (landing/raw/silver/gold/quarantine/state)."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from utils.config_loader import ensure_directories, get_project_config, resolve_path


def reset_runtime_zones() -> None:
    cfg = get_project_config()
    for key in ("landing", "raw", "silver", "gold", "quarantine", "state"):
        target = resolve_path(cfg["paths"][key])
        if target.exists():
            shutil.rmtree(target)
    ensure_directories()
    print("Runtime lakehouse zones and state cleared cleanly.")


if __name__ == "__main__":
    reset_runtime_zones()
