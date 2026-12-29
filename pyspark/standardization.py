"""Standardization rules for CareBridge Silver layer.

Standardizes:
  - Column names (snake_case, trimmed)
  - Timestamp formats (mixed ISO/US/EU strings -> canonical YYYY-MM-DD HH:MM:SS)
  - Clinic identifiers (aliases -> CLN-XXX)
  - Appointment, visit, billing, and payment status codes
  - Numeric/decimal fields for financial calculations
"""
from __future__ import annotations

from typing import Any, Dict, Tuple

import pandas as pd

from utils.config_loader import get_dq_rules


def _build_reverse_map(mapping: Dict[str, list]) -> Dict[str, str]:
    rev: Dict[str, str] = {}
    for canonical, aliases in mapping.items():
        rev[canonical.upper()] = canonical.upper()
        for a in aliases:
            rev[str(a).strip().upper()] = canonical.upper()
    return rev


def standardize_status(series: pd.Series, domain: str) -> Tuple[pd.Series, int]:
    """Map raw status values to canonical codes; returns (standardized_series, unusual_count)."""
    rules = get_dq_rules()["status_standardization"][domain]
    rev = _build_reverse_map(rules)
    unusual = 0
    out = []
    for val in series:
        s = "" if pd.isna(val) else str(val).strip()
        if not s:
            out.append("UNKNOWN")
            unusual += 1
        elif s.upper() in rev:
            out.append(rev[s.upper()])
        else:
            out.append("UNKNOWN")
            unusual += 1
    return pd.Series(out, index=series.index, dtype="object"), unusual


def standardize_clinic_id(series: pd.Series) -> Tuple[pd.Series, int]:
    """Normalize aliased clinic IDs (e.g., CLN01, C001 -> CLN-001)."""
    aliases = {k.upper(): v.upper() for k, v in get_dq_rules().get("clinic_id_aliases", {}).items()}
    mapped_count = 0
    out = []
    for val in series:
        s = "" if pd.isna(val) else str(val).strip().upper()
        if s in aliases:
            out.append(aliases[s])
            mapped_count += 1
        else:
            out.append(s)
    return pd.Series(out, index=series.index, dtype="object"), mapped_count


def parse_mixed_timestamp(series: pd.Series) -> Tuple[pd.Series, int]:
    """Parse mixed timestamp formats into canonical UTC string YYYY-MM-DD HH:MM:SS.

    Invalid or out-of-range timestamps become None (flagged for quarantine).
    """
    parsed_list = []
    invalid_count = 0
    min_dt = pd.Timestamp("2015-01-01")
    max_dt = pd.Timestamp("2027-12-31 23:59:59")

    for val in series:
        s = "" if pd.isna(val) else str(val).strip()
        if not s:
            parsed_list.append(None)
            invalid_count += 1
            continue
        ts = pd.NaT
        for fmt in (
            "%Y-%m-%d %H:%M:%S",
            "%Y-%m-%dT%H:%M:%SZ",
            "%Y-%m-%dT%H:%M:%S",
            "%d/%m/%Y %H:%M",
            "%d/%m/%Y %H:%M:%S",
            "%m-%d-%Y %H:%M:%S",
            "%Y-%m-%d",
        ):
            try:
                ts = pd.Timestamp(pd.to_datetime(s, format=fmt))
                break
            except Exception:
                continue
        if pd.isna(ts):
            try:
                ts = pd.Timestamp(pd.to_datetime(s, format="mixed", errors="coerce", utc=True))
                if pd.notna(ts) and ts.tzinfo is not None:
                    ts = ts.tz_localize(None)
            except Exception:
                ts = pd.NaT
        if pd.notna(ts) and ts.tzinfo is not None:
            ts = ts.tz_localize(None)
        if pd.notna(ts) and min_dt <= ts <= max_dt:
            parsed_list.append(ts.strftime("%Y-%m-%d %H:%M:%S"))
        else:
            parsed_list.append(None)
            invalid_count += 1

    return pd.Series(parsed_list, index=series.index, dtype="object"), invalid_count


def standardize_column_names(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy()
    out.columns = [str(c).strip().lower().replace(" ", "_") for c in out.columns]
    return out


def standardize_with_spark(df: pd.DataFrame, spark_session: Any) -> pd.DataFrame:
    """Apply Spark SQL trimming/casting demonstration on a DataFrame and return pandas."""
    from pyspark.sql import functions as F

    # Build a small schema-safe Spark DataFrame for trimming string columns
    sdf = spark_session.createDataFrame(df.astype(str))
    for col_name in sdf.columns:
        if not col_name.startswith("_"):
            sdf = sdf.withColumn(col_name, F.trim(F.col(col_name)))
    return sdf.toPandas()
