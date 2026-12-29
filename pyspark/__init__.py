"""CareBridge PySpark & Delta Lake Processing Package.

Bridges this project folder (`pyspark/`) with the installed Apache PySpark library
in site-packages so both:
  - `from pyspark.sql import SparkSession`
  - `from pyspark.silver_transformations import ...`
work transparently without package-name shadowing.
"""
from __future__ import annotations

import importlib.util
import site
import sys
from pathlib import Path

_THIS_DIR = Path(__file__).resolve().parent


def _find_real_pyspark_dir() -> Path | None:
    candidates = []
    for sp in site.getsitepackages():
        candidates.append(Path(sp) / "pyspark")
    user_sp = site.getusersitepackages()
    if user_sp:
        candidates.append(Path(user_sp) / "pyspark")
    for p in candidates:
        if p.exists() and p.resolve() != _THIS_DIR:
            return p
    return None


_REAL_PYSPARK_DIR = _find_real_pyspark_dir()
if _REAL_PYSPARK_DIR is not None:
    if str(_REAL_PYSPARK_DIR) not in __path__:
        __path__.append(str(_REAL_PYSPARK_DIR))
    _real_init = _REAL_PYSPARK_DIR / "__init__.py"
    if _real_init.exists():
        _orig_file = globals().get("__file__")
        globals()["__file__"] = str(_real_init)
        try:
            with open(_real_init, "r", encoding="utf-8") as _fh:
                exec(compile(_fh.read(), str(_real_init), "exec"), globals())
        finally:
            globals()["__file__"] = _orig_file
