# Zippto Night Owl (v1.1) — Analysis, Report & Live Dashboard

Zippto added midnight-to-4 AM delivery across 4 cities 8 weeks ago and gave free delivery to half of its customers. The CFO asked whether night delivery loses money. Growth said it builds a habit.

## Quick Links

| What | Public Link |
|---|---|
| **Live Dashboard (No Login)** | https://zippto-night-owl-answers-hjgkoaubdmqrzj9bpccaah.streamlit.app/ |
| **Full Report PDF (Includes CFO Memo)** | https://drive.google.com/file/d/1QL4pWAAtWtwcM4zg5nLbpk8ivy5Hfyy-/view?usp=sharing |
| **GitHub Repo (Code, SQL & Notebook)** | https://github.com/bilalcodess/Zippto-Night-Owl-Answers |
| **1-Page CFO Memo PDF** | [reports/CFO_Memo.pdf](reports/CFO_Memo.pdf) |

## The Story in 30 Seconds

Night delivery **loses ₹21.52 per order** right now (total loss: **₹6.32 lakh** in 8 weeks), while day orders make **₹97.17 per order**. Two things cause the loss: the **₹2,300 fixed cost** to keep each store open at night, and **free delivery** for half of users.

At first, free delivery looked helpful (**+14.85% more night orders** over 8 weeks). But week by week, the extra orders fell from **+36.6% in Week 9** to **−0.03% in Week 16** — basically zero. It also gave away **₹3.94 lakh** in fees and did **not** make people order more during the day.

**What Zippto should do:** Stop free night delivery now and bring back the **₹25 fee**. Keep **Bengaluru** (makes **+₹72.6k**) and **Mumbai** (almost break-even at **−₹9.1k**) running. Test cutting **Gurugram and Hyderabad** from **4 night stores to 2** — if they keep at least **86.1%** of orders, that beats shutting them down (**+₹63.5k** floor, up to **+₹146.9k** per 8 weeks). Also fix night packing quality, because night orders get refunded **1.5× more often** even when delivered on time.

---

## Project Files

| Deliverable | File | What You Will Find |
|---|---|---|
| **1-Page CFO Memo** | [`reports/CFO_Memo.pdf`](reports/CFO_Memo.pdf) · [MD](reports/CFO_Memo.md) | Clear decision, 3 key findings, risks, and 30/60/90-day plan |
| **Full Report (M1–M7 + Bonus)** | [`reports/Zippto_Night_Owl_Report.pdf`](reports/Zippto_Night_Owl_Report.pdf) · [MD](reports/Zippto_Night_Owl_Report.md) | Plain-English story, 12-question answer table + SQL, embedded CFO memo, AI judgment, walkthrough answers |
| **Interactive Dashboard** | [`app/dashboard.py`](app/dashboard.py) | 7 clean tabs: filters, drill-down, turnaround simulator, forecast, and Ask the Data SQL chat |
| **SQL Script** | [`sql/zippto_analysis.sql`](sql/zippto_analysis.sql) | Full cleaning logic, materialized tables, and all 12 verified queries |
| **Executed Notebook** | [`notebooks/zippto_night_owl_analysis.ipynb`](notebooks/zippto_night_owl_analysis.ipynb) | End-to-end Python + SQL notebook with saved tables and charts |
| **Original Dataset Docs** | [`questions.md`](questions.md) · [`docs/DATASET_README.md`](docs/DATASET_README.md) | Brief definitions and raw data notes |

---

## The 12 Business Questions (Verified in Both SQL & Python)

| # | Question | Verified Answer |
|---|---|---|
| 1 | Delivered orders after cleaning (16 weeks) | **316,981** |
| 2 | Net GMV by city since launch (ranked) | #1 Bengaluru ₹32.12M · #2 Mumbai ₹29.16M · #3 Gurugram ₹17.02M · #4 Hyderabad ₹16.82M |
| 3 | Share of orders since launch that are night | **16.89%** (29,343 / 173,726) |
| 4 | Average order value (GMV), night vs day | Night **₹475.08** · Day **₹575.30** |
| 5 | On-time delivery %, night vs day | Night **80.31%** · Day **66.58%** |
| 6 | Contribution margin per order (56 nights) | Night **−₹21.52** · Day **+₹97.17** *(ex-refund: −₹24.36 / +₹94.88)* |
| 7 | City with worst night margin per order | **Hyderabad** (−₹52.14/order; −₹263,896 total) |
| 8 | Night repeat rate (2+ night orders) | **85.72%** (7,687 / 8,968; control = 83.26%) |
| 9 | Refund rate (refunded GMV / GMV %) | Night **2.72%** · Day **1.81%** |
| 10 | Duplicate order rows removed | **3,702** (1,133 exact + 2,569 city/UTC-hidden) |
| 11 | Raw rows stamped in UTC | **102,224** (`source_system = 'legacy_pos'`) |
| 12 | Night orders/user (free vs control) & lift | **0.7467** vs **0.6501** (**+14.85%** pooled; **−0.03%** in Week 16) |

---

## Run Locally

```bash
pip install -r requirements.txt
python src/pipeline.py          # Clean CSVs, build SQLite DB, verify all 12 SQL answers
python src/analytics.py         # Margins, A/B stats, day-halo check, 4-week forecast
python src/generate_charts.py   # Save 11 charts to outputs/charts/
python src/build_notebook.py    # Run & save executed Jupyter notebook
python src/build_reports.py     # Build CFO Memo & Full Report PDFs
streamlit run app/dashboard.py  # Open live dashboard
```
