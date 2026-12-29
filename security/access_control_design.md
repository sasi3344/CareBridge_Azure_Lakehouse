# CareBridge Access Control, Privacy & Governance Design

> [!IMPORTANT]
> **Training Project Disclaimer:** This project uses 100% synthetic healthcare data generated for the Day 08 Azure Data Engineering Hackathon. It is **not** a production HIPAA, HITECH, GDPR, or DPDP healthcare compliance certification.

## 1. Identity & Authentication — Microsoft Entra ID
- All service-to-service communication uses **System-Assigned Managed Identities** (ADF → ADLS Gen2, Databricks → ADLS Gen2, ADF → Azure SQL, Databricks → Key Vault).
- Human access uses **Microsoft Entra ID Security Groups** (`grp-carebridge-ingestion`, `grp-carebridge-transformation`, `grp-carebridge-analytics`) with MFA and Conditional Access.
- Zero storage account keys, SQL passwords, or SAS tokens are stored in code or Git.

## 2. Role Separation (Least Privilege)
| Role | Azure RBAC / Entra Group | ADLS Gen2 POSIX ACL | Unity Catalog | PII Access |
|---|---|---|---|---|
| `INGESTION` | `grp-carebridge-ingestion` (`Storage Blob Data Contributor` scoped to `/landing`, `/raw`) | `rwx` on `/landing`, `/raw`; no access on `/gold` | `USE/CREATE` on `bronze` only | Encrypted in transit/at rest; raw write only |
| `TRANSFORMATION` | `grp-carebridge-transformation` | `r-x` on `/raw`; `rwx` on `/silver`, `/gold`, `/quarantine` | `SELECT` on `bronze`; `ALL` on `silver`, `gold` | Reads raw PII solely to tokenize/mask |
| `ANALYTICS` | `grp-carebridge-analytics` | `r-x` on `/gold` approved views only; **DENY** on `/raw`, `/silver`, `/quarantine` | `SELECT` on `gold.vw_*` masked views only | **DENIED** (`full_name`, `date_of_birth` excluded/masked) |

## 3. Sensitive Data Protection
- `full_name` → Masked to initials + truncated SHA-256 token (`A*** S*** (#9F3A1C)`) in `gold_dim_patients_scd2`, excluded from all KPI tables.
- `date_of_birth` → Generalized to `birth_year` only in `gold_dim_patients_scd2`, excluded from all KPI tables.
- Analytical reporting uses `vw_analytics_patient_visits_deidentified` (synthetic `patient_id` only).

## 4. Encryption, Retention & Audit Logging
- **Encryption in transit:** TLS 1.2+ enforced on ADLS Gen2, Azure SQL, and Databricks.
- **Encryption at rest:** Microsoft-managed keys (or Customer-Managed Keys via Azure Key Vault HSM in prod).
- **Retention policies (design):**
  - `landing/` & `raw/`: Immutable 7-year archival lifecycle policy (Cool → Archive tier after 90 days).
  - `silver/` & `gold/` Delta logs: 30-day Time Travel window (`delta.logRetentionDuration = interval 30 days`), 7-day `VACUUM` minimum.
  - `quarantine/`: 180-day review retention with automated alerting.
  - Audit logs (`ingestion_audit.jsonl` / Azure Log Analytics): 365-day retention in prod.
- **Audit logging:** Every ingestion batch records `pipeline_run_id`, `batch_id`, `source_name`, `file_checksum_sha256`, row counts, watermark transitions, and error messages.
