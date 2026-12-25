CREATE OR REPLACE VIEW recon.vw_daily_reconciliation AS
SELECT
    DATE(t.tx_timestamp AT TIME ZONE 'Africa/Nairobi') AS tx_date,
    t.branch_code,
    b.branch_name,
    t.channel,
    COUNT(t.tx_id) AS tx_count,
    SUM(t.gross_amount) AS gross_sales,
    COALESCE(SUM(s.settled_amount), 0) AS total_settled,
    COALESCE(SUM(s.fee_amount), 0) AS total_fees,
    -- Positive means sales exceed settled payouts plus fees (shortfall/unsettled).
    SUM(t.gross_amount) - COALESCE(SUM(s.settled_amount), 0) - COALESCE(SUM(s.fee_amount), 0) AS net_variance,
    COUNT(*) FILTER (WHERE s.settlement_ref IS NULL) AS unsettled_tx_count
FROM recon.fact_transactions t
JOIN recon.dim_branch b ON b.branch_code = t.branch_code
LEFT JOIN recon.fact_settlements s ON s.tx_id = t.tx_id
GROUP BY 1, 2, 3, 4;

CREATE OR REPLACE VIEW recon.vw_anomalies AS
SELECT
    t.tx_id,
    t.branch_code,
    t.channel,
    t.gross_amount,
    s.settlement_ref,
    s.settled_amount,
    s.fee_amount,
    CASE
        WHEN s.settlement_ref IS NULL THEN 'MISSING_SETTLEMENT'
        WHEN ABS((t.gross_amount - s.fee_amount) - s.settled_amount) > 1.00 THEN 'AMOUNT_MISMATCH'
        WHEN s.fee_amount < 0 OR (s.fee_amount / NULLIF(t.gross_amount, 0)) > 0.05 THEN 'FEE_DRIFT'
        ELSE 'OK'
    END AS anomaly_type
FROM recon.fact_transactions t
LEFT JOIN recon.fact_settlements s ON s.tx_id = t.tx_id
WHERE
    s.settlement_ref IS NULL
    OR ABS((t.gross_amount - s.fee_amount) - s.settled_amount) > 1.00
    OR s.fee_amount < 0
    OR (s.fee_amount / NULLIF(t.gross_amount, 0)) > 0.05;