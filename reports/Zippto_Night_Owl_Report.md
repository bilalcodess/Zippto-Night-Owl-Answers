# Zippto Night Owl (v1.1) — Complete Analysis Report

**Quick Links:** [Live Dashboard](https://zippto-night-owl-answers-hjgkoaubdmqrzj9bpccaah.streamlit.app/) · [Public Report PDF](https://drive.google.com/file/d/1QL4pWAAtWtwcM4zg5nLbpk8ivy5Hfyy-/view?usp=sharing) · [GitHub Repo](https://github.com/bilalcodess/Zippto-Night-Owl-Answers) · [1-Page CFO Memo](./CFO_Memo.pdf)

## Executive Summary

**About this data:** The dataset covers **16 weeks (3 Aug – 22 Nov 2026)** across **4 cities** (Bengaluru, Mumbai, Gurugram, Hyderabad), **28 dark stores** (16 open at night), **240 riders**, and **42,000 customers**. In Weeks 1–8, Zippto delivered only during the day (6 AM–midnight). On **28 Sep 2026 (Week 9)**, Zippto started midnight–4 AM delivery and randomly split all 42,000 customers in half: **21,098 got ₹0 night delivery** and **20,902 paid ₹25**.

Zippto added midnight-to-4 AM delivery across 4 cities 8 weeks ago and gave free delivery to half of its users. **Right now, night orders lose ₹21.52 each** (total loss: **₹6.32 lakh** in 8 weeks), while day orders make **₹97.17**.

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
- **Note:** Exact lift: +14.854998% (rounds to +14.85%; Welch p=1.66e-10). CRITICAL: decays from +36.57% in W9 to -0.03% in W16 (short-lived launch spike).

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

## M5. Interactive Dashboard
The live Streamlit dashboard (`app/dashboard.py`) is publicly accessible with no login: **https://zippto-night-owl-answers-hjgkoaubdmqrzj9bpccaah.streamlit.app/**

- **Metrics covered:** Orders, Net GMV, Avg. Basket (AOV), Contribution Margin per Order, Repeat Rate %, and On-Time % (plus Refund %).
- **Required filters:** Period (Since Launch W9–16 or All 16 Weeks), Week Range slider, City (Bengaluru, Mumbai, Gurugram, Hyderabad), Time of Day (`00-03 Night`, `06-11 Morning`, `12-16 Afternoon`, `17-21 Evening`, `22-23 Late Eve`), and Experiment Group (`free_delivery` vs `control`), plus a Profit Formula toggle (standard `cost_sheet.json` vs deducting refunds).
- **Drill-downs & interactive tools:** City → Store → Hour / Day-Night drill-down table, live 8-week Turnaround Simulator (test night fee, store count, and retention %), live SQL re-run for all 12 questions, and the built-in Ask the Data chat.

---

## M6. CFO Decision Memo
**To:** CFO  |  **From:** Data Analytics  |  **Date:** 22 Dec 2026  |  **Data:** 28 Sep – 22 Nov 2026 (29,343 night orders, 42,000 users)

### Decision: Fix and Focus (Do Not Shut Down — Stop Free Delivery)
1. **Stop free night delivery now** and bring back the **₹25 fee** for everyone (saves **₹3.94 lakh** every 8 weeks).
2. **Keep Bengaluru and Mumbai open (4 night stores each) at ₹25.** Bengaluru makes **+₹72.6k** and Mumbai is almost break-even (**−₹9.1k**).
3. **Test cutting Gurugram and Hyderabad from 4 night stores to 2.** Pilot Hyderabad first; pause both cities if orders kept drop below **86.1%** (overall break-even: **75.5%**).
4. **Fix night packing quality** to bring refunds from **4.62%** toward the day rate of **2.99%**.

### Three Key Findings
1. **Fixed store costs and free delivery cause the loss — not Bengaluru.** Keeping 16 stores open at night costs **₹20.6 lakh** in 8 weeks (**₹2,300/store-night**). With ₹25 back, a store needs **37.1 orders/night** to break even (vs **61.7** at ₹0). Bengaluru gets **42.4/night (+₹72.6k)** and Mumbai **36.5/night (−₹9.1k)**. Gurugram (**21.4/night, −₹222.5k**) and Hyderabad (**21.6/night, −₹209.3k**) drive all remaining losses.
2. **Free delivery stopped working after Week 9.** Both groups started equal (50.2% vs 49.8%). The 8-week average showed **+14.85%** more night orders, but week by week it fell from **+36.6%** (Week 9) to **−0.03%** (Week 16). It did not bring in more new night buyers overall (**21.5% vs 21.2%**), and total profit fell **₹14.16 per customer**.
3. **No day-order lift, and too many night refunds.** Customers paying ₹25 still reorder **83.3%** of the time, so free delivery is not needed for repeat orders. Night users did not clearly order more during the day (**+0.033 orders** in 8 weeks, too small to count). Night orders are refunded **1.5× more** even when on time (**4.68% vs 4.40%** late) — a packing issue, not slow riders.

### 8-Week & Yearly Options (At ₹25 Fee)
| Option | Stores | 8-Wk Orders | 8-Wk Profit | Per Year |
| --- | --- | --- | --- | --- |
| Today (50% free, 16 stores) | 16 | 29,343 | −₹631,513 | −₹4,116,114 |
| Bring back ₹25 fee (16 stores) | 16 | 27,305 | −₹368,266 | −₹2,400,302 |
| GUR/HYD 4→2 (85% orders kept) | 12 | 25,861 | +₹57,140 | +₹372,430 |
| Target: GUR/HYD 4→2 (100% kept) | 12 | 27,305 | +₹146,934 | +₹957,698 |
| Fallback: Pause GUR/HYD (8 stores) | 8 | 17,678 | +₹63,505 | +₹413,913 |

### Key Risks & 90-Day Plan
- **Losing customers after closing stores:** Cutting GUR/HYD 4→2 beats pausing both cities (**+₹63.5k**) only if **86.1%+** of orders stay. Pilot Hyderabad 4 weeks first; keep on-time delivery above **78%**.
- **Long-term habit past 8 weeks:** Keep Bengaluru and Mumbai open and watch 90–180 day repeat orders before bigger cuts.
- **Untested fees above ₹25:** Only ₹0 and ₹25 were tested. Test ₹30 in 2 Bengaluru stores first.
- **Days 1–30:** Reinstate ₹25 fee; start night packing audit; prepare Hyderabad 2-hub pilot. **Days 31–60:** Run Hyderabad 4→2 pilot; test ₹30 in 2 BLR stores. **Days 61–90:** Cut Gurugram 4→2 if HYD passes (else pause both); review Mumbai 4→3 and NIGHT15 coupon.

---

## M7. AI Judgment — Specific & Honest

### 1. Where AI Helped
- **Data cleaning & SQL:** Built the repeatable Python cleaning pipeline, materialized indexed SQLite views/tables, and wrote all 12 SQL verification queries.
- **Statistics & modeling:** Implemented 2,000-draw stratified bootstrap confidence intervals, CUPED variance reduction, clustered panel regression for weekly decay, and the 4-model 14-day holdout forecast backtest.
- **Delivery:** Generated all 11 charts, built the 7-tab Streamlit dashboard (including the Ask the Data SQL engine), and rendered the styled HTML-to-PDF report.

### 2. How Every Result Was Verified
- **SQL vs Python cross-check:** Automated `assert` statements compare every single one of the 12 SQLite queries against independent pandas calculations (0 errors).
- **Independent raw-CSV recount:** Re-ran all 12 answers from raw `orders.csv` without using any cached database or parquet file — matched to 4 decimal places.
- **Data invariants:** Checked `source_system == 'legacy_pos'` matches ISO-`Z` timestamps (**0 mismatches**), all **3,702 duplicate pairs** have multiplicity 2 with identical normalized business fields, all cleaned cities match `stores.csv` and `riders.csv` (**0 mismatches**), and all **10,005 refund rows** are stamped exactly **+21,600 seconds (+6 hours)** after their parent order.
- **Visual & interactive checks:** Visually inspected rendered PDF pages and PNG charts, stress-tested Streamlit widgets with `AppTest`, and executed all 13 Ask the Data queries live.

### 3. Seven Specific Errors Caught
| What AI / First Pass Got Wrong | How I Caught & Fixed It | Why It Mattered |
| --- | --- | --- |
| Naive drop_duplicates() | Checked order_id uniqueness after fixing city names and UTC→IST. | Caught 2,569 hidden duplicates (true count: 3,702, not 1,133). |
| Filtering refunds by refund date | Checked time gap between parent orders and -R rows (always +6 hrs). | Stopped 2,946 day refunds from being counted as night (2.72% true vs 3.71% fake). |
| Store-night grid to max date of all rows (2nd AI run) | Checked row statuses on 2026-11-23: 36 refund rows, 0 delivered orders. | Avoided 16 fake store-nights (₹36,800) that pushed Night CM to −₹25.62 instead of −₹24.36. |
| My own Q12 SQL rounding | Cross-checked 14.854998% directly instead of double-rounding at 4 decimals. | Fixed +14.86% to exact +14.85%. |
| Taking 8-week test average at face value | Broke the A/B test down week by week from Week 9 to Week 16. | Found the extra orders fell from +36.6% to −0.03% — stopping a wasteful fee waiver. |
| SQLite slow views & OLS NaN crash | Timed every query and ran every model end-to-end. | Cut query time from >180s to <0.25s and fixed a pandas index mismatch. |
| CFO Memo PDF overflow & chart arrow | Opened and visually checked every rendered PDF page and PNG chart. | Pulled footer back onto Page 1 of 1 and moved label off the bar. |

### 4. What Needed Human Judgment
- Choosing to report the literal `cost_sheet.json` margin (**−₹21.52**) while keeping ex-refund (**−₹24.36**) as a clearly labeled sensitivity rather than blending them silently.
- Framing the decision as **Fix & Focus** (keep Tier-1, stop free delivery, pilot Tier-2 hubs) rather than a binary shut-down vs keep call.
- Removing misleading UI signals (green `↑` arrows on refund labels, Day+Night mixed totals without explanation) and keeping prose simple and direct for non-technical readers.
- Explicitly stating what **8 weeks of data cannot prove** (loyalty past one quarter and price elasticity above ₹25).

---

## Bonus 1 — Do Night Users Order More During the Day?
Growth argued that midnight delivery builds a habit that lifts **daytime** orders too. A simple comparison can mislead if heavy shoppers order at both times, so we tested this with **6 progressively stricter methods**:
1. **Simple comparison** (night buyers vs non-night buyers after launch) → `+0.002` day orders (`p = 0.960`, completely flat).
2. **Before-vs-after change (DiD)** comparing how each group's day orders changed from Weeks 1–8 to Weeks 9–16 → `−0.053` (`p = 0.089`, slightly negative).
3. **Adjusted DiD** (controlling for city and account age) → `−0.053` (`p = 0.088`, unchanged).
4. **Random A/B test (ITT)** measuring whether users given free night delivery placed more day orders → `+0.033` orders (`95% CI: −0.026 to +0.091`, `p = 0.275`, not significant).
5. **Random A/B before-vs-after (most precise)** → `+0.039` orders (`p = 0.125`; CUPED cuts noise by `40.1%` and still gives `p = 0.112`).
6. **2SLS / Wald IV ratio** (change in day orders per 1 extra night order) → `+0.338` (`95% CI: −0.311 to +0.992`, wide and inconclusive; note exclusion caveat if free night delivery substitutes for day orders).

**Conclusion:** There is **no reliable proof** in 8 weeks that night delivery increases daytime orders. Do not use expected daytime growth to justify night losses.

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

## Bonus 2 — 4-Week Night Demand Forecast (23 Nov – 20 Dec 2026)
After the launch excitement in Weeks 9–10 settled down, night demand stayed very steady across all 7 days of the week (no big weekend spike — Mondays through Sundays all average 510–539 orders/night during the test). To avoid picking a model blindly, we **held back the last 2 weeks (Weeks 15–16)** as a real test window and compared **4 forecasting models**:
- **Holt-Winters (damped trend + weekly pattern)** won with the lowest error (**RMSE = 20.25 orders/day, MAPE = 3.10%**).
- Because the experiment is ending, we show **two 4-week forecasts**: **14,157 orders** (~3,539/week) if nothing changes, and **13,653 orders** (**~3,413/week, ~488/night**) once all users pay ₹25.
- **Operational takeaway:** At **488 orders/night**, keeping 4 stores per city leaves Gurugram (`21/night`) and Hyderabad (`22/night`) far below the **37.1 break-even line**, while **2 hub stores per city** lifts all 4 cities safely above break-even (Bengaluru `85`, Mumbai `73`, Gurugram `43`, Hyderabad `43` orders/store-night).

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
| 19 | Bengaluru | 1193.4 | 1188.3 | 42.4 | 84.9 |
| 19 | Mumbai | 1104.8 | 1021.5 | 36.5 | 73.0 |
| 19 | Gurugram | 637.8 | 599.0 | 21.4 | 42.8 |
| 19 | Hyderabad | 601.4 | 604.3 | 21.6 | 43.2 |
| 20 | Bengaluru | 1192.9 | 1188.3 | 42.4 | 84.9 |
| 20 | Mumbai | 1104.4 | 1021.5 | 36.5 | 73.0 |
| 20 | Gurugram | 637.5 | 599.0 | 21.4 | 42.8 |
| 20 | Hyderabad | 601.2 | 604.3 | 21.6 | 43.2 |
![4-Week Forecast](../outputs/charts/11_bonus2_forecast.png)

---

## Bonus 3 — "Ask the Data" Natural-Language SQL Chat
To let anyone ask follow-up questions **without risking AI hallucinations or made-up numbers**, we built a deterministic natural-language-to-SQL engine (`src/ask_data.py`). Every question follows a 4-step pipeline:
1. **Detect intent & city** (keywords + city aliases like `Bangalore` → `Bengaluru`).
2. **Select a parameterized read-only SQLite query** (never lets user text mutate the DB).
3. **Run directly on the cleaned 316,981-row SQLite database** (`outputs/zippto.db`).
4. **Return the exact SQL, live table, and chart** (transparent and auditable).

### Supported Question Categories (12 Intents)
| Question Type | Trigger Words | What Query Returns |
| --- | --- | --- |
| Data cleanup counts | duplicates, utc, test, clean, raw | Returns raw rows, duplicates removed, UTC rows, test orders, refunds, and final delivered count. |
| City profit & GMV | city, gmv, worst, lose, Bengaluru/Mumbai/Gurugram/Hyderabad | Ranks cities by sales, night profit before/after store cost, and on-time %. |
| Store economics | store, store_id | Breaks down all 16 night-enabled stores (orders/night, fixed cost/order, 8-week profit). |
| Night vs Day summary | night vs day, compare, overview | Orders, share %, sales, basket size, on-time %, refunds, revenue, and profit per order. |
| Weekly free-delivery lift | week + lift/free/control/novelty | Week 9 to 16 orders and % lift comparing ₹0 fee vs ₹25 fee. |
| A/B test totals | experiment, free delivery, control, A/B | 8-week buyers, conversion %, orders/user, fee, and profit before store cost. |
| Hourly breakdown | hour, midnight, 1 am, 2 am, 3 am | Hour-by-hour orders, basket size, rider pay, on-time %, refunds, and profit. |
| Promo codes | promo, NIGHT15, SAVE15, discount | Compares orders, discount, fee, refund %, and profit across promo codes. |
| Repeat rates | repeat, habit, loyalty, frequency | Night buyers, 2+ repeat buyers, repeat %, and average orders per buyer by city and group. |
| Refunds (on-time vs late) | refund, return, missing | Splits night and day refunds by on-time vs late deliveries. |
| Late deliveries / SLA | late, delay, on-time, minute | Average promised vs actual minutes, on-time %, and late order count by city. |
| Top riders & weekday demand | rider / day of week / weekend | Top 10 riders by orders/speed/refunds, or night demand across Monday–Sunday. |

### Four Live Executed Examples
### Example 1: "Who are the top 10 riders by night orders?"
Top 10 riders by night orders since launch:

```sql
SELECT
    d.rider_id,
    d.city,
    COUNT(*) AS orders,
    ROUND(AVG(d.delivered_minutes), 1) AS avg_delivery_mins,
    ROUND(100.0 * AVG(d.is_on_time), 2) AS on_time_pct,
    ROUND(100.0 * SUM(CASE WHEN d.refund_amount > 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS refund_order_pct
FROM v_delivered_orders d
WHERE d.since_launch = 1 AND d.is_night = 1
GROUP BY d.rider_id, d.city
ORDER BY orders DESC
LIMIT 10;
```

| rider_id | city | orders | avg_delivery_mins | on_time_pct | refund_order_pct |
| --- | --- | --- | --- | --- | --- |
| RBEN028 | Bengaluru | 203 | 12.4 | 84.24 | 4.93 |
| RBEN003 | Bengaluru | 194 | 12.6 | 75.26 | 3.61 |
| RBEN054 | Bengaluru | 194 | 13.0 | 74.23 | 6.19 |
| RBEN037 | Bengaluru | 192 | 12.6 | 78.65 | 2.6 |
| RBEN049 | Bengaluru | 189 | 12.6 | 79.89 | 2.65 |
| RBEN035 | Bengaluru | 188 | 12.7 | 79.26 | 3.72 |
| RBEN017 | Bengaluru | 184 | 12.3 | 79.89 | 9.24 |
| RBEN040 | Bengaluru | 184 | 12.7 | 75.0 | 2.17 |
| RBEN023 | Bengaluru | 182 | 12.5 | 82.97 | 3.3 |
| RBEN056 | Bengaluru | 182 | 12.4 | 82.42 | 3.85 |

### Example 2: "Why are night refunds higher? Compare on-time vs late refunds"
Refund rates for on-time vs late orders (night refunds stay high even when delivered on time):

```sql
SELECT
    d.day_part,
    CASE WHEN d.is_on_time = 1 THEN 'On-time' ELSE 'Late' END AS delivery_status,
    COUNT(*) AS orders,
    SUM(CASE WHEN d.refund_amount > 0 THEN 1 ELSE 0 END) AS refunded_orders,
    ROUND(100.0 * SUM(CASE WHEN d.refund_amount > 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS refund_order_pct,
    ROUND(100.0 * SUM(d.refund_amount) / SUM(d.gmv), 2) AS refund_gmv_pct
FROM v_delivered_orders d
WHERE d.since_launch = 1
GROUP BY d.day_part, d.is_on_time
ORDER BY d.day_part DESC, d.is_on_time DESC;
```

| day_part | delivery_status | orders | refunded_orders | refund_order_pct | refund_gmv_pct |
| --- | --- | --- | --- | --- | --- |
| night | On-time | 23566 | 1103 | 4.68 | 2.71 |
| night | Late | 5777 | 254 | 4.4 | 2.74 |
| day | On-time | 96136 | 2913 | 3.03 | 1.82 |
| day | Late | 48247 | 1407 | 2.92 | 1.79 |

### Example 3: "Show night orders by day of the week"
Night orders by day of the week (demand is steady across all 7 days):

```sql
SELECT
    CASE CAST(STRFTIME('%w', d.order_date) AS INTEGER)
        WHEN 0 THEN '7 - Sunday'
        WHEN 1 THEN '1 - Monday'
        WHEN 2 THEN '2 - Tuesday'
        WHEN 3 THEN '3 - Wednesday'
        WHEN 4 THEN '4 - Thursday'
        WHEN 5 THEN '5 - Friday'
        WHEN 6 THEN '6 - Saturday'
    END AS day_of_week,
    COUNT(*) AS night_orders,
    ROUND(COUNT(*) / 8.0, 1) AS avg_per_night,
    ROUND(AVG(d.gmv), 2) AS aov_gmv,
    ROUND(100.0 * AVG(d.is_on_time), 2) AS on_time_pct
FROM v_delivered_orders d
WHERE d.since_launch = 1 AND d.is_night = 1
GROUP BY day_of_week
ORDER BY day_of_week;
```

| day_of_week | night_orders | avg_per_night | aov_gmv | on_time_pct |
| --- | --- | --- | --- | --- |
| 1 - Monday | 4134 | 516.8 | 477.01 | 80.36 |
| 2 - Tuesday | 4240 | 530.0 | 468.57 | 80.61 |
| 3 - Wednesday | 4308 | 538.5 | 475.29 | 78.92 |
| 4 - Thursday | 4076 | 509.5 | 474.58 | 80.67 |
| 5 - Friday | 4210 | 526.3 | 477.94 | 81.26 |
| 6 - Saturday | 4166 | 520.8 | 473.56 | 80.84 |
| 7 - Sunday | 4209 | 526.1 | 478.62 | 79.57 |

### Example 4: "Show night profit by city"
City sales and night profit since launch:

```sql
WITH city_store AS (
    SELECT city, SUM(store_night_cost) AS store_cost
    FROM v_store_nights_since_launch
    GROUP BY city
)
SELECT
    d.city,
    COUNT(*) AS total_orders,
    SUM(d.is_night) AS night_orders,
    ROUND(SUM(d.net_gmv), 2) AS total_net_gmv,
    ROUND(SUM(CASE WHEN d.is_night = 1 THEN d.cm_before_store ELSE 0 END) / NULLIF(SUM(d.is_night), 0), 2) AS night_profit_pre_store,
    ROUND(cs.store_cost / NULLIF(SUM(d.is_night), 0), 2) AS night_store_cost_per_ord,
    ROUND((SUM(CASE WHEN d.is_night = 1 THEN d.cm_before_store ELSE 0 END) - cs.store_cost) / NULLIF(SUM(d.is_night), 0), 2) AS night_cm_per_order,
    ROUND(SUM(CASE WHEN d.is_night = 1 THEN d.cm_before_store ELSE 0 END) - cs.store_cost, 2) AS total_night_cm,
    ROUND(100.0 * AVG(CASE WHEN d.is_night = 1 THEN d.is_on_time END), 2) AS night_on_time_pct
FROM v_delivered_orders d
JOIN city_store cs ON d.city = cs.city
WHERE d.since_launch = 1
GROUP BY d.city, cs.store_cost
ORDER BY total_net_gmv DESC;
```

| city | total_orders | night_orders | total_net_gmv | night_profit_pre_store | night_store_cost_per_ord | night_cm_per_order | total_night_cm | night_on_time_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Bengaluru | 58749 | 10070 | 32123771.74 | 49.39 | 51.16 | -1.77 | -17815.72 | 80.26 |
| Mumbai | 53326 | 8973 | 29164027.49 | 48.01 | 57.42 | -9.41 | -84421.58 | 80.73 |
| Gurugram | 31009 | 5239 | 17017372.66 | 47.68 | 98.34 | -50.65 | -265379.95 | 79.92 |
| Hyderabad | 30642 | 5061 | 16815852.52 | 49.65 | 101.8 | -52.14 | -263896.17 | 80.08 |

