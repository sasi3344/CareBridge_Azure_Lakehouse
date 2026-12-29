# CareBridge Azure Lakehouse – Final Execution Report

- **Team Members:** Inja Lakshmi Sasidhar Reddy, Yekkaluri Anirudh, A.javeed Basha, Tejaswanth
- **Batch ID:** `BATCH-MAIN-20261229044941`
- **Execution Mode:** `local_simulation` (Azure CLI / subscription unavailable; real PySpark 4.2.0 + real Delta Lake 1.6.6 + SQLite 3 serving DB)
- **Master Pipeline Status:** **SUCCEEDED**
- **Failure-Injection Drills:** **6 / 6 PASSED**
- **Advanced Extensions (A–H):** **8 / 8 Completed**
- **Automated Pytest Suite:** **18 / 18 PASSED (3.33s)**

## Individual Contribution Report

| Team Member Name | Role | Modules / Tasks Owned | Verification Evidence |
|---|---|---|---|
| **Inja Lakshmi Sasidhar Reddy** | Data Engineer (Ingestion & PySpark/Delta) | `ingestion/generate_data.py`, `ingestion/metadata_loader.py`, `ingestion/incremental_ingestion.py`, `ingestion/watermark_manager.py`, `pyspark/bronze_processing.py`, `pyspark/silver_transformations.py`, `pyspark/gold_transformations.py`, `pyspark/standardization.py`, `pyspark/deduplication.py`, `pyspark/delta_merge.py`, `pyspark/performance_optimization.py` | `data_profiling_report.md`, `ingestion_results.json`, `incremental_load_demo.json`, `bronze_tables_summary.json`, `gold_tables_summary.json`, `spark_optimization_benchmark.json` |
| **Yekkaluri Anirudh** | Data Quality & Governance Lead | `quality/quality_checks.py`, `quality/quality_scorecard.py`, `quality/publication_gate.py`, `pyspark/data_validation.py`, `security/data_masking.py`, `security/access_control_design.md`, `security/key_vault_design.md`, `tests/` | `data_quality_scorecard.csv`, `dq_publication_gate.json`, `schema_enforcement_demo.json`, `security_demonstration.json`, `pytest_results.txt` |
| **A.javeed Basha** | SQL Serving & Analytics Lead | `sql/create_database.sql`, `sql/create_tables.sql`, `sql/reporting_views.sql`, `sql/security_views.sql`, `sql/business_queries.sql`, `sql/historical_queries.sql`, `sql/serving_loader.py`, `security/permissions.sql`, `dashboard/` | `sql_query_outputs.md`, `sql_query_summary.json`, `Q1_daily_appointments.csv` – `Q7_scd2_historical_lookup.csv` |
| **Tejaswanth** | CDC, Reliability & Ops Lead | `cdc/cdc_processor.py`, `cdc/scd_type2.py`, `cdc/delete_handler.py`, `cdc/billing_correction.py`, `quality/reconciliation.py`, `orchestration/`, `monitoring/`, `failure_tests/`, `extensions/` | `cdc_scd2_results.json`, `billing_correction_results.json`, `reconciliation_results.json`, `failure_drills_results.json`, `extensions_results.json`, `freshness_report.json`, `logs/alerts.jsonl` |

## 1. Synthetic Datasets Generated (Seed `20260808`)
| Dataset | Rows | Exact Dupes | PK Dupes | NULL/Empty Cells |
|---|---:|---:|---:|---:|
| `clinics.csv` | 12 | 0 | 0 | 0 |
| `patients.csv` | 3,568 | 0 | 67 | 86 |
| `appointments.csv` | 16,842 | 0 | 269 | 352 |
| `visits.csv` | 11,345 | 120 | 120 | 0 |
| `billing.csv` | 6,302 | 0 | 80 | 0 |
| `payments.csv` | 5,868 | 60 | 60 | 94 |
| `cdc_changes.json` | 166 | 7 | 7 | 0 |
| `billing_corrections_batch2.csv` | 15 | 0 | 0 | 0 |
| `lab_results.csv` | 500 | 0 | 0 | 0 |

## 2. Lakehouse Layer Row Counts
| Layer | Table | Row Count |
|---|---|---:|
| Bronze | `bronze_clinics` | 12 |
| Bronze | `bronze_patients` | 3,568 |
| Bronze | `bronze_appointments` | 16,842 |
| Bronze | `bronze_visits` | 11,345 |
| Bronze | `bronze_billing` | 6,302 |
| Bronze | `bronze_payments` | 5,868 |
| Bronze | `bronze_cdc_changes` | 166 |
| Silver | `silver_clinics` | 12 |
| Silver | `silver_patients` | 3,500 |
| Silver | `silver_appointments` | 16,512 |
| Silver | `silver_visits` | 11,200 |
| Silver | `silver_billing` | 6,200 |
| Silver | `silver_payments` | 5,800 |
| Silver SCD2 | `dim_patients_scd2` | 3,596 (3,525 current) |
| Silver SCD2 | `dim_clinics_scd2` | 15 (12 current) |
| Gold | `gold_daily_appointments` | 10,479 |
| Gold | `gold_clinic_performance` | 12 |
| Gold | `gold_monthly_revenue` | 142 |
| Gold | `gold_billing_reconciliation` | 6,200 |
| Gold | `gold_patient_visit_frequency` | 3,369 |
| Gold | `gold_clinic_scorecard` | 12 |

## 3. Incremental Ingestion Check
Re-running `metadata_driven_ingestion` immediately after committing watermarks verified exact incremental filtering:
- `patients`: read `3,568`, written `0` (watermark held at `2025-12-02 04:00:00`)
- `appointments`: read `16,842`, written `0` (watermark held at `2025-12-09 23:00:00`)
- `billing`: read `6,302`, written `0` (watermark held at `2025-12-27 13:10:00`)

## 4. CDC & SCD Type 2 Summary
- **Delete Strategy:** `soft_delete` (`is_deleted=True`, `deleted_at`, `deletion_reason`, closed SCD2 row).
- **Patients CDC:** 108 received → 25 inserted, 65 updated (new version), 6 soft-deleted, 7 duplicates skipped, 5 out-of-order skipped.
- **Clinics CDC:** 3 received → 2 updated, 1 soft-deleted.
- **Single Current Row Invariant:** Verified `True` for both `patient_id` (3,525/3,525) and `clinic_id` (12/12).
- **Sample History (`PAT-00001`):** v1 `Delhi` (`2025-02-05` to `2025-06-01`) → v2 `Mumbai` (`2025-06-01` to `2025-08-15`) → v3 `Bengaluru` (`2025-08-15` to `9999-12-31`, current). Point-in-time query on `2025-06-15` returned v2 (`Mumbai`).

## 5. Late-Arriving Billing Corrections
- Applied `15` corrections via Delta Lake ACID `MERGE` (`silver_billing` version `0 -> 1`).
- Row count unchanged: `6,200 -> 6,200` (**no double-counting**).
- Gross revenue: `30,999,680.13 -> 31,000,230.13` (delta `+550.00`).
- Net revenue: `28,398,632.27 -> 28,399,182.27` (expected delta `+550.00`, actual delta `+550.00`, **exact match**).

## 6. Performance Benchmarks & Extensions Highlights
- **PySpark Join Benchmark (16,512 appointments × 12 clinics):**
  - Baseline shuffle join: `2,237.20 ms`
  - Explicit broadcast join + cache fill: `1,819.38 ms`
  - Broadcast join (warm cache): `625.09 ms` (**3.58× speedup**)
- **Extension A (Onboarding):** `lab_results.csv` (500 rows) ingested via config only — zero code changes.
- **Extension B (Time Travel):** Restored version `0` over accidental bad version `1` (`restore_verified=True`).
- **Extension C (Native Delta CDF):** `silver_billing` CDF reported `6,200 insert`, `15 update_preimage`, `15 update_postimage`.
- **Extension D (OPTIMIZE & Z-ORDER):** Compacted `8` fragmented Parquet files (`20,960 B`) into `1` file (`3,400 B`), Z-Ordered by `clinic_id`.
- **Extension E (Lineage):** Traced `CLN-001` net revenue `2,284,037.42` Gold → Silver (498 bills) → Bronze (`6,302` rows, SHA-256 checksum) → `billing.csv`.
- **Extension G (Cost Comparison):** Full reload wrote `26,712` rows (`590.79 ms`) vs steady-state incremental `0` rows (`507.53 ms`, **100% write reduction**).
- **Extension H (Alerting):** Emitted all 4 alert scenarios to `logs/alerts.jsonl`.
