"""
Zippto Night Owl - dashboard (requirement M5).

Run locally:  streamlit run dashboard/app.py
"""
from pathlib import Path

import pandas as pd
import plotly.express as px
import streamlit as st

from metrics import HOUR_BANDS, breakdown, kpis

DATA = Path(__file__).parent / "data"
st.set_page_config(page_title="Zippto Night Owl", layout="wide")


@st.cache_data
def load():
    orders = pd.read_csv(DATA / "orders_dash.csv.gz")
    summary = pd.read_csv(DATA / "experiment_summary.csv")
    weekly = pd.read_csv(DATA / "experiment_weekly.csv")
    forecast = pd.read_csv(DATA / "forecast_night_orders.csv")
    return orders, summary, weekly, forecast


orders, exp_summary, exp_weekly, forecast = load()

# ---------------------------------------------------------------------------------------- filters
st.sidebar.header("Filters")
cities = st.sidebar.multiselect("City", sorted(orders.city.unique()), default=sorted(orders.city.unique()))
bands = st.sidebar.multiselect("Hour band (IST)", HOUR_BANDS, default=HOUR_BANDS,
                               help="00-04 is the night window. Night delivery started in week 9.")
week_from, week_to = st.sidebar.slider("Week (1 = 3 Aug, 9 = launch, 16 = 22 Nov)", 1, 16, (9, 16))
group = st.sidebar.radio("Experiment group", ["All", "free_delivery", "control"],
                         help="Customers were randomly assigned on 28 Sep. Orders before launch are tagged too.")

view = orders[orders.city.isin(cities) & orders.hour_band.isin(bands) & orders.week.between(week_from, week_to)]
if group != "All":
    view = view[view.group == group]

st.title("Zippto Night Owl: are late-night orders making or losing money?")
st.caption(f"{len(view):,} delivered orders selected | weeks {week_from}-{week_to} | "
           f"{', '.join(cities) if cities else 'no city'} | hour bands {', '.join(bands) if bands else 'none'} | group: {group}")

if view.empty:
    st.warning("No orders match these filters. Widen a filter in the sidebar.")
    st.stop()

# ---------------------------------------------------------------------------------------- KPI row
k = kpis(view)
c1, c2, c3, c4, c5, c6 = st.columns(6)
c1.metric("Orders", f"{k['orders']:,}")
c2.metric("GMV", f"Rs {k['gmv'] / 1e5:,.1f} L", help="1 L = 1 lakh = 100,000 rupees")
c3.metric("AOV", f"Rs {k['aov']:,.2f}")
c4.metric("Margin per order", f"Rs {k['margin_per_order']:,.2f}",
          help="Net revenue (22% of GMV minus discount, plus delivery fee) minus rider, packaging and night store cost.")
c5.metric("Repeat rate", f"{k['repeat_rate']:.1f}%",
          help="Of customers with an order in this selection, the % who placed 2 or more in it.")
c6.metric("On-time", f"{k['on_time']:.1f}%",
          help="Delivered within the order's own promised minutes (night promises 15, day promises 10).")

tab_over, tab_drill, tab_exp, tab_fc, tab_notes = st.tabs(["Overview", "Drill-down", "Experiment", "Forecast", "Notes"])

# ---------------------------------------------------------------------------------------- forecast
with tab_fc:
    st.subheader("Night orders: 4-week forecast (weeks 17-20)")
    st.caption("From src/forecast.py. Base = volume holds at the last 14 days; downside = the 8-week decline continues. "
               "Independent of the sidebar filters, except for the city choice below.")
    fc_city = st.selectbox("City", ["All cities"] + sorted(orders.city.unique()), key="fc_city")
    f = forecast[forecast.city == fc_city]
    actual = f[f.period == "actual"][["week", "orders"]].assign(series="actual")
    base = f[f.period == "forecast"][["week", "orders"]].assign(series="forecast (base)")
    down = f[f.period == "forecast"][["week", "downside"]].rename(columns={"downside": "orders"}).assign(series="forecast (downside)")
    fig = px.line(pd.concat([actual, base, down]), x="week", y="orders", color="series", markers=True,
                  title=f"{fc_city}: night orders per week")
    st.plotly_chart(fig)
    shown = f[f.period == "forecast"][["week", "orders", "low", "high", "downside"]].rename(
        columns={"orders": "base", "low": "base_low_95", "high": "base_high_95"})
    st.dataframe(shown.round(0), hide_index=True)

# ---------------------------------------------------------------------------------------- overview
with tab_over:
    left, right = st.columns(2)
    weekly = breakdown(view, ["week", "band"])
    fig = px.line(weekly, x="week", y="orders", color="band", markers=True, title="Orders per week")
    left.plotly_chart(fig)
    fig = px.line(weekly, x="week", y="margin_per_order", color="band", markers=True,
                  title="Margin per order by week (Rs)")
    right.plotly_chart(fig)

    left, right = st.columns(2)
    by_band = breakdown(view, "hour_band")
    fig = px.bar(by_band, x="hour_band", y="margin_per_order", title="Margin per order by hour band (Rs)",
                 category_orders={"hour_band": HOUR_BANDS})
    left.plotly_chart(fig)
    by_city = breakdown(view, ["city", "band"])
    fig = px.bar(by_city, x="city", y="margin_per_order", color="band", barmode="group",
                 title="Margin per order by city (Rs)")
    right.plotly_chart(fig)

# ---------------------------------------------------------------------------------------- drill-down
with tab_drill:
    st.subheader("1. By city")
    city_table = breakdown(view, "city")
    st.dataframe(city_table.round(2), hide_index=True)

    st.subheader("2. Pick a city to see its stores")
    pick_city = st.selectbox("City", sorted(view.city.unique()))
    city_view = view[view.city == pick_city]
    st.dataframe(breakdown(city_view, "store_id").round(2), hide_index=True)

    st.subheader("3. Pick a store to see its hours")
    pick_store = st.selectbox("Store", sorted(city_view.store_id.unique()))
    hours = breakdown(city_view[city_view.store_id == pick_store], "hour")
    left, right = st.columns(2)
    left.plotly_chart(px.bar(hours, x="hour", y="orders", title=f"{pick_store}: orders by hour of day"))
    right.plotly_chart(px.bar(hours, x="hour", y="margin_per_order", title=f"{pick_store}: margin per order by hour (Rs)"))

# ---------------------------------------------------------------------------------------- experiment
with tab_exp:
    st.subheader("Free night delivery vs control (since launch)")
    st.caption("These results come from src/experiment.py and use all 42,000 assigned users, so the sidebar filters do not change them.")
    st.dataframe(exp_summary.round(4), hide_index=True)
    fig = px.line(exp_weekly, x="week", y=["frequency_lift_pct", "active_user_lift_pct"], markers=True,
                  title="Lift from free delivery by week (%): the effect fades")
    st.plotly_chart(fig)

# ---------------------------------------------------------------------------------------- notes
with tab_notes:
    st.markdown("""
**Definitions.** Night = orders placed 00:00-04:00 IST; day = everything else. Since launch = on or after 28 Sep 2026 (week 9).
Data is cleaned: delivered orders only, duplicates and test orders removed, city names fixed, all timestamps in IST.

**Margin per order** = 22% x (GMV - discount) + delivery fee - rider cost (by hour) - packaging (Rs 7) - night store cost.
Each night store-night costs Rs 2,300 and is spread over that store-night's orders, so margin stays correct under any filter.

**Reconciliation.** With weeks 9-16 and all cities, the 00-04 band shows margin per order of about Rs -21.52 and the other
bands about Rs +97 (these match Q6 in the answer table).

**Comparing experiment groups.** The night store cost is shared by all customers, so the group filter gives each group a share
of it in proportion to its orders. To compare free delivery with control, use the Experiment tab, which measures margin
before the store cost.
""")