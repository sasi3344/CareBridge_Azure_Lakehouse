"""CareBridge Metadata-Driven Incremental & Full Ingestion Engine (Mission A + B).

Local reproducible equivalent of the Azure Data Factory parameterized pipeline
`config/adf_designs/pl_carebridge_metadata_driven_ingestion.json`.

Features:
  - Ingests ANY configured source using parameters (zero hardcoded source paths).
  - Preserves original source files untouched in Landing and Bronze/Raw zone:
      data/raw/source=<name>/ingest_date=YYYY-MM-DD/batch_id=<id>/
  - Computes SHA-256 checksum for data integrity & lineage.
  - Supports FULL load and INCREMENTAL load using committed watermarks.
  - Bounded retries with backoff + success/failure branches.
  - Holds watermark untouched on failure; commits only on success.
  - Writes structured run metadata (`_ingestion_manifest.json` + JSONL audit log).
"""
from __future__ import annotations

import hashlib
import json
import shutil
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd

from ingestion.ingestion_logger import IngestionLogger
from ingestion.metadata_loader import get_enabled_sources
from ingestion.watermark_manager import WatermarkManager
from utils.config_loader import get_project_config, resolve_path


def compute_sha256(file_path: Path) -> str:
    h = hashlib.sha256()
    with open(file_path, "rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            h.update(chunk)
    return h.hexdigest()


def _parse_watermark_series(series: pd.Series) -> pd.Series:
    return pd.to_datetime(series, format="mixed", errors="coerce", utc=True).dt.tz_localize(None)


def _extract_source_dataframe(src_path: Path, src_format: str) -> pd.DataFrame:
    if src_format.lower() == "csv":
        return pd.read_csv(src_path, dtype=str, keep_default_na=False)
    if src_format.lower() == "json":
        with open(src_path, "r", encoding="utf-8") as fh:
            data = json.load(fh)
        if isinstance(data, list):
            return pd.DataFrame(data)
        return pd.DataFrame([data])
    raise ValueError(f"Unsupported source_format: {src_format}")


def ingest_source(
    source_cfg: Dict[str, Any],
    batch_id: str,
    pipeline_run_id: str,
    ingest_date: str,
    watermark_mgr: WatermarkManager,
    audit_logger: IngestionLogger,
    max_retries: int = 3,
    retry_backoff: float = 0.25,
    override_load_type: Optional[str] = None,
    simulate_failure: bool = False,
) -> Dict[str, Any]:
    """Execute reusable parameterized ingestion for a single source."""
    source_name = source_cfg["source_name"]
    source_path = resolve_path(source_cfg["source_path"])
    source_format = source_cfg["source_format"]
    load_type = (override_load_type or source_cfg.get("load_type", "full")).lower()
    wm_col = source_cfg.get("watermark_column")

    cfg = get_project_config()
    landing_dir = resolve_path(cfg["paths"]["landing"]) / f"source={source_name}" / f"ingest_date={ingest_date}" / f"batch_id={batch_id}"
    raw_dir = resolve_path(source_cfg["target_path"]) / f"ingest_date={ingest_date}" / f"batch_id={batch_id}"

    wm_before = watermark_mgr.get_committed_watermark(source_name)
    start_time = datetime.utcnow().isoformat() + "Z"
    last_err: Optional[str] = None

    for attempt in range(1, max_retries + 1):
        try:
            if not source_path.exists():
                raise FileNotFoundError(f"Source file missing: {source_path}")

            # Read raw source & calculate checksum (preserving original file)
            checksum = compute_sha256(source_path)
            raw_df = _extract_source_dataframe(source_path, source_format)
            total_source_rows = len(raw_df)

            # Determine extraction window
            candidate_wm = wm_before
            if load_type == "incremental" and wm_col and wm_col in raw_df.columns:
                parsed_wm = _parse_watermark_series(raw_df[wm_col])
                valid_wm = parsed_wm.dropna()
                if not valid_wm.empty:
                    candidate_wm = valid_wm.max().strftime("%Y-%m-%d %H:%M:%S")
                if wm_before:
                    cutoff = pd.to_datetime(wm_before, format="mixed", errors="coerce", utc=True)
                    if pd.notna(cutoff):
                        cutoff = cutoff.tz_localize(None)
                        # Keep records strictly after committed watermark OR unparseable timestamps (so DQ can quarantine them!)
                        mask = (parsed_wm > cutoff) | (parsed_wm.isna())
                        filtered_df = raw_df.loc[mask].copy()
                    else:
                        filtered_df = raw_df.copy()
                else:
                    filtered_df = raw_df.copy()
            else:
                filtered_df = raw_df.copy()

            # Track extraction state before downstream write/commit
            watermark_mgr.record_extraction_start(source_name, batch_id, candidate_wm)

            if simulate_failure:
                raise RuntimeError("Simulated ingestion/post-extraction failure for recovery drill.")

            # Preserve untouched original file copy in Landing zone
            landing_dir.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source_path, landing_dir / source_path.name)

            # Write Bronze/Raw batch directory with metadata columns
            raw_dir.mkdir(parents=True, exist_ok=True)
            # Also copy untouched source artifact to Bronze raw/original/
            orig_copy = raw_dir / f"original_{source_path.name}"
            shutil.copy2(source_path, orig_copy)

            rows_written = len(filtered_df)
            # Add Bronze ingestion metadata
            enriched_df = filtered_df.copy()
            enriched_df["_source_name"] = source_name
            enriched_df["_source_file"] = source_path.name
            enriched_df["_source_system"] = source_cfg.get("source_system", "UNKNOWN")
            enriched_df["_batch_id"] = batch_id
            enriched_df["_pipeline_run_id"] = pipeline_run_id
            enriched_df["_ingest_date"] = ingest_date
            enriched_df["_ingested_at"] = datetime.utcnow().isoformat() + "Z"
            enriched_df["_file_checksum"] = checksum
            enriched_df["_load_type"] = load_type

            out_data_path = raw_dir / (f"{source_name}.csv" if source_format.lower() == "csv" else f"{source_name}.json")
            if source_format.lower() == "csv":
                enriched_df.to_csv(out_data_path, index=False)
            else:
                records = enriched_df.to_dict(orient="records")
                with open(out_data_path, "w", encoding="utf-8") as fh:
                    json.dump(records, fh, indent=2, default=str)

            # Commit watermark ONLY after successful write
            wm_after = candidate_wm if load_type == "incremental" else wm_before
            if load_type == "incremental":
                watermark_mgr.commit_watermark(source_name, batch_id, candidate_wm)
            else:
                watermark_mgr.commit_watermark(source_name, batch_id, wm_after)

            end_time = datetime.utcnow().isoformat() + "Z"
            manifest = {
                "pipeline_run_id": pipeline_run_id,
                "batch_id": batch_id,
                "source_name": source_name,
                "source_path": str(source_path),
                "raw_target_dir": str(raw_dir),
                "original_file_preserved": str(orig_copy),
                "file_checksum_sha256": checksum,
                "load_type": load_type,
                "attempt": attempt,
                "start_time": start_time,
                "end_time": end_time,
                "status": "SUCCEEDED",
                "rows_read": total_source_rows,
                "rows_written": rows_written,
                "rows_rejected": 0,
                "watermark_column": wm_col,
                "watermark_before": wm_before,
                "watermark_after": wm_after,
                "error_details": None,
            }
            with open(raw_dir / "_ingestion_manifest.json", "w", encoding="utf-8") as fh:
                json.dump(manifest, fh, indent=2)
            audit_logger.log_event(manifest)
            return manifest

        except Exception as exc:
            last_err = f"Attempt {attempt}/{max_retries}: {type(exc).__name__}: {exc}"
            if attempt < max_retries:
                time.sleep(retry_backoff * attempt)

    # Failure branch: hold committed watermark unchanged
    watermark_mgr.mark_failed(source_name, batch_id, last_err or "Unknown error")
    end_time = datetime.utcnow().isoformat() + "Z"
    failure_record = {
        "pipeline_run_id": pipeline_run_id,
        "batch_id": batch_id,
        "source_name": source_name,
        "source_path": str(source_path),
        "raw_target_dir": str(raw_dir),
        "file_checksum_sha256": None,
        "load_type": load_type,
        "attempt": max_retries,
        "start_time": start_time,
        "end_time": end_time,
        "status": "FAILED",
        "rows_read": 0,
        "rows_written": 0,
        "rows_rejected": 0,
        "watermark_column": wm_col,
        "watermark_before": wm_before,
        "watermark_after": wm_before,  # Held unchanged!
        "error_details": last_err,
    }
    audit_logger.log_event(failure_record)
    return failure_record


def run_metadata_driven_ingestion(
    batch_id: Optional[str] = None,
    metadata_path: str | Path | None = None,
    only_sources: Optional[List[str]] = None,
    override_load_type: Optional[str] = None,
    watermark_store: str | Path | None = None,
    audit_log_path: str | Path | None = None,
) -> Dict[str, Any]:
    """Run the reusable metadata-driven ingestion pipeline across enabled sources."""
    cfg = get_project_config()
    ingest_date = datetime.utcnow().strftime("%Y-%m-%d")
    batch_id = batch_id or f"BATCH-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"
    pipeline_run_id = f"RUN-{uuid.uuid4().hex[:10].upper()}"

    watermark_mgr = WatermarkManager(watermark_store)
    audit_logger = IngestionLogger(audit_log_path)
    sources = get_enabled_sources(metadata_path, only_sources)

    results: List[Dict[str, Any]] = []
    for src in sources:
        res = ingest_source(
            source_cfg=src,
            batch_id=batch_id,
            pipeline_run_id=pipeline_run_id,
            ingest_date=ingest_date,
            watermark_mgr=watermark_mgr,
            audit_logger=audit_logger,
            max_retries=cfg["ingestion"]["max_retries"],
            retry_backoff=cfg["ingestion"]["retry_backoff_seconds"],
            override_load_type=override_load_type,
        )
        results.append(res)

    failed = [r for r in results if r["status"] != "SUCCEEDED"]
    return {
        "pipeline_run_id": pipeline_run_id,
        "batch_id": batch_id,
        "ingest_date": ingest_date,
        "total_sources": len(results),
        "succeeded_sources": len(results) - len(failed),
        "failed_sources": len(failed),
        "results": results,
    }


if __name__ == "__main__":
    summary = run_metadata_driven_ingestion()
    print(f"Ingestion batch {summary['batch_id']}: {summary['succeeded_sources']}/{summary['total_sources']} succeeded")
    for r in summary["results"]:
        print(f"  - {r['source_name']}: {r['status']} | read={r['rows_read']} written={r['rows_written']} wm={r['watermark_before']} -> {r['watermark_after']}")
