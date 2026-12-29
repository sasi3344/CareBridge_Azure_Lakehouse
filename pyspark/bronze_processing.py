"""Bronze Layer Processing: Reads raw ingested files and persists Bronze Delta tables.

Preserves original source columns verbatim plus full ingestion metadata (`_batch_id`,
`_source_file`, `_file_checksum`, `_ingested_at`, `_load_type`).
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from pyspark.delta_merge import write_delta_table
from utils.config_loader import get_project_config, resolve_path


def _find_latest_batch_file(source_name: str, source_format: str, batch_id: Optional[str] = None) -> Optional[Path]:
    raw_root = resolve_path(get_project_config()["paths"]["raw"]) / f"source={source_name}"
    if not raw_root.exists():
        return None
    ext = ".csv" if source_format.lower() == "csv" else ".json"
    filename = f"{source_name}{ext}"
    if batch_id:
        matches = list(raw_root.rglob(f"batch_id={batch_id}/{filename}"))
        return matches[0] if matches else None
    all_matches = sorted(raw_root.rglob(filename))
    return all_matches[-1] if all_matches else None


def load_raw_source_to_df(source_name: str, source_format: str, batch_id: Optional[str] = None) -> pd.DataFrame:
    file_path = _find_latest_batch_file(source_name, source_format, batch_id)
    if file_path is None:
        raise FileNotFoundError(f"No raw ingested file found for source={source_name} (batch_id={batch_id})")
    if source_format.lower() == "csv":
        return pd.read_csv(file_path, dtype=str, keep_default_na=False)
    with open(file_path, "r", encoding="utf-8") as fh:
        data = json.load(fh)
    df = pd.DataFrame(data)
    if "payload" in df.columns:
        df["payload"] = df["payload"].apply(lambda x: json.dumps(x) if isinstance(x, (dict, list)) else str(x))
    return df


def run_bronze_processing(
    batch_id: Optional[str] = None,
    sources: Optional[List[Dict[str, Any]]] = None,
) -> Dict[str, Any]:
    """Convert raw ingested files into documented Bronze Delta tables."""
    cfg = get_project_config()
    bronze_delta_root = resolve_path(cfg["paths"]["raw"]) / "delta"
    bronze_delta_root.mkdir(parents=True, exist_ok=True)

    if sources is None:
        from ingestion.metadata_loader import get_enabled_sources
        sources = get_enabled_sources()

    results: List[Dict[str, Any]] = []
    for src in sources:
        sname = src["source_name"]
        sfmt = src["source_format"]
        df = load_raw_source_to_df(sname, sfmt, batch_id)
        table_path = bronze_delta_root / f"bronze_{sname}"
        res = write_delta_table(
            df,
            table_path,
            mode="overwrite",
            partition_by=["_ingest_date"] if "_ingest_date" in df.columns else None,
            enable_cdf=cfg["delta"]["enable_cdf"],
        )
        res["source_name"] = sname
        res["table_name"] = f"bronze_{sname}"
        results.append(res)

    return {
        "layer": "bronze",
        "batch_id": batch_id,
        "tables": results,
        "total_rows": sum(r["row_count"] for r in results),
    }


if __name__ == "__main__":
    out = run_bronze_processing()
    for t in out["tables"]:
        print(f"Bronze {t['table_name']}: {t['row_count']:,} rows (v{t['version']}, {t['num_files']} files)")
