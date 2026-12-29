# CareBridge SQL Serving – Analytical Query Outputs

## Q1_daily_appointments: Daily appointments by clinic, city and booking channel

| appointment_date   | clinic_id   | clinic_name              | city      | booking_channel   |   total_appointments |   completed_count |   cancelled_count |   no_show_count |
|:-------------------|:------------|:-------------------------|:----------|:------------------|---------------------:|------------------:|------------------:|----------------:|
| 2025-09-29         | CLN-001     | CareBridge Indiranagar   | Bengaluru | PARTNER_REFERRAL  |                    1 |                 1 |                 0 |               0 |
| 2025-09-29         | CLN-001     | CareBridge Indiranagar   | Bengaluru | PHONE             |                    1 |                 1 |                 0 |               0 |
| 2025-09-29         | CLN-001     | CareBridge Indiranagar   | Bengaluru | WALK_IN           |                    1 |                 1 |                 0 |               0 |
| 2025-09-29         | CLN-002     | CareBridge Koramangala   | Bengaluru | PARTNER_REFERRAL  |                    1 |                 1 |                 0 |               0 |
| 2025-09-29         | CLN-002     | CareBridge Koramangala   | Bengaluru | WEB_PORTAL        |                    1 |                 0 |                 1 |               0 |
| 2025-09-29         | CLN-003     | CareBridge Banjara Hills | Hyderabad | MOBILE_APP        |                    2 |                 0 |                 1 |               0 |
| 2025-09-29         | CLN-003     | CareBridge Banjara Hills | Hyderabad | PARTNER_REFERRAL  |                    1 |                 1 |                 0 |               0 |
| 2025-09-29         | CLN-003     | CareBridge Banjara Hills | Hyderabad | WALK_IN           |                    1 |                 1 |                 0 |               0 |
| 2025-09-29         | CLN-003     | CareBridge Banjara Hills | Hyderabad | WEB_PORTAL        |                    1 |                 1 |                 0 |               0 |
| 2025-09-29         | CLN-004     | CareBridge Gachibowli    | Hyderabad | UNSPECIFIED       |                    1 |                 0 |                 0 |               0 |
| 2025-09-29         | CLN-005     | CareBridge Adyar         | Chennai   | MOBILE_APP        |                    2 |                 0 |                 0 |               1 |
| 2025-09-29         | CLN-005     | CareBridge Adyar         | Chennai   | PARTNER_REFERRAL  |                    1 |                 1 |                 0 |               0 |
| 2025-09-29         | CLN-005     | CareBridge Adyar         | Chennai   | PHONE             |                    1 |                 1 |                 0 |               0 |
| 2025-09-29         | CLN-006     | CareBridge Velachery     | Chennai   | MOBILE_APP        |                    1 |                 1 |                 0 |               0 |
| 2025-09-29         | CLN-006     | CareBridge Velachery     | Chennai   | WALK_IN           |                    1 |                 0 |                 0 |               1 |

## Q2_clinic_rates: Appointment completion, cancellation and no-show rates by clinic

| clinic_id   | clinic_name              | city      | region   |   total_appointments |   completion_rate_pct |   cancellation_rate_pct |   no_show_rate_pct |
|:------------|:-------------------------|:----------|:---------|---------------------:|----------------------:|------------------------:|-------------------:|
| CLN-012     | CareBridge Park Street   | Kolkata   | East     |                 1378 |                 50.22 |                   17.2  |              11.25 |
| CLN-001     | CareBridge Indiranagar   | Bengaluru | South    |                 1350 |                 50.07 |                   17.33 |              12.89 |
| CLN-009     | CareBridge Saket         | Delhi     | North    |                 1357 |                 49.89 |                   17.83 |              13.19 |
| CLN-006     | CareBridge Velachery     | Chennai   | South    |                 1382 |                 49.42 |                   17.8  |              12.52 |
| CLN-005     | CareBridge Adyar         | Chennai   | South    |                 1357 |                 48.78 |                   18.94 |              11.42 |
| CLN-002     | CareBridge Koramangala   | Bengaluru | South    |                 1401 |                 48.54 |                   17.84 |              12.85 |
| CLN-011     | CareBridge Salt Lake     | Kolkata   | East     |                 1403 |                 47.97 |                   17.89 |              12.97 |
| CLN-004     | CareBridge Gachibowli    | Hyderabad | South    |                 1389 |                 47.88 |                   18.14 |              12.96 |
| CLN-007     | CareBridge Bandra        | Mumbai    | West     |                 1362 |                 47.65 |                   19.9  |              12.85 |
| CLN-003     | CareBridge Banjara Hills | Hyderabad | South    |                 1411 |                 47.48 |                   19.06 |              13.47 |
| CLN-008     | CareBridge Hinjewadi     | Pune      | West     |                 1370 |                 45.69 |                   19.34 |              15.11 |
| CLN-010     | CareBridge Sector 62     | Noida     | North    |                 1352 |                 45.04 |                   18.12 |              13.83 |

## Q3_monthly_revenue: Monthly gross revenue, discounts and net revenue by clinic

| revenue_month   | clinic_id   | clinic_name              | city      |   total_bills |   gross_revenue |   total_discounts |   net_revenue |
|:----------------|:------------|:-------------------------|:----------|--------------:|----------------:|------------------:|--------------:|
| 2025-12         | CLN-003     | CareBridge Banjara Hills | Hyderabad |             3 |        19296.5  |              0    |      19296.5  |
| 2025-12         | CLN-002     | CareBridge Koramangala   | Bengaluru |             4 |        22464    |           3339.79 |      19124.2  |
| 2025-12         | CLN-010     | CareBridge Sector 62     | Noida     |             4 |        21105.9  |           2442.31 |      18663.6  |
| 2025-12         | CLN-001     | CareBridge Indiranagar   | Bengaluru |             3 |        17840    |           1725.92 |      16114.1  |
| 2025-12         | CLN-009     | CareBridge Saket         | Delhi     |             3 |         9567.5  |            120.67 |       9446.83 |
| 2025-12         | CLN-011     | CareBridge Salt Lake     | Kolkata   |             1 |         8520    |              0    |       8520    |
| 2025-12         | CLN-005     | CareBridge Adyar         | Chennai   |             2 |         8475.93 |            423.8  |       8052.13 |
| 2025-12         | CLN-012     | CareBridge Park Street   | Kolkata   |             1 |         6749.79 |           1012.47 |       5737.32 |
| 2025-12         | CLN-008     | CareBridge Hinjewadi     | Pune      |             1 |         5811.16 |            871.67 |       4939.49 |
| 2025-12         | CLN-006     | CareBridge Velachery     | Chennai   |             1 |         5397.01 |            539.7  |       4857.31 |
| 2025-12         | CLN-007     | CareBridge Bandra        | Mumbai    |             1 |         5027.95 |            754.19 |       4273.76 |
| 2025-12         | CLN-004     | CareBridge Gachibowli    | Hyderabad |             2 |         2351.98 |            110.56 |       2241.42 |
| 2025-11         | CLN-007     | CareBridge Bandra        | Mumbai    |             5 |        27054.3  |           2399.88 |      24654.5  |
| 2025-11         | CLN-005     | CareBridge Adyar         | Chennai   |             4 |        22764.4  |           2658.21 |      20106.2  |
| 2025-11         | CLN-009     | CareBridge Saket         | Delhi     |             3 |        17915.9  |            317.85 |      17598.1  |

## Q4_billing_reconciliation: Billing/payment reconciliation (unpaid, partially paid, fully paid, overpaid)

| reconciliation_status   |   bill_count |   gross_amount |   discount_amount |   net_amount |   total_paid |      balance_due |
|:------------------------|-------------:|---------------:|------------------:|-------------:|-------------:|-----------------:|
| FULLY_PAID              |         2961 |    1.48626e+07 |       1.21431e+06 |  1.36483e+07 |  1.36483e+07 |       0          |
| UNPAID                  |         1660 |    8.28524e+06 |  718236           |  7.567e+06   |  0           |       7.567e+06  |
| PARTIALLY_PAID          |          943 |    4.72562e+06 |  398893           |  4.32672e+06 |  1.91552e+06 |       2.4112e+06 |
| OVERPAID                |          636 |    3.12675e+06 |  269607           |  2.85714e+06 |  2.97662e+06 | -119475          |

## Q5_patient_visit_frequency: Patient visit frequency (synthetic patient_id only, NO PII)

| patient_id   |   total_visits |   unique_clinics_visited | first_visit_date   | last_visit_date   |
|:-------------|---------------:|-------------------------:|:-------------------|:------------------|
| PAT-01588    |             11 |                        7 | 2025-02-04         | 2025-09-20        |
| PAT-00449    |             10 |                        7 | 2025-02-04         | 2025-08-31        |
| PAT-01298    |             10 |                        7 | 2025-01-26         | 2025-09-03        |
| PAT-02371    |             10 |                        6 | 2025-03-08         | 2025-12-04        |
| PAT-02905    |             10 |                        7 | 2025-01-09         | 2025-09-09        |
| PAT-03457    |             10 |                        9 | 2025-01-04         | 2025-08-28        |
| PAT-00856    |              9 |                        5 | 2025-03-23         | 2025-09-18        |
| PAT-00909    |              9 |                        7 | 2025-03-17         | 2025-09-27        |
| PAT-01668    |              9 |                        7 | 2025-02-21         | 2025-09-11        |
| PAT-01705    |              9 |                        6 | 2025-02-08         | 2025-06-25        |
| PAT-02352    |              9 |                        8 | 2025-01-30         | 2025-08-10        |
| PAT-02421    |              9 |                        7 | 2025-01-07         | 2025-09-28        |
| PAT-02522    |              9 |                        6 | 2025-03-14         | 2025-09-17        |
| PAT-02715    |              9 |                        5 | 2025-02-01         | 2025-09-21        |
| PAT-02724    |              9 |                        7 | 2025-02-11         | 2025-09-23        |

## Q6_clinic_scorecard: Clinic operational scorecard (appointments + visits + billing + revenue)

| clinic_id   | clinic_name              | city      |   total_appointments |   completion_rate_pct |   total_visits |   total_bills |   net_revenue |   total_collected |   collection_rate_pct |   unpaid_bills |   overpaid_bills |
|:------------|:-------------------------|:----------|---------------------:|----------------------:|---------------:|--------------:|--------------:|------------------:|----------------------:|---------------:|-----------------:|
| CLN-002     | CareBridge Koramangala   | Bengaluru |                 1401 |                 48.54 |            957 |           554 |   2.50049e+06 |       1.65199e+06 |                 66.07 |            138 |               69 |
| CLN-005     | CareBridge Adyar         | Chennai   |                 1357 |                 48.78 |            940 |           511 |   2.44376e+06 |       1.6151e+06  |                 66.09 |            138 |               62 |
| CLN-010     | CareBridge Sector 62     | Noida     |                 1352 |                 45.04 |            920 |           519 |   2.43045e+06 |       1.4898e+06  |                 61.3  |            144 |               56 |
| CLN-004     | CareBridge Gachibowli    | Hyderabad |                 1389 |                 47.88 |            926 |           505 |   2.38578e+06 |       1.53016e+06 |                 64.14 |            134 |               47 |
| CLN-008     | CareBridge Hinjewadi     | Pune      |                 1370 |                 45.69 |            911 |           535 |   2.36996e+06 |       1.513e+06   |                 63.84 |            154 |               49 |
| CLN-006     | CareBridge Velachery     | Chennai   |                 1382 |                 49.42 |            947 |           498 |   2.36962e+06 |       1.66065e+06 |                 70.08 |            118 |               47 |
| CLN-007     | CareBridge Bandra        | Mumbai    |                 1362 |                 47.65 |            929 |           538 |   2.36245e+06 |       1.52798e+06 |                 64.68 |            154 |               65 |
| CLN-011     | CareBridge Salt Lake     | Kolkata   |                 1403 |                 47.97 |            955 |           503 |   2.36111e+06 |       1.60688e+06 |                 68.06 |            122 |               43 |
| CLN-003     | CareBridge Banjara Hills | Hyderabad |                 1411 |                 47.48 |            967 |           520 |   2.33456e+06 |       1.4833e+06  |                 63.54 |            143 |               47 |
| CLN-012     | CareBridge Park Street   | Kolkata   |                 1378 |                 50.22 |            939 |           512 |   2.32689e+06 |       1.51778e+06 |                 65.23 |            136 |               61 |
| CLN-001     | CareBridge Indiranagar   | Bengaluru |                 1350 |                 50.07 |            902 |           498 |   2.28404e+06 |       1.55228e+06 |                 67.96 |            122 |               40 |
| CLN-009     | CareBridge Saket         | Delhi     |                 1357 |                 49.89 |            907 |           507 |   2.23008e+06 |       1.39153e+06 |                 62.4  |            157 |               50 |

## Q7_scd2_historical_lookup: Historical SCD Type 2 patient lookup valid on 2025-06-15

| patient_id   | full_name_masked   | city   | source_system   | effective_from      | effective_to        |   current_flag |   is_deleted |   version_number |
|:-------------|:-------------------|:-------|:----------------|:--------------------|:--------------------|---------------:|-------------:|-----------------:|
| PAT-00001    | A***S*** (#ADDF51) | Mumbai | EHR_CORE        | 2025-06-01 09:00:00 | 2025-08-15 14:30:00 |              0 |            0 |                2 |
| PAT-00002    | M***K*** (#27C9D6) | Mumbai | EHR_CORE        | 2025-02-01 00:00:00 | 9999-12-31 23:59:59 |              1 |            0 |                1 |
| PAT-00003    | A***K*** (#EF05F5) | Mumbai | PARTNER_PORTAL  | 2025-02-16 00:00:00 | 2025-07-12 02:00:00 |              0 |            0 |                1 |
