"""
Day 3 - Experiment readout (requirement M4): free night delivery vs control.

What it does
  1. Randomisation checks  (group sizes, city mix, signup date, pre-launch behaviour)
  2. Effects with 95% CIs  (conversion, frequency, AOV, margin, plus a day-order spillover check)
  3. Robustness            (covariate adjustment, bootstrap CI, permutation test)
  4. Novelty effect        (weekly lift, weeks 9-16)
  5. Business translation  (break-even, roll-out impact)

Unit of analysis = every ASSIGNED user (42,000), including users who never ordered at night.
"Margin" here = net revenue - rider - packaging, i.e. BEFORE the night store cost. The store cost
is a fixed pool that does not depend on which experiment group a customer is in.

Run from the repo root after clean.py:  python src/experiment.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

CLEAN, RAW, REPORT = Path("data/clean"), Path("data/raw"), Path("report")
REPORT.mkdir(exist_ok=True)
N_BOOT, N_PERM, SEED = 2000, 2000, 42
FREE, CTRL = "free_delivery", "control"


# ----------------------------------------------------------------------------- helpers
def welch(free, ctrl):
    """Difference in means (free - control) with a 95% CI and Welch t-test p-value."""
    diff = free.mean() - ctrl.mean()
    se = np.sqrt(free.var(ddof=1) / len(free) + ctrl.var(ddof=1) / len(ctrl))
    p = stats.ttest_ind(free, ctrl, equal_var=False).pvalue
    return dict(free=free.mean(), control=ctrl.mean(), diff=diff, ci_low=diff - 1.96 * se,
                ci_high=diff + 1.96 * se, rel_lift_pct=100 * diff / ctrl.mean(), p_value=p)


def ols_robust(y, X):
    """OLS with heteroskedasticity-robust (HC1) standard errors. Returns coefficients and SEs."""
    X, y = np.asarray(X, float), np.asarray(y, float)
    n, k = X.shape
    xtx_inv = np.linalg.inv(X.T @ X)
    beta = xtx_inv @ X.T @ y
    resid = y - X @ beta
    cov = xtx_inv @ (X.T * resid**2) @ X @ xtx_inv * n / (n - k)
    return beta, np.sqrt(np.diag(cov))


def main():
    rng = np.random.default_rng(SEED)

    # ------------------------------------------------------------------ load + build per-user table
    orders = pd.read_csv(CLEAN / "orders_clean.csv", parse_dates=["created_ist"])
    exp = pd.read_csv(RAW / "experiment_assignment.csv")
    cust = pd.read_csv(RAW / "customers.csv", parse_dates=["signup_date"])
    rider = pd.read_csv(RAW / "cost_rider_by_hour.csv").set_index("hour").rider_cost_per_order
    cs = json.loads((RAW / "cost_sheet.json").read_text())

    orders["margin"] = (cs["gross_margin_on_goods"] * (orders.gmv - orders.discount) + orders.delivery_fee
                        - orders.hour.map(rider) - cs["packaging_cost_per_order"])
    post = orders[orders.since_launch]
    night, day = post[post.band == "night"], post[post.band == "day"]
    pre = orders[~orders.since_launch]

    users = exp.merge(cust, on="customer_id").set_index("customer_id")
    users["signup_days"] = (users.signup_date - pd.Timestamp("2026-01-01")).dt.days
    users["pre_orders"] = pre.groupby("customer_id").size()
    users["pre_gmv"] = pre.groupby("customer_id").gmv.sum()
    users["night_orders"] = night.groupby("customer_id").size()
    users["night_margin"] = night.groupby("customer_id").margin.sum()
    users["day_orders"] = day.groupby("customer_id").size()
    users = users.fillna({"pre_orders": 0, "pre_gmv": 0, "night_orders": 0, "night_margin": 0, "day_orders": 0})
    users["night_buyer"] = (users.night_orders > 0).astype(int)
    users["free"] = (users.experiment_group == FREE).astype(float)
    F, C = users[users.experiment_group == FREE], users[users.experiment_group == CTRL]
    n_f, n_c = len(F), len(C)

    # ------------------------------------------------------------------ 1. randomisation
    print("=" * 70, "\n1. RANDOMISATION CHECKS\n" + "=" * 70)
    srm = stats.chisquare([n_f, n_c])
    print(f"Group sizes: free {n_f:,}, control {n_c:,}  | 50/50 split test p = {srm.pvalue:.3f}")
    city_p = stats.chi2_contingency(pd.crosstab(users.city, users.experiment_group))[1]
    print(f"City mix differs between groups?        p = {city_p:.3f}")
    s_t = stats.ttest_ind(F.signup_days, C.signup_days, equal_var=False).pvalue
    s_ks = stats.ks_2samp(F.signup_days, C.signup_days).pvalue
    print(f"Signup date: free signed up {F.signup_days.mean() - C.signup_days.mean():+.1f} days later on average "
          f"(t-test p = {s_t:.3f}, KS p = {s_ks:.3f})   <-- small imbalance, see robustness below")
    for col, label in [("pre_orders", "Pre-launch orders per user"), ("pre_gmv", "Pre-launch GMV per user")]:
        p = stats.ttest_ind(F[col], C[col], equal_var=False).pvalue
        print(f"{label:28} free {F[col].mean():8.2f} | control {C[col].mean():8.2f} | p = {p:.3f}")

    # ------------------------------------------------------------------ 2. effects
    print("\n" + "=" * 70, "\n2. EFFECT OF FREE DELIVERY (free minus control, since launch)\n" + "=" * 70)
    rows = []
    # conversion: two-proportion z-test
    p1, p0 = F.night_buyer.mean(), C.night_buyer.mean()
    pooled = users.night_buyer.mean()
    se_pool = np.sqrt(pooled * (1 - pooled) * (1 / n_f + 1 / n_c))
    se_diff = np.sqrt(p1 * (1 - p1) / n_f + p0 * (1 - p0) / n_c)
    p_conv = 2 * (1 - stats.norm.cdf(abs((p1 - p0) / se_pool)))
    rows.append(dict(metric="Night conversion (share of users with 1+ night order)", free=p1, control=p0, diff=p1 - p0,
                     ci_low=p1 - p0 - 1.96 * se_diff, ci_high=p1 - p0 + 1.96 * se_diff,
                     rel_lift_pct=100 * (p1 / p0 - 1), p_value=p_conv))
    rows.append(dict(metric="Night orders per assigned user (frequency)", **welch(F.night_orders, C.night_orders)))
    nf = night.merge(exp, on="customer_id")
    rows.append(dict(metric="Night AOV (GMV per night order)", **welch(nf[nf.experiment_group == FREE].gmv, nf[nf.experiment_group == CTRL].gmv)))
    rows.append(dict(metric="Margin per night order (before store cost)", **welch(nf[nf.experiment_group == FREE].margin, nf[nf.experiment_group == CTRL].margin)))
    rows.append(dict(metric="Night margin per assigned user (before store cost)", **welch(F.night_margin, C.night_margin)))
    rows.append(dict(metric="Day orders per assigned user (spillover check)", **welch(F.day_orders, C.day_orders)))
    res = pd.DataFrame(rows)
    pd.set_option("display.width", 220, "display.max_columns", 20, "display.float_format", lambda v: f"{v:,.4f}")
    print(res.to_string(index=False))
    print(f"\nWith 6 metrics tested, use a stricter bar of p < {0.05 / 6:.4f} (Bonferroni).")
    print("Fee check - delivery fee on night orders: free "
          f"{nf[nf.experiment_group == FREE].delivery_fee.mean():.0f}, control {nf[nf.experiment_group == CTRL].delivery_fee.mean():.0f}")
    res.to_csv(REPORT / "experiment_summary.csv", index=False)

    # ------------------------------------------------------------------ 3. robustness
    print("\n" + "=" * 70, "\n3. ROBUSTNESS\n" + "=" * 70)
    X = pd.concat([pd.Series(1.0, index=users.index, name="const"), users.free, users.signup_days,
                   pd.get_dummies(users.city, drop_first=True).astype(float)], axis=1)
    for col, label in [("night_orders", "night orders per user"), ("night_margin", "night margin per user")]:
        beta, se = ols_robust(users[col], X)
        print(f"Adjusted for signup date + city: effect on {label:22} {beta[1]:+8.3f}  "
              f"[{beta[1] - 1.96 * se[1]:+.3f}, {beta[1] + 1.96 * se[1]:+.3f}]   (unadjusted {welch(F[col], C[col])['diff']:+.3f})")
    a, b = F.night_orders.values, C.night_orders.values
    boots = [a[rng.integers(0, n_f, n_f)].mean() / b[rng.integers(0, n_c, n_c)].mean() - 1 for _ in range(N_BOOT)]
    lo, hi = np.percentile(boots, [2.5, 97.5])
    print(f"Bootstrap 95% CI for the frequency lift: [{100 * lo:.1f}%, {100 * hi:.1f}%]  (point estimate {100 * (a.mean() / b.mean() - 1):.1f}%)")
    y, f = users.night_orders.values, users.free.values.astype(bool)
    obs = y[f].mean() - y[~f].mean()
    perm = np.array([(lambda m: y[m].mean() - y[~m].mean())(rng.permutation(f)) for _ in range(N_PERM)])
    print(f"Permutation test p-value (frequency): {(np.abs(perm) >= abs(obs)).mean():.4f}  (0.0000 = none of {N_PERM:,} shuffles matched)")
    cap = users.night_orders.quantile(0.999)
    capped = users.night_orders.clip(upper=cap)
    print(f"Heavy buyers: capping at {cap:.0f} night orders gives {capped[users.free == 1].mean():.4f} vs {capped[users.free == 0].mean():.4f}")

    # ------------------------------------------------------------------ 4. novelty effect
    print("\n" + "=" * 70, "\n4. NOVELTY EFFECT: LIFT BY WEEK\n" + "=" * 70)
    nf = nf.assign(is_free=(nf.experiment_group == FREE))
    weekly = []
    for w in range(9, 17):
        wk = nf[nf.week == w]
        orders_f, orders_c = wk.is_free.sum(), (~wk.is_free).sum()
        buyers_f, buyers_c = wk[wk.is_free].customer_id.nunique(), wk[~wk.is_free].customer_id.nunique()
        weekly.append(dict(week=w, control_orders=orders_c, free_orders=orders_f,
                           frequency_lift_pct=100 * ((orders_f / n_f) / (orders_c / n_c) - 1),
                           active_user_lift_pct=100 * ((buyers_f / n_f) / (buyers_c / n_c) - 1)))
    weekly = pd.DataFrame(weekly)
    print(weekly.to_string(index=False, float_format=lambda v: f"{v:.1f}"))
    trend = stats.linregress(weekly.week, weekly.frequency_lift_pct)
    print(f"\nTrend: lift changes {trend.slope:+.1f} percentage points per week (p = {trend.pvalue:.4f})")
    for lo_w, hi_w in [(9, 10), (15, 16)]:
        wk = nf[nf.week.between(lo_w, hi_w)]
        lift = 100 * ((wk.is_free.sum() / n_f) / ((~wk.is_free).sum() / n_c) - 1)
        print(f"Lift in weeks {lo_w}-{hi_w}: {lift:+.1f}%")
    weekly.to_csv(REPORT / "experiment_weekly.csv", index=False)

    # ------------------------------------------------------------------ 5. business translation
    print("\n" + "=" * 70, "\n5. WHAT IT MEANS IN MONEY\n" + "=" * 70)
    m_f = nf[nf.is_free].margin.mean()
    m_c = nf[~nf.is_free].margin.mean()
    print(f"Margin per night order: free {m_f:.2f} vs control {m_c:.2f}  (the Rs 25 fee is the whole gap)")
    print(f"To break even on margin per user, free delivery would need {100 * (m_c / m_f - 1):.0f}% more night orders; it got "
          f"{100 * (F.night_orders.mean() / C.night_orders.mean() - 1):.1f}% (and only ~"
          f"{weekly.frequency_lift_pct.iloc[-2:].mean():.0f}% in the last two weeks)")
    gap = C.night_margin.mean() - F.night_margin.mean()
    print(f"Margin lost per assigned user: Rs {gap:.2f} over 8 weeks  ->  about Rs {gap * len(users):,.0f} across all {len(users):,} users")


if __name__ == "__main__":
    main()