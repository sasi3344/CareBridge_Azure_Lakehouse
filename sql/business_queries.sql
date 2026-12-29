-- ============================================================================
-- CareBridge Mission F: Seven Mandatory Business Analytical Queries
-- ============================================================================

-- QUERY 1: Daily appointments by clinic, city and booking channel
-- Purpose: Operational demand monitoring and channel mix analysis.
SELECT
    appointment_date,
    clinic_id,
    clinic_name,
    city,
    booking_channel,
    total_appointments,
    completed_count,
    cancelled_count,
    no_show_count
FROM gold_daily_appointments
ORDER BY appointment_date DESC, clinic_id, booking_channel
LIMIT 25;

-- QUERY 2: Appointment completion, cancellation and no-show rates by clinic
-- Purpose: Service quality benchmarking across network facilities.
SELECT
    clinic_id,
    clinic_name,
    city,
    region,
    total_appointments,
    completed_appointments,
    cancelled_appointments,
    no_show_appointments,
    completion_rate_pct,
    cancellation_rate_pct,
    no_show_rate_pct
FROM gold_clinic_performance
ORDER BY completion_rate_pct DESC;

-- QUERY 3: Monthly gross revenue, discounts and net revenue by clinic
-- Purpose: Financial trend reporting after late-arriving billing corrections.
SELECT
    revenue_month,
    clinic_id,
    clinic_name,
    city,
    total_bills,
    ROUND(gross_revenue, 2) AS gross_revenue,
    ROUND(total_discounts, 2) AS total_discounts,
    ROUND(net_revenue, 2) AS net_revenue
FROM gold_monthly_revenue
ORDER BY revenue_month DESC, net_revenue DESC
LIMIT 25;

-- QUERY 4: Billing and payment reconciliation (unpaid, partially paid, fully paid, overpaid)
-- Purpose: Accounts receivable leakage and overpayment detection.
SELECT
    reconciliation_status,
    COUNT(*) AS bill_count,
    ROUND(SUM(gross_amount), 2) AS gross_amount,
    ROUND(SUM(discount_amount), 2) AS discount_amount,
    ROUND(SUM(net_amount), 2) AS net_amount,
    ROUND(SUM(total_paid), 2) AS total_paid,
    ROUND(SUM(balance_due), 2) AS balance_due
FROM gold_billing_reconciliation
GROUP BY reconciliation_status
ORDER BY bill_count DESC;

-- QUERY 5: Patient visit frequency using synthetic patient identifiers (NO PII exposed)
-- Purpose: Identify high-utilization synthetic patient cohorts safely.
SELECT
    patient_id,
    total_visits,
    unique_clinics_visited,
    first_visit_date,
    last_visit_date
FROM gold_patient_visit_frequency
ORDER BY total_visits DESC, patient_id
LIMIT 20;

-- QUERY 6: Clinic operational scorecard combining appointment, visit, billing, and revenue metrics
-- Purpose: Single executive KPI view across all operational domains.
SELECT
    clinic_id,
    clinic_name,
    city,
    total_appointments,
    completion_rate_pct,
    total_visits,
    total_bills,
    ROUND(gross_revenue, 2) AS gross_revenue,
    ROUND(net_revenue, 2) AS net_revenue,
    ROUND(total_collected, 2) AS total_collected,
    collection_rate_pct,
    unpaid_bills,
    overpaid_bills
FROM vw_clinic_executive_summary
ORDER BY net_revenue DESC;

-- QUERY 7: Historical patient dimension lookup using SCD Type 2 effective dates
-- Purpose: Retrieve patient attributes valid on a specific historical date (2025-06-15).
SELECT
    patient_id,
    full_name_masked,
    city,
    source_system,
    effective_from,
    effective_to,
    current_flag,
    is_deleted,
    version_number
FROM vw_analytics_patients_safe
WHERE effective_from <= '2025-06-15 23:59:59'
  AND effective_to > '2025-06-15 23:59:59'
  AND patient_id IN ('PAT-00001', 'PAT-00002', 'PAT-00003')
ORDER BY patient_id;
