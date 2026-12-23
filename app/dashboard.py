"""
Zippto Night Owl (v1.1) — Executive Interactive Dashboard (Streamlit)

Covers M5 (orders, GMV, AOV, CM/order, repeat rate, on-time %, filtered by
city, hour band, week, and experiment group, with drill-down) plus:
  - Interactive Scenario Planner (delivery fee, hub count, retention %)
  - Experiment & Novelty Readout (M4)
  - 12 Business Questions Explorer with live SQL (M3)
  - Data Quality Audit & Wrong-vs-Right Traps (M1)
  - Bonus 1 (Day Halo) & Bonus 2 (4-Week Demand Forecast)
  - Bonus 3 ("Ask the Data" live SQL chat)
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

st.set_page_config(
    page_title="Zippto Night Owl — Executive Analytics",
    page_icon="🦉",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Sleek executive styling
st.markdown(
    """
    <style>
        .block-container { padding-top: 1.2rem; padding-bottom: 2rem; }
        div[data-testid="stMetric"] {
            background: #F8FAFC;
            border: 1px solid #E2E8F0;
            border-radius: 10px;
            padding: 12px 16px;
        }
        div[data-testid="stMetricLabel"] p { font-size: 0.78rem; color: #475569; font-weight: 600; }
        div[data-testid="stMetricValue"] { font-size: 1.45rem; color: #0F172A; font-weight: 700; }
        .verdict-banner {
            background: linear-gradient(90deg, #0F172A 0%, #1E293B 100%);
            color: #F8FAFC;
            padding: 14px 20px;
            border-radius: 10px;
            margin-bottom: 1rem;
            border-left: 5px solid #F97316;
        }
        .verdict-banner b { color: #FDBA74; }
    </style>
    """,
    unsafe_allow_html=True,
)


@st.cache_resource(show_spinner="Initializing cleaned dataset & SQLite DB...")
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
        sn_p = pd.read_csv(TABLES_DIR / "store_nights.csv")
        sn_p = sn_p.rename(columns={"order_date": "night_date", "night_store_cost": "store_night_cost"})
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
    deliv = pd.read_parquet(TABLES_DIR / "cleaned_delivered.parquet")
    exp = pd.read_csv(ROOT / "experiment_assignment.csv")
    customers = pd.read_csv(ROOT / "customers.csv")
    stores = pd.read_csv(ROOT / "stores.csv")
    return {
        "deliv": deliv,
        "exp": exp,
        "customers": customers,
        "stores": stores,
        "store_nights": pd.read_csv(TABLES_DIR / "store_nights.csv"),
        "answers": pd.read_csv(TABLES_DIR / "12_questions_answers.csv"),
        "dq_audit": pd.read_csv(TABLES_DIR / "dq_audit.csv"),
        "dq_dup": pd.read_csv(TABLES_DIR / "dq_duplicate_breakdown.csv"),
        "dq_city": pd.read_csv(TABLES_DIR / "dq_city_mapping.csv"),
        "wrong_right": pd.read_csv(TABLES_DIR / "wrong_vs_right_comparison.csv"),
        "ue_scenarios": pd.read_csv(TABLES_DIR / "ue_scenarios.csv"),
        "ue_city_ss": pd.read_csv(TABLES_DIR / "ue_city_steady_state_25.csv"),
        "exp_srm": pd.read_csv(TABLES_DIR / "exp_srm.csv"),
        "exp_bal": pd.read_csv(TABLES_DIR / "exp_balance.csv"),
        "exp_itt": pd.read_csv(TABLES_DIR / "exp_outcomes_itt.csv"),
        "exp_po": pd.read_csv(TABLES_DIR / "exp_outcomes_per_order.csv"),
        "exp_wk": pd.read_csv(TABLES_DIR / "exp_weekly_novelty.csv"),
        "exp_hte": pd.read_csv(TABLES_DIR / "exp_city_hte.csv"),
        "exp_nov_json": json.loads((TABLES_DIR / "exp_novelty_regression.json").read_text(encoding="utf-8")),
        "halo": pd.read_csv(TABLES_DIR / "bonus1_halo.csv"),
        "halo_city": pd.read_csv(TABLES_DIR / "bonus1_halo_by_city.csv"),
        "fc_bt": pd.read_csv(TABLES_DIR / "bonus2_backtest.csv"),
        "fc_daily": pd.read_csv(TABLES_DIR / "bonus2_forecast_daily.csv"),
        "fc_city": pd.read_csv(TABLES_DIR / "bonus2_forecast_city.csv"),
        "summary": json.loads((TABLES_DIR / "analytics_summary.json").read_text(encoding="utf-8")),
    }


data = load_data()
deliv_all = data["deliv"]
stores_df = data["stores"]
exp_df = data["exp"]

# Sidebar Filters (M5)
with st.sidebar:
    st.markdown("## 🦉 Zippto Night Owl")
    st.caption("Midnight–4 AM Delivery · 16-Week Analytics")
    st.divider()

    scope = st.radio(
        "Time Window",
        ["Since Launch (W9–W16)", "All 16 Weeks (W1–W16)"],
        index=0,
    )
    min_w = 9 if scope.startswith("Since") else 1
    week_range = st.slider("Week Range", min_value=min_w, max_value=16, value=(min_w, 16))

    cities_all = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
    sel_cities = st.multiselect("City", cities_all, default=cities_all)

    hb_all = ["00-03 Night", "06-11 Morning", "12-16 Afternoon", "17-21 Evening", "22-23 Late Eve"]
    sel_hbs = st.multiselect("Hour Band", hb_all, default=hb_all)

    exp_all = ["free_delivery", "control"]
    sel_exp = st.multiselect("Experiment Group", exp_all, default=exp_all)

    margin_mode = st.selectbox(
        "Margin Formula",
        ["cost_sheet.json (Canonical)", "Sensitivity: Deduct Refunds"],
        index=0,
        help="cost_sheet.json defines Net Revenue = 22% × (GMV − discount) + delivery fee. Sensitivity tests 22% × (GMV − refund − discount) + delivery fee.",
    )
    st.divider()
    st.caption("Night = 00:00–03:59 IST · Launch = 28 Sep 2026\nCleaned delivered orders: 316,981")

# Filtered dataset
if not sel_cities or not sel_hbs or not sel_exp:
    st.warning("Please select at least one City, Hour Band, and Experiment Group in the sidebar.")
    st.stop()

f = deliv_all[
    deliv_all["week_num"].between(week_range[0], week_range[1])
    & deliv_all["city"].isin(sel_cities)
    & deliv_all["hour_band"].isin(sel_hbs)
    & deliv_all["experiment_group"].isin(sel_exp)
].copy()

if f.empty:
    st.warning("No orders match the selected filters.")
    st.stop()

# Dynamically compute fixed store-night cost for selected post-launch weeks & cities
# (Zero-safe: counts ALL night-enabled stores × ALL days in selected post-launch weeks!)
selected_post_weeks = [w for w in range(week_range[0], week_range[1] + 1) if w >= 9]
n_night_stores_sel = int(stores_df[(stores_df["night_enabled"] == True) & (stores_df["city"].isin(sel_cities))].shape[0])
include_night_store = ("00-03 Night" in sel_hbs) and (len(selected_post_weeks) > 0) and (n_night_stores_sel > 0)
# When filtering to a single experiment group, allocate store cost proportionally to night order share (flagged!)
full_store_cost_sel = n_night_stores_sel * len(selected_post_weeks) * 7 * NIGHT_STORE_COST if include_night_store else 0.0
cm_bs_col = "cm_before_store" if margin_mode.startswith("cost_sheet") else "cm_before_store_ex_refund"
cm_order_col = "cm" if margin_mode.startswith("cost_sheet") else "cm_ex_refund"

# Header
st.markdown(
    """
    <div class="verdict-banner">
        <h3 style="margin:0 0 4px 0; color:#FFFFFF;">Zippto Night Owl — CFO Decision Dashboard</h3>
        <div style="font-size:0.92rem; color:#CBD5E1;">
            Verdict: <b>FIX & FOCUS</b> — End free night delivery immediately (lift decayed from <b>+36.6%</b> in W9 to <b>−0.03%</b> in W16),
            scale <b>Bengaluru & Mumbai</b> at ₹25 fee, and consolidate <b>Gurugram & Hyderabad</b> from 4→2 hub stores each.
        </div>
    </div>
    """,
    unsafe_allow_html=True,
)

tabs = st.tabs([
    "📊 Overview & Drill-Down",
    "💰 Unit Economics & Planner",
    "🧪 Experiment & Novelty",
    "📋 12 Business Questions",
    "🧹 Data Quality Audit",
    "🔮 Bonus: Halo & Forecast",
    "💬 Bonus: Ask the Data",
])

# -----------------------------------------------------------------------------
# TAB 1: EXECUTIVE OVERVIEW & DRILL-DOWN
# -----------------------------------------------------------------------------
with tabs[0]:
    n_orders = len(f)
    gross_gmv = f["gmv"].sum()
    net_gmv = f["net_gmv"].sum()
    aov = f["gmv"].mean()
    on_time_pct = 100.0 * f["is_on_time"].mean()
    refund_gmv_pct = 100.0 * f["refund_amount"].sum() / gross_gmv if gross_gmv > 0 else 0.0
    cust_counts = f.groupby("customer_id").size()
    repeat_rate = 100.0 * (cust_counts >= 2).mean() if len(cust_counts) else 0.0

    # Store cost allocation note: use per-order allocated cm column (exact when both groups selected)
    total_cm = f[cm_order_col].sum()
    cm_per_order = total_cm / n_orders

    k1, k2, k3, k4, k5, k6 = st.columns(6)
    k1.metric("Delivered Orders", f"{n_orders:,}", f"{100*f['is_night'].mean():.1f}% night")
    k2.metric("Net GMV", f"₹{net_gmv/1e6:.2f}M", f"Gross ₹{gross_gmv/1e6:.2f}M")
    k3.metric("AOV (GMV)", f"₹{aov:.2f}")
    k4.metric("CM / Order", f"₹{cm_per_order:+.2f}", f"Total ₹{total_cm/1e5:+.2f}L")
    k5.metric("Repeat Rate (≥2)", f"{repeat_rate:.2f}%", f"{len(cust_counts):,} buyers")
    k6.metric("On-Time %", f"{on_time_pct:.2f}%", f"Refund {refund_gmv_pct:.2f}% GMV")

    if len(sel_exp) == 1:
        st.caption(
            f"Note: Single experiment group selected (`{sel_exp[0]}`). Night store fixed cost uses per-order allocation across both groups (shared dark stores)."
        )

    c1, c2 = st.columns([1.25, 1])
    with c1:
        wk = f.groupby(["week_num", "day_part"]).agg(
            orders=("order_id", "count"),
            gmv=("gmv", "sum"),
            cm=(cm_order_col, "mean"),
        ).reset_index()
        fig_wk = px.bar(
            wk,
            x="week_num",
            y="orders",
            color="day_part",
            color_discrete_map={"day": "#94A3B8", "night": "#0284C7"},
            title="Weekly Delivered Orders (Filtered)",
            labels={"week_num": "Week", "orders": "Orders", "day_part": "Day Part"},
            barmode="stack",
        )
        fig_wk.update_layout(height=360, margin=dict(t=45, b=20, l=10, r=10), legend_title_text="")
        st.plotly_chart(fig_wk, use_container_width=True)

    with c2:
        hb_order = ["00-03 Night", "06-11 Morning", "12-16 Afternoon", "17-21 Evening", "22-23 Late Eve"]
        piv = f.pivot_table(index="city", columns="hour_band", values=cm_order_col, aggfunc="mean")
        piv = piv.reindex(index=[c for c in cities_all if c in piv.index], columns=[h for h in hb_order if h in piv.columns])
        fig_hm = px.imshow(
            piv,
            text_auto=".1f",
            color_continuous_scale="RdYlGn",
            zmin=-55,
            zmax=105,
            aspect="auto",
            title="CM per Order (₹) — City × Hour Band",
        )
        fig_hm.update_layout(height=360, margin=dict(t=45, b=20, l=10, r=10), coloraxis_colorbar_title="₹/ord")
        st.plotly_chart(fig_hm, use_container_width=True)

    st.markdown("#### Interactive Drill-Down")
    drill_level = st.radio(
        "Drill down by:",
        ["City", "Store", "Hour (IST)", "City → Store → Day Part"],
        horizontal=True,
    )
    gcols = {
        "City": ["city"],
        "Store": ["city", "store_id", "night_enabled"],
        "Hour (IST)": ["hour", "day_part"],
        "City → Store → Day Part": ["city", "store_id", "day_part"],
    }[drill_level]
    dd = (
        f.groupby(gcols)
        .agg(
            orders=("order_id", "count"),
            gross_gmv=("gmv", "sum"),
            net_gmv=("net_gmv", "sum"),
            aov=("gmv", "mean"),
            delivery_fee=("delivery_fee", "mean"),
            cm_before_store=(cm_bs_col, "mean"),
            store_cost_ord=("night_store_cost_alloc", "mean"),
            cm_per_order=(cm_order_col, "mean"),
            total_cm=(cm_order_col, "sum"),
            on_time_pct=("is_on_time", lambda s: 100.0 * s.mean()),
            refund_gmv_pct=("refund_amount", lambda s: 100.0 * s.sum()),
        )
        .reset_index()
    )
    dd["refund_gmv_pct"] = dd["refund_gmv_pct"] / dd["gross_gmv"]
    st.dataframe(
        dd.style.format({
            "gross_gmv": "₹{:,.0f}", "net_gmv": "₹{:,.0f}", "aov": "₹{:.2f}",
            "delivery_fee": "₹{:.2f}", "cm_before_store": "₹{:.2f}",
            "store_cost_ord": "₹{:.2f}", "cm_per_order": "₹{:+.2f}",
            "total_cm": "₹{:+,.0f}", "on_time_pct": "{:.2f}%", "refund_gmv_pct": "{:.2f}%",
        }),
        use_container_width=True,
        hide_index=True,
    )

# -----------------------------------------------------------------------------
# TAB 2: UNIT ECONOMICS & SCENARIO PLANNER
# -----------------------------------------------------------------------------
with tabs[1]:
    c1, c2 = st.columns([1.2, 1])
    with c1:
        wf_dp = st.radio("Waterfall Slice (using current filters):", ["Night Orders Only", "Day Orders Only", "All Filtered Orders"], horizontal=True)
        wdf = f[f["is_night"] == 1] if wf_dp.startswith("Night") else (f[f["is_night"] == 0] if wf_dp.startswith("Day") else f)
        if wdf.empty:
            st.info("No orders in this slice with current filters.")
        else:
            gm_gross = 0.22 * wdf["gmv"].mean()
            disc_drag = -0.22 * wdf["discount"].mean()
            ref_drag = -0.22 * wdf["refund_amount"].mean() if margin_mode.startswith("Sensitivity") else 0.0
            fee = wdf["delivery_fee"].mean()
            rider = -wdf["rider_cost_per_order"].mean()
            pkg = -wdf["packaging_cost"].mean()
            store = -wdf["night_store_cost_alloc"].mean()
            cm_val = wdf[cm_order_col].mean()

            xs = ["22% Gross Margin", "Promo Drag"]
            ys = [gm_gross, disc_drag]
            meas = ["absolute", "relative"]
            if margin_mode.startswith("Sensitivity"):
                xs.append("Refund Margin Drag")
                ys.append(ref_drag)
                meas.append("relative")
            xs += ["Delivery Fee", "Rider Cost", "Packaging", "Night Store Cost", "CM / Order"]
            ys += [fee, rider, pkg, store, cm_val]
            meas += ["relative", "relative", "relative", "relative", "total"]

            fig_wf = go.Figure(
                go.Waterfall(
                    x=xs, y=ys, measure=meas,
                    text=[f"₹{v:+.2f}" if i not in (0,) else f"₹{v:.2f}" for i, v in enumerate(ys)],
                    textposition="outside",
                    increasing=dict(marker=dict(color="#059669")),
                    decreasing=dict(marker=dict(color="#DC2626")),
                    totals=dict(marker=dict(color="#059669" if cm_val >= 0 else "#DC2626")),
                )
            )
            fig_wf.update_layout(title=f"Contribution Margin Waterfall — {wf_dp} (n={len(wdf):,})", height=410, yaxis_title="₹ / order", margin=dict(t=45, b=30))
            st.plotly_chart(fig_wf, use_container_width=True)

    with c2:
        st_night = deliv_all[(deliv_all["since_launch"] == 1) & (deliv_all["is_night"] == 1) & (deliv_all["city"].isin(sel_cities))]
        st_agg = st_night.groupby(["city", "store_id"]).agg(
            orders=("order_id", "count"),
            orders_per_night=("order_id", lambda s: len(s) / 56.0),
            cm_per_order=(cm_order_col, "mean"),
            aov=("gmv", "mean"),
        ).reset_index()
        fig_sc = px.scatter(
            st_agg,
            x="orders_per_night",
            y="cm_per_order",
            color="city",
            hover_name="store_id",
            size="orders",
            color_discrete_map={"Bengaluru": "#059669", "Mumbai": "#0284C7", "Gurugram": "#F59E0B", "Hyderabad": "#DC2626"},
            title="Night Store Density vs Margin (16 Stores, 50% Free Blend)",
            labels={"orders_per_night": "Orders / store-night", "cm_per_order": "CM / order (₹)"},
        )
        fig_sc.add_hline(y=0, line_dash="solid", line_color="#0F172A")
        fig_sc.add_vline(x=37.1, line_dash="dash", line_color="#059669", annotation_text="BE @ ₹25 (37.1)", annotation_position="top right")
        fig_sc.add_vline(x=61.7, line_dash="dot", line_color="#DC2626", annotation_text="BE @ ₹0 (61.7)", annotation_position="bottom right")
        fig_sc.update_layout(height=410, margin=dict(t=45, b=30))
        st.plotly_chart(fig_sc, use_container_width=True)

    st.markdown("#### Interactive Night Owl Turnaround Simulator (Control Steady-State @ Post-Novelty Demand)")
    sc1, sc2, sc3, sc4 = st.columns(4)
    sim_fee = sc1.slider("Night Delivery Fee (₹)", 0, 40, 25, 5)
    sim_t2_stores = sc2.slider("Night Stores in GUR & HYD (each)", 0, 4, 2, 1)
    sim_t2_ret = sc3.slider("Tier-2 Demand Retention (%)", 40, 100, 85, 5) if sim_t2_stores in (1, 2, 3) else (100 if sim_t2_stores == 4 else 0)
    sim_mum_stores = sc4.slider("Night Stores in Mumbai", 1, 4, 4, 1)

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
            "City": city, "Night Stores": n_st, "Est. 8-wk Orders": round(o),
            "Orders / Store-Night": round(o / (n_st * 56), 1) if n_st > 0 else 0.0,
            "Fixed Store Cost": scost, "8-wk Night CM": pnl,
            "CM / Order": pnl / o if o > 0 else 0.0,
        })
    tot_pnl = tot_cm_bs - tot_store
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Simulated 8-wk CM", f"₹{tot_pnl:+,.0f}", f"{tot_pnl - (-631513.43):+,.0f} vs Status Quo")
    m2.metric("Annualized CM", f"₹{tot_pnl * (365/56):+,.0f}")
    m3.metric("Total Night Stores", f"{4 + sim_mum_stores + 2*sim_t2_stores} / 16")
    m4.metric("Break-even Ord / Store-Night", f"{NIGHT_STORE_COST / (ss_map['Bengaluru']['cm_before_store_at_25'] + (sim_fee - 25.0)):.1f}")
    st.dataframe(pd.DataFrame(sim_rows).style.format({"Fixed Store Cost": "₹{:,.0f}", "8-wk Night CM": "₹{:+,.0f}", "CM / Order": "₹{:+.2f}"}), use_container_width=True, hide_index=True)
    st.caption("Disclaimer: Fee elasticity above/below ₹25 is not observed in the experiment; ₹25 uses actual control-group run rate.")

# -----------------------------------------------------------------------------
# TAB 3: EXPERIMENT & NOVELTY READOUT
# -----------------------------------------------------------------------------
with tabs[2]:
    st.markdown("#### Randomization Checks (SRM & Pre-Launch Covariate Balance)")
    b1, b2 = st.columns(2)
    with b1:
        st.dataframe(data["exp_srm"], use_container_width=True, hide_index=True)
    with b2:
        st.dataframe(
            data["exp_bal"].style.format({"treat_mean": "{:.3f}", "control_mean": "{:.3f}", "diff": "{:+.3f}", "smd": "{:+.4f}", "p_value": "{:.4f}"}),
            use_container_width=True, hide_index=True,
        )

    wk_df = data["exp_wk"]
    n1, n2 = st.columns([1.3, 1])
    with n1:
        fig_nov = go.Figure()
        fig_nov.add_trace(go.Scatter(
            x=wk_df["week_num"], y=wk_df["lift_ci_hi_pct"], mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip"
        ))
        fig_nov.add_trace(go.Scatter(
            x=wk_df["week_num"], y=wk_df["lift_ci_lo_pct"], mode="lines", line=dict(width=0), fill="tonexty",
            fillcolor="rgba(234,88,12,0.18)", name="95% CI"
        ))
        fig_nov.add_trace(go.Scatter(
            x=wk_df["week_num"], y=wk_df["lift_pct"], mode="lines+markers+text",
            line=dict(color="#EA580C", width=3), marker=dict(size=8),
            text=[f"{v:+.1f}%" for v in wk_df["lift_pct"]], textposition="top center",
            name="Weekly Lift (%)"
        ))
        fig_nov.add_hline(y=0, line_color="#0F172A")
        fig_nov.add_hline(y=14.85, line_dash="dash", line_color="#F59E0B", annotation_text="Pooled 8-wk headline (+14.85%)")
        fig_nov.update_layout(title="Novelty Decay: Weekly Night Orders/User Lift vs Control (%)", xaxis_title="Week", yaxis_title="Lift (%)", height=380)
        st.plotly_chart(fig_nov, use_container_width=True)

    with n2:
        fig_nb = go.Figure()
        fig_nb.add_trace(go.Bar(x=wk_df["week_num"], y=wk_df["treat_new_buyers"], name="free_delivery", marker_color="#EA580C"))
        fig_nb.add_trace(go.Bar(x=wk_df["week_num"], y=wk_df["control_new_buyers"], name="control", marker_color="#0284C7"))
        fig_nb.update_layout(barmode="group", title="Pull-Forward Proof: First-Time Night Buyers / Week", xaxis_title="Week", yaxis_title="New Night Buyers", height=380)
        st.plotly_chart(fig_nb, use_container_width=True)

    st.markdown("#### Pooled User-Level ITT Outcomes (Welch & 2,000-Draw Bootstrap 95% CIs)")
    st.dataframe(
        data["exp_itt"][["metric", "treat_mean", "control_mean", "abs_diff", "lift_pct", "ci_95_lo", "ci_95_hi", "boot_ci_95_lo", "boot_ci_95_hi", "p_welch"]].style.format({
            "treat_mean": "{:.4f}", "control_mean": "{:.4f}", "abs_diff": "{:+.4f}", "lift_pct": "{:+.2f}%",
            "ci_95_lo": "{:+.4f}", "ci_95_hi": "{:+.4f}", "boot_ci_95_lo": "{:+.4f}", "boot_ci_95_hi": "{:+.4f}", "p_welch": "{:.3e}",
        }),
        use_container_width=True, hide_index=True,
    )
    novj = data["exp_nov_json"]
    st.info(
        f"**Panel Regression (`orders ~ treat × week_idx`, user-clustered SEs):** "
        f"Launch lift = **{novj['panel_treat_w9']:+.4f}/user/wk** (`p={novj['panel_treat_w9_p']:.2e}`), "
        f"Decay = **{novj['panel_decay_per_wk']:+.4f}/user/wk²** (`p={novj['panel_decay_p']:.2e}`), "
        f"Control trend = **{novj['panel_ctrl_slope_per_wk']:+.4f}** (`p={novj['panel_ctrl_slope_p']:.3f}`, flat). "
        f"W15–W16 pooled lift = **+{novj['period_lifts']['W15-W16']['lift_pct']:.2f}%** (`p={novj['period_lifts']['W15-W16']['p_value']:.3f}`, NS)."
    )

# -----------------------------------------------------------------------------
# TAB 4: 12 BUSINESS QUESTIONS EXPLORER
# -----------------------------------------------------------------------------
with tabs[3]:
    st.markdown("#### All 12 Mandatory Business Questions — Verified SQL vs Pandas")
    ans = data["answers"]
    st.dataframe(ans[["q_num", "question", "answer", "notes"]], use_container_width=True, hide_index=True)
    st.markdown("#### Inspect & Re-Run Exact SQL Query")
    q_sel = st.selectbox("Select question:", [f"Q{r.q_num}: {r.question}" for r in ans.itertuples()])
    q_idx = int(q_sel.split(":")[0][1:]) - 1
    row = ans.iloc[q_idx]
    st.code(row["sql_query"], language="sql")
    if st.button("▶ Run this SQL live on outputs/zippto.db"):
        import sqlite3
        conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
        res = pd.read_sql_query(row["sql_query"], conn)
        conn.close()
        st.dataframe(res, use_container_width=True, hide_index=True)

# -----------------------------------------------------------------------------
# TAB 5: DATA QUALITY AUDIT
# -----------------------------------------------------------------------------
with tabs[4]:
    st.markdown("#### Cleaning Waterfall & Every Planted Issue (M1)")
    st.dataframe(data["dq_audit"], use_container_width=True, hide_index=True)
    d1, d2 = st.columns(2)
    with d1:
        st.markdown("##### Duplicate Order Pair Breakdown (3,702 Pairs)")
        st.dataframe(data["dq_dup"], use_container_width=True, hide_index=True)
    with d2:
        st.markdown("##### 13 Raw City Spellings → 4 Canonical Cities")
        st.dataframe(data["dq_city"], use_container_width=True, hide_index=True)
    st.markdown("#### Naive Pipeline Bugs vs Cleaned Truth (Proof for M1 & M7)")
    st.dataframe(data["wrong_right"], use_container_width=True, hide_index=True)

# -----------------------------------------------------------------------------
# TAB 6: BONUS 1 (DAY HALO) & BONUS 2 (4-WEEK FORECAST)
# -----------------------------------------------------------------------------
with tabs[5]:
    st.markdown("#### Bonus 1: Do Night Users Order More During the Day Too?")
    h_df = data["halo"].iloc[:5]
    fig_halo = go.Figure()
    fig_halo.add_trace(go.Scatter(
        x=h_df["estimate"], y=h_df["method"], mode="markers",
        marker=dict(size=12, color=["#64748B", "#64748B", "#64748B", "#0284C7", "#059669"]),
        error_x=dict(type="data", symmetric=False, array=h_df["ci_95_hi"] - h_df["estimate"], arrayminus=h_df["estimate"] - h_df["ci_95_lo"]),
        name="Effect (95% CI)",
    ))
    fig_halo.add_vline(x=0, line_dash="dash", line_color="#0F172A")
    fig_halo.update_layout(height=320, xaxis_title="Effect on 8-week day orders per user", margin=dict(t=20, b=30))
    st.plotly_chart(fig_halo, use_container_width=True)
    st.dataframe(data["halo"], use_container_width=True, hide_index=True)

    st.divider()
    st.markdown("#### Bonus 2: 4-Week Night Demand Forecast (Weeks 17–20: Nov 23 – Dec 20, 2026)")
    fc = data["fc_daily"].copy()
    fc["date"] = pd.to_datetime(fc["date"])
    hist = fc[fc["type"] == "actual"]
    fut = fc[fc["type"] == "forecast"]

    fig_fc = go.Figure()
    fig_fc.add_trace(go.Scatter(x=hist["date"], y=hist["actual_orders"], mode="lines", name="Actual (50/50 blend)", line=dict(color="#0F172A", width=2)))
    fig_fc.add_trace(go.Scatter(x=hist["date"], y=hist["control_scaled_actual"], mode="lines", name="Control scaled (₹25 eq.)", line=dict(color="#0284C7", width=1.4, dash="dot")))
    fig_fc.add_trace(go.Scatter(x=fut["date"], y=fut["bau_hi_95"], mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip"))
    fig_fc.add_trace(go.Scatter(x=fut["date"], y=fut["bau_lo_95"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(234,88,12,0.14)", name="95% PI"))
    fig_fc.add_trace(go.Scatter(x=fut["date"], y=fut["bau_hi_80"], mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip"))
    fig_fc.add_trace(go.Scatter(x=fut["date"], y=fut["bau_lo_80"], mode="lines", line=dict(width=0), fill="tonexty", fillcolor="rgba(234,88,12,0.28)", name="80% PI"))
    fig_fc.add_trace(go.Scatter(x=fut["date"], y=fut["forecast_bau"], mode="lines", name="BAU Forecast", line=dict(color="#EA580C", width=2.5)))
    fig_fc.add_trace(go.Scatter(x=fut["date"], y=fut["forecast_policy_25"], mode="lines", name="Policy Forecast (₹25 fee)", line=dict(color="#059669", width=2.2, dash="dash")))
    fig_fc.update_layout(height=400, xaxis_title="Date", yaxis_title="Night Orders / Day", margin=dict(t=25, b=30))
    st.plotly_chart(fig_fc, use_container_width=True)

    fc1, fc2 = st.columns(2)
    with fc1:
        st.markdown("##### Backtest Scoreboard (W15–W16 Holdout)")
        st.dataframe(data["fc_bt"].style.format({"mae": "{:.2f}", "rmse": "{:.2f}", "mape_pct": "{:.2f}%"}), use_container_width=True, hide_index=True)
    with fc2:
        st.markdown("##### City Weekly Forecast (₹25 Fee Steady-State)")
        st.dataframe(
            data["fc_city"].style.format({"bau_orders": "{:,.0f}", "policy_25_orders": "{:,.0f}", "orders_per_store_night_4_pol25": "{:.1f}", "orders_per_store_night_2_pol25": "{:.1f}"}),
            use_container_width=True, hide_index=True,
        )

# -----------------------------------------------------------------------------
# TAB 7: BONUS 3 ("ASK THE DATA" LIVE SQL CHAT)
# -----------------------------------------------------------------------------
with tabs[6]:
    st.markdown("#### Bonus 3: Ask the Data (Deterministic NL → Verified SQLite Query)")
    st.caption("Zero hallucinations: every question compiles to real SQL, executes read-only on `outputs/zippto.db`, and displays the exact query, table, and chart.")

    if "chat_history" not in st.session_state:
        st.session_state.chat_history = []

    st.markdown("**Try a quick question:**")
    btn_cols = st.columns(2)
    picked = None
    for i, sq in enumerate(ask_data.SUGGESTED_QUESTIONS[:6]):
        if btn_cols[i % 2].button(sq, key=f"sq_{i}", use_container_width=True):
            picked = sq

    user_q = st.chat_input("Ask about Zippto Night Owl (e.g., 'Show store economics in Gurugram' or 'Weekly experiment lift')...")
    active_q = user_q or picked

    if active_q:
        res = ask_data.ask(active_q, DB_PATH)
        st.session_state.chat_history.append(res)

    for item in reversed(st.session_state.chat_history):
        with st.chat_message("user"):
            st.write(item["question"])
        with st.chat_message("assistant"):
            st.write(item["intro"])
            st.dataframe(item["df"], use_container_width=True, hide_index=True)
            spec = item["chart_spec"]
            if spec and spec != "none" and len(item["df"]) > 1:
                ctype, xcol, ycol = spec.split(":")
                if xcol in item["df"].columns and ycol in item["df"].columns:
                    if ctype == "line":
                        fig_a = px.line(item["df"], x=xcol, y=ycol, markers=True)
                    else:
                        fig_a = px.bar(item["df"], x=xcol, y=ycol)
                    fig_a.update_layout(height=280, margin=dict(t=15, b=20))
                    st.plotly_chart(fig_a, use_container_width=True)
            with st.expander("View exact SQL executed"):
                st.code(item["sql"], language="sql")
