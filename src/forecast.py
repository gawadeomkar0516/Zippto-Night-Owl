"""
Bonus 2 - 4-week night demand forecast (weeks 17-20: 23 Nov - 20 Dec 2026), by city and in total.

Why this method: we only have 56 nights (8 weeks) of night history, and the daily series shows
  * no usable day-of-week pattern (daily means 510-540, within noise), and
  * a decline that flattens after week 12 (3,946 orders in week 9 -> about 3,550 in weeks 15-16).
A straight-line trend fitted to all 8 weeks keeps falling forever, and our backtest shows it is the WORST
model on held-out weeks. So we publish two clearly labelled scenarios instead of pretending to know:
    BASE      volume holds at the average of the last 14 days (flat level)
    DOWNSIDE  the linear decline of the last 8 weeks continues
The 95% range around BASE combines day-to-day noise and uncertainty about the level itself.

Run from the repo root after clean.py:  python src/forecast.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd

CLEAN, RAW, REPORT = Path("data/clean"), Path("data/raw"), Path("report")
REPORT.mkdir(exist_ok=True)
H = 28            # forecast horizon in days (4 weeks)
LEVEL_DAYS = 14   # BASE level = mean of the last 14 days


def weekly(a):
    return np.asarray(a, float).reshape(-1, 7).sum(axis=1)


def base_forecast(y):
    """Flat level + 95% interval for each of the 4 forecast weeks."""
    level = y[-LEVEL_DAYS:].mean()
    s = y[-LEVEL_DAYS:].std(ddof=1)                      # day-to-day noise around the level
    point = np.full(H, level)
    # weekly-sum uncertainty: independent daily noise (s^2 per day) + shared level error ((s/sqrt(14))^2 per day, fully correlated)
    sd_week = np.sqrt(7 * s**2 + (7 * s / np.sqrt(LEVEL_DAYS)) ** 2)
    sd_total = np.sqrt(H * s**2 + (H * s / np.sqrt(LEVEL_DAYS)) ** 2)   # the whole 4 weeks at once
    return weekly(point), 1.96 * sd_week, 1.96 * sd_total


def downside_forecast(y):
    """Continue the straight-line trend fitted to the whole history."""
    t = np.arange(len(y))
    slope, intercept = np.polyfit(t, y, 1)
    return weekly(intercept + slope * np.arange(len(y), len(y) + H)), slope


def backtest(y):
    """Rolling-origin: forecast 2 weeks ahead from 3 origins; return mean abs % error on weekly totals."""
    errs = {"base (flat level)": [], "downside (linear trend)": []}
    for origin in (28, 35, 42):
        train, test = y[:origin], y[origin:origin + 14]
        flat = np.full(14, train[-LEVEL_DAYS:].mean())
        slope, icpt = np.polyfit(np.arange(origin), train, 1)
        lin = icpt + slope * np.arange(origin, origin + 14)
        for name, f in (("base (flat level)", flat), ("downside (linear trend)", lin)):
            errs[name].append(np.mean(np.abs(weekly(f) - weekly(test)) / weekly(test)) * 100)
    return {k: float(np.mean(v)) for k, v in errs.items()}


def main():
    orders = pd.read_csv(CLEAN / "orders_clean.csv", parse_dates=["created_ist"])
    night = orders[(orders.band == "night") & orders.since_launch].copy()
    night["date"] = night.created_ist.dt.normalize()
    days = pd.date_range("2026-09-28", "2026-11-22")
    by_city = night.groupby(["date", "city"]).size().unstack(fill_value=0).reindex(days, fill_value=0)
    series = {"All cities": by_city.sum(axis=1).values.astype(float)}
    series.update({c: by_city[c].values.astype(float) for c in by_city.columns})

    rows, totals = [], {}
    for name, y in series.items():
        for i, v in enumerate(weekly(y)):
            rows.append(dict(week=9 + i, period="actual", city=name, orders=v, low=np.nan, high=np.nan, downside=np.nan))
        base, half, half_total = base_forecast(y)
        totals[name] = half_total
        down, slope = downside_forecast(y)
        for i in range(4):
            rows.append(dict(week=17 + i, period="forecast", city=name, orders=base[i], low=base[i] - half,
                             high=base[i] + half, downside=down[i]))
    out = pd.DataFrame(rows)
    out.to_csv(REPORT / "forecast_night_orders.csv", index=False)

    # ---------------- print
    pd.set_option("display.width", 200)
    print("BACKTEST (mean abs % error on weekly totals, forecasting 2 weeks ahead from 3 origins)")
    for k, v in backtest(series["All cities"]).items():
        print(f"  {k:26} {v:4.1f}%")
    tot = out[out.city == "All cities"]
    print("\nALL CITIES, night orders per week")
    print(tot.assign(week_start=lambda d: pd.Timestamp("2026-08-03") + pd.to_timedelta((d.week - 1) * 7, unit="D")
                     ).to_string(index=False, float_format=lambda v: f"{v:,.0f}"))
    fc = out[out.period == "forecast"]
    print("\n4-WEEK TOTAL BY CITY (base | 95% range | downside)")
    for city, g in fc.groupby("city"):
        b = g.orders.sum()
        print(f"  {city:10} {b:8,.0f} | {b - totals[city]:7,.0f} - {b + totals[city]:7,.0f} | {g.downside.sum():8,.0f}")

    # ---------------- what it means in money
    rider = pd.read_csv(RAW / "cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order
    cs = json.loads((RAW / "cost_sheet.json").read_text())
    recent = night[night.date >= days[-28]]
    var_margin = (cs["gross_margin_on_goods"] * (recent.gmv - recent.discount) + recent.delivery_fee
                  - recent.hour.map(rider) - cs["packaging_cost_per_order"]).mean()
    stores = pd.read_csv(RAW / "stores.csv")
    pool = stores.night_enabled.sum() * H * cs["night_store_cost_per_store_per_night_inr"]
    base_orders = fc[fc.city == "All cities"].orders.sum()
    down_orders = fc[fc.city == "All cities"].downside.sum()
    print(f"\nMARGIN IF NOTHING CHANGES (margin before store cost {var_margin:.2f}/order over the last 4 weeks, store cost Rs {pool:,.0f})")
    for label, n in (("base", base_orders), ("downside", down_orders)):
        print(f"  {label:9} {n:8,.0f} orders -> contribution Rs {n * var_margin - pool:12,.0f}")


if __name__ == "__main__":
    main()