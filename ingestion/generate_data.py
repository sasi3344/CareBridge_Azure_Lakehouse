"""CareBridge Synthetic Data Generator & Profiler.

Generates reproducible, 100% synthetic healthcare datasets covering:
  - clinics.csv (12 clinics)
  - patients.csv (3,500+ rows with duplicates, NULLs, mixed formats)
  - appointments.csv (16,500+ rows with status/clinic aliases, bad timestamps, dupes, FKs)
  - visits.csv (11,200+ rows)
  - billing.csv (6,200+ rows with negative/mismatched amounts & late updates)
  - payments.csv (5,800+ rows covering unpaid, partial, full, overpaid)
  - cdc_changes.json (INSERT, UPDATE, DELETE, duplicate replay, out-of-order seq)
  - Auxiliary test feeds:
      * billing_corrections_batch2.csv (late-arriving billing corrections)
      * appointments_schema_drift.csv (renamed col, type change, extra col)
      * lab_results.csv (Extension A metadata-driven onboarding)

No real patient data, PII, or credentials are ever used.
"""
from __future__ import annotations

import csv
import json
import random
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List

import numpy as np
import pandas as pd

from utils.config_loader import get_project_config, resolve_path

FIRST_NAMES = [
    "Aarav", "Vivaan", "Aditya", "Diya", "Ananya", "Ishaan", "Meera", "Rohan",
    "Priya", "Kiran", "Sneha", "Vikram", "Neha", "Siddharth", "Kavya", "Arjun",
    "Pooja", "Rahul", "Tanvi", "Nikhil", "Riya", "Dev", "Shreya", "Karan",
    "Maya", "Varun", "Aditi", "Suresh", "Lakshmi", "Manish",
]
LAST_NAMES = [
    "Sharma", "Verma", "Patel", "Reddy", "Nair", "Iyer", "Gupta", "Mehta",
    "Rao", "Das", "Joshi", "Kulkarni", "Bose", "Menon", "Singh", "Kapoor",
    "Choudhary", "Bhat", "Desai", "Malhotra",
]
CITIES = [
    ("Bengaluru", "South"),
    ("Hyderabad", "South"),
    ("Chennai", "South"),
    ("Mumbai", "West"),
    ("Pune", "West"),
    ("Delhi", "North"),
    ("Noida", "North"),
    ("Kolkata", "East"),
]
SOURCE_SYSTEMS = ["EHR_CORE", "CLINIC_OPD", "PARTNER_PORTAL", "LEGACY_SQL"]
BOOKING_CHANNELS = ["MOBILE_APP", "WEB_PORTAL", "PHONE", "WALK_IN", "PARTNER_REFERRAL"]
VISIT_TYPES = ["CONSULTATION", "DIAGNOSTIC", "FOLLOW_UP", "EMERGENCY", "VACCINATION"]

RAW_APPT_STATUSES = [
    "COMPLETED", "COMP", "DONE", "FINISHED", "1", "completed",
    "CANCELLED", "CANCELED", "CNCL", "2",
    "NO_SHOW", "NOSHOW", "NS", "MISSED", "3",
    "SCHEDULED", "SCHED", "BOOKED", "CONFIRMED", "0",
]
APPT_STATUS_WEIGHTS = [
    22, 8, 6, 4, 4, 4,
    8, 5, 3, 2,
    5, 3, 2, 2, 1,
    10, 4, 3, 3, 1,
]
RAW_VISIT_STATUSES = ["COMPLETED", "DONE", "CLOSED", "IN_PROGRESS", "OPEN", "CANCELLED", "VOID"]
RAW_BILL_STATUSES = ["ISSUED", "FINAL", "BILLED", "PAID", "SETTLED", "PARTIALLY_PAID", "PARTIAL", "CANCELLED"]
RAW_PAYMENT_STATUSES = ["SUCCESS", "COMPLETED", "SETTLED", "CAPTURED", "FAILED", "PENDING", "REFUNDED"]


def _fmt_mixed_ts(dt: datetime, rng: random.Random) -> str:
    choice = rng.random()
    if choice < 0.78:
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    if choice < 0.88:
        return dt.strftime("%Y-%m-%dT%H:%M:%SZ")
    if choice < 0.95:
        return dt.strftime("%d/%m/%Y %H:%M")
    return dt.strftime("%m-%d-%Y %H:%M:%S")


def _generate_clinics(rng: random.Random, n: int) -> List[Dict[str, Any]]:
    names = [
        "CareBridge Indiranagar", "CareBridge Koramangala", "CareBridge Banjara Hills",
        "CareBridge Gachibowli", "CareBridge Adyar", "CareBridge Velachery",
        "CareBridge Bandra", "CareBridge Hinjewadi", "CareBridge Saket",
        "CareBridge Sector 62", "CareBridge Salt Lake", "CareBridge Park Street",
    ]
    city_cycle = [
        ("Bengaluru", "South"), ("Bengaluru", "South"),
        ("Hyderabad", "South"), ("Hyderabad", "South"),
        ("Chennai", "South"), ("Chennai", "South"),
        ("Mumbai", "West"), ("Pune", "West"),
        ("Delhi", "North"), ("Noida", "North"),
        ("Kolkata", "East"), ("Kolkata", "East"),
    ]
    rows: List[Dict[str, Any]] = []
    for i in range(1, n + 1):
        city, region = city_cycle[(i - 1) % len(city_cycle)]
        rows.append({
            "clinic_id": f"CLN-{i:03d}",
            "clinic_name": names[(i - 1) % len(names)],
            "city": city,
            "region": region,
            "active_flag": "Y" if i != 12 else "N",
        })
    return rows


def _generate_patients(rng: random.Random, n: int, base_date: datetime) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    for i in range(1, n + 1):
        pid = f"PAT-{i:05d}"
        name = f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}"
        dob = datetime(1945, 1, 1) + timedelta(days=rng.randint(0, 26000))
        reg = base_date - timedelta(days=rng.randint(60, 720))
        upd = reg + timedelta(days=rng.randint(0, 60), hours=rng.randint(0, 23))
        city = rng.choice(CITIES)[0]
        if rng.random() < 0.025:
            city = ""  # Optional NULL
        rows.append({
            "patient_id": pid,
            "full_name": name,
            "date_of_birth": dob.strftime("%Y-%m-%d"),
            "city": city,
            "registration_date": reg.strftime("%Y-%m-%d"),
            "source_system": rng.choice(SOURCE_SYSTEMS),
            "updated_at": _fmt_mixed_ts(upd, rng),
        })

    # Inject duplicate updates (same patient_id, older & newer updated_at)
    for i in range(60):
        src = dict(rows[i])
        older_dt = datetime(2025, 2, 1) + timedelta(days=rng.randint(0, 20))
        src["city"] = rng.choice(CITIES)[0]
        src["updated_at"] = older_dt.strftime("%Y-%m-%d %H:%M:%S")
        rows.append(src)

    # Inject NULL business key anomalies
    for i in range(8):
        rows.append({
            "patient_id": "",
            "full_name": f"Synth Unknown {i}",
            "date_of_birth": "1990-01-01",
            "city": "Bengaluru",
            "registration_date": "2025-03-01",
            "source_system": "LEGACY_SQL",
            "updated_at": "2025-03-02 10:00:00",
        })

    return rows


def _generate_appointments(
    rng: random.Random, n: int, patient_ids: List[str], clinic_ids: List[str], start_dt: datetime
) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    clinic_aliases = {"CLN-001": ["CLN-001", "CLN01", "C001"], "CLN-002": ["CLN-002", "CLN02"], "CLN-003": ["CLN-003", "CLN03"]}

    for i in range(1, n + 1):
        aid = f"APT-{i:06d}"
        pid = rng.choice(patient_ids)
        cid = rng.choice(clinic_ids)
        if cid in clinic_aliases and rng.random() < 0.04:
            cid = rng.choice(clinic_aliases[cid])
        appt_dt = start_dt + timedelta(days=rng.randint(0, 270), hours=rng.randint(8, 19), minutes=rng.choice([0, 15, 30, 45]))
        # Mostly recent updates, small share late-arriving (> 7 days)
        lag_hours = rng.randint(1, 48) if rng.random() < 0.94 else rng.randint(240, 900)
        upd_dt = appt_dt + timedelta(hours=lag_hours)
        status = rng.choices(RAW_APPT_STATUSES, weights=APPT_STATUS_WEIGHTS, k=1)[0]
        channel = rng.choice(BOOKING_CHANNELS) if rng.random() > 0.02 else ""

        rows.append({
            "appointment_id": aid,
            "patient_id": pid,
            "clinic_id": cid,
            "appointment_datetime": _fmt_mixed_ts(appt_dt, rng),
            "appointment_status": status,
            "booking_channel": channel,
            "updated_at": _fmt_mixed_ts(upd_dt, rng),
        })

    # Inject duplicate appointment rows (same appointment_id, newer update)
    for i in range(250):
        dup = dict(rows[i * 5])
        base = start_dt + timedelta(days=280, hours=rng.randint(1, 20))
        dup["appointment_status"] = rng.choice(["COMPLETED", "CANCELLED", "NO_SHOW"])
        dup["updated_at"] = base.strftime("%Y-%m-%d %H:%M:%S")
        rows.append(dup)

    # Inject data quality anomalies (isolated to quarantine in Silver)
    for i in range(20):
        rows.append({
            "appointment_id": "",
            "patient_id": rng.choice(patient_ids),
            "clinic_id": "CLN-001",
            "appointment_datetime": "2025-06-15 10:00:00",
            "appointment_status": "COMPLETED",
            "booking_channel": "WEB_PORTAL",
            "updated_at": "2025-06-15 12:00:00",
        })
    for i in range(25):
        rows.append({
            "appointment_id": f"APT-BADTS-{i:03d}",
            "patient_id": rng.choice(patient_ids),
            "clinic_id": "CLN-002",
            "appointment_datetime": "2025-13-45 25:99:00",
            "appointment_status": "SCHEDULED",
            "booking_channel": "PHONE",
            "updated_at": "2025-06-16 09:00:00",
        })
    for i in range(20):
        rows.append({
            "appointment_id": f"APT-BADCLN-{i:03d}",
            "patient_id": rng.choice(patient_ids),
            "clinic_id": "CLN-999",
            "appointment_datetime": "2025-07-01 11:00:00",
            "appointment_status": "BOOKED",
            "booking_channel": "WALK_IN",
            "updated_at": "2025-07-01 12:00:00",
        })
    for i in range(15):
        rows.append({
            "appointment_id": f"APT-ORPHAN-{i:03d}",
            "patient_id": "PAT-99999",
            "clinic_id": "CLN-003",
            "appointment_datetime": "2025-07-02 14:00:00",
            "appointment_status": "WEIRD_STATUS",
            "booking_channel": "WEB_PORTAL",
            "updated_at": "2025-07-02 15:00:00",
        })
    # Unusual status warning rows (valid keys/FKs, unknown status)
    for i in range(12):
        rows.append({
            "appointment_id": f"APT-WSTAT-{i:03d}",
            "patient_id": rng.choice(patient_ids),
            "clinic_id": "CLN-004",
            "appointment_datetime": "2025-08-10 10:30:00",
            "appointment_status": "RESCHED_EXT",
            "booking_channel": "PARTNER_REFERRAL",
            "updated_at": "2025-08-10 11:00:00",
        })

    return rows


def _generate_visits(
    rng: random.Random, n: int, valid_appts: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    # Pick appointments deterministically
    pool = valid_appts[:n]
    for i, appt in enumerate(pool, start=1):
        vid = f"VST-{i:06d}"
        appt_ts_str = appt["appointment_datetime"]
        try:
            appt_dt = pd.to_datetime(appt_ts_str, format="mixed", dayfirst=False).to_pydatetime()
            if pd.isna(appt_dt):
                appt_dt = datetime(2025, 5, 1, 10, 0)
        except Exception:
            appt_dt = datetime(2025, 5, 1, 10, 0)
        visit_dt = appt_dt + timedelta(minutes=rng.randint(5, 90))
        cid = appt["clinic_id"]
        if cid in ("CLN01", "C001"):
            cid = "CLN-001"
        elif cid == "CLN02":
            cid = "CLN-002"
        elif cid == "CLN03":
            cid = "CLN-003"
        rows.append({
            "visit_id": vid,
            "appointment_id": appt["appointment_id"],
            "patient_id": appt["patient_id"],
            "clinic_id": cid,
            "visit_datetime": _fmt_mixed_ts(visit_dt, rng),
            "visit_type": rng.choice(VISIT_TYPES),
            "visit_status": rng.choice(RAW_VISIT_STATUSES),
        })

    # Duplicates
    for i in range(120):
        rows.append(dict(rows[i * 10]))

    # Anomalies: unknown clinic, orphan appointment, invalid timestamp
    for i in range(15):
        rows.append({
            "visit_id": f"VST-BADCLN-{i:03d}",
            "appointment_id": rows[i]["appointment_id"],
            "patient_id": rows[i]["patient_id"],
            "clinic_id": "CLN-888",
            "visit_datetime": "2025-07-10 10:00:00",
            "visit_type": "CONSULTATION",
            "visit_status": "COMPLETED",
        })
    for i in range(10):
        rows.append({
            "visit_id": f"VST-BADTS-{i:03d}",
            "appointment_id": rows[i]["appointment_id"],
            "patient_id": rows[i]["patient_id"],
            "clinic_id": "CLN-001",
            "visit_datetime": "NOT_A_DATE",
            "visit_type": "DIAGNOSTIC",
            "visit_status": "OPEN",
        })

    return rows


def _generate_billing(
    rng: random.Random, n: int, valid_visits: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    pool = valid_visits[:n]
    for i, vst in enumerate(pool, start=1):
        bid = f"BIL-{i:06d}"
        try:
            vdt = pd.to_datetime(vst["visit_datetime"], format="mixed").to_pydatetime()
            if pd.isna(vdt):
                vdt = datetime(2025, 6, 1)
        except Exception:
            vdt = datetime(2025, 6, 1)
        gross = round(rng.uniform(450.0, 9500.0), 2)
        disc_pct = rng.choice([0.0, 0.0, 0.05, 0.10, 0.15, 0.20])
        discount = round(gross * disc_pct, 2)
        net = round(gross - discount, 2)
        # 5% late-arriving billing update
        lag_days = rng.randint(0, 3) if rng.random() < 0.95 else rng.randint(10, 35)
        upd_dt = vdt + timedelta(days=lag_days, hours=rng.randint(1, 12))
        rows.append({
            "bill_id": bid,
            "visit_id": vst["visit_id"],
            "bill_date": vdt.strftime("%Y-%m-%d"),
            "gross_amount": f"{gross:.2f}",
            "discount_amount": f"{discount:.2f}",
            "net_amount": f"{net:.2f}",
            "bill_status": rng.choice(RAW_BILL_STATUSES),
            "updated_at": upd_dt.strftime("%Y-%m-%d %H:%M:%S"),
        })

    # Duplicates
    for i in range(80):
        dup = dict(rows[i * 15])
        dup["updated_at"] = "2025-11-01 12:00:00"
        rows.append(dup)

    # Financial anomalies: negative amount & net != gross - discount
    for i in range(12):
        rows.append({
            "bill_id": f"BIL-NEG-{i:03d}",
            "visit_id": valid_visits[i]["visit_id"],
            "bill_date": "2025-07-12",
            "gross_amount": "-500.00",
            "discount_amount": "0.00",
            "net_amount": "-500.00",
            "bill_status": "ISSUED",
            "updated_at": "2025-07-12 14:00:00",
        })
    for i in range(10):
        rows.append({
            "bill_id": f"BIL-MISM-{i:03d}",
            "visit_id": valid_visits[i + 20]["visit_id"],
            "bill_date": "2025-07-15",
            "gross_amount": "1000.00",
            "discount_amount": "100.00",
            "net_amount": "750.00",  # should be 900.00
            "bill_status": "ISSUED",
            "updated_at": "2025-07-15 16:00:00",
        })

    return rows


def _generate_payments(
    rng: random.Random, n: int, valid_bills: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    rows: List[Dict[str, Any]] = []
    # Leave ~12% unpaid, ~15% partially paid, ~68% fully paid, ~5% overpaid
    paid_pool = valid_bills[:n]
    idx = 1
    for b in paid_pool:
        net = float(b["net_amount"])
        if net <= 0:
            continue
        r = rng.random()
        if r < 0.12:
            # Intentionally unpaid (skip generating payment)
            continue
        bdt = datetime.strptime(b["bill_date"], "%Y-%m-%d")
        pdt = bdt + timedelta(days=rng.randint(0, 14), hours=rng.randint(9, 20))
        if r < 0.27:
            amt = round(net * rng.uniform(0.3, 0.8), 2)
        elif r < 0.95:
            amt = round(net, 2)
        else:
            amt = round(net + rng.uniform(25.0, 450.0), 2)  # Overpayment
        status = rng.choices(RAW_PAYMENT_STATUSES, weights=[45, 20, 15, 5, 5, 5, 5], k=1)[0]
        ref = f"TXN-{idx:07d}" if rng.random() > 0.02 else ""
        rows.append({
            "payment_id": f"PAY-{idx:06d}",
            "bill_id": b["bill_id"],
            "payment_datetime": pdt.strftime("%Y-%m-%d %H:%M:%S"),
            "payment_amount": f"{amt:.2f}",
            "payment_status": status,
            "payment_reference": ref,
        })
        idx += 1

    # Add extra follow-up partial payments to reach > 5,000 payment records
    extra_i = 0
    while len(rows) < n:
        b = valid_bills[extra_i % len(valid_bills)]
        net = float(b["net_amount"])
        if net > 0:
            bdt = datetime.strptime(b["bill_date"], "%Y-%m-%d")
            pdt = bdt + timedelta(days=rng.randint(5, 25), hours=rng.randint(9, 20))
            rows.append({
                "payment_id": f"PAY-{idx:06d}",
                "bill_id": b["bill_id"],
                "payment_datetime": pdt.strftime("%Y-%m-%d %H:%M:%S"),
                "payment_amount": f"{round(min(150.0, net * 0.1), 2):.2f}",
                "payment_status": "SUCCESS",
                "payment_reference": f"TXN-{idx:07d}",
            })
            idx += 1
        extra_i += 1

    # Duplicates
    for i in range(60):
        rows.append(dict(rows[i * 12]))

    # Negative payment anomaly
    for i in range(8):
        rows.append({
            "payment_id": f"PAY-NEG-{i:03d}",
            "bill_id": valid_bills[i]["bill_id"],
            "payment_datetime": "2025-07-20 11:00:00",
            "payment_amount": "-250.00",
            "payment_status": "FAILED",
            "payment_reference": f"BADREF-{i}",
        })

    return rows


def _generate_cdc_events(rng: random.Random, patients: List[Dict[str, Any]], clinics: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    events: List[Dict[str, Any]] = []
    seq = 100

    # 1. Rich SCD Type 2 lifecycle for PAT-00001 (INSERT -> UPDATE city -> UPDATE name/city -> DELETE -> ignored out-of-order stale UPDATE)
    events.extend([
        {
            "entity": "patients",
            "business_key": "PAT-00001",
            "operation": "UPDATE",
            "source_sequence": 201,
            "event_timestamp": "2025-06-01 09:00:00",
            "payload": {"patient_id": "PAT-00001", "full_name": "Aarav Sharma", "date_of_birth": "1985-04-12", "city": "Mumbai", "registration_date": "2024-01-15", "source_system": "EHR_CORE"},
        },
        {
            "entity": "patients",
            "business_key": "PAT-00001",
            "operation": "UPDATE",
            "source_sequence": 205,
            "event_timestamp": "2025-08-15 14:30:00",
            "payload": {"patient_id": "PAT-00001", "full_name": "Aarav Sharma", "date_of_birth": "1985-04-12", "city": "Bengaluru", "registration_date": "2024-01-15", "source_system": "EHR_CORE"},
        },
        # Out-of-order stale event arriving AFTER seq 205
        {
            "entity": "patients",
            "business_key": "PAT-00001",
            "operation": "UPDATE",
            "source_sequence": 202,
            "event_timestamp": "2025-06-10 11:00:00",
            "payload": {"patient_id": "PAT-00001", "full_name": "Aarav Sharma", "date_of_birth": "1985-04-12", "city": "Chennai", "registration_date": "2024-01-15", "source_system": "EHR_CORE"},
        },
        # Duplicate replay of seq 205
        {
            "entity": "patients",
            "business_key": "PAT-00001",
            "operation": "UPDATE",
            "source_sequence": 205,
            "event_timestamp": "2025-08-15 14:30:00",
            "payload": {"patient_id": "PAT-00001", "full_name": "Aarav Sharma", "date_of_birth": "1985-04-12", "city": "Bengaluru", "registration_date": "2024-01-15", "source_system": "EHR_CORE"},
        },
    ])

    # 2. Brand new patient INSERTs via CDC
    for i in range(1, 26):
        seq += 1
        pid = f"PAT-CDC-{i:04d}"
        ts = (datetime(2025, 7, 1) + timedelta(days=i)).strftime("%Y-%m-%d 10:00:00")
        events.append({
            "entity": "patients",
            "business_key": pid,
            "operation": "INSERT",
            "source_sequence": seq,
            "event_timestamp": ts,
            "payload": {
                "patient_id": pid,
                "full_name": f"{rng.choice(FIRST_NAMES)} {rng.choice(LAST_NAMES)}",
                "date_of_birth": (datetime(1960, 1, 1) + timedelta(days=rng.randint(0, 18000))).strftime("%Y-%m-%d"),
                "city": rng.choice(CITIES)[0],
                "registration_date": "2025-07-01",
                "source_system": "PARTNER_CDC_FEED",
            },
        })

    # 3. Multiple patient UPDATEs (including duplicate & out-of-order)
    for i in range(2, 65):
        seq += 2
        p = patients[i]
        ts = (datetime(2025, 7, 10) + timedelta(days=(i % 45), hours=i % 20)).strftime("%Y-%m-%d %H:%M:%S")
        ev = {
            "entity": "patients",
            "business_key": p["patient_id"],
            "operation": "UPDATE",
            "source_sequence": seq,
            "event_timestamp": ts,
            "payload": {
                "patient_id": p["patient_id"],
                "full_name": p["full_name"],
                "date_of_birth": p["date_of_birth"],
                "city": rng.choice(CITIES)[0],
                "registration_date": p["registration_date"],
                "source_system": "PARTNER_CDC_FEED",
            },
        }
        events.append(ev)
        if i % 10 == 0:
            # Duplicate replay
            events.append(dict(ev))
        if i % 15 == 0:
            # Out-of-order older event
            stale = dict(ev)
            stale["source_sequence"] = seq - 1
            stale["event_timestamp"] = "2025-05-01 08:00:00"
            stale["payload"] = dict(ev["payload"], city="STALE_CITY_IGNORED")
            events.append(stale)

    # 4. Soft DELETE events for patients
    for pid in ["PAT-00050", "PAT-00051", "PAT-00052", "PAT-00053", "PAT-00054", "PAT-CDC-0025"]:
        seq += 1
        events.append({
            "entity": "patients",
            "business_key": pid,
            "operation": "DELETE",
            "source_sequence": seq,
            "event_timestamp": "2025-09-20 18:00:00",
            "payload": {"patient_id": pid, "deletion_reason": "PATIENT_REQUEST_OPT_OUT"},
        })

    # 5. Clinic SCD2 updates
    events.extend([
        {
            "entity": "clinics",
            "business_key": "CLN-001",
            "operation": "UPDATE",
            "source_sequence": 501,
            "event_timestamp": "2025-07-01 08:00:00",
            "payload": {"clinic_id": "CLN-001", "clinic_name": "CareBridge Indiranagar Flagship", "city": "Bengaluru", "region": "South", "active_flag": "Y"},
        },
        {
            "entity": "clinics",
            "business_key": "CLN-002",
            "operation": "UPDATE",
            "source_sequence": 502,
            "event_timestamp": "2025-08-01 08:00:00",
            "payload": {"clinic_id": "CLN-002", "clinic_name": "CareBridge Koramangala Hub", "city": "Bengaluru", "region": "South", "active_flag": "Y"},
        },
        {
            "entity": "clinics",
            "business_key": "CLN-012",
            "operation": "DELETE",
            "source_sequence": 503,
            "event_timestamp": "2025-09-01 08:00:00",
            "payload": {"clinic_id": "CLN-012", "deletion_reason": "FACILITY_DECOMMISSIONED"},
        },
    ])

    # 6. Billing corrections via CDC (to reach 180+ events)
    for i in range(1, 56):
        seq += 1
        bid = f"BIL-{i:06d}"
        events.append({
            "entity": "billing",
            "business_key": bid,
            "operation": "UPDATE",
            "source_sequence": seq,
            "event_timestamp": "2025-10-05 11:00:00",
            "payload": {"bill_id": bid, "correction_note": f"Audit adjustment #{i}", "adjustment_delta": round(rng.uniform(-150.0, 200.0), 2)},
        })

    return events


def _write_csv(path: Path, rows: List[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        return
    with open(path, "w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def _profile_dataframe(name: str, df: pd.DataFrame, pk_cols: List[str]) -> Dict[str, Any]:
    prof_df = df.copy()
    for c in prof_df.columns:
        if prof_df[c].apply(lambda v: isinstance(v, (dict, list))).any():
            prof_df[c] = prof_df[c].apply(lambda v: json.dumps(v, sort_keys=True) if isinstance(v, (dict, list)) else v)
    null_counts = {c: int((prof_df[c].isna() | (prof_df[c].astype(str).str.strip() == "")).sum()) for c in prof_df.columns}
    distinct_counts = {c: int(prof_df[c].astype(str).nunique(dropna=True)) for c in prof_df.columns}
    exact_dupes = int(prof_df.duplicated().sum())
    pk_dupes = int(prof_df.duplicated(subset=pk_cols).sum()) if all(c in prof_df.columns for c in pk_cols) else 0
    return {
        "dataset": name,
        "row_count": int(len(df)),
        "column_count": int(len(df.columns)),
        "columns": list(df.columns),
        "exact_duplicate_rows": exact_dupes,
        "primary_key_columns": pk_cols,
        "primary_key_duplicate_rows": pk_dupes,
        "null_or_empty_counts": null_counts,
        "distinct_counts": distinct_counts,
    }


def _generate_data_dictionary(out_path: Path) -> None:
    content = """# CareBridge Synthetic Dataset – Data Dictionary

> All records are 100% synthetic. Generated with deterministic seed `20260808`.

## 1. `patients.csv`
| Column | Data Type | Nullable | Description |
|---|---|---|---|
| `patient_id` | string | No (PK) | Synthetic unique patient identifier (`PAT-XXXXX`) |
| `full_name` | string | No (PII) | Synthetic patient name (masked/excluded in Gold analytics) |
| `date_of_birth` | date | No (PII) | Synthetic DOB (`YYYY-MM-DD`, masked/excluded in Gold analytics) |
| `city` | string | Yes | Patient residence city |
| `registration_date` | date | No | Initial clinic registration date |
| `source_system` | string | No | Originating source system code |
| `updated_at` | timestamp | No | Last record update timestamp (watermark column) |

## 2. `appointments.csv`
| Column | Data Type | Nullable | Description |
|---|---|---|---|
| `appointment_id` | string | No (PK) | Unique appointment identifier (`APT-XXXXXX`) |
| `patient_id` | string | No (FK) | References `patients.patient_id` |
| `clinic_id` | string | No (FK) | References `clinics.clinic_id` (raw feed contains aliases) |
| `appointment_datetime` | timestamp | No | Scheduled appointment timestamp (raw has mixed formats) |
| `appointment_status` | string | No | Standardized to `COMPLETED`, `CANCELLED`, `NO_SHOW`, `SCHEDULED` |
| `booking_channel` | string | Yes | Booking channel (`MOBILE_APP`, `WEB_PORTAL`, `PHONE`, `WALK_IN`, etc.) |
| `updated_at` | timestamp | No | Incremental watermark timestamp |

## 3. `visits.csv`
| Column | Data Type | Nullable | Description |
|---|---|---|---|
| `visit_id` | string | No (PK) | Unique patient visit identifier (`VST-XXXXXX`) |
| `appointment_id` | string | No (FK) | References `appointments.appointment_id` |
| `patient_id` | string | No (FK) | References `patients.patient_id` |
| `clinic_id` | string | No (FK) | References `clinics.clinic_id` |
| `visit_datetime` | timestamp | No | Actual visit timestamp |
| `visit_type` | string | No | `CONSULTATION`, `DIAGNOSTIC`, `FOLLOW_UP`, `EMERGENCY`, `VACCINATION` |
| `visit_status` | string | No | Standardized to `COMPLETED`, `IN_PROGRESS`, `CANCELLED` |

## 4. `billing.csv`
| Column | Data Type | Nullable | Description |
|---|---|---|---|
| `bill_id` | string | No (PK) | Unique bill identifier (`BIL-XXXXXX`) |
| `visit_id` | string | No (FK) | References `visits.visit_id` |
| `bill_date` | date | No | Billing issue date |
| `gross_amount` | decimal(12,2) | No | Gross billed amount (>= 0) |
| `discount_amount` | decimal(12,2) | No | Discount amount (>= 0) |
| `net_amount` | decimal(12,2) | No | Net billed amount (`gross_amount - discount_amount`) |
| `bill_status` | string | No | Standardized bill status |
| `updated_at` | timestamp | No | Last update / correction timestamp (watermark column) |

## 5. `payments.csv`
| Column | Data Type | Nullable | Description |
|---|---|---|---|
| `payment_id` | string | No (PK) | Unique payment identifier (`PAY-XXXXXX`) |
| `bill_id` | string | No (FK) | References `billing.bill_id` |
| `payment_datetime` | timestamp | No | Payment settlement timestamp |
| `payment_amount` | decimal(12,2) | No | Amount paid (>= 0) |
| `payment_status` | string | No | `SUCCESS`, `FAILED`, `PENDING`, `REFUNDED` |
| `payment_reference` | string | Yes | External payment gateway reference |

## 6. `clinics.csv`
| Column | Data Type | Nullable | Description |
|---|---|---|---|
| `clinic_id` | string | No (PK) | Unique clinic identifier (`CLN-XXX`) |
| `clinic_name` | string | No | Facility name |
| `city` | string | No | Facility city |
| `region` | string | No | Geographic region (`South`, `West`, `North`, `East`) |
| `active_flag` | string | No | `Y` / `N` |

## 7. `cdc_changes.json`
| Column | Data Type | Nullable | Description |
|---|---|---|---|
| `entity` | string | No | Target entity (`patients`, `clinics`, `billing`) |
| `business_key` | string | No | Natural business key |
| `operation` | string | No | `INSERT`, `UPDATE`, `DELETE` |
| `source_sequence` | int | No | Monotonic source sequence used to reject out-of-order updates |
| `event_timestamp` | timestamp | No | Event generation timestamp |
| `payload` | object | No | Entity attributes or deletion metadata |
"""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(content, encoding="utf-8")


def generate_all_datasets(seed: int | None = None) -> Dict[str, Any]:
    cfg = get_project_config()
    seed = seed if seed is not None else int(cfg["project"]["random_seed"])
    rng = random.Random(seed)
    np.random.seed(seed)

    synth_dir = resolve_path(cfg["paths"]["synthetic"])
    evidence_dir = resolve_path(cfg["paths"]["evidence"])
    synth_dir.mkdir(parents=True, exist_ok=True)
    evidence_dir.mkdir(parents=True, exist_ok=True)

    vols = cfg["dataset_volumes"]
    start_dt = datetime(2025, 1, 1, 8, 0, 0)

    clinics = _generate_clinics(rng, vols["clinics"])
    clinic_ids = [c["clinic_id"] for c in clinics]

    patients = _generate_patients(rng, vols["patients"], datetime(2025, 6, 1))
    valid_patient_ids = [p["patient_id"] for p in patients if p["patient_id"]][: vols["patients"]]

    appointments = _generate_appointments(rng, vols["appointments"], valid_patient_ids, clinic_ids, start_dt)
    valid_appts = appointments[: vols["appointments"]]

    visits = _generate_visits(rng, vols["visits"], valid_appts)
    valid_visits = visits[: vols["visits"]]

    billing = _generate_billing(rng, vols["billing"], valid_visits)
    valid_bills = billing[: vols["billing"]]

    payments = _generate_payments(rng, vols["payments"], valid_bills)
    cdc_events = _generate_cdc_events(rng, patients[: vols["patients"]], clinics)

    # Write core 7 datasets
    _write_csv(synth_dir / "clinics.csv", clinics)
    _write_csv(synth_dir / "patients.csv", patients)
    _write_csv(synth_dir / "appointments.csv", appointments)
    _write_csv(synth_dir / "visits.csv", visits)
    _write_csv(synth_dir / "billing.csv", billing)
    _write_csv(synth_dir / "payments.csv", payments)
    with open(synth_dir / "cdc_changes.json", "w", encoding="utf-8") as fh:
        json.dump(cdc_events, fh, indent=2)

    # Auxiliary Feed 1: Late-arriving billing corrections (Mission D & Scenario 6)
    correction_targets = valid_bills[:15]
    billing_corrections = []
    for idx, b in enumerate(correction_targets):
        old_gross = float(b["gross_amount"])
        old_disc = float(b["discount_amount"])
        delta = -150.00 if idx % 2 == 0 else 250.00
        new_gross = round(max(100.0, old_gross + delta), 2)
        new_net = round(new_gross - old_disc, 2)
        billing_corrections.append({
            "bill_id": b["bill_id"],
            "visit_id": b["visit_id"],
            "bill_date": b["bill_date"],
            "gross_amount": f"{new_gross:.2f}",
            "discount_amount": f"{old_disc:.2f}",
            "net_amount": f"{new_net:.2f}",
            "bill_status": "CORRECTED",
            "updated_at": "2025-12-15 10:30:00",
            "correction_reason": "INSURANCE_TARIFF_ADJUSTMENT" if delta < 0 else "ADD_ON_DIAGNOSTIC_CHARGE",
        })
    _write_csv(synth_dir / "billing_corrections_batch2.csv", billing_corrections)

    # Auxiliary Feed 2: Schema drift test file (Scenario 4)
    drift_rows = []
    for r in valid_appts[:25]:
        drift_rows.append({
            "appt_id": r["appointment_id"],  # Renamed from appointment_id
            "patient_id": r["patient_id"],
            "clinic_id": r["clinic_id"],
            "appointment_datetime": r["appointment_datetime"],
            "appointment_status": 1,  # Type changed from string to integer
            "booking_channel": r["booking_channel"],
            "updated_at": "2025-12-20 09:00:00",
            "triage_priority": "HIGH",  # Unexpected extra column
        })
    _write_csv(synth_dir / "appointments_schema_drift.csv", drift_rows)

    # Auxiliary Feed 3: New source for Extension A (Metadata-driven onboarding)
    lab_rows = []
    test_types = ["CBC", "HBA1C", "LIPID_PANEL", "TSH", "VITAMIN_D"]
    for i in range(1, 501):
        vst = valid_visits[i - 1]
        lab_rows.append({
            "lab_result_id": f"LAB-{i:06d}",
            "visit_id": vst["visit_id"],
            "patient_id": vst["patient_id"],
            "clinic_id": vst["clinic_id"],
            "test_code": rng.choice(test_types),
            "result_status": rng.choice(["NORMAL", "BORDERLINE", "ABNORMAL"]),
            "result_datetime": "2025-10-15 15:00:00",
        })
    _write_csv(synth_dir / "lab_results.csv", lab_rows)

    # Build profiling report
    profiles = [
        _profile_dataframe("clinics.csv", pd.DataFrame(clinics), ["clinic_id"]),
        _profile_dataframe("patients.csv", pd.DataFrame(patients), ["patient_id"]),
        _profile_dataframe("appointments.csv", pd.DataFrame(appointments), ["appointment_id"]),
        _profile_dataframe("visits.csv", pd.DataFrame(visits), ["visit_id"]),
        _profile_dataframe("billing.csv", pd.DataFrame(billing), ["bill_id"]),
        _profile_dataframe("payments.csv", pd.DataFrame(payments), ["payment_id"]),
        _profile_dataframe("cdc_changes.json", pd.DataFrame(cdc_events), ["entity", "business_key", "source_sequence"]),
        _profile_dataframe("billing_corrections_batch2.csv", pd.DataFrame(billing_corrections), ["bill_id"]),
        _profile_dataframe("lab_results.csv", pd.DataFrame(lab_rows), ["lab_result_id"]),
    ]

    summary = {
        "seed": seed,
        "generated_at": datetime.utcnow().isoformat() + "Z",
        "datasets": profiles,
    }
    with open(evidence_dir / "data_profiling_report.json", "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2)

    md_lines = [
        "# CareBridge Synthetic Data Profiling Report",
        "",
        f"- **Random Seed:** `{seed}`",
        f"- **Generated At (UTC):** `{summary['generated_at']}`",
        "",
        "| Dataset | Rows | Columns | Exact Dupes | PK Dupes | Total NULL/Empty Cells |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for p in profiles:
        total_nulls = sum(p["null_or_empty_counts"].values())
        md_lines.append(
            f"| `{p['dataset']}` | {p['row_count']:,} | {p['column_count']} | {p['exact_duplicate_rows']} | {p['primary_key_duplicate_rows']} | {total_nulls} |"
        )
    (evidence_dir / "data_profiling_report.md").write_text("\n".join(md_lines) + "\n", encoding="utf-8")
    _generate_data_dictionary(evidence_dir / "data_dictionary.md")

    return summary


if __name__ == "__main__":
    res = generate_all_datasets()
    for ds in res["datasets"]:
        print(f"Generated {ds['dataset']}: {ds['row_count']:,} rows ({ds['primary_key_duplicate_rows']} PK dupes)")
