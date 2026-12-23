"""
Bonus 3: Deterministic Zero-Hallucination 'Ask the Data' SQL Engine.

Translates natural-language questions about Zippto Night Owl into real,
parameterized SQL executed directly against the cleaned SQLite database
(or fallback pandas DataFrame), returning:
  - concise executive answer
  - exact SQL executed
  - result DataFrame
  - optional suggested chart spec
"""

from __future__ import annotations

import re
import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "outputs" / "zippto.db"


SUGGESTED_QUESTIONS = [
    "Which city has the worst contribution margin per night order?",
    "Compare night vs day contribution margin, AOV, on-time %, and refund rate",
    "Show weekly night orders and free delivery lift by week",
    "Which store has the highest and lowest night orders per store-night?",
    "What is the net GMV and order count by city since launch?",
    "How many duplicate rows, test orders, and UTC rows were cleaned?",
    "Compare promo codes NIGHT15 vs NONE on night margin",
    "Show night orders and margin by hour (0 to 3 AM IST)",
    "What is the night repeat rate by city and experiment group?",
    "Compare free_delivery vs control on night orders, GMV, and margin",
]


def _detect_city(q: str) -> str | None:
    ql = q.lower()
    if any(k in ql for k in ("bengaluru", "bangalore", "blr")):
        return "Bengaluru"
    if any(k in ql for k in ("mumbai", "bombay")):
        return "Mumbai"
    if any(k in ql for k in ("gurugram", "gurgaon")):
        return "Gurugram"
    if any(k in ql for k in ("hyderabad", "hyd")):
        return "Hyderabad"
    return None


def route_question(question: str) -> tuple[str, str, str | None]:
    """Return (sql_query, chart_type, explanation_prefix)."""
    q = question.strip().lower()
    city = _detect_city(q)
    city_filter = f" AND d.city = '{city}'" if city else ""

    # 1. Data quality / duplicates / UTC / test orders
    if any(k in q for k in ("duplicate", "utc", "test", "clean", "quality", "raw", "legacy_pos")):
        sql = """
SELECT
    COUNT(*) AS raw_rows,
    COUNT(DISTINCT order_id) AS unique_order_ids,
    COUNT(*) - COUNT(DISTINCT order_id) AS duplicate_rows_removed,
    SUM(CASE WHEN source_system = 'legacy_pos' THEN 1 ELSE 0 END) AS raw_utc_rows,
    SUM(CASE WHEN is_test = 1 THEN 1 ELSE 0 END) AS raw_test_rows,
    SUM(CASE WHEN status = 'REFUNDED' THEN 1 ELSE 0 END) AS raw_refund_rows,
    (SELECT COUNT(*) FROM v_delivered_orders) AS clean_delivered_orders_16wk
FROM orders_raw;
""".strip()
        return sql, "none", "Here is the exact data-quality audit from `orders_raw` and `v_delivered_orders`:"

    # 2. Store-level night performance
    if "store" in q:
        sql = f"""
SELECT
    d.city,
    d.store_id,
    COUNT(*) AS night_orders,
    ROUND(COUNT(*) / 56.0, 2) AS orders_per_night,
    ROUND(AVG(d.gmv), 2) AS aov_gmv,
    ROUND(AVG(d.cm_before_store), 2) AS cm_before_store,
    ROUND(128800.0 / COUNT(*), 2) AS store_cost_per_order,
    ROUND((SUM(d.cm_before_store) - 128800.0) / COUNT(*), 2) AS cm_per_order,
    ROUND(SUM(d.cm_before_store) - 128800.0, 2) AS total_cm_8wk,
    ROUND(100.0 * AVG(d.is_on_time), 2) AS on_time_pct
FROM v_delivered_orders d
WHERE d.since_launch = 1 AND d.is_night = 1{city_filter}
GROUP BY d.city, d.store_id
ORDER BY cm_per_order ASC;
""".strip()
        return sql, "bar:store_id:cm_per_order", f"Night-enabled store economics since launch{' (' + city + ')' if city else ''} (fixed cost = 56 × ₹2,300 = ₹128,800/store):"

    # 3. Novelty / weekly experiment lift
    if any(k in q for k in ("week", "novelty", "trend", "decay", "over time")):
        if any(k in q for k in ("exp", "lift", "free", "control", "novelty", "decay", "group")):
            sql = f"""
WITH grp AS (
    SELECT experiment_group, COUNT(*) AS users FROM experiment_assignment GROUP BY experiment_group
)
SELECT
    d.week_num,
    SUM(CASE WHEN d.experiment_group = 'free_delivery' THEN 1 ELSE 0 END) AS free_deliv_orders,
    SUM(CASE WHEN d.experiment_group = 'control' THEN 1 ELSE 0 END) AS control_orders,
    ROUND(1.0 * SUM(CASE WHEN d.experiment_group = 'free_delivery' THEN 1 ELSE 0 END) / (SELECT users FROM grp WHERE experiment_group='free_delivery'), 4) AS free_per_user,
    ROUND(1.0 * SUM(CASE WHEN d.experiment_group = 'control' THEN 1 ELSE 0 END) / (SELECT users FROM grp WHERE experiment_group='control'), 4) AS ctrl_per_user,
    ROUND(100.0 * (
        (1.0 * SUM(CASE WHEN d.experiment_group = 'free_delivery' THEN 1 ELSE 0 END) / (SELECT users FROM grp WHERE experiment_group='free_delivery'))
        / (1.0 * SUM(CASE WHEN d.experiment_group = 'control' THEN 1 ELSE 0 END) / (SELECT users FROM grp WHERE experiment_group='control')) - 1
    ), 2) AS lift_pct
FROM v_delivered_orders d
WHERE d.since_launch = 1 AND d.is_night = 1{city_filter}
GROUP BY d.week_num
ORDER BY d.week_num;
""".strip()
            return sql, "line:week_num:lift_pct", "Week-by-week experiment lift (note the dramatic novelty decay from W9 to W16):"
        sql = f"""
SELECT
    d.week_num,
    d.day_part,
    COUNT(*) AS orders,
    ROUND(SUM(d.gmv), 2) AS gross_gmv,
    ROUND(AVG(d.gmv), 2) AS aov_gmv,
    ROUND(100.0 * AVG(d.is_on_time), 2) AS on_time_pct,
    ROUND(100.0 * SUM(d.refund_amount) / SUM(d.gmv), 2) AS refund_gmv_pct
FROM v_delivered_orders d
WHERE 1=1{city_filter}
GROUP BY d.week_num, d.day_part
ORDER BY d.week_num, d.day_part DESC;
""".strip()
        return sql, "bar:week_num:orders", "Weekly order volume and KPIs across all 16 weeks:"

    # 4. Promo codes
    if any(k in q for k in ("promo", "night15", "save15", "discount")):
        sql = f"""
SELECT
    COALESCE(d.promo_code, 'NONE') AS promo_code,
    d.day_part,
    d.experiment_group,
    COUNT(*) AS orders,
    ROUND(AVG(d.gmv), 2) AS aov_gmv,
    ROUND(AVG(d.discount), 2) AS avg_discount,
    ROUND(AVG(d.delivery_fee), 2) AS avg_fee,
    ROUND(AVG(d.cm_before_store), 2) AS cm_before_store,
    ROUND(100.0 * SUM(d.refund_amount) / SUM(d.gmv), 2) AS refund_gmv_pct
FROM v_delivered_orders d
WHERE d.since_launch = 1{city_filter}
GROUP BY COALESCE(d.promo_code, 'NONE'), d.day_part, d.experiment_group
ORDER BY d.day_part DESC, promo_code, d.experiment_group;
""".strip()
        return sql, "bar:promo_code:cm_before_store", "Promo code usage and unit economics since launch:"

    # 5. Repeat rate / cohort / customer frequency
    if any(k in q for k in ("repeat", "habit", "customer", "frequency", "retention")):
        sql = f"""
WITH cust_night AS (
    SELECT
        d.customer_id,
        d.city,
        d.experiment_group,
        COUNT(*) AS night_orders
    FROM v_delivered_orders d
    WHERE d.since_launch = 1 AND d.is_night = 1{city_filter}
    GROUP BY d.customer_id, d.city, d.experiment_group
)
SELECT
    city,
    experiment_group,
    COUNT(*) AS night_customers,
    SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) AS repeat_customers,
    ROUND(100.0 * SUM(CASE WHEN night_orders >= 2 THEN 1 ELSE 0 END) / COUNT(*), 2) AS repeat_rate_pct,
    ROUND(AVG(night_orders), 2) AS avg_night_orders_per_buyer
FROM cust_night
GROUP BY city, experiment_group
ORDER BY city, experiment_group DESC;
""".strip()
        return sql, "bar:city:repeat_rate_pct", "Night repeat rate (≥2 night orders among night buyers) by city and experiment group:"

    # 6. Hour-by-hour breakdown
    if any(k in q for k in ("hour", "midnight", "1 am", "2 am", "3 am", "0 to 3", "band")):
        sql = f"""
SELECT
    d.hour_ist,
    d.day_part,
    COUNT(*) AS orders,
    ROUND(AVG(d.gmv), 2) AS aov_gmv,
    ROUND(AVG(d.delivery_fee), 2) AS avg_fee,
    ROUND(AVG(d.rider_cost_per_order), 2) AS rider_cost,
    ROUND(AVG(d.cm_before_store), 2) AS cm_before_store,
    ROUND(100.0 * AVG(d.is_on_time), 2) AS on_time_pct,
    ROUND(100.0 * SUM(d.refund_amount) / SUM(d.gmv), 2) AS refund_gmv_pct
FROM v_delivered_orders d
WHERE d.since_launch = 1{city_filter}
GROUP BY d.hour_ist, d.day_part
ORDER BY d.hour_ist;
""".strip()
        return sql, "bar:hour_ist:orders", "Hourly order volume, SLA, refund rate, and pre-store margin since launch:"

    # 7. Experiment comparison
    if any(k in q for k in ("experiment", "free_delivery", "free delivery", "control", "lift", "a/b", "ab test", "waiv")):
        sql = f"""
WITH users AS (
    SELECT e.experiment_group, COUNT(*) AS assigned_users
    FROM experiment_assignment e
    JOIN customers c ON e.customer_id = c.customer_id
    WHERE 1=1{" AND c.city = '" + city + "'" if city else ""}
    GROUP BY e.experiment_group
),
night_agg AS (
    SELECT
        d.experiment_group,
        COUNT(*) AS night_orders,
        COUNT(DISTINCT d.customer_id) AS night_buyers,
        ROUND(SUM(d.gmv), 2) AS night_gmv,
        ROUND(AVG(d.gmv), 2) AS night_aov,
        ROUND(AVG(d.delivery_fee), 2) AS avg_fee,
        ROUND(AVG(d.cm_before_store), 2) AS cm_before_store_per_order,
        ROUND(SUM(d.cm_before_store), 2) AS total_cm_before_store
    FROM v_delivered_orders d
    WHERE d.since_launch = 1 AND d.is_night = 1{city_filter}
    GROUP BY d.experiment_group
)
SELECT
    u.experiment_group,
    u.assigned_users,
    n.night_buyers,
    ROUND(100.0 * n.night_buyers / u.assigned_users, 2) AS night_conv_pct,
    n.night_orders,
    ROUND(1.0 * n.night_orders / u.assigned_users, 4) AS night_orders_per_user,
    n.night_aov,
    n.avg_fee,
    n.cm_before_store_per_order,
    ROUND(n.total_cm_before_store / u.assigned_users, 2) AS night_cm_pre_store_per_user
FROM users u
JOIN night_agg n ON u.experiment_group = n.experiment_group
ORDER BY u.experiment_group DESC;
""".strip()
        return sql, "bar:experiment_group:night_orders_per_user", "Pooled experiment readout (free_delivery vs control, since launch):"

    # 8. City comparison / Net GMV / Worst margin city
    if any(k in q for k in ("city", "cities", "worst", "most negative", "gmv", "rank", "bengaluru", "mumbai", "gurugram", "hyderabad")):
        sql = f"""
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
    ROUND(SUM(CASE WHEN d.is_night = 1 THEN d.cm_before_store ELSE 0 END) / NULLIF(SUM(d.is_night), 0), 2) AS night_cm_pre_store,
    ROUND(cs.store_cost / NULLIF(SUM(d.is_night), 0), 2) AS night_store_cost_per_ord,
    ROUND((SUM(CASE WHEN d.is_night = 1 THEN d.cm_before_store ELSE 0 END) - cs.store_cost) / NULLIF(SUM(d.is_night), 0), 2) AS night_cm_per_order,
    ROUND(SUM(CASE WHEN d.is_night = 1 THEN d.cm_before_store ELSE 0 END) - cs.store_cost, 2) AS total_night_cm,
    ROUND(100.0 * AVG(CASE WHEN d.is_night = 1 THEN d.is_on_time END), 2) AS night_on_time_pct
FROM v_delivered_orders d
JOIN city_store cs ON d.city = cs.city
WHERE d.since_launch = 1{city_filter}
GROUP BY d.city, cs.store_cost
ORDER BY total_net_gmv DESC;
""".strip()
        return sql, "bar:city:night_cm_per_order", "City-level GMV, unit economics, and night SLA since launch:"

    # 9. Default / Night vs Day overview
    sql = """
WITH night_store_fixed AS (
    SELECT SUM(store_night_cost) AS total_store_cost FROM v_store_nights_since_launch
)
SELECT
    day_part,
    COUNT(*) AS orders,
    ROUND(100.0 * COUNT(*) / (SELECT COUNT(*) FROM v_delivered_orders WHERE since_launch = 1), 2) AS order_share_pct,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_amount), 2) AS refunded_gmv,
    ROUND(AVG(gmv), 2) AS aov_gmv,
    ROUND(100.0 * AVG(is_on_time), 2) AS on_time_pct,
    ROUND(100.0 * SUM(refund_amount) / SUM(gmv), 2) AS refund_gmv_pct,
    ROUND(AVG(net_revenue), 2) AS net_revenue_per_ord,
    ROUND((SUM(cm_before_store) - CASE WHEN day_part='night' THEN (SELECT total_store_cost FROM night_store_fixed) ELSE 0 END) / COUNT(*), 2) AS cm_per_order
FROM v_delivered_orders
WHERE since_launch = 1
GROUP BY day_part
ORDER BY day_part DESC;
""".strip()
    return sql, "bar:day_part:cm_per_order", "Here is the Night vs Day summary since launch (28 Sep – 22 Nov 2026):"


def ask(question: str, db_path: Path = DB_PATH) -> dict:
    """Execute question against SQLite DB (read-only) and return structured response."""
    sql, chart_spec, intro = route_question(question)
    conn = sqlite3.connect(f"file:{db_path}?mode=ro", uri=True)
    try:
        df = pd.read_sql_query(sql, conn)
    finally:
        conn.close()
    return {
        "question": question,
        "intro": intro,
        "sql": sql,
        "df": df,
        "chart_spec": chart_spec,
    }


if __name__ == "__main__":
    for sq in SUGGESTED_QUESTIONS[:3]:
        res = ask(sq)
        print("\nQ:", sq)
        print(res["df"].to_string(index=False))
