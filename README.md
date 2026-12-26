# Store Staffing Advisor

A tool that tells a retail shop owner whether to **add, keep, or drop** a salesperson,
by measuring how much one more person actually adds to *total* store sales — not how
much they personally ring up.

## Files

| File | What it is |
|---|---|
| `recommendation.md` | Part 1 — the data analysis & recommendation for the Bangalore store (sp12). |
| `staffing_advisor.py` | Part 2 — the reusable script any shop owner can run on their own CSV. |
| `data.csv` | The sample dataset used in the analysis. |
| `README.md` | This file. |

## Requirements

- Python 3.8+
- `pandas` and `numpy`:

```bash
pip install -r requirements.txt
```

## How to run

```bash
python staffing_advisor.py data.csv
```

With your own economics (defaults shown):

```bash
python staffing_advisor.py data.csv --salary 3 --commission 0.05 --margin-rate 0.5 --horizon 6
```

Name the person who resigned explicitly (otherwise it auto-detects whoever was active
recently but is zero in the latest month):

```bash
python staffing_advisor.py data.csv --resigned sp12
```

## Input format

A CSV with one row per month:

```
Month, Sales, sale sp1, sale sp2, ...
1,     23.10, 7.23,     6.34,     ...
```

- `Month` — sequential month number.
- `Sales` — total store sales that month. (If missing, it's rebuilt from the people.)
- One column per salesperson. Names like `sale sp1`, `sp1`, or `salesperson 1` all work.
- `0` or blank means that person was **not** on staff that month.

## What the script does (method)

1. **Loads** the data and computes monthly headcount (people with non-zero sales).
2. **Skips the ramp-up.** New stores grow along an S-curve; the script analyses only
   the matured period (trailing-6-month sales within 85% of peak).
3. **Fits** `Sales ~ month-of-year (seasonality) + time trend + headcount` by OLS and
   reports the **marginal sales per extra salesperson** with a 95% confidence interval.
4. **Compares** that marginal contribution to the break-even a seat must clear:
   `break_even = salary / (margin_rate - commission_rate)`.
5. **Forecasts** the next *H* months and computes expected gross margin for keeping vs
   dropping a head.
6. **Recommends** ADD / KEEP / DROP, and flags the "naive trap" — judging a person by
   their recorded sales when those sales are really re-routable store demand.

## Decision rule it applies

- Marginal head's **upper** CI below break-even → **don't replace / reduce** (overstaffed).
- Marginal head's **lower** CI above break-even → **replace / you may be understaffed**.
- CI **straddles** break-even → **don't replace, monitor coverage** (no expected upside,
  certain salary cost).

## Limitations

- Needs some headcount variation over time to estimate the headcount effect precisely.
- The math can't see service quality (queues, walk-outs at peak). Treat a "drop"
  recommendation as "drop **and monitor** peak-hour coverage," not "cut blindly."
- Assumes the cost inputs (salary, commission, margin rate) are in the same units as
  `Sales`.

## License

The code is available under the [MIT License](LICENSE). `data.csv` is the sample dataset supplied with the exercise and is not covered by it.
