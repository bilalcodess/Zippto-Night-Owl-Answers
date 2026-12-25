"""
Zippto Night Owl (v1.1) — Editorial Executive Dashboard (Streamlit)

Designed for instant readability: warm paper palette, zero clutter,
plain-English storytelling with color-coded bold numbers at the top of
every tab, and full statistical proof cleanly accessible underneath.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src import ask_data

TABLES_DIR = ROOT / "outputs" / "tables"
DB_PATH = ROOT / "outputs" / "zippto.db"
NIGHT_STORE_COST = 2300.0

REPORT_DRIVE_URL = "https://drive.google.com/file/d/1QL4pWAAtWtwcM4zg5nLbpk8ivy5Hfyy-/view?usp=sharing"
GITHUB_REPO_URL = "https://github.com/bilalcodess/Zippto-Night-Owl-Answers"

# Editorial color palette
GREEN = "#067647"
FOREST = "#0F5132"
RED = "#B42318"
BLUE = "#1D4ED8"
AMBER = "#B54708"
INK = "#1A1D21"
MUTED = "#667085"
STONE = "#E5E1D8"
WARM_BG = "#FAF8F4"

st.set_page_config(
    page_title="Zippto Night Owl — Analysis & Decision",
    page_icon="Z",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Warm editorial CSS (no dark gradients, no emojis, calm paper aesthetic)
st.markdown(
    """
    <style>
        .stApp { background-color: #FAF8F4; }
        .block-container { padding-top: 1.4rem; padding-bottom: 2.5rem; max-width: 1280px; }
        h1, h2, h3, h4 { font-family: Georgia, 'Times New Roman', serif; color: #1A1D21; letter-spacing: -0.01em; }
        section[data-testid="stSidebar"] { background-color: #F2EFE9; border-right: 1px solid #E5E1D8; }

        /* Masthead */
        .masthead {
            border-top: 3px solid #1A1D21;
            border-bottom: 1px solid #D6D1C6;
            padding: 14px 0 12px 0;
            margin-bottom: 16px;
        }
        .masthead-kicker {
            font-size: 0.72rem;
            text-transform: uppercase;
            letter-spacing: 0.1em;
            color: #667085;
            font-weight: 600;
            margin-bottom: 4px;
        }
        .masthead h1 {
            font-family: Georgia, 'Times New Roman', serif;
            font-size: 1.85rem;
            margin: 0 0 6px 0;
            color: #1A1D21;
            line-height: 1.18;
        }
        .masthead-sub {
            font-size: 0.96rem;
            color: #2D3138;
            line-height: 1.5;
            max-width: 960px;
            margin: 0;
        }

        /* Editorial story box with color-coded bold words */
        .story-card {
            background: #FFFFFF;
            border: 1px solid #E5E1D8;
            border-left: 4px solid #0F5132;
            border-radius: 4px;
            padding: 14px 18px;
            margin: 4px 0 16px 0;
        }
        .story-card.alert { border-left-color: #B42318; }
        .story-card.note  { border-left-color: #1D4ED8; }
        .story-kicker {
            font-size: 0.7rem;
            text-transform: uppercase;
            letter-spacing: 0.08em;
            color: #667085;
            font-weight: 700;
            margin-bottom: 4px;
        }
        .story-title {
            font-family: Georgia, 'Times New Roman', serif;
            font-size: 1.12rem;
            font-weight: 700;
            color: #1A1D21;
            margin: 0 0 5px 0;
        }
        .story-text {
            font-size: 0.94rem;
            color: #2D3138;
            line-height: 1.58;
            margin: 0;
        }
        .pos  { color: #067647; font-weight: 700; }
        .neg  { color: #B42318; font-weight: 700; }
        .key  { color: #1D4ED8; font-weight: 700; }
        .warn { color: #B54708; font-weight: 700; }

        /* Clean metric tiles */
        div[data-testid="stMetric"] {
            background: #FFFFFF;
            border: 1px solid #E5E1D8;
            border-top: 2px solid #D6D1C6;
            border-radius: 3px;
            padding: 11px 14px;
        }
        div[data-testid="stMetricLabel"] p {
            font-size: 0.73rem;
            color: #667085;
            font-weight: 600;
            text-transform: uppercase;
            letter-spacing: 0.04em;
        }
        div[data-testid="stMetricValue"] {
            font-family: Georgia, 'Times New Roman', serif;
            font-size: 1.38rem;
            color: #1A1D21;
            font-weight: 700;
        }

        /* Tabs */
        button[data-baseweb="tab"] {
            font-size: 0.88rem;
            font-weight: 600;
            color: #475467;
            padding: 8px 14px;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            color: #0F5132;
        }
        .action-line {
            margin-top: 8px;
            padding-top: 8px;
            border-top: 1px solid #EFECE6;
            font-size: 0.91rem;
            color: #1A1D21;
        }
        .small-link a {
            color: #0F5132;
            font-weight: 600;
            text-decoration: none;
        }
        .small-link a:hover { text-decoration: underline; }
    </style>
    """,
    unsafe_allow_html=True,
)


def story_card(kicker: str, title: str, body_html: str, action_html: str = "", variant: str = "default") -> None:
    cls = "story-card" if variant == "default" else f"story-card {variant}"
    act = f'<p class="action-line"><b>What to do:</b> {action_html}</p>' if action_html else ""
    st.markdown(
        f"""
        <div class="{cls}">
            <div class="story-kicker">{kicker}</div>
            <div class="story-title">{title}</div>
            <p class="story-text">{body_html}</p>
            {act}
        </div>
        """,
        unsafe_allow_html=True,
    )


def fmt_inr(v: float, decimals: int = 0, plus: bool = False) -> str:
    if v < 0:
        return f"−₹{abs(v):,.{decimals}f}"
    sign = "+" if (plus and v > 0) else ""
    return f"{sign}₹{v:,.{decimals}f}"


def chart_note(body_html: str) -> None:
    st.markdown(
        f'<div style="font-size:0.84rem; color:#2D3138; background:#FFFFFF; border-left:3px solid #D6D1C6; '
        f'padding:6px 10px; margin:-4px 0 10px 0; line-height:1.45;">{body_html}</div>',
        unsafe_allow_html=True,
    )


def style_plotly(fig: go.Figure, height: int = 360) -> go.Figure:
    fig.update_layout(
        height=height,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Segoe UI, Arial, sans-serif", color=INK, size=12),
        title_font=dict(family="Georgia, serif", size=15, color=INK),
        margin=dict(t=48, b=32, l=16, r=16),
    )
    fig.update_xaxes(showgrid=False, linecolor=STONE, zerolinecolor=STONE)
    fig.update_yaxes(gridcolor="#EFECE6", linecolor=STONE, zerolinecolor="#CBD5E1")
    return fig


@st.cache_resource(show_spinner="Preparing cleaned data...")
def ensure_artifacts() -> None:
    if not (TABLES_DIR / "cleaned_delivered.parquet").exists():
        from src import pipeline
        raw = pipeline.load_raw()
        _, deliv, store_nights = pipeline.clean_orders_pandas(raw)
        TABLES_DIR.mkdir(parents=True, exist_ok=True)
        deliv.to_parquet(TABLES_DIR / "cleaned_delivered.parquet", index=False)
        store_nights.to_csv(TABLES_DIR / "store_nights.csv", index=False)
    if not DB_PATH.exists():
        import sqlite3
        from src import pipeline
        raw = pipeline.load_raw()
        deliv_p = pd.read_parquet(TABLES_DIR / "cleaned_delivered.parquet").copy()
        deliv_p["hour_ist"] = deliv_p["hour"]
        deliv_p["created_at_ist"] = deliv_p["created_at_ist"].astype(str)
        sn_p = pd.read_csv(TABLES_DIR / "store_nights.csv").rename(
            columns={"order_date": "night_date", "night_store_cost": "store_night_cost"}
        )
        conn = sqlite3.connect(DB_PATH)
        raw["orders"].assign(is_test=raw["orders"]["is_test"].astype(int)).to_sql("orders_raw", conn, index=False)
        raw["customers"].to_sql("customers", conn, index=False)
        raw["stores"].assign(night_enabled=raw["stores"]["night_enabled"].astype(int)).to_sql("stores", conn, index=False)
        raw["experiment_assignment"].to_sql("experiment_assignment", conn, index=False)
        deliv_p.to_sql("v_delivered_orders", conn, index=False)
        sn_p.to_sql("v_store_nights_since_launch", conn, index=False)
        conn.commit()
        conn.close()
    if not (TABLES_DIR / "exp_weekly_novelty.csv").exists():
        from src import analytics
        analytics.main()


@st.cache_data(show_spinner=False)
def load_data() -> dict:
    ensure_artifacts()
    return {
        "deliv": pd.read_parquet(TABLES_DIR / "cleaned_delivered.parquet"),
        "exp": pd.read_csv(ROOT / "experiment_assignment.csv"),
        "customers": pd.read_csv(ROOT / "customers.csv"),
        "stores": pd.read_csv(ROOT / "stores.csv"),
        "store_nights": pd.read_csv(TABLES_DIR / "store_nights.csv"),
        "answers": pd.read_csv(TABLES_DIR / "12_questions_answers.csv"),
        "dq_audit": pd.read_csv(TABLES_DIR / "dq_audit.csv"),
        "dq_dup": pd.read_csv(TABLES_DIR / "dq_duplicate_breakdown.csv"),
        "dq_city": pd.read_csv(TABLES_DIR / "dq_city_mapping.csv"),
        "wrong_right": pd.read_csv(TABLES_DIR / "wrong_vs_right_comparison.csv"),
        "ue_scenarios": pd.read_csv(TABLES_DIR / "ue_scenarios.csv"),
        "ue_city_ss": pd.read_csv(TABLES_DIR / "ue_city_steady_state_25.csv"),
        "ue_promo": pd.read_csv(TABLES_DIR / "ue_promo.csv"),
        "exp_srm": pd.read_csv(TABLES_DIR / "exp_srm.csv"),
        "exp_bal": pd.read_csv(TABLES_DIR / "exp_balance.csv"),
        "exp_itt": pd.read_csv(TABLES_DIR / "exp_outcomes_itt.csv"),
        "exp_po": pd.read_csv(TABLES_DIR / "exp_outcomes_per_order.csv"),
        "exp_wk": pd.read_csv(TABLES_DIR / "exp_weekly_novelty.csv"),
        "exp_hte": pd.read_csv(TABLES_DIR / "exp_city_hte.csv"),
        "exp_nov_json": json.loads((TABLES_DIR / "exp_novelty_regression.json").read_text(encoding="utf-8")),
        "halo": pd.read_csv(TABLES_DIR / "bonus1_halo.csv"),
        "fc_bt": pd.read_csv(TABLES_DIR / "bonus2_backtest.csv"),
        "fc_daily": pd.read_csv(TABLES_DIR / "bonus2_forecast_daily.csv"),
        "fc_city": pd.read_csv(TABLES_DIR / "bonus2_forecast_city.csv"),
        "summary": json.loads((TABLES_DIR / "analytics_summary.json").read_text(encoding="utf-8")),
    }


data = load_data()
deliv_all = data["deliv"]
stores_df = data["stores"]

# Sidebar Filters
with st.sidebar:
    st.markdown("### Zippto Night Owl")
    st.caption("Midnight–4 AM Delivery · 28 Sep to 22 Nov 2026")
    st.divider()

    scope = st.radio("Period", ["Since Launch (Weeks 9–16)", "All 16 Weeks (Weeks 1–16)"], index=0, key="sb_scope")
    min_w = 9 if scope.startswith("Since") else 1
    week_range = st.slider("Week Range", min_value=min_w, max_value=16, value=(min_w, 16), key="sb_week_range")

    cities_all = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
    sel_cities = st.multiselect("City", cities_all, default=cities_all, key="sb_cities")

    hb_all = ["00-03 Night", "06-11 Morning", "12-16 Afternoon", "17-21 Evening", "22-23 Late Eve"]
    sel_hbs = st.multiselect("Hour Band (Time of Day)", hb_all, default=hb_all, key="sb_hbs")

    exp_all = ["free_delivery", "control"]
    sel_exp = st.multiselect("Experiment Group (Fee)", exp_all, default=exp_all, key="sb_exp", help="free_delivery = ₹0 night fee · control = ₹25 night fee")

    margin_mode = st.selectbox(
        "Profit Formula",
        ["cost_sheet.json (Standard)", "Also deduct refunds"],
        index=0,
        key="sb_margin_mode",
        help="Standard follows cost_sheet.json verbatim: 22% of (GMV − discount) + fee. The second option also removes refunded GMV from the 22% margin.",
    )
    st.divider()
    st.markdown(
        f'<div class="small-link" style="font-size:0.83rem; line-height:1.8;">'
        f'<b>Links</b><br>'
        f'<a href="{REPORT_DRIVE_URL}" target="_blank">Full Report PDF (with CFO Memo)</a><br>'
        f'<a href="{GITHUB_REPO_URL}" target="_blank">GitHub Repo &amp; SQL</a>'
        f'</div>',
        unsafe_allow_html=True,
    )
    st.caption("316,981 cleaned delivered orders\nNight = 00:00–03:59 IST")

if not sel_cities or not sel_hbs or not sel_exp:
    st.warning("Pick at least one City, Time of Day, and Delivery Fee Group on the left.")
    st.stop()

f = deliv_all[
    deliv_all["week_num"].between(week_range[0], week_range[1])
    & deliv_all["city"].isin(sel_cities)
    & deliv_all["hour_band"].isin(sel_hbs)
    & deliv_all["experiment_group"].isin(sel_exp)
].copy()

if f.empty:
    st.warning("No orders match these filters.")
    st.stop()

cm_bs_col = "cm_before_store" if margin_mode.startswith("cost_sheet") else "cm_before_store_ex_refund"
cm_order_col = "cm" if margin_mode.startswith("cost_sheet") else "cm_ex_refund"

# Masthead (calm editorial style)
st.markdown(
    """
    <div class="masthead">
        <div class="masthead-kicker">Zippto Night Owl &nbsp;·&nbsp; Decision Review &nbsp;·&nbsp; 4 Cities, 16 Weeks</div>
        <h1>Should Zippto keep midnight delivery — and free night delivery?</h1>
        <p class="masthead-sub">
            Right now, night delivery <span class="neg">loses ₹21.52 per order</span>
            (<span class="neg">₹6.32 lakh total</span>), while day orders make
            <span class="pos">₹97.17</span>.
            The fix is simple: <span class="pos">stop free night delivery</span>,
            keep <span class="pos">Bengaluru and Mumbai</span> running at <span class="key">₹25</span>,
            and test reducing <span class="warn">Gurugram and Hyderabad from 4 night stores to 2</span>.
        </p>
        <p style="font-size:0.84rem; color:#667085; margin:8px 0 0 0; line-height:1.45;">
            <b>About this data:</b> 16 weeks (3 Aug–22 Nov 2026) · 4 cities · 28 dark stores (16 open at night) · 240 riders · 42,000 customers.
            Weeks 1–8 had day orders only (6 AM–midnight). On 28 Sep 2026 (Week 9), midnight–4 AM opened and customers were split randomly:
            21,098 got ₹0 night delivery and 20,902 paid ₹25.
        </p>
    </div>
    """,
    unsafe_allow_html=True,
)

tabs = st.tabs([
    "Overview",
    "Profit & Costs",
    "Free Delivery Test",
    "12 Questions",
    "Data Cleanup",
    "Extra Studies",
    "Ask the Data",
])

# -----------------------------------------------------------------------------
# TAB 1: OVERVIEW
# -----------------------------------------------------------------------------
with tabs[0]:
    story_card(
        "The big picture",
        "Night orders are popular, but today they lose money in two cities and with free delivery.",
        'Since 28 September, <span class="key">16.89% of all orders</span> happened between midnight and 4 AM '
        '(<span class="key">29,343 orders</span>). Most night customers came back again '
        '(<span class="key">85.72% repeat rate</span>), and <span class="pos">80.31%</span> arrived on time. '
        'The problem is money: small baskets (<span class="warn">₹475 vs ₹575</span>), higher rider pay '
        '(<span class="warn">₹58 vs ₹35</span>), <span class="key">₹2,300 fixed store cost per night</span>, and '
        '<span class="neg">₹0 free delivery</span> turn night orders negative.',
        'Read <span class="pos">Profit &amp; Costs</span> for which cities work at ₹25, and '
        '<span class="neg">Free Delivery Test</span> for why the ₹0 fee did not last.',
    )

    n_orders = len(f)
    gross_gmv = f["gmv"].sum()
    net_gmv = f["net_gmv"].sum()
    aov = f["gmv"].mean()
    on_time_pct = 100.0 * f["is_on_time"].mean()
    refund_gmv_pct = 100.0 * f["refund_amount"].sum() / gross_gmv if gross_gmv > 0 else 0.0
    cust_counts = f.groupby("customer_id").size()
    repeat_rate = 100.0 * (cust_counts >= 2).mean() if len(cust_counts) else 0.0
    total_cm = f[cm_order_col].sum()
    cm_per_order = total_cm / n_orders

    night_sub = f[f["is_night"] == 1]
    day_sub = f[f["is_night"] == 0]
    aov_sub = f"Night ₹{night_sub['gmv'].mean():.0f} · Day ₹{day_sub['gmv'].mean():.0f}" if (len(night_sub) > 0 and len(day_sub) > 0) else None

    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric("Orders", f"{n_orders:,}", f"{100*f['is_night'].mean():.1f}% at night", delta_color="off")
    k2.metric("Net Sales (GMV)", f"₹{net_gmv/1e6:.2f}M", f"Gross ₹{gross_gmv/1e6:.2f}M", delta_color="off")
    k3.metric("Avg. Basket (AOV)", f"₹{aov:.2f}", aov_sub, delta_color="off")
    k4.metric("Margin / Order (CM)", fmt_inr(cm_per_order, 2, plus=True), f"Total {fmt_inr(total_cm/1e5, 2, plus=True)}L", delta_color="off", help="Contribution margin per delivered order: 22% of (GMV − discount) + fee − rider − packaging − night store cost.")
    k5.metric("Repeat Rate %", f"{repeat_rate:.2f}%", f"{len(cust_counts):,} buyers (≥2 ord)", delta_color="off", help="Share of buyers in the current filtered slice who placed 2 or more orders. Filter to '00-03 Night' alone to match Q8 (85.72%).")
    k6.metric("On-Time %", f"{on_time_pct:.2f}%", f"Refunds {refund_gmv_pct:.2f}% GMV", delta_color="off")

    if len(sel_exp) == 1:
        st.caption(f"Showing only `{sel_exp[0]}`. Fixed night store cost is split per order across both groups because stores are shared.")

    c1, c2 = st.columns([1.22, 1])
    with c1:
        wk = f.groupby(["week_num", "day_part"]).agg(orders=("order_id", "count")).reset_index()
        wk["Period"] = wk["day_part"].map({"day": "Day (6 AM–midnight)", "night": "Night (midnight–4 AM)"})
        fig_wk = px.bar(
            wk, x="week_num", y="orders", color="Period",
            color_discrete_map={"Day (6 AM–midnight)": "#CBD5E1", "Night (midnight–4 AM)": FOREST},
            title="Weekly Delivered Orders",
            labels={"week_num": "Week", "orders": "Orders"},
            barmode="stack",
        )
        style_plotly(fig_wk, 340).update_layout(legend_title_text="", legend=dict(orientation="h", y=1.08))
        st.plotly_chart(fig_wk, use_container_width=True, key="t1_chart_wk")
        wk_tot = f.groupby("week_num").size()
        wk_night = f[f["is_night"] == 1].groupby("week_num").size()
        pre_tot = wk_tot[wk_tot.index < 9]
        post_tot = wk_tot[wk_tot.index >= 9]
        if len(pre_tot) > 0 and len(post_tot) > 0 and len(wk_night) > 0:
            chart_note(f'<b>Key takeaway:</b> Before Week 9 there were <span class="key">zero night orders</span> (~{pre_tot.mean():,.0f}/wk). Starting Week 9, midnight–4 AM adds <span class="key">~{wk_night.mean():,.0f} orders/week</span> (bringing total to ~{post_tot.mean():,.0f}/wk).')
        elif len(wk_night) > 0:
            extra_hint = " Select <i>All 16 Weeks</i> on the left to see the Week 9 launch jump." if week_range[0] >= 9 else ""
            chart_note(f'<b>Key takeaway:</b> Filtered orders ran <span class="key">{int(wk_tot.min()):,}–{int(wk_tot.max()):,}/week</span>. Dark green is midnight–4 AM (<span class="key">~{wk_night.mean():,.0f} orders/week</span>).{extra_hint}')
        else:
            chart_note(f'<b>Key takeaway:</b> Selected weeks average <span class="key">{wk_tot.mean():,.0f} orders/week</span> (range {int(wk_tot.min()):,}–{int(wk_tot.max()):,}).')

    with c2:
        hb_order = ["00-03 Night", "06-11 Morning", "12-16 Afternoon", "17-21 Evening", "22-23 Late Eve"]
        piv = f.pivot_table(index="city", columns="hour_band", values=cm_order_col, aggfunc="mean")
        piv = piv.reindex(index=[c for c in cities_all if c in piv.index], columns=[h for h in hb_order if h in piv.columns])
        fig_hm = px.imshow(
            piv, text_auto=".0f",
            color_continuous_scale=[[0, "#B42318"], [0.35, "#FDE68A"], [0.55, "#DCFCE7"], [1, "#067647"]],
            zmin=-55, zmax=105, aspect="auto",
            title="Margin per Order (₹) — City × Hour Band",
        )
        style_plotly(fig_hm, 340).update_layout(coloraxis_colorbar_title="₹", xaxis_title="", yaxis_title="")
        st.plotly_chart(fig_hm, use_container_width=True, key="t1_chart_hm")
        day_cols = [c for c in piv.columns if c != "00-03 Night"]
        if "00-03 Night" in piv.columns and day_cols:
            night_s = piv["00-03 Night"].dropna().sort_values()
            d_min, d_max = float(piv[day_cols].min().min()), float(piv[day_cols].max().max())
            worst_txt = f'<span class="neg">{night_s.index[0]} ({fmt_inr(night_s.iloc[0], 0)})</span>'
            if len(night_s) >= 2:
                worst_txt += f' and <span class="neg">{night_s.index[1]} ({fmt_inr(night_s.iloc[1], 0)})</span>'
            chart_note(f'<b>Key takeaway:</b> Daytime is profitable across the selection (<span class="pos">{fmt_inr(d_min, 0)} to {fmt_inr(d_max, 0)}</span>). Only the night column turns negative — lowest in {worst_txt}.')
        elif "00-03 Night" in piv.columns:
            night_s = piv["00-03 Night"].dropna().sort_values()
            chart_note(f'<b>Key takeaway:</b> Night margin ranges from <span class="neg">{night_s.index[0]} ({fmt_inr(night_s.iloc[0], 2)})</span> to <span class="key">{night_s.index[-1]} ({fmt_inr(night_s.iloc[-1], 2, plus=True)})</span> in this filter.')
        else:
            d_min, d_max = float(piv.min().min()), float(piv.max().max())
            chart_note(f'<b>Key takeaway:</b> Selected daytime bands earn <span class="pos">{fmt_inr(d_min, 0)} to {fmt_inr(d_max, 0)}</span> per order.')

    st.markdown("#### Drill Down Into the Numbers")
    if "00-03 Night" in sel_hbs and len(sel_hbs) > 1:
        chart_note('<b>Important:</b> This table combines <b>Day and Night</b> together in the current filter — pick <b>City → Store → Day/Night</b> below (or select only <i>00-03 Night</i> on the left) to see the night margin separately.')
    drill_level = st.radio("Group by:", ["City", "Store", "Hour (IST)", "City → Store → Day/Night"], horizontal=True, key="t1_drill_level")
    gcols = {
        "City": ["city"],
        "Store": ["city", "store_id", "night_enabled"],
        "Hour (IST)": ["hour", "day_part"],
        "City → Store → Day/Night": ["city", "store_id", "day_part"],
    }[drill_level]
    dd = (
        f.groupby(gcols)
        .agg(
            orders=("order_id", "count"),
            gross_gmv=("gmv", "sum"),
            net_gmv=("net_gmv", "sum"),
            aov=("gmv", "mean"),
            delivery_fee=("delivery_fee", "mean"),
            profit_before_store=(cm_bs_col, "mean"),
            store_cost_ord=("night_store_cost_alloc", "mean"),
            profit_per_order=(cm_order_col, "mean"),
            total_profit=(cm_order_col, "sum"),
            on_time_pct=("is_on_time", lambda s: 100.0 * s.mean()),
            refund_gmv_pct=("refund_amount", lambda s: 100.0 * s.sum()),
        )
        .reset_index()
    )
    dd_rep = (
        f.groupby(gcols + ["customer_id"]).size().ge(2).groupby(level=list(range(len(gcols)))).mean().mul(100.0).rename("repeat_pct").reset_index()
    )
    dd = dd.merge(dd_rep, on=gcols, how="left")
    dd["refund_gmv_pct"] = dd["refund_gmv_pct"] / dd["gross_gmv"]
    dd = dd[gcols + ["orders", "gross_gmv", "net_gmv", "aov", "delivery_fee", "profit_before_store", "store_cost_ord", "profit_per_order", "total_profit", "repeat_pct", "on_time_pct", "refund_gmv_pct"]]
    dd_disp = dd.rename(columns={
        "city": "City", "store_id": "Store", "night_enabled": "Night Open?", "hour": "Hour", "day_part": "Day/Night",
        "orders": "Orders", "gross_gmv": "Gross GMV", "net_gmv": "Net GMV", "aov": "AOV",
        "delivery_fee": "Avg Fee", "profit_before_store": "Pre-Store", "store_cost_ord": "Store/Ord",
        "profit_per_order": "Margin/Ord", "total_profit": "Total Margin", "repeat_pct": "Repeat %", "on_time_pct": "On-Time %", "refund_gmv_pct": "Refund %",
    })
    st.dataframe(
        dd_disp.style.format({
            "Orders": "{:,}", "Gross GMV": "₹{:,.0f}", "Net GMV": "₹{:,.0f}", "AOV": "₹{:.2f}",
            "Avg Fee": "₹{:.2f}", "Pre-Store": "₹{:.2f}",
            "Store/Ord": "₹{:.2f}", "Margin/Ord": lambda v: fmt_inr(v, 2, plus=True),
            "Total Margin": lambda v: fmt_inr(v, 0, plus=True), "Repeat %": "{:.2f}%", "On-Time %": "{:.2f}%", "Refund %": "{:.2f}%",
        }),
        use_container_width=True, hide_index=True, key="t1_df_drill",
    )

# -----------------------------------------------------------------------------
# TAB 2: PROFIT & COSTS (M2)
# -----------------------------------------------------------------------------
with tabs[1]:
    story_card(
        "Are night orders making money?",
        "Right now, no — but Tier-1 cities work once the ₹25 fee comes back.",
        'Per order math: on an average <span class="key">₹475 night basket</span> minus ₹11 coupon, Zippto keeps 22% (<span class="key">₹102</span>) plus <span class="key">₹12</span> delivery fee = <span class="key">₹114 earned</span>. '
        'Subtract <span class="neg">₹58 rider pay</span>, ₹7 bag, and <span class="neg">₹70 fixed night store cost</span> (₹2,300/store-night across 896 store-nights) = '
        '<span class="neg">−₹21.52 loss per night order</span> (total loss: <span class="neg">₹6.32 lakh</span> in 8 weeks), while day orders make <span class="pos">₹97.17</span>. '
        'With the ₹25 fee back, <span class="pos">Bengaluru makes +₹72.6k</span> and <span class="warn">Mumbai is almost break-even (−₹9.1k)</span>. '
        '<span class="neg">Gurugram and Hyderabad still lose money</span> because they do not get enough orders per store at night.',
        '<span class="pos">Keep Bengaluru and Mumbai running at ₹25.</span> '
        'Test reducing Gurugram and Hyderabad from <span class="key">4 night stores to 2</span> '
        '(if they keep at least <span class="pos">86.1%</span> of their orders, that beats shutting them down).',
        variant="alert",
    )

    c1, c2 = st.columns([1.2, 1])
    with c1:
        wf_dp = st.radio("See profit breakdown for:", ["Night Orders", "Day Orders", "All Filtered Orders"], horizontal=True, key="t2_wf_dp")
        wdf = f[f["is_night"] == 1] if wf_dp.startswith("Night") else (f[f["is_night"] == 0] if wf_dp.startswith("Day") else f)
        if wdf.empty:
            st.info("No orders in this slice with current filters.")
        else:
            gm_gross = 0.22 * wdf["gmv"].mean()
            disc_drag = -0.22 * wdf["discount"].mean()
            ref_drag = -0.22 * wdf["refund_amount"].mean() if margin_mode.startswith("Also") else 0.0
            fee = wdf["delivery_fee"].mean()
            rider = -wdf["rider_cost_per_order"].mean()
            pkg = -wdf["packaging_cost"].mean()
            store = -wdf["night_store_cost_alloc"].mean()
            cm_val = wdf[cm_order_col].mean()

            xs = ["22% Margin", "Discounts"]
            ys = [gm_gross, disc_drag]
            meas = ["absolute", "relative"]
            if margin_mode.startswith("Also"):
                xs.append("Refunds")
                ys.append(ref_drag)
                meas.append("relative")
            xs += ["Delivery Fee", "Rider Pay", "Packaging", "Night Store", "Profit / Ord"]
            ys += [fee, rider, pkg, store, cm_val]
            meas += ["relative", "relative", "relative", "relative", "total"]

            fig_wf = go.Figure(
                go.Waterfall(
                    x=xs, y=ys, measure=meas,
                    text=[f"+₹{v:.2f}" if (i != 0 and v > 0) else (f"−₹{abs(v):.2f}" if v < 0 else f"₹{v:.2f}") for i, v in enumerate(ys)],
                    textposition="outside",
                    increasing=dict(marker=dict(color=GREEN)),
                    decreasing=dict(marker=dict(color=RED)),
                    totals=dict(marker=dict(color=GREEN if cm_val >= 0 else RED)),
                )
            )
            style_plotly(fig_wf, 390).update_layout(title=f"Money Earned & Spent per Order — {wf_dp} (n={len(wdf):,})", yaxis_title="₹ per order")
            st.plotly_chart(fig_wf, use_container_width=True, key="t2_chart_wf")
            if wf_dp == "Day Orders":
                chart_note(f'<b>Key takeaway:</b> Day orders carry zero night store cost and lower rider pay (₹{abs(rider):.2f}), leaving <span class="pos">{fmt_inr(cm_val, 2, plus=True)}/order</span>.')
            elif wf_dp == "Night Orders":
                chart_note(f'<b>Key takeaway:</b> Rider pay (<span class="neg">₹{abs(rider):.2f}</span>) and night store cost (<span class="neg">₹{abs(store):.2f}</span>) eat up the money earned per night order, leaving <span class="neg">{fmt_inr(cm_val, 2, plus=True)}/order</span>.')
            else:
                chart_note(f'<b>Key takeaway:</b> Combined filtered slice earns <span class="key">{fmt_inr(cm_val, 2, plus=True)}/order</span> (rider pay ₹{abs(rider):.2f}, allocated store cost ₹{abs(store):.2f}).')

    with c2:
        st_night = deliv_all[(deliv_all["since_launch"] == 1) & (deliv_all["is_night"] == 1) & (deliv_all["city"].isin(sel_cities))]
        st_agg = st_night.groupby(["city", "store_id"]).agg(
            orders=("order_id", "count"),
            orders_per_night=("order_id", lambda s: len(s) / 56.0),
            cm_per_order=(cm_order_col, "mean"),
        ).reset_index()
        fig_sc = px.scatter(
            st_agg, x="orders_per_night", y="cm_per_order", color="city", hover_name="store_id", size="orders",
            color_discrete_map={"Bengaluru": GREEN, "Mumbai": BLUE, "Gurugram": AMBER, "Hyderabad": RED},
            title="Orders per Night vs Profit (All 16 Night Stores)",
            labels={"orders_per_night": "Orders per store-night", "cm_per_order": "Profit per order (₹)"},
        )
        fig_sc.add_hline(y=0, line_dash="solid", line_color=INK)
        fig_sc.add_vline(x=37.1, line_dash="dash", line_color=GREEN, annotation_text="Break-even @ ₹25 (37.1)", annotation_position="top right")
        fig_sc.add_vline(x=61.7, line_dash="dot", line_color=RED, annotation_text="Break-even @ ₹0 (61.7)", annotation_position="bottom right")
        style_plotly(fig_sc, 390).update_layout(legend_title_text="")
        st.plotly_chart(fig_sc, use_container_width=True, key="t2_chart_sc")
        chart_note('<b>Key takeaway:</b> At ₹25, stores right of the green line (<span class="pos">37.1/night</span>) make money. At ₹0, <span class="neg">no store reaches 61.7/night</span>.')

    st.markdown("#### Try Your Own Plan (8-Week Simulator)")
    st.caption("Models all 4 cities (independent of sidebar filters) using the steady ₹25-fee order rate from the control group, so Week 9–10 free-delivery excitement is already removed.")
    sc1, sc2, sc3, sc4 = st.columns(4)
    sim_fee = sc1.slider("Night delivery fee (₹)", 0, 40, 25, 5, key="t2_sim_fee")
    sim_t2_stores = sc2.slider("Night stores in GUR & HYD (each)", 0, 4, 2, 1, key="t2_sim_t2_stores")
    sim_t2_ret = sc3.slider("Orders kept in GUR & HYD (%)", 40, 100, 85, 5, key="t2_sim_t2_ret") if sim_t2_stores in (1, 2, 3) else (100 if sim_t2_stores == 4 else 0)
    sim_mum_stores = sc4.slider("Night stores in Mumbai", 1, 4, 4, 1, key="t2_sim_mum_stores")

    ss_map = data["ue_city_ss"].set_index("city").to_dict("index")
    tot_ord, tot_store, tot_cm_bs = 0.0, 0.0, 0.0
    sim_rows = []
    for city, n_st, ret in [
        ("Bengaluru", 4, 1.0),
        ("Mumbai", sim_mum_stores, 1.0 if sim_mum_stores == 4 else 0.92),
        ("Gurugram", sim_t2_stores, sim_t2_ret / 100.0 if sim_t2_stores > 0 else 0.0),
        ("Hyderabad", sim_t2_stores, sim_t2_ret / 100.0 if sim_t2_stores > 0 else 0.0),
    ]:
        o = ss_map[city]["est_total_orders_at_25"] * ret if n_st > 0 else 0.0
        cm_bs = ss_map[city]["cm_before_store_at_25"] + (sim_fee - 25.0)
        scost = n_st * 56 * NIGHT_STORE_COST
        pnl = o * cm_bs - scost
        tot_ord += o
        tot_store += scost
        tot_cm_bs += o * cm_bs
        sim_rows.append({
            "City": city, "Night Stores": n_st, "Est. 8-Wk Orders": round(o),
            "Orders / Night": round(o / (n_st * 56), 1) if n_st > 0 else 0.0,
            "Fixed Store Cost": scost, "8-Wk Profit": pnl, "Profit / Order": pnl / o if o > 0 else 0.0,
        })
    tot_pnl = tot_cm_bs - tot_store
    be_avg_fee = NIGHT_STORE_COST / (data["summary"]["unit_economics"]["cm_bs_ctrl"] + (sim_fee - 25.0))
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("8-Week Night Profit", fmt_inr(tot_pnl, 0, plus=True), f"{fmt_inr(tot_pnl - (-631513.43), 0, plus=True)} vs today", delta_color="off")
    m2.metric("Yearly Run Rate", fmt_inr(tot_pnl * (365/56), 0, plus=True))
    m3.metric("Open Night Stores", f"{4 + sim_mum_stores + 2*sim_t2_stores} of 16")
    m4.metric("Orders/Night to Break Even", f"{be_avg_fee:.1f}", "All-city avg at this fee", delta_color="off")
    st.dataframe(
        pd.DataFrame(sim_rows).style.format({
            "Est. 8-Wk Orders": "{:,}",
            "Orders / Night": "{:.1f}",
            "Fixed Store Cost": "₹{:,.0f}",
            "8-Wk Profit": lambda v: fmt_inr(v, 0, plus=True),
            "Profit / Order": lambda v: fmt_inr(v, 2, plus=True),
        }),
        use_container_width=True, hide_index=True, key="t2_df_sim",
    )
    chart_note(
        '<b>Note:</b> With Gurugram &amp; Hyderabad cut to 2 stores at <span class="warn">85% orders kept</span>, total profit is <span class="pos">+₹57,140</span> '
        '(because Gurugram loses ₹8,796 and Hyderabad makes ₹2,432). Set GUR &amp; HYD stores to <span class="key">0</span> to see our <span class="pos">+₹63,505 fallback</span> (Bengaluru + Mumbai only). '
        'Only above <span class="pos">86.1% orders kept</span> does running 2 stores in Tier-2 beat pausing both cities.'
    )

    with st.expander("See night promo code impact (NIGHT15) & refund quality note"):
        st.markdown(
            "Night orders get refunded **4.62% of the time** (vs **2.99%** in the day) — even when delivered on time (**4.68%** on-time vs **4.40%** late). "
            "That means the issue is **packing or wrong items at night**, not slow riders."
        )
        st.dataframe(data["ue_promo"][["promo_code", "experiment_group", "orders", "aov", "discount_per_order", "delivery_fee_per_order", "cm_before_store_per_order", "refund_gmv_pct"]].round(2), use_container_width=True, hide_index=True, key="t2_df_promo")

# -----------------------------------------------------------------------------
# TAB 3: FREE DELIVERY TEST (M4)
# -----------------------------------------------------------------------------
with tabs[2]:
    st.caption("Full-dataset A/B test results (all 4 cities, Weeks 9–16). Sidebar filters apply to Overview and Tab 2's waterfall/store chart.")
    story_card(
        "What happened with free night delivery?",
        "The extra orders wore off in 8 weeks — free delivery just gave away fees.",
        'In this A/B test, <span class="key">21,098 customers got ₹0 night delivery</span> and <span class="key">20,902 paid ₹25</span> (all daytime fees stayed ₹15 for both groups). '
        'Over the full 8 weeks, free delivery looked good at first — customers placed '
        '<span class="key">14.85% more night orders</span>. But week by week, the extra orders did not last. '
        'They were <span class="key">36.6% higher in Week 9</span>, then fell every week down to '
        '<span class="neg">−0.03% in Week 16</span> (basically the same as customers paying ₹25). '
        'Free delivery did <span class="neg">not bring in more new night buyers overall</span> '
        '(21.53% vs 21.18%), and it gave away <span class="neg">₹3.94 lakh</span> in fees — losing '
        '<span class="neg">₹14.16 per customer</span>.',
        '<span class="pos">Stop free night delivery now</span> and bring back the <span class="key">₹25 fee</span> for everyone.',
        variant="alert",
    )

    wk_df = data["exp_wk"]
    n1, n2 = st.columns([1.3, 1])
    with n1:
        fig_nov = go.Figure()
        fig_nov.add_trace(go.Scatter(x=wk_df["week_num"], y=wk_df["lift_ci_hi_pct"], mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip"))
        fig_nov.add_trace(go.Scatter(x=wk_df["week_num"], y=wk_df["lift_ci_lo_pct"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(180,35,24,0.14)", name="95% range"))
        fig_nov.add_trace(go.Scatter(
            x=wk_df["week_num"], y=wk_df["lift_pct"], mode="lines+markers+text",
            line=dict(color=RED, width=2.8), marker=dict(size=8),
            text=[f"{v:+.2f}%" if abs(v) < 1 else f"{v:+.1f}%" for v in wk_df["lift_pct"]],
            textposition="top center", name="Extra orders vs ₹25 fee",
        ))
        fig_nov.add_hline(y=0, line_color=INK)
        fig_nov.add_hline(y=14.85, line_dash="dash", line_color=AMBER, annotation_text="8-week average (+14.85%)")
        style_plotly(fig_nov, 360).update_layout(title="Extra Night Orders From Free Delivery, Week by Week", xaxis_title="Week", yaxis_title="Lift vs ₹25 control (%)")
        st.plotly_chart(fig_nov, use_container_width=True, key="t3_chart_nov")
        chart_note('<b>Key takeaway:</b> Extra orders fell from <span class="key">+36.6%</span> in Week 9 straight down to <span class="neg">−0.03%</span> in Week 16.')

    with n2:
        fig_nb = go.Figure()
        fig_nb.add_trace(go.Bar(x=wk_df["week_num"], y=wk_df["treat_new_buyers"], name="Free delivery (₹0)", marker_color=RED))
        fig_nb.add_trace(go.Bar(x=wk_df["week_num"], y=wk_df["control_new_buyers"], name="Normal fee (₹25)", marker_color=BLUE))
        style_plotly(fig_nb, 360).update_layout(barmode="group", title="First-Time Night Buyers Each Week", xaxis_title="Week", yaxis_title="New night buyers", legend=dict(orientation="h", y=1.08))
        st.plotly_chart(fig_nb, use_container_width=True, key="t3_chart_nb")
        chart_note('<b>Key takeaway:</b> Free delivery pulled eager buyers in Weeks 9–10. From <span class="key">Week 11 onward</span>, the ₹25 group brought in <i>more</i> new night buyers every week.')

    novj = data["exp_nov_json"]
    e1, e2, e3, e4 = st.columns(4)
    e1.metric("Was the test split fair?", "Yes (50.2% vs 49.8%)", "SRM p = 0.34", delta_color="off")
    e2.metric("Week 15–16 extra orders", f"+{novj['period_lifts']['W15-W16']['lift_pct']:.1f}%", "Not meaningful (p = 0.23)", delta_color="off")
    e3.metric("Did buyers order more often?", "3.47 vs 3.07 orders", "Early weeks drove the gap", delta_color="off")
    e4.metric("Rider slowdown risk?", "None found", f"Vol/on-time r = {novj['spillover_vol_ontime_corr']:+.3f}", delta_color="off")

    st.markdown("#### Results by City (All 8 Weeks Combined)")
    hte_disp = data["exp_hte"][["city", "treat_orders_per_user", "control_orders_per_user", "lift_pct", "p_value", "treat_conv_pct", "control_conv_pct", "treat_cm_per_user", "control_cm_per_user"]].copy()
    hte_disp.columns = ["City", "Free Orders/User", "₹25 Orders/User", "8-Wk Lift %", "p-value", "Free Buyer %", "₹25 Buyer %", "Free Profit/User", "₹25 Profit/User"]
    st.dataframe(hte_disp.style.format({"Free Orders/User": "{:.4f}", "₹25 Orders/User": "{:.4f}", "8-Wk Lift %": "{:+.1f}%", "p-value": "{:.4f}", "Free Buyer %": "{:.1f}%", "₹25 Buyer %": "{:.1f}%", "Free Profit/User": lambda v: fmt_inr(v, 2, plus=True), "₹25 Profit/User": lambda v: fmt_inr(v, 2, plus=True)}), use_container_width=True, hide_index=True, key="t3_df_hte")
    chart_note('<b>Takeaway:</b> Even where orders rose most (<span class="key">Gurugram +21.9%</span>), free delivery <span class="neg">lost much more money per customer</span> in every single city.')

    with st.expander("Show detailed statistical proof (fairness check, confidence intervals, per-order table & CUPED)"):
        st.markdown("**1. Split fairness (SRM) & starting balance (all |SMD| < 0.03 — well balanced)**")
        b1, b2 = st.columns(2)
        b1.dataframe(data["exp_srm"], use_container_width=True, hide_index=True, key="t3_df_srm")
        b2.dataframe(data["exp_bal"].style.format({"treat_mean": "{:.3f}", "control_mean": "{:.3f}", "diff": "{:+.3f}", "smd": "{:+.4f}", "p_value": "{:.4f}"}), use_container_width=True, hide_index=True, key="t3_df_bal")
        st.markdown("**2. Per-user outcomes with Welch & 2,000-resample Bootstrap 95% confidence intervals**")
        st.dataframe(
            data["exp_itt"][["metric", "treat_mean", "control_mean", "abs_diff", "lift_pct", "ci_95_lo", "ci_95_hi", "boot_ci_95_lo", "boot_ci_95_hi", "p_welch"]].style.format({
                "treat_mean": "{:.4f}", "control_mean": "{:.4f}", "abs_diff": "{:+.4f}", "lift_pct": "{:+.2f}%",
                "ci_95_lo": "{:+.4f}", "ci_95_hi": "{:+.4f}", "boot_ci_95_lo": "{:+.4f}", "boot_ci_95_hi": "{:+.4f}", "p_welch": "{:.3e}",
            }),
            use_container_width=True, hide_index=True, key="t3_df_itt",
        )
        st.markdown("**3. Per-order & repeat-buyer comparison**")
        st.dataframe(data["exp_po"].round(4), use_container_width=True, hide_index=True, key="t3_df_po")
        st.caption(
            f"Weekly decay slope (user-clustered regression): {novj['panel_decay_per_wk']:+.4f} orders/user/wk² (p={novj['panel_decay_p']:.2e}). "
            f"CUPED on day orders cuts variance by {novj['cuped_day_orders']['variance_reduction_pct']:.1f}% and still finds no day-order lift "
            f"({novj['cuped_day_orders']['diff']:+.4f}, p={novj['cuped_day_orders']['p_value']:.3f}). "
            f"Min detectable effect at 80% power: {novj['mde_conversion_pp']:.2f} pp conversion, {novj['mde_night_orders_per_user']:.4f} night orders/user."
        )

# -----------------------------------------------------------------------------
# TAB 4: 12 BUSINESS QUESTIONS
# -----------------------------------------------------------------------------
with tabs[3]:
    st.caption("Verified full-dataset answers from SQLite SQL. Sidebar filters apply to Overview and Tab 2's waterfall/store chart.")
    st.markdown("#### The 12 Business Questions")
    chart_note('All answers use cleaned, delivered orders (<span class="key">316,981 total</span>; <span class="key">173,726 since 28 Sep 2026</span>) and match between SQL and Python. Combined Day + Night profit is <span class="pos">+₹77.13/order</span>; Q6 splits them into Night (<span class="neg">−₹21.52</span>) and Day (<span class="pos">+₹97.17</span>).')
    ans = data["answers"]
    st.dataframe(ans[["q_num", "question", "answer", "notes"]], use_container_width=True, hide_index=True, key="t4_df_ans")
    with st.expander("Inspect or re-run the SQL query for any question"):
        q_sel = st.selectbox("Select question:", [f"Q{r.q_num}: {r.question}" for r in ans.itertuples()], key="t4_q_sel")
        q_num_sel = int(q_sel.split(":")[0][1:])
        row = ans.iloc[q_num_sel - 1]
        st.code(row["sql_query"], language="sql")
        if st.button("Run this SQL query now", key="t4_btn_run_sql"):
            import sqlite3
            conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
            res = pd.read_sql_query(row["sql_query"], conn)
            conn.close()
            st.dataframe(res, use_container_width=True, hide_index=True, key=f"t4_df_sql_res_{q_num_sel}")

# -----------------------------------------------------------------------------
# TAB 5: DATA CLEANUP (M1)
# -----------------------------------------------------------------------------
with tabs[4]:
    st.caption("Full raw-to-clean audit (340,249 → 316,981 orders). Sidebar filters apply to Overview and Tab 2's waterfall/store chart.")
    story_card(
        "Why we cleaned the data before trusting any number",
        "Three hidden data mistakes would have given the wrong answer.",
        'The raw <code>orders.csv</code> file mixes two systems (<code>app</code> in IST and <code>legacy_pos</code> in UTC), repeated records, test QA orders, cancellations, and negative refund rows. '
        'Starting from <span class="key">340,249 raw rows</span>, cleaning leaves <span class="pos">316,981 real delivered orders</span>. '
        'First, a simple duplicate check finds only <span class="warn">1,133 copies</span> — it misses '
        '<span class="neg">2,569 hidden copies</span> caused by city nicknames or different time zones. '
        'Second, <span class="key">102,224 rows</span> are saved in UTC instead of IST, which moves '
        '<span class="neg">8,835 night orders</span> out of the midnight window. '
        'Third, every refund row is stamped <span class="neg">exactly 6 hours later</span> — so filtering refunds by date '
        'mixes up night and day refunds and even creates a fake <span class="neg">57th day (23 Nov)</span>.',
        'Always clean city names and time zones first, remove duplicates by <code>order_id</code>, and link refunds back to their original order.',
        variant="note",
    )
    st.markdown("#### Before vs After: What Goes Wrong Without Proper Cleaning")
    st.dataframe(data["wrong_right"], use_container_width=True, hide_index=True, key="t5_df_wr")
    chart_note('<b>In simple words:</b> Skipping cleanup changes the story — <span class="neg">2,413 double-counted orders</span>, <span class="neg">5,467 missing night orders</span>, <span class="neg">wrong refund rates</span>, and <span class="neg">₹36,800 fake cost</span> on 23 Nov.')
    with st.expander("See full cleaning steps, duplicate types & all 13 city spellings"):
        st.dataframe(data["dq_audit"], use_container_width=True, hide_index=True, key="t5_df_audit")
        d1, d2 = st.columns(2)
        d1.dataframe(data["dq_dup"], use_container_width=True, hide_index=True, key="t5_df_dup")
        d2.dataframe(data["dq_city"], use_container_width=True, hide_index=True, key="t5_df_city")

# -----------------------------------------------------------------------------
# TAB 6: EXTRA STUDIES (BONUS 1 & 2)
# -----------------------------------------------------------------------------
with tabs[5]:
    st.caption("Full-dataset Bonus 1 & 2 studies. Sidebar filters apply to Overview and Tab 2's waterfall/store chart.")
    story_card(
        "Bonus 1 — Do night users also order more during the day?",
        "No clear proof of a daytime habit lift in 8 weeks.",
        'Growth hoped night orders would make customers order more in the daytime too. '
        'We tested this in <span class="key">5 different ways</span> — comparing night users to non-night users, '
        'before vs after launch, and using the random A/B test. Every test sits right near '
        '<span class="warn">zero</span> (the cleanest test shows <span class="warn">+0.033 orders</span> in 8 weeks, '
        'which is too small to prove anything).',
        'Do <span class="neg">not</span> justify night losses by assuming daytime sales will grow.',
        variant="note",
    )
    h_df = data["halo"].iloc[:5]
    fig_halo = go.Figure()
    fig_halo.add_trace(go.Scatter(
        x=h_df["estimate"], y=h_df["method"], mode="markers",
        marker=dict(size=11, color=[MUTED, MUTED, MUTED, BLUE, GREEN]),
        error_x=dict(type="data", symmetric=False, array=h_df["ci_95_hi"] - h_df["estimate"], arrayminus=h_df["estimate"] - h_df["ci_95_lo"]),
    ))
    fig_halo.add_vline(x=0, line_dash="dash", line_color=INK)
    style_plotly(fig_halo, 290).update_layout(title="Change in 8-Week Day Orders per Customer (Lines Cross Zero = No Proven Effect)", xaxis_title="Day orders per customer (95% range)", yaxis_title="")
    st.plotly_chart(fig_halo, use_container_width=True, key="t6_chart_halo")
    chart_note('<b>Note:</b> Every horizontal line crosses the dashed <span class="key">zero line</span>, which means there is <span class="warn">no proven daytime order lift</span>.')
    with st.expander("See all 6 day-halo tests (incl. instrumental variables)"):
        st.dataframe(data["halo"], use_container_width=True, hide_index=True, key="t6_df_halo")

    st.divider()
    story_card(
        "Bonus 2 — Next 4 Weeks of Night Orders (23 Nov – 20 Dec 2026)",
        "Expect about 3,413 night orders per week once the ₹25 fee is back.",
        'After early launch excitement settled down, night orders became very steady across all 7 days of the week. '
        'Our best forecast model (<span class="key">Holt-Winters</span>, only <span class="pos">3.1% error</span> on a 2-week test) '
        'predicts <span class="key">14,157 orders</span> over 4 weeks if nothing changes, or '
        '<span class="pos">13,653 orders</span> (~<span class="pos">488 per night</span>) once everyone pays ₹25.',
        'Plan night staff and store counts around <span class="key">488 orders/night</span>, not the Week 9 launch spike.',
    )
    fc = data["fc_daily"].copy()
    fc["date"] = pd.to_datetime(fc["date"])
    hist = fc[fc["type"] == "actual"]
    fut = fc[fc["type"] == "forecast"]
    fig_fc = go.Figure()
    fig_fc.add_trace(go.Scatter(x=hist["date"], y=hist["actual_orders"], mode="lines", name="Actual (50/50 blend)", line=dict(color=INK, width=2)))
    fig_fc.add_trace(go.Scatter(x=fut["date"], y=fut["bau_hi_95"], mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip"))
    fig_fc.add_trace(go.Scatter(x=fut["date"], y=fut["bau_lo_95"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(181,71,8,0.12)", name="95% range"))
    fig_fc.add_trace(go.Scatter(x=fut["date"], y=fut["bau_hi_80"], mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip"))
    fig_fc.add_trace(go.Scatter(x=fut["date"], y=fut["bau_lo_80"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(181,71,8,0.24)", name="80% range"))
    fig_fc.add_trace(go.Scatter(x=fut["date"], y=fut["forecast_bau"], mode="lines", name="If unchanged", line=dict(color=AMBER, width=2.4)))
    fig_fc.add_trace(go.Scatter(x=fut["date"], y=fut["forecast_policy_25"], mode="lines", name="With ₹25 fee (488/night)", line=dict(color=GREEN, width=2.2, dash="dash")))
    style_plotly(fig_fc, 360).update_layout(title="Daily Night Orders & 4-Week Forecast", xaxis_title="Date", yaxis_title="Night orders per day", legend=dict(orientation="h", y=1.08))
    st.plotly_chart(fig_fc, use_container_width=True, key="t6_chart_fc")
    chart_note('<b>Key takeaway:</b> Orange is the forecast if nothing changes; the <span class="pos">green dashed line (~488/night)</span> is what to staff for once everyone pays ₹25.')
    fc1, fc2 = st.columns(2)
    with fc1:
        st.caption("Forecast model check (last 2 weeks held back)")
        st.dataframe(data["fc_bt"].style.format({"mae": "{:.2f}", "rmse": "{:.2f}", "mape_pct": "{:.2f}%"}), use_container_width=True, hide_index=True, key="t6_df_bt")
    with fc2:
        st.caption("City weekly orders @ ₹25 fee (4 vs 2 night stores)")
        st.dataframe(data["fc_city"].style.format({"bau_orders": "{:,.0f}", "policy_25_orders": "{:,.0f}", "orders_per_store_night_4_pol25": "{:.1f}", "orders_per_store_night_2_pol25": "{:.1f}"}), use_container_width=True, hide_index=True, key="t6_df_fc_city")

# -----------------------------------------------------------------------------
# TAB 7: ASK THE DATA (BONUS 3)
# -----------------------------------------------------------------------------
with tabs[6]:
    story_card(
        "Ask the Data",
        "Ask a plain-English question and get a real SQL answer — no guessing.",
        f'Every question turns into a verified read-only SQL query run on our cleaned database, showing the table, chart, and SQL code. '
        f'<br><span style="color:#667085; font-size:0.84rem;"><b>Topics you can ask:</b> {ask_data.SUPPORTED_TOPICS}.</span>',
        variant="note",
    )
    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    st.markdown("**Quick questions:**")
    btn_cols = st.columns(2)
    picked = None
    for i, sq in enumerate(ask_data.SUGGESTED_QUESTIONS[:8]):
        if btn_cols[i % 2].button(sq, key=f"sq_{i}", use_container_width=True):
            picked = sq

    user_q = st.chat_input("Type a question (e.g., 'Who are the top 10 riders at night?' or 'Compare on-time vs late refunds')...", key="t7_chat_input")
    active_q = user_q or picked

    if active_q:
        st.session_state.chat_history.append(ask_data.ask(active_q, DB_PATH))

    for rev_i, item in enumerate(reversed(st.session_state.chat_history)):
        msg_idx = len(st.session_state.chat_history) - 1 - rev_i
        with st.chat_message("user"):
            st.write(item["question"])
        with st.chat_message("assistant"):
            st.write(item["intro"])
            st.dataframe(item["df"], use_container_width=True, hide_index=True, key=f"t7_chat_df_{msg_idx}")
            spec = item["chart_spec"]
            if spec and spec != "none" and len(item["df"]) > 1:
                ctype, xcol, ycol = spec.split(":")
                if xcol in item["df"].columns and ycol in item["df"].columns:
                    fig_a = px.line(item["df"], x=xcol, y=ycol, markers=True, color_discrete_sequence=[FOREST]) if ctype == "line" else px.bar(item["df"], x=xcol, y=ycol, color_discrete_sequence=[FOREST])
                    style_plotly(fig_a, 270)
                    st.plotly_chart(fig_a, use_container_width=True, key=f"t7_chat_chart_{msg_idx}")
            with st.expander("View SQL query"):
                st.code(item["sql"], language="sql")
