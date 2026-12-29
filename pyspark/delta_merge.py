"""Real Delta Lake ACID Operations via delta-rs (`deltalake` v1.x).

Creates genuine Delta Lake tables with `_delta_log/` JSON transaction logs supporting:
  - ACID MERGE / upsert (preventing duplicates)
  - Schema enforcement (default rejects incompatible columns)
  - Controlled schema evolution (`schema_mode='merge'`)
  - Time Travel (`load_as_version`, `restore`, `history`)
  - Change Data Feed (`delta.enableChangeDataFeed=true`, `load_cdf`)
  - Optimization (`optimize.compact()`, `optimize.z_order()`)
"""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd
import pyarrow as pa
from deltalake import DeltaTable, write_deltalake


def _normalize_arrow_table(df: pd.DataFrame) -> pa.Table:
    """Convert pandas DataFrame to PyArrow table with stable non-null string/float/int types."""
    clean = df.copy()
    for col in clean.columns:
        if clean[col].dtype == object:
            clean[col] = clean[col].where(clean[col].notna(), None)
            clean[col] = clean[col].apply(lambda x: str(x) if x is not None else None)
            clean[col] = pd.Series(clean[col], dtype="string")
    table = pa.Table.from_pandas(clean, preserve_index=False)
    # Replace null-typed columns with string so Delta accepts them cleanly
    fields = []
    arrays = []
    for f, arr in zip(table.schema, table.columns):
        if pa.types.is_null(f.type):
            fields.append(pa.field(f.name, pa.string(), nullable=True))
            arrays.append(pa.array([None] * len(table), type=pa.string()))
        else:
            fields.append(f)
            arrays.append(arr)
    return pa.Table.from_arrays(arrays, schema=pa.schema(fields))


def write_delta_table(
    df: pd.DataFrame,
    table_path: str | Path,
    mode: str = "overwrite",
    partition_by: Optional[List[str]] = None,
    schema_mode: Optional[str] = None,
    enable_cdf: bool = True,
) -> Dict[str, Any]:
    """Write a pandas DataFrame into a genuine Delta Lake table."""
    path = Path(table_path)
    path.mkdir(parents=True, exist_ok=True)
    arrow_tbl = _normalize_arrow_table(df)
    configuration = {"delta.enableChangeDataFeed": "true"} if enable_cdf else None

    kwargs: Dict[str, Any] = {
        "mode": mode,
    }
    if partition_by and mode == "overwrite" and not DeltaTable.is_deltatable(str(path)):
        kwargs["partition_by"] = partition_by
    if schema_mode:
        kwargs["schema_mode"] = schema_mode
    if configuration and not DeltaTable.is_deltatable(str(path)):
        kwargs["configuration"] = configuration

    write_deltalake(str(path), arrow_tbl, **kwargs)
    dt = DeltaTable(str(path))
    return {
        "table_path": str(path),
        "version": dt.version(),
        "row_count": dt.count(),
        "num_files": len(dt.file_uris()),
    }


def merge_delta_table(
    df: pd.DataFrame,
    table_path: str | Path,
    merge_keys: List[str],
    partition_by: Optional[List[str]] = None,
    allow_schema_evolution: bool = False,
    update_condition: Optional[str] = None,
    enable_cdf: bool = True,
) -> Dict[str, Any]:
    """Upsert into a Delta Lake table via real ACID MERGE (insert + update without duplicates)."""
    path = Path(table_path)
    if not DeltaTable.is_deltatable(str(path)):
        res = write_delta_table(
            df, path, mode="overwrite", partition_by=partition_by, enable_cdf=enable_cdf
        )
        res["operation"] = "INITIAL_CREATE"
        res["metrics"] = {"num_target_rows_inserted": res["row_count"], "num_target_rows_updated": 0}
        return res

    dt = DeltaTable(str(path))
    src_arrow = _normalize_arrow_table(df)

    # Align source schema types with target when not evolving schema
    predicate = " AND ".join([f"target.`{k}` = source.`{k}`" for k in merge_keys])
    merge_builder = dt.merge(
        source=src_arrow,
        predicate=predicate,
        source_alias="source",
        target_alias="target",
        merge_schema=allow_schema_evolution,
    )
    if update_condition:
        merge_builder = merge_builder.when_matched_update_all(predicate=update_condition)
    else:
        merge_builder = merge_builder.when_matched_update_all()
    metrics = merge_builder.when_not_matched_insert_all().execute()

    dt = DeltaTable(str(path))
    return {
        "table_path": str(path),
        "operation": "MERGE",
        "version": dt.version(),
        "row_count": dt.count(),
        "num_files": len(dt.file_uris()),
        "metrics": metrics,
    }


def read_delta_table(table_path: str | Path, version: Optional[int] = None) -> pd.DataFrame:
    dt = DeltaTable(str(table_path), version=version) if version is not None else DeltaTable(str(table_path))
    return dt.to_pandas()


def get_delta_history(table_path: str | Path) -> List[Dict[str, Any]]:
    dt = DeltaTable(str(table_path))
    return dt.history()


def restore_delta_version(table_path: str | Path, version: int) -> Dict[str, Any]:
    dt = DeltaTable(str(table_path))
    dt.restore(version)
    dt = DeltaTable(str(table_path))
    return {"table_path": str(table_path), "restored_to": version, "new_version": dt.version(), "row_count": dt.count()}
