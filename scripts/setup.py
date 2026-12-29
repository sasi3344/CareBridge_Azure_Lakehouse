"""Environment validation & directory scaffolding script."""
from __future__ import annotations

import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from utils.config_loader import configure_java_env, ensure_directories


def main() -> None:
    configure_java_env()
    ensure_directories()
    print(f"Python: {sys.version.split()[0]}")
    print(f"Azure CLI available: {shutil.which('az') is not None}")
    for pkg in ("pyspark", "deltalake", "pyarrow", "pandas", "yaml", "pytest", "sqlalchemy", "tabulate"):
        try:
            __import__(pkg)
            print(f"  [OK] {pkg}")
        except ImportError:
            print(f"  [MISSING] {pkg}")


if __name__ == "__main__":
    main()
