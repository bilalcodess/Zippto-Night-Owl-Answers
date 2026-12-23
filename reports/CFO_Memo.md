# CFO Decision Memo — Zippto Night Owl (Midnight–4 AM Delivery)

**To:** Chief Financial Officer  |  **From:** Data Analytics Team  |  **Date:** 22 December 2026  |  **Data:** 28 Sep – 22 Nov 2026 (8 post-launch weeks, cleaned & SQL-verified)

## Decision: **FIX & FOCUS — Do Not Kill Night Owl; End Free Delivery & Consolidate Tier-2 Hubs**
1. **End free night delivery immediately** and reinstate the ₹25 delivery fee for 100% of users.
2. **Keep and scale Bengaluru & Mumbai (4 stores each)** at ₹25 fee — Bengaluru is already profitable at ₹25 fee (`+₹72.6k/8 wks`); Mumbai is at break-even (`36.5` vs `37.1` orders/store-night).
3. **Consolidate Gurugram & Hyderabad from 4 → 2 night hub stores each** (cutting ₹515.2k fixed cost/8 wks). Pilot Hyderabad first; if hub demand retention drops below **86.1%** (the hurdle to beat exiting Tier-2 nights; overall Night Owl breaks even at **75.5%**), pause night operations in both Tier-2 cities and redeploy riders to Tier-1.
4. **Fix the night pick/pack defect** driving 1.5× higher refund rates (`4.62%` vs `2.99%` of orders) despite 80.3% on-time delivery.

**Bottom-Line Impact:** Moves Night Owl from **−₹631.5k / 8 wks (−₹4.12M/yr)** to **+₹63.5k / 8 wks (+₹414k/yr)** if Tier-2 is paused, or **+₹57.1k to +₹146.9k / 8 wks (+₹373k to +₹958k/yr)** if GUR/HYD 4→2 hubs retain 85–100% of demand.

---

## Three Pieces of Evidence

### 1. Fixed Store Costs + Fee Waiver Explain the Loss — Tier-1 Works at ₹25 Fee
Night orders averaged **−₹21.52 CM/order** (total **−₹631,513** across 29,343 orders) versus **+₹97.17** for day orders (+₹14.03M). Why? Smaller baskets (₹475 vs ₹575 AOV), higher rider pay (₹58 vs ₹34.81), and **₹2.06M fixed night store cost** (`16 stores × 56 nights × ₹2,300` = ₹70.23/order). Under the **₹25 control fee**, variable margin before store cost is **+₹61.99/order** (break-even = **37.1 orders/store-night**), versus **+₹37.26/order** under free delivery (break-even = **61.7** — unreachable in any city). Scaled from control volume at 100% ₹25 fee: Bengaluru hits **42.4/night (+₹72.6k)** and Mumbai **36.5/night (−₹9.1k)**, while Gurugram (**21.4/night, −₹222.5k**) and Hyderabad (**21.6/night, −₹209.3k**) generate all net losses.

### 2. Free Delivery's "+14.85% Lift" Is a Novelty Mirage That Destroys Margin
Although the pooled 8-week A/B test (`n = 42,000`, SRM `p = 0.34`, balanced pre-launch covariates) shows `+14.85%` more night orders/user (`p = 1.7×10⁻¹⁰`), **weekly lift decays straight to zero**: from **+36.6%** (W9) and **+27.2%** (W10) down to **-0.03%** in W16 (`p = 0.994`). Panel regression confirms a decay slope of **-0.0034 orders/user/wk²** (`p = 5.37e-14`). Cumulative night conversion is **statistically flat** (`21.53%` vs `21.18%`, `p = 0.38`) — control actually acquired *more* new night buyers than free delivery in every week W11–W16. Waiving ₹25 directly surrendered **₹393,850** and reduced **total (night + day) CM by −₹14.16 per assigned user** (`p = 8.4×10⁻⁶`).

### 3. No Evidence of a Daytime Habit Halo — and a Structural Night Refund Defect
Growth points to the **85.72% night repeat rate** as proof of habit; however, **control users charging ₹25 also repeat at 83.26%**, so habit does *not* require free delivery. More importantly, **there is no measurable daytime halo**: observational DiD is `−0.053` day orders/8 wks (`p = 0.089`), and the randomized ITT effect on day orders is `+0.033` (`95% CI: [−0.026, +0.091]`, `p = 0.275`). Meanwhile, night refund rate is **2.72% of GMV / 4.62% of orders** vs **1.81% / 2.99%** by day — uniformly elevated across all cities, hours, promos, and *even on-time orders* (`4.68%` vs `4.40%` late), pointing to night pick/pack or stock-accuracy defects.

---

## Scenario Comparison (Control Steady-State @ ₹25 Fee)

| Option | Stores | 8-Wk Orders | 8-Wk Night CM | Annualized |
| --- | --- | --- | --- | --- |
| Status Quo (50% free, 16 stores) | 16 | 29,343 | −₹631,513 | −₹4,116,114 |
| End Free Delivery (₹25 fee, 16 stores) | 16 | 27,305 | −₹368,266 | −₹2,400,302 |
| GUR/HYD 4→2 (85% ret, ₹25) | 12 | 25,861 | +₹57,140 | +₹372,430 |
| Pilot Target: GUR/HYD 4→2 (100%) | 12 | 27,305 | +₹146,934 | +₹957,698 |
| Fallback: Pause GUR/HYD (8 stores, ₹25) | 8 | 17,678 | +₹63,505 | +₹413,913 |

## Key Risks & Mitigations
- **Hub consolidation churn (>13.9% loss in GUR/HYD):** Consolidating 4→2 beats pausing both cities only above **86.1% retention** (overall Night Owl stays ≥₹0 above **75.5%**). *Mitigation:* Pilot Hyderabad 4→2 for 4 weeks with a 15-min SLA guardrail before changing Gurugram; pause both if retention <86.1%.
- **Unobserved long-term habit (>8 weeks):** Our data covers 8 post-launch weeks; multi-quarter habit effects cannot be ruled out. *Mitigation:* Retain a small 5% Bengaluru/Mumbai holdout rather than discontinuing Night Owl outright.
- **Night fee elasticity & quality erosion:** We observe ₹0 and ₹25 fees only (do not hike to ₹30–35 without a price test). Night refunds (~₹379k/8 wks) and cancellation rate require an immediate dark-store QA audit.
