# 🦉 Zippto Night Owl (v1.1) — Executive Analytics & Turnaround Recommendation

**Should Zippto keep midnight-to-4 AM delivery and free night delivery?**  
**Verdict: FIX & FOCUS** — **End free night delivery immediately**, scale **Bengaluru & Mumbai** at ₹25 delivery fee, consolidate **Gurugram & Hyderabad 4 → 2 night hubs** (pilot HYD first; exit Tier-2 nights if retention < **86.1%**), and fix the **night pick/pack refund defect** (4.62% vs 2.99% day orders).

> Moves Night Owl from **−₹631.5k / 8 weeks (−₹4.12M/yr)** to **+₹63.5k / 8 wks (+₹414k/yr)** floor fallback (pause GUR/HYD) or up to **+₹146.9k / 8 wks (+₹958k/yr)** if Tier-2 hubs retain demand.

---

## Key Deliverables
| Deliverable | File | Description |
|---|---|---|
| **CFO Memo (1 page)** | [`reports/CFO_Memo.pdf`](reports/CFO_Memo.pdf) · [MD](reports/CFO_Memo.md) | Boardroom-ready 1-page decision memo (M6) |
| **Full Report (M1–M7 + Bonus)** | [`reports/Zippto_Night_Owl_Report.pdf`](reports/Zippto_Night_Owl_Report.pdf) · [MD](reports/Zippto_Night_Owl_Report.md) | Complete analysis, 12-Q SQL table, charts, AI judgment, walkthrough prep |
| **Interactive Dashboard (M5 + B3)** | [`app/dashboard.py`](app/dashboard.py) | 7-tab Streamlit app with live filters, drill-down, scenario simulator & **Ask the Data** SQL chat |
| **Production SQL (M1 + M3)** | [`sql/zippto_analysis.sql`](sql/zippto_analysis.sql) | Cleaning views, materialized tables & all 12 verified queries |
| **Executed Notebook** | [`notebooks/zippto_night_owl_analysis.ipynb`](notebooks/zippto_night_owl_analysis.ipynb) | End-to-end reproducible Python + SQL notebook with charts & outputs |
| **Dataset Notes** | [`questions.md`](questions.md) · [`docs/DATASET_README.md`](docs/DATASET_README.md) | Original brief & dataset documentation |

---

## Snapshot: The 12 Business Questions (100% SQL-Verified vs Pandas)
| # | Question | Verified Answer |
|---|---|---|
| 1 | Delivered orders after cleaning (16 weeks) | **316,981** |
| 2 | Net GMV by city since launch (ranked) | **#1 Bengaluru** ₹32.12M · **#2 Mumbai** ₹29.16M · **#3 Gurugram** ₹17.02M · **#4 Hyderabad** ₹16.82M |
| 3 | Night share of orders since launch | **16.89%** (29,343 / 173,726) |
| 4 | AOV (GMV) night vs day since launch | **Night ₹475.08** · **Day ₹575.30** |
| 5 | On-time % night vs day since launch | **Night 80.31%** · **Day 66.58%** |
| 6 | Contribution margin per order (since launch) | **Night −₹21.52** · **Day +₹97.17** |
| 7 | City with most negative night CM/order | **Hyderabad** (−₹52.14/order; −₹263,896 total) |
| 8 | Night repeat rate (≥2 \| ≥1 night order) | **85.72%** (7,687 / 8,968; control = 83.26%) |
| 9 | Refund rate (refunded GMV / GMV %) | **Night 2.72%** · **Day 1.81%** |
| 10 | Duplicate order rows removed | **3,702** (1,133 exact + 2,569 city/UTC-disguised!) |
| 11 | Raw rows with timestamps in UTC | **102,224** (`source_system = 'legacy_pos'`) |
| 12 | Experiment night orders/user & % lift | **0.7467** vs **0.6501** (**+14.85%** pooled — decays to **−0.03%** in W16!) |

---

## Visual Highlights
![Novelty Decay](outputs/charts/07_experiment_novelty_decay.png)
![Unit Economics Waterfall](outputs/charts/03_margin_waterfall_night_vs_day.png)

---

## Reproduce Locally / Deploy Streamlit Dashboard
```bash
pip install -r requirements.txt

# 1. Clean raw CSVs, build SQLite DB, assert all 12 SQL vs pandas answers
python src/pipeline.py

# 2. Run unit economics, experiment stats (bootstrap/CUPED/panel), halo & forecast
python src/analytics.py

# 3. Regenerate 11 executive charts, executed notebook & PDF reports
python src/generate_charts.py
python src/build_notebook.py
python src/build_reports.py

# 4. Launch live Streamlit dashboard (includes Bonus 3: Ask the Data SQL chat!)
streamlit run app/dashboard.py
```

**Deploying to Streamlit Community Cloud:** Push this repo to a public GitHub repo → connect at [share.streamlit.io](https://share.streamlit.io) → set Main file path to `app/dashboard.py`. The app auto-loads `outputs/tables/` and builds a lightweight SQLite DB in ~3 seconds if `outputs/zippto.db` is absent.
