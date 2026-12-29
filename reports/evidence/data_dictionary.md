# CareBridge Synthetic Dataset – Data Dictionary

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
