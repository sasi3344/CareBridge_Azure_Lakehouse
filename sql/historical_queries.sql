-- ============================================================================
-- CareBridge Historical SCD Type 2 Point-in-Time Queries (Mission D + F)
-- ============================================================================

-- Full version history for flagship tracked patient PAT-00001 (masked)
SELECT
    patient_id,
    full_name_masked,
    city,
    effective_from,
    effective_to,
    current_flag,
    is_deleted,
    last_source_sequence,
    version_number
FROM vw_analytics_patients_safe
WHERE patient_id = 'PAT-00001'
ORDER BY version_number;

-- Point-in-time clinic lookup as of 2025-07-15
SELECT
    clinic_id,
    clinic_name,
    city,
    region,
    active_flag,
    effective_from,
    effective_to,
    current_flag,
    is_deleted,
    version_number
FROM gold_dim_clinics_scd2
WHERE effective_from <= '2025-07-15 23:59:59'
  AND effective_to > '2025-07-15 23:59:59'
ORDER BY clinic_id;

-- Verify single current row invariant per patient
SELECT
    patient_id,
    COUNT(*) AS current_row_count
FROM gold_dim_patients_scd2
WHERE LOWER(current_flag) = 'true'
GROUP BY patient_id
HAVING COUNT(*) > 1;
