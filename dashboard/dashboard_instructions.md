# CareBridge Executive Dashboard Instructions

Connect Power BI Desktop or Databricks SQL Dashboard to the curated serving layer:
- **Local mode:** Connect via SQLite ODBC driver to `data/gold/carebridge_serving.db` (or import the exported CSVs in `reports/evidence/Q*.csv`).
- **Azure deployment mode:** Connect via Microsoft Entra ID (DirectQuery or Import) to `sql-carebridge-prod.database.windows.net` → `CareBridgeAnalytics` using the `grp-carebridge-analytics` read-only role.

Recommended visual pages:
1. **Executive Overview:** KPI cards (`total_appointments`, `total_visits`, `net_revenue`, `collection_rate_pct`) + Monthly Net Revenue line chart (`vw_monthly_network_revenue`).
2. **Clinic Performance:** Clustered bar chart comparing completion, cancellation, and no-show rates (`gold_clinic_performance`).
3. **Financial Reconciliation:** Donut + matrix chart of `UNPAID`, `PARTIALLY_PAID`, `FULLY_PAID`, and `OVERPAID` bills (`vw_billing_reconciliation_summary`).
4. **Patient Engagement (De-Identified):** Histogram of visit frequency using synthetic `patient_id` only (`vw_analytics_patient_visits_deidentified`). **Zero PII exposed.**
