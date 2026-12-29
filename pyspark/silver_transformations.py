"""Silver Layer PySpark & Delta Lake Transformations (Mission C).

Reads Bronze Delta tables, executes:
  - PySpark SQL column standardization & trimming check
  - Canonical timestamp parsing, status code mapping, clinic alias normalization
  - Deterministic deduplication (source_sequence -> updated_at -> tie-breaker)
  - Critical & warning data quality validation
  - Quarantine routing for rejected records
  - Real Delta Lake ACID MERGE into Silver Delta tables
  - Schema enforcement & controlled schema evolution demonstration
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from pyspark.data_validation import validate_entity, write_quarantine
from pyspark.deduplication import deduplicate_deterministic
from pyspark.delta_merge import merge_delta_table, read_delta_table, write_delta_table
from pyspark.spark_session import get_spark_session
from pyspark.standardization import (
    parse_mixed_timestamp,
    standardize_clinic_id,
    standardize_column_names,
    standardize_status,
)
from utils.config_loader import get_project_config, resolve_path


def _add_month_partition(df: pd.DataFrame, ts_col: str, part_col: str) -> pd.DataFrame:
    out = df.copy()
    if ts_col in out.columns:
        dt = pd.to_datetime(out[ts_col], format="mixed", errors="coerce")
        out[part_col] = dt.dt.strftime("%Y-%m").fillna("UNKNOWN")
    else:
        out[part_col] = "UNKNOWN"
    return out


def _clean_with_spark_trim(df: pd.DataFrame, spark) -> pd.DataFrame:
    """Demonstrate real PySpark DataFrame transformation on string trimming & case hygiene."""
    if df.empty or spark is None:
        return df
    from pyspark.sql import functions as F

    # Only run Spark trimming on core datasets (safe conversion for large tables)
    work = df.copy().fillna("").astype(str)
    sdf = spark.createDataFrame(work)
    for col in sdf.columns:
        if not col.startswith("_"):
            sdf = sdf.withColumn(col, F.trim(F.col(col)))
    return sdf.toPandas()


def _transform_clinics(df: pd.DataFrame, batch_id: str) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    df = standardize_column_names(df)
    df["clinic_id"], mapped_cln = standardize_clinic_id(df["clinic_id"])
    df["clinic_name"] = df["clinic_name"].astype(str).str.strip()
    df["city"] = df["city"].astype(str).str.strip()
    df["region"] = df["region"].astype(str).str.strip().str.title()
    df["active_flag"] = df["active_flag"].astype(str).str.strip().str.upper().map(lambda x: "Y" if x in ("Y", "YES", "TRUE", "1") else "N")
    raw_count = len(df)
    df, dupes = deduplicate_deterministic(df, ["clinic_id"])
    valid_df, q_df, metrics = validate_entity("clinics", df, "clinic_id", batch_id)
    metrics.update({"total_records": raw_count, "duplicate_records": dupes, "clinic_aliases_normalized": mapped_cln})
    return valid_df, q_df, metrics


def _transform_patients(df: pd.DataFrame, batch_id: str) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    df = standardize_column_names(df)
    df["patient_id"] = df["patient_id"].astype(str).str.strip().str.upper()
    df["full_name"] = df["full_name"].astype(str).str.strip()
    df["date_of_birth"], _ = parse_mixed_timestamp(df["date_of_birth"])
    df["date_of_birth"] = df["date_of_birth"].apply(lambda x: x[:10] if isinstance(x, str) else None)
    df["registration_date"], _ = parse_mixed_timestamp(df["registration_date"])
    df["registration_date"] = df["registration_date"].apply(lambda x: x[:10] if isinstance(x, str) else None)
    df["updated_at"], _ = parse_mixed_timestamp(df["updated_at"])
    df["city"] = df["city"].replace("", None)
    df["source_system"] = df["source_system"].astype(str).str.strip().str.upper()
    raw_count = len(df)
    df, dupes = deduplicate_deterministic(df, ["patient_id"], updated_col="updated_at")
    valid_df, q_df, metrics = validate_entity(
        "patients", df, "patient_id", batch_id,
        mandatory_ts_cols=["registration_date", "updated_at"],
    )
    metrics.update({"total_records": raw_count, "duplicate_records": dupes})
    return valid_df, q_df, metrics


def _transform_appointments(
    df: pd.DataFrame, batch_id: str, valid_clinics: set, valid_patients: set
) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    df = standardize_column_names(df)
    df["appointment_id"] = df["appointment_id"].astype(str).str.strip().str.upper()
    df["patient_id"] = df["patient_id"].astype(str).str.strip().str.upper()
    df["clinic_id"], mapped_cln = standardize_clinic_id(df["clinic_id"])
    df["appointment_datetime"], _ = parse_mixed_timestamp(df["appointment_datetime"])
    df["updated_at"], _ = parse_mixed_timestamp(df["updated_at"])
    df["appointment_status"], unusual = standardize_status(df["appointment_status"], "appointment_status")
    df["booking_channel"] = df["booking_channel"].astype(str).str.strip().str.upper().replace("", None)
    raw_count = len(df)
    df, dupes = deduplicate_deterministic(df, ["appointment_id"], updated_col="updated_at")
    valid_df, q_df, metrics = validate_entity(
        "appointments", df, "appointment_id", batch_id,
        mandatory_ts_cols=["appointment_datetime", "updated_at"],
        valid_clinic_ids=valid_clinics,
        valid_patient_ids=valid_patients,
        status_col="appointment_status",
        event_ts_col="appointment_datetime",
        updated_ts_col="updated_at",
    )
    valid_df = _add_month_partition(valid_df, "appointment_datetime", "appointment_month")
    metrics.update({"total_records": raw_count, "duplicate_records": dupes, "clinic_aliases_normalized": mapped_cln, "raw_unusual_status_count": unusual})
    return valid_df, q_df, metrics


def _transform_visits(
    df: pd.DataFrame, batch_id: str, valid_clinics: set, valid_patients: set, valid_appts: set
) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    df = standardize_column_names(df)
    df["visit_id"] = df["visit_id"].astype(str).str.strip().str.upper()
    df["appointment_id"] = df["appointment_id"].astype(str).str.strip().str.upper()
    df["patient_id"] = df["patient_id"].astype(str).str.strip().str.upper()
    df["clinic_id"], mapped_cln = standardize_clinic_id(df["clinic_id"])
    df["visit_datetime"], _ = parse_mixed_timestamp(df["visit_datetime"])
    df["visit_type"] = df["visit_type"].astype(str).str.strip().str.upper()
    df["visit_status"], unusual = standardize_status(df["visit_status"], "visit_status")
    raw_count = len(df)
    df, dupes = deduplicate_deterministic(df, ["visit_id"], updated_col="visit_datetime")
    valid_df, q_df, metrics = validate_entity(
        "visits", df, "visit_id", batch_id,
        mandatory_ts_cols=["visit_datetime"],
        valid_clinic_ids=valid_clinics,
        valid_patient_ids=valid_patients,
        valid_appointment_ids=valid_appts,
        status_col="visit_status",
    )
    valid_df = _add_month_partition(valid_df, "visit_datetime", "visit_month")
    metrics.update({"total_records": raw_count, "duplicate_records": dupes, "clinic_aliases_normalized": mapped_cln, "raw_unusual_status_count": unusual})
    return valid_df, q_df, metrics


def _transform_billing(
    df: pd.DataFrame, batch_id: str, valid_visits: set
) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    df = standardize_column_names(df)
    df["bill_id"] = df["bill_id"].astype(str).str.strip().str.upper()
    df["visit_id"] = df["visit_id"].astype(str).str.strip().str.upper()
    df["bill_date"], _ = parse_mixed_timestamp(df["bill_date"])
    df["bill_date"] = df["bill_date"].apply(lambda x: x[:10] if isinstance(x, str) else None)
    df["updated_at"], _ = parse_mixed_timestamp(df["updated_at"])
    for c in ("gross_amount", "discount_amount", "net_amount"):
        df[c] = pd.to_numeric(df[c], errors="coerce").round(2)
    df["bill_status"], unusual = standardize_status(df["bill_status"], "bill_status")
    raw_count = len(df)
    df, dupes = deduplicate_deterministic(df, ["bill_id"], updated_col="updated_at")
    valid_df, q_df, metrics = validate_entity(
        "billing", df, "bill_id", batch_id,
        mandatory_ts_cols=["bill_date", "updated_at"],
        valid_visit_ids=valid_visits,
        financial_check=True,
        status_col="bill_status",
        event_ts_col="bill_date",
        updated_ts_col="updated_at",
    )
    valid_df = _add_month_partition(valid_df, "bill_date", "bill_month")
    metrics.update({"total_records": raw_count, "duplicate_records": dupes, "raw_unusual_status_count": unusual})
    return valid_df, q_df, metrics


def _transform_payments(
    df: pd.DataFrame, batch_id: str, valid_bills: set
) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, Any]]:
    df = standardize_column_names(df)
    df["payment_id"] = df["payment_id"].astype(str).str.strip().str.upper()
    df["bill_id"] = df["bill_id"].astype(str).str.strip().str.upper()
    df["payment_datetime"], _ = parse_mixed_timestamp(df["payment_datetime"])
    df["payment_amount"] = pd.to_numeric(df["payment_amount"], errors="coerce").round(2)
    df["payment_status"], unusual = standardize_status(df["payment_status"], "payment_status")
    df["payment_reference"] = df["payment_reference"].astype(str).str.strip().replace("", None)
    raw_count = len(df)
    df, dupes = deduplicate_deterministic(df, ["payment_id"], updated_col="payment_datetime")
    valid_df, q_df, metrics = validate_entity(
        "payments", df, "payment_id", batch_id,
        mandatory_ts_cols=["payment_datetime"],
        valid_bill_ids=valid_bills,
        payment_check=True,
        status_col="payment_status",
    )
    valid_df = _add_month_partition(valid_df, "payment_datetime", "payment_month")
    metrics.update({"total_records": raw_count, "duplicate_records": dupes, "raw_unusual_status_count": unusual})
    return valid_df, q_df, metrics


def run_silver_processing(batch_id: str, use_spark_trim: bool = True) -> Dict[str, Any]:
    """Run complete Bronze -> Silver pipeline with MERGE, quarantine, and schema checks."""
    cfg = get_project_config()
    bronze_root = resolve_path(cfg["paths"]["raw"]) / "delta"
    silver_root = resolve_path(cfg["paths"]["silver"])
    quarantine_root = resolve_path(cfg["paths"]["quarantine"])
    silver_root.mkdir(parents=True, exist_ok=True)
    quarantine_root.mkdir(parents=True, exist_ok=True)

    spark = None
    if use_spark_trim:
        try:
            spark = get_spark_session("CareBridgeSilverTransform")
        except Exception:
            spark = None

    entity_metrics: Dict[str, Dict[str, Any]] = {}
    merge_results: Dict[str, Dict[str, Any]] = {}

    # 1. Clinics
    raw_clinics = read_delta_table(bronze_root / "bronze_clinics")
    if spark is not None:
        raw_clinics = _clean_with_spark_trim(raw_clinics, spark)
    cln_valid, cln_q, m_cln = _transform_clinics(raw_clinics, batch_id)
    write_quarantine(cln_q, quarantine_root, "clinics", batch_id)
    merge_results["clinics"] = merge_delta_table(cln_valid, silver_root / "silver_clinics", ["clinic_id"])
    entity_metrics["clinics"] = m_cln
    valid_clinic_ids = set(cln_valid["clinic_id"])

    # 2. Patients
    raw_patients = read_delta_table(bronze_root / "bronze_patients")
    pat_valid, pat_q, m_pat = _transform_patients(raw_patients, batch_id)
    write_quarantine(pat_q, quarantine_root, "patients", batch_id)
    merge_results["patients"] = merge_delta_table(pat_valid, silver_root / "silver_patients", ["patient_id"])
    entity_metrics["patients"] = m_pat
    valid_patient_ids = set(pat_valid["patient_id"])

    # 3. Appointments
    raw_appts = read_delta_table(bronze_root / "bronze_appointments")
    apt_valid, apt_q, m_apt = _transform_appointments(raw_appts, batch_id, valid_clinic_ids, valid_patient_ids)
    write_quarantine(apt_q, quarantine_root, "appointments", batch_id)
    merge_results["appointments"] = merge_delta_table(
        apt_valid, silver_root / "silver_appointments", ["appointment_id"], partition_by=["appointment_month"]
    )
    entity_metrics["appointments"] = m_apt
    valid_appt_ids = set(apt_valid["appointment_id"])

    # 4. Visits
    raw_visits = read_delta_table(bronze_root / "bronze_visits")
    vst_valid, vst_q, m_vst = _transform_visits(raw_visits, batch_id, valid_clinic_ids, valid_patient_ids, valid_appt_ids)
    write_quarantine(vst_q, quarantine_root, "visits", batch_id)
    merge_results["visits"] = merge_delta_table(
        vst_valid, silver_root / "silver_visits", ["visit_id"], partition_by=["visit_month"]
    )
    entity_metrics["visits"] = m_vst
    valid_visit_ids = set(vst_valid["visit_id"])

    # 5. Billing
    raw_billing = read_delta_table(bronze_root / "bronze_billing")
    bil_valid, bil_q, m_bil = _transform_billing(raw_billing, batch_id, valid_visit_ids)
    write_quarantine(bil_q, quarantine_root, "billing", batch_id)
    merge_results["billing"] = merge_delta_table(
        bil_valid, silver_root / "silver_billing", ["bill_id"], partition_by=["bill_month"]
    )
    entity_metrics["billing"] = m_bil
    valid_bill_ids = set(bil_valid["bill_id"])

    # 6. Payments
    raw_payments = read_delta_table(bronze_root / "bronze_payments")
    pay_valid, pay_q, m_pay = _transform_payments(raw_payments, batch_id, valid_bill_ids)
    write_quarantine(pay_q, quarantine_root, "payments", batch_id)
    merge_results["payments"] = merge_delta_table(
        pay_valid, silver_root / "silver_payments", ["payment_id"], partition_by=["payment_month"]
    )
    entity_metrics["payments"] = m_pay

    return {
        "layer": "silver",
        "batch_id": batch_id,
        "spark_trim_used": spark is not None,
        "completed_at": datetime.utcnow().isoformat() + "Z",
        "entity_metrics": entity_metrics,
        "merge_results": merge_results,
    }


def demonstrate_schema_enforcement_and_evolution(batch_id: str) -> Dict[str, Any]:
    """Demonstrate Delta Lake schema enforcement (rejects unexpected column) & controlled evolution."""
    demo_dir = resolve_path(get_project_config()["paths"]["silver"]) / "_schema_demo"
    base_df = pd.DataFrame([
        {"clinic_id": "CLN-001", "clinic_name": "CareBridge Indiranagar", "city": "Bengaluru"},
    ])
    write_delta_table(base_df, demo_dir, mode="overwrite")

    bad_df = pd.DataFrame([
        {"clinic_id": "CLN-002", "clinic_name": "CareBridge Koramangala", "city": "Bengaluru", "accreditation_level": "NABH"},
    ])
    enforcement_blocked = False
    enforcement_error = ""
    try:
        write_delta_table(bad_df, demo_dir, mode="append")
    except Exception as exc:
        enforcement_blocked = True
        enforcement_error = str(exc)

    # Now evolve schema explicitly with schema_mode="merge"
    evolved = write_delta_table(bad_df, demo_dir, mode="append", schema_mode="merge")
    return {
        "batch_id": batch_id,
        "table_path": str(demo_dir),
        "schema_enforcement_blocked": enforcement_blocked,
        "schema_enforcement_error": enforcement_error[:300],
        "controlled_evolution_succeeded": True,
        "evolved_version": evolved["version"],
        "evolved_row_count": evolved["row_count"],
    }
