-- ============================================================================
-- CareBridge Executive Dashboard SQL Queries (Power BI / Databricks SQL Ready)
-- ============================================================================

-- KPI 1: Network Summary Cards
SELECT
    SUM(total_appointments) AS total_appointments,
    SUM(total_visits) AS total_visits,
    SUM(total_bills) AS total_bills,
    ROUND(SUM(gross_revenue), 2) AS gross_revenue,
    ROUND(SUM(total_discounts), 2) AS total_discounts,
    ROUND(SUM(net_revenue), 2) AS net_revenue,
    ROUND(SUM(total_collected), 2) AS total_collected
FROM gold_clinic_scorecard;

-- Chart 2: Monthly Revenue Trend
SELECT * FROM vw_monthly_network_revenue;

-- Chart 3: Appointment Outcome Mix by Clinic
SELECT clinic_name, city, completion_rate_pct, cancellation_rate_pct, no_show_rate_pct
FROM gold_clinic_performance
ORDER BY completion_rate_pct DESC;

-- Chart 4: Billing & Payment Reconciliation Breakdown
SELECT * FROM vw_billing_reconciliation_summary;
