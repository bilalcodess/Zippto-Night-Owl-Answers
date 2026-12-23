"""
Generates and executes notebooks/zippto_night_owl_analysis.ipynb via nbformat + nbclient.
Reproducible end-to-end SQL + Python analysis covering M1-M7 + Bonus 1 & 2.
"""

from __future__ import annotations

from pathlib import Path
import nbformat as nbf
from nbclient import NotebookClient

ROOT = Path(__file__).resolve().parent.parent
NB_PATH = ROOT / "notebooks" / "zippto_night_owl_analysis.ipynb"


def md(text: str):
    return nbf.v4.new_markdown_cell(text.strip())


def code(src: str):
    return nbf.v4.new_code_cell(src.strip())


def build_notebook() -> nbf.NotebookNode:
    nb = nbf.v4.new_notebook()
    nb.metadata["kernelspec"] = {
        "display_name": "Python 3",
        "language": "python",
        "name": "python3",
    }
    nb.cells = [
        md("""
# Zippto Night Owl (v1.1) — End-to-End Analytics Notebook

**Decision Question:** Zippto launched midnight–4 AM IST grocery delivery in 4 cities 8 weeks ago (`2026-09-28`) and waived the ₹25 night delivery fee for a random half of users (`free_delivery` vs `control`). The CFO thinks nights burn cash. Growth says they build a habit. **Settle it with data.**

This notebook reproduces:
1. **M1 Data Quality Audit** — every planted issue, counts before/after, and silent traps (`drop_duplicates()` vs cross-system duplicates, UTC/IST mix, +6h refund lag).
2. **M2 Unit Economics** — contribution margin waterfalls by hour band, city, store, promo, and counterfactual P&L scenarios.
3. **M3 All 12 Business Questions** — verified directly against SQLite SQL (`sql/zippto_analysis.sql`).
4. **M4 Experiment Readout** — SRM, balance (SMD), Welch + Bootstrap CIs, CUPED, novelty-decay panel regression, city HTE, and spillover checks.
5. **Bonus 1 (Day Halo / Cannibalization)** & **Bonus 2 (4-Week Night Demand Forecast with Backtesting)**.
        """),
        code("""
import json
import sqlite3
from pathlib import Path
import numpy as np
import pandas as pd
from IPython.display import display, Image

ROOT = Path.cwd().parent if Path.cwd().name == "notebooks" else Path.cwd()
TABLES = ROOT / "outputs" / "tables"
CHARTS = ROOT / "outputs" / "charts"
DB_PATH = ROOT / "outputs" / "zippto.db"

deliv = pd.read_parquet(TABLES / "cleaned_delivered.parquet")
sl = deliv[deliv["since_launch"] == 1].copy()
print(f"Loaded cleaned delivered orders: {len(deliv):,} (since launch: {len(sl):,}, night: {sl['is_night'].sum():,})")
        """),
        md("## 1. Data Quality Audit & Cleaning Waterfall (M1)"),
        code("""
print("--- Cleaning Audit Waterfall ---")
display(pd.read_csv(TABLES / "dq_audit.csv"))

print("--- Duplicate Order_ID Breakdown (3,702 Pairs) ---")
display(pd.read_csv(TABLES / "dq_duplicate_breakdown.csv"))

print("--- 13 Raw City Spellings -> 4 Canonical Cities ---")
display(pd.read_csv(TABLES / "dq_city_mapping.csv"))

print("--- Naive Bugs vs Cleaned Truth ---")
display(pd.read_csv(TABLES / "wrong_vs_right_comparison.csv"))
        """),
        code("""
display(Image(filename=str(CHARTS / "01_dq_waterfall.png")))
display(Image(filename=str(CHARTS / "02_utc_and_refund_traps.png")))
        """),
        md("## 2. The 12 Business Questions — Pure SQL Verification (M3)"),
        code("""
ans = pd.read_csv(TABLES / "12_questions_answers.csv")
display(ans[["q_num", "question", "answer", "notes"]])

# Re-verify Q1, Q6, Q12 live on SQLite
conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
for idx in [0, 5, 11]:
    q = ans.iloc[idx]
    print(f"\\n[LIVE SQL CHECK] Q{q['q_num']}: {q['question']}")
    display(pd.read_sql_query(q["sql_query"], conn))
conn.close()
        """),
        md("## 3. Unit Economics & Counterfactual P&L Scenarios (M2)"),
        code("""
print("--- By Hour Band (Since Launch) ---")
display(pd.read_csv(TABLES / "ue_hour_band.csv")[
    ["hour_band", "orders", "aov", "discount_per_order", "delivery_fee_per_order",
     "net_revenue_per_order", "rider_cost_per_order", "packaging_cost_per_order",
     "store_cost_per_order", "cm_per_order", "cm_total", "on_time_pct", "refund_gmv_pct"]
].round(2))

print("--- All 16 Night-Enabled Stores ---")
display(pd.read_csv(TABLES / "ue_store_night.csv")[
    ["city", "store_id", "orders", "orders_per_store_night", "aov",
     "cm_before_store_per_order", "store_cost_per_order", "cm_per_order", "cm_total"]
].round(2))

print("--- Counterfactual 8-Week & Annualized P&L Scenarios ---")
display(pd.read_csv(TABLES / "ue_scenarios.csv").round(2))
        """),
        code("""
display(Image(filename=str(CHARTS / "03_margin_waterfall_night_vs_day.png")))
display(Image(filename=str(CHARTS / "04_city_hourband_heatmap.png")))
display(Image(filename=str(CHARTS / "06_scenarios_pnl.png")))
        """),
        md("## 4. Experiment Readout, Randomization & Novelty Decay (M4)"),
        code("""
print("--- SRM Check ---")
display(pd.read_csv(TABLES / "exp_srm.csv").round(4))

print("--- Pre-Launch Covariate Balance (W1–W8) ---")
display(pd.read_csv(TABLES / "exp_balance.csv").round(4))

print("--- User-Level ITT Outcomes (Welch & 2,000-Draw Bootstrap 95% CIs) ---")
display(pd.read_csv(TABLES / "exp_outcomes_itt.csv")[
    ["metric", "treat_mean", "control_mean", "abs_diff", "lift_pct", "ci_95_lo", "ci_95_hi", "boot_ci_95_lo", "boot_ci_95_hi", "p_welch"]
].round(4))

print("--- Week-by-Week Novelty Decay (W9–W16) ---")
display(pd.read_csv(TABLES / "exp_weekly_novelty.csv")[
    ["week_num", "treat_orders", "control_orders", "treat_orders_per_user", "control_orders_per_user", "lift_pct", "p_value", "treat_new_buyers", "control_new_buyers"]
].round(4))

nov = json.loads((TABLES / "exp_novelty_regression.json").read_text(encoding="utf-8"))
print("\\nNovelty & Robustness Summary:", json.dumps(nov, indent=2))
        """),
        code("""
display(Image(filename=str(CHARTS / "07_experiment_novelty_decay.png")))
display(Image(filename=str(CHARTS / "08_experiment_outcomes_forest.png")))
        """),
        md("## 5. Bonus Analyses — Day Halo (B1) & 4-Week Demand Forecast (B2)"),
        code("""
print("--- Bonus 1: Day Halo / Cannibalization ---")
display(pd.read_csv(TABLES / "bonus1_halo.csv").round(4))

print("--- Bonus 2: 4-Week Forecast Backtest (W15–W16 Holdout) ---")
display(pd.read_csv(TABLES / "bonus2_backtest.csv").round(2))

fc = pd.read_csv(TABLES / "bonus2_forecast_daily.csv")
fut = fc[fc["type"] == "forecast"]
print(f"4-Week Forecast Totals (W17–W20): BAU = {fut['forecast_bau'].sum():,.0f} | Policy (₹25 fee) = {fut['forecast_policy_25'].sum():,.0f}")
display(pd.read_csv(TABLES / "bonus2_forecast_city.csv").round(1).head(8))
        """),
        code("""
display(Image(filename=str(CHARTS / "10_bonus1_day_halo.png")))
display(Image(filename=str(CHARTS / "11_bonus2_forecast.png")))
        """),
        md("""
## 6. AI Judgment — Specific & Honest (M7)
- **Where AI helped:** Rapid ETL/SQL scaffolding, 2,000-draw stratified bootstrap, 4-model forecast backtest, 11 executive charts, Streamlit dashboard, and HTML→PDF reporting.
- **How I verified it:** Automated SQL-vs-pandas `assert` checks for all 12 questions, 0-mismatch validation of `legacy_pos` vs ISO-`Z`, field-by-field verification of all 3,702 duplicate pairs, independent cross-AI comparison, SRM/SMD/CUPED checks, and visual PDF inspection.
- **Concrete errors caught (naive AI + cross-AI + own first pass):**
  1. `drop_duplicates()` catches only **1,133** exact duplicates, missing **2,569** city-alias/UTC-IST duplicates.
  2. Filtering refunds by refund timestamp (+6h lag) inverts night vs day refund rates (`3.71%` fake vs `2.72%` true).
  3. Cross-checking a second AI's run caught a **phantom 57th night** (`2026-11-23` had 36 `REFUNDED` rows, **0 delivered orders**), inflating store cost by `₹36,800` (`−₹24.36 → −₹25.62` ex-ref).
  4. My own SQL first pass **double-rounded** Q12 (`14.854998%` → `14.8550` → `14.86%`); fixed to true **`+14.85%`**.
  5. Fixed unmaterialized SQLite views/joins (`>180s → <0.25s`), OLS `pd.concat` index NaNs, and a 12px CFO Memo page-2 overflow.

## 7. Executive Conclusion
**Fix & Focus — do not kill Night Owl, and do not subsidize free night delivery:**
1. **End free night delivery immediately** (`+36.6%` W9 lift decayed to `-0.03%` by W16, `p=0.994`; `-₹24.60/order` margin wipeout; zero conversion lift).
2. **Scale Bengaluru & Mumbai at ₹25 fee** (Bengaluru `+₹72.6k/8 wks` profitable; Mumbai `-₹9.1k/8 wks` at break-even, `36.5` vs `37.1` orders/store-night).
3. **Consolidate Gurugram & Hyderabad from 4 → 2 night hub stores each** (pilot Hyderabad first; hurdle to beat pausing Tier-2 outright = `86.1%` retention, while overall Night Owl breaks even at `75.5%`; upside `+₹146.9k/8 wks` at 100% retention; fallback `+₹63.5k/8 wks` if Tier-2 paused).
4. **Fix the night pick/pack defect** driving `1.5×` higher refund rate (`4.62%` vs `2.99%` of orders) even when deliveries are on time.
        """),
    ]
    return nb


def main() -> None:
    NB_PATH.parent.mkdir(parents=True, exist_ok=True)
    nb = build_notebook()
    print("Executing notebook via nbclient...")
    client = NotebookClient(nb, timeout=180, kernel_name="python3", resources={"metadata": {"path": str(NB_PATH.parent)}})
    client.execute()
    nbf.write(nb, NB_PATH)
    print(f"Saved executed notebook: {NB_PATH} ({NB_PATH.stat().st_size / 1e6:.2f} MB)")


if __name__ == "__main__":
    main()
