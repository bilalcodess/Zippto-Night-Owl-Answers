-- =============================================================================
-- Zippto Night Owl (v1.1) - Production SQL Analysis Script (SQLite 3 dialect)
-- Author: Zippto Analytics Submission
-- Definitions (from questions.md & cost_sheet.json):
--   * Night        = orders placed 00:00:00 to 03:59:59 IST (hour IN (0,1,2,3))
--   * Day          = all other hours IST
--   * Since launch = created_at_ist >= '2026-09-28 00:00:00' (Week 9+)
--   * Cleaned data = city spellings normalized, UTC (legacy_pos) converted +5h30m
--                    to IST, deduplicated by order_id (not just full-row!),
--                    is_test = 0 excluded, delivered orders only; refunds are
--                    separate negative rows (order_id ending '-R') linked by
--                    base order_id.
--   * Net revenue  = 0.22 * (GMV - discount) + delivery_fee
--   * CM per order = Net revenue - rider_cost_per_order - 7.00 packaging
--                    - allocated night store cost (Rs 2,300/store-night across
--                    all 16 night-enabled stores x 56 nights, incl. zero-order
--                    store-nights).
-- =============================================================================

-- -----------------------------------------------------------------------------
-- 1. CLEANING VIEWS (M1)
-- -----------------------------------------------------------------------------
DROP VIEW IF EXISTS v_orders_normalized;
CREATE VIEW v_orders_normalized AS
SELECT
    rowid AS _src_rowid,
    order_id,
    customer_id,
    store_id,
    rider_id,
    city AS city_raw,
    CASE LOWER(TRIM(city))
        WHEN 'bengaluru' THEN 'Bengaluru'
        WHEN 'bangalore' THEN 'Bengaluru'
        WHEN 'blr'       THEN 'Bengaluru'
        WHEN 'mumbai'    THEN 'Mumbai'
        WHEN 'bombay'    THEN 'Mumbai'
        WHEN 'mum'       THEN 'Mumbai'
        WHEN 'gurugram'  THEN 'Gurugram'
        WHEN 'gurgaon'   THEN 'Gurugram'
        WHEN 'ggn'       THEN 'Gurugram'
        WHEN 'hyderabad' THEN 'Hyderabad'
        WHEN 'hyd'       THEN 'Hyderabad'
        ELSE TRIM(city)
    END AS city,
    created_at AS created_at_raw,
    source_system,
    CASE WHEN source_system = 'legacy_pos' THEN 1 ELSE 0 END AS is_utc,
    CASE
        WHEN source_system = 'legacy_pos'
            THEN datetime(REPLACE(REPLACE(created_at, 'T', ' '), 'Z', ''), '+5 hours', '+30 minutes')
        ELSE datetime(REPLACE(created_at, 'T', ' '))
    END AS created_at_ist,
    status,
    gmv,
    discount,
    delivery_fee,
    promo_code,
    promised_minutes,
    delivered_minutes,
    is_test
FROM orders_raw;

DROP VIEW IF EXISTS v_orders_dedup;
CREATE VIEW v_orders_dedup AS
WITH ranked AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY order_id
            ORDER BY
                CASE WHEN source_system = 'app' THEN 0 ELSE 1 END,
                CASE WHEN city_raw = city THEN 0 ELSE 1 END,
                _src_rowid
        ) AS rn
    FROM v_orders_normalized
)
SELECT * FROM ranked WHERE rn = 1;

DROP VIEW IF EXISTS v_orders_clean;
CREATE VIEW v_orders_clean AS
SELECT * FROM v_orders_dedup WHERE is_test = 0;

-- Materialize cleaned table with indexes so all downstream queries execute in <100ms
DROP TABLE IF EXISTS orders_clean;
CREATE TABLE orders_clean AS
SELECT * FROM v_orders_clean;
CREATE INDEX idx_oc_oid ON orders_clean(order_id);
CREATE INDEX idx_oc_status ON orders_clean(status);
CREATE INDEX idx_oc_cid ON orders_clean(customer_id);

DROP VIEW IF EXISTS v_refunds_linked;
CREATE VIEW v_refunds_linked AS
SELECT
    SUBSTR(order_id, 1, LENGTH(order_id) - 2) AS parent_order_id,
    SUM(-gmv) AS refund_amount,
    COUNT(*) AS refund_row_count
FROM orders_clean
WHERE status = 'REFUNDED'
GROUP BY SUBSTR(order_id, 1, LENGTH(order_id) - 2);

DROP TABLE IF EXISTS refunds_linked;
CREATE TABLE refunds_linked AS
SELECT * FROM v_refunds_linked;
CREATE INDEX idx_rl_pid ON refunds_linked(parent_order_id);

DROP VIEW IF EXISTS v_delivered_orders_def;
CREATE VIEW v_delivered_orders_def AS
SELECT
    o.order_id,
    o.customer_id,
    o.store_id,
    o.rider_id,
    o.city,
    o.created_at_ist,
    STRFTIME('%Y-%m-%d', o.created_at_ist) AS order_date,
    CAST(STRFTIME('%H', o.created_at_ist) AS INTEGER) AS hour_ist,
    CASE WHEN CAST(STRFTIME('%H', o.created_at_ist) AS INTEGER) IN (0, 1, 2, 3) THEN 1 ELSE 0 END AS is_night,
    CASE WHEN CAST(STRFTIME('%H', o.created_at_ist) AS INTEGER) IN (0, 1, 2, 3) THEN 'night' ELSE 'day' END AS day_part,
    CASE WHEN o.created_at_ist >= '2026-09-28 00:00:00' THEN 1 ELSE 0 END AS since_launch,
    CAST((JULIANDAY(STRFTIME('%Y-%m-%d', o.created_at_ist)) - JULIANDAY('2026-08-03')) / 7 AS INTEGER) + 1 AS week_num,
    o.gmv,
    o.discount,
    o.delivery_fee,
    o.promo_code,
    o.promised_minutes,
    o.delivered_minutes,
    CASE WHEN o.delivered_minutes <= o.promised_minutes THEN 1 ELSE 0 END AS is_on_time,
    COALESCE(r.refund_amount, 0.0) AS refund_amount,
    o.gmv - COALESCE(r.refund_amount, 0.0) AS net_gmv,
    rc.rider_cost_per_order,
    7.0 AS packaging_cost,
    0.22 * (o.gmv - o.discount) + o.delivery_fee AS net_revenue,
    (0.22 * (o.gmv - o.discount) + o.delivery_fee) - rc.rider_cost_per_order - 7.0 AS cm_before_store,
    s.night_enabled,
    e.experiment_group
FROM orders_clean o
LEFT JOIN refunds_linked r ON o.order_id = r.parent_order_id
LEFT JOIN cost_rider_by_hour rc ON CAST(STRFTIME('%H', o.created_at_ist) AS INTEGER) = rc.hour
LEFT JOIN stores s ON o.store_id = s.store_id
LEFT JOIN experiment_assignment e ON o.customer_id = e.customer_id
WHERE o.status = 'DELIVERED';

DROP TABLE IF EXISTS v_delivered_orders;
CREATE TABLE v_delivered_orders AS
SELECT * FROM v_delivered_orders_def;
CREATE INDEX idx_do_sl_night ON v_delivered_orders(since_launch, is_night);
CREATE INDEX idx_do_cid ON v_delivered_orders(customer_id);
CREATE INDEX idx_do_city ON v_delivered_orders(city);
CREATE INDEX idx_do_store_date ON v_delivered_orders(store_id, order_date);

-- Calendar table for all 56 post-launch dates (ensures zero-order store-nights are included)
DROP VIEW IF EXISTS v_store_nights_since_launch_def;
DROP VIEW IF EXISTS v_store_nights_since_launch;
DROP TABLE IF EXISTS v_store_nights_since_launch;
CREATE VIEW v_store_nights_since_launch_def AS
WITH RECURSIVE dates(d) AS (
    SELECT DATE('2026-09-28')
    UNION ALL
    SELECT DATE(d, '+1 day') FROM dates WHERE d < DATE('2026-11-22')
)
SELECT
    s.store_id,
    s.city,
    d.d AS night_date,
    2300.0 AS store_night_cost,
    COALESCE(n.order_count, 0) AS order_count
FROM stores s
CROSS JOIN dates d
LEFT JOIN (
    SELECT store_id, order_date, COUNT(*) AS order_count
    FROM v_delivered_orders
    WHERE since_launch = 1 AND is_night = 1
    GROUP BY store_id, order_date
) n ON s.store_id = n.store_id AND d.d = n.order_date
WHERE s.night_enabled = 1;

CREATE TABLE v_store_nights_since_launch AS
SELECT * FROM v_store_nights_since_launch_def;
CREATE INDEX idx_sn_city ON v_store_nights_since_launch(city);

-- -----------------------------------------------------------------------------
-- 2. THE 12 BUSINESS QUESTIONS (M3)
-- -----------------------------------------------------------------------------

-- Q1: How many delivered orders are there after cleaning (all 16 weeks)?
-- [QUERY_Q1]
SELECT COUNT(*) AS delivered_orders
FROM v_delivered_orders;

-- Q2: Net GMV (GMV minus refunds) by city since launch, ranked.
-- [QUERY_Q2]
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

-- Q3: Share of orders since launch that are night orders (%).
-- [QUERY_Q3]
SELECT
    SUM(is_night) AS night_orders,
    COUNT(*) AS total_orders,
    ROUND(100.0 * SUM(is_night) / COUNT(*), 4) AS night_share_pct
FROM v_delivered_orders
WHERE since_launch = 1;

-- Q4: Average order value (GMV) of night and day orders since launch.
-- [QUERY_Q4]
SELECT
    day_part,
    COUNT(*) AS orders,
    ROUND(AVG(gmv), 2) AS aov_gmv
FROM v_delivered_orders
WHERE since_launch = 1
GROUP BY day_part
ORDER BY day_part DESC;

-- Q5: On-time % (delivered within promised minutes) for night and day since launch.
-- [QUERY_Q5]
SELECT
    day_part,
    SUM(is_on_time) AS on_time_orders,
    COUNT(*) AS total_orders,
    ROUND(100.0 * SUM(is_on_time) / COUNT(*), 4) AS on_time_pct
FROM v_delivered_orders
WHERE since_launch = 1
GROUP BY day_part
ORDER BY day_part DESC;

-- Q6: Contribution margin per order for night and day orders since launch
--     (including ALL night-enabled store-nights, even with 0 orders).
-- [QUERY_Q6]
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

-- Q7: Which city has the most negative contribution margin per night order?
-- [QUERY_Q7]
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

-- Q8: Night repeat rate: of customers with >=1 night order since launch, % with >=2.
-- [QUERY_Q8]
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

-- Q9: Refund rate (refunded GMV as % of GMV) for night and day since launch.
-- [QUERY_Q9]
SELECT
    day_part,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_amount), 2) AS refunded_gmv,
    ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 4) AS refund_rate_pct
FROM v_delivered_orders
WHERE since_launch = 1
GROUP BY day_part
ORDER BY day_part DESC;

-- Q10: How many duplicate order rows did you remove?
-- [QUERY_Q10]
SELECT
    COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_order_rows_removed
FROM orders_raw;

-- Q11: How many raw rows have timestamps stamped in UTC?
-- [QUERY_Q11]
SELECT
    SUM(CASE WHEN source_system = 'legacy_pos' THEN 1 ELSE 0 END) AS raw_utc_rows
FROM orders_raw;

-- Q12: Experiment - night orders per assigned user in free_delivery vs control since launch, and % lift.
-- [QUERY_Q12]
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
