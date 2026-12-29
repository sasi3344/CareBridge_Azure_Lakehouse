-- ============================================================================
-- CareBridge Serving Layer Tables (Compatible with SQLite & Azure SQL)
-- ============================================================================

CREATE TABLE IF NOT EXISTS gold_daily_appointments (
    appointment_date TEXT NOT NULL,
    clinic_id TEXT NOT NULL,
    clinic_name TEXT,
    city TEXT,
    booking_channel TEXT,
    total_appointments INTEGER,
    completed_count INTEGER,
    cancelled_count INTEGER,
    no_show_count INTEGER,
    scheduled_count INTEGER,
    _published_batch_id TEXT
);

CREATE TABLE IF NOT EXISTS gold_clinic_performance (
    clinic_id TEXT PRIMARY KEY,
    clinic_name TEXT,
    city TEXT,
    region TEXT,
    total_appointments INTEGER,
    completed_appointments INTEGER,
    cancelled_appointments INTEGER,
    no_show_appointments INTEGER,
    completion_rate_pct REAL,
    cancellation_rate_pct REAL,
    no_show_rate_pct REAL,
    _published_batch_id TEXT
);

CREATE TABLE IF NOT EXISTS gold_monthly_revenue (
    revenue_month TEXT NOT NULL,
    clinic_id TEXT NOT NULL,
    clinic_name TEXT,
    city TEXT,
    total_bills INTEGER,
    gross_revenue REAL,
    total_discounts REAL,
    net_revenue REAL,
    _published_batch_id TEXT
);

CREATE TABLE IF NOT EXISTS gold_billing_reconciliation (
    bill_id TEXT PRIMARY KEY,
    visit_id TEXT,
    bill_date TEXT,
    gross_amount REAL,
    discount_amount REAL,
    net_amount REAL,
    bill_status TEXT,
    updated_at TEXT,
    clinic_id TEXT,
    patient_id TEXT,
    total_paid REAL,
    payment_count INTEGER,
    balance_due REAL,
    reconciliation_status TEXT,
    _published_batch_id TEXT
);

CREATE TABLE IF NOT EXISTS gold_patient_visit_frequency (
    patient_id TEXT PRIMARY KEY,
    total_visits INTEGER,
    unique_clinics_visited INTEGER,
    first_visit_date TEXT,
    last_visit_date TEXT,
    _published_batch_id TEXT
);

CREATE TABLE IF NOT EXISTS gold_clinic_scorecard (
    clinic_id TEXT PRIMARY KEY,
    clinic_name TEXT,
    city TEXT,
    region TEXT,
    total_appointments INTEGER,
    completed_appointments INTEGER,
    cancelled_appointments INTEGER,
    no_show_appointments INTEGER,
    completion_rate_pct REAL,
    cancellation_rate_pct REAL,
    no_show_rate_pct REAL,
    total_visits INTEGER,
    completed_visits INTEGER,
    total_bills INTEGER,
    gross_revenue REAL,
    total_discounts REAL,
    net_revenue REAL,
    total_collected REAL,
    unpaid_bills INTEGER,
    overpaid_bills INTEGER,
    collection_rate_pct REAL,
    _published_batch_id TEXT
);

CREATE TABLE IF NOT EXISTS gold_dim_patients_scd2 (
    patient_id TEXT NOT NULL,
    full_name_masked TEXT,
    birth_year TEXT,
    city TEXT,
    registration_date TEXT,
    source_system TEXT,
    effective_from TEXT NOT NULL,
    effective_to TEXT NOT NULL,
    current_flag TEXT,
    is_deleted TEXT,
    deleted_at TEXT,
    deletion_reason TEXT,
    last_source_sequence INTEGER,
    record_hash TEXT,
    version_number INTEGER
);

CREATE TABLE IF NOT EXISTS gold_dim_clinics_scd2 (
    clinic_id TEXT NOT NULL,
    clinic_name TEXT,
    city TEXT,
    region TEXT,
    active_flag TEXT,
    effective_from TEXT NOT NULL,
    effective_to TEXT NOT NULL,
    current_flag TEXT,
    is_deleted TEXT,
    deleted_at TEXT,
    deletion_reason TEXT,
    last_source_sequence INTEGER,
    record_hash TEXT,
    version_number INTEGER
);
