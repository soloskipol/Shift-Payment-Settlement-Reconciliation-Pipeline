# Shift-Payment-Settlement-Reconciliation-Pipeline
An end-to-end data analytics and analytics engineering project that ingests daily POS/transaction exports and settlement records in Python, enforces idempotency and quarantine controls in PostgreSQL, reconciles variances via SQL views, and surfaces executive, operational, and audit views in Power BI.

## Project Overview
Shift Settlement Reconciliation Pipeline is an end-to-end data analytics and analytics engineering project built around daily point-of-sale (POS), mobile-money, and settlement batch workflows. The project covers the full lifecycle from Python ingestion and validation to PostgreSQL/pgAdmin warehousing, SQL reconciliation views, and interactive reporting in Power BI.

Cleaned, validated records are stored in PostgreSQL and connected to Power BI so reports can refresh directly as new batches arrive. Rather than stopping at top-level sales totals, the solution highlights cash leakage, delayed payouts, fee drift, and batch-level auditability—giving finance leads and hiring managers clear proof of both business impact and pipeline reliability.

## Business Questions & Decision Value
- **Revenue & payout integrity:** Which branches and payment channels have the widest gap between gross sales and settled funds, and how much cash is tied up in unsettled transactions?
- **Fee governance:** Where is effective fee percentage drifting above expected thresholds, and is margin erosion isolated to a specific channel?
- **Exception triage:** Which exact transactions require finance follow-up due to missing settlements, payout mismatches, or abnormal fees?
- **Data trustworthiness:** Did the latest ingestion batch complete cleanly, how many records were quarantined, and does re-running a batch preserve idempotency?

## Tools Used
- **Python (`psycopg`)** – Batch ingestion, schema/value validation, quarantine routing, and idempotent loading
- **PostgreSQL / pgAdmin** – Relational schema (`recon`), constraints, audit logging (`etl_runs`), and SQL reconciliation views
- **SQL** – Joins, aggregations, `CASE` exception classification, and variance calculations
- **Power BI** – Multi-page interactive reporting, DAX measures, cross-filtering, and executive/ops storytelling

## Data Cleaning & Controls
- **Input validation & quarantine:** Malformed rows (invalid timestamps, unknown branch codes, negative or non-numeric amounts) are diverted to `data/quarantine/tx_rejected.csv` with a `reject_reason` instead of failing the batch.
- **Idempotent ingestion:** Uses `ON CONFLICT DO NOTHING` so re-ingesting an already processed file records the run in `etl_runs` without duplicating revenue.
- **Financial precision:** Uses `NUMERIC(12, 2)` for monetary columns and `CHECK` constraints to prevent negative gross sales.
- **Auditability:** Tracks `rows_read`, `rows_loaded`, `rows_quarantined`, timestamps, and run status per batch.

## Dashboard
The Power BI report is organized into three focused pages using a consistent cream-and-green theme:
- **Overview** – Executive view of gross sales, settled funds, net variance, variance rate, unsettled counts, daily trends, and branch/channel breakdowns.
- **Exceptions** – Action queue for finance operations with KPI counts by anomaly type, cross-filtering charts, and a sortable transaction-level investigation table.
- **Pipeline Health** – Engineering and audit view showing batch counts, read/loaded/quarantined volume, run history, and controls notes.

## Interactive Dashboard
Users can filter and cross-examine performance dynamically by:
- Date
- Branch
- Payment Channel
- Anomaly Type

## Key Insights & Recruiter Takeaways
- **Protects working capital:** Separates true revenue from delayed or short settlements so teams can chase missing payouts faster.
- **Catches silent margin leaks:** Surfaces fee-drift exceptions that blended daily averages often hide.
- **Bridges analytics and engineering:** Demonstrates end-to-end ownership—from raw CSV validation and SQL modeling to stakeholder-ready DAX metrics.

## Repository Structure
```text
shift-settlement-pipeline/
├── assets/                  # Dashboard screenshots for README preview
├── data/
│   ├── raw/                 # Synthetic sample CSV batches
│   └── quarantine/          # Rejected rows from validation
├── sql/
│   ├── 01_schema.sql        # Tables, constraints, indexes, and seed branches
│   └── 02_views.sql         # Reconciliation and anomaly SQL views
├── src/
│   ├── generate_sample.py   # Synthetic data generator with planted edge cases
│   └── ingest.py            # Idempotent loader and quarantine writer
├── powerbi/
│   └── settlement_recon.pbix
├── requirements.txt
└── README.md
