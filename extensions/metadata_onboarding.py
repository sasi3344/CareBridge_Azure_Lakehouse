"""Extension A: Metadata-Driven Onboarding (Config-Only New Source)."""
from __future__ import annotations

import json
from datetime import datetime
from typing import Any, Dict

from ingestion.incremental_ingestion import run_metadata_driven_ingestion
from utils.config_loader import get_project_config, get_source_metadata, resolve_path


def run_metadata_onboarding_extension() -> Dict[str, Any]:
    """Onboard `lab_results.csv` purely via metadata JSON without changing pipeline code."""
    cfg = get_project_config()
    base_meta = get_source_metadata()
    state_dir = resolve_path(cfg["paths"]["state"])
    state_dir.mkdir(parents=True, exist_ok=True)

    # Create temporary extended metadata config adding `lab_results`
    ext_meta = dict(base_meta)
    ext_sources = list(base_meta["sources"])
    if not any(s["source_name"] == "lab_results" for s in ext_sources):
        ext_sources.append({
            "source_name": "lab_results",
            "source_path": "data/synthetic/lab_results.csv",
            "source_format": "csv",
            "target_path": "data/raw/source=lab_results",
            "load_type": "incremental",
            "watermark_column": "result_datetime",
            "primary_key": ["lab_result_id"],
            "source_system": "DIAGNOSTICS_LIMS",
            "partition_columns": ["test_code"],
            "enabled": True,
            "expected_columns": ["lab_result_id", "visit_id", "patient_id", "clinic_id", "test_code", "result_status", "result_datetime"],
        })
    ext_meta["sources"] = ext_sources
    ext_meta_path = state_dir / "source_metadata_with_labs.json"
    ext_meta_path.write_text(json.dumps(ext_meta, indent=2), encoding="utf-8")

    # Execute the EXACT same reusable ingestion pipeline with zero code changes
    res = run_metadata_driven_ingestion(
        batch_id=f"BATCH-EXTA-LABS-{datetime.utcnow().strftime('%H%M%S')}",
        metadata_path=ext_meta_path,
        only_sources=["lab_results"],
    )
    lab_res = res["results"][0]
    return {
        "extension": "A - Metadata-Driven Onboarding",
        "onboarded_source": "lab_results",
        "code_changes_required": False,
        "config_file_used": str(ext_meta_path),
        "status": lab_res["status"],
        "rows_read": lab_res["rows_read"],
        "rows_written": lab_res["rows_written"],
        "checksum_sha256": lab_res["file_checksum_sha256"],
    }
