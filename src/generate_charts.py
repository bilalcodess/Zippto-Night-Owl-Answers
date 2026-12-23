"""
Zippto Night Owl (v1.1) - Publication-Grade Executive Charts Generator.

Produces 11 cohesive, high-DPI PNG charts in outputs/charts/ for the report,
CFO memo, notebook, and Streamlit README previews.
"""

from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
TABLES_DIR = ROOT / "outputs" / "tables"
CHARTS_DIR = ROOT / "outputs" / "charts"

# Cohesive executive palette
NAVY = "#0F172A"
SLATE = "#475569"
LIGHT_SLATE = "#94A3B8"
GRID = "#E2E8F0"
BG = "#FFFFFF"
CORAL = "#EA580C"
AMBER = "#F59E0B"
TEAL = "#0284C7"
INDIGO = "#4F46E5"
EMERALD = "#059669"
CRIMSON = "#DC2626"
SOFT_BG = "#F8FAFC"

plt.rcParams.update(
    {
        "font.family": "DejaVu Sans",
        "font.size": 10,
        "axes.titlesize": 13,
        "axes.titleweight": "bold",
        "axes.titlecolor": NAVY,
        "axes.labelsize": 10,
        "axes.labelcolor": SLATE,
        "axes.edgecolor": GRID,
        "axes.linewidth": 0.8,
        "axes.grid": True,
        "grid.color": GRID,
        "grid.linewidth": 0.6,
        "grid.alpha": 0.8,
        "xtick.color": SLATE,
        "ytick.color": SLATE,
        "figure.facecolor": BG,
        "axes.facecolor": BG,
        "savefig.dpi": 200,
        "savefig.bbox": "tight",
    }
)


def despine(ax: plt.Axes) -> None:
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)


def chart_01_dq_waterfall() -> None:
    dup_df = pd.read_csv(TABLES_DIR / "dq_duplicate_breakdown.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.2), gridspec_kw={"width_ratios": [1.35, 1]})
    fig.patch.set_facecolor(BG)

    # Left: waterfall from 340,249 raw to 316,981 delivered
    labels = ["Raw\nrows", "Duplicate\norder_ids", "Test\norders", "Cancelled\norders", "Refund\nrows*", "Cleaned\ndelivered"]
    vals = [340249, -3702, -900, -8661, -10005, 316981]
    bottoms = [0, 336547, 335647, 326986, 316981, 0]
    heights = [340249, 3702, 900, 8661, 10005, 316981]
    colors = [NAVY, CRIMSON, AMBER, LIGHT_SLATE, TEAL, EMERALD]

    x = np.arange(len(labels))
    bars = ax1.bar(x, heights, bottom=bottoms, color=colors, width=0.62, zorder=3, edgecolor="white")
    for i, (b, h, v) in enumerate(zip(bottoms, heights, vals)):
        txt = f"{v:,}" if i in (0, 5) else f"{v:,}"
        y = b + h + 2800 if i in (0, 5) else b + h + 2200
        ax1.text(i, y, txt, ha="center", va="bottom", fontsize=8.8, fontweight="bold", color=NAVY)
    ax1.set_xticks(x)
    ax1.set_xticklabels(labels, fontsize=9)
    ax1.set_ylim(290000, 355000)
    ax1.yaxis.set_major_formatter(mtick.StrMethodFormatter("{x:,.0f}"))
    ax1.set_ylabel("Row count (zoomed axis)")
    ax1.set_title("Order Cleaning Waterfall (23,268 Non-Delivered/Extra Rows)", loc="left", pad=12)
    ax1.grid(axis="x", visible=False)
    despine(ax1)
    ax1.text(0.0, -0.17, "*10,005 refund rows are NOT deleted — they are linked to parent delivered orders by order_id.", transform=ax1.transAxes, fontsize=7.8, color=SLATE)

    # Right: duplicate types breakdown
    labels_d = [
        "Exact full-row\n(caught by naive dedup)",
        "City spelling variant\n(e.g. Mumbai/Bombay)",
        "Cross-system\n(app IST vs POS UTC)",
        "Both UTC/IST +\ncity variant",
    ]
    cnts = dup_df["duplicate_pairs"].tolist()
    d_colors = [LIGHT_SLATE, CORAL, INDIGO, CRIMSON]
    y_pos = np.arange(len(labels_d))[::-1]
    ax2.barh(y_pos, cnts, color=d_colors, height=0.58, zorder=3)
    total_d = sum(cnts)
    for y, c in zip(y_pos, cnts):
        ax2.text(c + 22, y, f"{c:,}  ({c/total_d*100:.1f}%)", va="center", fontsize=9, fontweight="bold", color=NAVY)
    ax2.set_yticks(y_pos)
    ax2.set_yticklabels(labels_d, fontsize=8.8)
    ax2.set_xlim(0, 1580)
    ax2.set_xlabel("Duplicate order_id pairs removed")
    ax2.set_title("Why Naive drop_duplicates() Fails (3,702 Pairs)", loc="left", pad=12)
    ax2.grid(axis="y", visible=False)
    despine(ax2)

    fig.suptitle("M1 Data Quality: Cleaning Audit & Hidden Cross-System Duplicates", fontsize=14.5, fontweight="bold", color=NAVY, x=0.04, ha="left", y=1.03)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "01_dq_waterfall.png")
    plt.close(fig)


def chart_02_utc_and_refund_traps() -> None:
    deliv = pd.read_parquet(TABLES_DIR / "cleaned_delivered.parquet")
    sl = deliv[deliv["since_launch"] == 1].copy()
    sl["raw_ts"] = pd.to_datetime(sl["created_at"].str.replace("Z", "", regex=False).str.replace("T", " ", regex=False))
    sl["raw_hour"] = sl["raw_ts"].dt.hour

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.5, 5.0))

    # Left: Hourly distribution IST (right) vs Raw mixed UTC/IST (wrong)
    hrs = np.arange(24)
    ist_cnt = sl["hour"].value_counts().reindex(hrs, fill_value=0)
    raw_cnt = sl["raw_hour"].value_counts().reindex(hrs, fill_value=0)
    ax1.axvspan(-0.4, 3.4, color="#DBEAFE", alpha=0.55, label="Night window (00–03 IST)")
    ax1.plot(hrs, ist_cnt.values, color=NAVY, lw=2.4, marker="o", ms=4, label="Cleaned IST timestamps (Correct)")
    ax1.plot(hrs, raw_cnt.values, color=CRIMSON, lw=2.0, ls="--", marker="s", ms=3.5, label="Unconverted mixed UTC+IST (Wrong)")
    ax1.annotate("8,835 true night\norders missing!", xy=(0, raw_cnt[0]), xytext=(2.8, 12700),
                 arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=1.2), fontsize=8.5, fontweight="bold", color=CRIMSON)
    ax1.annotate("Ghost orders at\n04–05 UTC!", xy=(4, raw_cnt[4]), xytext=(5.5, 1100),
                 arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=1.2), fontsize=8.3, color=CRIMSON)
    ax1.set_xticks(range(0, 24, 2))
    ax1.set_xlabel("Hour of day")
    ax1.set_ylabel("Delivered orders (since launch)")
    ax1.yaxis.set_major_formatter(mtick.StrMethodFormatter("{x:,.0f}"))
    ax1.set_title("Trap A: Mixed UTC Timestamps Corrupt Night Window", loc="left", pad=10)
    ax1.legend(loc="upper right", fontsize=8, frameon=True, facecolor="white")
    despine(ax1)

    # Right: Refund rate inversion (+6h lag)
    cats = ["Night\n(00–03 IST)", "Day\n(06–23 IST)"]
    correct_vals = [2.72, 1.81]
    # Wrong: refund filtered by its own created_at timestamp
    raw_ref_wrong = [3.71, 1.64]  # computed from exact DB check below for safety
    # Compute dynamically from cleaned parquet? Need refunded rows -> compute from sqlite!
    import sqlite3
    conn = sqlite3.connect(ROOT / "outputs" / "zippto.db")
    wr = pd.read_sql_query("""
        SELECT CASE WHEN CAST(STRFTIME('%H', created_at_ist) AS INT) IN (0,1,2,3) THEN 'night' ELSE 'day' END AS dp,
               SUM(-gmv) AS ref_gmv
        FROM orders_clean
        WHERE status='REFUNDED' AND created_at_ist >= '2026-09-28 00:00:00'
        GROUP BY dp
    """, conn).set_index("dp")["ref_gmv"]
    conn.close()
    gmv_dp = sl.groupby("day_part")["gmv"].sum()
    ref_dp = sl.groupby("day_part")["refund_amount"].sum()
    correct_vals = [100 * ref_dp["night"] / gmv_dp["night"], 100 * ref_dp["day"] / gmv_dp["day"]]
    raw_ref_wrong = [100 * wr["night"] / gmv_dp["night"], 100 * wr["day"] / gmv_dp["day"]]

    x = np.arange(2)
    w = 0.34
    b1 = ax2.bar(x - w / 2, raw_ref_wrong, width=w, color=CRIMSON, alpha=0.85, label="Filtered by refund created_at (+6h lag, Wrong)", zorder=3)
    b2 = ax2.bar(x + w / 2, correct_vals, width=w, color=EMERALD, label="Linked to parent order_id (Correct)", zorder=3)
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width() / 2, h + 0.08, f"{h:.2f}%", ha="center", va="bottom", fontsize=9.5, fontweight="bold", color=NAVY)
    ax2.set_xticks(x)
    ax2.set_xticklabels(cats, fontsize=10)
    ax2.set_ylim(0, 4.6)
    ax2.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=1))
    ax2.set_ylabel("Refunded GMV as % of Gross GMV")
    ax2.set_title("Trap B: Every Refund Is Stamped +6h After Its Order", loc="left", pad=10)
    ax2.legend(loc="upper right", fontsize=8, frameon=True, facecolor="white")
    ax2.grid(axis="x", visible=False)
    ax2.text(0.5, 0.03, "All 1,357 night-order refunds arrive 06–10 IST;\n2,946 evening refunds arrive 00–04 IST!",
             transform=ax2.transAxes, ha="center", va="bottom", fontsize=8.3, color=SLATE,
             bbox=dict(boxstyle="round,pad=0.35", facecolor=SOFT_BG, edgecolor=GRID))
    despine(ax2)

    fig.suptitle("Two Silent Timestamp Traps That Flip Night Owl Conclusions", fontsize=14.5, fontweight="bold", color=NAVY, x=0.04, ha="left", y=1.03)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "02_utc_and_refund_traps.png")
    plt.close(fig)


def chart_03_margin_waterfall() -> None:
    ue = pd.read_csv(TABLES_DIR / "ue_city_daypart.csv")
    deliv = pd.read_parquet(TABLES_DIR / "cleaned_delivered.parquet")
    sl = deliv[deliv["since_launch"] == 1]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.4), sharey=True)
    for ax, dp, title in [(ax1, "night", "Night Orders (00–03 IST, n=29,343)\nAOV: ₹475.08  |  GMV margin: 22%"),
                          (ax2, "day", "Day Orders (06–23 IST, n=144,383)\nAOV: ₹575.30  |  GMV margin: 22%")]:
        sub = sl[sl["day_part"] == dp]
        gm_gross = 0.22 * sub["gmv"].mean()
        disc_drag = -0.22 * sub["discount"].mean()
        fee = sub["delivery_fee"].mean()
        rider = -sub["rider_cost_per_order"].mean()
        pkg = -sub["packaging_cost"].mean()
        store = -sub["night_store_cost_alloc"].mean()
        cm = sub["cm"].mean()

        steps = ["22% Gross\nMargin", "Promo\nDrag", "Delivery\nFee", "Rider\nCost", "Pack-\naging", "Night\nStore", "CM /\nOrder"]
        changes = [gm_gross, disc_drag, fee, rider, pkg, store, cm]
        bottoms = [0.0]
        running = gm_gross
        for c in changes[1:-1]:
            if c >= 0:
                bottoms.append(running)
                running += c
            else:
                running += c
                bottoms.append(running)
        bottoms.append(0.0 if cm >= 0 else cm)
        heights = [abs(c) for c in changes]
        colors = [TEAL, AMBER, EMERALD, CRIMSON, "#F97316", "#991B1B", EMERALD if cm >= 0 else CRIMSON]

        x = np.arange(len(steps))
        ax.bar(x, heights, bottom=bottoms, color=colors, width=0.62, zorder=3, edgecolor="white")
        ax.axhline(0, color=NAVY, lw=1.0, zorder=4)
        for i, (b, h, c) in enumerate(zip(bottoms, heights, changes)):
            if c == 0:
                lbl = "₹0.00"
            elif i == 0:
                lbl = f"₹{c:.2f}"
            elif c > 0:
                lbl = f"+₹{c:.2f}"
            else:
                lbl = f"−₹{abs(c):.2f}"
            if c >= 0 or (i == 6 and c >= 0):
                ax.text(i, b + h + 3.0, lbl, ha="center", va="bottom", fontsize=8.4, fontweight="bold", color=NAVY)
            else:
                ax.text(i, b - 3.5, lbl, ha="center", va="top", fontsize=8.4, fontweight="bold", color=CRIMSON)
        ax.set_xticks(x)
        ax.set_xticklabels(steps, fontsize=8.7)
        ax.set_title(title, loc="left", pad=10, fontsize=11.5)
        ax.grid(axis="x", visible=False)
        despine(ax)

    ax1.set_ylim(-42, 165)
    ax1.set_ylabel("₹ per delivered order")
    fig.suptitle("M2 Unit Economics: Contribution Margin Build-Up (Since Launch, ₹/Order)", fontsize=14.5, fontweight="bold", color=NAVY, x=0.04, ha="left", y=1.03)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "03_margin_waterfall_night_vs_day.png")
    plt.close(fig)


def chart_04_city_heatmap_and_breakeven() -> None:
    chb = pd.read_csv(TABLES_DIR / "ue_city_hour_band.csv")
    ss = pd.read_csv(TABLES_DIR / "ue_city_steady_state_25.csv")
    hb_order = ["00-03 Night", "06-11 Morning", "12-16 Afternoon", "17-21 Evening", "22-23 Late Eve"]
    city_order = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
    piv = chb.pivot(index="city", columns="hour_band", values="cm_per_order").reindex(index=city_order, columns=hb_order)

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.8, 4.9), gridspec_kw={"width_ratios": [1.15, 1]})
    im = ax1.imshow(piv.values, cmap="RdYlGn", vmin=-58, vmax=105, aspect="auto")
    ax1.set_xticks(np.arange(len(hb_order)))
    ax1.set_xticklabels([s.replace(" ", "\n") for s in hb_order], fontsize=9)
    ax1.set_yticks(np.arange(len(city_order)))
    ax1.set_yticklabels(city_order, fontsize=10, fontweight="bold")
    for i in range(piv.shape[0]):
        for j in range(piv.shape[1]):
            v = piv.iloc[i, j]
            txt_c = "white" if v < -15 else NAVY
            lbl = f"+₹{v:.1f}" if v >= 0 else f"−₹{abs(v):.1f}"
            ax1.text(j, i, lbl, ha="center", va="center", fontsize=9.5, fontweight="bold", color=txt_c)
    ax1.set_title("CM per Order (₹) by City × Hour Band", loc="left", pad=10)
    cbar = fig.colorbar(im, ax=ax1, shrink=0.85, pad=0.02)
    cbar.set_label("₹ / order", fontsize=9)
    ax1.grid(False)

    # Right: Orders per store-night vs Breakeven thresholds
    ue_c = pd.read_csv(TABLES_DIR / "ue_city_daypart.csv")
    ue_cn = ue_c[ue_c["day_part"] == "night"].set_index("city").reindex(city_order)
    blended_opn = ue_cn["orders"] / (4 * 56)
    ss_map = ss.set_index("city").reindex(city_order)

    x = np.arange(len(city_order))
    w = 0.35
    b1 = ax2.bar(x - w / 2, blended_opn.values, width=w, color=LIGHT_SLATE, label="Observed blended (50% free deliv.)", zorder=3)
    b2 = ax2.bar(x + w / 2, ss_map["orders_per_store_night_4"].values, width=w, color=TEAL, label="Control steady-state (100% ₹25 fee)", zorder=3)
    ax2.axhline(37.1, color=EMERALD, lw=2.0, ls="--", zorder=4, label="Break-even @ ₹25 fee (37.1 ord/night)")
    ax2.axhline(61.7, color=CRIMSON, lw=1.8, ls=":", zorder=4, label="Break-even @ ₹0 fee (61.7 ord/night)")
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width() / 2, h + 1.4, f"{h:.1f}", ha="center", va="bottom", fontsize=8.4, fontweight="bold", color=NAVY,
                     bbox=dict(boxstyle="square,pad=0.06", facecolor="white", edgecolor="none", alpha=0.88))
    ax2.set_xticks(x)
    ax2.set_xticklabels(city_order, fontsize=9.8, fontweight="bold")
    ax2.set_ylim(0, 72)
    ax2.set_ylabel("Night orders per store-night")
    ax2.set_title("Store-Night Volume vs Break-Even Thresholds", loc="left", pad=10)
    ax2.legend(loc="upper right", fontsize=7.6, frameon=True, facecolor="white")
    ax2.grid(axis="x", visible=False)
    despine(ax2)

    fig.suptitle("Fixed Store Cost Density Explains the Entire Tier-1 vs Tier-2 Split", fontsize=14.5, fontweight="bold", color=NAVY, x=0.04, ha="left", y=1.03)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "04_city_hourband_heatmap.png")
    plt.close(fig)


def chart_05_store_night_economics() -> None:
    st = pd.read_csv(TABLES_DIR / "ue_store_night.csv").sort_values("cm_per_order", ascending=True)
    fig, ax = plt.subplots(figsize=(11.5, 6.2))
    city_colors = {"Bengaluru": EMERALD, "Mumbai": TEAL, "Gurugram": AMBER, "Hyderabad": CRIMSON}
    colors = [city_colors[c] for c in st["city"]]
    y = np.arange(len(st))
    ax.barh(y, st["cm_per_order"], color=colors, height=0.68, zorder=3)
    ax.axvline(0, color=NAVY, lw=1.2, zorder=4)
    for i, r in enumerate(st.itertuples()):
        ha = "right" if r.cm_per_order < 0 else "left"
        offset = -0.9 if r.cm_per_order < 0 else 0.9
        if r.cm_per_order < -15:
            ax.text(r.cm_per_order - 0.8, i, f"₹{r.cm_per_order:+.2f}  ({r.orders_per_store_night:.1f}/nt)", va="center", ha="right", fontsize=8.1, fontweight="bold", color=NAVY)
        else:
            ax.text(max(r.cm_per_order, 0) + 1.0, i, f"₹{r.cm_per_order:+.2f}  ({r.orders_per_store_night:.1f}/nt)", va="center", ha="left", fontsize=8.1, fontweight="bold", color=NAVY)
    ax.set_yticks(y)
    ax.set_yticklabels([f"{r.store_id}  ({r.city})" for r in st.itertuples()], fontsize=9)
    ax.set_xlim(-72, 22)
    ax.set_xlabel("Contribution margin per night order (₹, observed 50% free-delivery blend)")
    ax.set_title("All 16 Night-Enabled Stores: SBEN01 Is Already Profitable; GUR & HYD Drive 84% of Loss", loc="left", pad=12)
    from matplotlib.patches import Patch
    handles = [Patch(color=v, label=k) for k, v in city_colors.items()]
    ax.legend(handles=handles, title="City", loc="lower right", frameon=True, facecolor="white", fontsize=9)
    ax.grid(axis="y", visible=False)
    despine(ax)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "05_store_night_economics.png")
    plt.close(fig)


def chart_06_scenarios_pnl() -> None:
    sc = pd.read_csv(TABLES_DIR / "ue_scenarios.csv")
    # Pick 6 clearest scenarios
    keep = [0, 1, 6, 4, 3, 2, 7]
    sub = sc.iloc[keep].copy()
    fig, ax = plt.subplots(figsize=(12.2, 5.2))
    short_labels = [
        "Status Quo\n(50% free, 16 st.)",
        "End Free Deliv.\n(₹25 fee, 16 st.)",
        "Pause GUR/HYD\n(BLR+MUM, 8 st.)",
        "GUR/HYD 4→2\n(70% ret., ₹25)",
        "GUR/HYD 4→2\n(85% ret., ₹25)*",
        "GUR/HYD 4→2\n(100% ret., ₹25)",
        "GUR/HYD 4→2 (85%)\n+ ₹30 fee**",
    ]
    vals_k = sub["pnl_8wk"].values / 1000.0
    colors = [CRIMSON if v < 0 else EMERALD for v in vals_k]
    colors[2] = "#0284C7"  # Highlight clean fallback
    colors[5] = "#047857"  # Highlight upside target
    x = np.arange(len(vals_k))
    bars = ax.bar(x, vals_k, color=colors, width=0.60, zorder=3, edgecolor="white")
    ax.axhline(0, color=NAVY, lw=1.2, zorder=4)
    for bar, v in zip(bars, vals_k):
        if v >= 0:
            ax.text(bar.get_x() + bar.get_width() / 2, v + 18, f"+₹{v:,.1f}k", ha="center", va="bottom", fontsize=9, fontweight="bold", color=NAVY)
        else:
            ax.text(bar.get_x() + bar.get_width() / 2, v - 18, f"−₹{abs(v):,.1f}k", ha="center", va="top", fontsize=9, fontweight="bold", color=CRIMSON)
    ax.annotate("FLOOR FALLBACK\n(exit Tier-2)", xy=(2, vals_k[2] + 55), xytext=(2, 235),
                ha="center", fontsize=7.9, fontweight="bold", color="#0284C7",
                arrowprops=dict(arrowstyle="->", color="#0284C7", lw=1.3))
    ax.annotate("HUB PILOT UPSIDE\n(if ret. ≥86.1%)", xy=(5, vals_k[5] + 55), xytext=(5, 250),
                ha="center", fontsize=7.9, fontweight="bold", color="#047857",
                arrowprops=dict(arrowstyle="->", color="#047857", lw=1.3))
    ax.set_xticks(x)
    ax.set_xticklabels(short_labels, fontsize=8.8)
    ax.set_ylim(-760, 340)
    ax.set_ylabel("8-Week Night Contribution Margin (₹ thousands)")
    ax.set_title("Counterfactual 8-Week Night P&L (Scaled From Control Steady-State @ ₹25 Fee)", loc="left", pad=12)
    ax.text(0.0, -0.18, "*Total Night Owl BE retention = 75.5%; hurdle to beat pausing GUR/HYD (+₹63.5k) = 86.1%.  **₹30 fee assumes zero demand elasticity; test before rollout.",
            transform=ax.transAxes, fontsize=7.9, color=SLATE)
    ax.grid(axis="x", visible=False)
    despine(ax)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "06_scenarios_pnl.png")
    plt.close(fig)


def chart_07_novelty_decay() -> None:
    wk = pd.read_csv(TABLES_DIR / "exp_weekly_novelty.csv")
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.2), gridspec_kw={"width_ratios": [1.35, 1]})

    # Left: % Lift by week with 95% CI
    x = wk["week_num"].values
    y = wk["lift_pct"].values
    yerr_lo = y - wk["lift_ci_lo_pct"].values
    yerr_hi = wk["lift_ci_hi_pct"].values - y
    ax1.axhline(0, color=NAVY, lw=1.2, ls="-", zorder=2)
    ax1.axhline(14.85, color=AMBER, lw=1.6, ls="--", zorder=2, label="Pooled 8-week headline (+14.85%)")
    ax1.fill_between(x, wk["lift_ci_lo_pct"], wk["lift_ci_hi_pct"], color=CORAL, alpha=0.16, zorder=2, label="95% Confidence Interval")
    ax1.plot(x, y, color=CORAL, lw=2.8, marker="o", ms=7, zorder=4, label="Weekly lift (% vs control)")
    for xi, yi, pv in zip(x, y, wk["p_value"]):
        star = "" if pv >= 0.05 else ("*" if pv >= 0.01 else "**")
        off = 4.6 if xi == 11 else (4.2 if xi == 16 else 3.6)
        lbl = f"{yi:+.2f}%" if abs(yi) < 1 else f"{yi:+.1f}%{star}"
        ax1.text(xi, yi + off, lbl, ha="center", va="bottom", fontsize=8.5, fontweight="bold",
                 color=CRIMSON if xi == 16 else NAVY)
    ax1.annotate("Novelty vanishes:\np = 0.994 in W16!", xy=(16, -0.03), xytext=(13.6, -11.5),
                 arrowprops=dict(arrowstyle="->", color=CRIMSON, lw=1.4), fontsize=8.8, fontweight="bold", color=CRIMSON)
    ax1.set_xticks(x)
    ax1.set_xticklabels([f"W{w}" for w in x], fontsize=9.5)
    ax1.set_ylim(-15, 50)
    ax1.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax1.set_ylabel("Night orders/user lift vs Control (%)")
    ax1.set_title("Free-Delivery Lift Decays From +36.6% to -0.03% in 8 Weeks", loc="left", pad=10)
    ax1.legend(loc="upper right", fontsize=8.2, frameon=True, facecolor="white")
    despine(ax1)

    # Right: First-time night buyers acquired per week (pull-forward!)
    w = 0.36
    ax2.bar(x - w / 2, wk["treat_new_buyers"], width=w, color=CORAL, label="free_delivery (₹0 fee)", zorder=3)
    ax2.bar(x + w / 2, wk["control_new_buyers"], width=w, color=TEAL, label="control (₹25 fee)", zorder=3)
    ax2.annotate("Control overtakes\nfree delivery W11–W16!", xy=(12, 474), xytext=(11.9, 1280),
                 arrowprops=dict(arrowstyle="->", color=TEAL, lw=1.3), ha="center", fontsize=8.5, fontweight="bold", color=TEAL)
    ax2.set_xticks(x)
    ax2.set_xticklabels([f"W{w}" for w in x], fontsize=9.5)
    ax2.set_ylabel("First-time night buyers acquired")
    ax2.set_title("Pull-Forward Proof: New Night Buyers per Week", loc="left", pad=10)
    ax2.legend(loc="upper right", fontsize=8.5, frameon=True, facecolor="white")
    ax2.grid(axis="x", visible=False)
    despine(ax2)

    fig.suptitle("M4 Experiment Readout: The +14.85% Headline Lift Is a Classic Novelty Mirage", fontsize=14.5, fontweight="bold", color=NAVY, x=0.04, ha="left", y=1.03)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "07_experiment_novelty_decay.png")
    plt.close(fig)


def chart_08_experiment_forest() -> None:
    itt = pd.read_csv(TABLES_DIR / "exp_outcomes_itt.csv")
    hte = pd.read_csv(TABLES_DIR / "exp_city_hte.csv")

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.6, 5.1), gridspec_kw={"width_ratios": [1.25, 1]})
    # Left: % lift forest plot for key ITT metrics
    keys = ["converted_night", "night_orders", "night_gmv", "day_post_orders", "total_post_orders", "night_cm_before_store", "total_post_cm"]
    sub = itt.set_index("metric_key").loc[keys].reset_index()
    short = [
        "Night conversion\n(≥1 order)",
        "Night orders /\nuser (pooled W9–16)",
        "Night GMV /\nuser",
        "Day orders /\nuser (halo check)",
        "Total orders /\nuser (night+day)",
        "Night CM pre-store\n/ user",
        "Total CM / user\n(night+day)",
    ]
    lifts = sub["lift_pct"].values
    ci_lo = 100.0 * sub["ci_95_lo"].values / sub["control_mean"].values
    ci_hi = 100.0 * sub["ci_95_hi"].values / sub["control_mean"].values
    y = np.arange(len(short))[::-1]

    ax1.axvline(0, color=NAVY, lw=1.2, ls="--", zorder=2)
    for yi, lv, lo, hi, pv in zip(y, lifts, ci_lo, ci_hi, sub["p_welch"]):
        col = LIGHT_SLATE if pv >= 0.05 else (EMERALD if lv > 0 else CRIMSON)
        ax1.plot([lo, hi], [yi, yi], color=col, lw=3.0, solid_capstyle="round", zorder=3)
        ax1.scatter([lv], [yi], color=col, s=75, zorder=4)
        ax1.text(hi + 1.2 if lv >= 0 else lo - 1.2, yi, f"{lv:+.2f}%", va="center",
                 ha="left" if lv >= 0 else "right", fontsize=8.4, fontweight="bold", color=NAVY)
    ax1.set_yticks(y)
    ax1.set_yticklabels(short, fontsize=8.7)
    ax1.set_xlim(-46, 30)
    ax1.xaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax1.set_xlabel("Relative ITT lift vs Control (%, 95% Welch CI)")
    ax1.set_title("ITT Outcomes: Volume Up, Conversion Flat, Margin Destroyed", loc="left", pad=10)
    despine(ax1)

    # Right: City HTE
    hte = hte.sort_values("lift_pct", ascending=True)
    yc = np.arange(len(hte))
    lo_c = 100.0 * hte["ci_95_lo"] / hte["control_orders_per_user"]
    hi_c = 100.0 * hte["ci_95_hi"] / hte["control_orders_per_user"]
    ax2.axvline(0, color=NAVY, lw=1.2, ls="--", zorder=2)
    for yi, lv, lo, hi, pv in zip(yc, hte["lift_pct"], lo_c, hi_c, hte["p_value"]):
        col = TEAL if pv < 0.05 else LIGHT_SLATE
        ax2.plot([lo, hi], [yi, yi], color=col, lw=3.5, solid_capstyle="round", zorder=3)
        ax2.scatter([lv], [yi], color=col, s=90, zorder=4)
        ptxt = "p<0.001" if pv < 0.001 else f"p={pv:.3f}"
        ax2.text(hi + 1.0, yi, f"{lv:+.1f}% ({ptxt})", va="center", fontsize=8.5, fontweight="bold", color=NAVY)
    ax2.set_yticks(yc)
    ax2.set_yticklabels(hte["city"], fontsize=10, fontweight="bold")
    ax2.set_xlim(-4, 48)
    ax2.xaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax2.set_xlabel("Pooled night orders/user lift vs Control (%)")
    ax2.set_title("Pooled Lift by City (Heterogeneity Check)", loc="left", pad=10)
    despine(ax2)

    fig.suptitle("Experiment Impact Summary: Free Delivery Destroys −₹14.16 Total CM per User", fontsize=14.5, fontweight="bold", color=NAVY, x=0.04, ha="left", y=1.03)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "08_experiment_outcomes_forest.png")
    plt.close(fig)


def chart_09_refund_ontime_paradox() -> None:
    deliv = pd.read_parquet(TABLES_DIR / "cleaned_delivered.parquet")
    sl = deliv[deliv["since_launch"] == 1]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.2, 4.9))
    # Left: On-time % vs Refunded order % by city
    cities = ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]
    x = np.arange(len(cities))
    w = 0.35
    ot_n = [100 * sl[(sl["city"] == c) & (sl["is_night"] == 1)]["is_on_time"].mean() for c in cities]
    ot_d = [100 * sl[(sl["city"] == c) & (sl["is_night"] == 0)]["is_on_time"].mean() for c in cities]
    b1 = ax1.bar(x - w / 2, ot_n, width=w, color=INDIGO, label="Night (15-min promise)", zorder=3)
    b2 = ax1.bar(x + w / 2, ot_d, width=w, color=LIGHT_SLATE, label="Day (10-min promise)", zorder=3)
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax1.text(bar.get_x() + bar.get_width() / 2, h + 1.0, f"{h:.1f}%", ha="center", va="bottom", fontsize=8.5, fontweight="bold", color=NAVY)
    ax1.set_xticks(x)
    ax1.set_xticklabels(cities, fontsize=9.8, fontweight="bold")
    ax1.set_ylim(0, 96)
    ax1.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=0))
    ax1.set_ylabel("On-time delivery %")
    ax1.set_title("On-Time % Is Higher at Night (15-Min Promise Buffer)", loc="left", pad=10)
    ax1.legend(loc="lower right", fontsize=8.5, frameon=True, facecolor="white")
    ax1.grid(axis="x", visible=False)
    despine(ax1)

    # Right: Refund order % for On-time vs Late, Night vs Day
    ref_n_ot = 100 * sl[(sl["is_night"] == 1) & (sl["is_on_time"] == 1)]["has_refund"].mean()
    ref_n_lt = 100 * sl[(sl["is_night"] == 1) & (sl["is_on_time"] == 0)]["has_refund"].mean()
    ref_d_ot = 100 * sl[(sl["is_night"] == 0) & (sl["is_on_time"] == 1)]["has_refund"].mean()
    ref_d_lt = 100 * sl[(sl["is_night"] == 0) & (sl["is_on_time"] == 0)]["has_refund"].mean()
    cats = ["On-Time Orders", "Late Orders"]
    xx = np.arange(2)
    bn = ax2.bar(xx - w / 2, [ref_n_ot, ref_n_lt], width=w, color=CRIMSON, label="Night orders (avg 4.62%)", zorder=3)
    bd = ax2.bar(xx + w / 2, [ref_d_ot, ref_d_lt], width=w, color=TEAL, label="Day orders (avg 2.99%)", zorder=3)
    for bars in (bn, bd):
        for bar in bars:
            h = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width() / 2, h + 0.1, f"{h:.2f}%", ha="center", va="bottom", fontsize=9.2, fontweight="bold", color=NAVY)
    ax2.set_xticks(xx)
    ax2.set_xticklabels(cats, fontsize=10, fontweight="bold")
    ax2.set_ylim(0, 6.0)
    ax2.yaxis.set_major_formatter(mtick.PercentFormatter(decimals=1))
    ax2.set_ylabel("% of delivered orders refunded")
    ax2.set_title("Yet Night Refunds Are 1.54× Higher Even When On-Time!", loc="left", pad=10)
    ax2.legend(loc="upper right", fontsize=8.5, frameon=True, facecolor="white")
    ax2.grid(axis="x", visible=False)
    despine(ax2)

    fig.suptitle("Operational Quality Paradox: Night Refunds Reflect Pick/Pack Defects, Not Lateness", fontsize=14.0, fontweight="bold", color=NAVY, x=0.04, ha="left", y=1.03)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "09_refund_ontime_paradox.png")
    plt.close(fig)


def chart_10_bonus1_day_halo() -> None:
    halo = pd.read_csv(TABLES_DIR / "bonus1_halo.csv")
    # Plot the 5 user-level day-order estimates (excluding IV ratio which is on different scale)
    sub = halo.iloc[:5].copy()
    labels = [
        "Naive observational\n(night vs non-night user)",
        "Observational DiD\n(post − pre day orders)",
        "Controlled DiD\n(+city, +tenure)",
        "Randomized ITT\n(free_delivery → day)",
        "Randomized DiD\n(most precise causal)",
    ]
    y = np.arange(len(labels))[::-1]
    fig, ax = plt.subplots(figsize=(11.2, 4.9))
    ax.axvline(0, color=NAVY, lw=1.3, ls="--", zorder=2)
    for yi, r in zip(y, sub.itertuples()):
        col = TEAL if "Randomized" in r.method else SLATE
        ax.plot([r.ci_95_lo, r.ci_95_hi], [yi, yi], color=col, lw=3.6, solid_capstyle="round", zorder=3)
        ax.scatter([r.estimate], [yi], color=col, s=95, zorder=4)
        ax.text(r.ci_95_hi + 0.008, yi, f"{r.estimate:+.3f}  (p={r.p_value:.3f})", va="center", fontsize=8.8, fontweight="bold", color=NAVY)
    ax.set_yticks(y)
    ax.set_yticklabels(labels, fontsize=9.2)
    ax.set_ylim(-0.65, 4.55)
    ax.set_xlim(-0.14, 0.19)
    ax.set_xlabel("Estimated effect on 8-week day orders per user (with 95% CI)")
    ax.set_title("Bonus 1: Do Night Users Order More During the Day? (All 5 Methods Span Zero)", loc="left", pad=12)
    iv = halo.iloc[5]
    ax.text(0.5, -0.22, f"Note: 2SLS/Wald IV estimate = {iv.estimate:+.2f} day orders per incremental night order (95% CI: {iv.ci_95_lo:+.2f} to {iv.ci_95_hi:+.2f}) — wide & inconclusive.",
            transform=ax.transAxes, ha="center", va="top", fontsize=8.0, color=SLATE,
            bbox=dict(boxstyle="round,pad=0.3", facecolor=SOFT_BG, edgecolor=GRID))
    despine(ax)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "10_bonus1_day_halo.png")
    plt.close(fig)


def chart_11_bonus2_forecast() -> None:
    fc = pd.read_csv(TABLES_DIR / "bonus2_forecast_daily.csv")
    fc["date_dt"] = pd.to_datetime(fc["date"])
    hist = fc[fc["type"] == "actual"]
    fut = fc[fc["type"] == "forecast"]
    bt = pd.read_csv(TABLES_DIR / "bonus2_backtest.csv")
    best_name = bt.iloc[0]["model"]
    best_mape = bt.iloc[0]["mape_pct"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(13.8, 5.2), gridspec_kw={"width_ratios": [1.55, 1]})
    ax1.plot(hist["date_dt"], hist["actual_orders"], color=NAVY, lw=2.0, label="Actual night orders (blended 50/50)", zorder=4)
    ax1.plot(hist["date_dt"], hist["control_scaled_actual"], color=TEAL, lw=1.3, alpha=0.65, ls=":", label="Control scaled to 100% (₹25 fee eq.)")
    ax1.plot(fut["date_dt"], fut["forecast_bau"], color=CORAL, lw=2.4, label=f"BAU Forecast ({best_name})", zorder=4)
    ax1.fill_between(fut["date_dt"], fut["bau_lo_95"], fut["bau_hi_95"], color=CORAL, alpha=0.14, label="95% Prediction Interval")
    ax1.fill_between(fut["date_dt"], fut["bau_lo_80"], fut["bau_hi_80"], color=CORAL, alpha=0.28, label="80% Prediction Interval")
    ax1.plot(fut["date_dt"], fut["forecast_policy_25"], color=EMERALD, lw=2.2, ls="--", label="Policy forecast (end free deliv., ~488/night)", zorder=4)
    ax1.axvline(pd.Timestamp("2026-11-22 12:00:00"), color=SLATE, lw=1.1, ls="--")
    ax1.text(pd.Timestamp("2026-11-23"), 665, "  Forecast →\n  (W17–W20)", fontsize=8.3, color=SLATE, va="top")
    ax1.set_ylim(340, 690)
    ax1.set_ylabel("Night orders per day (all 4 cities)")
    ax1.set_title(f"Daily Night Demand & 4-Week Forecast (Holdout MAPE = {best_mape:.1f}%)", loc="left", pad=10)
    ax1.legend(loc="lower left", fontsize=7.6, frameon=True, facecolor="white", ncol=2)
    ax1.tick_params(axis="x", rotation=25)
    despine(ax1)

    # Right: Weekly city volume forecast under ₹25 policy vs store-night breakeven
    city_fc = pd.read_csv(TABLES_DIR / "bonus2_forecast_city.csv")
    c_avg = city_fc.groupby("city")[["orders_per_store_night_4_pol25", "orders_per_store_night_2_pol25"]].mean().reindex(["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"])
    x = np.arange(4)
    w = 0.35
    b1 = ax2.bar(x - w / 2, c_avg["orders_per_store_night_4_pol25"], width=w, color=LIGHT_SLATE, label="4 night stores / city", zorder=3)
    b2 = ax2.bar(x + w / 2, c_avg["orders_per_store_night_2_pol25"], width=w, color=EMERALD, label="2 night stores / city (hubs)", zorder=3)
    ax2.axhline(37.1, color=CRIMSON, lw=1.8, ls="--", label="Break-even @ ₹25 fee (37.1/night)")
    for bars in (b1, b2):
        for bar in bars:
            h = bar.get_height()
            ax2.text(bar.get_x() + bar.get_width() / 2, h + 1.8, f"{h:.0f}", ha="center", va="bottom", fontsize=8.2, fontweight="bold", color=NAVY,
                     bbox=dict(boxstyle="square,pad=0.08", facecolor="white", edgecolor="none", alpha=0.85))
    ax2.set_xticks(x)
    ax2.set_xticklabels(["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"], fontsize=9.2, fontweight="bold")
    ax2.set_ylim(0, 100)
    ax2.set_ylabel("Forecast orders / store-night (W17–W20)")
    ax2.set_title("City Density Forecast: 4 vs 2 Stores @ ₹25 Fee", loc="left", pad=10)
    ax2.legend(loc="upper right", fontsize=8.0, frameon=True, facecolor="white")
    ax2.grid(axis="x", visible=False)
    despine(ax2)

    fig.suptitle("Bonus 2: 4-Week Night Demand Forecast (Weeks 17–20: Nov 23 – Dec 20, 2026)", fontsize=14.3, fontweight="bold", color=NAVY, x=0.04, ha="left", y=1.03)
    plt.tight_layout()
    fig.savefig(CHARTS_DIR / "11_bonus2_forecast.png")
    plt.close(fig)


def main() -> None:
    CHARTS_DIR.mkdir(parents=True, exist_ok=True)
    fns = [
        chart_01_dq_waterfall,
        chart_02_utc_and_refund_traps,
        chart_03_margin_waterfall,
        chart_04_city_heatmap_and_breakeven,
        chart_05_store_night_economics,
        chart_06_scenarios_pnl,
        chart_07_novelty_decay,
        chart_08_experiment_forest,
        chart_09_refund_ontime_paradox,
        chart_10_bonus1_day_halo,
        chart_11_bonus2_forecast,
    ]
    for fn in fns:
        print("Generating", fn.__name__, "...")
        fn()
    print(f"Done! {len(fns)} charts saved to {CHARTS_DIR}")


if __name__ == "__main__":
    main()
