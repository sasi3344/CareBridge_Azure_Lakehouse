"""Deterministic Deduplication Engine for CareBridge Silver layer.

Selection precedence:
  1. Highest `source_sequence` (numeric, if present)
  2. Latest `updated_at` / event timestamp
  3. Deterministic tie-breaker: `_ingested_at` desc, then `_batch_id` desc, then SHA-256 row hash desc
"""
from __future__ import annotations

import hashlib
from typing import List, Optional, Tuple

import pandas as pd


def _row_tie_hash(row: pd.Series) -> str:
    payload = "|".join(str(v) for v in row.values)
    return hashlib.md5(payload.encode("utf-8")).hexdigest()


def deduplicate_deterministic(
    df: pd.DataFrame,
    business_keys: List[str],
    updated_col: Optional[str] = None,
    sequence_col: Optional[str] = None,
) -> Tuple[pd.DataFrame, int]:
    """Deduplicate by business_keys keeping the deterministic latest record.

    Returns (deduplicated_df, duplicate_count_removed).
    """
    if df.empty:
        return df.copy(), 0

    work = df.copy()
    # Keep rows with null/empty business key untouched so validation can quarantine them properly
    key_missing = pd.Series(False, index=work.index)
    for k in business_keys:
        if k in work.columns:
            key_missing |= work[k].isna() | (work[k].astype(str).str.strip() == "")

    missing_key_df = work.loc[key_missing].copy()
    valid_key_df = work.loc[~key_missing].copy()

    if valid_key_df.empty:
        return work, 0

    # Build deterministic sort keys
    sort_cols: List[str] = []
    if sequence_col and sequence_col in valid_key_df.columns:
        valid_key_df["_sort_seq"] = pd.to_numeric(valid_key_df[sequence_col], errors="coerce").fillna(-1)
        sort_cols.append("_sort_seq")
    if updated_col and updated_col in valid_key_df.columns:
        valid_key_df["_sort_upd"] = pd.to_datetime(valid_key_df[updated_col], format="mixed", errors="coerce", utc=True).dt.tz_localize(None)
        sort_cols.append("_sort_upd")
    if "_ingested_at" in valid_key_df.columns:
        valid_key_df["_sort_ing"] = pd.to_datetime(valid_key_df["_ingested_at"], format="mixed", errors="coerce", utc=True).dt.tz_localize(None)
        sort_cols.append("_sort_ing")
    if "_batch_id" in valid_key_df.columns:
        sort_cols.append("_batch_id")

    valid_key_df["_sort_tie"] = valid_key_df.apply(_row_tie_hash, axis=1)
    sort_cols.append("_sort_tie")

    before = len(valid_key_df)
    valid_key_df = valid_key_df.sort_values(
        by=sort_cols,
        ascending=[True] * len(sort_cols),
        na_position="first",
    )
    deduped = valid_key_df.drop_duplicates(subset=business_keys, keep="last").copy()
    dupes_removed = before - len(deduped)

    # Clean up helper columns
    helper_cols = [c for c in ["_sort_seq", "_sort_upd", "_sort_ing", "_sort_tie"] if c in deduped.columns]
    deduped = deduped.drop(columns=helper_cols)

    combined = pd.concat([deduped, missing_key_df], ignore_index=True)
    return combined, int(dupes_removed)
