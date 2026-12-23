# Zippto Night Owl (v1.1) — Comprehensive Analytics Report

**Executive Verdict: FIX & FOCUS** — End free night delivery immediately (lift decayed from **+36.6%** in W9 to **−0.03%** in W16, `p = 0.994`), scale **Bengaluru & Mumbai** at ₹25 delivery fee, consolidate **Gurugram & Hyderabad** from 4 → 2 night hubs each (pilot HYD; exit Tier-2 if retention < **86.1%**; turns **−₹631.5k** into **+₹63.5k floor** / up to **+₹146.9k / 8 wks** upside), and fix the structural night pick/pack refund defect (**4.62%** vs **2.99%** day orders).

---

## Table of Contents
1. [M1 — Data Quality Audit](#m1-data-quality-audit)
2. [M2 — Unit Economics](#m2-unit-economics)
3. [M3 — The 12 Business Questions (Answer Table + SQL)](#m3-the-12-business-questions)
4. [M4 — Experiment Readout & Novelty Analysis](#m4-experiment-readout)
5. [M5 — Interactive Dashboard Guide](#m5-dashboard-guide)
6. [M6 — CFO Decision Memo (1-Page Summary)](#m6-cfo-memo)
7. [M7 — AI Judgment: Acceleration, Verification & Where AI Was Wrong](#m7-ai-judgment)
8. [Bonus 1 — Do Night Users Order More During the Day?](#bonus-1-day-halo)
9. [Bonus 2 — 4-Week Night Demand Forecast (W17–W20)](#bonus-2-demand-forecast)
10. [Bonus 3 — "Ask the Data" Live SQL Chat](#bonus-3-ask-the-data)
11. [Appendix — Walkthrough Interview Prep](#appendix-walkthrough-prep)

---

## M1. Data Quality Audit

Raw `orders.csv` contains **340,249 rows** across 16 weeks (3 Aug – 22 Nov 2026 IST; note raw max refund timestamp extends to 23 Nov 05:03 IST due to +6h refund lag). Cleaning yields **316,981 delivered orders** (`143,255` pre-launch W1–W8, `173,726` post-launch W9–W16, including `29,343` night orders).

### Cleaning Waterfall
| step | issue | raw_rows_affected | rows_before | rows_after | fix |
| --- | --- | --- | --- | --- | --- |
| 1 | Duplicate order rows (by order_id) | 3702 | 340249 | 336547 | Deduplicate by order_id after normalizing city & UTC->IST (prefer app IST row); removes 1,133 exact + 2,569 disguised duplicates. |
| 2 | Non-canonical city spellings (incl. trailing spaces) | 102359 | 336547 | 336547 | TRIM() + LOWER() + alias mapping across 13 raw variants -> 4 canonical cities (0 mismatch vs store/rider city). |
| 3 | Mixed UTC & IST timestamps (legacy_pos) | 102224 | 336547 | 336547 | Convert all source_system='legacy_pos' (ISO-8601 Z suffix) timestamps +5h30m to IST. |
| 4 | Internal QA test orders (is_test=True, T*, C_TEST_QA) | 917 | 336547 | 335647 | Exclude is_test=True (917 raw / 900 deduplicated rows, all GMV=₹1.00, customer_id='C_TEST_QA'). |
| 5 | Cancelled orders | 8793 | 335647 | 326986 | Filter to status='DELIVERED' for fulfilled-order metrics (8,661 unique non-test cancellations excluded). |
| 6 | Refund rows (negative GMV, '-R' suffix, +6h lag) | 10128 | 326986 | 316981 | Link 10,005 unique REFUNDED rows to parent delivered orders via order_id (strip '-R') instead of counting as standalone orders or filtering by refund timestamp. |

### Duplicate Order Pair Breakdown (3,702 Pairs — All Multiplicity = 2)
Every duplicate pair is **100% identical** on all normalized business columns (`customer_id`, `store_id`, `rider_id`, normalized `city`, `created_at_ist`, `status`, `gmv`, `discount`, `delivery_fee`, `promo_code`, `promised_minutes`, `delivered_minutes`, `is_test`).

| duplicate_type | duplicate_pairs |
| --- | --- |
| Exact full-row duplicate | 1133 |
| Same system, different city spelling | 1022 |
| Cross-system (IST vs UTC), same city | 775 |
| Cross-system (IST vs UTC) + different city spelling | 772 |

> **Key catch:** Naive `df.drop_duplicates()` removes only **1,133** duplicates (30.6%), leaving **2,569 disguised duplicates** (`1,022` city-spelling + `775` cross-system UTC/IST + `772` both)!

### City Spelling Normalization (13 Raw Variants → 4 Canonical Cities)
| canonical_city | raw_city_repr | raw_rows | is_non_canonical |
| --- | --- | --- | --- |
| Bengaluru | 'Bengaluru' | 80300 | False |
| Bengaluru | 'bengaluru ' | 11624 | True |
| Bengaluru | 'Bangalore' | 11578 | True |
| Bengaluru | 'BLR' | 11501 | True |
| Gurugram | 'Gurugram' | 42640 | False |
| Gurugram | 'Gurgaon' | 9228 | True |
| Gurugram | 'gurugram' | 9088 | True |
| Hyderabad | 'Hyderabad' | 42111 | False |
| Hyderabad | 'hyderabad ' | 9041 | True |
| Hyderabad | 'Hyd' | 9035 | True |
| Mumbai | 'Mumbai' | 72839 | False |
| Mumbai | 'Bombay' | 15687 | True |
| Mumbai | 'mumbai' | 15577 | True |

Post-normalization, **0 orders** disagree with `stores.csv` or `riders.csv` city.

### Naive Bugs vs Cleaned Truth
| metric | naive_bug | naive_value | clean_value | error_magnitude |
| --- | --- | --- | --- | --- |
| Duplicate rows removed (Q10) | drop_duplicates() (full-row exact only) | 1,133 | 3,702 | -2,569 dupes missed |
| Delivered orders, 16 wks (Q1) | drop_duplicates() (full-row exact only) | 319,394 | 316,981 | +2,413 double-counted |
| Night orders since launch | No UTC->IST conversion | 23,876 | 29,343 | -5,467 (-18.6%) |
| Night order share % (Q3) | No UTC->IST conversion | 13.76% | 16.89% | -3.13 pp |
| Night on-time % (Q5) | No UTC->IST conversion | 78.84% | 80.31% | -1.47 pp |
| Night refund rate % (Q9) | Filter refunds by refund created_at (+6h lag) | 3.71% | 2.72% | +0.99 pp |
| Experiment night orders/user lift | Ignore novelty effect (pool W9-W16) | +14.85% (p=1.7e-10) | -0.03% in W16 (p=0.994) | -14.88 pp decay to zero |
| Night CM / order (Q6) | Store-night grid to max(refund ts) = 57 phantom nights (2026-11-23) | −₹25.62 (ex-ref) / −₹22.78 (spec) | −₹24.36 (ex-ref) / −₹21.52 (spec) | −₹1.25/ord (₹36,800 fake cost) |
| Hyderabad night CM / order (Q7) | 57 phantom nights (4 × ₹2,300 fake cost on 2026-11-23) | −₹56.49 (ex-ref) / −₹53.96 (spec) | −₹54.67 (ex-ref) / −₹52.14 (spec) | −₹1.82/ord (₹9,200 fake cost) |

![Data Quality Waterfall](../outputs/charts/01_dq_waterfall.png)
![UTC and Refund Traps](../outputs/charts/02_utc_and_refund_traps.png)

---

## M2. Unit Economics

Exact formula from `cost_sheet.json`:
`Net Revenue = 0.22 × (GMV − discount) + delivery_fee`  
`Contribution Margin = Net Revenue − rider_cost_per_order − ₹7.00 packaging − night_store_cost_alloc`  
Fixed night store cost applies to all **16 night-enabled stores × 56 post-launch nights = 896 store-nights × ₹2,300 = ₹2,060,800** (zero-safe SQL cross-join; actual zero-order store-nights = `0`, min orders/store-night = `10`).

### Hour-Band Waterfall (Since Launch)
| hour_band | orders | aov | discount_per_order | delivery_fee_per_order | net_revenue_per_order | rider_cost_per_order | packaging_cost_per_order | store_cost_per_order | cm_per_order | cm_total | on_time_pct | refund_gmv_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 00-03 Night | 29343 | 475.08 | 10.84 | 11.58 | 113.71 | 58.0 | 7.0 | 70.23 | -21.52 | -631513.43 | 80.31 | 2.72 |
| 06-11 Morning | 30545 | 573.51 | 11.63 | 15.0 | 138.61 | 34.0 | 7.0 | 0.0 | 97.61 | 2981613.32 | 66.46 | 1.88 |
| 12-16 Afternoon | 39435 | 579.37 | 11.73 | 15.0 | 139.88 | 34.0 | 7.0 | 0.0 | 98.88 | 3899384.56 | 67.13 | 1.8 |
| 17-21 Evening | 59747 | 573.48 | 11.77 | 15.0 | 138.58 | 34.0 | 7.0 | 0.0 | 97.58 | 5829943.37 | 66.1 | 1.77 |
| 22-23 Late Eve | 14656 | 575.48 | 11.74 | 15.0 | 139.02 | 42.0 | 7.0 | 0.0 | 90.02 | 1319372.51 | 67.34 | 1.85 |

### Refund Formula Sensitivity
| day_part | orders | cm_cost_sheet | cm_ex_refund | cm_prop_refund | total_cm_cost_sheet | total_cm_ex_refund |
| --- | --- | --- | --- | --- | --- | --- |
| day | 144383 | 97.17 | 94.88 | 94.93 | 14030313.76 | 13699481.55 |
| night | 29343 | -21.52 | -24.36 | -24.3 | -631513.43 | -714893.05 |

> Deducting refunds from the 22% goods margin shifts night CM from **−₹21.52** to **−₹24.36/order** (−₹2.84/order) — it does **not** alter any business decision.

### Are Night Orders Margin-Positive?
- **No on a blended basis (`−₹21.52/order`, total `−₹631,513.43` over 8 weeks).**
- **Yes in Bengaluru at the ₹25 delivery fee (`+₹7.64/order`, `+₹72,585/8 wks`)** — and store **`SBEN01` is already profitable (`+₹0.25/order`)** even with half its users paying ₹0!
- Break-even orders per store-night: **`61.7` @ ₹0 fee** vs **`37.1` @ ₹25 fee** vs **`34.3` @ ₹30 fee** vs **`32.0` @ ₹35 fee**.

### Steady-State City Economics (Scaled From Control @ 100% ₹25 Fee)
| city | ctrl_orders | est_total_orders_at_25 | orders_per_store_night_4 | cm_before_store_at_25 | breakeven_orders_per_sn | store_cost_4_stores | pnl_4_stores_8wk | cm_per_order_4_stores |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Bengaluru | 4731 | 9506.36 | 42.44 | 61.83 | 37.2 | 515200.0 | 72584.94 | 7.64 |
| Mumbai | 4067 | 8172.14 | 36.48 | 61.93 | 37.14 | 515200.0 | -9080.41 | -1.11 |
| Gurugram | 2385 | 4792.36 | 21.39 | 61.08 | 37.66 | 515200.0 | -222489.8 | -46.43 |
| Hyderabad | 2406 | 4834.56 | 21.58 | 63.28 | 36.35 | 515200.0 | -209280.25 | -43.29 |

### All 16 Night-Enabled Stores (Observed 50% Free-Delivery Blend)
| city | store_id | orders | orders_per_store_night | aov | cm_before_store_per_order | store_cost_per_order | cm_per_order | cm_total |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Bengaluru | SBEN01 | 2588 | 46.21 | 482.17 | 50.01 | 49.77 | 0.25 | 636.62 |
| Bengaluru | SBEN03 | 2471 | 44.12 | 478.32 | 49.84 | 52.12 | -2.28 | -5644.12 |
| Bengaluru | SBEN00 | 2517 | 44.95 | 472.9 | 48.81 | 51.17 | -2.36 | -5952.62 |
| Bengaluru | SBEN02 | 2494 | 44.54 | 475.77 | 48.9 | 51.64 | -2.75 | -6855.6 |
| Mumbai | SMUM02 | 2311 | 41.27 | 480.34 | 49.44 | 55.73 | -6.29 | -14538.25 |
| Mumbai | SMUM01 | 2248 | 40.14 | 469.55 | 47.51 | 57.3 | -9.78 | -21989.74 |
| Mumbai | SMUM00 | 2169 | 38.73 | 479.48 | 49.32 | 59.38 | -10.07 | -21832.7 |
| Mumbai | SMUM03 | 2245 | 40.09 | 462.4 | 45.76 | 57.37 | -11.61 | -26060.9 |
| Hyderabad | SHYD03 | 1298 | 23.18 | 486.12 | 50.7 | 99.23 | -48.53 | -62991.95 |
| Gurugram | SGUR02 | 1308 | 23.36 | 477.96 | 49.36 | 98.47 | -49.11 | -64234.84 |
| Gurugram | SGUR03 | 1322 | 23.61 | 469.89 | 47.28 | 97.43 | -50.14 | -66291.66 |
| Gurugram | SGUR01 | 1340 | 23.93 | 464.15 | 45.79 | 96.12 | -50.33 | -67436.82 |
| Hyderabad | SHYD01 | 1263 | 22.55 | 477.93 | 49.67 | 101.98 | -52.31 | -66070.15 |
| Gurugram | SGUR00 | 1269 | 22.66 | 473.84 | 48.37 | 101.5 | -53.13 | -67416.63 |
| Hyderabad | SHYD00 | 1260 | 22.5 | 469.46 | 48.4 | 102.22 | -53.82 | -67813.49 |
| Hyderabad | SHYD02 | 1240 | 22.14 | 479.11 | 49.82 | 103.87 | -54.05 | -67020.58 |

### Strategic Counterfactual 8-Week & Annualized P&L Scenarios
| scenario | night_stores | est_8wk_orders | pnl_8wk | pnl_per_order | annualized_pnl | delta_vs_status_quo_8wk |
| --- | --- | --- | --- | --- | --- | --- |
| Status quo (50% free delivery, 16 stores) | 16 | 29343 | -631513.43 | -21.52 | -4116114.32 | 0.0 |
| End free delivery (₹25 fee, 16 stores) | 16 | 27305 | -368265.53 | -13.49 | -2400302.09 | 263247.9 |
| Consolidate GUR/HYD 4→2 (100% ret, ₹25) | 12 | 27305 | 146934.47 | 5.38 | 957697.91 | 778447.9 |
| Consolidate GUR/HYD 4→2 (85% ret, ₹25) | 12 | 25861 | 57139.98 | 2.21 | 372430.24 | 688653.41 |
| Consolidate GUR/HYD 4→2 (70% ret, ₹25) | 12 | 24417 | -32654.51 | -1.34 | -212837.43 | 598858.92 |
| Consolidate GUR/HYD 4→2 + MUM 4→3 (85%/95%*) | 11 | 25861 | 185939.98 | 7.19 | 1211930.24 | 817453.41 |
| Pause GUR/HYD nights (BLR+MUM 8 stores, ₹25) | 8 | 17678 | 63504.53 | 3.59 | 413913.44 | 695017.96 |
| GUR/HYD 4→2 (85% ret) + ₹30 night fee | 12 | 25861 | 186446.91 | 7.21 | 1215234.36 | 817960.34 |

> **Two key Tier-2 retention thresholds:** Overall Night Owl breaks even (₹0 total CM) at **`75.5%`** retention in Gurugram & Hyderabad, while consolidating 4 → 2 hubs *beats pausing both cities outright (`+₹63,505/8 wks`)* at **`86.1%`** retention!

![Margin Waterfall](../outputs/charts/03_margin_waterfall_night_vs_day.png)
![City Hour-Band Heatmap](../outputs/charts/04_city_hourband_heatmap.png)
![Store Night Economics](../outputs/charts/05_store_night_economics.png)
![Counterfactual Scenarios](../outputs/charts/06_scenarios_pnl.png)
![Refund Paradox](../outputs/charts/09_refund_ontime_paradox.png)

---

## M3. The 12 Business Questions

All 12 answers are **100% cross-verified** via automated `assert` checks comparing pure SQLite SQL (`sql/zippto_analysis.sql`) against pandas.

| q_num | question | answer |
| --- | --- | --- |
| 1 | How many delivered orders are there after cleaning (all 16 weeks)? | 316,981 delivered orders |
| 2 | Net GMV (GMV minus refunds) by city since launch, ranked. | #1 Bengaluru: ₹32,123,771.74 \| #2 Mumbai: ₹29,164,027.49 \| #3 Gurugram: ₹17,017,372.66 \| #4 Hyderabad: ₹16,815,852.52 |
| 3 | Share of orders since launch that are night orders (%). | 16.89% (29,343 / 173,726) |
| 4 | Average order value (GMV) of night and day orders since launch. | Night: ₹475.08 \| Day: ₹575.30 |
| 5 | On-time % (delivered within promised minutes) for night and day orders since launch. | Night: 80.31% \| Day: 66.58% |
| 6 | Contribution margin per order for night and day orders since launch. | Night: -₹21.52 \| Day: +₹97.17 |
| 7 | Which city has the most negative contribution margin per night order? | Hyderabad (-₹52.14/order; total -₹263,896.17) |
| 8 | Night repeat rate: % of customers with >=1 night order since launch who placed 2+. | 85.72% (7,687 / 8,968) |
| 9 | Refund rate (refunded GMV as % of GMV) for night and day orders since launch. | Night: 2.72% \| Day: 1.81% |
| 10 | How many duplicate order rows did you remove? | 3,702 duplicate rows |
| 11 | How many raw rows have timestamps stamped in UTC? | 102,224 raw rows |
| 12 | Experiment: night orders per assigned user (free_delivery vs control) and % lift. | free_delivery: 0.7467 (15,754/21,098) \| control: 0.6501 (13,589/20,902) \| Lift: +14.85% |

### Exact SQL Queries & Verification Notes

### Q1. How many delivered orders are there after cleaning (all 16 weeks)?
- **Answer:** **316,981 delivered orders**
- **Notes:** 340,249 raw - 3,702 dup order_ids - 900 test - 8,661 cancelled - 10,005 refund rows = 316,981.

```sql
SELECT COUNT(*) AS delivered_orders
FROM v_delivered_orders;
```

### Q2. Net GMV (GMV minus refunds) by city since launch, ranked.
- **Answer:** **#1 Bengaluru: ₹32,123,771.74 | #2 Mumbai: ₹29,164,027.49 | #3 Gurugram: ₹17,017,372.66 | #4 Hyderabad: ₹16,815,852.52**
- **Notes:** Refunds linked to parent order_id (not refund timestamp). Total net GMV = ₹95,121,024.41.

```sql
SELECT
    RANK() OVER (ORDER BY SUM(net_gmv) DESC) AS city_rank,
    city,
    COUNT(*) AS orders,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_amount), 2) AS refunds,
    ROUND(SUM(net_gmv), 2) AS net_gmv
FROM v_delivered_orders
WHERE since_launch = 1
GROUP BY city
ORDER BY net_gmv DESC;
```

### Q3. Share of orders since launch that are night orders (%).
- **Answer:** **16.89% (29,343 / 173,726)**
- **Notes:** Exact: 16.8904%. Night = 00:00–03:59:59 IST on/after 2026-09-28.

```sql
SELECT
    SUM(is_night) AS night_orders,
    COUNT(*) AS total_orders,
    ROUND(100.0 * SUM(is_night) / COUNT(*), 4) AS night_share_pct
FROM v_delivered_orders
WHERE since_launch = 1;
```

### Q4. Average order value (GMV) of night and day orders since launch.
- **Answer:** **Night: ₹475.08 | Day: ₹575.30**
- **Notes:** Night baskets are ₹100.22 (-17.4%) smaller than day baskets.

```sql
SELECT
    day_part,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS aov_gmv
FROM v_delivered_orders
WHERE since_launch = 1
GROUP BY day_part
ORDER BY day_part DESC;
```

### Q5. On-time % (delivered within promised minutes) for night and day orders since launch.
- **Answer:** **Night: 80.31% | Day: 66.58%**
- **Notes:** Uses delivered_minutes <= promised_minutes (night promise = 15 min, day promise = 10 min). If strict <: Night 71.66%, Day 55.63%.

```sql
SELECT
    day_part,
    SUM(is_on_time) AS on_time_orders,
    COUNT(*) AS total_orders,
    ROUND(100.0 * SUM(is_on_time) / COUNT(*), 4) AS on_time_pct
FROM v_delivered_orders
WHERE since_launch = 1
GROUP BY day_part
ORDER BY day_part DESC;
```

### Q6. Contribution margin per order for night and day orders since launch.
- **Answer:** **Night: -₹21.52 | Day: +₹97.17**
- **Notes:** Exact cost_sheet.json formula incl. all 896 store-nights (16 stores × 56 nights × ₹2,300 = ₹2,060,800; 0 zero-order store-nights). Total night CM = -₹631,513.43; day CM = +₹14,030,313.76. Ex-refund sensitivity (56 nights): Night -₹24.36 | Day +₹94.88.

```sql
WITH night_store_fixed AS (
    SELECT SUM(store_night_cost) AS total_store_cost, COUNT(*) AS store_nights
    FROM v_store_nights_since_launch
)
SELECT
    d.day_part,
    COUNT(*) AS orders,
    ROUND(AVG(d.net_revenue), 4) AS avg_net_revenue,
    ROUND(AVG(d.rider_cost_per_order), 4) AS avg_rider_cost,
    ROUND(AVG(d.packaging_cost), 4) AS avg_packaging_cost,
    ROUND(CASE WHEN d.day_part = 'night' THEN (SELECT total_store_cost FROM night_store_fixed) / COUNT(*) ELSE 0.0 END, 4) AS avg_store_cost,
    ROUND((SUM(d.cm_before_store) - CASE WHEN d.day_part = 'night' THEN (SELECT total_store_cost FROM night_store_fixed) ELSE 0.0 END) / COUNT(*), 4) AS cm_per_order,
    ROUND(SUM(d.cm_before_store) - CASE WHEN d.day_part = 'night' THEN (SELECT total_store_cost FROM night_store_fixed) ELSE 0.0 END, 2) AS total_cm
FROM v_delivered_orders d
WHERE d.since_launch = 1
GROUP BY d.day_part
ORDER BY d.day_part DESC;
```

### Q7. Which city has the most negative contribution margin per night order?
- **Answer:** **Hyderabad (-₹52.14/order; total -₹263,896.17)**
- **Notes:** Gurugram is a close #2 (-₹50.65/order; total -₹265,379.95). Mumbai (-₹9.41), Bengaluru (-₹1.77). Ex-refund sensitivity (56 nights): Hyderabad -₹54.67.

```sql
WITH city_store_cost AS (
    SELECT city, SUM(store_night_cost) AS store_cost, COUNT(*) AS store_nights
    FROM v_store_nights_since_launch
    GROUP BY city
)
SELECT
    d.city,
    COUNT(*) AS night_orders,
    ROUND(SUM(d.cm_before_store) / COUNT(*), 2) AS cm_before_store_per_order,
    ROUND(c.store_cost / COUNT(*), 2) AS store_cost_per_order,
    ROUND((SUM(d.cm_before_store) - c.store_cost) / COUNT(*), 2) AS cm_per_night_order,
    ROUND(SUM(d.cm_before_store) - c.store_cost, 2) AS total_night_cm
FROM v_delivered_orders d
JOIN city_store_cost c ON d.city = c.city
WHERE d.since_launch = 1 AND d.is_night = 1
GROUP BY d.city, c.store_cost
ORDER BY cm_per_night_order ASC;
```

### Q8. Night repeat rate: % of customers with >=1 night order since launch who placed 2+.
- **Answer:** **85.72% (7,687 / 8,968)**
- **Notes:** Exact: 85.7159%. Free delivery: 88.11% vs Control: 83.26%.

```sql
WITH cust_night AS (
    SELECT customer_id, COUNT(*) AS night_orders
    FROM v_delivered_orders
    WHERE since_launch = 1 AND is_night = 1
    GROUP BY customer_id
)
SELECT
    SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
    COUNT(*) AS night_customers,
    ROUND(100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 4) AS night_repeat_rate_pct
FROM cust_night;
```

### Q9. Refund rate (refunded GMV as % of GMV) for night and day orders since launch.
- **Answer:** **Night: 2.72% | Day: 1.81%**
- **Notes:** Exact: Night 2.7188% (4.62% of orders) vs Day 1.8104% (2.99% of orders) — 1.50x higher despite 80.3% on-time rate.

```sql
SELECT
    day_part,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_amount), 2) AS refunded_gmv,
    ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 4) AS refund_rate_pct
FROM v_delivered_orders
WHERE since_launch = 1
GROUP BY day_part
ORDER BY day_part DESC;
```

### Q10. How many duplicate order rows did you remove?
- **Answer:** **3,702 duplicate rows**
- **Notes:** 1,133 exact raw + 1,022 city-variant + 775 UTC/IST-variant + 772 both. (3,685 non-test + 17 test; every pair identical on normalized business fields.)

```sql
SELECT
    COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_order_rows_removed
FROM orders_raw;
```

### Q11. How many raw rows have timestamps stamped in UTC?
- **Answer:** **102,224 raw rows**
- **Notes:** 100% of source_system='legacy_pos' (all end with 'Z', 0 mismatch). After dedup preferring 'app', 100,118 kept rows originated from legacy_pos.

```sql
SELECT
    SUM(CASE WHEN source_system = 'legacy_pos' THEN 1 ELSE 0 END) AS raw_utc_rows
FROM orders_raw;
```

### Q12. Experiment: night orders per assigned user (free_delivery vs control) and % lift.
- **Answer:** **free_delivery: 0.7467 (15,754/21,098) | control: 0.6501 (13,589/20,902) | Lift: +14.85%**
- **Notes:** Exact lift: +14.854998% (rounds to +14.85%; Welch p=1.66e-10). CRITICAL: decays from +36.57% in W9 to -0.03% in W16 (novelty mirage!).

```sql
WITH grp_users AS (
    SELECT experiment_group, COUNT(*) AS assigned_users
    FROM experiment_assignment
    GROUP BY experiment_group
),
grp_orders AS (
    SELECT
        e.experiment_group,
        COUNT(*) AS night_orders
    FROM v_delivered_orders d
    JOIN experiment_assignment e ON d.customer_id = e.customer_id
    WHERE d.since_launch = 1 AND d.is_night = 1
    GROUP BY e.experiment_group
),
rates AS (
    SELECT
        u.experiment_group,
        u.assigned_users,
        COALESCE(o.night_orders, 0) AS night_orders,
        1.0 * COALESCE(o.night_orders, 0) / u.assigned_users AS night_orders_per_user
    FROM grp_users u
    LEFT JOIN grp_orders o ON u.experiment_group = o.experiment_group
)
SELECT
    experiment_group,
    assigned_users,
    night_orders,
    ROUND(night_orders_per_user, 6) AS night_orders_per_user,
    ROUND(100.0 * (
        night_orders_per_user / (SELECT night_orders_per_user FROM rates WHERE experiment_group = 'control') - 1.0
    ), 2) AS lift_vs_control_pct
FROM rates
ORDER BY experiment_group DESC;
```


---

## M4. Experiment Readout

### Randomization Integrity
- **Sample Ratio Mismatch (SRM):** PASS overall (`21,098` vs `20,902`, `50.23%`, χ²=`0.915`, `p=0.339`) and PASS in all 4 cities.
| scope | treat_n | control_n | treat_share_pct | chi2 | p_value | status |
| --- | --- | --- | --- | --- | --- | --- |
| Overall | 21098 | 20902 | 50.2333 | 0.9147 | 0.3389 | PASS |
| Bengaluru | 7255 | 7119 | 50.4731 | 1.2868 | 0.2566 | PASS |
| Gurugram | 3729 | 3798 | 49.5417 | 0.6325 | 0.4264 | PASS |
| Hyderabad | 3727 | 3731 | 49.9732 | 0.0021 | 0.9631 | PASS |
| Mumbai | 6387 | 6254 | 50.5261 | 1.3993 | 0.2368 | PASS |

- **Pre-Launch Covariate Balance (W1–W8):** All 7 covariates have `|SMD| < 0.03` (well below the `0.10` balance threshold). Note honestly: `signup_days` shows `p = 0.0088` purely due to statistical power at `N = 42,000` detecting a tiny 2.95-day difference (253.6 vs 256.6 days, `SMD = −0.0255`); adjusted OLS (`+0.0968`, `p = 1.53e-10`) matches unadjusted OLS (`+0.0966`, `p = 1.65e-10`).
| covariate | treat_mean | control_mean | diff | smd | p_value | balanced_smd_lt_0_1 |
| --- | --- | --- | --- | --- | --- | --- |
| Pre-launch orders (W1–W8) | 3.4076 | 3.4141 | -0.0065 | -0.0021 | 0.8257 | True |
| Pre-launch GMV ₹ (W1–W8) | 1961.7794 | 1972.9106 | -11.1312 | -0.0061 | 0.5337 | True |
| Pre-launch discount ₹ (W1–W8) | 40.2372 | 40.5344 | -0.2972 | -0.005 | 0.6093 | True |
| Pre-launch refunds ₹ (W1–W8) | 36.4905 | 34.5371 | 1.9534 | 0.0145 | 0.1363 | True |
| Pre-launch promo orders (W1–W8) | 0.6129 | 0.6176 | -0.0046 | -0.0052 | 0.5944 | True |
| Pre-launch CM ₹ (W1–W8) | 331.3982 | 333.5692 | -2.171 | -0.0068 | 0.4845 | True |
| Account tenure at launch (days) | 253.6172 | 256.5688 | -2.9516 | -0.0255 | 0.0088 | True |

### Pooled User-Level ITT Outcomes (Welch + 2,000-Draw Bootstrap 95% CIs)
| metric | treat_mean | control_mean | abs_diff | lift_pct | ci_95_lo | ci_95_hi | boot_ci_95_lo | boot_ci_95_hi | p_welch |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Night conversion rate (≥1 order) | 0.2153 | 0.2118 | 0.0035 | 1.6675 | -0.0043 | 0.0114 | -0.0041 | 0.0112 | 0.3773 |
| Night orders per assigned user | 0.7467 | 0.6501 | 0.0966 | 14.855 | 0.067 | 0.1262 | 0.0667 | 0.1255 | 0.0 |
| Night GMV ₹ per assigned user | 355.0855 | 308.5141 | 46.5714 | 15.0954 | 32.0307 | 61.1121 | 32.7738 | 60.7846 | 0.0 |
| Night CM pre-store ₹ per user | 27.8211 | 40.2984 | -12.4774 | -30.9625 | -14.1554 | -10.7993 | -14.165 | -10.7546 | 0.0 |
| Night CM ₹ per user (incl. store) | -24.5768 | -5.4058 | -19.1711 | 354.6404 | -20.5 | -17.8422 | -20.4221 | -17.8732 | 0.0 |
| Night CM ex-refund ₹ per user | -26.6898 | -7.262 | -19.4278 | 267.5251 | -20.8073 | -18.0483 | -20.8743 | -18.0548 | 0.0 |
| Day orders per assigned user | 3.4539 | 3.4213 | 0.0326 | 0.9537 | -0.026 | 0.0912 | -0.0245 | 0.0909 | 0.2752 |
| Day GMV ₹ per assigned user | 1991.3397 | 1963.9444 | 27.3953 | 1.3949 | -7.6889 | 62.4794 | -8.778 | 61.6663 | 0.1259 |
| Day CM ₹ per assigned user | 336.5496 | 331.5372 | 5.0124 | 1.5119 | -1.0687 | 11.0934 | -0.6632 | 10.9723 | 0.1062 |
| Total orders per assigned user | 4.2006 | 4.0714 | 0.1292 | 3.1735 | 0.0635 | 0.1949 | 0.0626 | 0.1943 | 0.0001 |
| Total CM ₹ per assigned user | 311.9727 | 326.1314 | -14.1587 | -4.3414 | -20.3885 | -7.9289 | -20.7612 | -7.8295 | 0.0 |

- **CUPED (pre-launch orders covariate):** night orders diff = `+0.0966` (`p=1.64e-10`), variance reduction = `0.01%` (low because `corr(pre_orders, night_orders) = 0.008`). By contrast, CUPED on **day orders** cuts variance by **`40.1%`**, yet the day-order lift remains statistically insignificant (`+0.0368`, `p=0.112`) — strengthening the null finding on day halo!
- **MDE @ 80% power, α = 0.05:** Conversion `1.12 pp`, night orders/user `0.0423`, day orders/user `0.0838`.

### Per-Order & Buyer-Conditional Outcomes
| metric | treat_mean | control_mean | diff | ci_95_lo | ci_95_hi | p_value |
| --- | --- | --- | --- | --- | --- | --- |
| Night AOV (GMV ₹) | 475.5359 | 474.5427 | 0.9932 | -4.189 | 6.1755 | 0.7072 |
| Discount per night order ₹ | 10.7251 | 10.9733 | -0.2482 | -0.7997 | 0.3034 | 0.3778 |
| Delivery fee per night order ₹ | 0.0 | 25.0 | -25.0 | -25.0 | -25.0 | 0.0 |
| Net revenue per night order ₹ | 102.2584 | 126.9853 | -24.7269 | -25.8627 | -23.5911 | 0.0 |
| CM before store per night order ₹ | 37.2584 | 61.9853 | -24.7269 | -25.8627 | -23.5911 | 0.0 |
| Contribution margin per night order ₹ | -32.9137 | -8.3149 | -24.5987 | -25.8884 | -23.3091 | 0.0 |
| On-time delivery rate | 0.8036 | 0.8026 | 0.001 | -0.0081 | 0.0102 | 0.8225 |
| Refunded order share | 0.0468 | 0.0456 | 0.0013 | -0.0035 | 0.0061 | 0.5984 |
| Refund amount per night order ₹ | 12.8625 | 12.9783 | -0.1158 | -1.8006 | 1.569 | 0.8928 |
| Night orders per night buyer (freq) | 3.4685 | 3.0703 | 0.3982 | 0.3291 | 0.4674 | 0.0 |
| Night repeat rate (≥2 \| ≥1 night order) | 0.8811 | 0.8326 | 0.0485 | 0.0341 | 0.063 | 0.0 |

### Novelty Effect & Pull-Forward Analysis (The Crucial Finding!)
- **Panel regression (`n ~ treat × week_idx`, user-clustered SEs):** Week-9 lift = `+0.02388/user/wk` (`p=4.04e-21`), **linear decay = `-0.00337/user/wk²` (`p=5.37e-14`)**, control slope = `+0.00047` (`p=0.120`, flat).
- **Period splits:** W9–W10 `+31.90%` (`p=7.3e-21`) → W11–W14 `+12.28%` (`p=2.4e-06`) → **W15–W16 `+3.67%` (`p=0.229`, NS)**.
| week_num | treat_orders | control_orders | treat_orders_per_user | control_orders_per_user | lift_pct | p_value | treat_new_buyers | control_new_buyers |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 9.0 | 2287.0 | 1659.0 | 0.1084 | 0.0794 | 36.5735 | 0.0 | 1809.0 | 1382.0 |
| 10.0 | 2117.0 | 1649.0 | 0.1003 | 0.0789 | 27.1882 | 0.0 | 1063.0 | 979.0 |
| 11.0 | 2012.0 | 1779.0 | 0.0954 | 0.0851 | 12.0466 | 0.0023 | 658.0 | 735.0 |
| 12.0 | 1908.0 | 1652.0 | 0.0904 | 0.079 | 14.4234 | 0.0004 | 396.0 | 474.0 |
| 13.0 | 1863.0 | 1675.0 | 0.0883 | 0.0801 | 10.1906 | 0.0112 | 240.0 | 362.0 |
| 14.0 | 1934.0 | 1703.0 | 0.0917 | 0.0815 | 12.5093 | 0.0017 | 173.0 | 233.0 |
| 15.0 | 1856.0 | 1711.0 | 0.088 | 0.0819 | 7.4668 | 0.062 | 129.0 | 160.0 |
| 16.0 | 1777.0 | 1761.0 | 0.0842 | 0.0843 | -0.0289 | 0.994 | 74.0 | 101.0 |

### City Heterogeneous Treatment Effects (Pooled W9–W16)
| city | treat_orders_per_user | control_orders_per_user | lift_pct | p_value | treat_conv_pct | control_conv_pct | treat_cm_per_user | control_cm_per_user |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Gurugram | 0.765 | 0.628 | 21.879 | 0.0 | 21.534 | 20.537 | -47.412 | -23.323 |
| Mumbai | 0.768 | 0.65 | 18.118 | 0.0 | 22.201 | 21.075 | -15.96 | 2.8 |
| Bengaluru | 0.736 | 0.665 | 10.736 | 0.006 | 21.337 | 21.646 | -9.358 | 7.034 |
| Hyderabad | 0.712 | 0.645 | 10.468 | 0.056 | 20.741 | 21.094 | -46.122 | -24.658 |

### Spillover / SUTVA Check
- Correlation between store-night order volume and on-time %: `r = +0.0036` (no rider saturation).
- Control group on-time % during peak W9–W10 surge (`80.14%`) vs steady W15–W16 (`80.04%`) — virtually identical!

![Novelty Decay](../outputs/charts/07_experiment_novelty_decay.png)
![Experiment Forest](../outputs/charts/08_experiment_outcomes_forest.png)

---

## M5. Dashboard Guide
Launch locally: `streamlit run app/dashboard.py` (auto-builds cleaned artifacts if missing on Streamlit Cloud).  
**Sidebar filters:** Time Window (Since Launch / All 16 Weeks), Week Range slider, City, Hour Band, Experiment Group, and Margin Formula toggle (`cost_sheet.json` vs deduct-refund sensitivity).  
**7 Tabs:** Overview & Drill-Down (City → Store → Hour), Unit Economics & Interactive Turnaround Simulator, Experiment & Novelty, 12 Business Questions Explorer (live SQL re-run), Data Quality Audit, Bonus Halo & Forecast, and Bonus "Ask the Data" SQL Chat.

---

## M6. CFO Memo (Embedded — Also Standalone `CFO_Memo.pdf`)
**Decision: FIX & FOCUS — Do Not Kill Night Owl; End Free Delivery & Consolidate Tier-2 Hubs**
1. **End free night delivery immediately** and reinstate the ₹25 delivery fee for 100% of users (recovers ₹3.94L / 8 wks waived fees; W16 lift = **−0.03%**, `p = 0.994`).
2. **Keep and scale Bengaluru & Mumbai (4 stores each) at ₹25 fee** — BLR is profitable (`+₹72.6k / 8 wks`, `42.4` vs `37.2` BE); MUM is near break-even (`−₹9.1k / 8 wks`, `36.5` vs `37.1` BE).
3. **Consolidate Gurugram & Hyderabad from 4 → 2 hubs each** (pilot HYD first; exit both Tier-2 cities if retention drops below **86.1%** hurdle vs pause; overall Night Owl breaks even at **75.5%**).
4. **Fix night pick/pack refund defect** (`4.62%` vs `2.99%` day orders, `2.72%` vs `1.81%` GMV) even on on-time orders (`4.68%` vs `4.40%` late).

**Three Pieces of Evidence:** (1) Fixed store cost (`₹20.6L / 8 wks`) + fee waiver drive `−₹631.5k` loss (`−₹21.52/ord`), while Tier-1 works at ₹25 fee (`+₹61.99` pre-store CM, `37.1` BE vs `61.7` at ₹0 fee). (2) Pooled `+14.85%` lift hides linear novelty decay (`+36.6%` W9 → `−0.03%` W16; flat conversion `21.53%` vs `21.18%`, `p = 0.38`; `−₹14.16` total CM/user). (3) Control users repeat at `83.3%` without free delivery, zero daytime halo exists (obs. DiD `−0.053`, `p = 0.089`; ITT `+0.033`, `p = 0.275`), and night refunds are `1.5×` day uniformly.

**Bottom-Line Impact:** Moves Night Owl from **−₹631.5k / 8 wks (−₹4.12M/yr)** to **+₹63.5k / 8 wks (+₹414k/yr)** floor (pause Tier-2) or up to **+₹146.9k / 8 wks (+₹958k/yr)** at 100% hub retention. *(Standalone 1-page print layout: [`reports/CFO_Memo.pdf`](./CFO_Memo.pdf).)*

---

## M7. AI Judgment
### Where AI Accelerated Work
1. Rapidly generated vectorized pandas/SQLite cleaning pipelines, multi-model forecasting backtests, 2,000-draw stratified bootstrap CIs, and 11 publication-grade charts.
2. Scaffolded a full 7-tab Streamlit dashboard with interactive Scenario Planner, deterministic NL-to-SQL chat, and automated HTML-to-PDF executive reports.

### How I Verified Every Output
1. **Cross-engine assertions:** Automated `assert` tests comparing pure SQLite SQL (`sql/zippto_analysis.sql`) vs independent pandas logic for all 12 questions (0.000 tolerance on counts/ranks, `<0.01` on rounded currency).
2. **Boundary & invariant checks:** Verified `source_system == 'legacy_pos'` matches `endswith('Z')` with **0 mismatches**, duplicate multiplicity is strictly 2 across **all 3,702 pairs** with 0 business-field diffs, normalized city matches `stores.csv` & `riders.csv` with **0 mismatches**, and refund timestamps are **deterministically +21,600 s (+6.00 h)** after every single parent order.
3. **Statistical sanity checks:** Verified SRM, SMD covariate balance, OLS adjustment, user-clustered panel SEs, spillover correlations, and holdout forecast backtesting.

### Concrete Places AI / Naive First Passes Were Wrong
1. **Disguised Duplicates (`drop_duplicates()`):** A naive AI-suggested `df.drop_duplicates()` catches only **1,133 exact rows** and misses **2,569 duplicate orders** differing only by city alias (`Mumbai`/`Bombay`) or system timestamp (`app` IST vs `legacy_pos` UTC) — silently inflating delivered orders by 2,400+ rows!
2. **+6h Refund Timestamp Lag (and the Phantom 57th Night!):** A naive SQL query filtering `WHERE status='REFUNDED' AND hour IN (0,1,2,3)` attributes **2,946 evening refunds** to night and **drops all 1,357 true night refunds**, inverting the refund story (3.71% fake vs 2.72% true night GMV refund rate!). **Even more subtly**, a second AI cross-check built the store-night calendar up to `max(created_at_ist)` *including* `REFUNDED` rows (`2026-11-23 05:03:47`, 36 refund stamps from 22 Nov evening, **0 delivered orders**), creating **16 phantom store-nights** (`₹36,800` fake cost) and wrongly pushing Night CM from **−₹24.36 → −₹25.62** (ex-refund) and Hyderabad from **−₹54.67 → −₹56.49**!
3. **Double-Rounding Bug Caught on Q12:** My *own* first SQL query ran `ROUND(..., 4)` on exact lift `14.854998%`, producing `14.8550`, which then rounded **up** to `+14.86%` on display — caught by cross-checking against the second AI's run (`+14.85%`), verified mathematically, and fixed to `ROUND(..., 2) = 14.85%`!
4. **Pooled Experiment Mirage:** Taking the headline `+14.85%` (`p = 1.7e-10`) at face value endorses a cash-burning promo; forcing week-by-week novelty decomposition revealed linear decay to **−0.03% in W16 (`p = 0.994`)**.
5. **Real Engineering & QA Bugs Caught During Execution:** (a) Unmaterialized SQLite `ROW_NUMBER()` and `v_store_nights_since_launch` views plus a slow Q12 `LEFT JOIN` stalled queries (`>180s`); fixed by materializing & indexing (`<0.25s`). (b) A `RangeIndex` vs `DatetimeIndex` mismatch in `pd.concat` inside the OLS forecast model threw `MissingDataError: exog contains inf or nans`; fixed with `np.column_stack`. (c) Visual PDF inspection caught a 12px footer overflow onto page 2 of `CFO_Memo.pdf` and an arrow piercing `+₹57.1k` on Figure 6 — both fixed and re-verified visually.

---

## Bonus 1 — Day Halo vs Cannibalization
Do night users order more during the day too? We test with **6 progressively more rigorous methods**:
| method | estimate | ci_95_lo | ci_95_hi | p_value | interpretation |
| --- | --- | --- | --- | --- | --- |
| Naive observational (night vs non-night user, post day orders) | 0.0018 | -0.0694 | 0.0731 | 0.9602 | Confounded by user baseline activity; still flat (+0.002). |
| Observational DiD (post - pre day orders, night vs non-night) | -0.053 | -0.1141 | 0.0081 | 0.0889 | Marginally negative (slight noise/cannibalization hint, p=0.089). |
| Controlled DiD (adjusting city + signup tenure) | -0.0531 | -0.1142 | 0.008 | 0.0883 | Unchanged after controls — no day halo effect. |
| Randomized ITT (free_delivery -> post day orders) | 0.0326 | -0.026 | 0.0912 | 0.2752 | Causal test: statistically indistinguishable from 0. |
| Randomized DiD (free_delivery -> post minus pre day orders) | 0.0392 | -0.0109 | 0.0893 | 0.1252 | Most precise causal test; zero evidence of day habit lift. |
| 2SLS / Wald IV (Δ day orders per 1 incremental night order) | 0.3379 | -0.311 | 0.9918 | 0.2752 | Wide CI spans cannibalization to modest halo; inconclusive. |

**Verdict:** Growth's daytime habit-halo claim has **no empirical support** in 8 weeks of data. Observational comparisons are flat/marginally negative (`−0.053`, `p=0.089`), and the randomized experiment finds no statistically significant day-order lift (`+0.033`, `95% CI: [−0.026, +0.091]`, `p=0.275`).

![Bonus 1 Day Halo](../outputs/charts/10_bonus1_day_halo.png)

---

## Bonus 2 — 4-Week Night Demand Forecast (Weeks 17–20)
Daily night orders (28 Sep – 22 Nov 2026) evaluated with a **14-day holdout backtest (W15–W16)**:
| model | mae | rmse | mape_pct | test_period |
| --- | --- | --- | --- | --- |
| Holt-Winters (Damped+Weekly) | 15.41 | 20.25 | 3.1 | W15–W16 (14d holdout) |
| Log-Trend + DOW OLS | 16.69 | 20.32 | 3.34 | W15–W16 (14d holdout) |
| 14-Day Moving Average | 14.5 | 22.13 | 2.94 | W15–W16 (14d holdout) |
| Seasonal Naive (7d) | 19.36 | 27.33 | 3.91 | W15–W16 (14d holdout) |

- **Best model by RMSE:** `Holt-Winters (Damped+Weekly)` (MAPE = `3.10%`).
- **4-Week BAU forecast (W17–W20, blended):** **`14,157` orders** (`3,539`/wk).
- **4-Week Policy-Adjusted forecast (100% ₹25 fee):** **`13,653` orders** (`3,413`/wk; `488`/night) — directly linked to the CFO decision!

### Sample City Weekly Forecast (₹25 Fee Steady State)
| week_num | city | bau_orders | policy_25_orders | orders_per_store_night_4_pol25 | orders_per_store_night_2_pol25 |
| --- | --- | --- | --- | --- | --- |
| 17 | Bengaluru | 1195.5 | 1188.3 | 42.4 | 84.9 |
| 17 | Mumbai | 1106.7 | 1021.5 | 36.5 | 73.0 |
| 17 | Gurugram | 638.9 | 599.0 | 21.4 | 42.8 |
| 17 | Hyderabad | 602.5 | 604.3 | 21.6 | 43.2 |
| 18 | Bengaluru | 1194.2 | 1188.3 | 42.4 | 84.9 |
| 18 | Mumbai | 1105.5 | 1021.5 | 36.5 | 73.0 |
| 18 | Gurugram | 638.2 | 599.0 | 21.4 | 42.8 |
| 18 | Hyderabad | 601.8 | 604.3 | 21.6 | 43.2 |

![Bonus 2 Forecast](../outputs/charts/11_bonus2_forecast.png)

---

## Bonus 3 — "Ask the Data" Live SQL Chat
Built directly into Tab 7 of `app/dashboard.py` (`src/ask_data.py`). Translates natural-language questions (city, store, hour, promo, weekly novelty, repeat rate, data quality, experiment) into **parameterized read-only SQLite queries** with zero hallucinations — displaying the exact SQL executed, result table, and interactive Plotly chart.

---

## Appendix — Walkthrough Interview Prep (3 Expected Questions)
1. **A Cleaning Decision:** *"Why did you deduplicate by `order_id` after normalization instead of `drop_duplicates()`?"* — Because `1,133` pairs are exact raw copies, while `2,569` pairs are identical orders recorded once in `app` (IST) and once in `legacy_pos` (UTC) and/or with a city alias (`Mumbai`/`Bombay`). Deduplicating on raw rows leaves 2,569 double-counted orders! Every single pair of the 3,702 has multiplicity 2 and identical normalized business fields.
2. **How Margin Was Computed:** *"Walk me through `−₹21.52` night CM."* — Per `cost_sheet.json`: `0.22 × (₹475.08 − ₹10.84) + ₹11.58 = ₹113.71` net revenue, minus `₹58.00` rider (00–03 IST rate), minus `₹7.00` packaging = `+₹48.71` pre-store CM, minus `₹70.23` allocated fixed night store cost (`16 stores × 56 nights × ₹2,300 = ₹2,060,800 ÷ 29,343` orders; zero-safe cross-join across all 896 store-nights) = **`−₹21.52/order`**. (We also verified ex-refund sensitivity = `−₹24.36/order`, same decision.)
3. **Could the Experiment Result Be Wrong?** — Yes, check 4 ways: (a) **Novelty/pull-forward** — it *is* misleading when pooled! Weekly lift collapses from `+36.6%` to `−0.03%` by W16 (`p=0.994`). (b) **Randomization** — passed SRM (`p=0.34`) and `|SMD|<0.03` on all covariates; small `signup_days` p=0.0088 doesn't alter OLS (`+0.0968` vs `+0.0966`). (c) **SUTVA/spillover** — rider congestion could hurt control; checked (`r=+0.004` vol vs on-time; control SLA flat W9–10 vs W15–16). (d) **External horizon** — 8 weeks cannot prove zero multi-quarter habit formation; hence our recommendation to keep a Tier-1 holdout rather than shutting Night Owl completely.
