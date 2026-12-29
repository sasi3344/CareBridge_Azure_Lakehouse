# CareBridge – Enterprise Azure Lakehouse, Incremental Integration & Historical Analytics

A complete, executable, tested end-to-end data engineering solution built for the **Day 08 Azure Data Engineering Hackathon**.

## Individual Contribution Report

| Team Member Name | Role | Modules / Tasks Owned | Verification Evidence |
|---|---|---|---|
| **Inja Lakshmi Sasidhar Reddy** | Data Engineer (Ingestion & PySpark/Delta) | `ingestion/generate_data.py`, `ingestion/metadata_loader.py`, `ingestion/incremental_ingestion.py`, `ingestion/watermark_manager.py`, `pyspark/bronze_processing.py`, `pyspark/silver_transformations.py`, `pyspark/gold_transformations.py`, `pyspark/standardization.py`, `pyspark/deduplication.py`, `pyspark/delta_merge.py`, `pyspark/performance_optimization.py` | `data_profiling_report.md`, `ingestion_results.json`, `incremental_load_demo.json`, `bronze_tables_summary.json`, `gold_tables_summary.json`, `spark_optimization_benchmark.json` |
| **Yekkaluri Anirudh** | Data Quality & Governance Lead | `quality/quality_checks.py`, `quality/quality_scorecard.py`, `quality/publication_gate.py`, `pyspark/data_validation.py`, `security/data_masking.py`, `security/access_control_design.md`, `security/key_vault_design.md`, `tests/` | `data_quality_scorecard.csv`, `dq_publication_gate.json`, `schema_enforcement_demo.json`, `security_demonstration.json`, `pytest_results.txt` |
| **A.javeed Basha** | SQL Serving & Analytics Lead | `sql/create_database.sql`, `sql/create_tables.sql`, `sql/reporting_views.sql`, `sql/security_views.sql`, `sql/business_queries.sql`, `sql/historical_queries.sql`, `sql/serving_loader.py`, `security/permissions.sql`, `dashboard/` | `sql_query_outputs.md`, `sql_query_summary.json`, `Q1_daily_appointments.csv` – `Q7_scd2_historical_lookup.csv` |
| **Tejaswanth** | CDC, Reliability & Ops Lead | `cdc/cdc_processor.py`, `cdc/scd_type2.py`, `cdc/delete_handler.py`, `cdc/billing_correction.py`, `quality/reconciliation.py`, `orchestration/`, `monitoring/`, `failure_tests/`, `extensions/` | `cdc_scd2_results.json`, `billing_correction_results.json`, `reconciliation_results.json`, `failure_drills_results.json`, `extensions_results.json`, `freshness_report.json`, `logs/alerts.jsonl` |

> [!IMPORTANT]
> **Synthetic Data & Deployment Transparency:** All datasets are 100% synthetic (deterministic seed `20260808`). No real patient information or credentials exist anywhere in this repository. Because Azure CLI (`az`) / subscription access is not available in this local environment, **zero Azure cloud resources are claimed as deployed** — see [Deployed vs. Simulated Matrix](reports/architecture_documentation.md#1-deployed-vs-locally-simulated-components). This is a training hackathon project, **not** a production healthcare compliance certification.

## Required Submission Links

| Deliverable | GitHub Link |
|---|---|
| **Project Folder (Repo Root)** | https://github.com/sasi3344/CareBridge_Azure_Lakehouse |
| **Project Report** | https://github.com/sasi3344/CareBridge_Azure_Lakehouse/blob/main/reports/execution_report.md |
| **Architecture Diagram (Mermaid + PNG)** | https://github.com/sasi3344/CareBridge_Azure_Lakehouse/blob/main/docs/ARCHITECTURE_DIAGRAM.md |
| **Architecture Diagram (PNG Image)** | https://github.com/sasi3344/CareBridge_Azure_Lakehouse/blob/main/docs/architecture_diagram.png |
| **Output & Evidence Gallery** | https://github.com/sasi3344/CareBridge_Azure_Lakehouse/blob/main/docs/OUTPUT_GALLERY.md |
| **Testing Report (18/18 PASSED)** | https://github.com/sasi3344/CareBridge_Azure_Lakehouse/blob/main/reports/TESTING_REPORT.md |

## Key Results at a Glance
- **Master Pipeline (`BATCH-MAIN-20261229044941`):** `SUCCEEDED`
- **Scale Processed:** `16,842` appointments, `11,345` visits, `6,302` bills, `5,868` payments, `3,568` patients, `12` clinics, `166` CDC events (`44,103` Bronze rows total)
- **Source-to-Target Reconciliation:** `count_variance = 0` on all 6 tabular entities; net revenue parity `28,399,182.27` across Silver, Gold, and SQL Serving (`variance = 0.00`)
- **Late Billing Corrections:** `15` corrections merged in place via Delta Lake `MERGE` (`6,200 -> 6,200` rows, exact delta `+550.00`, zero double-counting)
- **SCD Type 2:** `dim_patients_scd2` (`3,596` history rows, `3,525` current) & `dim_clinics_scd2` (`15` history rows, `12` current); single-current-row invariant verified `True`
- **PySpark Optimization:** Broadcast join + caching achieved **3.58× speedup** (`2,237.20 ms -> 625.09 ms`)
- **Failure-Injection Drills:** **6 / 6 PASSED**
- **Advanced Extensions (A–H):** **8 / 8 Completed** (including real Delta Time Travel, native Delta Change Data Feed, and `OPTIMIZE` + `Z-ORDER`)
- **Automated Tests (`pytest`):** **18 / 18 PASSED**

## Quickstart

### 1. Setup & Environment Validation
```powershell
cd CareBridge_Azure_Lakehouse
pip install -r requirements.txt
python scripts/setup.py
```

### 2. Run the Complete End-to-End Project
```powershell
python scripts/run_all.py
```
This single command executes:
1. Synthetic data generation + data dictionary & profiling report
2. Metadata-driven ingestion (full + incremental watermark check)
3. Bronze Delta Lake tables (immutable original files + SHA-256 checksums)
4. PySpark standardization, deterministic deduplication, validation & quarantine routing
5. Real Delta Lake ACID `MERGE`, schema enforcement & evolution demo
6. CDC (`INSERT`, `UPDATE`, soft `DELETE`) + SCD Type 2 history tables
7. Late-arriving billing corrections without double-counting
8. Data quality scorecard, source-to-target reconciliation & Gold publication gate
9. Gold analytical Delta tables + SQLite serving database + all 7 business queries
10. PII masking, RBAC denied-access checks, freshness monitoring & Spark benchmark
11. All 6 failure-injection & recovery drills
12. All 8 advanced extensions (A–H)

### 3. Run the Automated Test Suite
```powershell
python scripts/run_tests.py
```

### 4. Reset Runtime Zones (Clean Re-run)
```powershell
python scripts/reset_project.py
```

## Architecture & Directory Structure
See full Mermaid diagrams in [reports/architecture_documentation.md](reports/architecture_documentation.md).

- `config/` — YAML/JSON configs (`project_config.yaml`, `source_metadata.json`, `environment_{dev,test,prod}.yaml`, `data_quality_rules.yaml`, `adf_designs/*.json`)
- `ingestion/` — Synthetic data generator, watermark manager, audit logger, reusable metadata-driven ingestion engine
- `pyspark/` — SparkSession factory (Java 21 configured), Bronze/Silver/Gold processing, standardization, deterministic dedup, validation/quarantine, real Delta Lake `MERGE`, Spark join/cache benchmark
- `cdc/` — CDC processor, SCD Type 2 engine, soft-delete handler, late billing correction merger
- `quality/` — Critical/warning DQ checks, count & financial reconciliation, scorecard builder, Gold publication gate
- `sql/` — Azure SQL DDL, reporting views, security views, 7 business queries, historical SCD2 queries, SQLite serving loader
- `security/` — PII masking & RBAC simulator, Azure SQL/Unity Catalog SQL permissions, Entra ID/ACL/Key Vault design docs
- `monitoring/` — Run metadata, metrics aggregator, freshness SLA monitor, automated alerting (`logs/alerts.jsonl`)
- `orchestration/` — Master pipeline, checkpoint recovery manager, retry handler
- `failure_tests/` — All 6 mandatory failure-injection & recovery drill scripts
- `extensions/` — Extensions A–H (onboarding, Time Travel, native CDF, OPTIMIZE/Z-ORDER, lineage, deployment strategy, cost comparison, alerting)
- `dashboard/` — Power BI / Databricks SQL dashboard queries & setup instructions
- `tests/` — Pytest unit, integration, and end-to-end validation suite
- `reports/` — Final Markdown reports & `reports/evidence/` artifacts

## Key Reports & Evidence
- [Execution Report](reports/execution_report.md)
- [Architecture Documentation (Mermaid)](reports/architecture_documentation.md)
- [Data Quality Report](reports/data_quality_report.md)
- [Reconciliation Report](reports/reconciliation_report.md)
- [Failure Recovery Report](reports/failure_recovery_report.md)
- [Submission Checklist](reports/submission_checklist.md)
- [SQL Query Outputs (Q1–Q7)](reports/evidence/sql_query_outputs.md)
- [Data Dictionary](reports/evidence/data_dictionary.md)
- [Pytest Results](reports/evidence/pytest_results.txt)
