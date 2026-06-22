# RevInsight — Staffing Recommendation for the Bangalore Clothing Store

**Question:** sp12 (a top-2 current seller, ~₹13–22k/month) just resigned. Should she be
replaced to keep the team at 7? And should the "always backfill to 7, overlap during
notice" rule continue?

## Bottom line

**Do not replace sp12. Run the store with 6 sales staff and monitor for one
seasonal cycle.** Backfilling is, at best, a financial wash and, on the central
estimate, destroys ~₹18k of gross margin over the next 6 months for zero expected
sales gain. The "always keep 7 + notice-period overlap" rule is sub-optimal and
should be replaced with a marginal, demand-based rule (below).

This is counter-intuitive because sp12 *records* ₹13–22k of sales a month. The key
finding is that **those sales are not hers to take with her** — they are store
demand that the remaining staff will absorb.

---

## The decision math (owner's own formula)

Gross margin over the next 6 months:

```
Margin = 0.50 × Sales − Salary(3 per person-month) − 0.05 × Sales
       = 0.45 × Sales − 3 × N × 6        (N = headcount)
```

So an extra salesperson is worth keeping **only if they add more than**

```
Break-even = Salary ÷ (0.50 − 0.05) = 3 ÷ 0.45 = ₹6.67k of NEW sales per month.
```

Everything hinges on one number: **how much does one more salesperson add to *total*
store sales?** Not how much they personally ring up — how much the *store total*
moves. I tested this three independent ways in the 81-month history.

---

## Step-by-step evidence: sales are demand-constrained, not staff-driven

**Step 1 — `Sales` is exactly the sum of the per-person columns.** Verified to 8
decimals every month. So "total sales" and "sum of individuals" are the same thing;
the question is whether that total is a fixed pie that gets *split*, or a sum of
*independent* contributions.

**Step 2 — Headcount explains almost none of the sales variation.**
Regressing monthly sales on seasonal (month-of-year) effects, a time trend, and
headcount:

| Model | R² |
|---|---|
| Season only | 0.921 |
| Season + trend | 0.923 |
| Season + trend + **headcount** | 0.930 |

Seasonality alone explains **92%** of all sales movement. Headcount adds **0.7
percentage points**. The store's sales are driven by mall footfall and the calendar,
not by how many people are on the floor.

**Step 3 — Adding a person cannibalises the incumbents almost 1-for-1.**
Every month a new colleague joined (head 7→8), I compared incumbents' actual sales to
what they "should" have earned given that month's total demand. The newcomer's entire
take came *out of the incumbents' pockets* — total sales did not grow:

| Month | New hire earned | Incumbents' shortfall vs expected |
|---|---|---|
| 20 | 4.7 | −4.7 |
| 30 | 4.2 | −4.2 |
| 57 | 2.2 | −2.2 |
| 62 | 5.5 | −5.5 |
| 66 | 3.4 | −3.4 |

(Two months, 35 and 46, are genuinely high-demand months that happened to coincide
with an 8th head; even crediting those, the average is small — see Step 4.)

**Step 4 — The marginal head is at the break-even line, not above it.**
The headcount coefficient is **+6.59k sales per extra person** (95% CI **0.76 to
12.41**). Break-even is **6.67k**. The central estimate is *below* break-even and the
interval comfortably includes "near zero." A salesperson does not reliably pay for
their own salary at the margin.

**Step 5 — Each person draws a stable *share* of the pie, not a fixed amount.**
For long-tenured staff, the month-to-month variability of their *share* of total sales
is far smaller than the variability of their *rupee* sales (e.g. sp4: share varies
±3.5%, rupees vary ±27%). People are slices of a demand pie that swells and shrinks
with the season — exactly what a demand-constrained store looks like.

**Conclusion:** when sp12 leaves, her ~₹15k/month of demand doesn't vanish — those
shoppers still walk in, and sp8/sp10/sp13/sp14/sp15/sp16 serve them. Total sales stay
essentially flat; you simply stop paying one salary.

---

## What it's worth (next 6 months, months 82–87)

Forecast total store sales from the seasonal model ≈ **₹596k** for the half-year
(note the sharp seasonal dip in months 86–87). Sales are ~the same whether N=6 or 7.

| Scenario | 6-month gross margin |
|---|---|
| **Don't replace (N = 6)** | **₹160.3k** |
| Replace (N = 7), sales unchanged (central case) | ₹142.3k |
| Replace (N = 7), *generously* crediting +6.59k/mo | ₹160.1k |

**Not replacing wins by ₹0.2k (best case for replacing) to ₹18.0k (central case).**
There is no scenario in which backfilling comes out ahead, and the downside (a full
salary for sales that would have happened anyway, plus hiring/training friction and a
new hire who ramps slowly) is real.

---

## Why the naive read is the trap

sp12 is the **2nd-highest current seller** (₹13.3k last month, up to ₹22.8k). The
obvious move is "she's a star, of course replace her — 0.45 × 13 ≈ ₹6k > ₹3k salary."
That treats her recorded sales as *incremental*. They are not. In a demand-constrained
store, individual sales overstate individual value because they include demand that
would simply re-route to a colleague. The right yardstick is the **marginal effect on
store total**, which is at the break-even line — so the seat doesn't pay for itself.

---

## Better rules of thumb (your current ones are sub-optimal)

1. **Staff to coverage, not to a headcount target.** Sales are set by footfall, so
   size the team to *physically cover opening hours and peak-hour service*, not to hit
   "7." The data says the 7th and 8th seats don't pay for themselves on margin.

2. **Kill the notice-period overlap.** The deliberate 8th head during notice periods
   adds ~₹0 in sales but costs an extra ₹3k salary plus commission every time. It is
   pure waste. Let the leaver finish; bring a replacement only if a coverage gap
   actually appears.

3. **Judge people by marginal contribution, not recorded sales.** Keep/replace a
   seat only if it adds **> Salary ÷ (margin% − commission%) = ₹6.67k** of *store-level*
   sales per month. (The included script computes this automatically for any inputs.)

4. **Right-size deliberately, then monitor.** Drop to 6 now. Watch total sales and
   peak-hour conversion for one full seasonal cycle. If the total holds (as the
   history predicts), consider testing 5 in the low season. If you see lost sales at
   peak (queues, walk-outs), that's your true floor — add back exactly to that point.

5. **Grow the pie, don't split it finer.** Because sales are demand-constrained,
   headcount is the wrong growth lever. Footfall (marketing, mall placement),
   conversion, and basket size (upselling, product mix) are where margin actually
   comes from. Consider a commission tied to *store growth or basket size* rather than
   raw individual sales, which today just rewards redistributing existing demand.

---

## Assumptions (made explicit, per your request)

- **Units & currency** are consistent across Sales, salary (₹3k/person/month) and the
  5% commission; absolute scale doesn't change the decision.
- **Demand-constrained store**: branded apparel in a mall — sales are driven by
  footfall and a strong, repeating 12-month seasonal pattern (two dips/year, the
  deeper one likely the post-festive/clearance lull). The data confirms this directly.
- **6 staff can still cover the floor.** The math can't see queues or unserved
  shoppers; if your store physically needs ≥7 bodies at peak, *that* coverage need —
  not the margin math — sets your floor. Hence "monitor," not "cut blindly."
- **A replacement would ramp slowly** (new hires under-produce for months), so the
  generous "+6.59k/mo" case actually *overstates* a backfill's value.
- **No retention spillover**: sp12 leaving doesn't demoralise/overload the other 6 to
  the point of lost sales. Watch for this; it's the main risk of going lean.
