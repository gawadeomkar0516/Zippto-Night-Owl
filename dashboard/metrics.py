"""KPI maths for the dashboard. Pure pandas, so it can be tested without Streamlit.

Input: a DataFrame of delivered orders (dashboard/data/orders_dash.csv.gz), already filtered.
"""
import pandas as pd

HOUR_BANDS = ["00-04", "04-08", "08-12", "12-16", "16-20", "20-24"]


def margin_total(d):
    """Contribution = net revenue - rider - packaging - night store cost (allocated per order)."""
    return d.net_rev.sum() - d.rider.sum() - d.pack.sum() - d.store.sum()


def kpis(d):
    """The six headline KPIs for any slice of orders."""
    n = len(d)
    if n == 0:
        return dict(orders=0, gmv=0.0, aov=0.0, margin_per_order=0.0, repeat_rate=0.0, on_time=0.0, customers=0)
    per_customer = d.groupby("cust").size()
    return dict(
        orders=n,
        gmv=d.gmv.sum(),
        aov=d.gmv.mean(),
        margin_per_order=margin_total(d) / n,
        repeat_rate=100 * (per_customer >= 2).mean(),   # % of customers in the slice with 2+ orders in the slice
        on_time=100 * d.ontime.mean(),
        customers=len(per_customer),
    )


def breakdown(d, by):
    """One row per value of `by` (a column name or list of names) with orders, GMV, AOV, margin and on-time."""
    g = d.groupby(by)
    out = g.agg(orders=("gmv", "size"), gmv=("gmv", "sum"), net_rev=("net_rev", "sum"), rider=("rider", "sum"),
                pack=("pack", "sum"), store=("store", "sum"), ontime=("ontime", "mean"))
    out["aov"] = out.gmv / out.orders
    out["margin_per_order"] = (out.net_rev - out.rider - out.pack - out.store) / out.orders
    out["on_time_pct"] = 100 * out.ontime
    return out[["orders", "gmv", "aov", "margin_per_order", "on_time_pct"]].reset_index()