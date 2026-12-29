-- ============================================================================
-- CareBridge Security Views (PII Excluded / Masked for Analytics Role)
-- Excludes raw `full_name` and exact `date_of_birth`.
-- ============================================================================

DROP VIEW IF EXISTS vw_analytics_patients_safe;
CREATE VIEW vw_analytics_patients_safe AS
SELECT
    patient_id,
    full_name_masked,
    birth_year,
    city,
    registration_date,
    source_system,
    effective_from,
    effective_to,
    current_flag,
    is_deleted,
    version_number
FROM gold_dim_patients_scd2;

DROP VIEW IF EXISTS vw_analytics_patient_visits_deidentified;
CREATE VIEW vw_analytics_patient_visits_deidentified AS
SELECT
    patient_id,
    total_visits,
    unique_clinics_visited,
    first_visit_date,
    last_visit_date
FROM gold_patient_visit_frequency;
