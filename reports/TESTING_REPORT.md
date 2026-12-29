# CareBridge Azure Lakehouse – Testing Report (18/18 PASSED)

- **Team Members:** Inja Lakshmi Sasidhar Reddy, Yekkaluri Anirudh, A.javeed Basha, Tejaswanth
- **Test Runner:** `python scripts/run_tests.py` (`pytest 8.3.5`, Python `3.10.0`)
- **Result:** **18 passed in 3.33s** (`0` failed, `0` skipped)
- **Raw Log:** [`reports/evidence/pytest_results.txt`](evidence/pytest_results.txt)

## Automated Test Suite Results

| # | Test File | Test Case | Status |
|---:|---|---|---|
| 1 | `tests/test_data_quality.py` | `test_validation_quarantines_invalid_financials_and_null_keys` | **PASSED** |
| 2 | `tests/test_data_quality.py` | `test_publication_gate_blocks_on_critical_failure` | **PASSED** |
| 3 | `tests/test_data_quality.py` | `test_pii_masking_and_rbac_denied` | **PASSED** |
| 4 | `tests/test_delta_merge.py` | `test_delta_merge_upsert_no_duplicates` | **PASSED** |
| 5 | `tests/test_delta_merge.py` | `test_delta_schema_enforcement_and_evolution` | **PASSED** |
| 6 | `tests/test_end_to_end.py` | `test_end_to_end_outputs_exist_and_are_valid` | **PASSED** |
| 7 | `tests/test_ingestion.py` | `test_full_and_incremental_ingestion` | **PASSED** |
| 8 | `tests/test_reconciliation.py` | `test_reconciliation_balanced_and_imbalanced` | **PASSED** |
| 9 | `tests/test_scd_type2.py` | `test_scd2_full_lifecycle_and_point_in_time` | **PASSED** |
| 10 | `tests/test_transformations.py` | `test_standardize_status_and_clinic_aliases` | **PASSED** |
| 11 | `tests/test_transformations.py` | `test_mixed_timestamp_parsing` | **PASSED** |
| 12 | `tests/test_transformations.py` | `test_deterministic_deduplication_prefers_latest` | **PASSED** |
| 13 | `failure_tests/test_duplicate_cdc.py` | `test_duplicate_cdc_delivery` | **PASSED** |
| 14 | `failure_tests/test_financial_mismatch.py` | `test_financial_mismatch` | **PASSED** |
| 15 | `failure_tests/test_out_of_order_updates.py` | `test_out_of_order_updates` | **PASSED** |
| 16 | `failure_tests/test_partial_failure.py` | `test_partial_pipeline_failure` | **PASSED** |
| 17 | `failure_tests/test_schema_drift.py` | `test_schema_drift` | **PASSED** |
| 18 | `failure_tests/test_watermark_failure.py` | `test_watermark_failure` | **PASSED** |

## Summary of Failure-Injection Scenarios (6/6 PASSED)
See full details and recovery actions in [`reports/failure_recovery_report.md`](failure_recovery_report.md) and [`reports/evidence/failure_drills_results.json`](evidence/failure_drills_results.json).
