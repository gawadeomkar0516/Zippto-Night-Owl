"""
Day 2 / Step A - Load the cleaned data into a DuckDB database so we can query it with SQL.

Reads:   data/clean/*.csv (from clean.py) + data/raw dimension and cost files
Creates: data/zippto.duckdb with these tables
    orders, refunds, stores, customers, experiment, rider_cost, params, store_nights

Run from the repo root:  python src/build_db.py
"""
import json
from pathlib import Path

import pandas as pd

CLEAN, RAW = Path("data/clean"), Path("data/raw")
DB_PATH = Path("data/zippto.duckdb")

FIRST_NIGHT, LAST_NIGHT = "2026-09-28", "2026-11-22"   # launch night .. last day of data


def load_tables():
    """Return {table_name: DataFrame}. Kept separate so it is easy to inspect in a notebook."""
    orders = pd.read_csv(CLEAN / "orders_clean.csv", parse_dates=["created_ist"])
    orders["order_date"] = orders.created_ist.dt.date                 # the IST calendar date
    orders["since_launch"] = orders.since_launch.astype(int)          # 1/0 is easy in SQL
    orders["is_night"] = (orders.band == "night").astype(int)

    refunds = pd.read_csv(CLEAN / "refunds_clean.csv",
                          parse_dates=["refund_created_ist", "order_created_ist"])
    orders_raw = pd.read_csv(RAW / "orders.csv")                      # untouched, for Q10 and Q11
    stores = pd.read_csv(RAW / "stores.csv")
    stores["night_enabled"] = stores.night_enabled.astype(int)

    customers = pd.read_csv(RAW / "customers.csv")
    experiment = pd.read_csv(RAW / "experiment_assignment.csv")
    rider_cost = pd.read_csv(RAW / "cost_rider_by_hour.csv")

    cs = json.loads((RAW / "cost_sheet.json").read_text())
    params = pd.DataFrame([{
        "gross_margin_on_goods": cs["gross_margin_on_goods"],
        "packaging_cost_per_order": cs["packaging_cost_per_order"],
        "night_store_cost_per_store_night": cs["night_store_cost_per_store_per_night_inr"],
    }])

    # One row for EVERY night-enabled store on EVERY night since launch,
    # whether or not that store got any orders (the brief says empty store-nights still cost money).
    nights = pd.DataFrame({"night_date": pd.date_range(FIRST_NIGHT, LAST_NIGHT).date})
    night_stores = stores[stores.night_enabled == 1][["store_id", "city"]]
    store_nights = night_stores.merge(nights, how="cross")
    store_nights["night_cost"] = cs["night_store_cost_per_store_per_night_inr"]

    return {"orders": orders,"orders_raw": orders_raw, "refunds": refunds, "stores": stores, "customers": customers,
            "experiment": experiment, "rider_cost": rider_cost, "params": params,
            "store_nights": store_nights}


def main():
    import duckdb
    tables = load_tables()
    DB_PATH.unlink(missing_ok=True)
    con = duckdb.connect(str(DB_PATH))
    for name, df in tables.items():
        con.register("tmp_df", df)
        con.execute(f"CREATE TABLE {name} AS SELECT * FROM tmp_df")
        con.unregister("tmp_df")
        print(f"{name:13} {len(df):>8,} rows")
    con.execute(Path("sql/00_views.sql").read_text())
    print("view order_economics created")
    con.close()
    print(f"\nDatabase written to {DB_PATH}")


if __name__ == "__main__":
    main()