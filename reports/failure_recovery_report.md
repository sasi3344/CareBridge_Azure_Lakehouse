# CareBridge Failure-Injection & Recovery Drill Report

- **Team Members:** Inja Lakshmi Sasidhar Reddy, Yekkaluri Anirudh, A.javeed Basha, Tejaswanth

All **6 mandatory scenarios** executed inside isolated sandboxes with full assertions and live evidence in [`reports/evidence/failure_drills_results.json`](evidence/failure_drills_results.json).

| # | Scenario | Failure Injected | Recovery / Guard Mechanism | Key Verified Outcome | Status |
|---|---|---|---|---|---|
| 1 | **Watermark Failure** | Post-extraction crash + erroneous jump to `2025-06-04 10:00:00` | Watermark held at T0 (`2025-06-02 10:00:00`) on failure; admin reset + replay | `0` rows during bad jump; `2` rows recovered; `4` unique bills; `0` dupes | **PASSED** |
| 2 | **Duplicate CDC Delivery** | Replayed exact `UPDATE` (`seq=10`) twice | Event token idempotency cache + attribute hash check | `2` duplicates skipped; rows stayed `2`; single current row invariant `True` | **PASSED** |
| 3 | **Out-of-Order Updates** | Newer `seq=20` (`Hyderabad`) arrived before older `seq=15` (`STALE_MUMBAI`) | Monotonic `source_sequence` guard rejects `seq <= max_seq_seen` | `1` stale update rejected; final city remained `Hyderabad` | **PASSED** |
| 4 | **Schema Drift** | Renamed `appointment_id -> appt_id`, int status type drift, extra `triage_priority` | Contract diff detection, raw payload archived, rename/type map, extra column saved to JSON | All `25` rows preserved & aligned to contract | **PASSED** |
| 5 | **Partial Pipeline Failure** | Ingestion succeeded, Silver transform raised injected error | Stage checkpointing (`RecoveryManager`) blocks Gold until recovery | Gold blocked on Attempt 1; Attempt 2 skipped ingestion & resumed `silver_transform -> gold_publish` | **PASSED** |
| 6 | **Financial Mismatch** | Customer paid `900.00`, corrected bill arrived at `650.00` | Delta `MERGE` updates existing `bill_id` in place | `1` row (no double-count), delta `-250.00`, balance `-250.00`, status `OVERPAID` | **PASSED** |
