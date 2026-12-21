"""
Day 1 / Step 2 - Cleaning pipeline (covers requirement M1: data quality).

Raw CSVs in data/raw  ->  clean tables in data/clean + data/clean/dq_log.json

Every fix is counted BEFORE and AFTER so the report can quote exact numbers.
Run from the repo root:  python src/clean.py
"""
import json
from pathlib import Path

import pandas as pd

RAW, CLEAN = Path("data/raw"), Path("data/clean")
CLEAN.mkdir(parents=True, exist_ok=True)

LAUNCH_IST = pd.Timestamp("2026-09-28 00:00:00")   # night delivery launch (IST)
DATA_START = pd.Timestamp("2026-08-03")             # week 1 starts Monday 3 Aug
IST_OFFSET = pd.Timedelta(hours=5, minutes=30)

# Every raw spelling (after strip + lowercase) -> canonical city
CITY_MAP = {
    "bengaluru": "Bengaluru", "bangalore": "Bengaluru", "blr": "Bengaluru",
    "mumbai": "Mumbai", "bombay": "Mumbai",
    "gurugram": "Gurugram", "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad", "hyd": "Hyderabad",
}
COMPARE_COLS = ["customer_id", "store_id", "rider_id", "city", "created_ist", "status",
                "gmv", "discount", "delivery_fee", "promised_minutes", "delivered_minutes"]


def main():
    log = {}
    raw = pd.read_csv(RAW / "orders.csv")
    df = raw.copy()
    log["raw_rows"] = len(raw)
    log["raw_unique_order_ids"] = int(raw.order_id.nunique())
    log["raw_status_counts"] = raw.status.value_counts().to_dict()

    # ---- 1. City spellings: strip whitespace, lowercase, map to 4 cities ----------
    df["city_raw"] = df.city
    df["city"] = df.city.str.strip().str.lower().map(CITY_MAP)
    assert df.city.notna().all(), "unmapped city spelling found"
    log["city_raw_spellings"] = int(df.city_raw.nunique())
    log["city_rows_changed"] = int((df.city_raw != df.city).sum())
    log["city_after"] = df.city.value_counts().to_dict()
    # sanity: the cleaned city must now agree with the store's city for EVERY row
    stores = pd.read_csv(RAW / "stores.csv")
    chk = df.merge(stores[["store_id", "city"]].rename(columns={"city": "store_city"}), on="store_id")
    log["city_vs_store_mismatch_after_fix"] = int((chk.city != chk.store_city).sum())

    # ---- 2. Timestamps: legacy_pos rows are UTC ('...Z'); app rows are IST ----------
    is_utc = df.created_at.str.endswith("Z")
    assert (is_utc == (df.source_system == "legacy_pos")).all()
    log["raw_rows_utc"] = int(is_utc.sum())              # Q11
    log["raw_rows_ist"] = int((~is_utc).sum())
    ts = pd.to_datetime(df.created_at.str.replace("T", " ").str.rstrip("Z"))
    df["created_ist"] = ts.where(~is_utc, ts + IST_OFFSET)

    # ---- 3. Duplicates: same order_id logged by both systems ----------------------
    # An exact-row duplicate check misses most of them (different city spelling + tz),
    # so we dedupe on order_id AFTER normalising city and time.
    log["exact_duplicate_rows_raw"] = int(raw.duplicated().sum())
    grp = df[df.duplicated("order_id", keep=False)].groupby("order_id")
    log["duplicate_groups"] = int(grp.ngroups)
    log["duplicate_groups_size_gt2"] = int((grp.size() > 2).sum())
    log["duplicate_groups_that_disagree_after_normalising"] = int(
        (grp[COMPARE_COLS].nunique(dropna=False) > 1).any(axis=1).sum())
    before = len(df)
    df = df.sort_values(["order_id", "source_system"]).drop_duplicates("order_id", keep="first")
    log["duplicate_rows_removed"] = before - len(df)    # Q10
    log["rows_after_dedup"] = len(df)

    # ---- 4. Test orders -------------------------------------------------------------
    test = df.is_test | df.order_id.str.startswith("T") | (df.customer_id == "C_TEST_QA")
    assert (test == df.is_test).all(), "test flags disagree"
    log["test_rows_removed"] = int(test.sum())
    df = df[~test]

    # ---- 5. Status: keep DELIVERED orders; REFUNDED rows are negative adjustments ----
    log["status_after_dedup_and_test"] = df.status.value_counts().to_dict()
    log["cancelled_rows_removed"] = int((df.status == "CANCELLED").sum())
    refunds = df[df.status == "REFUNDED"].copy()
    orders = df[df.status == "DELIVERED"].copy()
    log["delivered_orders_clean"] = len(orders)         # Q1
    assert orders.order_id.is_unique

    # ---- 6. Refunds: link to the parent order via order_id minus '-R' ---------------
    refunds["parent_order_id"] = refunds.order_id.str.replace("-R$", "", regex=True)
    parent = orders.set_index("order_id")
    log["refund_rows"] = len(refunds)
    log["refund_rows_without_parent"] = int((~refunds.parent_order_id.isin(parent.index)).sum())
    refunds = refunds[refunds.parent_order_id.isin(parent.index)]
    refunds["refund_amount"] = -refunds.gmv                # store as positive money
    refunds["parent_gmv"] = refunds.parent_order_id.map(parent.gmv)
    log["refund_exceeds_parent_gmv"] = int((refunds.refund_amount > refunds.parent_gmv + 0.01).sum())
    log["refund_full_amount_rows"] = int(((refunds.refund_amount - refunds.parent_gmv).abs() < 0.01).sum())
    # a refund belongs to the band/week of the ORIGINAL order, not the refund's own timestamp
    refunds["order_created_ist"] = refunds.parent_order_id.map(parent.created_ist)
    refunds = refunds[["parent_order_id", "refund_amount", "created_ist", "order_created_ist"]]
    refunds = refunds.rename(columns={"created_ist": "refund_created_ist"})
    log["refund_rows_per_order_max"] = int(refunds.parent_order_id.value_counts().max())

    # ---- 7. Derived columns on the clean orders -------------------------------------
    orders["hour"] = orders.created_ist.dt.hour
    orders["band"] = (orders.hour < 4).map({True: "night", False: "day"})
    orders["since_launch"] = orders.created_ist >= LAUNCH_IST
    orders["week"] = ((orders.created_ist.dt.normalize() - DATA_START).dt.days // 7) + 1
    log["night_orders_before_launch"] = int(((orders.band == "night") & ~orders.since_launch).sum())
    log["rows_after_2026_11_22_ist"] = int((orders.created_ist >= "2026-11-23").sum())
    log["order_date_range_ist"] = [str(orders.created_ist.min()), str(orders.created_ist.max())]

    keep = ["order_id", "customer_id", "store_id", "rider_id", "city", "created_ist", "hour", "band",
            "since_launch", "week", "source_system", "gmv", "discount", "delivery_fee", "promo_code",
            "promised_minutes", "delivered_minutes"]
    orders[keep].to_csv(CLEAN / "orders_clean.csv", index=False)
    refunds.to_csv(CLEAN / "refunds_clean.csv", index=False)
    (CLEAN / "dq_log.json").write_text(json.dumps(log, indent=2, default=str))
    print(json.dumps(log, indent=2, default=str))


if __name__ == "__main__":
    main()