CREATE SCHEMA IF NOT EXISTS recon;

CREATE TABLE IF NOT EXISTS recon.etl_runs (
    run_id           BIGSERIAL PRIMARY KEY,
    source_file      TEXT NOT NULL,
    started_at       TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    finished_at      TIMESTAMPTZ,
    status           TEXT NOT NULL DEFAULT 'RUNNING',
    rows_read        INTEGER NOT NULL DEFAULT 0,
    rows_loaded      INTEGER NOT NULL DEFAULT 0,
    rows_quarantined INTEGER NOT NULL DEFAULT 0,
    notes            TEXT
);

CREATE TABLE IF NOT EXISTS recon.dim_branch (
    branch_code      TEXT PRIMARY KEY,
    branch_name      TEXT NOT NULL,
    region           TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS recon.fact_transactions (
    tx_id            TEXT PRIMARY KEY,
    branch_code      TEXT NOT NULL REFERENCES recon.dim_branch(branch_code),
    tx_timestamp     TIMESTAMPTZ NOT NULL,
    channel          TEXT NOT NULL,
    gross_amount     NUMERIC(12, 2) NOT NULL CHECK (gross_amount >= 0),
    currency         TEXT NOT NULL DEFAULT 'KES',
    run_id           BIGINT REFERENCES recon.etl_runs(run_id)
);

CREATE TABLE IF NOT EXISTS recon.fact_settlements (
    settlement_ref   TEXT PRIMARY KEY,
    tx_id            TEXT NOT NULL REFERENCES recon.fact_transactions(tx_id),
    settled_at       TIMESTAMPTZ NOT NULL,
    settled_amount   NUMERIC(12, 2) NOT NULL,
    fee_amount       NUMERIC(12, 2) NOT NULL DEFAULT 0,
    run_id           BIGINT REFERENCES recon.etl_runs(run_id)
);

-- Speeds up date-range and branch filters in views and BI queries.
CREATE INDEX IF NOT EXISTS idx_tx_branch_time
    ON recon.fact_transactions (branch_code, tx_timestamp);

CREATE INDEX IF NOT EXISTS idx_settle_tx_id
    ON recon.fact_settlements (tx_id);

INSERT INTO recon.dim_branch (branch_code, branch_name, region)
VALUES
    ('BR-01', 'Westlands Hub', 'Nairobi'),
    ('BR-02', 'Kilimani Desk', 'Nairobi'),
    ('BR-03', 'Nyali Counter', 'Coast')
ON CONFLICT (branch_code) DO NOTHING;