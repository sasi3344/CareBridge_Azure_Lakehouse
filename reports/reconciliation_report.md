# CareBridge Source-to-Target & Financial Reconciliation Report

- **Team Members:** Inja Lakshmi Sasidhar Reddy, Yekkaluri Anirudh, A.javeed Basha, Tejaswanth
- **Overall Reconciled:** **TRUE** (`count_variance = 0` on every dataset; financial variance `0.00`)
- **Evidence:** [`reports/evidence/reconciliation_results.json`](evidence/reconciliation_results.json) & [`reports/evidence/Q4_billing_reconciliation.csv`](evidence/Q4_billing_reconciliation.csv)

## 1. Record Count Reconciliation
Formula: `source_total_records = deduped_duplicates + silver_accepted + quarantined_rejected`

| Dataset | Source Total | Deduped | Silver Accepted | Quarantined | Variance | Balanced |
|---|---:|---:|---:|---:|---:|---|
| `clinics` | 12 | 0 | 12 | 0 | 0 | YES |
| `patients` | 3,568 | 60 | 3,500 | 8 | 0 | YES |
| `appointments` | 16,842 | 250 | 16,512 | 80 | 0 | YES |
| `visits` | 11,345 | 120 | 11,200 | 25 | 0 | YES |
| `billing` | 6,302 | 80 | 6,200 | 22 | 0 | YES |
| `payments` | 5,868 | 60 | 5,800 | 8 | 0 | YES |

## 2. Financial Total Parity (Post-Correction)
| Check | Expected | Actual | Variance | Matched |
|---|---:|---:|---:|---|
| Silver `gross - discount == net` | `28,399,182.27` | `28,399,182.27` | `0.00` | YES |
| Silver vs Gold Net Revenue | `28,399,182.27` | `28,399,182.27` | `0.00` | YES |
| Gold vs SQL Serving Net Revenue | `28,399,182.27` | `28,399,182.27` | `0.00` | YES |

## 3. Accounts Receivable (Query 4)
| Reconciliation Status | Bills | Gross Amount | Discount | Net Amount | Total Paid | Balance Due |
|---|---:|---:|---:|---:|---:|---:|
| `FULLY_PAID` | 2,961 | 14,862,621.18 | 1,214,312.04 | 13,648,309.14 | 13,648,309.14 | 0.00 |
| `UNPAID` | 1,660 | 8,285,240.97 | 718,236.43 | 7,567,004.54 | 0.00 | 7,567,004.54 |
| `PARTIALLY_PAID` | 943 | 4,725,616.16 | 398,892.55 | 4,326,723.61 | 1,915,518.96 | 2,411,204.65 |
| `OVERPAID` | 636 | 3,126,751.82 | 269,606.84 | 2,857,144.98 | 2,976,619.74 | -119,474.76 |
