"""
Bonus 1 - Do night users order more during the DAY too?

Method (difference-in-differences):
  night users  = customers with at least one night order since launch (28 Sep)
  others       = everyone else
  For each customer: day orders per week BEFORE launch (weeks 1-8) and AFTER (weeks 9-16).
  Compare how much the two groups CHANGED. Comparing levels alone would be misleading, because
  night buyers are self-selected (they may simply be heavier users).

Run from the repo root after clean.py:  python src/bonus_halo.py
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

CLEAN, RAW, REPORT = Path("data/clean"), Path("data/raw"), Path("report")
REPORT.mkdir(exist_ok=True)

orders = pd.read_csv(CLEAN / "orders_clean.csv")
exp = pd.read_csv(RAW / "experiment_assignment.csv")

night_users = set(orders[orders.since_launch & (orders.band == "night")].customer_id)
day = orders[orders.band == "day"]

users = pd.DataFrame({"customer_id": exp.customer_id})
users["night_user"] = users.customer_id.isin(night_users)
users["pre"] = users.customer_id.map(day[~day.since_launch].groupby("customer_id").size() / 8).fillna(0)
users["post"] = users.customer_id.map(day[day.since_launch].groupby("customer_id").size() / 8).fillna(0)
users["change"] = users.post - users.pre

summary = users.groupby("night_user")[["pre", "post", "change"]].mean()
print("Day orders per user per week")
print(summary.round(4).to_string())
print(f"\nCustomers: night users {users.night_user.sum():,}, others {(~users.night_user).sum():,}")

a, b = users[users.night_user].change, users[~users.night_user].change
did = a.mean() - b.mean()
se = np.sqrt(a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b))
p = stats.ttest_ind(a, b, equal_var=False).pvalue
print(f"\nDifference-in-differences: {did:+.4f} day orders per user per week "
      f"(95% CI {did - 1.96 * se:+.4f} to {did + 1.96 * se:+.4f}, p = {p:.3f})")
print("Reading: a positive, significant number would mean night ordering lifts daytime ordering. "
      "It does not." if p > 0.05 or did <= 0 else "Night users DO order more by day.")
summary.assign(did=did, ci_low=did - 1.96 * se, ci_high=did + 1.96 * se, p_value=p).to_csv(REPORT / "bonus_halo.csv")