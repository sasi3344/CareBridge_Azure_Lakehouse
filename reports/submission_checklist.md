# CareBridge Hackathon Submission Checklist

- **Team Members:** Inja Lakshmi Sasidhar Reddy, Yekkaluri Anirudh, A.javeed Basha, Tejaswanth

| Requirement | Status | Evidence / File |
|---|---|---|
| 7 synthetic datasets generated at target scale (15k+ appts, 10k+ visits, 5k+ billing/payments) | [x] DONE | `reports/evidence/data_profiling_report.md` |
| Mission A: ADLS Gen2 zone layout + immutable raw + SHA-256 checksum + partition justification | [x] DONE | `data/`, `reports/architecture_documentation.md` |
| Mission B: Reusable parameterized metadata-driven ingestion (full + incremental + retries + ADF JSON) | [x] DONE | `ingestion/incremental_ingestion.py`, `config/adf_designs/` |
| Mission C: PySpark + real Delta Lake Bronze/Silver/Gold + MERGE + schema enforcement/evolution + quarantine + optimization benchmark | [x] DONE | `pyspark/*.py`, `reports/evidence/spark_optimization_benchmark.json` |
| Mission D: CDC INSERT/UPDATE/DELETE + SCD Type 2 + soft delete + late billing correction without double-counting | [x] DONE | `cdc/*.py`, `reports/evidence/cdc_scd2_results.json`, `reports/evidence/billing_correction_results.json` |
| Mission E: Critical/warning DQ rules + scorecard + reconciliation + Gold publication gate | [x] DONE | `quality/*.py`, `reports/evidence/data_quality_scorecard.csv`, `reports/evidence/reconciliation_results.json` |
| Mission F: SQL serving DB + reporting views + 7 executable business queries validated against Gold | [x] DONE | `sql/*.sql`, `reports/evidence/sql_query_outputs.md`, `Q1..Q7.csv` |
| Mission G: INGESTION / TRANSFORMATION / ANALYTICS RBAC + PII masking + denied-access simulation + Key Vault/Entra/Unity Catalog docs | [x] DONE | `security/*`, `reports/evidence/security_demonstration.json` |
| All 6 mandatory failure-injection & recovery drills executed | [x] DONE | `failure_tests/*.py`, `reports/evidence/failure_drills_results.json` |
| All 8 advanced extensions (A–H) implemented | [x] DONE | `extensions/*`, `reports/evidence/extensions_results.json` |
| Single-command master runner (`python scripts/run_all.py`) | [x] DONE | `scripts/run_all.py`, `orchestration/master_pipeline.py` |
| Automated pytest suite passing (positive + negative + e2e) | [x] DONE | `tests/*.py`, `reports/evidence/pytest_results.txt` (18/18 passed) |
| Deployed vs simulated Azure components clearly distinguished | [x] DONE | `reports/architecture_documentation.md`, `README.md` |

## Individual Contribution Report

| Team Member Name | Role | Modules / Tasks Owned | Verification Evidence |
|---|---|---|---|
| **Inja Lakshmi Sasidhar Reddy** | Data Engineer (Ingestion & PySpark/Delta) | `ingestion/`, `pyspark/` (Bronze/Silver/Gold, standardization, dedup, Delta MERGE, benchmark) | `data_profiling_report.md`, `ingestion_results.json`, `incremental_load_demo.json`, `bronze_tables_summary.json`, `gold_tables_summary.json`, `spark_optimization_benchmark.json` |
| **Yekkaluri Anirudh** | Data Quality & Governance Lead | `quality/quality_checks.py`, `quality/quality_scorecard.py`, `quality/publication_gate.py`, `pyspark/data_validation.py`, `security/data_masking.py`, `security/*.md`, `tests/` | `data_quality_scorecard.csv`, `dq_publication_gate.json`, `schema_enforcement_demo.json`, `security_demonstration.json`, `pytest_results.txt` |
| **A.javeed Basha** | SQL Serving & Analytics Lead | `sql/*.sql`, `sql/serving_loader.py`, `security/permissions.sql`, `dashboard/` | `sql_query_outputs.md`, `sql_query_summary.json`, `Q1_daily_appointments.csv` – `Q7_scd2_historical_lookup.csv` |
| **Tejaswanth** | CDC, Reliability & Ops Lead | `cdc/`, `quality/reconciliation.py`, `orchestration/`, `monitoring/`, `failure_tests/`, `extensions/` | `cdc_scd2_results.json`, `billing_correction_results.json`, `reconciliation_results.json`, `failure_drills_results.json`, `extensions_results.json`, `freshness_report.json`, `logs/alerts.jsonl` |
