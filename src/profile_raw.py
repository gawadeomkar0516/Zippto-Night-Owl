"""
Day 1 / Step 1 - Profile the RAW data and print the evidence for every quality issue.
Read-only: this script changes nothing. Run:  python src/profile_raw.py
Tip: in VS Code, each '# %%' block can be run on its own with 'Run Cell'.
"""
# %% Load
from pathlib import Path
import pandas as pd

RAW = Path("data/raw")
orders = pd.read_csv(RAW / "orders.csv")
print("rows:", len(orders), "| unique order_ids:", orders.order_id.nunique())
print(orders.status.value_counts().to_string())

# %% Issue 1 - city spellings (note the trailing spaces)
print("\n== CITY SPELLINGS ==")
for v, n in orders.city.value_counts().items():
    print(f"{v!r:16} {n:>7}")

# %% Issue 2 - mixed timezones: two timestamp formats, one per source system
print("\n== TIMESTAMP FORMATS ==")
fmt = orders.created_at.str.replace(r"\d", "9", regex=True)
print(pd.crosstab(orders.source_system, fmt).to_string())
# Proof that legacy_pos is UTC: its busiest hours sit ~5.5h earlier than the app's.
ts = pd.to_datetime(orders.created_at.str.replace("T", " ").str.rstrip("Z"))
hours = pd.DataFrame({"source": orders.source_system, "hour": ts.dt.hour})
peak = hours.groupby("source").hour.agg(lambda h: h.value_counts().idxmax())
print("\nbusiest raw hour by source:\n", peak.to_string())
print("-> app peaks ~19:00 (IST evening). legacy peaks ~14:00 = 19:30 IST minus 5.5h -> it is UTC.")

# %% Issue 3 - duplicates: exact-row check vs order_id check
print("\n== DUPLICATES ==")
print("exact duplicate rows      :", orders.duplicated().sum())
print("duplicate order_id rows   :", orders.duplicated("order_id").sum())
pair = orders[orders.duplicated("order_id", keep=False)].sort_values("order_id").head(2)
print("\nsample pair (same order, two systems):")
print(pair[["order_id", "city", "created_at", "source_system", "gmv"]].to_string(index=False))

# %% Issue 4 - test orders
print("\n== TEST ORDERS ==")
print("is_test:", int(orders.is_test.sum()),
      "| T-prefix ids:", int(orders.order_id.str.startswith("T").sum()),
      "| customer C_TEST_QA:", int((orders.customer_id == "C_TEST_QA").sum()))

# %% Issue 5 - refunds are negative rows linked by order_id
print("\n== REFUNDS ==")
ref = orders[orders.status == "REFUNDED"]
print("refund rows:", len(ref), "| negative GMV:", int((ref.gmv < 0).sum()))
print(ref[["order_id", "gmv", "created_at"]].head(3).to_string(index=False))
parent = orders[orders.status == "DELIVERED"].drop_duplicates("order_id").set_index("order_id").gmv
share = (-ref.gmv / ref.order_id.str.replace("-R$", "", regex=True).map(parent))
print("refund as share of parent GMV: min %.2f, median %.2f, max %.2f" % (share.min(), share.median(), share.max()))