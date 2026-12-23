# Zippto Night Owl (v1.1) — Complete Analysis Report

**Quick Links:** [Live Dashboard](https://zippto-night-owl-answers-hjgkoaubdmqrzj9bpccaah.streamlit.app/) · [Public Report PDF](https://drive.google.com/file/d/1QL4pWAAtWtwcM4zg5nLbpk8ivy5Hfyy-/view?usp=sharing) · [GitHub Repo](https://github.com/bilalcodess/Zippto-Night-Owl-Answers) · [1-Page CFO Memo](./CFO_Memo.pdf)

## Read This First: The Night Owl Story

Zippto started midnight-to-4 AM delivery across 4 cities 8 weeks ago and gave free delivery to half of its users. **Right now, night orders lose ₹21.52 each** (total loss: **₹6.32 lakh** in 8 weeks), while day orders make **₹97.17**.

Free delivery looked helpful over all 8 weeks (**+14.85%** more night orders), but it only created excitement at launch (**+36.6%** in Week 9) and wore off to **−0.03%** by Week 16. It gave away **₹3.94 lakh** in fees and did **not** make people order more during the day.

**What to do:** Stop free night delivery now and bring back the **₹25 fee**. Keep **Bengaluru** (+₹72.6k) and **Mumbai** (−₹9.1k, almost break-even) open. Test cutting **Gurugram and Hyderabad from 4 night stores to 2** — if they keep at least **86.1%** of orders, that beats shutting them down (**+₹63.5k** floor, up to **+₹146.9k** per 8 weeks). Also check night packing quality, because night orders are refunded **1.5× more often** even when on time.

**Who is right — CFO or Growth?** Both are partly right. **Growth is right** that customers build a night habit (**83.3% repeat rate** even paying ₹25). **The CFO is right** that free delivery and low-volume stores in Gurugram and Hyderabad are losing cash. Keeping Tier-1 open at ₹25 fixes both.

---

## M1. Data Cleanup
We started with **340,249 raw rows** and ended with **316,981 clean delivered orders**. Three hidden issues would have given wrong answers: disguised duplicates (`3,702` vs `1,133`), `102,224` UTC timestamps needing `+5h30m` conversion to IST, and refund rows stamped exactly `+6 hours` later (which also creates 36 refund-only rows on `2026-11-23` — a fake 57th day if not filtered).

| step | issue | raw_rows_affected | rows_before | rows_after | fix |
| --- | --- | --- | --- | --- | --- |
| 1 | Duplicate order rows (by order_id) | 3702 | 340249 | 336547 | Deduplicate by order_id after normalizing city & UTC->IST (prefer app IST row); removes 1,133 exact + 2,569 disguised duplicates. |
| 2 | Non-canonical city spellings (incl. trailing spaces) | 102359 | 336547 | 336547 | TRIM() + LOWER() + alias mapping across 13 raw variants -> 4 canonical cities (0 mismatch vs store/rider city). |
| 3 | Mixed UTC & IST timestamps (legacy_pos) | 102224 | 336547 | 336547 | Convert all source_system='legacy_pos' (ISO-8601 Z suffix) timestamps +5h30m to IST. |
| 4 | Internal QA test orders (is_test=True, T*, C_TEST_QA) | 917 | 336547 | 335647 | Exclude is_test=True (917 raw / 900 deduplicated rows, all GMV=₹1.00, customer_id='C_TEST_QA'). |
| 5 | Cancelled orders | 8793 | 335647 | 326986 | Filter to status='DELIVERED' for fulfilled-order metrics (8,661 unique non-test cancellations excluded). |
| 6 | Refund rows (negative GMV, '-R' suffix, +6h lag) | 10128 | 326986 | 316981 | Link 10,005 unique REFUNDED rows to parent delivered orders via order_id (strip '-R') instead of counting as standalone orders or filtering by refund timestamp. |

### Duplicate Types & City Name Fixes
| duplicate_type | duplicate_pairs |
| --- | --- |
| Exact full-row duplicate | 1133 |
| Same system, different city spelling | 1022 |
| Cross-system (IST vs UTC), same city | 775 |
| Cross-system (IST vs UTC) + different city spelling | 772 |
| Clean City | Raw Spelling | Raw Rows | Was Messy? |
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

### Before vs After (What Breaks Without Cleaning)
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

![Data Cleanup Waterfall](../outputs/charts/01_dq_waterfall.png)
![UTC and Refund Traps](../outputs/charts/02_utc_and_refund_traps.png)

---

## M2. Profit & Costs (Are Night Orders Making Money?)
Right now, **no**. Zippto loses **₹21.52** on every night order (total loss: **₹6.32 lakh** in 8 weeks), while day orders make **₹97.17**. The main reason is the **₹2,300 fixed cost** per store every night — plus the ₹25 free delivery waiver. With the ₹25 fee back, **Bengaluru makes money (+₹72.6k)** and **Mumbai is almost break-even (−₹9.1k)**. **Gurugram and Hyderabad still lose money** because they do not get enough orders per store at night.

### By Time of Day & Refund Sensitivity
| Time Band | Orders | AOV | Disc | Fee | NetRev | Rider | Pkg | Store | Profit/Ord | Total ₹ | On-Time% | Ref% |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 00-03 Night | 29343 | 475.08 | 10.84 | 11.58 | 113.71 | 58.0 | 7.0 | 70.23 | -21.52 | -631513.43 | 80.31 | 2.72 |
| 06-11 Morning | 30545 | 573.51 | 11.63 | 15.0 | 138.61 | 34.0 | 7.0 | 0.0 | 97.61 | 2981613.32 | 66.46 | 1.88 |
| 12-16 Afternoon | 39435 | 579.37 | 11.73 | 15.0 | 139.88 | 34.0 | 7.0 | 0.0 | 98.88 | 3899384.56 | 67.13 | 1.8 |
| 17-21 Evening | 59747 | 573.48 | 11.77 | 15.0 | 138.58 | 34.0 | 7.0 | 0.0 | 97.58 | 5829943.37 | 66.1 | 1.77 |
| 22-23 Late Eve | 14656 | 575.48 | 11.74 | 15.0 | 139.02 | 42.0 | 7.0 | 0.0 | 90.02 | 1319372.51 | 67.34 | 1.85 |
| Period | Orders | Spec CM/Ord | Ex-Refund CM | Prop-Refund | Spec Total ₹ | Ex-Ref Total ₹ |
| --- | --- | --- | --- | --- | --- | --- |
| day | 144383 | 97.17 | 94.88 | 94.93 | 14030313.76 | 13699481.55 |
| night | 29343 | -21.52 | -24.36 | -24.3 | -631513.43 | -714893.05 |

### Steady-State Cities (@ ₹25 Fee) & Turnaround Options
| City | Ctrl Ord | Est Ord@25 | Ord/Night | Pre-Store | Break-Even | Store Cost | 8w Profit | Profit/Ord |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Bengaluru | 4731 | 9506.36 | 42.44 | 61.83 | 37.2 | 515200.0 | 72584.94 | 7.64 |
| Mumbai | 4067 | 8172.14 | 36.48 | 61.93 | 37.14 | 515200.0 | -9080.41 | -1.11 |
| Gurugram | 2385 | 4792.36 | 21.39 | 61.08 | 37.66 | 515200.0 | -222489.8 | -46.43 |
| Hyderabad | 2406 | 4834.56 | 21.58 | 63.28 | 36.35 | 515200.0 | -209280.25 | -43.29 |
| Option | Stores | 8w Ord | 8w Profit | Per Ord | Yearly ₹ | vs Today |
| --- | --- | --- | --- | --- | --- | --- |
| Status quo (50% free delivery, 16 stores) | 16 | 29343 | -631513.4 | -21.5 | -4116114.3 | 0.0 |
| End free delivery (₹25 fee, 16 stores) | 16 | 27305 | -368265.5 | -13.5 | -2400302.1 | 263247.9 |
| Consolidate GUR/HYD 4→2 (100% ret, ₹25) | 12 | 27305 | 146934.5 | 5.4 | 957697.9 | 778447.9 |
| Consolidate GUR/HYD 4→2 (85% ret, ₹25) | 12 | 25861 | 57140.0 | 2.2 | 372430.2 | 688653.4 |
| Consolidate GUR/HYD 4→2 (70% ret, ₹25) | 12 | 24417 | -32654.5 | -1.3 | -212837.4 | 598858.9 |
| Consolidate GUR/HYD 4→2 + MUM 4→3 (85%/95%*) | 11 | 25861 | 185940.0 | 7.2 | 1211930.2 | 817453.4 |
| Pause GUR/HYD nights (BLR+MUM 8 stores, ₹25) | 8 | 17678 | 63504.5 | 3.6 | 413913.4 | 695018.0 |
| GUR/HYD 4→2 (85% ret) + ₹30 night fee | 12 | 25861 | 186446.9 | 7.2 | 1215234.4 | 817960.3 |

### All 16 Night Stores & NIGHT15 Coupon
| City | Store | Orders | Ord/Night | AOV | Pre-Store | Store/Ord | Profit/Ord | 8w Total |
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
| Promo | Group | Orders | AOV | Discount | Fee | Pre-Store | Ref% |
| --- | --- | --- | --- | --- | --- | --- | --- |
| NIGHT15 | control | 2480 | 475.78 | 60.13 | 25.0 | 51.44 | 2.56 |
| NIGHT15 | free_delivery | 2837 | 469.32 | 59.56 | 0.0 | 25.15 | 2.36 |
| NONE | control | 11109 | 474.27 | 0.0 | 25.0 | 64.34 | 2.77 |
| NONE | free_delivery | 12917 | 476.9 | 0.0 | 0.0 | 39.92 | 2.78 |

![Margin Waterfall](../outputs/charts/03_margin_waterfall_night_vs_day.png)
![City Heatmap & Break-Even](../outputs/charts/04_city_hourband_heatmap.png)
![All 16 Night Stores](../outputs/charts/05_store_night_economics.png)
![8-Week Options](../outputs/charts/06_scenarios_pnl.png)
![Refunds vs On-Time](../outputs/charts/09_refund_ontime_paradox.png)

---

## M3. All 12 Business Questions (Quick Table + SQL Proof)
Every number below comes straight from SQLite SQL (`sql/zippto_analysis.sql`) and passed automated checks against Python.

| # | Question | Verified Answer |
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

### Q1. How many delivered orders are there after cleaning (all 16 weeks)?
- **Answer:** **316,981 delivered orders**
- **Note:** 340,249 raw - 3,702 dup order_ids - 900 test - 8,661 cancelled - 10,005 refund rows = 316,981.

```sql
SELECT COUNT(*) AS delivered_orders
FROM v_delivered_orders;
```

### Q2. Net GMV (GMV minus refunds) by city since launch, ranked.
- **Answer:** **#1 Bengaluru: ₹32,123,771.74 | #2 Mumbai: ₹29,164,027.49 | #3 Gurugram: ₹17,017,372.66 | #4 Hyderabad: ₹16,815,852.52**
- **Note:** Refunds linked to parent order_id (not refund timestamp). Total net GMV = ₹95,121,024.41.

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
- **Note:** Exact: 16.8904%. Night = 00:00–03:59:59 IST on/after 2026-09-28.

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
- **Note:** Night baskets are ₹100.22 (-17.4%) smaller than day baskets.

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
- **Note:** Uses delivered_minutes <= promised_minutes (night promise = 15 min, day promise = 10 min). If strict <: Night 71.66%, Day 55.63%.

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
- **Note:** Exact cost_sheet.json formula incl. all 896 store-nights (16 stores × 56 nights × ₹2,300 = ₹2,060,800; 0 zero-order store-nights). Total night CM = -₹631,513.43; day CM = +₹14,030,313.76. Ex-refund sensitivity (56 nights): Night -₹24.36 | Day +₹94.88.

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
- **Note:** Gurugram is a close #2 (-₹50.65/order; total -₹265,379.95). Mumbai (-₹9.41), Bengaluru (-₹1.77). Ex-refund sensitivity (56 nights): Hyderabad -₹54.67.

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
- **Note:** Exact: 85.7159%. Free delivery: 88.11% vs Control: 83.26%.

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
- **Note:** Exact: Night 2.7188% (4.62% of orders) vs Day 1.8104% (2.99% of orders) — 1.50x higher despite 80.3% on-time rate.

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
- **Note:** 1,133 exact raw + 1,022 city-variant + 775 UTC/IST-variant + 772 both. (3,685 non-test + 17 test; every pair identical on normalized business fields.)

```sql
SELECT
    COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_order_rows_removed
FROM orders_raw;
```

### Q11. How many raw rows have timestamps stamped in UTC?
- **Answer:** **102,224 raw rows**
- **Note:** 100% of source_system='legacy_pos' (all end with 'Z', 0 mismatch). After dedup preferring 'app', 100,118 kept rows originated from legacy_pos.

```sql
SELECT
    SUM(CASE WHEN source_system = 'legacy_pos' THEN 1 ELSE 0 END) AS raw_utc_rows
FROM orders_raw;
```

### Q12. Experiment: night orders per assigned user (free_delivery vs control) and % lift.
- **Answer:** **free_delivery: 0.7467 (15,754/21,098) | control: 0.6501 (13,589/20,902) | Lift: +14.85%**
- **Note:** Exact lift: +14.854998% (rounds to +14.85%; Welch p=1.66e-10). CRITICAL: decays from +36.57% in W9 to -0.03% in W16 (novelty mirage!).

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

## M4. Free Delivery Test (A/B Experiment)
Over all 8 weeks, free delivery looked good at first — customers placed **14.85% more night orders**. But week by week, the extra orders did not last. They were **36.6% higher in Week 9**, then fell every week down to **−0.03% in Week 16** (basically the same as customers paying ₹25). Free delivery also did not bring in more new night buyers overall (**21.53% vs 21.18%**), and it gave away **₹3.94 lakh** in fees — losing **₹14.16 per customer**.

- **Fairness checks:** Split passed (50.2% vs 49.8%, SRM p = 0.34). All starting habits balanced (`|SMD| < 0.03`).
- **Period breakdown:** Weeks 9–10 **+31.9%** → Weeks 11–14 **+12.3%** → Weeks 15–16 **+3.7% (p = 0.23, not meaningful)**.
- **Decay slope:** `-0.00337` orders/user/wk² (`p = 5.37e-14`). Control stayed flat (`p = 0.12`).
- **CUPED & rider crowding:** Using pre-launch day orders cuts day-order variance by **`40.1%`**, still finding no day-order lift (`p = 0.112`). Busy nights did not slow down control deliveries (`r = +0.004`).

| Outcome (Per Assigned User) | Free | ₹25 Ctrl | Diff | Lift % | Boot Lo | Boot Hi | p-val |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Night conversion rate (≥1 order) | 0.2153 | 0.2118 | 0.0035 | +1.67% | -0.0041 | 0.0112 | 0.377 |
| Night orders per assigned user | 0.7467 | 0.6501 | 0.0966 | +14.85% | 0.0667 | 0.1255 | <0.001 |
| Night GMV ₹ per assigned user | 355.0855 | 308.5141 | 46.5714 | +15.10% | 32.7738 | 60.7846 | <0.001 |
| Night CM pre-store ₹ per user | 27.8211 | 40.2984 | -12.4774 | -30.96% | -14.165 | -10.7546 | <0.001 |
| Night CM ₹ per user (incl. store) | -24.5768 | -5.4058 | -19.1711 | +354.64% | -20.4221 | -17.8732 | <0.001 |
| Night CM ex-refund ₹ per user | -26.6898 | -7.262 | -19.4278 | +267.53% | -20.8743 | -18.0548 | <0.001 |
| Day orders per assigned user | 3.4539 | 3.4213 | 0.0326 | +0.95% | -0.0245 | 0.0909 | 0.275 |
| Day GMV ₹ per assigned user | 1991.3397 | 1963.9444 | 27.3953 | +1.39% | -8.778 | 61.6663 | 0.126 |
| Day CM ₹ per assigned user | 336.5496 | 331.5372 | 5.0124 | +1.51% | -0.6632 | 10.9723 | 0.106 |
| Total orders per assigned user | 4.2006 | 4.0714 | 0.1292 | +3.17% | 0.0626 | 0.1943 | <0.001 |
| Total CM ₹ per assigned user | 311.9727 | 326.1314 | -14.1587 | -4.34% | -20.7612 | -7.8295 | <0.001 |
| Metric | Free Delivery | ₹25 Control | Diff | Low 95% | High 95% | p-val |
| --- | --- | --- | --- | --- | --- | --- |
| Night AOV (GMV ₹) | 475.536 | 474.543 | 0.993 | -4.189 | 6.175 | 0.707 |
| Discount per night order ₹ | 10.725 | 10.973 | -0.248 | -0.8 | 0.303 | 0.378 |
| Delivery fee per night order ₹ | 0.0 | 25.0 | -25.0 | -25.0 | -25.0 | <0.001 |
| Net revenue per night order ₹ | 102.258 | 126.985 | -24.727 | -25.863 | -23.591 | <0.001 |
| CM before store per night order ₹ | 37.258 | 61.985 | -24.727 | -25.863 | -23.591 | <0.001 |
| Contribution margin per night order ₹ | -32.914 | -8.315 | -24.599 | -25.888 | -23.309 | <0.001 |
| On-time delivery rate | 0.804 | 0.803 | 0.001 | -0.008 | 0.01 | 0.822 |
| Refunded order share | 0.047 | 0.046 | 0.001 | -0.004 | 0.006 | 0.598 |
| Refund amount per night order ₹ | 12.863 | 12.978 | -0.116 | -1.801 | 1.569 | 0.893 |
| Night orders per night buyer (freq) | 3.469 | 3.07 | 0.398 | 0.329 | 0.467 | <0.001 |
| Night repeat rate (≥2 \| ≥1 night order) | 0.881 | 0.833 | 0.049 | 0.034 | 0.063 | <0.001 |
| City | Free/User | ₹25/User | Lift % | p-val | Free Buy% | ₹25 Buy% | Free ₹/U | ₹25 ₹/U |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Gurugram | 0.765 | 0.628 | 21.879 | 0.0 | 21.534 | 20.537 | -47.412 | -23.323 |
| Mumbai | 0.768 | 0.65 | 18.118 | 0.0 | 22.201 | 21.075 | -15.96 | 2.8 |
| Bengaluru | 0.736 | 0.665 | 10.736 | 0.006 | 21.337 | 21.646 | -9.358 | 7.034 |
| Hyderabad | 0.712 | 0.645 | 10.468 | 0.056 | 20.741 | 21.094 | -46.122 | -24.658 |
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

![Weekly Extra Orders](../outputs/charts/07_experiment_novelty_decay.png)
![Outcomes & City Effects](../outputs/charts/08_experiment_outcomes_forest.png)

---

## M6. CFO Memo (Summary)
See standalone 1-page printable memo: **[reports/CFO_Memo.pdf](./CFO_Memo.pdf)**. Decision: **Fix & Focus** — bring back ₹25 fee, keep Bengaluru (+₹72.6k) & Mumbai (−₹9.1k), test Hyderabad 4→2 (hurdle **86.1%** kept vs pausing both cities for **+₹63.5k**), and fix night packing refunds.

---

## M7. AI Judgment — Specific & Honest
AI helped write cleaning code, SQL queries, forecast checks, charts, the Streamlit app, and report layouts much faster. **Every number and chart was checked independently** — comparing SQL vs Python automatically, inspecting raw edge rows, comparing against a second AI run, and opening every rendered PDF page.

| What AI / First Pass Got Wrong | How I Caught & Fixed It | Why It Mattered |
| --- | --- | --- |
| Naive drop_duplicates() | Checked order_id uniqueness after fixing city names and UTC→IST. | Caught 2,569 hidden duplicates (true count: 3,702, not 1,133). |
| Filtering refunds by refund date | Checked time gap between parent orders and -R rows (always +6 hrs). | Stopped 2,946 day refunds from being counted as night (2.72% true vs 3.71% fake). |
| Store-night grid to max date of all rows (2nd AI run) | Checked row statuses on 2026-11-23: 36 refund rows, 0 delivered orders. | Avoided 16 fake store-nights (₹36,800) that pushed Night CM to −₹25.62 instead of −₹24.36. |
| My own Q12 SQL rounding | Cross-checked 14.854998% directly instead of double-rounding at 4 decimals. | Fixed +14.86% to exact +14.85%. |
| Taking 8-week test average at face value | Broke the A/B test down week by week from Week 9 to Week 16. | Found the extra orders fell from +36.6% to −0.03% — stopping a wasteful fee waiver. |
| SQLite slow views & OLS NaN crash | Timed every query and ran every model end-to-end. | Cut query time from >180s to <0.25s and fixed a pandas index mismatch. |
| CFO Memo PDF overflow & chart arrow | Opened and visually checked every rendered PDF page and PNG chart. | Pulled footer back onto Page 1 of 1 and moved label off the bar. |

**What needed human judgment:** Choosing whether to show the literal `cost_sheet.json` profit (`−₹21.52`) or deduct refunds too (`−₹24.36`), and framing the recommendation as a **Fix & Focus turnaround** instead of a simple "shut down vs keep."

---

## Bonus 1 — Do Night Users Order More During the Day?
**No clear proof in 8 weeks.** Across 5 different tests, day orders moved by roughly **zero** (cleanest randomized test: **+0.033 orders**, 95% range −0.026 to +0.091). Do not count on daytime growth to pay for night losses.

| method | estimate | ci_95_lo | ci_95_hi | p_value | interpretation |
| --- | --- | --- | --- | --- | --- |
| Naive observational (night vs non-night user, post day orders) | 0.0018 | -0.0694 | 0.0731 | 0.9602 | Confounded by user baseline activity; still flat (+0.002). |
| Observational DiD (post - pre day orders, night vs non-night) | -0.053 | -0.1141 | 0.0081 | 0.0889 | Marginally negative (slight noise/cannibalization hint, p=0.089). |
| Controlled DiD (adjusting city + signup tenure) | -0.0531 | -0.1142 | 0.008 | 0.0883 | Unchanged after controls — no day halo effect. |
| Randomized ITT (free_delivery -> post day orders) | 0.0326 | -0.026 | 0.0912 | 0.2752 | Causal test: statistically indistinguishable from 0. |
| Randomized DiD (free_delivery -> post minus pre day orders) | 0.0392 | -0.0109 | 0.0893 | 0.1252 | Most precise causal test; zero evidence of day habit lift. |
| 2SLS / Wald IV (Δ day orders per 1 incremental night order) | 0.3379 | -0.311 | 0.9918 | 0.2752 | Wide CI spans cannibalization to modest halo; inconclusive. |
![Day Halo Check](../outputs/charts/10_bonus1_day_halo.png)

---

## Bonus 2 — Next 4 Weeks of Night Orders (23 Nov – 20 Dec 2026)
Expect about **3,413 night orders per week (~488/night)** once the ₹25 fee is back. Our best model (**Holt-Winters**) had only **3.10% error** on the 2-week test.

| model | mae | rmse | mape_pct | test_period |
| --- | --- | --- | --- | --- |
| Holt-Winters (Damped+Weekly) | 15.41 | 20.25 | 3.1 | W15–W16 (14d holdout) |
| Log-Trend + DOW OLS | 16.69 | 20.32 | 3.34 | W15–W16 (14d holdout) |
| 14-Day Moving Average | 14.5 | 22.13 | 2.94 | W15–W16 (14d holdout) |
| Seasonal Naive (7d) | 19.36 | 27.33 | 3.91 | W15–W16 (14d holdout) |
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
![4-Week Forecast](../outputs/charts/11_bonus2_forecast.png)

---

## Bonus 3 — Ask the Data Chat
Live inside Tab 7 of the [Streamlit Dashboard](https://zippto-night-owl-answers-hjgkoaubdmqrzj9bpccaah.streamlit.app/). Converts plain-English questions into read-only SQLite queries (city profit, stores, riders, late orders, refunds, weekly lift, promos, day-of-week demand, and cleanup counts) with zero made-up answers.

---

## Appendix — 3 Walkthrough Answers (Plain English)

1. **A cleaning decision:** *"Why did you remove 3,702 duplicates instead of 1,133?"* — Only 1,133 rows were exact copies. The other 2,569 were the exact same order saved twice with a different city spelling (like `Mumbai` vs `Bombay`) or in UTC vs IST. Removing them only after cleaning cities and time zones prevents double-counting **₹13.7 lakh** of hidden duplicate sales (**₹19.7 lakh** across all 3,461 delivered duplicates).
2. **How you computed profit per order:** *"Walk me through −₹21.52 per night order."* — Per `cost_sheet.json`: take 22% of `(₹475.08 − ₹10.84 discount)` + `₹11.58` fee = `₹113.71` revenue. Subtract `₹58.00` rider pay and `₹7.00` packaging = `+₹48.71` before store cost. Subtract `₹70.23` fixed store cost (`16 stores × 56 nights × ₹2,300 = ₹20.61 lakh ÷ 29,343 orders`) = **`−₹21.52/order`**. (If refunds are also removed from the 22% margin, it is `−₹24.36/order` — same decision.)
3. **Could the A/B test result be wrong?** — Yes, in **four** ways we checked: (a) **Timing:** pooling all 8 weeks *is* misleading — the +14.85% lift fell to −0.03% by Week 16. (b) **Fairness:** both groups passed split checks (p = 0.34) and started balanced (`|SMD| < 0.03`). (c) **Rider crowding:** busy nights did not slow down control deliveries (`r = +0.004`). (d) **Time limit:** 8 weeks cannot rule out loyalty building over 6–12 months, which is why we keep Bengaluru and Mumbai open instead of shutting Night Owl down completely.

