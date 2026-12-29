# CareBridge Azure Lakehouse – Output & Visual Evidence Gallery

- **Team Members:** Inja Lakshmi Sasidhar Reddy, Yekkaluri Anirudh, A.javeed Basha, Tejaswanth
- **Batch ID:** `BATCH-MAIN-20261229044941`

> Note: Charts below are generated programmatically from real pipeline outputs in `reports/evidence/` via [`scripts/generate_visuals.py`](../scripts/generate_visuals.py).

## 1. Architecture Overview
![CareBridge Architecture](architecture_diagram.png)

## 2. Clinic Appointment Performance (Gold Layer – Query 2)
![Clinic Performance](charts/clinic_performance_chart.png)

## 3. Billing & Payment Reconciliation (Gold Layer – Query 4)
![Billing Reconciliation](charts/billing_reconciliation_chart.png)

## 4. PySpark Optimization & Delta Lake Small-File Compaction
![Spark and Delta Optimization](charts/spark_and_delta_optimization.png)

## 5. Key Verified Text Evidence
- **SQL Query Outputs (Q1–Q7):** [`reports/evidence/sql_query_outputs.md`](../reports/evidence/sql_query_outputs.md)
- **Data Quality Scorecard:** [`reports/evidence/data_quality_scorecard.csv`](../reports/evidence/data_quality_scorecard.csv)
- **CDC & SCD Type 2 History:** [`reports/evidence/cdc_scd2_results.json`](../reports/evidence/cdc_scd2_results.json)
- **Late Billing Corrections:** [`reports/evidence/billing_correction_results.json`](../reports/evidence/billing_correction_results.json)
- **Failure-Injection Drills (6/6):** [`reports/evidence/failure_drills_results.json`](../reports/evidence/failure_drills_results.json)
- **Native Delta CDF & Extensions (A–H):** [`reports/evidence/extensions_results.json`](../reports/evidence/extensions_results.json)
- **Pytest Output (18/18 PASSED):** [`reports/evidence/pytest_results.txt`](../reports/evidence/pytest_results.txt)
