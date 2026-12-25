# A test harness that simulates messy exports

# This script deliberately plants three defects: 
# missing settlements (delayed payouts), 
# amount mismatches (partial/short payouts),
# corrupt rows (bad dates, negative/non-numeric amounts, unknown branches).

import csv
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

Path("data/raw").mkdir(parents=True, exist_ok=True)
random.seed(42)

branches = ["BR-01", "BR-02", "BR-03"]
channels = ["MOBILE_MONEY", "CARD", "CASH"]
base_time = datetime(2026, 12, 10, 8, 0, tzinfo=timezone.utc)

tx_rows = []
settle_rows = []

for i in range(1, 201):
    tx_id = f"TX-{i:04d}"
    branch = random.choice(branches)
    channel = random.choice(channels)
    ts = base_time + timedelta(hours=random.randint(0, 120))
    gross = round(random.uniform(500, 15000), 2)
    tx_rows.append([tx_id, branch, ts.isoformat(), channel, gross, "KES"])

    if i % 13 != 0:
        # Force 12% fee on every 37th row to simulate fee drift.
        fee = round(gross * (0.12 if i % 37 == 0 else 0.015), 2)
        mismatch = 250.0 if i % 29 == 0 else 0.0
        settled = round(gross - fee - mismatch, 2)
        settle_rows.append([f"SET-{i:04d}", tx_id, (ts + timedelta(hours=2)).isoformat(), settled, fee])

# Corrupt rows to test quarantine handling before database insertion.
tx_rows.append(["TX-BAD-1", "BR-01", "not-a-date", "MOBILE_MONEY", "-50", "KES"])
tx_rows.append(["TX-BAD-2", "BR-99", base_time.isoformat(), "CASH", "abc", "KES"])

with open("data/raw/transactions.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["tx_id", "branch_code", "tx_timestamp", "channel", "gross_amount", "currency"])
    w.writerows(tx_rows)

with open("data/raw/settlements.csv", "w", newline="", encoding="utf-8") as f:
    w = csv.writer(f)
    w.writerow(["settlement_ref", "tx_id", "settled_at", "settled_amount", "fee_amount"])
    w.writerows(settle_rows)

print("Generated sample CSVs in data/raw/")