"""Reusable PySpark SparkSession factory configured for Windows + Java 21."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Optional

from utils.config_loader import configure_java_env, get_project_config

_ACTIVE_SPARK = None


def get_spark_session(app_name: Optional[str] = None, force_new: bool = False):
    """Create or reuse a local PySpark SparkSession with deterministic settings."""
    global _ACTIVE_SPARK
    configure_java_env()
    # Ensure Spark Python workers don't trip on local folder named 'pyspark'
    os.environ.setdefault("SPARK_LOCAL_IP", "127.0.0.1")

    from pyspark.sql import SparkSession

    if _ACTIVE_SPARK is not None and not force_new:
        try:
            _ = _ACTIVE_SPARK.sparkContext.applicationId
            return _ACTIVE_SPARK
        except Exception:
            _ACTIVE_SPARK = None

    cfg = get_project_config()["spark"]
    name = app_name or cfg.get("app_name", "CareBridgeLakehouse")
    builder = (
        SparkSession.builder
        .appName(name)
        .master(cfg.get("master", "local[*]"))
        .config("spark.sql.shuffle.partitions", str(cfg.get("shuffle_partitions", 4)))
        .config("spark.driver.memory", cfg.get("driver_memory", "2g"))
        .config("spark.sql.session.timeZone", "UTC")
        .config("spark.sql.legacy.timeParserPolicy", "CORRECTED")
        .config("spark.ui.enabled", "false")
        .config("spark.driver.host", "127.0.0.1")
        .config("spark.driver.bindAddress", "127.0.0.1")
    )
    spark = builder.getOrCreate()
    spark.sparkContext.setLogLevel("ERROR")
    _ACTIVE_SPARK = spark
    return spark


def stop_spark_session() -> None:
    global _ACTIVE_SPARK
    if _ACTIVE_SPARK is not None:
        try:
            _ACTIVE_SPARK.stop()
        except Exception:
            pass
        _ACTIVE_SPARK = None


def java_home_status() -> dict:
    jh = os.environ.get("JAVA_HOME", "")
    return {"JAVA_HOME": jh, "exists": bool(jh and Path(jh).exists())}
