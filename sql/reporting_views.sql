-- ============================================================================
-- CareBridge Analytical Reporting Views
-- ============================================================================

DROP VIEW IF EXISTS vw_clinic_executive_summary;
CREATE VIEW vw_clinic_executive_summary AS
SELECT
    clinic_id,
    clinic_name,
    city,
    region,
    total_appointments,
    completion_rate_pct,
    cancellation_rate_pct,
    no_show_rate_pct,
    total_visits,
    total_bills,
    ROUND(gross_revenue, 2) AS gross_revenue,
    ROUND(total_discounts, 2) AS total_discounts,
    ROUND(net_revenue, 2) AS net_revenue,
    ROUND(total_collected, 2) AS total_collected,
    collection_rate_pct,
    unpaid_bills,
    overpaid_bills
FROM gold_clinic_scorecard;

DROP VIEW IF EXISTS vw_billing_reconciliation_summary;
CREATE VIEW vw_billing_reconciliation_summary AS
SELECT
    reconciliation_status,
    COUNT(*) AS bill_count,
    ROUND(SUM(net_amount), 2) AS total_net_billed,
    ROUND(SUM(total_paid), 2) AS total_collected,
    ROUND(SUM(balance_due), 2) AS total_balance_due
FROM gold_billing_reconciliation
GROUP BY reconciliation_status;

DROP VIEW IF EXISTS vw_monthly_network_revenue;
CREATE VIEW vw_monthly_network_revenue AS
SELECT
    revenue_month,
    SUM(total_bills) AS total_bills,
    ROUND(SUM(gross_revenue), 2) AS gross_revenue,
    ROUND(SUM(total_discounts), 2) AS total_discounts,
    ROUND(SUM(net_revenue), 2) AS net_revenue
FROM gold_monthly_revenue
GROUP BY revenue_month
ORDER BY revenue_month;
