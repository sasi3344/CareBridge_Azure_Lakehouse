"""CareBridge Master End-to-End Orchestration Pipeline.

Executes all stages deterministically with:
  - Per-stage timing, logging, and JSONL run metadata
  - Idempotent safe reruns & checkpoint-based partial-failure recovery
  - Full quality gate enforcement before Gold publication
  - Evidence artifact generation under `reports/evidence/`
"""
from __future__ import annotations

import json
import logging
import sys
import time
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List

import pandas as pd

from cdc.billing_correction import apply_billing_corrections
from cdc.cdc_processor import run_cdc_processing
from ingestion.generate_data import generate_all_datasets
from ingestion.incremental_ingestion import run_metadata_driven_ingestion
from monitoring.alerting import emit_alert
from monitoring.freshness_monitor import check_freshness
from monitoring.run_metadata import record_pipeline_run
from orchestration.recovery_manager import RecoveryManager
from pyspark.bronze_processing import run_bronze_processing
from pyspark.delta_merge import read_delta_table
from pyspark.gold_transformations import build_gold_tables
from pyspark.performance_optimization import run_spark_optimization_benchmark
from pyspark.silver_transformations import (
    demonstrate_schema_enforcement_and_evolution,
    run_silver_processing,
)
from pyspark.spark_session import stop_spark_session
from quality.publication_gate import evaluate_publication_gate
from quality.quality_checks import check_silver_invariants
from quality.quality_scorecard import build_quality_scorecard
from quality.reconciliation import reconcile_counts_and_financials
from security.data_masking import run_security_demonstration
from sql.serving_loader import execute_business_queries, load_gold_to_serving_db
from utils.config_loader import ensure_directories, get_project_config, resolve_path


def _setup_logger(log_path: Path) -> logging.Logger:
    log_path.parent.mkdir(parents=True, exist_ok=True)
    logger = logging.getLogger("CareBridgeMaster")
    logger.setLevel(logging.INFO)
    logger.handlers.clear()
    fmt = logging.Formatter("%(asctime)s | %(levelname)s | %(message)s")
    fh = logging.FileHandler(log_path, encoding="utf-8")
    fh.setFormatter(fmt)
    sh = logging.StreamHandler(sys.stdout)
    sh.setFormatter(fmt)
    logger.addHandler(fh)
    logger.addHandler(sh)
    return logger


def run_master_pipeline(
    batch_id: str | None = None,
    resume_from_checkpoint: bool = False,
    run_spark_benchmark: bool = True,
) -> Dict[str, Any]:
    ensure_directories()
    cfg = get_project_config()
    evidence_dir = resolve_path(cfg["paths"]["evidence"])
    evidence_dir.mkdir(parents=True, exist_ok=True)
    logs_dir = resolve_path(cfg["paths"]["logs"])

    batch_id = batch_id or f"BATCH-MAIN-{datetime.utcnow().strftime('%Y%m%d%H%M%S')}"
    logger = _setup_logger(logs_dir / f"pipeline_{batch_id}.log")
    recovery = RecoveryManager()
    if not resume_from_checkpoint:
        recovery.clear()

    stage_timings: List[Dict[str, Any]] = []
    summary: Dict[str, Any] = {
        "batch_id": batch_id,
        "started_at": datetime.utcnow().isoformat() + "Z",
        "execution_mode": cfg["project"]["execution_mode"],
        "stages": {},
    }

    def _run_stage(name: str, fn):
        if resume_from_checkpoint and recovery.is_stage_succeeded(batch_id, name):
            logger.info(f"[SKIP-CHECKPOINT] Stage '{name}' already succeeded.")
            return None
        t0 = time.perf_counter()
        logger.info(f"[START] Stage: {name} | batch_id={batch_id}")
        try:
            res = fn()
            dur = round(time.perf_counter() - t0, 3)
            stage_timings.append({"stage": name, "status": "SUCCEEDED", "duration_s": dur})
            recovery.save_checkpoint(batch_id, name, "SUCCEEDED", {"duration_s": dur})
            record_pipeline_run({"batch_id": batch_id, "stage": name, "status": "SUCCEEDED", "duration_s": dur})
            logger.info(f"[DONE] Stage: {name} ({dur}s)")
            return res
        except Exception as exc:
            dur = round(time.perf_counter() - t0, 3)
            stage_timings.append({"stage": name, "status": "FAILED", "duration_s": dur, "error": str(exc)})
            recovery.save_checkpoint(batch_id, name, "FAILED", {"error": str(exc)})
            record_pipeline_run({"batch_id": batch_id, "stage": name, "status": "FAILED", "duration_s": dur, "error": str(exc)})
            emit_alert("PIPELINE_FAILURE", "CRITICAL", f"Stage '{name}' failed: {exc}", {"batch_id": batch_id})
            logger.error(f"[FAIL] Stage: {name} | {exc}")
            raise

    # 1. Synthetic data generation
    data_res = _run_stage("synthetic_data_generation", lambda: generate_all_datasets())
    summary["stages"]["data_generation"] = {"dataset_count": len(data_res["datasets"])} if data_res else "skipped"

    # 2. Reset watermark store on fresh full run for clean deterministic demonstration
    wm_path = resolve_path(cfg["ingestion"]["watermark_store"])
    if not resume_from_checkpoint and wm_path.exists():
        wm_path.unlink()

    # 3. Initial Full/Baseline Metadata-Driven Ingestion
    ing_res = _run_stage("metadata_driven_ingestion", lambda: run_metadata_driven_ingestion(batch_id=batch_id))
    summary["stages"]["ingestion"] = ing_res
    if ing_res:
        (evidence_dir / "ingestion_results.json").write_text(json.dumps(ing_res, indent=2), encoding="utf-8")

    # 3b. Demonstrate incremental load run (0 new rows expected after committed watermark)
    inc_check = _run_stage(
        "incremental_watermark_check",
        lambda: run_metadata_driven_ingestion(
            batch_id=f"{batch_id}-INC-CHECK",
            only_sources=["appointments", "billing", "patients"],
        ),
    )
    summary["stages"]["incremental_check"] = inc_check
    if inc_check:
        (evidence_dir / "incremental_load_demo.json").write_text(json.dumps(inc_check, indent=2), encoding="utf-8")

    # 4. Bronze Delta processing (from main batch)
    bronze_res = _run_stage("bronze_processing", lambda: run_bronze_processing(batch_id=batch_id))
    summary["stages"]["bronze"] = bronze_res
    if bronze_res:
        (evidence_dir / "bronze_tables_summary.json").write_text(json.dumps(bronze_res, indent=2), encoding="utf-8")

    # 5. Silver PySpark & Delta MERGE processing
    silver_res = _run_stage("silver_transformations", lambda: run_silver_processing(batch_id=batch_id, use_spark_trim=True))
    summary["stages"]["silver"] = {
        "spark_trim_used": silver_res["spark_trim_used"] if silver_res else False,
        "entity_metrics": silver_res["entity_metrics"] if silver_res else {},
    }

    # 6. Schema enforcement & controlled evolution demo
    schema_demo = _run_stage("schema_enforcement_demo", lambda: demonstrate_schema_enforcement_and_evolution(batch_id))
    summary["stages"]["schema_demo"] = schema_demo
    if schema_demo:
        (evidence_dir / "schema_enforcement_demo.json").write_text(json.dumps(schema_demo, indent=2), encoding="utf-8")

    # 7. CDC & SCD Type 2
    cdc_res = _run_stage("cdc_and_scd2_processing", lambda: run_cdc_processing())
    summary["stages"]["cdc_scd2"] = cdc_res
    if cdc_res:
        (evidence_dir / "cdc_scd2_results.json").write_text(json.dumps(cdc_res, indent=2, default=str), encoding="utf-8")

    # 8. Late-arriving billing corrections (before final Gold reconciliation)
    corr_res = _run_stage(
        "billing_corrections",
        lambda: apply_billing_corrections(batch_id=f"{batch_id}-CORR"),
    )
    summary["stages"]["billing_corrections"] = corr_res
    if corr_res:
        (evidence_dir / "billing_correction_results.json").write_text(json.dumps(corr_res, indent=2), encoding="utf-8")

    # 9. Data Quality Checks, Scorecard & Source-to-Target Reconciliation
    def _run_dq_and_recon():
        silver_root = resolve_path(cfg["paths"]["silver"])
        silver_dfs = {
            name: read_delta_table(silver_root / f"silver_{name}")
            for name in ("clinics", "patients", "appointments", "visits", "billing", "payments")
        }
        crit_checks = check_silver_invariants(silver_dfs)
        scorecard = build_quality_scorecard(batch_id, silver_res["entity_metrics"])
        scorecard.to_csv(evidence_dir / "data_quality_scorecard.csv", index=False)
        recon_pre = reconcile_counts_and_financials(silver_res["entity_metrics"], silver_dfs)
        gate = evaluate_publication_gate(crit_checks, recon_pre, batch_id)
        return {
            "critical_checks": crit_checks,
            "scorecard": scorecard.to_dict(orient="records"),
            "reconciliation": recon_pre,
            "publication_gate": gate,
            "silver_dfs": silver_dfs,
        }

    dq_res = _run_stage("quality_and_reconciliation", _run_dq_and_recon)
    gate_ok = bool(dq_res["publication_gate"]["publication_approved"]) if dq_res else True
    if dq_res:
        (evidence_dir / "dq_publication_gate.json").write_text(
            json.dumps(
                {k: v for k, v in dq_res.items() if k != "silver_dfs"},
                indent=2,
            ),
            encoding="utf-8",
        )
        summary["stages"]["quality_gate"] = dq_res["publication_gate"]

    # 10. Gold Publication (Gated!)
    gold_res = _run_stage("gold_publication", lambda: build_gold_tables(batch_id, publication_approved=gate_ok))
    summary["stages"]["gold"] = gold_res
    if gold_res and gold_res.get("published"):
        # Post-Gold financial reconciliation parity check
        gold_root = resolve_path(cfg["paths"]["gold"])
        gold_dfs = {"gold_monthly_revenue": read_delta_table(gold_root / "gold_monthly_revenue")}
        recon_post = reconcile_counts_and_financials(silver_res["entity_metrics"], dq_res["silver_dfs"], gold_dfs)
        (evidence_dir / "reconciliation_results.json").write_text(json.dumps(recon_post, indent=2), encoding="utf-8")
        summary["stages"]["post_gold_reconciliation"] = recon_post["overall_reconciled"]
        (evidence_dir / "gold_tables_summary.json").write_text(json.dumps(gold_res, indent=2), encoding="utf-8")

    # 11. SQL Serving & 7 Business Queries
    sql_load = _run_stage("sql_serving_load", lambda: load_gold_to_serving_db())
    sql_queries = _run_stage("sql_business_queries", lambda: execute_business_queries())
    summary["stages"]["sql_serving"] = {
        "tables_loaded": sql_load["tables_loaded"] if sql_load else {},
        "gold_sql_parity_verified": sql_queries["gold_sql_parity_verified"] if sql_queries else False,
    }

    # 12. Security & Masking Verification
    sec_res = _run_stage("security_validation", lambda: run_security_demonstration())
    summary["stages"]["security"] = sec_res
    if sec_res:
        (evidence_dir / "security_demonstration.json").write_text(json.dumps(sec_res, indent=2), encoding="utf-8")

    # 13. Freshness check
    fresh_res = _run_stage("freshness_monitoring", lambda: check_freshness())
    summary["stages"]["freshness"] = fresh_res
    if fresh_res:
        (evidence_dir / "freshness_report.json").write_text(json.dumps(fresh_res, indent=2), encoding="utf-8")

    # 14. Spark Optimization Benchmark
    if run_spark_benchmark:
        bench_res = _run_stage("spark_optimization_benchmark", lambda: run_spark_optimization_benchmark())
        summary["stages"]["spark_benchmark"] = bench_res

    stop_spark_session()
    summary["completed_at"] = datetime.utcnow().isoformat() + "Z"
    summary["stage_timings"] = stage_timings
    summary["status"] = "SUCCEEDED"

    (evidence_dir / "master_pipeline_summary.json").write_text(json.dumps(summary, indent=2, default=str), encoding="utf-8")
    logger.info(f"CareBridge Master Pipeline COMPLETED successfully | batch_id={batch_id}")
    return summary


if __name__ == "__main__":
    run_master_pipeline()
