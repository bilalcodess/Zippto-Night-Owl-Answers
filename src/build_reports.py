"""
Generates warm editorial, plain-English Markdown, HTML, and crisp PDFs via headless Edge:
  1. reports/CFO_Memo.md / .html / .pdf               (STRICTLY 1 PAGE!)
  2. reports/Zippto_Night_Owl_Report.md / .html / .pdf (M1-M7 + Bonus 1-3)

Editorial palette (Financial Times / Economist feel):
  * Paper tint #FAF8F4 / white cards #FFFFFF / stone rules #E5E1D8
  * Charcoal ink #1A1D21 / Georgia serif headlines / clean sans-serif body
  * Semantic bold colors: Green #067647 | Red #B42318 | Blue #1D4ED8 | Amber #B54708
"""

from __future__ import annotations

import base64
import html
import json
import subprocess
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src import ask_data

ROOT = Path(__file__).resolve().parent.parent
TABLES = ROOT / "outputs" / "tables"
CHARTS = ROOT / "outputs" / "charts"
REPORTS = ROOT / "reports"
EDGE_EXE = Path(r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe")

LIVE_DASHBOARD_URL = "https://zippto-night-owl-answers-hjgkoaubdmqrzj9bpccaah.streamlit.app/"
DRIVE_REPORT_URL = "https://drive.google.com/file/d/1QL4pWAAtWtwcM4zg5nLbpk8ivy5Hfyy-/view?usp=sharing"
GITHUB_URL = "https://github.com/bilalcodess/Zippto-Night-Owl-Answers"


def img_data_uri(filename: str) -> str:
    b64 = base64.b64encode((CHARTS / filename).read_bytes()).decode("ascii")
    return f"data:image/png;base64,{b64}"


def df_to_html_table(df: pd.DataFrame, max_col_width: str = "240px") -> str:
    heads = "".join(f"<th>{html.escape(str(c))}</th>" for c in df.columns)
    rows_html = []
    for _, r in df.iterrows():
        cells = "".join(f'<td style="max-width:{max_col_width}">{html.escape(str(v))}</td>' for v in r.values)
        rows_html.append(f"<tr>{cells}</tr>")
    return f'<table><thead><tr>{heads}</tr></thead><tbody>{"".join(rows_html)}</tbody></table>'


def df_to_md_table(df: pd.DataFrame) -> str:
    cols = list(df.columns)
    header = "| " + " | ".join(str(c) for c in cols) + " |"
    sep = "| " + " | ".join("---" for _ in cols) + " |"
    body = ["| " + " | ".join(str(v).replace("\n", " ").replace("|", "\\|") for v in row) + " |" for row in df.values]
    return "\n".join([header, sep] + body)


def note_html(body_html: str) -> str:
    return f'<p class="story-note">{body_html}</p>'


def story_html(label: str, title: str, body_html: str, action_html: str = "", cls: str = "") -> str:
    act = f'<div class="story-act"><b>What to do:</b> {action_html}</div>' if action_html else ""
    return (
        f'<div class="story {cls}">'
        f'<div class="story-k">{label}</div>'
        f'<div class="story-t">{title}</div>'
        f'<p>{body_html}</p>{act}</div>'
    )


def render_pdf(html_path: Path, pdf_path: Path) -> bool:
    if not EDGE_EXE.exists():
        print(f"WARN: Edge not found at {EDGE_EXE}")
        return False
    cmd = [
        str(EDGE_EXE),
        "--headless",
        "--disable-gpu",
        "--no-pdf-header-footer",
        f"--print-to-pdf={pdf_path}",
        html_path.resolve().as_uri(),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if res.returncode == 0 and pdf_path.exists():
        print(f"Rendered PDF: {pdf_path} ({pdf_path.stat().st_size / 1024:.1f} KB)")
        return True
    print(f"WARN: PDF render failed for {pdf_path.name}: {res.stderr}")
    return False


def build_cfo_memo(ctx: dict) -> None:
    ue_s = ctx["ue_scenarios"]
    wk9 = ctx["exp_wk"].iloc[0]
    wk16 = ctx["exp_wk"].iloc[-1]

    sc_rows = []
    for idx, label in [
        (0, "Today (50% free, 16 stores)"),
        (1, "Bring back ₹25 fee (16 stores)"),
        (3, "GUR/HYD 4→2 (85% orders kept)"),
        (2, "Target: GUR/HYD 4→2 (100% kept)"),
        (6, "Fallback: Pause GUR/HYD (8 stores)"),
    ]:
        r = ue_s.iloc[idx]
        sc_rows.append({
            "Option": label,
            "Stores": int(r["night_stores"]),
            "8-Wk Orders": f"{int(r['est_8wk_orders']):,}",
            "8-Wk Profit": f"+₹{r['pnl_8wk']:,.0f}" if r["pnl_8wk"] >= 0 else f"−₹{abs(r['pnl_8wk']):,.0f}",
            "Per Year": f"+₹{r['annualized_pnl']:,.0f}" if r["annualized_pnl"] >= 0 else f"−₹{abs(r['annualized_pnl']):,.0f}",
        })
    sc_df = pd.DataFrame(sc_rows)

    md_text = f"""# CFO Memo — Zippto Night Owl (Midnight–4 AM Delivery)

**To:** CFO  |  **From:** Data Analytics  |  **Date:** 22 Dec 2026  |  **Period:** 28 Sep – 22 Nov 2026 (8 weeks, 29,343 night orders)

## Decision: Fix and Focus (Do Not Shut Down — Stop Free Delivery)

Right now, Zippto loses **₹21.52 on every night order** (total loss: **₹6.32 lakh** in 8 weeks), while day orders make **₹97.17**. We should **not** shut down midnight delivery everywhere, and we should **not** keep free night delivery.

1. **Stop free night delivery now** and bring back the **₹25 fee** for everyone (saves **₹3.94 lakh** in waived fees every 8 weeks).
2. **Keep Bengaluru and Mumbai open (4 night stores each) at ₹25.** Bengaluru makes **+₹72.6k** and Mumbai is almost break-even (**−₹9.1k**).
3. **Test cutting Gurugram and Hyderabad from 4 night stores to 2.** Pilot Hyderabad first. If orders kept fall below **86.1%**, pause night delivery in both cities (**+₹63.5k** floor; overall Night Owl breaks even at **75.5%**).
4. **Fix night packing quality.** Night orders get refunded **4.62%** of the time vs **2.99%** by day — even when delivered on time.

## Three Key Findings

1. **Fixed store costs and free delivery cause the loss — not Bengaluru.** Keeping 16 stores open every night costs **₹20.6 lakh** in 8 weeks (**₹2,300/store-night**). With the ₹25 fee back, **Bengaluru gets 42.4 orders/night** (above the **37.1** break-even) and makes **+₹72.6k**. **Gurugram (21.4/night, −₹222.5k)** and **Hyderabad (21.6/night, −₹209.3k)** cause all the remaining losses.
2. **Free delivery stopped working after Week 9.** Over 8 weeks it showed **+14.85%** more night orders, but week by week the extra orders fell from **+{wk9['lift_pct']:.1f}%** (Week 9) to **{wk16['lift_pct']:+.2f}%** (Week 16). It did not bring in more new night buyers overall (**21.53% vs 21.18%**), and it lost **₹14.16 per customer** total.
3. **Night orders did not lift day orders — and refunds are too high.** Customers paying ₹25 still repeat at **83.3%**, so free delivery is not needed for habit. We found **no clear proof** that night users order more during the day (**+0.033** orders in 8 weeks, too small to count). Night refunds are **1.5× higher** than day even when orders arrive on time (**4.68% vs 4.40%** late), pointing to wrong or missing items during night packing.

## 8-Week & Yearly Comparison (At ₹25 Fee)

{df_to_md_table(sc_df)}

## Risks & Plan
- **If fewer customers stay after cutting stores:** Pausing GUR/HYD (**+₹63.5k**) beats running 2 hubs if retention drops below **86.1%**. *Guardrail:* Pilot Hyderabad for 4 weeks first and keep 15-min on-time delivery above **78%**.
- **Long-term habit beyond 8 weeks:** Keep Bengaluru and Mumbai open and track 90–180 day repeat orders before making bigger cuts.
- **Higher fees above ₹25:** Our data only tested ₹0 and ₹25. Test ₹30 in 2 Bengaluru stores before changing fees everywhere.
"""
    (REPORTS / "CFO_Memo.md").write_text(md_text, encoding="utf-8")

    chart_uri = img_data_uri("07_experiment_novelty_decay.png")
    html_text = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>CFO Memo — Zippto Night Owl</title>
<style>
  @page {{ size: A4; margin: 7mm 10mm; }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #2D3138; font-size: 8.1pt; line-height: 1.32; margin: 0; background: #FFFFFF; }}
  .top-rule {{ border-top: 3.5px solid #1A1D21; border-bottom: 1px solid #D6D1C6; padding: 8px 0 7px 0; margin-bottom: 7px; display: flex; justify-content: space-between; align-items: flex-end; }}
  .kicker {{ font-size: 6.7pt; text-transform: uppercase; letter-spacing: 0.1em; color: #667085; font-weight: 700; margin-bottom: 2px; }}
  h1 {{ font-family: Georgia, 'Times New Roman', serif; font-size: 16pt; color: #1A1D21; margin: 0 0 2px 0; line-height: 1.1; }}
  .meta {{ font-size: 7.2pt; color: #667085; }}
  .stamp {{ border: 1.8px solid #0F5132; color: #0F5132; font-weight: 700; font-size: 7.8pt; padding: 4px 10px; text-transform: uppercase; letter-spacing: 0.06em; white-space: nowrap; background: #F0FDF4; }}
  .pos {{ color: #067647; font-weight: 700; }} .neg {{ color: #B42318; font-weight: 700; }}
  .key {{ color: #1D4ED8; font-weight: 700; }} .warn {{ color: #B54708; font-weight: 700; }}

  .kpis {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 6px; margin-bottom: 7px; }}
  .kpi {{ background: #FAF8F4; border: 1px solid #E5E1D8; border-top: 2px solid #D6D1C6; padding: 5px 6px; text-align: center; }}
  .kpi .v {{ font-family: Georgia, serif; font-size: 11.2pt; font-weight: 700; color: #1A1D21; }}
  .kpi .v.r {{ color: #B42318; }} .kpi .v.g {{ color: #067647; }} .kpi .v.b {{ color: #1D4ED8; }}
  .kpi .l {{ font-size: 6.2pt; color: #667085; text-transform: uppercase; letter-spacing: 0.04em; margin-top: 1px; font-weight: 600; }}

  .lead {{ background: #FAF8F4; border-left: 4px solid #0F5132; border-top: 1px solid #E5E1D8; border-right: 1px solid #E5E1D8; border-bottom: 1px solid #E5E1D8; padding: 6px 10px; margin-bottom: 7px; font-size: 7.9pt; }}
  .lead b.hd {{ font-family: Georgia, serif; font-size: 9.2pt; color: #1A1D21; display: block; margin-bottom: 2px; }}
  .lead ol {{ margin: 2px 0 0 16px; padding: 0; }} .lead li {{ margin-bottom: 1.5px; }}

  h3 {{ font-family: Georgia, serif; font-size: 9.4pt; color: #1A1D21; margin: 7px 0 3.5px 0; border-bottom: 1px solid #D6D1C6; padding-bottom: 2px; }}
  .cols3 {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 7px; margin-bottom: 6px; }}
  .card {{ border: 1px solid #E5E1D8; background: #FFFFFF; padding: 6px 8px; }}
  .card .ck {{ font-size: 6.3pt; text-transform: uppercase; letter-spacing: 0.06em; color: #667085; font-weight: 700; margin-bottom: 2px; }}
  .card h4 {{ font-family: Georgia, serif; font-size: 8.3pt; color: #1A1D21; margin: 0 0 3px 0; }}
  .card p {{ margin: 0; font-size: 7.25pt; line-height: 1.35; color: #2D3138; }}

  .mid {{ display: grid; grid-template-columns: 1.05fr 1fr; gap: 9px; margin-bottom: 6px; align-items: start; }}
  .mid img {{ width: 100%; border: 1px solid #E5E1D8; }}
  .mid table td:nth-child(4), .mid table td:nth-child(5) {{ white-space: nowrap; }}
  tr.row-hi td {{ background: #F0FDF4; font-weight: 700; color: #067647; }}
  tr.row-fb td {{ background: #EFF6FF; font-weight: 600; color: #1D4ED8; }}
  .cfo-page {{ font-size: 7.8pt; line-height: 1.3; page-break-inside: avoid; }}
  .cfo-top {{ border-top: 3.5px solid #1A1D21; border-bottom: 1px solid #D6D1C6; padding: 7px 0 6px 0; margin-bottom: 7px; display: flex; justify-content: space-between; align-items: flex-end; }}
  .cfo-top h2 {{ border: none; margin: 0 0 2px 0; padding: 0; font-size: 14.5pt; line-height: 1.12; }}
  .cfo-stamp {{ border: 1.8px solid #0F5132; color: #0F5132; font-weight: 700; font-size: 7.6pt; padding: 4px 10px; text-transform: uppercase; letter-spacing: 0.06em; white-space: nowrap; background: #F0FDF4; }}
  .cfo-kpis {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 5px; margin-bottom: 6px; }}
  .cfo-kpi {{ background: #FAF8F4; border: 1px solid #E5E1D8; border-top: 2px solid #D6D1C6; padding: 4.5px 5px; text-align: center; }}
  .cfo-kpi .v {{ font-family: Georgia, serif; font-size: 10.6pt; font-weight: 700; color: #1A1D21; }}
  .cfo-kpi .v.r {{ color: #B42318; }} .cfo-kpi .v.g {{ color: #067647; }} .cfo-kpi .v.b {{ color: #1D4ED8; }}
  .cfo-kpi .l {{ font-size: 6pt; color: #667085; text-transform: uppercase; font-weight: 600; margin-top: 1px; }}
  .cfo-lead {{ background: #FAF8F4; border: 1px solid #E5E1D8; border-left: 4px solid #0F5132; padding: 5.5px 9px; margin-bottom: 6px; font-size: 7.7pt; }}
  .cfo-lead ol {{ margin: 2px 0 0 15px; padding: 0; }} .cfo-lead li {{ margin-bottom: 1.5px; }}
  .cfo-cols3 {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 6px; margin-bottom: 6px; }}
  .cfo-card {{ border: 1px solid #E5E1D8; background: #FFFFFF; padding: 5.5px 7px; }}
  .cfo-card .ck {{ font-size: 6pt; text-transform: uppercase; letter-spacing: 0.06em; color: #667085; font-weight: 700; margin-bottom: 1.5px; }}
  .cfo-card h4 {{ font-family: Georgia, serif; font-size: 8.1pt; color: #1A1D21; margin: 0 0 2px 0; }}
  .cfo-card p {{ margin: 0; font-size: 7.05pt; line-height: 1.33; }}
  .cfo-mid {{ display: grid; grid-template-columns: 1.05fr 1fr; gap: 8px; margin-bottom: 6px; align-items: start; }}
  .cfo-mid img {{ width: 100%; border: 1px solid #E5E1D8; }}
  .cfo-mid table td:nth-child(4), .cfo-mid table td:nth-child(5) {{ white-space: nowrap; }}
  .cfo-page table {{ font-size: 6.9pt; margin: 3px 0; }}
  .cfo-page th {{ padding: 3px 4.5px; }}
  .cfo-page td {{ padding: 2.5px 4.5px; }}
  .cfo-page h3 {{ font-size: 9pt; margin: 6px 0 3px 0; border-bottom: 1px solid #D6D1C6; padding-bottom: 1.5px; }}
  .cfo-risk {{ border: 1px solid #E5E1D8; border-top: 2.5px solid #B54708; padding: 4.5px 6.5px; font-size: 6.9pt; background: #FFFCF5; }}
  .cfo-risk b {{ color: #B54708; display: block; margin-bottom: 1.5px; font-size: 7.1pt; }}
  .b3-box {{ border: 1px solid #E5E1D8; background: #FFFFFF; padding: 7px 10px; margin: 7px 0; page-break-inside: avoid; }}
  .b3-q {{ font-family: Georgia, serif; font-size: 8.9pt; font-weight: 700; color: #1A1D21; margin-bottom: 3px; }}
  table {{ width: 100%; border-collapse: collapse; font-size: 7.15pt; }}
  th {{ background: #F2EFE9; color: #1A1D21; text-align: left; padding: 3.5px 5px; font-weight: 700; border-top: 1.5px solid #1A1D21; border-bottom: 1px solid #D6D1C6; }}
  td {{ padding: 3px 5px; border-bottom: 1px solid #EFECE6; color: #2D3138; }}
  .mid table td:nth-child(4), .mid table td:nth-child(5) {{ white-space: nowrap; }}
  tr:nth-child(4) td {{ background: #F0FDF4; font-weight: 700; color: #067647; }}
  tr:nth-child(5) td {{ background: #EFF6FF; font-weight: 600; color: #1D4ED8; }}

  .risk {{ border: 1px solid #E5E1D8; border-top: 2.5px solid #B54708; padding: 5px 7px; font-size: 7.05pt; background: #FFFCF5; }}
  .risk b {{ color: #B54708; display: block; margin-bottom: 1.5px; font-size: 7.3pt; }}
  .foot {{ margin-top: 6px; padding-top: 3px; border-top: 1px solid #D6D1C6; font-size: 6.5pt; color: #667085; display: flex; justify-content: space-between; white-space: nowrap; }}
</style></head><body>
  <div class="top-rule">
    <div>
      <div class="kicker">Zippto Night Owl &nbsp;·&nbsp; Executive Decision Memo</div>
      <h1>Should we keep midnight delivery and free night delivery?</h1>
      <div class="meta"><b>To:</b> CFO &nbsp;|&nbsp; <b>From:</b> Data Analytics &nbsp;|&nbsp; <b>Date:</b> 22 Dec 2026 &nbsp;|&nbsp; <b>Data:</b> 28 Sep–22 Nov 2026 (29,343 night orders, 42,000 users)</div>
    </div>
    <div class="stamp">Fix &amp; Focus</div>
  </div>

  <div class="kpis">
    <div class="kpi"><div class="v r">−₹21.52</div><div class="l">Loss / Night Order (Day +₹97)</div></div>
    <div class="kpi"><div class="v r">−₹6.32L</div><div class="l">8-Wk Night Loss</div></div>
    <div class="kpi"><div class="v r">−0.03%</div><div class="l">Extra Orders in Week 16</div></div>
    <div class="kpi"><div class="v b">83.3%</div><div class="l">Repeat Rate Paying ₹25</div></div>
    <div class="kpi"><div class="v g">+₹63.5k</div><div class="l">Floor Profit / 8 Wks*</div></div>
  </div>

  <div class="lead">
    <b class="hd">Recommended Plan: Fix the fee and store count — do not shut everything down.</b>
    <ol>
      <li><span class="pos">Stop free night delivery now</span> and bring back the <span class="key">₹25 fee</span> for everyone (saves <span class="pos">₹3.94 lakh</span> every 8 weeks).</li>
      <li><span class="pos">Keep Bengaluru and Mumbai open</span> (4 night stores each) at ₹25 — Bengaluru makes <span class="pos">+₹72.6k</span> and Mumbai is almost break-even (<span class="warn">−₹9.1k</span>).</li>
      <li><span class="warn">Test cutting Gurugram and Hyderabad from 4 stores to 2.</span> Pilot Hyderabad first; pause both cities if orders kept drop below <span class="pos">86.1%</span> (overall break-even: 75.5%).</li>
      <li><span class="warn">Check night packing quality</span> to lower refunds from <span class="neg">4.62%</span> toward the day rate of <span class="pos">2.99%</span>.</li>
    </ol>
  </div>

  <h3>Three Simple Findings</h3>
  <div class="cols3">
    <div class="card">
      <div class="ck">1 · Profit &amp; Costs</div>
      <h4>Tier-1 works at ₹25. Tier-2 loses money.</h4>
      <p>Keeping 16 stores open at night costs <span class="key">₹20.6 lakh</span> in 8 weeks (₹2,300/store-night). With ₹25 back, a store needs <span class="key">37.1 orders/night</span> to break even (vs <span class="neg">61.7</span> at ₹0). Bengaluru gets <span class="pos">42.4/night (+₹72.6k)</span> and Mumbai <span class="warn">36.5/night (−₹9.1k)</span>. Gurugram (<span class="neg">21.4/night, −₹222.5k</span>) and Hyderabad (<span class="neg">21.6/night, −₹209.3k</span>) drive all the losses.</p>
    </div>
    <div class="card">
      <div class="ck">2 · Free Delivery Test</div>
      <h4>Extra orders wore off by Week 16.</h4>
      <p>Both groups started equal (50.2% vs 49.8% split). The 8-week average showed <span class="key">+14.85%</span> more night orders, but week by week it fell from <span class="key">+36.6%</span> (Week 9) to <span class="neg">−0.03%</span> (Week 16). It did <span class="neg">not</span> bring in more new night buyers overall (21.5% vs 21.2%). Overall profit fell <span class="neg">₹14.16 per customer</span>.</p>
    </div>
    <div class="card">
      <div class="ck">3 · Habit &amp; Refunds</div>
      <h4>No day lift, and too many night refunds.</h4>
      <p>Customers paying ₹25 still reorder <span class="key">83.3%</span> of the time, so free delivery is not needed for repeat orders. Night users did <span class="warn">not</span> clearly order more during the day (<span class="warn">+0.033 orders</span> in 8 weeks, too small to count). Night orders are refunded <span class="neg">1.5× more</span> even when on time (4.68% vs 4.40% late) — a packing issue, not slow riders.</p>
    </div>
  </div>

  <div class="mid">
    <div>
      <h3 style="margin-top:0">8-Week &amp; Yearly Options (At ₹25 Fee)</h3>
      {df_to_html_table(sc_df)}
      <div style="font-size:6.6pt; color:#667085; margin-top:3px;">Uses steady ₹25-fee control orders (49.8% of users) so Week 9–10 free-delivery excitement is removed. Standard <code>cost_sheet.json</code> formula; also deducting refunds shifts night margin by −₹2.84/order (same plan).</div>
    </div>
    <div>
      <h3 style="margin-top:0">Free Delivery Extra Orders by Week</h3>
      <img src="{chart_uri}" alt="Weekly free delivery lift">
    </div>
  </div>

  <h3>Key Risks &amp; Checks</h3>
  <div class="cols3">
    <div class="risk"><b>1. Losing customers if stores close</b>Cutting GUR/HYD 4→2 beats pausing both cities (+₹63.5k) only if <span class="pos">86.1%+</span> of orders stay. Pilot Hyderabad 4 weeks first; keep on-time delivery above 78%.</div>
    <div class="risk"><b>2. Long-term habit (past 8 weeks)</b>8 weeks cannot prove whether night orders build loyalty next year. Keep Bengaluru &amp; Mumbai open and watch 90–180 day repeat orders.</div>
    <div class="risk"><b>3. Price changes &amp; refund leaks</b>Only ₹0 and ₹25 were tested. Do not raise fees to ₹30–35 everywhere without a small city test first. Audit night store packing to cut ₹3.79L in refunds.</div>
  </div>

  <h3>90-Day Rollout Plan</h3>
  <table>
    <thead><tr><th style="width:15%">When</th><th style="width:45%">What to Do</th><th style="width:20%">Team</th><th style="width:20%">Target</th></tr></thead>
    <tbody>
      <tr><td><b>Days 1–30</b></td><td>Bring back the ₹25 night fee for all users; start night packing checks; prepare Hyderabad 2-hub pilot.</td><td>Growth, Ops, Finance</td><td>₹25 fee live; refunds &lt;3.8%</td></tr>
      <tr><td><b>Days 31–60</b></td><td>Run Hyderabad 4→2 pilot; track orders kept &amp; delivery speed; test ₹30 fee in 2 Bengaluru stores.</td><td>City Ops, Pricing</td><td>86.1%+ kept; on-time &ge;78%</td></tr>
      <tr><td><b>Days 61–90</b></td><td>Cut Gurugram 4→2 if Hyderabad passes (else pause both); review Mumbai 4→3 &amp; NIGHT15 coupon.</td><td>CFO, VP Ops</td><td>Profit &ge; +₹63.5k/8w (up to +₹146.9k)</td></tr>
    </tbody>
  </table>

  <div class="foot">
    <span>*Floor = Pause GUR/HYD (BLR+MUM 8 stores @ ₹25). Upside = +₹146.9k/8 wks (+₹9.6L/yr) if 2-hub stores keep 100% orders. 316,981 clean orders; 12/12 SQL checks passed.</span>
    <span>Page 1 of 1</span>
  </div>
</body></html>"""
    hp = REPORTS / "CFO_Memo.html"
    hp.write_text(html_text, encoding="utf-8")
    render_pdf(hp, REPORTS / "CFO_Memo.pdf")


def build_full_report(ctx: dict) -> None:
    ans = ctx["answers"]
    dq = ctx["dq_audit"]
    dup = ctx["dq_dup"]
    city_m = ctx["dq_city"]
    wr = ctx["wrong_right"]
    ue_hb = ctx["ue_hb"]
    ue_st = ctx["ue_store"]
    ue_sc = ctx["ue_scenarios"]
    ue_sens = ctx["ue_sens"]
    ue_ss = ctx["ue_ss"]
    ue_promo = ctx["ue_promo"]
    srm = ctx["exp_srm"]
    bal = ctx["exp_bal"]
    itt = ctx["exp_itt"]
    po = ctx["exp_po"]
    wk = ctx["exp_wk"]
    hte = ctx["exp_hte"]
    nov = ctx["nov"]
    halo = ctx["halo"]
    bt = ctx["fc_bt"]
    fc_c = ctx["fc_city"]
    s = ctx["summary"]

    # Clean compact display tables so zero columns clip on A4
    ue_hb_disp = ue_hb[["hour_band", "orders", "aov", "discount_per_order", "delivery_fee_per_order", "net_revenue_per_order", "rider_cost_per_order", "packaging_cost_per_order", "store_cost_per_order", "cm_per_order", "cm_total", "on_time_pct", "refund_gmv_pct"]].round(2).copy()
    ue_hb_disp.columns = ["Time Band", "Orders", "AOV", "Disc", "Fee", "NetRev", "Rider", "Pkg", "Store", "Profit/Ord", "Total ₹", "On-Time%", "Ref%"]

    ue_ss_disp = ue_ss.round(2).copy()
    ue_ss_disp.columns = ["City", "Ctrl Ord", "Est Ord@25", "Ord/Night", "Pre-Store", "Break-Even", "Store Cost", "8w Profit", "Profit/Ord"]

    ue_sc_disp = ue_sc[["scenario", "night_stores", "est_8wk_orders", "pnl_8wk", "pnl_per_order", "annualized_pnl", "delta_vs_status_quo_8wk"]].round(1).copy()
    ue_sc_disp.columns = ["Option", "Stores", "8w Ord", "8w Profit", "Per Ord", "Yearly ₹", "vs Today"]

    ue_st_disp = ue_st[["city", "store_id", "orders", "orders_per_store_night", "aov", "cm_before_store_per_order", "store_cost_per_order", "cm_per_order", "cm_total"]].round(2).copy()
    ue_st_disp.columns = ["City", "Store", "Orders", "Ord/Night", "AOV", "Pre-Store", "Store/Ord", "Profit/Ord", "8w Total"]

    ue_sens_disp = ue_sens.round(2).copy()
    ue_sens_disp.columns = ["Period", "Orders", "Spec CM/Ord", "Ex-Refund CM", "Prop-Refund", "Spec Total ₹", "Ex-Ref Total ₹"]

    ue_promo_disp = ue_promo[["promo_code", "experiment_group", "orders", "aov", "discount_per_order", "delivery_fee_per_order", "cm_before_store_per_order", "refund_gmv_pct"]].round(2).copy()
    ue_promo_disp.columns = ["Promo", "Group", "Orders", "AOV", "Discount", "Fee", "Pre-Store", "Ref%"]

    ans_summary = ans[["q_num", "question", "answer"]].copy()
    ans_summary.columns = ["#", "Question", "Verified Answer"]

    city_disp = city_m[["canonical_city", "raw_city_repr", "raw_rows", "is_non_canonical"]].copy()
    city_disp.columns = ["Clean City", "Raw Spelling", "Raw Rows", "Was Messy?"]

    hte_disp = hte[["city", "treat_orders_per_user", "control_orders_per_user", "lift_pct", "p_value", "treat_conv_pct", "control_conv_pct", "treat_cm_per_user", "control_cm_per_user"]].round(3).copy()
    hte_disp.columns = ["City", "Free/User", "₹25/User", "Lift %", "p-val", "Free Buy%", "₹25 Buy%", "Free ₹/U", "₹25 ₹/U"]

    po_disp = po.copy()
    po_disp.columns = ["Metric", "Free Delivery", "₹25 Control", "Diff", "Low 95%", "High 95%", "p-val"]
    for c in ["Free Delivery", "₹25 Control", "Diff", "Low 95%", "High 95%"]:
        po_disp[c] = po_disp[c].round(3)
    po_disp["p-val"] = po_disp["p-val"].apply(lambda v: "<0.001" if v < 0.001 else f"{v:.3f}")

    itt_disp = itt[["metric", "treat_mean", "control_mean", "abs_diff", "lift_pct", "boot_ci_95_lo", "boot_ci_95_hi", "p_welch"]].copy()
    itt_disp.columns = ["Outcome (Per Assigned User)", "Free", "₹25 Ctrl", "Diff", "Lift %", "Boot Lo", "Boot Hi", "p-val"]
    for c in ["Free", "₹25 Ctrl", "Diff", "Boot Lo", "Boot Hi"]:
        itt_disp[c] = itt_disp[c].round(4)
    itt_disp["Lift %"] = itt_disp["Lift %"].apply(lambda v: f"{v:+.2f}%")
    itt_disp["p-val"] = itt_disp["p-val"].apply(lambda v: "<0.001" if v < 0.001 else f"{v:.3f}")

    ai_table = pd.DataFrame([
        ["Naive drop_duplicates()", "Checked order_id uniqueness after fixing city names and UTC→IST.", "Caught 2,569 hidden duplicates (true count: 3,702, not 1,133)."],
        ["Filtering refunds by refund date", "Checked time gap between parent orders and -R rows (always +6 hrs).", "Stopped 2,946 day refunds from being counted as night (2.72% true vs 3.71% fake)."],
        ["Store-night grid to max date of all rows (2nd AI run)", "Checked row statuses on 2026-11-23: 36 refund rows, 0 delivered orders.", "Avoided 16 fake store-nights (₹36,800) that pushed Night CM to −₹25.62 instead of −₹24.36."],
        ["My own Q12 SQL rounding", "Cross-checked 14.854998% directly instead of double-rounding at 4 decimals.", "Fixed +14.86% to exact +14.85%."],
        ["Taking 8-week test average at face value", "Broke the A/B test down week by week from Week 9 to Week 16.", "Found the extra orders fell from +36.6% to −0.03% — stopping a wasteful fee waiver."],
        ["SQLite slow views & OLS NaN crash", "Timed every query and ran every model end-to-end.", "Cut query time from >180s to <0.25s and fixed a pandas index mismatch."],
        ["CFO Memo PDF overflow & chart arrow", "Opened and visually checked every rendered PDF page and PNG chart.", "Pulled footer back onto Page 1 of 1 and moved label off the bar."],
    ], columns=["What AI / First Pass Got Wrong", "How I Caught & Fixed It", "Why It Mattered"])

    ans_md = [
        f"### Q{r.q_num}. {r.question}\n- **Answer:** **{r.answer}**\n- **Note:** {r.notes}\n\n```sql\n{r.sql_query}\n```\n"
        for r in ans.itertuples()
    ]

    # Build full CFO scenario table (shared between PDF M6 full page and MD)
    cfo_sc_rows = []
    for idx, label in [
        (0, "Today (50% free, 16 stores)"),
        (1, "Bring back ₹25 fee (16 stores)"),
        (3, "GUR/HYD 4→2 (85% orders kept)"),
        (2, "Target: GUR/HYD 4→2 (100% kept)"),
        (6, "Fallback: Pause GUR/HYD (8 stores)"),
    ]:
        rr = ue_sc.iloc[idx]
        cfo_sc_rows.append({
            "Option": label,
            "Stores": int(rr["night_stores"]),
            "8-Wk Orders": f"{int(rr['est_8wk_orders']):,}",
            "8-Wk Profit": f"+₹{rr['pnl_8wk']:,.0f}" if rr["pnl_8wk"] >= 0 else f"−₹{abs(rr['pnl_8wk']):,.0f}",
            "Per Year": f"+₹{rr['annualized_pnl']:,.0f}" if rr["annualized_pnl"] >= 0 else f"−₹{abs(rr['annualized_pnl']):,.0f}",
        })
    cfo_sc_df = pd.DataFrame(cfo_sc_rows)

    def df_to_cfo_html(df: pd.DataFrame) -> str:
        heads = "".join(f"<th>{html.escape(str(c))}</th>" for c in df.columns)
        rhtml = []
        for i, (_, rv) in enumerate(df.iterrows()):
            cls = ' class="row-hi"' if i == 3 else (' class="row-fb"' if i == 4 else "")
            cells = "".join(f"<td>{html.escape(str(v))}</td>" for v in rv.values)
            rhtml.append(f"<tr{cls}>{cells}</tr>")
        return f'<table><thead><tr>{heads}</tr></thead><tbody>{"".join(rhtml)}</tbody></table>'

    # Execute 3 live Bonus 3 "Ask the Data" sample queries straight from outputs/zippto.db!
    b3_prompts = [
        "Who are the top 10 riders by night orders?",
        "Why are night refunds higher? Compare on-time vs late refunds",
        "Show night orders by day of the week",
    ]
    b3_results = [ask_data.ask(q, ROOT / "outputs" / "zippto.db") for q in b3_prompts]
    b3_md_blocks = []
    b3_html_blocks = []
    for i, res in enumerate(b3_results, 1):
        b3_md_blocks.append(
            f"### Example {i}: \"{res['question']}\"\n"
            f"{res['intro']}\n\n```sql\n{res['sql']}\n```\n\n{df_to_md_table(res['df'])}\n"
        )
        b3_html_blocks.append(
            f'<div class="b3-box">'
            f'<div class="b3-q">Example {i}: &ldquo;{html.escape(res["question"])}&rdquo;</div>'
            f'<p style="font-size:7.6pt; margin:0 0 4px 0; color:#475467;">{html.escape(res["intro"])}</p>'
            f'<pre style="margin-bottom:5px;"><code>{html.escape(res["sql"])}</code></pre>'
            f'{df_to_html_table(res["df"])}'
            f'</div>'
        )
    b3_topics_df = pd.DataFrame([
        ["Data cleanup counts", "duplicates, utc, test, clean, raw", "Returns raw rows, duplicates removed, UTC rows, test orders, refunds, and final delivered count."],
        ["City profit & GMV", "city, gmv, worst, lose, Bengaluru/Mumbai/Gurugram/Hyderabad", "Ranks cities by sales, night profit before/after store cost, and on-time %."],
        ["Store economics", "store, store_id", "Breaks down all 16 night-enabled stores (orders/night, fixed cost/order, 8-week profit)."],
        ["Night vs Day summary", "night vs day, compare, overview", "Orders, share %, sales, basket size, on-time %, refunds, revenue, and profit per order."],
        ["Weekly free-delivery lift", "week + lift/free/control/novelty", "Week 9 to 16 orders and % lift comparing ₹0 fee vs ₹25 fee."],
        ["A/B test totals", "experiment, free delivery, control, A/B", "8-week buyers, conversion %, orders/user, fee, and profit before store cost."],
        ["Hourly breakdown", "hour, midnight, 1 am, 2 am, 3 am", "Hour-by-hour orders, basket size, rider pay, on-time %, refunds, and profit."],
        ["Promo codes", "promo, NIGHT15, SAVE15, discount", "Compares orders, discount, fee, refund %, and profit across promo codes."],
        ["Repeat rates", "repeat, habit, loyalty, frequency", "Night buyers, 2+ repeat buyers, repeat %, and average orders per buyer by city and group."],
        ["Refunds (on-time vs late)", "refund, return, missing", "Splits night and day refunds by on-time vs late deliveries."],
        ["Late deliveries / SLA", "late, delay, on-time, minute", "Average promised vs actual minutes, on-time %, and late order count by city."],
        ["Top riders & weekday demand", "rider / day of week / weekend", "Top 10 riders by orders/speed/refunds, or night demand across Monday–Sunday."],
    ], columns=["Question Type", "Trigger Words", "What Query Returns"])

    md_text = f"""# Zippto Night Owl (v1.1) — Complete Analysis Report

**Quick Links:** [Live Dashboard]({LIVE_DASHBOARD_URL}) · [Public Report PDF]({DRIVE_REPORT_URL}) · [GitHub Repo]({GITHUB_URL}) · [1-Page CFO Memo](./CFO_Memo.pdf)

## Executive Summary

**About this data:** The dataset covers **16 weeks (3 Aug – 22 Nov 2026)** across **4 cities** (Bengaluru, Mumbai, Gurugram, Hyderabad), **28 dark stores** (16 open at night), **240 riders**, and **42,000 customers**. In Weeks 1–8, Zippto delivered only during the day (6 AM–midnight). On **28 Sep 2026 (Week 9)**, Zippto started midnight–4 AM delivery and randomly split all 42,000 customers in half: **21,098 got ₹0 night delivery** and **20,902 paid ₹25**.

Zippto added midnight-to-4 AM delivery across 4 cities 8 weeks ago and gave free delivery to half of its users. **Right now, night orders lose ₹21.52 each** (total loss: **₹6.32 lakh** in 8 weeks), while day orders make **₹97.17**.

Free delivery looked helpful over all 8 weeks (**+14.85%** more night orders), but it only created excitement at launch (**+36.6%** in Week 9) and wore off to **−0.03%** by Week 16. It gave away **₹3.94 lakh** in fees and did **not** make people order more during the day.

**What to do:** Stop free night delivery now and bring back the **₹25 fee**. Keep **Bengaluru** (+₹72.6k) and **Mumbai** (−₹9.1k, almost break-even) open. Test cutting **Gurugram and Hyderabad from 4 night stores to 2** — if they keep at least **86.1%** of orders, that beats shutting them down (**+₹63.5k** floor, up to **+₹146.9k** per 8 weeks). Also check night packing quality, because night orders are refunded **1.5× more often** even when on time.

**Who is right — CFO or Growth?** Both are partly right. **Growth is right** that customers build a night habit (**83.3% repeat rate** even paying ₹25). **The CFO is right** that free delivery and low-volume stores in Gurugram and Hyderabad are losing cash. Keeping Tier-1 open at ₹25 fixes both.

---

## M1. Data Cleanup
We started with **340,249 raw rows** and ended with **316,981 clean delivered orders**. Three hidden issues would have given wrong answers: disguised duplicates (`3,702` vs `1,133`), `102,224` UTC timestamps needing `+5h30m` conversion to IST, and refund rows stamped exactly `+6 hours` later (which also creates 36 refund-only rows on `2026-11-23` — a fake 57th day if not filtered).

{df_to_md_table(dq[["step", "issue", "raw_rows_affected", "rows_before", "rows_after", "fix"]])}

### Duplicate Types & City Name Fixes
{df_to_md_table(dup[["duplicate_type", "duplicate_pairs"]])}
{df_to_md_table(city_disp)}

### Before vs After (What Breaks Without Cleaning)
{df_to_md_table(wr)}

![Data Cleanup Waterfall](../outputs/charts/01_dq_waterfall.png)
![UTC and Refund Traps](../outputs/charts/02_utc_and_refund_traps.png)

---

## M2. Profit & Costs (Are Night Orders Making Money?)
Right now, **no**. Zippto loses **₹21.52** on every night order (total loss: **₹6.32 lakh** in 8 weeks), while day orders make **₹97.17**. The main reason is the **₹2,300 fixed cost** per store every night — plus the ₹25 free delivery waiver. With the ₹25 fee back, **Bengaluru makes money (+₹72.6k)** and **Mumbai is almost break-even (−₹9.1k)**. **Gurugram and Hyderabad still lose money** because they do not get enough orders per store at night.

### By Time of Day & Refund Sensitivity
{df_to_md_table(ue_hb_disp)}
{df_to_md_table(ue_sens_disp)}

### Steady-State Cities (@ ₹25 Fee) & Turnaround Options
{df_to_md_table(ue_ss_disp)}
{df_to_md_table(ue_sc_disp)}

### All 16 Night Stores & NIGHT15 Coupon
{df_to_md_table(ue_st_disp)}
{df_to_md_table(ue_promo_disp)}

![Margin Waterfall](../outputs/charts/03_margin_waterfall_night_vs_day.png)
![City Heatmap & Break-Even](../outputs/charts/04_city_hourband_heatmap.png)
![All 16 Night Stores](../outputs/charts/05_store_night_economics.png)
![8-Week Options](../outputs/charts/06_scenarios_pnl.png)
![Refunds vs On-Time](../outputs/charts/09_refund_ontime_paradox.png)

---

## M3. All 12 Business Questions (Quick Table + SQL Proof)
Every number below comes straight from SQLite SQL (`sql/zippto_analysis.sql`) and passed automated checks against Python.

{df_to_md_table(ans_summary)}

{chr(10).join(ans_md)}

---

## M4. Free Delivery Test (A/B Experiment)
Over all 8 weeks, free delivery looked good at first — customers placed **14.85% more night orders**. But week by week, the extra orders did not last. They were **36.6% higher in Week 9**, then fell every week down to **−0.03% in Week 16** (basically the same as customers paying ₹25). Free delivery also did not bring in more new night buyers overall (**21.53% vs 21.18%**), and it gave away **₹3.94 lakh** in fees — losing **₹14.16 per customer**.

- **Fairness checks:** Split passed (50.2% vs 49.8%, SRM p = 0.34). All starting habits balanced (`|SMD| < 0.03`).
- **Period breakdown:** Weeks 9–10 **+31.9%** → Weeks 11–14 **+12.3%** → Weeks 15–16 **+3.7% (p = 0.23, not meaningful)**.
- **Decay slope:** `{nov['panel_decay_per_wk']:+.5f}` orders/user/wk² (`p = {nov['panel_decay_p']:.2e}`). Control stayed flat (`p = 0.12`).
- **CUPED & rider crowding:** Using pre-launch day orders cuts day-order variance by **`{nov['cuped_day_orders']['variance_reduction_pct']:.1f}%`**, still finding no day-order lift (`p = 0.112`). Busy nights did not slow down control deliveries (`r = +0.004`).

{df_to_md_table(itt_disp)}
{df_to_md_table(po_disp)}
{df_to_md_table(hte_disp)}
{df_to_md_table(wk[["week_num", "treat_orders", "control_orders", "treat_orders_per_user", "control_orders_per_user", "lift_pct", "p_value", "treat_new_buyers", "control_new_buyers"]].round(4))}

![Weekly Extra Orders](../outputs/charts/07_experiment_novelty_decay.png)
![Outcomes & City Effects](../outputs/charts/08_experiment_outcomes_forest.png)

---

## M5. Interactive Dashboard
The live Streamlit dashboard (`app/dashboard.py`) is publicly accessible with no login: **{LIVE_DASHBOARD_URL}**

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
{df_to_md_table(cfo_sc_df)}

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
{df_to_md_table(ai_table)}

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

{df_to_md_table(halo.round(4))}
![Day Halo Check](../outputs/charts/10_bonus1_day_halo.png)

---

## Bonus 2 — 4-Week Night Demand Forecast (23 Nov – 20 Dec 2026)
After the launch excitement in Weeks 9–10 settled down, night demand stayed very steady across all 7 days of the week (no big weekend spike — Mondays through Sundays all average 510–539 orders/night during the test). To avoid picking a model blindly, we **held back the last 2 weeks (Weeks 15–16)** as a real test window and compared **4 forecasting models**:
- **Holt-Winters (damped trend + weekly pattern)** won with the lowest error (**RMSE = 20.25 orders/day, MAPE = 3.10%**).
- Because the experiment is ending, we show **two 4-week forecasts**: **14,157 orders** (~3,539/week) if nothing changes, and **13,653 orders** (**~3,413/week, ~488/night**) once all users pay ₹25.
- **Operational takeaway:** At **488 orders/night**, keeping 4 stores per city leaves Gurugram (`21/night`) and Hyderabad (`22/night`) far below the **37.1 break-even line**, while **2 hub stores per city** lifts all 4 cities safely above break-even (Bengaluru `85`, Mumbai `73`, Gurugram `43`, Hyderabad `43` orders/store-night).

{df_to_md_table(bt.round(2))}
{df_to_md_table(fc_c.round(1))}
![4-Week Forecast](../outputs/charts/11_bonus2_forecast.png)

---

## Bonus 3 — "Ask the Data" Natural-Language SQL Chat
To let anyone ask follow-up questions **without risking AI hallucinations or made-up numbers**, we built a deterministic natural-language-to-SQL engine (`src/ask_data.py`). Every question follows a 4-step pipeline:
1. **Detect intent & city** (keywords + city aliases like `Bangalore` → `Bengaluru`).
2. **Select a parameterized read-only SQLite query** (never lets user text mutate the DB).
3. **Run directly on the cleaned 316,981-row SQLite database** (`outputs/zippto.db`).
4. **Return the exact SQL, live table, and chart** (transparent and auditable).

### Supported Question Categories (12 Intents)
{df_to_md_table(b3_topics_df)}

### Three Live Executed Examples
{chr(10).join(b3_md_blocks)}
"""
    (REPORTS / "Zippto_Night_Owl_Report.md").write_text(md_text, encoding="utf-8")

    # Warm editorial HTML -> PDF
    def emb(name: str, caption: str) -> str:
        return f'<figure><img src="{img_data_uri(name)}"><figcaption>{caption}</figcaption></figure>'

    ans_cards = "".join(
        f'<div class="qcard"><div class="qh"><span class="qn">Q{r.q_num}</span> <b>{html.escape(r.question)}</b></div>'
        f'<div class="qa">{html.escape(r.answer)}</div>'
        f'<div class="qnote">{html.escape(r.notes)}</div>'
        f'<pre><code>{html.escape(r.sql_query)}</code></pre></div>'
        for r in ans.itertuples()
    )

    html_doc = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><title>Zippto Night Owl — Analysis Report</title>
<style>
  @page {{ size: A4; margin: 12mm 12mm; }}
  * {{ box-sizing: border-box; }}
  body {{ font-family: 'Segoe UI', Arial, sans-serif; color: #2D3138; font-size: 8.6pt; line-height: 1.46; margin: 0; background: #FFFFFF; }}
  .masthead {{ border-top: 4px solid #1A1D21; border-bottom: 1.5px solid #D6D1C6; padding: 14px 0 12px 0; margin-bottom: 12px; }}
  .mk {{ font-size: 7pt; text-transform: uppercase; letter-spacing: 0.12em; color: #667085; font-weight: 700; margin-bottom: 5px; }}
  .masthead h1 {{ font-family: Georgia, 'Times New Roman', serif; font-size: 21pt; color: #1A1D21; margin: 0 0 6px 0; line-height: 1.15; }}
  .masthead .sub {{ font-size: 9.6pt; color: #475467; margin: 0 0 8px 0; }}
  .links {{ font-size: 7.7pt; color: #475467; }}
  .links a {{ color: #0F5132; font-weight: 700; text-decoration: none; margin-right: 12px; }}

  h2 {{ font-family: Georgia, 'Times New Roman', serif; font-size: 13.5pt; color: #1A1D21; border-bottom: 1.5px solid #1A1D21; padding-bottom: 3px; margin: 16px 0 8px 0; page-break-after: avoid; }}
  h3 {{ font-family: Georgia, 'Times New Roman', serif; font-size: 10pt; color: #1A1D21; margin: 10px 0 4px 0; page-break-after: avoid; }}

  .story {{ background: #FAF8F4; border: 1px solid #E5E1D8; border-left: 4px solid #0F5132; padding: 9px 12px; margin: 6px 0 10px 0; page-break-inside: avoid; }}
  .story.alert {{ border-left-color: #B42318; }}
  .story.note {{ border-left-color: #1D4ED8; }}
  .story-k {{ font-size: 6.6pt; text-transform: uppercase; letter-spacing: 0.08em; color: #667085; font-weight: 700; margin-bottom: 2px; }}
  .story-t {{ font-family: Georgia, serif; font-size: 10.2pt; font-weight: 700; color: #1A1D21; margin-bottom: 3px; }}
  .story p {{ margin: 0; font-size: 8.3pt; line-height: 1.48; color: #2D3138; }}
  .story-act {{ margin-top: 5px; padding-top: 5px; border-top: 1px solid #E5E1D8; font-size: 8.1pt; color: #1A1D21; }}
  .story-note {{ font-size: 8pt; line-height: 1.44; color: #2D3138; background: #FFFFFF; border-left: 2.5px solid #D6D1C6; padding: 3px 8px; margin: 4px 0 6px 0; page-break-after: avoid; }}
  tr.row-hi td {{ background: #F0FDF4; font-weight: 700; color: #067647; }}
  tr.row-fb td {{ background: #EFF6FF; font-weight: 600; color: #1D4ED8; }}
  .cfo-page {{ font-size: 8.6pt; line-height: 1.44; }}
  .cfo-top {{ border-top: 3.5px solid #1A1D21; border-bottom: 1px solid #D6D1C6; padding: 8px 0 7px 0; margin-bottom: 10px; display: flex; justify-content: space-between; align-items: flex-end; }}
  .cfo-top h2 {{ border: none; margin: 0 0 2px 0; padding: 0; font-size: 14pt; line-height: 1.15; }}
  .cfo-stamp {{ border: 1.8px solid #0F5132; color: #0F5132; font-weight: 700; font-size: 8pt; padding: 4.5px 11px; text-transform: uppercase; letter-spacing: 0.06em; white-space: nowrap; background: #F0FDF4; }}
  .cfo-kpis {{ display: grid; grid-template-columns: repeat(5, 1fr); gap: 7px; margin-bottom: 10px; page-break-inside: avoid; }}
  .cfo-kpi {{ background: #FAF8F4; border: 1px solid #E5E1D8; border-top: 2px solid #D6D1C6; padding: 7px 6px; text-align: center; }}
  .cfo-kpi .v {{ font-family: Georgia, serif; font-size: 12pt; font-weight: 700; color: #1A1D21; }}
  .cfo-kpi .v.r {{ color: #B42318; }} .cfo-kpi .v.g {{ color: #067647; }} .cfo-kpi .v.b {{ color: #1D4ED8; }}
  .cfo-kpi .l {{ font-size: 6.8pt; color: #667085; text-transform: uppercase; font-weight: 600; margin-top: 2px; }}
  .cfo-lead {{ background: #FAF8F4; border: 1px solid #E5E1D8; border-left: 4px solid #0F5132; padding: 8px 12px; margin-bottom: 10px; font-size: 8.6pt; page-break-inside: avoid; }}
  .cfo-lead ol {{ margin: 4px 0 0 18px; padding: 0; }} .cfo-lead li {{ margin-bottom: 3px; }}
  .cfo-cols3 {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 8px; margin-bottom: 10px; page-break-inside: avoid; }}
  .cfo-card {{ border: 1px solid #E5E1D8; background: #FFFFFF; padding: 8px 10px; }}
  .cfo-card .ck {{ font-size: 6.8pt; text-transform: uppercase; letter-spacing: 0.06em; color: #667085; font-weight: 700; margin-bottom: 2px; }}
  .cfo-card h4 {{ font-family: Georgia, serif; font-size: 9.2pt; color: #1A1D21; margin: 0 0 4px 0; }}
  .cfo-card p {{ margin: 0; font-size: 8.2pt; line-height: 1.42; }}
  .cfo-page table {{ font-size: 8pt; margin: 6px 0 10px 0; }}
  .cfo-page th {{ padding: 4.5px 6px; }}
  .cfo-page td {{ padding: 4px 6px; }}
  .cfo-page td:nth-child(4), .cfo-page td:nth-child(5) {{ white-space: nowrap; }}
  .cfo-page h3 {{ font-size: 10.2pt; margin: 11px 0 5px 0; border-bottom: 1px solid #D6D1C6; padding-bottom: 2px; }}
  .cfo-risk {{ border: 1px solid #E5E1D8; border-top: 2.5px solid #B54708; padding: 7px 9px; font-size: 8pt; line-height: 1.4; background: #FFFCF5; }}
  .cfo-risk b {{ color: #B54708; display: block; margin-bottom: 2px; font-size: 8.3pt; }}
  .b3-box {{ border: 1px solid #E5E1D8; background: #FFFFFF; padding: 4.5px 7px; margin: 4.5px 0; page-break-inside: avoid; }}
  .b3-q {{ font-family: Georgia, serif; font-size: 8.2pt; font-weight: 700; color: #1A1D21; margin-bottom: 1.5px; }}
  .b3-box pre {{ font-size: 5.4pt; padding: 3px 5px; line-height: 1.25; }}
  .b3-box table {{ font-size: 6.4pt; margin: 2px 0 0 0; }}
  .b3-box th, .b3-box td {{ padding: 1.6px 4px; }}
  .four-strip {{ display: grid; grid-template-columns: repeat(4, 1fr); gap: 7px; margin: 8px 0 12px 0; page-break-inside: avoid; }}
  .fs-card {{ background: #FAF8F4; border: 1px solid #E5E1D8; border-top: 2.5px solid #1A1D21; padding: 7px 9px; }}
  .fs-card .fv {{ font-family: Georgia, serif; font-size: 13pt; font-weight: 700; color: #1A1D21; }}
  .fs-card .fv.r {{ color: #B42318; }} .fs-card .fv.g {{ color: #067647; }} .fs-card .fv.b {{ color: #1D4ED8; }} .fs-card .fv.w {{ color: #B54708; }}
  .fs-card .fl {{ font-size: 6.7pt; text-transform: uppercase; letter-spacing: 0.05em; color: #667085; font-weight: 700; margin-top: 2px; }}
  .fs-card .fd {{ font-size: 7.2pt; color: #2D3138; margin-top: 3px; line-height: 1.32; }}

  .pos {{ color: #067647; font-weight: 700; }}
  .neg {{ color: #B42318; font-weight: 700; }}
  .key {{ color: #1D4ED8; font-weight: 700; }}
  .warn {{ color: #B54708; font-weight: 700; }}

  table {{ width: 100%; border-collapse: collapse; font-size: 7.2pt; margin: 5px 0 9px 0; page-break-inside: avoid; }}
  th {{ background: #F2EFE9; color: #1A1D21; padding: 4px 5px; text-align: left; font-weight: 700; border-top: 1.5px solid #1A1D21; border-bottom: 1px solid #D6D1C6; }}
  td {{ padding: 3.2px 5px; border-bottom: 1px solid #EFECE6; word-wrap: break-word; color: #2D3138; }}
  tr:nth-child(even) td {{ background: #FCFBFA; }}

  figure {{ margin: 9px 0; text-align: center; page-break-inside: avoid; }}
  figure img {{ width: 100%; border: 1px solid #E5E1D8; }}
  figcaption {{ font-size: 7.4pt; color: #667085; margin-top: 3px; font-style: italic; }}

  .qcard {{ border: 1px solid #E5E1D8; padding: 6.5px 9px; margin-bottom: 7px; page-break-inside: avoid; background: #FFFFFF; }}
  .qh {{ font-size: 8.5pt; color: #1A1D21; margin-bottom: 2px; }}
  .qn {{ display: inline-block; border: 1px solid #1A1D21; color: #1A1D21; font-weight: 700; font-size: 7pt; padding: 0.5px 5px; margin-right: 4px; background: #F2EFE9; }}
  .qa {{ font-weight: 700; color: #067647; font-size: 8.6pt; margin-bottom: 2px; }}
  .qnote {{ font-size: 7.2pt; color: #667085; margin-bottom: 3.5px; }}
  pre {{ background: #F7F5F0; color: #1A1D21; border: 1px solid #E5E1D8; padding: 5px 7px; font-size: 6.3pt; overflow-x: auto; margin: 0; white-space: pre-wrap; }}
  .pb {{ page-break-before: always; }}
</style></head><body>
  <div class="masthead">
    <div class="mk">Zippto Night Owl &nbsp;·&nbsp; v1.1 Analytics Report &nbsp;·&nbsp; 4 Cities, 16 Weeks</div>
    <h1>Should Zippto keep midnight delivery — and free night delivery?</h1>
    <p class="sub">Unit economics, free-delivery A/B test results, 12 business answers, CFO memo, AI judgment, and bonus analyses.</p>
    <div class="links">
      <a href="{LIVE_DASHBOARD_URL}">Live Dashboard</a>
      <a href="{GITHUB_URL}">GitHub Repo &amp; Code</a>
      <a href="{DRIVE_REPORT_URL}">Shared PDF Link</a>
    </div>
  </div>

  {story_html(
      "Executive Summary",
      "Keep night delivery in Tier-1 cities, stop free delivery, and fix night packing.",
      'Zippto added midnight-to-4 AM delivery 8 weeks ago and gave free delivery to half of its users. '
      'Right now, night orders <span class="neg">lose ₹21.52 each</span> (<span class="neg">₹6.32 lakh total</span>), '
      'while day orders make <span class="pos">₹97.17</span>. '
      'Free delivery looked helpful over all 8 weeks (<span class="key">+14.85%</span> more night orders), '
      'but week by week it fell from <span class="key">+36.6% in Week 9</span> to '
      '<span class="neg">−0.03% in Week 16</span> — basically zero. It also gave away '
      '<span class="neg">₹3.94 lakh</span> in fees and did <span class="warn">not grow day orders</span>.',
      '<span class="pos">Bring back the ₹25 night fee for everyone.</span> Keep <span class="pos">Bengaluru (+₹72.6k)</span> '
      'and <span class="warn">Mumbai (−₹9.1k)</span> open. Test cutting <span class="warn">Gurugram and Hyderabad from 4 stores to 2</span> '
      '(if <span class="pos">86.1%+</span> of orders stay, that beats pausing them for <span class="pos">+₹63.5k/8 wks</span>).',
  )}

  <div class="four-strip">
    <div class="fs-card"><div class="fv r">−₹21.52</div><div class="fl">Night Profit / Order</div><div class="fd">Total loss is ₹6.32L in 8 weeks. Day orders make +₹97.17 each.</div></div>
    <div class="fs-card"><div class="fv r">−0.03%</div><div class="fl">Week 16 Free-Fee Lift</div><div class="fd">Extra orders started at +36.6% in Week 9, then faded to zero.</div></div>
    <div class="fs-card"><div class="fv g">86.1%</div><div class="fl">Tier-2 Hub Hurdle</div><div class="fd">Cutting GUR/HYD 4→2 beats pausing them only if 86.1%+ orders stay.</div></div>
    <div class="fs-card"><div class="fv w">4.62%</div><div class="fl">Night Orders Refunded</div><div class="fd">1.5× higher than day (2.99%) — even when delivered on time.</div></div>
  </div>
  {note_html('<b>Who is right — CFO or Growth?</b> Both are partly right. <span class="pos">Growth is right</span> that customers build a night habit (<span class="key">83.3% repeat rate</span> even paying ₹25). <span class="neg">The CFO is right</span> that free delivery and low-volume stores in Gurugram and Hyderabad are losing cash. Keeping Tier-1 open at ₹25 fixes both.')}

  {note_html('<b>About this dataset:</b> <b>16 weeks</b> (3 Aug – 22 Nov 2026) · <b>4 cities</b> (Bengaluru, Mumbai, Gurugram, Hyderabad) · <b>28 dark stores</b> (16 open at night) · <b>240 riders</b> · <b>42,000 customers</b>. Weeks 1–8 had day orders only (6 AM–midnight). On <b>28 Sep 2026 (Week 9)</b>, midnight–4 AM opened and customers were split randomly: <span class="key">21,098 got ₹0 night delivery</span> and <span class="key">20,902 paid ₹25</span>.')}

  <h2>M1. Data Cleanup</h2>
  {story_html(
      "Why we cleaned first",
      "Three hidden data mistakes would have given completely wrong answers.",
      'Raw orders had <span class="key">340,249 rows</span>; after cleaning, there are '
      '<span class="pos">316,981 real delivered orders</span>. A basic duplicate check catches only '
      '<span class="warn">1,133 copies</span> — missing <span class="neg">2,569 hidden copies</span> caused by city nicknames or different time zones. '
      'Also, <span class="key">102,224 rows</span> were saved in UTC instead of IST (shifting <span class="neg">8,835 night orders</span> into day). '
      'Finally, every refund row is stamped <span class="neg">exactly 6 hours later</span> — creating 36 refund-only rows on '
      '<span class="neg">23 Nov</span> that look like a fake 57th night if not filtered.',
      cls="note",
  )}
  {df_to_html_table(dq[["step", "issue", "raw_rows_affected", "rows_before", "rows_after", "fix"]])}
  <h3>Duplicate Types (3,702 Pairs) &amp; City Spellings (13 → 4)</h3>
  {note_html('<b>Why simple deduplication fails:</b> Only <span class="warn">1,133</span> rows are exact copies. The other <span class="neg">2,569</span> are the same order saved twice with a different city nickname or time zone — so we fix cities and UTC times <i>before</i> removing duplicate order IDs.')}
  {df_to_html_table(dup[["duplicate_type", "duplicate_pairs"]])}
  {note_html('<b>Why city cleanup matters:</b> Each city had 3–4 spellings (including trailing spaces like <code>\'bengaluru \'</code>). Fixing them merges all rows back to <span class="key">4 clean cities</span> with zero mismatch against store or rider cities.')}
  {df_to_html_table(city_disp)}
  <h3>What Breaks Without Proper Cleaning</h3>
  {note_html('<b>Real impact:</b> Each row below compares what happens if you skip one cleaning step vs doing it right. Notice how skipping UTC conversion hides <span class="neg">5,467 night orders</span>, and using refund dates adds <span class="neg">₹36,800</span> of fake store cost on 23 Nov.')}
  {df_to_html_table(wr)}
  {note_html('<b>Figure 1:</b> Left shows how <span class="key">340,249 raw rows</span> narrow down to <span class="pos">316,981 delivered orders</span>. Right shows why 70% of duplicates are hidden.')}
  {emb("01_dq_waterfall.png", "Figure 1: Cleaning steps (340,249 raw → 316,981 delivered) and hidden duplicate types.")}
  {note_html('<b>Figure 2:</b> On the left, the red dashed line drops sharply at midnight when UTC times are not converted to IST. On the right, linking refunds to their real order brings night refunds from a fake <span class="neg">3.71%</span> down to the true <span class="key">2.72%</span>.')}
  {emb("02_utc_and_refund_traps.png", "Figure 2: UTC-to-IST shift and +6-hour refund timestamp mix-up.")}

  <div class="pb"></div>
  <h2>M2. Profit &amp; Costs (Are Night Orders Making Money?)</h2>
  {story_html(
      "Are night orders making money?",
      "Right now, no — but Bengaluru makes money once the ₹25 fee comes back.",
      'Zippto <span class="neg">loses ₹21.52</span> on every night order (total loss: '
      '<span class="neg">₹6.32 lakh</span> in 8 weeks), while day orders make '
      '<span class="pos">₹97.17</span>. The main reason is the <span class="key">₹2,300 fixed cost</span> '
      'per store every night — plus the <span class="neg">₹25 free delivery waiver</span>. '
      'With the ₹25 fee back, <span class="pos">Bengaluru makes money (+₹72.6k)</span> and '
      '<span class="warn">Mumbai is almost break-even (−₹9.1k)</span>. '
      '<span class="neg">Gurugram and Hyderabad still lose money</span> because they do not get enough orders per store at night.',
      '<span class="pos">Keep Bengaluru and Mumbai running at ₹25.</span> Test reducing Gurugram and Hyderabad from '
      '<span class="key">4 night stores to 2</span> (if they keep at least <span class="pos">86.1%</span> of their orders, that beats shutting them down).',
      cls="alert",
  )}
  <h3>Profit by Time of Day &amp; Refund Sensitivity</h3>
  {note_html('<b>Story:</b> Every daytime slot makes <span class="pos">₹90 to ₹99 per order</span>. Only midnight–4 AM loses money (<span class="neg">−₹21.52</span>). Even if we also subtract refunds from the 22% margin (second table), night shifts to <span class="neg">−₹24.36</span> — the decision does not change.')}
  {df_to_html_table(ue_hb_disp)}
  {df_to_html_table(ue_sens_disp)}
  <h3>City Economics at ₹25 Fee &amp; 8-Week Options</h3>
  {note_html('<b>Story:</b> Stopping free delivery alone cuts the 8-week loss from <span class="neg">−₹6.32L to −₹3.68L</span> — still losing money! You also have to fix the low-volume stores in <span class="neg">Gurugram (−₹2.22L)</span> and <span class="neg">Hyderabad (−₹2.09L)</span> to turn profitable.')}
  {df_to_html_table(ue_ss_disp)}
  {df_to_html_table(ue_sc_disp)}
  <h3>All 16 Night Stores &amp; NIGHT15 Coupon Impact</h3>
  {note_html('<b>Story:</b> Store <span class="pos">SBEN01 already makes +₹0.25/order</span> even with half of users paying ₹0! Meanwhile, every Gurugram and Hyderabad store loses <span class="neg">₹48–₹54/order</span> because they only get 22–24 orders a night. The <span class="warn">NIGHT15 coupon</span> also costs ~₹13 in margin on 18% of night orders.')}
  {df_to_html_table(ue_st_disp)}
  {df_to_html_table(ue_promo_disp)}
  {note_html('<b>What Figure 3 shows:</b> Night orders earn ₹113.71 after discounts and fees, then spend <span class="neg">₹58 on riders</span>, ₹7 on bags, and <span class="neg">₹70.23 on night store cost</span> — leaving <span class="neg">−₹21.52</span>.')}
  {emb("03_margin_waterfall_night_vs_day.png", "Figure 3: Money earned and spent per order — Night (−₹21.52) vs Day (+₹97.17).")}
  {note_html('<b>What Figure 4 shows:</b> Left: daytime is green in every city; only the night column turns red. Right: with the ₹25 fee (blue bars), Bengaluru clears the <span class="pos">37.1 break-even line</span> and Mumbai sits right next to it; Tier-2 sits far below.')}
  {emb("04_city_hourband_heatmap.png", "Figure 4: Profit by city and time of day, plus orders/night vs break-even.")}
  {note_html('<b>What Figure 5 shows:</b> Every green/blue Tier-1 store is close to profit; the 8 yellow/red Tier-2 stores create <span class="neg">84% of total night losses</span>.')}
  {emb("05_store_night_economics.png", "Figure 5: All 16 night stores ranked by profit per order.")}
  {note_html('<b>What Figure 6 shows:</b> Compare bar 3 (<span class="key">Pause Tier-2: +₹63.5k</span>) with bar 5 (<span class="pos">GUR/HYD 4→2 at 85% kept: +₹57.1k</span>) and bar 6 (<span class="pos">100% kept: +₹146.9k</span>). That is why <span class="pos">86.1%</span> is our pilot target.')}
  {emb("06_scenarios_pnl.png", "Figure 6: 8-week night profit under each plan (at steady ₹25-fee demand).")}
  {note_html('<b>What Figure 7 shows:</b> Riders are actually <span class="pos">more on time at night (80.3% vs 66.6%)</span> because the night promise is 15 mins instead of 10. Yet refunds are still <span class="neg">1.54× higher even on on-time orders</span> — meaning the issue is wrong or missing items during night packing.')}
  {emb("09_refund_ontime_paradox.png", "Figure 7: Night orders get refunded 1.5× more even when delivered on time.")}

  <div class="pb"></div>
  <h2>M3. The 12 Business Questions</h2>
  {note_html('All answers use cleaned, delivered orders (<span class="key">316,981 total</span>; <span class="key">173,726 since 28 Sep 2026</span>) and match between SQL and Python. Combined Day + Night profit is <span class="pos">+₹77.13/order</span>; Q6 splits them into Night (<span class="neg">−₹21.52</span>) and Day (<span class="pos">+₹97.17</span>).')}
  {df_to_html_table(ans_summary)}
  <h3>Exact SQL Queries &amp; Notes</h3>
  {ans_cards}

  <div class="pb"></div>
  <h2>M4. Free Delivery Test (A/B Experiment)</h2>
  {story_html(
      "What happened with free night delivery?",
      "Extra orders did not last — free delivery just gave away ₹3.94 lakh in fees.",
      'Over the full 8 weeks, free delivery looked good at first — customers placed '
      '<span class="key">14.85% more night orders</span>. But week by week, the extra orders did not last. '
      'They were <span class="key">36.6% higher in Week 9</span>, then fell every week down to '
      '<span class="neg">−0.03% in Week 16</span> (basically the same as customers paying ₹25). '
      'Free delivery also did <span class="neg">not bring in more new night buyers overall</span> '
      '(21.53% vs 21.18%), and it gave away <span class="neg">₹3.94 lakh</span> in fees — losing '
      '<span class="neg">₹14.16 per customer</span>.',
      '<span class="pos">Stop free night delivery now</span> and bring back the <span class="key">₹25 fee</span> for everyone.',
      cls="alert",
  )}
  <p style="font-size:8pt; color:#2D3138; margin:4px 0 8px 0;">
    <b>Test fairness &amp; extra checks:</b> Split was <span class="pos">fair (50.2% vs 49.8%, SRM p = 0.34)</span> and all starting habits matched (<span class="pos">|SMD| &lt; 0.03</span>).
    By period: Weeks 9–10 <span class="key">+31.9%</span> → Weeks 11–14 <span class="warn">+12.3%</span> → Weeks 15–16 <span class="neg">+3.7% (p = 0.23, too small to count)</span>.
    Using past orders to sharpen the day-order check (CUPED) cut noise by <span class="key">{nov['cuped_day_orders']['variance_reduction_pct']:.1f}%</span> and still found <span class="warn">no clear day-order lift (p = 0.112)</span>.
    Busy nights did <span class="pos">not</span> slow down control deliveries (r = +0.004).
  </p>
  <h3>Per-Customer Results (95% Bootstrap Ranges)</h3>
  {note_html('<b>Story:</b> Free delivery added <span class="key">+0.097 night orders per user</span> over 8 weeks — but gave away so much in fees that <span class="neg">total profit fell ₹14.16 per user (−4.34%)</span>.')}
  {df_to_html_table(itt_disp)}
  <h3>Per-Order, Repeat Buyer &amp; City-by-City Results</h3>
  {note_html('<b>Story:</b> Average basket (<span class="key">₹475.5 vs ₹474.5</span>), on-time speed (<span class="key">80.4% vs 80.3%</span>), and refunds (<span class="key">4.7% vs 4.6%</span>) stayed the same. Free delivery mainly made existing night buyers order slightly more often early on (<span class="key">3.47 vs 3.07 orders</span>). Across all 4 cities, free delivery lost money per customer.')}
  {df_to_html_table(po_disp)}
  {df_to_html_table(hte_disp)}
  <h3>Week-by-Week Breakdown (Weeks 9 to 16)</h3>
  {note_html('<b>Follow the Lift % column down:</b> It drops from <span class="key">+36.6%</span> (Week 9) to <span class="warn">+12.0%</span> (Week 11), <span class="warn">+7.5%</span> (Week 15), and <span class="neg">−0.03%</span> (Week 16). Also compare the last two columns: from <span class="key">Week 11 onward, the ₹25 group brought in MORE first-time night buyers every single week.</span>')}
  {df_to_html_table(wk[["week_num", "treat_orders", "control_orders", "treat_orders_per_user", "control_orders_per_user", "lift_pct", "p_value", "treat_new_buyers", "control_new_buyers"]].round(4))}
  {emb("07_experiment_novelty_decay.png", "Figure 8: Free-delivery extra orders fall from +36.6% to −0.03% by Week 16.")}
  {note_html('<b>What Figure 9 shows:</b> Green dots show higher order count, grey dots mean no real difference (buyer count &amp; day orders), and red dots show <span class="neg">lost profit</span>. The bottom red bar is the real bottom line: <span class="neg">−4.34% total profit per customer</span>.')}
  {emb("08_experiment_outcomes_forest.png", "Figure 9: Overall results per customer and pooled lift by city.")}

  <div class="pb"></div>
  <h2>M5. Interactive Dashboard</h2>
  {story_html(
      "Self-serve dashboard (no login)",
      "Explore every city, store, time band, week, and fee group live.",
      'The interactive dashboard is publicly hosted on Streamlit Cloud at '
      f'<a href="{LIVE_DASHBOARD_URL}" style="color:#0F5132; font-weight:700;">{LIVE_DASHBOARD_URL}</a>. '
      'All headline numbers match this report (<span class="key">316,981</span> total delivered orders; '
      '<span class="key">173,726</span> since 28 Sep 2026; Night <span class="neg">−₹21.52</span>; Day <span class="pos">+₹97.17</span>).',
      cls="note",
  )}
  <table>
    <thead><tr><th style="width:24%">Dashboard Feature</th><th>What Is Included</th></tr></thead>
    <tbody>
      <tr><td><b>Core Metrics (6 KPIs)</b></td><td>Orders, Net GMV, Avg. Basket (AOV), Profit / Order, Repeat Customers %, and On-Time % (plus Refund % GMV).</td></tr>
      <tr><td><b>Filters (Sidebar)</b></td><td>Period (Since Launch W9–16 / All 16 Weeks), Week Range slider, City (4 cities), Time of Day (5 hour bands), Delivery Fee Group (<code>free_delivery</code> vs <code>control</code>), and Profit Formula toggle (standard <code>cost_sheet.json</code> vs deducting refunds).</td></tr>
      <tr><td><b>Drill-Down &amp; Tabs</b></td><td>City → Store → Hour / Day-Night drill-down table across 7 tabs: Overview, Profit &amp; Costs (with 8-week Turnaround Simulator), Free Delivery Test, 12 Questions (with live SQL execution), Data Cleanup, Extra Studies (Day Halo &amp; Forecast), and Ask the Data SQL chat.</td></tr>
    </tbody>
  </table>

  <h2>M6. CFO Decision Memo</h2>
  <div class="cfo-page">
    <div class="cfo-top">
      <div>
        <h2>Should we keep midnight delivery and free night delivery?</h2>
        <div style="font-size:8pt; color:#667085;"><b>To:</b> CFO &nbsp;|&nbsp; <b>From:</b> Data Analytics &nbsp;|&nbsp; <b>Date:</b> 22 Dec 2026 &nbsp;|&nbsp; <b>Period:</b> 28 Sep–22 Nov 2026 (29,343 night orders, 42,000 users)</div>
      </div>
      <div class="cfo-stamp">Fix &amp; Focus</div>
    </div>

    <div class="cfo-kpis">
      <div class="cfo-kpi"><div class="v r">−₹21.52</div><div class="l">Loss / Night Order (Day +₹97)</div></div>
      <div class="cfo-kpi"><div class="v r">−₹6.32L</div><div class="l">8-Wk Night Loss</div></div>
      <div class="cfo-kpi"><div class="v r">−0.03%</div><div class="l">Extra Orders in Week 16</div></div>
      <div class="cfo-kpi"><div class="v b">83.3%</div><div class="l">Repeat Rate Paying ₹25</div></div>
      <div class="cfo-kpi"><div class="v g">+₹63.5k</div><div class="l">Floor Profit / 8 Wks*</div></div>
    </div>

    <div class="cfo-lead">
      <b style="font-family:Georgia,serif; font-size:9.8pt; color:#1A1D21; display:block; margin-bottom:3px;">Recommended Plan: Fix the fee and store count — do not shut everything down.</b>
      <ol>
        <li><span class="pos">Stop free night delivery now</span> and bring back the <span class="key">₹25 fee</span> for everyone (saves <span class="pos">₹3.94 lakh</span> every 8 weeks).</li>
        <li><span class="pos">Keep Bengaluru and Mumbai open</span> (4 night stores each) at ₹25 — Bengaluru makes <span class="pos">+₹72.6k</span> and Mumbai is almost break-even (<span class="warn">−₹9.1k</span>).</li>
        <li><span class="warn">Test cutting Gurugram and Hyderabad from 4 stores to 2.</span> Pilot Hyderabad first; pause both cities if orders kept drop below <span class="pos">86.1%</span> (overall break-even: 75.5%).</li>
        <li><span class="warn">Check night packing quality</span> to lower refunds from <span class="neg">4.62%</span> toward the day rate of <span class="pos">2.99%</span>.</li>
      </ol>
    </div>

    <h3>Three Pieces of Evidence</h3>
    <div class="cfo-cols3">
      <div class="cfo-card">
        <div class="ck">1 · Profit &amp; Costs</div>
        <h4>Tier-1 works at ₹25. Tier-2 loses money.</h4>
        <p>Keeping 16 stores open at night costs <span class="key">₹20.6 lakh</span> in 8 weeks (₹2,300/store-night). With ₹25 back, a store needs <span class="key">37.1 orders/night</span> to break even (vs <span class="neg">61.7</span> at ₹0). Bengaluru gets <span class="pos">42.4/night (+₹72.6k)</span> and Mumbai <span class="warn">36.5/night (−₹9.1k)</span>. Gurugram (<span class="neg">21.4/night, −₹222.5k</span>) and Hyderabad (<span class="neg">21.6/night, −₹209.3k</span>) drive all remaining losses.</p>
      </div>
      <div class="cfo-card">
        <div class="ck">2 · Free Delivery Test</div>
        <h4>Extra orders wore off by Week 16.</h4>
        <p>Both groups started equal (50.2% vs 49.8% split; all |SMD| &lt; 0.03). The 8-week average showed <span class="key">+14.85%</span> more night orders, but week by week it fell from <span class="key">+36.6%</span> (Week 9) to <span class="neg">−0.03%</span> (Week 16). It did <span class="neg">not</span> bring in more new night buyers overall (21.5% vs 21.2%). Overall profit fell <span class="neg">₹14.16 per customer</span>.</p>
      </div>
      <div class="cfo-card">
        <div class="ck">3 · Habit &amp; Refunds</div>
        <h4>No day lift, and too many night refunds.</h4>
        <p>Customers paying ₹25 still reorder <span class="key">83.3%</span> of the time, so free delivery is not needed for repeat orders. Night users did <span class="warn">not</span> clearly order more during the day (<span class="warn">+0.033 orders</span> in 8 weeks, p = 0.275). Night orders are refunded <span class="neg">1.5× more</span> even when on time (4.68% vs 4.40% late) — a packing issue, not slow riders.</p>
      </div>
    </div>

    <h3>8-Week &amp; Yearly Options (At ₹25 Fee)</h3>
    {df_to_cfo_html(cfo_sc_df)}
    <p style="font-size:7.6pt; color:#667085; margin:2px 0 8px 0;">Uses steady ₹25-fee control orders (49.8% of users) so Week 9–10 excitement is removed. Standard <code>cost_sheet.json</code> formula; also deducting refunds shifts night margin by −₹2.84/order (same decision).</p>

    {emb("07_experiment_novelty_decay.png", "Free delivery extra orders by week (left) and first-time night buyers acquired each week (right).")}

    <h3>Key Risks &amp; Guardrails</h3>
    <div class="cfo-cols3">
      <div class="cfo-risk"><b>1. Losing customers if stores close</b>Cutting GUR/HYD 4→2 beats pausing both cities (+₹63.5k) only if <span class="pos">86.1%+</span> of orders stay. Pilot Hyderabad 4 weeks first; keep on-time delivery above 78%.</div>
      <div class="cfo-risk"><b>2. Long-term habit (past 8 weeks)</b>8 weeks cannot prove whether night orders build loyalty next year. Keep Bengaluru &amp; Mumbai open and watch 90–180 day repeat orders before larger cuts.</div>
      <div class="cfo-risk"><b>3. Price changes &amp; refund leaks</b>Only ₹0 and ₹25 were tested. Do not raise fees to ₹30–35 everywhere without a small city test first. Audit night store packing to cut ₹3.79L in refunds.</div>
    </div>

    <h3>90-Day Rollout Plan</h3>
    <table>
      <thead><tr><th style="width:14%">When</th><th style="width:46%">What to Do</th><th style="width:20%">Team</th><th style="width:20%">Target</th></tr></thead>
      <tbody>
        <tr><td><b>Days 1–30</b></td><td>Bring back the ₹25 night fee for all users; start night packing checks; prepare Hyderabad 2-hub pilot.</td><td>Growth, Ops, Finance</td><td>₹25 fee live; refunds &lt;3.8%</td></tr>
        <tr><td><b>Days 31–60</b></td><td>Run Hyderabad 4→2 pilot; track orders kept &amp; delivery speed; test ₹30 fee in 2 Bengaluru stores.</td><td>City Ops, Pricing</td><td>86.1%+ kept; on-time &ge;78%</td></tr>
        <tr><td><b>Days 61–90</b></td><td>Cut Gurugram 4→2 if Hyderabad passes (else pause both); review Mumbai 4→3 &amp; NIGHT15 coupon.</td><td>CFO, VP Ops</td><td>Profit &ge; +₹63.5k/8w (up to +₹146.9k)</td></tr>
      </tbody>
    </table>
    <p style="font-size:7.4pt; color:#667085; margin:6px 0 0 0; border-top:1px solid #D6D1C6; padding-top:4px;">*Floor = Pause GUR/HYD (BLR+MUM 8 stores @ ₹25). Upside = +₹146.9k/8 wks (+₹9.6L/yr) if 2-hub stores keep 100% of orders. 316,981 clean delivered orders; 12/12 SQL checks passed.</p>
  </div>

  <div class="pb"></div>
  <h2>M7. AI Judgment — Specific &amp; Honest</h2>
  {story_html(
      "How AI was used — and where it was wrong",
      "AI sped up the build, and checking caught 7 real errors during analysis.",
      'AI helped build the cleaning scripts, SQL queries, statistical checks, charts, dashboard, and PDF layout. '
      'Every number was verified independently by <span class="key">matching SQL against Python</span>, recounting directly from raw <code>orders.csv</code>, '
      '<span class="key">comparing against a second AI run</span>, and inspecting every rendered PDF page and PNG chart.',
      cls="note",
  )}
  <h3>1. Where AI Helped &amp; How Every Number Was Verified</h3>
  <table>
    <thead><tr><th style="width:26%">Area</th><th>Where AI Accelerated Work</th><th>Independent Verification Run</th></tr></thead>
    <tbody>
      <tr><td><b>Cleaning &amp; SQL</b></td><td>Generated normalization logic, materialized SQLite tables, and 12 SQL queries.</td><td>12/12 SQL-vs-Python assertions + full recount from raw <code>orders.csv</code> (0 errors).</td></tr>
      <tr><td><b>Data Invariants</b></td><td>Wrote automated profiling scripts for timestamps, duplicates, and refunds.</td><td>Confirmed <code>legacy_pos</code> = ISO-<code>Z</code> (0 mismatch), 3,702 dupes all mult=2, refunds always +21,600 s.</td></tr>
      <tr><td><b>Stats &amp; Forecast</b></td><td>Built 2,000-draw bootstrap CIs, CUPED, clustered regression, and 4 forecast models.</td><td>Checked SRM, |SMD|&lt;0.03, spillover (r=+0.004), and 14-day holdout backtest (MAPE 3.10%).</td></tr>
      <tr><td><b>UI &amp; PDFs</b></td><td>Scaffolded 7-tab Streamlit app, Ask the Data SQL chat, 11 charts, and PDF report.</td><td>Streamlit <code>AppTest</code> (0 exceptions), 13/13 SQL chat queries live, visual page-by-page PDF review.</td></tr>
    </tbody>
  </table>
  <h3>2. Seven Specific Errors Caught (AI, Cross-AI &amp; First Passes)</h3>
  {df_to_html_table(ai_table, max_col_width="230px")}
  <p style="font-size:7.9pt; color:#2D3138; background:#FAF8F4; border:1px solid #E5E1D8; border-left:3.5px solid #0F5132; padding:6px 9px;">
    <b>3. What needed human judgment:</b> (a) Reporting literal <code>cost_sheet.json</code> margin (<span class="key">−₹21.52</span>) while labeling ex-refund (<span class="warn">−₹24.36</span>) as a sensitivity instead of mixing them silently. (b) Framing the recommendation as <b>Fix &amp; Focus</b> instead of binary shut-down vs keep. (c) Fixing misleading UI presentation (green <code>↑</code> arrows on refund labels, Day+Night mixed totals without context). (d) Calling out what 8 weeks cannot prove (loyalty past one quarter and price elasticity above ₹25).
  </p>

  <div class="pb"></div>
  <h2>Bonus 1 — Do Night Users Order More During the Day?</h2>
  {story_html(
      "Day-order check",
      "No clear proof that night delivery grows daytime orders.",
      'Growth hoped midnight delivery would build a habit that also grows <span class="key">daytime orders</span>. '
      'A simple comparison can fool you if busy shoppers just order at both times. So we ran <span class="key">6 tests</span> — '
      'from simple comparisons to before-vs-after and the random A/B test. Every test sits right near <span class="warn">zero</span> '
      '(the cleanest A/B test shows <span class="warn">+0.033 day orders</span> in 8 weeks, 95% range −0.026 to +0.091; '
      'even after CUPED cuts noise by <span class="key">40.1%</span>, p = 0.112).',
      'Do <span class="neg">not</span> count on daytime growth to pay for night losses.',
      cls="note",
  )}
  {df_to_html_table(halo.round(4))}
  {note_html('<b>Figure 10:</b> Each horizontal line is the 95% confidence range. Because <span class="warn">every single line crosses zero</span>, there is no clear evidence that night delivery increases daytime orders.')}
  {emb("10_bonus1_day_halo.png", "Figure 10: Every day-order estimate sits across zero (no proven lift).")}

  <h2>Bonus 2 — Next 4 Weeks of Night Orders (23 Nov – 20 Dec 2026)</h2>
  {story_html(
      "Staffing & store forecast",
      "Plan for about 488 night orders per day (~3,413/week) once the ₹25 fee is back.",
      'Once the launch spike in Weeks 9–10 settled down, night orders stayed remarkably steady across all 7 days of the week. '
      'We held back the <span class="key">last 2 weeks (Weeks 15–16)</span> as a test and compared 4 forecasting models. '
      '<span class="pos">Holt-Winters won with only 3.10% error</span> (20.25 orders/day RMSE). '
      'We show two paths: <span class="key">14,157 orders</span> over 4 weeks if nothing changes, and '
      '<span class="pos">13,653 orders (~488/night)</span> once everyone pays ₹25.',
      'Use <span class="pos">488 orders/night</span> for staffing. At that level, 4 stores/city keeps Tier-2 far below break-even (21–22/night), while <span class="pos">2 hub stores/city</span> lifts all 4 cities above 37.1/night.',
  )}
  {df_to_html_table(bt.round(2))}
  {note_html('<b>Full 4-week city forecast (Weeks 17–20):</b> Shows both unchanged volume and steady ₹25-fee volume — compare the last two columns (4 stores vs 2 hub stores) against the <span class="pos">37.1 orders/night</span> break-even line.')}
  {df_to_html_table(fc_c.round(1))}
  {note_html('<b>Figure 11:</b> On the left, the green dashed line (<span class="pos">~488 orders/night</span>) is steady demand to plan staffing for once everyone pays ₹25. On the right, moving from 4 stores to 2 puts <span class="pos">all 4 cities comfortably above the 37.1 break-even line</span>.')}
  {emb("11_bonus2_forecast.png", "Figure 11: Actual daily night orders and next 4-week forecast.")}

  <div class="pb"></div>
  <h2>Bonus 3 — &ldquo;Ask the Data&rdquo; Natural-Language SQL Chat</h2>
  {story_html(
      "Zero-hallucination SQL assistant",
      "Turns plain questions into real, read-only SQLite queries — with visible SQL and live results.",
      'Instead of letting an LLM guess numbers from memory, <code>src/ask_data.py</code> follows a strict 4-step pipeline: '
      '<span class="key">1. Detect intent &amp; city</span> (handling aliases like Bangalore → Bengaluru) → '
      '<span class="key">2. Pick a safe read-only SQL query</span> → '
      '<span class="key">3. Execute directly on the cleaned 316,981-row SQLite DB</span> → '
      '<span class="pos">4. Return the exact SQL, result table, and chart</span>. '
      'All <span class="pos">12 question categories</span> below are supported and verified.',
      cls="note",
  )}
  <h3>Supported Question Categories (12 Intents)</h3>
  {df_to_html_table(b3_topics_df, max_col_width="250px")}
  <h3>Three Live Executed Examples (Run Directly Against <code>outputs/zippto.db</code>)</h3>
  {''.join(b3_html_blocks)}
</body></html>"""
    hp = REPORTS / "Zippto_Night_Owl_Report.html"
    hp.write_text(html_doc, encoding="utf-8")
    render_pdf(hp, REPORTS / "Zippto_Night_Owl_Report.pdf")


def main() -> None:
    REPORTS.mkdir(parents=True, exist_ok=True)
    ctx = {
        "summary": json.loads((TABLES / "analytics_summary.json").read_text(encoding="utf-8")),
        "answers": pd.read_csv(TABLES / "12_questions_answers.csv"),
        "dq_audit": pd.read_csv(TABLES / "dq_audit.csv"),
        "dq_dup": pd.read_csv(TABLES / "dq_duplicate_breakdown.csv"),
        "dq_city": pd.read_csv(TABLES / "dq_city_mapping.csv"),
        "wrong_right": pd.read_csv(TABLES / "wrong_vs_right_comparison.csv"),
        "ue_hb": pd.read_csv(TABLES / "ue_hour_band.csv"),
        "ue_store": pd.read_csv(TABLES / "ue_store_night.csv"),
        "ue_scenarios": pd.read_csv(TABLES / "ue_scenarios.csv"),
        "ue_sens": pd.read_csv(TABLES / "ue_refund_sensitivities.csv"),
        "ue_ss": pd.read_csv(TABLES / "ue_city_steady_state_25.csv"),
        "ue_promo": pd.read_csv(TABLES / "ue_promo.csv"),
        "exp_srm": pd.read_csv(TABLES / "exp_srm.csv"),
        "exp_bal": pd.read_csv(TABLES / "exp_balance.csv"),
        "exp_itt": pd.read_csv(TABLES / "exp_outcomes_itt.csv"),
        "exp_po": pd.read_csv(TABLES / "exp_outcomes_per_order.csv"),
        "exp_wk": pd.read_csv(TABLES / "exp_weekly_novelty.csv"),
        "exp_hte": pd.read_csv(TABLES / "exp_city_hte.csv"),
        "nov": json.loads((TABLES / "exp_novelty_regression.json").read_text(encoding="utf-8")),
        "halo": pd.read_csv(TABLES / "bonus1_halo.csv"),
        "fc_bt": pd.read_csv(TABLES / "bonus2_backtest.csv"),
        "fc_city": pd.read_csv(TABLES / "bonus2_forecast_city.csv"),
    }
    build_cfo_memo(ctx)
    build_full_report(ctx)
    print("Editorial reports rebuilt in:", REPORTS)


if __name__ == "__main__":
    main()
