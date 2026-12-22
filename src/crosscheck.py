"""
Day 2 / Part C - Cross-check every SQL answer against an INDEPENDENT pandas calculation,
and write the M3 answer table (report/answer_table.csv).

Why: a number that two different methods agree on is a number you can defend in the walkthrough.
Run after build_db.py:  python src/crosscheck.py
"""
import json
from pathlib import Path

import pandas as pd

CLEAN, RAW, SQL_DIR, REPORT = Path("data/clean"), Path("data/raw"), Path("sql"), Path("report")
REPORT.mkdir(exist_ok=True)


def sql(filename):
    """Run sql/<filename> in DuckDB and return a DataFrame."""
    import duckdb
    con = duckdb.connect("data/zippto.duckdb", read_only=True)
    try:
        return con.execute((SQL_DIR / filename).read_text()).df()
    finally:
        con.close()


def main():
    # ---------- independent pandas side: reads the CSV files directly, never the database ----------
    o = pd.read_csv(CLEAN / "orders_clean.csv", parse_dates=["created_ist"])
    ref = pd.read_csv(CLEAN / "refunds_clean.csv")
    raw = pd.read_csv(RAW / "orders.csv")
    stores = pd.read_csv(RAW / "stores.csv")
    exp = pd.read_csv(RAW / "experiment_assignment.csv")
    rider = pd.read_csv(RAW / "cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order
    cs = json.loads((RAW / "cost_sheet.json").read_text())

    o["refund"] = o.order_id.map(ref.groupby("parent_order_id").refund_amount.sum()).fillna(0)
    L = o[o.since_launch].copy()
    N = L[L.band == "night"]
    L["net_rev"] = cs["gross_margin_on_goods"] * (L.gmv - L.discount) + L.delivery_fee
    L["var_margin"] = L.net_rev - L.hour.map(rider) - cs["packaging_cost_per_order"]
    nights = len(pd.date_range("2026-09-28", "2026-11-22"))
    city_pool = stores[stores.night_enabled].groupby("city").size() * nights * cs["night_store_cost_per_store_per_night_inr"]
    pool = city_pool.sum()

    results = []   # (no, question, answer text, sql file, matched?)

    def record(no, question, answer, sql_file, ok):
        results.append({"question_no": no, "question": question, "answer": answer,
                        "query_file": sql_file, "cross_check": "MATCH" if ok else "MISMATCH"})
        print(("MATCH     " if ok else "MISMATCH  ") + f"Q{no}: {answer}")

    def near(a, b, tol=0.011):
        return abs(float(a) - float(b)) <= tol

    # Q1
    r = sql("q01_delivered_orders.sql")
    record(1, "Delivered orders after cleaning", f"{int(r.delivered_orders[0]):,}",
           "q01_delivered_orders.sql", int(r.delivered_orders[0]) == len(o))

    # Q2
    r = sql("q02_net_gmv_by_city.sql")
    want = (L.groupby("city").gmv.sum() - L.groupby("city").refund.sum()).sort_values(ascending=False)
    ok = list(r.city) == list(want.index) and all(near(a, b, 0.05) for a, b in zip(r.net_gmv, want))
    record(2, "Net GMV by city since launch, ranked",
           "; ".join(f"{c} {v:,.2f}" for c, v in zip(r.city, r.net_gmv)), "q02_net_gmv_by_city.sql", ok)

    # Q3
    r = sql("q03_night_share.sql")
    want = 100 * (L.band == "night").mean()
    record(3, "Night share of orders since launch", f"{r.night_share_pct[0]:.2f}%",
           "q03_night_share.sql", near(r.night_share_pct[0], want))

    # Q4
    r = sql("q04_aov_night_vs_day.sql").set_index("band")
    want = L.groupby("band").gmv.mean()
    ok = all(near(r.avg_order_value[b], want[b]) for b in ("night", "day"))
    record(4, "AOV night vs day since launch",
           f"night {r.avg_order_value['night']:.2f}; day {r.avg_order_value['day']:.2f}", "q04_aov_night_vs_day.sql", ok)

    # Q5
    r = sql("q05_on_time_pct.sql").set_index("band")
    want = 100 * (L.delivered_minutes <= L.promised_minutes).groupby(L.band).mean()
    ok = all(near(r.on_time_pct[b], want[b]) for b in ("night", "day"))
    record(5, "On-time % night vs day since launch",
           f"night {r.on_time_pct['night']:.2f}%; day {r.on_time_pct['day']:.2f}%", "q05_on_time_pct.sql", ok)

    # Q6
    r = sql("q06_margin_per_order.sql").set_index("band")
    want_night = (N_var := L[L.band == "night"].var_margin).sum() / len(N_var) - pool / len(N_var)
    want_day = L[L.band == "day"].var_margin.mean()
    ok = near(r.contribution_margin_per_order["night"], want_night) and near(r.contribution_margin_per_order["day"], want_day)
    record(6, "Contribution margin per order since launch",
           f"night {r.contribution_margin_per_order['night']:.2f}; day {r.contribution_margin_per_order['day']:.2f} (INR)",
           "q06_margin_per_order.sql", ok)

    # Q7
    r = sql("q07_worst_city_night_margin.sql")
    nv = L[L.band == "night"].groupby("city").var_margin.agg(["sum", "count"])
    want = ((nv["sum"] - city_pool) / nv["count"]).sort_values()
    ok = r.city[0] == want.index[0] and near(r.contribution_margin_per_night_order[0], want.iloc[0])
    record(7, "City with most negative margin per night order",
           f"{r.city[0]} ({r.contribution_margin_per_night_order[0]:.2f} INR)", "q07_worst_city_night_margin.sql", ok)

    # Q8
    r = sql("q08_night_repeat_rate.sql")
    per_cust = N.groupby("customer_id").size()
    ok = near(r.night_repeat_rate_pct[0], 100 * (per_cust >= 2).mean())
    record(8, "Night repeat rate", f"{r.night_repeat_rate_pct[0]:.2f}% ({int(r.repeat_customers[0]):,} of {int(r.customers_with_night_order[0]):,})",
           "q08_night_repeat_rate.sql", ok)

    # Q9
    r = sql("q09_refund_rate.sql").set_index("band")
    want = 100 * L.groupby("band").refund.sum() / L.groupby("band").gmv.sum()
    ok = all(near(r.refund_rate_pct[b], want[b]) for b in ("night", "day"))
    record(9, "Refund rate night vs day since launch",
           f"night {r.refund_rate_pct['night']:.2f}%; day {r.refund_rate_pct['day']:.2f}%", "q09_refund_rate.sql", ok)

    # Q10
    r = sql("q10_duplicate_rows.sql")
    ok = int(r.duplicate_rows_removed[0]) == len(raw) - raw.order_id.nunique() and int(r.exact_duplicate_rows[0]) == int(raw.duplicated().sum())
    record(10, "Duplicate order rows removed",
           f"{int(r.duplicate_rows_removed[0]):,} (an exact-row check finds only {int(r.exact_duplicate_rows[0]):,})",
           "q10_duplicate_rows.sql", ok)

    # Q11
    r = sql("q11_utc_rows.sql")
    ok = int(r.rows_utc[0]) == int(raw.created_at.str.endswith("Z").sum())
    record(11, "Raw rows with UTC timestamps", f"{int(r.rows_utc[0]):,}", "q11_utc_rows.sql", ok)

    # Q12
    r = sql("q12_experiment_night_orders_per_user.sql")
    n_by = N.merge(exp, on="customer_id").groupby("experiment_group").size()
    users = exp.experiment_group.value_counts()
    rate = n_by / users
    want_lift = 100 * (rate["free_delivery"] / rate["control"] - 1)
    ok = near(r.lift_pct[0], want_lift) and near(r.free_orders_per_user[0], rate["free_delivery"], 0.0001)
    record(12, "Night orders per assigned user, free delivery vs control",
           f"free {r.free_orders_per_user[0]:.4f}; control {r.control_orders_per_user[0]:.4f}; lift {r.lift_pct[0]:+.2f}%",
           "q12_experiment_night_orders_per_user.sql", ok)

    out = pd.DataFrame(results)
    out.to_csv(REPORT / "answer_table.csv", index=False)
    print(f"\n{(out.cross_check == 'MATCH').sum()} of {len(out)} answers match. Saved report/answer_table.csv")
    assert (out.cross_check == "MATCH").all(), "at least one answer does not match - investigate before going further"


if __name__ == "__main__":
    main()