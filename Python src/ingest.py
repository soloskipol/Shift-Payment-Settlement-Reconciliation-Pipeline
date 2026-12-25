# An automated intake gate. It validates each row, diverts broken lines to data/quarantine/tx_rejected.csv
# So one bad record does not abort the whole batch, records counts in recon.etl_runs
# Uses ON CONFLICT ... DO NOTHING so re-running the same file does not double-count revenue.


import csv
import os
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
import psycopg

DSN = os.getenv("PG_DSN", "dbname=settlement_recon user=postgres password=postgres host=localhost port=5432")
VALID_BRANCHES = {"BR-01", "BR-02", "BR-03"}


def parse_tx_row(row: dict) -> tuple[bool, str, tuple | None]:
    try:
        tx_id = row["tx_id"].strip()
        branch = row["branch_code"].strip()
        if branch not in VALID_BRANCHES:
            return False, "unknown_branch", None
        ts = datetime.fromisoformat(row["tx_timestamp"].strip())
        channel = row["channel"].strip()
        gross = Decimal(row["gross_amount"].strip())
        if gross < 0 or not tx_id:
            return False, "invalid_amount_or_id", None
        currency = (row.get("currency") or "KES").strip()
        return True, "", (tx_id, branch, ts, channel, gross, currency)
    except (KeyError, ValueError, InvalidOperation) as exc:
        return False, f"parse_error:{exc}", None


def load_transactions(conn, csv_path: Path, quarantine_path: Path) -> None:
    quarantine_path.parent.mkdir(parents=True, exist_ok=True)
    rows_read = rows_loaded = rows_quarantined = 0
    quarantined = []

    with conn.cursor() as cur:
        cur.execute(
            "INSERT INTO recon.etl_runs (source_file, status) VALUES (%s, 'RUNNING') RETURNING run_id",
            (str(csv_path),),
        )
        run_id = cur.fetchone()[0]

        with open(csv_path, newline="", encoding="utf-8") as f:
            reader = csv.DictReader(f)
            for row in reader:
                rows_read += 1
                ok, reason, parsed = parse_tx_row(row)
                if not ok:
                    rows_quarantined += 1
                    quarantined.append({**row, "reject_reason": reason})
                    continue

                cur.execute(
                    """
                    INSERT INTO recon.fact_transactions
                        (tx_id, branch_code, tx_timestamp, channel, gross_amount, currency, run_id)
                    VALUES (%s, %s, %s, %s, %s, %s, %s)
                    ON CONFLICT (tx_id) DO NOTHING
                    """,
                    (*parsed, run_id),
                )
                rows_loaded += cur.rowcount

        cur.execute(
            """
            UPDATE recon.etl_runs
            SET finished_at = NOW(), status = 'SUCCESS',
                rows_read = %s, rows_loaded = %s, rows_quarantined = %s
            WHERE run_id = %s
            """,
            (rows_read, rows_loaded, rows_quarantined, run_id),
        )

    if quarantined:
        with open(quarantine_path, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(quarantined[0].keys()))
            w.writeheader()
            w.writerows(quarantined)

    print(f"Run {run_id}: read={rows_read}, loaded={rows_loaded}, quarantined={rows_quarantined}")


def load_settlements(conn, csv_path: Path) -> None:
    with conn.cursor() as cur:
        cur.execute("SELECT COALESCE(MAX(run_id), 1) FROM recon.etl_runs")
        run_id = cur.fetchone()[0]

        with open(csv_path, newline="", encoding="utf-8") as f:
            for row in csv.DictReader(f):
                cur.execute(
                    """
                    INSERT INTO recon.fact_settlements
                        (settlement_ref, tx_id, settled_at, settled_amount, fee_amount, run_id)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    ON CONFLICT (settlement_ref) DO NOTHING
                    """,
                    (
                        row["settlement_ref"].strip(),
                        row["tx_id"].strip(),
                        datetime.fromisoformat(row["settled_at"].strip()),
                        Decimal(row["settled_amount"].strip()),
                        Decimal(row["fee_amount"].strip()),
                        run_id,
                    ),
                )


if __name__ == "__main__":
    with psycopg.connect(DSN) as conn:
        load_transactions(conn, Path("data/raw/transactions.csv"), Path("data/quarantine/tx_rejected.csv"))
        load_settlements(conn, Path("data/raw/settlements.csv"))
        conn.commit()