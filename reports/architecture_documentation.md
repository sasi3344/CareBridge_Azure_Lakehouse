# CareBridge Enterprise Azure Lakehouse – Architecture Documentation

- **Team Members:** Inja Lakshmi Sasidhar Reddy, Yekkaluri Anirudh, A.javeed Basha, Tejaswanth

## 1. Deployed vs. Locally Simulated Components

| Layer | Target Azure Service | Execution Status | Local Equivalent / Artifact |
|---|---|---|---|
| Storage | Azure Data Lake Storage Gen2 (HNS) | **Simulated locally + Documented** | `data/{landing,raw,silver,gold,quarantine}/` with `source=.../ingest_date=.../batch_id=...` |
| Ingestion | Azure Data Factory (ADF) | **Simulated locally + ADF JSON designs** | `ingestion/incremental_ingestion.py` + `config/adf_designs/*.json` |
| Processing | Azure Databricks / PySpark | **Executed locally (real PySpark 4.2.0)** | `pyspark/*.py` (Java 21) |
| Lakehouse | Delta Lake | **Executed locally (real delta-rs 1.6.6)** | Genuine `_delta_log/` ACID tables (`MERGE`, Time Travel, CDF, OPTIMIZE, Z-ORDER) |
| Serving | Azure SQL Database | **Simulated locally + Azure SQL DDL** | SQLite 3 (`data/gold/carebridge_serving.db`) + `sql/*.sql` |
| Identity & Governance | Microsoft Entra ID, RBAC, ACL, Unity Catalog | **Simulated locally + Design docs** | `security/data_masking.py`, `security/permissions.sql`, `security/access_control_design.md` |
| Secrets | Azure Key Vault | **Documented design only** | `.env.example` + `security/key_vault_design.md` |
| Monitoring | ADF Monitor / Azure Monitor / Log Analytics | **Simulated locally + Alert logs** | `monitoring/*.py`, `logs/alerts.jsonl`, `data/state/pipeline_runs.jsonl` |

> Zero Azure cloud resources were claimed as deployed because Azure CLI (`az`) / subscription access is unavailable in this environment.

## 2. End-to-End Lakehouse Architecture (Mermaid)

```mermaid
flowchart LR
    subgraph Sources["Synthetic Source Systems"]
        S1["patients.csv (EHR_CORE)"]
        S2["appointments.csv (BOOKING_PORTAL)"]
        S3["visits.csv (CLINIC_OPD)"]
        S4["billing.csv (BILLING_ERP)"]
        S5["payments.csv (PAYMENT_GATEWAY)"]
        S6["clinics.csv (MASTER_MDM)"]
        S7["cdc_changes.json (PARTNER_CDC_FEED)"]
    end

    subgraph Ingestion["ADF Pattern / Metadata-Driven Ingestion"]
        MD["source_metadata.json"]
        WM["Watermark Manager<br/>(Committed vs Extracted)"]
        ING["incremental_ingestion.py<br/>(SHA-256 + Retries + Audit)"]
    end

    subgraph ADLS["Lakehouse Storage Zones (ADLS Gen2 Pattern)"]
        LND["Landing Zone<br/>(Immutable Original Files)"]
        BRZ["Bronze / Raw Delta<br/>(Original + Metadata)"]
        SLV["Silver / Validated Delta<br/>(Standardized, Deduped, MERGE)"]
        QRN["Quarantine Zone<br/>(Rejects + Reason + Raw JSON)"]
        GLD["Gold / Curated Delta<br/>(KPIs + Masked SCD2)"]
    end

    subgraph CDC["CDC & SCD Type 2"]
        SCD["cdc_processor.py<br/>(INSERT/UPDATE/SOFT DELETE)"]
        BC["billing_correction.py<br/>(MERGE, No Double-Count)"]
    end

    subgraph DQ["Quality & Governance"]
        GATE["Publication Gate<br/>(Critical Rules + Reconciliation)"]
        SEC["PII Masking & RBAC<br/>(INGESTION / TRANSFORM / ANALYTICS)"]
    end

    subgraph Serving["Serving & Consumption"]
        SQL["SQLite / Azure SQL<br/>(Tables + Views + 7 Queries)"]
        BI["Executive Dashboard Queries"]
    end

    Sources --> ING
    MD --> ING
    WM <--> ING
    ING --> LND --> BRZ
    BRZ --> SLV
    SLV --> QRN
    BRZ --> SCD --> SLV
    BC --> SLV
    SLV --> GATE
    GATE -- "APPROVED" --> GLD
    GATE -- "BLOCKED" --> QRN
    SEC --> GLD
    GLD --> SQL --> BI
```

## 3. Data Flow & Partitioning Strategy

```mermaid
flowchart TD
    A["Raw File<br/>(source=appointments/ingest_date=YYYY-MM-DD/batch_id=...)"] --> B["Bronze Delta<br/>Partitioned by _ingest_date"]
    B --> C["PySpark Standardization<br/>(Timestamps, Statuses, Clinic Aliases)"]
    C --> D["Deterministic Deduplication<br/>(source_sequence -> updated_at -> row hash)"]
    D --> E{"Critical Validation<br/>PK / TS / FK / Financials"}
    E -- "Valid" --> F["Silver Delta (MERGE)<br/>Partitioned by event_month (YYYY-MM)"]
    E -- "Invalid" --> G["Quarantine CSV<br/>(Reason + Raw JSON + Batch ID)"]
    F --> H{"Reconciliation &<br/>Publication Gate"}
    H -- "Pass" --> I["Gold Delta + SQL Serving<br/>(PII Masked/Excluded)"]
    H -- "Fail" --> J["HOLD Gold + Emit Alert"]
```

### Partitioning Justification & Small-File Control
- **Raw / Landing & Bronze:** Partitioned by `source=<entity>/ingest_date=YYYY-MM-DD/batch_id=<id>` to guarantee immutable lineage, safe replay, and clear auditability.
- **Silver fact tables (`appointments`, `visits`, `billing`, `payments`):** Partitioned by **`YYYY-MM` month** rather than daily date or clinic ID to avoid excessive small files (with 16,500 rows spread over ~9 months, monthly partitioning produces balanced files instead of 270+ tiny daily folders).
- **Small-file compaction:** Demonstrated via Delta Lake `OPTIMIZE` (`compact()`) and `Z-ORDER` (`clinic_id`) in `extensions/optimization.py`.

## 4. Failure-Recovery Workflow

```mermaid
flowchart TD
    START["Batch Start"] --> EXT["Extract Source & Compute SHA-256"]
    EXT --> CAND["Record Candidate Watermark<br/>(NOT Committed)"]
    CAND --> CHK1{"Write & Transform OK?"}
    CHK1 -- "No" --> HOLD["Hold Committed Watermark<br/>Save FAILED Checkpoint + Alert"]
    HOLD --> REPLAY["Restore Watermark / Resume<br/>from Failed Stage"]
    REPLAY --> EXT
    CHK1 -- "Yes" --> MERGE["Delta MERGE (Idempotent)"]
    MERGE --> DQ{"Quality Gate &<br/>Reconciliation OK?"}
    DQ -- "No" --> BLOCK["Block Gold Publication<br/>Keep Valid Silver + Quarantine Rejects"]
    DQ -- "Yes" --> PUB["Publish Gold + Commit Watermark<br/>+ Load SQL Serving"]
```
