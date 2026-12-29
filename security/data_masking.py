"""PII Masking & Role-Based Access Enforcement Simulator (Mission G).

Masks sensitive patient fields (`full_name`, `date_of_birth`) for analytics outputs
and simulates RBAC/ACL denied-access enforcement when the ANALYTICS role attempts
to read restricted Raw/Silver PII zones.
"""
from __future__ import annotations

import hashlib
from typing import Any, Dict, List

import pandas as pd


class AccessDeniedError(PermissionError):
    """Raised when a role attempts to access an unauthorized lakehouse zone or PII column."""


ROLE_POLICY: Dict[str, Dict[str, Any]] = {
    "INGESTION": {
        "allowed_zones": {"synthetic", "landing", "raw"},
        "can_read_pii": True,
        "can_write_gold": False,
    },
    "TRANSFORMATION": {
        "allowed_zones": {"raw", "silver", "gold", "quarantine"},
        "can_read_pii": True,
        "can_write_gold": True,
    },
    "ANALYTICS": {
        "allowed_zones": {"gold"},
        "can_read_pii": False,
        "can_write_gold": False,
    },
}


def mask_full_name(name: Any) -> str:
    if pd.isna(name) or str(name).strip() == "":
        return "REDACTED"
    s = str(name).strip()
    token = hashlib.sha256(s.encode("utf-8")).hexdigest()[:6].upper()
    parts = s.split()
    initials = "".join(p[0].upper() + "***" for p in parts[:2])
    return f"{initials} (#{token})"


def mask_dob_to_birth_year(dob: Any) -> str:
    if pd.isna(dob) or str(dob).strip() == "":
        return "XXXX"
    s = str(dob).strip()
    return s[:4] if len(s) >= 4 and s[:4].isdigit() else "XXXX"


def mask_patients_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """Return analytics-safe copy excluding raw `full_name` and `date_of_birth`."""
    out = df.copy()
    if "full_name" in out.columns:
        out["full_name_masked"] = out["full_name"].apply(mask_full_name)
        out = out.drop(columns=["full_name"])
    if "date_of_birth" in out.columns:
        out["birth_year"] = out["date_of_birth"].apply(mask_dob_to_birth_year)
        out = out.drop(columns=["date_of_birth"])
    return out


def authorize_access(role: str, zone: str, request_pii: bool = False) -> Dict[str, Any]:
    role_key = role.upper()
    zone_key = zone.lower()
    if role_key not in ROLE_POLICY:
        raise AccessDeniedError(f"Unknown role '{role_key}'.")
    policy = ROLE_POLICY[role_key]
    if zone_key not in policy["allowed_zones"]:
        raise AccessDeniedError(
            f"ACCESS DENIED: Role '{role_key}' is NOT permitted to access zone '{zone_key}'. "
            f"Allowed zones: {sorted(policy['allowed_zones'])}."
        )
    if request_pii and not policy["can_read_pii"]:
        raise AccessDeniedError(
            f"ACCESS DENIED: Role '{role_key}' is NOT permitted to read unmasked PII "
            f"(full_name, date_of_birth). Use Gold masked views instead."
        )
    return {"role": role_key, "zone": zone_key, "request_pii": request_pii, "decision": "ALLOWED"}


def run_security_demonstration() -> Dict[str, Any]:
    """Produce live evidence of PII masking and denied-access simulation."""
    sample = pd.DataFrame([
        {"patient_id": "PAT-00001", "full_name": "Aarav Sharma", "date_of_birth": "1985-04-12", "city": "Bengaluru"},
        {"patient_id": "PAT-00002", "full_name": "Diya Nair", "date_of_birth": "1992-09-21", "city": "Chennai"},
    ])
    masked = mask_patients_dataframe(sample)

    checks: List[Dict[str, Any]] = []
    scenarios = [
        ("INGESTION", "raw", True),
        ("INGESTION", "gold", False),
        ("TRANSFORMATION", "silver", True),
        ("ANALYTICS", "gold", False),
        ("ANALYTICS", "raw", True),
        ("ANALYTICS", "silver", True),
        ("ANALYTICS", "gold", True),
    ]
    for role, zone, pii in scenarios:
        try:
            res = authorize_access(role, zone, pii)
            checks.append({**res, "reason": "Policy matched"})
        except AccessDeniedError as exc:
            checks.append({
                "role": role, "zone": zone, "request_pii": pii,
                "decision": "DENIED", "reason": str(exc),
            })

    return {
        "masking_before_columns": list(sample.columns),
        "masking_after_columns": list(masked.columns),
        "masked_sample": masked.to_dict(orient="records"),
        "pii_removed_verified": ("full_name" not in masked.columns) and ("date_of_birth" not in masked.columns),
        "rbac_checks": checks,
        "disclaimer": "Training project simulation only; not a production HIPAA/DPDP compliance certification.",
    }
