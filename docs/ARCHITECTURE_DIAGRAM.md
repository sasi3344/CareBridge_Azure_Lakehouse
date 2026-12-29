# CareBridge Enterprise Azure Lakehouse – Architecture Diagram

- **Team Members:** Inja Lakshmi Sasidhar Reddy, Yekkaluri Anirudh, A.javeed Basha, Tejaswanth

## PNG Architecture Diagram

![CareBridge Enterprise Azure Lakehouse Architecture](architecture_diagram.png)

## Mermaid Architecture Diagram

```mermaid
flowchart LR
    subgraph Sources["Synthetic Source Systems"]
        S1["patients.csv (3,568)"]
        S2["appointments.csv (16,842)"]
        S3["visits.csv (11,345)"]
        S4["billing.csv (6,302)"]
        S5["payments.csv (5,868)"]
        S6["clinics.csv (12)"]
        S7["cdc_changes.json (166)"]
    end

    subgraph Ingestion["ADF Pattern / Metadata-Driven Ingestion"]
        MD["source_metadata.json"]
        WM["Watermark Manager (Committed vs Extracted)"]
        ING["incremental_ingestion.py (SHA-256 + 3x Retries)"]
    end

    subgraph ADLS["Lakehouse Storage Zones (ADLS Gen2 Pattern)"]
        LND["Landing (Immutable Original Files)"]
        BRZ["Bronze / Raw Delta (44,103 rows)"]
        SLV["Silver / Validated Delta (MERGE + SCD2)"]
        QRN["Quarantine (143 Rejects + Reasons)"]
        GLD["Gold / Curated Delta (PII Masked)"]
    end

    subgraph CDC["CDC & Billing Corrections"]
        SCD["cdc_processor.py (Soft Delete + seq Guard)"]
        BC["billing_correction.py (MERGE, No Dupes)"]
    end

    subgraph Serving["Serving & Analytics"]
        SQL["SQLite 3 / Azure SQL DDL (7 Queries)"]
        BI["Dashboard Queries"]
    end

    Sources --> ING
    MD --> ING
    WM <--> ING
    ING --> LND --> BRZ
    BRZ --> SLV
    SLV --> QRN
    BRZ --> SCD --> SLV
    BC --> SLV
    SLV --> GLD --> SQL --> BI
```

## Full Documentation
For deployed-vs-simulated component mapping, partitioning justification, and failure-recovery flowcharts, see [`reports/architecture_documentation.md`](../reports/architecture_documentation.md).
