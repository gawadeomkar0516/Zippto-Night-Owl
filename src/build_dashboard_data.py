"""
Day 4 / Step 1 - Build the small data files the dashboard reads.

Why a separate file? The dashboard is deployed from GitHub, but data/clean/ is git-ignored (it is large and
re-creatable). So we write one compact order-level file into dashboard/data/ and commit that instead.

Each row = one delivered order with everything the KPIs need, including the margin build-up:
    net_rev = 22% x (GMV - discount) + delivery fee
    rider   = rider cost for the order's hour
    pack    = packaging
    store   = this order's share of its store-night cost (2,300 spread over that store-night's orders)
Because the store cost is spread over the orders of each store-night, margin per order is additive, so it
stays correct under ANY filter (city, week, hour band, experiment group).

Run from the repo root after clean.py:  python src/build_dashboard_data.py
"""
import json
import shutil
from pathlib import Path

import pandas as pd

CLEAN, RAW, REPORT, OUT = Path("data/clean"), Path("data/raw"), Path("report"), Path("dashboard/data")
OUT.mkdir(parents=True, exist_ok=True)


def hour_band(h):
    return pd.cut(h, [-1, 3, 7, 11, 15, 19, 23], labels=["00-04", "04-08", "08-12", "12-16", "16-20", "20-24"]).astype(str)


def main():
    o = pd.read_csv(CLEAN / "orders_clean.csv", parse_dates=["created_ist"])
    refunds = pd.read_csv(CLEAN / "refunds_clean.csv")
    exp = pd.read_csv(RAW / "experiment_assignment.csv")
    stores = pd.read_csv(RAW / "stores.csv")
    rider = pd.read_csv(RAW / "cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order
    cs = json.loads((RAW / "cost_sheet.json").read_text())

    o["net_rev"] = cs["gross_margin_on_goods"] * (o.gmv - o.discount) + o.delivery_fee
    o["rider"] = o.hour.map(rider)
    o["pack"] = cs["packaging_cost_per_order"]
    o["refund"] = o.order_id.map(refunds.groupby("parent_order_id").refund_amount.sum()).fillna(0)
    o["ontime"] = (o.delivered_minutes <= o.promised_minutes).astype(int)
    o["group"] = o.customer_id.map(exp.set_index("customer_id").experiment_group)
    o["hour_band"] = hour_band(o.hour)

    # spread each store-night's cost over that store-night's orders
    o["order_date"] = o.created_ist.dt.date
    night = o.band == "night"
    n_in_store_night = o[night].groupby(["store_id", "order_date"]).order_id.transform("count")
    o["store"] = 0.0
    o.loc[night, "store"] = cs["night_store_cost_per_store_per_night_inr"] / n_in_store_night

    # --- safety nets: the dashboard must reproduce the Day 2 answers -------------------------------
    n_nights = len(pd.date_range("2026-09-28", "2026-11-22"))
    pool = stores.night_enabled.sum() * n_nights * cs["night_store_cost_per_store_per_night_inr"]
    assert abs(o.store.sum() - pool) < 1, "store cost allocated != full pool (are there empty store-nights?)"
    assert o.group.notna().all(), "order from a customer outside the experiment file"
    L = o[o.since_launch]
    margin = (L.net_rev - L.rider - L.pack - L.store).groupby(L.band).mean()
    assert abs(margin["night"] - -21.52) < 0.01 and abs(margin["day"] - 97.17) < 0.01, margin
    assert len(o) == 316_981

    o["cust"] = pd.factorize(o.customer_id)[0].astype("int32")   # anonymous integer id is enough for repeat rate
    cols = ["cust", "city", "store_id", "week", "hour", "band", "hour_band", "group",
            "gmv", "net_rev", "rider", "pack", "store", "ontime", "refund"]
    out = o[cols].copy()
    out["week"] = out.week.astype("int8")
    out["hour"] = out.hour.astype("int8")
    out["ontime"] = out.ontime.astype("int8")
    for c in ["gmv", "net_rev", "rider", "pack", "store", "refund"]:
        out[c] = out[c].round(2)
    out.to_csv(OUT / "orders_dash.csv.gz", index=False)
    for f in ["experiment_summary.csv", "experiment_weekly.csv", "forecast_night_orders.csv"]:
        shutil.copy(REPORT / f, OUT / f)
    size_mb = (OUT / "orders_dash.csv.gz").stat().st_size / 1e6
    print(f"orders_dash.csv.gz: {len(out):,} rows, {size_mb:.1f} MB")
    print(f"night margin/order {margin['night']:.2f}, day {margin['day']:.2f}  (matches Day 2 Q6)")


if __name__ == "__main__":
    main()