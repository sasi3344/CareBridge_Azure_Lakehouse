"""Data Validation & Quarantine Routing Engine (Mission C + E).

Evaluates critical and warning rules per dataset, preserves valid records in Silver,
and routes rejected records to Quarantine with full audit metadata:
  - original record JSON
  - rejection_reason
  - source_file
  - batch_id
  - business_key
  - rejection_timestamp
"""
from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Set, Tuple

import pandas as pd


def _build_quarantine_record(
    row: pd.Series,
    dataset_name: str,
    business_key_col: str,
    reason: str,
    batch_id: str,
) -> Dict[str, Any]:
    raw_payload = {k: (None if pd.isna(v) else str(v)) for k, v in row.items()}
    return {
        "dataset_name": dataset_name,
        "business_key": str(row.get(business_key_col, "") or "MISSING_KEY"),
        "rejection_reason": reason,
        "source_file": str(row.get("_source_file", f"{dataset_name}.csv")),
        "batch_id": str(row.get("_batch_id", batch_id)),
        "rejected_at": datetime.utcnow().isoformat() + "Z",
        "original_record_json": json.dumps(raw_payload),
    }


def validate_entity(
    dataset_name: str,
    df: pd.DataFrame,
    pk_col: str,
    batch_id: str,
    mandatory_ts_cols: List[str] | None = None,
    valid_clinic_ids: Set[str] | None = None,
    valid_patient_ids: Set[str] | None = None,
    valid_appointment_ids: Set[str] | None = None,
    valid_visit_ids: Set[str] | None = None,
    valid_bill_ids: Set[str] | None = None,
    financial_check: bool = False,
    payment_check: bool = False,
    status_col: str | None = None,
    event_ts_col: str | None = None,
    updated_ts_col: str | None = None,
) -> Tuple[pd.DataFrame, pd.DataFrame, Dict[str, int]]:
    """Validate rows against critical and warning rules.

    Returns (valid_df, quarantine_df, metrics_dict).
    """
    mandatory_ts_cols = mandatory_ts_cols or []
    valid_rows: List[int] = []
    quarantine_records: List[Dict[str, Any]] = []

    warning_unusual_status = 0
    warning_late_arriving = 0
    warning_optional_null = 0
    critical_failures: Dict[str, int] = {
        "null_pk": 0,
        "invalid_ts": 0,
        "unknown_clinic": 0,
        "fk_violation": 0,
        "invalid_financial": 0,
    }

    for idx, row in df.iterrows():
        reasons: List[str] = []

        # Critical 1: Null / blank PK
        pk_val = row.get(pk_col)
        if pd.isna(pk_val) or str(pk_val).strip() == "":
            reasons.append("CRIT_01_NULL_PK")
            critical_failures["null_pk"] += 1

        # Critical 2: Mandatory timestamps valid
        for tc in mandatory_ts_cols:
            if tc in df.columns:
                tv = row.get(tc)
                if pd.isna(tv) or str(tv).strip() in ("", "None", "NaT"):
                    reasons.append(f"CRIT_04_INVALID_TIMESTAMP:{tc}")
                    critical_failures["invalid_ts"] += 1

        # Critical 3: Clinic ID exists
        if valid_clinic_ids is not None and "clinic_id" in df.columns:
            cid = str(row.get("clinic_id", "")).strip()
            if cid not in valid_clinic_ids:
                reasons.append(f"CRIT_05_UNKNOWN_CLINIC_ID:{cid}")
                critical_failures["unknown_clinic"] += 1

        # Critical 4: Referential integrity
        if valid_patient_ids is not None and "patient_id" in df.columns:
            pid = str(row.get("patient_id", "")).strip()
            if pid not in valid_patient_ids:
                reasons.append(f"CRIT_06_FK_PATIENT:{pid}")
                critical_failures["fk_violation"] += 1
        if valid_appointment_ids is not None and "appointment_id" in df.columns:
            aid = str(row.get("appointment_id", "")).strip()
            if aid not in valid_appointment_ids:
                reasons.append(f"CRIT_06_FK_APPOINTMENT:{aid}")
                critical_failures["fk_violation"] += 1
        if valid_visit_ids is not None and "visit_id" in df.columns:
            vid = str(row.get("visit_id", "")).strip()
            if vid not in valid_visit_ids:
                reasons.append(f"CRIT_06_FK_VISIT:{vid}")
                critical_failures["fk_violation"] += 1
        if valid_bill_ids is not None and "bill_id" in df.columns:
            bid = str(row.get("bill_id", "")).strip()
            if bid not in valid_bill_ids:
                reasons.append(f"CRIT_06_FK_BILL:{bid}")
                critical_failures["fk_violation"] += 1

        # Critical 5: Financial validity (billing)
        if financial_check:
            try:
                g = float(row.get("gross_amount", -1))
                d = float(row.get("discount_amount", -1))
                n = float(row.get("net_amount", -1))
                if g < 0 or d < 0 or n < 0:
                    reasons.append("CRIT_03_NEGATIVE_FINANCIAL")
                    critical_failures["invalid_financial"] += 1
                elif abs((g - d) - n) > 0.01:
                    reasons.append("CRIT_03_NET_AMOUNT_MISMATCH")
                    critical_failures["invalid_financial"] += 1
            except Exception:
                reasons.append("CRIT_03_NON_NUMERIC_FINANCIAL")
                critical_failures["invalid_financial"] += 1

        # Critical 6: Payment validity
        if payment_check:
            try:
                amt = float(row.get("payment_amount", -1))
                if amt < 0:
                    reasons.append("CRIT_03_NEGATIVE_PAYMENT")
                    critical_failures["invalid_financial"] += 1
            except Exception:
                reasons.append("CRIT_03_NON_NUMERIC_PAYMENT")
                critical_failures["invalid_financial"] += 1

        # Warnings (do NOT reject valid rows)
        if status_col and status_col in df.columns:
            if str(row.get(status_col, "")).upper() == "UNKNOWN":
                warning_unusual_status += 1

        if event_ts_col and updated_ts_col and event_ts_col in df.columns and updated_ts_col in df.columns:
            try:
                ev_dt = pd.to_datetime(row.get(event_ts_col), format="mixed", errors="coerce", utc=True)
                up_dt = pd.to_datetime(row.get(updated_ts_col), format="mixed", errors="coerce", utc=True)
                if pd.notna(ev_dt) and pd.notna(up_dt) and (up_dt - ev_dt).days > 7:
                    warning_late_arriving += 1
            except Exception:
                pass

        for opt in ("city", "booking_channel", "payment_reference"):
            if opt in df.columns:
                val = row.get(opt)
                if pd.isna(val) or str(val).strip() == "":
                    warning_optional_null += 1

        if reasons:
            quarantine_records.append(
                _build_quarantine_record(row, dataset_name, pk_col, ";".join(reasons), batch_id)
            )
        else:
            valid_rows.append(idx)

    valid_df = df.loc[valid_rows].copy().reset_index(drop=True)
    quarantine_df = pd.DataFrame(quarantine_records) if quarantine_records else pd.DataFrame(
        columns=["dataset_name", "business_key", "rejection_reason", "source_file", "batch_id", "rejected_at", "original_record_json"]
    )
    metrics = {
        "accepted_records": len(valid_df),
        "rejected_records": len(quarantine_df),
        "warning_unusual_status": warning_unusual_status,
        "warning_late_arriving": warning_late_arriving,
        "warning_optional_null": warning_optional_null,
        **{f"crit_{k}": v for k, v in critical_failures.items()},
    }
    return valid_df, quarantine_df, metrics


def write_quarantine(quarantine_df: pd.DataFrame, quarantine_root: Path, dataset_name: str, batch_id: str) -> Path:
    out_dir = quarantine_root / f"source={dataset_name}" / f"batch_id={batch_id}"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / "rejected_records.csv"
    quarantine_df.to_csv(out_path, index=False)
    return out_path
