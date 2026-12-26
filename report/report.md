# Zippto Night Owl: are late-night orders making or losing money?

**Author:** [your name] · **Repo:** [GitHub repo URL] · **Dashboard:** [Streamlit URL] · December 2026

---

## 1. CFO memo

**To:** CFO  **Re:** Night delivery (00:00–04:00 IST), data from 28 Sep to 22 Nov 2026

**Decision.** Do not roll out free night delivery. Keep night delivery only where a store can reach about 47 orders a night: continue in Bengaluru and Mumbai as a monitored pilot, and pause nights in Gurugram and Hyderabad.

**Evidence**

1. **Nights lose money today.** Night orders earn **−₹21.52 each** after all costs (−₹6.3 lakh in total); day orders earn **+₹97.17** (+₹1.40 crore). A night order earns +₹48.71 before the fixed ₹2,300 store cost, but a store needs about 47 night orders to cover it and averages 33. Gurugram and Hyderabad get 23 per store-night, lose ₹50–52 per order and account for 84% of the night loss. Bengaluru gets 45 and is almost break-even (−₹1.77).If nothing changes, the next four weeks forecast about 14,200 night orders (range 13,800–14,600) and a further loss of about ₹3.3 lakh.
2. **Free delivery makes it worse, and its lift fades.** It raised night orders per user by 14.9% (0.747 vs 0.650), but it brought no new night customers (conversion +0.35 points, p = 0.38). The lift fell from +37% in week 9 to 0% in week 16. Giving up the ₹25 fee cut margin per night order from ₹61.99 to ₹37.26, and margin per user fell 31% (−₹12.48, about ₹5.2 lakh across 42,000 users). It would have needed 66% more orders to break even.
3. **The habit does not carry into the day.** Night customers are loyal (85.7% place a second night order), but their daytime ordering did not rise relative to other customers (−0.007 orders a week, 95% CI −0.014 to +0.001). Night volume per store is also not growing: 35 orders per store-night in week 9, 32 in week 16.

**Risks**

- The ₹2,300 store cost comes from the cost sheet. At today's volume nights break even only if it falls to about ₹1,595 (−31%).
- Pausing a city could lose customers who also order by day. The data shows no spillover, but it covers eight weeks.
- The free-delivery effect was measured for eight weeks. It had faded to about +4% in weeks 15–16, so a small long-run effect is possible.
- Night refunds are higher (2.7% vs 1.8%). On-time looks better at night (80% vs 67%), but night promises 15 minutes and day promises 10.

<div style="page-break-after: always;"></div>

## 2. Data quality (M1)

The raw `orders.csv` has 340,249 rows. Every fix is in `src/clean.py`, and `src/checks.py` verifies the result with 17 assertions.

| Issue | Rows affected | Fix | Before → after |
|---|---|---|---|
| Mixed timezones: `legacy_pos` rows are UTC (`…Z`), `app` rows are IST. Confirmed because legacy volume peaks about 5.5 hours earlier than app volume | 102,224 UTC rows | Add 5 h 30 min to UTC rows | all rows IST |
| Duplicate orders: the same `order_id` logged by both systems. An exact-row check finds only 1,133; the other 2,569 are hidden by timezone and spelling differences | 3,702 | Normalise city and time first, then keep one row per `order_id`. After normalising, all 3,702 pairs are identical | 340,249 → 336,547 rows |
| City spellings (13 spellings of 4 cities, including `bengaluru ` and `hyderabad ` with trailing spaces) | 102,359 | Strip, lowercase, map. Cleaned city equals the store's city on every row | 13 → 4 values |
| Test orders (`is_test`, `T…` ids, customer `C_TEST_QA`) | 900 after dedup | Remove | −900 |
| Cancelled orders | 8,661 after dedup | Exclude (analysis is on delivered orders) | −8,661 |
| Refunds stored as negative rows (`<order_id>-R`) | 10,005 | Separate table, linked to the parent order. A refund counts in the night or day band of the original order, not its own timestamp. 0 orphans, none larger than its parent order | 10,005 refund rows |

**Reconciliation:** 336,547 − 900 − 8,661 = 326,986 = **316,981 delivered orders** + 10,005 refund rows.

**Why the timezone matters:** the night window is 00:00–04:00 IST. A UTC row stamped 20:00 is really 01:30 IST, so leaving it unconverted would put night orders in the evening and the evening in the night.

## 3. Unit economics (M2)

Margin per order = 22% × (GMV − discount) + delivery fee − rider cost for the order's hour − ₹7 packaging − night store cost. The store cost is ₹2,300 for each of 16 night-enabled stores on each of 56 nights (₹20,60,800 in total). Every store-night had at least one order, but the full cost is charged either way. Query files: `sql/00_views.sql`, `sql/q06`, `sql/q07`, `sql/m2a`–`m2d`.

**Waterfall per order, since launch**

| | Net revenue | Rider | Packaging | Store cost | **Margin** |
|---|---|---|---|---|---|
| Night (29,343 orders) | 113.71 | 58.00 | 7.00 | 70.23 | **−21.52** |
| Day (144,383 orders) | 138.99 | 34.81 | 7.00 | 0.00 | **+97.17** |

**Are night orders margin-positive? No.** They earn +₹48.71 before the store cost, which is positive but half a day order's ₹97.17, because rider cost is higher and orders are smaller. The ₹70.23 store cost per order turns them negative.

**By hour band:** 00–04 is −₹21.52 per order. The other bands are all positive: 04–08 +₹98.44, 08–12 +₹97.48, 12–16 +₹98.88, 16–20 +₹97.48, 20–24 +₹95.17.

**By city and band (margin per order, ₹)**

| City | Night orders | Night margin | Day margin | Night orders per store-night | Break-even per store-night |
|---|---|---|---|---|---|
| Bengaluru | 10,070 | −1.77 | +96.98 | 45.0 | 46.6 |
| Mumbai | 8,973 | −9.41 | +97.14 | 40.1 | 47.9 |
| Gurugram | 5,239 | −50.65 | +97.63 | 23.4 | 48.2 |
| Hyderabad | 5,061 | −52.14 | +97.14 | 22.6 | 46.3 |

The result is a volume problem rather than a per-order problem. Night orders earn about the same in every city (₹48–50 before store cost). What differs is how many orders each store gets to share its fixed cost.

## 4. The 12 questions (M3)

All answers are since launch (28 Sep 2026, IST) on cleaned data unless the question says otherwise. Each was computed in SQL and re-computed independently in pandas (`src/crosscheck.py`: 12 of 12 match).

| # | Question | Answer | Query |
|---|---|---|---|
| 1 | Delivered orders after cleaning (all 16 weeks) | **316,981** | `q01_delivered_orders.sql` |
| 2 | Net GMV by city, ranked | 1 Bengaluru ₹3,21,23,771.74 · 2 Mumbai ₹2,91,64,027.49 · 3 Gurugram ₹1,70,17,372.66 · 4 Hyderabad ₹1,68,15,852.52 | `q02_net_gmv_by_city.sql` |
| 3 | Night share of orders | **16.89%** (29,343 of 173,726) | `q03_night_share.sql` |
| 4 | Average order value | Night **₹475.08**; day **₹575.30** | `q04_aov_night_vs_day.sql` |
| 5 | On-time % | Night **80.31%**; day **66.58%** | `q05_on_time_pct.sql` |
| 6 | Contribution margin per order | Night **−₹21.52**; day **+₹97.17** | `q06_margin_per_order.sql` |
| 7 | City with the most negative night margin | **Hyderabad** (−₹52.14 per night order) | `q07_worst_city_night_margin.sql` |
| 8 | Night repeat rate | **85.72%** (7,687 of 8,968 night customers) | `q08_night_repeat_rate.sql` |
| 9 | Refund rate | Night **2.72%**; day **1.81%** | `q09_refund_rate.sql` |
| 10 | Duplicate rows removed | **3,702** (an exact-row check finds only 1,133) | `q10_duplicate_rows.sql` |
| 11 | Raw rows stamped in UTC | **102,224** | `q11_utc_rows.sql` |
| 12 | Night orders per assigned user | Free delivery **0.7467**; control **0.6501**; lift **+14.85%** | `q12_experiment_night_orders_per_user.sql` |

Notes: on-time compares each order with its own promise, and night promises 15 minutes against 10 for day, so the 80% vs 67% gap is not like for like. Refunds are assigned to the band of the original order.

## 5. Experiment readout (M4)

Free delivery (₹0 fee on night orders; control pays ₹25) was randomly assigned to 42,000 customers on 28 Sep. All results use every assigned user, including those who never ordered at night. Code: `src/experiment.py`.

**Randomisation.** Group sizes are 21,098 free vs 20,902 control (50/50 test p = 0.34). City mix (p = 0.49) and pre-launch orders per user (3.41 vs 3.41, p = 0.83) are balanced. One small flag: the free group signed up about 3 days later on average (p = 0.009). Adjusting for signup date and city leaves the estimates unchanged (+0.097 night orders per user, −₹12.48 margin per user), so it does not drive the result.

**Effects (free minus control)**

| Metric | Free | Control | Difference (95% CI) | p-value |
|---|---|---|---|---|
| Night conversion | 21.53% | 21.18% | +0.35 pts (−0.43, +1.14) | 0.377 |
| Night orders per user | 0.7467 | 0.6501 | +0.097 (+0.067, +0.126), +14.9% | <0.001 |
| Night AOV | ₹475.54 | ₹474.54 | +₹0.99 (−4.19, +6.18) | 0.707 |
| Margin per night order* | ₹37.26 | ₹61.99 | −₹24.73 (−25.86, −23.59) | <0.001 |
| Night margin per user* | ₹27.82 | ₹40.30 | −₹12.48 (−14.16, −10.80), −31% | <0.001 |
| Day orders per user | 3.454 | 3.421 | +0.033 (−0.026, +0.091) | 0.275 |

\*Before the night store cost, which is a fixed pool shared by both groups. Six metrics were tested, so a stricter threshold of p < 0.0083 applies; the frequency and margin results pass it easily, and the conversion, AOV and day-order results are not significant.

**Robustness.** The bootstrap 95% CI for the frequency lift is +10.1% to +19.9%. A permutation test gives p ≈ 0. Capping the heaviest 0.1% of buyers changes nothing (0.7461 vs 0.6498).

**Novelty effect.** The lift fades steadily (trend −4.3 points a week, p = 0.002).

| Week | 9 | 10 | 11 | 12 | 13 | 14 | 15 | 16 |
|---|---|---|---|---|---|---|---|---|
| Lift in night orders per user | +36.6% | +27.2% | +12.0% | +14.4% | +10.2% | +12.5% | +7.5% | 0.0% |

**Interpretation.** Free delivery raises how often existing night buyers order, but it does not create new night customers, and its effect fades. Each free order earns about ₹25 less, so margin falls. It would need 66% more orders to break even and delivered 14.9% (about 4% by weeks 15–16). A longer test would show whether the effect settles near zero or at a small positive level.

## 6. Dashboard (M5)

**Live link:** [Streamlit URL] (opens without a login). Code: `dashboard/app.py`.

It shows orders, GMV, AOV, margin per order, repeat rate and on-time %, filtered by city, hour band, week and experiment group. The Drill-down tab goes from city to store to hour of day. The Experiment tab shows the table and the weekly fade above. With only the 00–04 band and weeks 9–16 selected, the dashboard reproduces the answers above (29,343 orders, ₹475.08 AOV, −₹21.52 margin, 85.7% repeat, 80.3% on-time). Each night store-night's ₹2,300 is spread over that store-night's orders, so margin stays correct under any filter.

## 7. Bonus: do night users order more during the day?

No. Comparing how much daytime ordering changed from before to after launch for night users (8,968) against all other customers (33,032), the difference is −0.0066 day orders per user per week (95% CI −0.0143 to +0.0010, p = 0.089). Code: `src/bonus_halo.py`. This is observational (night buyers chose to order at night), so it is evidence of no visible spillover, not proof of no effect.**4-week night demand forecast (weeks 17–20, 23 Nov – 20 Dec).** Night orders fell from 3,946 in week 9 to about 3,550 and then flattened, with no usable day-of-week pattern. A straight-line trend keeps falling forever and was the worst model in a rolling backtest (4.4% error on weekly totals against 1.6% for a flat recent level), so I give two scenarios. **Base:** volume holds at the last 14 days, 3,552 orders a week (95% range 3,410–3,695), 14,210 over four weeks (13,808–14,612). **Downside:** the decline continues, 13,450 over four weeks. By city (base): Bengaluru 4,794, Mumbai 4,438, Gurugram 2,562, Hyderabad 2,416. If nothing changes, night contribution over the period is about −₹3.3 lakh (base) to −₹3.7 lakh (downside). Limits: only eight weeks of history, so the range reflects noise and level uncertainty but not a change in policy; the dataset ends on 22 Nov, so the forecast period has no actuals here. Code: `src/forecast.py`.

## 8. AI judgment (M7)

**Where AI helped.** I used Claude to draft the cleaning pipeline, SQL queries, experiment script and dashboard, and to suggest checks. It was most useful for noticing that an exact-row duplicate check finds only 1,133 of the 3,702 duplicates, because the two copies differ in timezone and city spelling, and for suggesting a full store-night grid so that empty store-nights are still charged.

**How I checked it.** I reconciled row counts from raw to clean (336,547 − 900 − 8,661 = 326,986 = 316,981 + 10,005). I added 17 assertions in `src/checks.py`. I recomputed all 12 answers a second way in pandas (12 of 12 match). The dashboard build refuses to run unless its margins equal the Q6 answers. I ran the experiment with several methods (Welch t-test, bootstrap, permutation test, covariate adjustment) and compared them.

**One place the AI was wrong.** When I profiled the data, a city-mapping table written by the AI left out the trailing-space spellings `'bengaluru '` and `'hyderabad '`. 20,665 rows were unmapped and it looked as if those orders came from a store in a different city. The check that compares each order's city with its store's city exposed it. The fix, strip and lowercase before mapping, is now in `src/clean.py` with an assertion that fails if any spelling is unmapped.

## 9. Limitations and how to reproduce

- The experiment covers eight weeks. The last weeks are the best evidence of the long-run effect, but the long-run effect cannot be measured from this data.
- Margin follows the cost sheet. Refunds are not deducted from margin (the question defines net revenue after discounts), so including them would likely lower night margin slightly more than day margin.
- The night store cost is treated as fixed per store-night. Whether it could be reduced (hours, staffing) is a business question the data cannot answer.
- The spillover result is observational.

**Reproduce:** python src/run_all.py (then streamlit run dashboard/app.py).