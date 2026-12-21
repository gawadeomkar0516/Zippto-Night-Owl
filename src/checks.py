"""
Day 1 / Step 3 - Verify the cleaned data. Every assert is a claim we can defend in the walkthrough.
Run after clean.py:  python src/checks.py
"""
import json
from pathlib import Path
import pandas as pd

CLEAN, RAW = Path("data/clean"), Path("data/raw")
log = json.loads((CLEAN / "dq_log.json").read_text())
orders = pd.read_csv(CLEAN / "orders_clean.csv", parse_dates=["created_ist"])
refunds = pd.read_csv(CLEAN / "refunds_clean.csv", parse_dates=["refund_created_ist", "order_created_ist"])
stores = pd.read_csv(RAW / "stores.csv")

def check(name, ok):
    print(("PASS  " if ok else "FAIL  ") + name)
    assert ok, name

# the headline numbers
check("Q1  delivered orders after cleaning = 316,981", len(orders) == 316_981)
check("Q10 duplicate rows removed = 3,702", log["duplicate_rows_removed"] == 3_702)
check("Q11 raw rows in UTC = 102,224", log["raw_rows_utc"] == 102_224)

# structural integrity
check("order_id is unique", orders.order_id.is_unique)
check("no test orders left", not orders.order_id.str.startswith("T").any() and not (orders.customer_id == "C_TEST_QA").any())
check("exactly 4 cities", sorted(orders.city.unique()) == ["Bengaluru", "Gurugram", "Hyderabad", "Mumbai"])
check("no missing values in key columns", orders[["customer_id", "store_id", "gmv", "created_ist", "delivered_minutes"]].notna().all().all())
check("all GMV positive (refunds are not in orders)", (orders.gmv > 0).all())
check("duplicate pairs all identical after normalising", log["duplicate_groups_that_disagree_after_normalising"] == 0)
check("cleaned city = store city on every row", log["city_vs_store_mismatch_after_fix"] == 0)

# time logic
check("timestamps span 3 Aug - 22 Nov 2026 (IST)", orders.created_ist.min() >= pd.Timestamp("2026-08-03") and orders.created_ist.max() < pd.Timestamp("2026-11-23"))
night = orders[orders.band == "night"]
check("band = night exactly when IST hour < 4", ((orders.hour < 4) == (orders.band == "night")).all())
check("no night orders before launch (28 Sep)", (~night.since_launch).sum() == 0)
enabled = set(stores.loc[stores.night_enabled, "store_id"])
check("night orders only from night-enabled stores", night.store_id.isin(enabled).all())

# refunds
check("every refund links to a clean delivered order", refunds.parent_order_id.isin(orders.order_id).all())
check("one refund per order at most", refunds.parent_order_id.is_unique)

# reconciliation: nothing lost between raw and clean
reconciled = log["rows_after_dedup"] - log["test_rows_removed"] - log["cancelled_rows_removed"]
check("raw -> clean reconciles to delivered + refund rows", reconciled == len(orders) + len(refunds))
print("\nAll checks passed.")