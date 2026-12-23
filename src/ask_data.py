"""
Bonus 3: Deterministic Zero-Hallucination 'Ask the Data' SQL Engine.

Translates plain-English questions about Zippto Night Owl into real,
read-only SQL executed directly against outputs/zippto.db.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "outputs" / "zippto.db"


SUGGESTED_QUESTIONS = [
    "Which city loses the most money per night order?",
    "Compare night vs day orders, AOV, on-time %, refunds, and profit",
    "Show weekly free delivery lift from Week 9 to Week 16",
    "Which stores make or lose the most at night?",
    "What is the net GMV by city since launch?",
    "How many duplicates, test orders, and UTC rows were fixed?",
    "Compare promo code NIGHT15 vs no promo on night profit",
    "Show night orders and margin by hour (0 to 3 AM)",
    "What is the night repeat rate by city and group?",
    "Compare free_delivery vs control overall",
    "Who are the top 10 riders by night orders?",
    "Why are night refunds higher? Compare on-time vs late refunds",
    "Show night orders by day of the week",
]

SUPPORTED_TOPICS = (
    "City profit & GMV · Night vs Day summary · Store performance · "
    "Weekly free-delivery lift · Promo codes (NIGHT15/SAVE15) · "
    "Hourly breakdown · Repeat rates · Refunds (on-time vs late) · "
    "Late/delayed deliveries · Top riders · Day-of-week demand · Data cleanup counts"
)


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
    """Return (sql_query, chart_spec, plain_english_intro)."""
    q = question.strip().lower()
    city = _detect_city(q)
    city_filter = f" AND d.city = '{city}'" if city else ""
    city_note = f" in {city}" if city else ""

    # 1. Data quality / duplicates / UTC / test orders
    if any(k in q for k in ("duplicate", "utc", "test", "clean", "quality", "raw", "legacy_pos", "fix")):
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
        return sql, "none", "Here is what we found and fixed in the raw order data:"

    # 2. Top riders
    if any(k in q for k in ("rider", "driver", "delivery partner")):
        night_only = " AND d.is_night = 1" if "night" in q else ""
        sql = f"""
SELECT
    d.rider_id,
    d.city,
    COUNT(*) AS orders,
    ROUND(AVG(d.delivered_minutes), 1) AS avg_delivery_mins,
    ROUND(100.0 * AVG(d.is_on_time), 2) AS on_time_pct,
    ROUND(100.0 * SUM(CASE WHEN d.refund_amount > 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS refund_order_pct
FROM v_delivered_orders d
WHERE d.since_launch = 1{night_only}{city_filter}
GROUP BY d.rider_id, d.city
ORDER BY orders DESC
LIMIT 10;
""".strip()
        lbl = "night orders" if night_only else "delivered orders"
        return sql, "bar:rider_id:orders", f"Top 10 riders by {lbl} since launch{city_note}:"

    # 3. Refunds breakdown (skip if asking for overall night vs day comparison)
    if any(k in q for k in ("refund", "return", "damaged", "missing")) and not (
        "night" in q and "day" in q and any(k in q for k in ("aov", "compare", "profit"))
    ):
        sql = f"""
SELECT
    d.day_part,
    CASE WHEN d.is_on_time = 1 THEN 'On-time' ELSE 'Late' END AS delivery_status,
    COUNT(*) AS orders,
    SUM(CASE WHEN d.refund_amount > 0 THEN 1 ELSE 0 END) AS refunded_orders,
    ROUND(100.0 * SUM(CASE WHEN d.refund_amount > 0 THEN 1 ELSE 0 END) / COUNT(*), 2) AS refund_order_pct,
    ROUND(100.0 * SUM(d.refund_amount) / SUM(d.gmv), 2) AS refund_gmv_pct
FROM v_delivered_orders d
WHERE d.since_launch = 1{city_filter}
GROUP BY d.day_part, d.is_on_time
ORDER BY d.day_part DESC, d.is_on_time DESC;
""".strip()
        return sql, "bar:day_part:refund_order_pct", f"Refund rates for on-time vs late orders{city_note} (night refunds stay high even when delivered on time):"

    # 4. Late / delayed delivery SLA
    if any(k in q for k in ("late", "delay", "on-time", "on time", "sla", "minute", "fast", "slow")):
        sql = f"""
SELECT
    d.city,
    d.day_part,
    COUNT(*) AS orders,
    ROUND(AVG(d.promised_minutes), 1) AS avg_promised_min,
    ROUND(AVG(d.delivered_minutes), 2) AS avg_delivered_min,
    ROUND(100.0 * AVG(d.is_on_time), 2) AS on_time_pct,
    SUM(CASE WHEN d.is_on_time = 0 THEN 1 ELSE 0 END) AS late_orders
FROM v_delivered_orders d
WHERE d.since_launch = 1{city_filter}
GROUP BY d.city, d.day_part
ORDER BY d.day_part DESC, on_time_pct DESC;
""".strip()
        return sql, "bar:city:on_time_pct", f"Delivery speed and on-time % since launch{city_note}:"

    # 5. Day-of-week pattern
    if any(k in q for k in ("day of week", "day of the week", "weekday", "weekend", "monday", "friday", "saturday", "sunday")):
        sql = f"""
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
WHERE d.since_launch = 1 AND d.is_night = 1{city_filter}
GROUP BY day_of_week
ORDER BY day_of_week;
""".strip()
        return sql, "bar:day_of_week:night_orders", f"Night orders by day of the week{city_note} (demand is steady across all 7 days):"

    # 6. Store-level night performance
    if "store" in q:
        sql = f"""
SELECT
    d.city,
    d.store_id,
    COUNT(*) AS night_orders,
    ROUND(COUNT(*) / 56.0, 2) AS orders_per_night,
    ROUND(AVG(d.gmv), 2) AS aov_gmv,
    ROUND(AVG(d.cm_before_store), 2) AS profit_before_store,
    ROUND(128800.0 / COUNT(*), 2) AS store_cost_per_order,
    ROUND((SUM(d.cm_before_store) - 128800.0) / COUNT(*), 2) AS cm_per_order,
    ROUND(SUM(d.cm_before_store) - 128800.0, 2) AS total_cm_8wk,
    ROUND(100.0 * AVG(d.is_on_time), 2) AS on_time_pct
FROM v_delivered_orders d
WHERE d.since_launch = 1 AND d.is_night = 1{city_filter}
GROUP BY d.city, d.store_id
ORDER BY cm_per_order ASC;
""".strip()
        return sql, "bar:store_id:cm_per_order", f"Profit and volume for each night store{city_note} (fixed cost = ₹1,28,800 per store for 56 nights):"

    # 7. Novelty / weekly experiment lift
    if any(k in q for k in ("week", "novelty", "trend", "decay", "over time", "w9", "w16")):
        if any(k in q for k in ("exp", "lift", "free", "control", "novelty", "decay", "group", "w9", "w16")):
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
            return sql, "line:week_num:lift_pct", f"Weekly free-delivery extra orders vs paying ₹25{city_note} (drops from +36.6% to −0.03%):"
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
        return sql, "bar:week_num:orders", f"Weekly orders across all 16 weeks{city_note}:"

    # 8. Promo codes
    if any(k in q for k in ("promo", "night15", "save15", "discount", "coupon")):
        sql = f"""
SELECT
    COALESCE(d.promo_code, 'NONE') AS promo_code,
    d.day_part,
    d.experiment_group,
    COUNT(*) AS orders,
    ROUND(AVG(d.gmv), 2) AS aov_gmv,
    ROUND(AVG(d.discount), 2) AS avg_discount,
    ROUND(AVG(d.delivery_fee), 2) AS avg_fee,
    ROUND(AVG(d.cm_before_store), 2) AS profit_before_store,
    ROUND(100.0 * SUM(d.refund_amount) / SUM(d.gmv), 2) AS refund_gmv_pct
FROM v_delivered_orders d
WHERE d.since_launch = 1{city_filter}
GROUP BY COALESCE(d.promo_code, 'NONE'), d.day_part, d.experiment_group
ORDER BY d.day_part DESC, promo_code, d.experiment_group;
""".strip()
        return sql, "bar:promo_code:profit_before_store", f"How promo codes affect profit per order{city_note}:"

    # 9. Repeat rate / habit
    if any(k in q for k in ("repeat", "habit", "customer", "frequency", "retention", "loyal")):
        sql = f"""
WITH cust_night AS (
    SELECT d.customer_id, d.city, d.experiment_group, COUNT(*) AS night_orders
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
        return sql, "bar:city:repeat_rate_pct", f"Night repeat rate by city and group{city_note} (control users still repeat ~83% without free delivery):"

    # 10. Hour-by-hour breakdown
    if any(k in q for k in ("hour", "midnight", "1 am", "2 am", "3 am", "0 to 3", "band")):
        sql = f"""
SELECT
    d.hour_ist,
    d.day_part,
    COUNT(*) AS orders,
    ROUND(AVG(d.gmv), 2) AS aov_gmv,
    ROUND(AVG(d.delivery_fee), 2) AS avg_fee,
    ROUND(AVG(d.rider_cost_per_order), 2) AS rider_cost,
    ROUND(AVG(d.cm_before_store), 2) AS profit_before_store,
    ROUND(100.0 * AVG(d.is_on_time), 2) AS on_time_pct,
    ROUND(100.0 * SUM(d.refund_amount) / SUM(d.gmv), 2) AS refund_gmv_pct
FROM v_delivered_orders d
WHERE d.since_launch = 1{city_filter}
GROUP BY d.hour_ist, d.day_part
ORDER BY d.hour_ist;
""".strip()
        return sql, "bar:hour_ist:orders", f"Orders, speed, refunds, and profit by hour (IST){city_note}:"

    # 11. Experiment comparison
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
        ROUND(AVG(d.cm_before_store), 2) AS profit_before_store,
        ROUND(SUM(d.cm_before_store), 2) AS total_profit_before_store
    FROM v_delivered_orders d
    WHERE d.since_launch = 1 AND d.is_night = 1{city_filter}
    GROUP BY d.experiment_group
)
SELECT
    u.experiment_group,
    u.assigned_users,
    n.night_buyers,
    ROUND(100.0 * n.night_buyers / u.assigned_users, 2) AS buyer_pct,
    n.night_orders,
    ROUND(1.0 * n.night_orders / u.assigned_users, 4) AS night_orders_per_user,
    n.night_aov,
    n.avg_fee,
    n.profit_before_store,
    ROUND(n.total_profit_before_store / u.assigned_users, 2) AS night_profit_pre_store_per_user
FROM users u
JOIN night_agg n ON u.experiment_group = n.experiment_group
ORDER BY u.experiment_group DESC;
""".strip()
        return sql, "bar:experiment_group:night_orders_per_user", f"Free delivery vs ₹25 control (all 8 weeks combined){city_note}:"

    # 12. City comparison / Net GMV / Worst city
    if any(k in q for k in ("city", "cities", "worst", "most negative", "lose", "loss", "gmv", "rank", "bengaluru", "mumbai", "gurugram", "hyderabad")):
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
    ROUND(SUM(CASE WHEN d.is_night = 1 THEN d.cm_before_store ELSE 0 END) / NULLIF(SUM(d.is_night), 0), 2) AS night_profit_pre_store,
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
        return sql, "bar:city:night_cm_per_order", f"City sales and night profit since launch{city_note}:"

    # Default: honest fallback + night vs day summary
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
    return (
        sql,
        "bar:day_part:cm_per_order",
        "Showing the Night vs Day summary. Try asking about: " + SUPPORTED_TOPICS,
    )


def ask(question: str, db_path: Path = DB_PATH) -> dict:
    """Execute question read-only on SQLite DB and return answer + SQL + table."""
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
    for sq in SUGGESTED_QUESTIONS:
        res = ask(sq)
        print(f"OK rows={len(res['df']):2d} | {sq}")
