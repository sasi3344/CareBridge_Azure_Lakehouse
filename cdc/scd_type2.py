"""Generic SCD Type 2 Engine with Idempotency & Out-of-Order Protection (Mission D).

Guarantees:
  1. Only ONE current row (`current_flag=True`, `effective_to='9999-12-31 23:59:59'`) per business key.
  2. Previous version is closed (`current_flag=False`, `effective_to=event_timestamp`) on attribute change.
  3. Duplicate CDC events (same entity + key + source_sequence) are silently skipped.
  4. Out-of-order events (`source_sequence` <= last applied sequence for that key) NEVER overwrite newer state.
  5. DELETE events apply soft-delete strategy while preserving full version history.
  6. Point-in-time historical lookup (`query_as_of(date)`).
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from cdc.delete_handler import apply_soft_delete_attributes
from pyspark.delta_merge import read_delta_table, write_delta_table

OPEN_END_TS = "9999-12-31 23:59:59"


def _compute_attr_hash(row: Dict[str, Any], tracked_cols: List[str]) -> str:
    payload = "|".join("" if row.get(c) is None else str(row.get(c)) for c in tracked_cols)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()[:16]


def initialize_scd2_dimension(
    base_df: pd.DataFrame,
    business_key: str,
    tracked_cols: List[str],
    effective_col: str = "updated_at",
) -> pd.DataFrame:
    """Convert initial Silver dimension snapshot into an SCD Type 2 table."""
    rows: List[Dict[str, Any]] = []
    for _, rec in base_df.iterrows():
        d = {c: (None if pd.isna(rec.get(c)) else rec.get(c)) for c in tracked_cols}
        d[business_key] = str(rec[business_key])
        eff_from = str(rec.get(effective_col) or "2024-01-01 00:00:00")
        if len(eff_from) == 10:
            eff_from += " 00:00:00"
        d["effective_from"] = eff_from
        d["effective_to"] = OPEN_END_TS
        d["current_flag"] = True
        d["is_deleted"] = False
        d["deleted_at"] = None
        d["deletion_reason"] = None
        d["last_source_sequence"] = 0
        d["record_hash"] = _compute_attr_hash(d, tracked_cols)
        d["version_number"] = 1
        rows.append(d)
    return pd.DataFrame(rows)


def apply_cdc_events_scd2(
    dim_df: pd.DataFrame,
    events: List[Dict[str, Any]],
    business_key: str,
    tracked_cols: List[str],
    applied_event_keys: Optional[set] = None,
) -> Tuple[pd.DataFrame, Dict[str, int], set]:
    """Apply CDC INSERT / UPDATE / DELETE events deterministically to an SCD Type 2 DataFrame."""
    applied_keys = set(applied_event_keys) if applied_event_keys else set()
    rows: List[Dict[str, Any]] = dim_df.to_dict(orient="records")

    # Build quick index: business_key -> list of indices in `rows`
    stats = {
        "events_received": len(events),
        "inserted": 0,
        "updated_new_version": 0,
        "deleted_soft": 0,
        "skipped_duplicate": 0,
        "skipped_out_of_order": 0,
        "skipped_no_change": 0,
    }

    # IMPORTANT: Process events in arrival order so out-of-order protection is genuinely exercised!
    for ev in events:
        bk = str(ev["business_key"])
        op = str(ev["operation"]).upper()
        seq = int(ev["source_sequence"])
        ev_ts = str(ev["event_timestamp"])
        if len(ev_ts) == 10:
            ev_ts += " 00:00:00"
        payload = ev.get("payload", {})
        if isinstance(payload, str):
            payload = json.loads(payload)

        dedupe_token = f"{ev.get('entity', 'dim')}|{bk}|{seq}|{op}"
        if dedupe_token in applied_keys:
            stats["skipped_duplicate"] += 1
            continue

        # Locate current active row and max source sequence seen for this key
        matching_idxs = [i for i, r in enumerate(rows) if str(r[business_key]) == bk]
        max_seq_seen = max((int(rows[i].get("last_source_sequence", 0) or 0) for i in matching_idxs), default=-1)
        curr_idx = next((i for i in matching_idxs if bool(rows[i].get("current_flag"))), None)

        # Out-of-order guard: older or equal source_sequence MUST NOT overwrite newer state
        if matching_idxs and seq <= max_seq_seen:
            stats["skipped_out_of_order"] += 1
            applied_keys.add(dedupe_token)
            continue

        if op == "INSERT":
            if curr_idx is not None:
                # Key already exists — treat as guarded update if attributes differ
                old = rows[curr_idx]
                merged = {c: payload.get(c, old.get(c)) for c in tracked_cols}
                new_hash = _compute_attr_hash(merged, tracked_cols)
                if new_hash == old.get("record_hash"):
                    old["last_source_sequence"] = seq
                    stats["skipped_no_change"] += 1
                    applied_keys.add(dedupe_token)
                    continue
                old["current_flag"] = False
                old["effective_to"] = ev_ts
                new_row = {
                    business_key: bk,
                    **merged,
                    "effective_from": ev_ts,
                    "effective_to": OPEN_END_TS,
                    "current_flag": True,
                    "is_deleted": False,
                    "deleted_at": None,
                    "deletion_reason": None,
                    "last_source_sequence": seq,
                    "record_hash": new_hash,
                    "version_number": int(old.get("version_number", 1)) + 1,
                }
                rows.append(new_row)
                stats["updated_new_version"] += 1
            else:
                new_rec = {c: payload.get(c) for c in tracked_cols}
                new_rec[business_key] = bk
                new_rec["effective_from"] = ev_ts
                new_rec["effective_to"] = OPEN_END_TS
                new_rec["current_flag"] = True
                new_rec["is_deleted"] = False
                new_rec["deleted_at"] = None
                new_rec["deletion_reason"] = None
                new_rec["last_source_sequence"] = seq
                new_rec["record_hash"] = _compute_attr_hash(new_rec, tracked_cols)
                new_rec["version_number"] = 1
                rows.append(new_rec)
                stats["inserted"] += 1

        elif op == "UPDATE":
            if curr_idx is None:
                # Upsert-style insert if missing
                new_rec = {c: payload.get(c) for c in tracked_cols}
                new_rec[business_key] = bk
                new_rec["effective_from"] = ev_ts
                new_rec["effective_to"] = OPEN_END_TS
                new_rec["current_flag"] = True
                new_rec["is_deleted"] = False
                new_rec["deleted_at"] = None
                new_rec["deletion_reason"] = None
                new_rec["last_source_sequence"] = seq
                new_rec["record_hash"] = _compute_attr_hash(new_rec, tracked_cols)
                new_rec["version_number"] = 1
                rows.append(new_rec)
                stats["inserted"] += 1
            else:
                old = rows[curr_idx]
                merged = {c: payload.get(c, old.get(c)) for c in tracked_cols}
                new_hash = _compute_attr_hash(merged, tracked_cols)
                if new_hash == old.get("record_hash") and not old.get("is_deleted"):
                    old["last_source_sequence"] = seq
                    stats["skipped_no_change"] += 1
                    applied_keys.add(dedupe_token)
                    continue
                # Ensure effective_from strictly ordered for clean point-in-time range
                eff_from = ev_ts if ev_ts >= str(old.get("effective_from", "")) else str(old.get("effective_from"))
                old["current_flag"] = False
                old["effective_to"] = eff_from
                new_row = {
                    business_key: bk,
                    **merged,
                    "effective_from": eff_from,
                    "effective_to": OPEN_END_TS,
                    "current_flag": True,
                    "is_deleted": False,
                    "deleted_at": None,
                    "deletion_reason": None,
                    "last_source_sequence": seq,
                    "record_hash": new_hash,
                    "version_number": int(old.get("version_number", 1)) + 1,
                }
                rows.append(new_row)
                stats["updated_new_version"] += 1

        elif op == "DELETE":
            if curr_idx is not None:
                old = rows[curr_idx]
                reason = str(payload.get("deletion_reason", "CDC_SOFT_DELETE"))
                eff_from = ev_ts if ev_ts >= str(old.get("effective_from", "")) else str(old.get("effective_from"))
                old["current_flag"] = False
                old["effective_to"] = eff_from
                del_row = apply_soft_delete_attributes(old, eff_from, reason)
                del_row["effective_from"] = eff_from
                del_row["effective_to"] = OPEN_END_TS
                del_row["current_flag"] = True
                del_row["last_source_sequence"] = seq
                del_row["version_number"] = int(old.get("version_number", 1)) + 1
                rows.append(del_row)
                stats["deleted_soft"] += 1

        applied_keys.add(dedupe_token)

    result_df = pd.DataFrame(rows)
    return result_df, stats, applied_keys


def query_scd2_as_of(dim_df: pd.DataFrame, as_of_timestamp: str) -> pd.DataFrame:
    """Return dimension records valid at a given historical timestamp."""
    ts = as_of_timestamp if len(as_of_timestamp) > 10 else f"{as_of_timestamp} 23:59:59"
    mask = (dim_df["effective_from"].astype(str) <= ts) & (dim_df["effective_to"].astype(str) > ts)
    return dim_df.loc[mask].copy().reset_index(drop=True)


def validate_single_current_row(dim_df: pd.DataFrame, business_key: str) -> Dict[str, Any]:
    curr = dim_df[dim_df["current_flag"].astype(str).str.lower() == "true"]
    dupes = curr[curr.duplicated(subset=[business_key], keep=False)]
    return {
        "business_key": business_key,
        "total_history_rows": len(dim_df),
        "current_rows": len(curr),
        "distinct_business_keys": int(dim_df[business_key].nunique()),
        "duplicate_current_keys": int(dupes[business_key].nunique()),
        "valid_single_current_invariant": len(dupes) == 0,
    }


def persist_scd2_delta(df: pd.DataFrame, target_path: Path) -> Dict[str, Any]:
    return write_delta_table(df, target_path, mode="overwrite", enable_cdf=True)
