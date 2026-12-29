# CareBridge Data Quality Report

- **Team Members:** Inja Lakshmi Sasidhar Reddy, Yekkaluri Anirudh, A.javeed Basha, Tejaswanth
- **Batch ID:** `BATCH-MAIN-20261229044941`
- **Publication Gate Decision:** **APPROVED** (all critical Silver invariants passed + reconciliation balanced)

## Dataset-Level Quality Scorecard
Source: [`reports/evidence/data_quality_scorecard.csv`](evidence/data_quality_scorecard.csv)

| Dataset | Total | Accepted | Quarantined | Dupes Deduped | Late-Arriving | Unusual Status | Optional NULL | Acceptance Rate | Status |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---|
| `clinics` | 12 | 12 | 0 | 0 | 0 | 0 | 0 | 100.00% | `PASS` |
| `patients` | 3,568 | 3,500 | 8 | 60 | 0 | 0 | 77 | 99.77% | `PASS_WITH_QUARANTINE` |
| `appointments` | 16,842 | 16,512 | 80 | 250 | 1,193 | 27 | 325 | 99.52% | `PASS_WITH_QUARANTINE` |
| `visits` | 11,345 | 11,200 | 25 | 120 | 0 | 0 | 0 | 99.78% | `PASS_WITH_QUARANTINE` |
| `billing` | 6,302 | 6,200 | 22 | 80 | 375 | 0 | 0 | 99.65% | `PASS_WITH_QUARANTINE` |
| `payments` | 5,868 | 5,800 | 8 | 60 | 0 | 0 | 93 | 99.86% | `PASS_WITH_QUARANTINE` |

## Quarantine Design
Every rejected record is isolated under `data/quarantine/source=<dataset>/batch_id=<batch_id>/rejected_records.csv` containing:
- `dataset_name`, `business_key`, `rejection_reason`, `source_file`, `batch_id`, `rejected_at`, `original_record_json`.

## Schema Enforcement & Controlled Evolution
Verified in [`reports/evidence/schema_enforcement_demo.json`](evidence/schema_enforcement_demo.json):
- Default append with unexpected column `accreditation_level` **BLOCKED**: `Cannot cast schema, number of fields does not match: 4 vs 3`.
- Explicit append with `schema_mode="merge"` **SUCCEEDED** (version `1`, `2` rows).
