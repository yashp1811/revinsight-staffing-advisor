#!/usr/bin/env python3
"""
staffing_advisor.py  --  Sales-staff right-sizing advisor for a retail store.

WHAT IT DOES
------------
Given a CSV of monthly sales-by-salesperson (the RevInsight format), it decides
whether you should ADD, KEEP, or DROP a salesperson, by answering the only question
that matters for gross margin:

    "How much does ONE MORE salesperson add to TOTAL store sales?"
    (not how much that person personally rings up)

It then compares that marginal contribution to the break-even a salesperson must
clear, forecasts the next H months, and prints a recommendation with the logic.

THE CORE INSIGHT (why naive analysis fails)
-------------------------------------------
A salesperson's recorded sales OVERSTATE their value when the store is
demand-constrained (footfall/season driven). If a customer's favourite rep is off,
another rep serves them, so total sales barely change. The script measures the real,
marginal effect of headcount on the store TOTAL via a regression that controls for
seasonality and trend, and reports its confidence interval.

ECONOMIC RULE
-------------
Margin = margin_rate*Sales - salary*N - commission_rate*Sales
A seat is worth keeping only if it adds more than:
    break_even = salary / (margin_rate - commission_rate)   [sales per person-month]

INPUT FORMAT
------------
CSV with columns:  Month, Sales, <one column per salesperson>
Salesperson columns may be named "sale sp1", "sp1", "salesperson 1", etc.
A zero (or blank) means that person was not active that month. `Sales` should be the
monthly store total (the script also works if it must reconstruct it from the people).

USAGE
-----
    python staffing_advisor.py data.csv
    python staffing_advisor.py data.csv --salary 3 --commission 0.05 --margin-rate 0.5 --horizon 6
    python staffing_advisor.py data.csv --resigned sp12      # name the leaver explicitly

Only dependencies: pandas, numpy.   (pip install pandas numpy)
"""

import argparse
import sys
import numpy as np
import pandas as pd


# ---------------------------------------------------------------- data loading
def load(csv_path):
    df = pd.read_csv(csv_path, skipinitialspace=True)
    df.columns = [c.strip() for c in df.columns]

    # find the Month column
    month_col = next((c for c in df.columns if c.lower().startswith("month")), df.columns[0])

    # find salesperson columns: anything that looks like a person (sp/salesperson + number)
    import re
    sp_cols = [c for c in df.columns
               if re.search(r"(sp|salesperson)\s*\d+", c.lower())]
    if not sp_cols:
        # fall back: every numeric column except Month / Sales
        sp_cols = [c for c in df.columns
                   if c not in (month_col,) and "sale" in c.lower() and c.lower() != "sales"]

    # find / build the store-total Sales column
    total_col = next((c for c in df.columns
                      if c.lower() in ("sales", "total", "total sales")), None)
    for c in sp_cols:
        df[c] = pd.to_numeric(df[c], errors="coerce").fillna(0.0)
    if total_col:
        df[total_col] = pd.to_numeric(df[total_col], errors="coerce")
        df["__Sales"] = df[total_col].fillna(df[sp_cols].sum(axis=1))
    else:
        df["__Sales"] = df[sp_cols].sum(axis=1)

    df["__Month"] = pd.to_numeric(df[month_col], errors="coerce")
    df = df.dropna(subset=["__Month"]).reset_index(drop=True)
    df["__Month"] = df["__Month"].astype(int)
    df["__head"] = (df[sp_cols] > 0).sum(axis=1)

    def short(c):  # tidy display name
        m = re.search(r"(sp|salesperson)\s*\d+", c.lower())
        return m.group(0).replace(" ", "") if m else c
    return df, sp_cols, {c: short(c) for c in sp_cols}


# -------------------------------------------------------------- core modelling
def detect_steady_from(df):
    """A new store's sales follow an S-curve (ramp-up) before plateauing. A linear
    trend can't model that, so the ramp-up months would pollute the headcount
    estimate. We start the analysis only once sales have matured: the first month
    whose trailing 6-month average reaches 85% of its eventual peak AND headcount
    has reached its long-run mode. Falls back gracefully for short histories."""
    d = df.sort_values("__Month").reset_index(drop=True)
    roll = d["__Sales"].rolling(6, min_periods=3).mean()
    if roll.notna().any() and roll.max() > 0:
        thresh = 0.85 * roll.max()
        matured = d.loc[roll >= thresh, "__Month"]
        mat_month = int(matured.min()) if len(matured) else int(d["__Month"].min())
    else:
        mat_month = int(d["__Month"].min())
    mode_head = int(d["__head"].mode().iloc[0])
    reached = d.loc[d["__head"] >= mode_head, "__Month"]
    head_month = int(reached.min()) if len(reached) else int(d["__Month"].min())
    cand = max(mat_month, head_month)
    # safety: keep at least ~24 obs if the history allows it
    if (d["__Month"].max() - cand) < 18 and len(d) > 24:
        cand = int(d["__Month"].iloc[len(d) - 24])
    return cand


def fit_seasonal_model(df, steady_from=None):
    """OLS: Sales ~ month-of-year dummies + linear trend + headcount.
    Returns dict with coefficients, the headcount coef and its 95% CI, R^2,
    and a predict() closure. Seasonality is modelled on a 12-month cycle."""
    d = df.copy()
    if steady_from is None:
        steady_from = detect_steady_from(df)
    d = d[d["__Month"] >= steady_from].copy()
    d["m12"] = ((d["__Month"] - 1) % 12) + 1

    Xd = pd.get_dummies(d["m12"], prefix="m", drop_first=True).astype(float)
    Xd["trend"] = d["__Month"].astype(float)
    Xd["head"] = d["__head"].astype(float)
    Xd["const"] = 1.0
    cols = list(Xd.columns)
    X = Xd.values
    y = d["__Sales"].values

    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    resid = y - X @ beta
    n, k = X.shape
    dof = max(n - k, 1)
    s2 = (resid @ resid) / dof
    try:
        cov = s2 * np.linalg.inv(X.T @ X)
        se = np.sqrt(np.maximum(np.diag(cov), 0.0))
    except np.linalg.LinAlgError:
        se = np.full(k, np.nan)
    r2 = 1 - resid.var() / y.var() if y.var() > 0 else float("nan")

    hi = cols.index("head")
    head_coef, head_se = beta[hi], se[hi]

    def predict(month, head):
        row = {c: 0.0 for c in cols}
        row["const"] = 1.0
        row["trend"] = float(month)
        row["head"] = float(head)
        key = f"m_{((month - 1) % 12) + 1}"
        if key in row:
            row[key] = 1.0
        return float(sum(beta[cols.index(c)] * row[c] for c in cols))

    return {
        "steady_from": steady_from, "cols": cols, "beta": beta,
        "head_coef": head_coef, "head_ci": (head_coef - 1.96 * head_se,
                                            head_coef + 1.96 * head_se),
        "r2": r2, "predict": predict, "n": n,
    }


def r2_only_season(df, steady_from):
    d = df[df["__Month"] >= steady_from].copy()
    d["m12"] = ((d["__Month"] - 1) % 12) + 1
    X = pd.get_dummies(d["m12"], prefix="m", drop_first=True).astype(float)
    X["const"] = 1.0
    b, *_ = np.linalg.lstsq(X.values, d["__Sales"].values, rcond=None)
    res = d["__Sales"].values - X.values @ b
    return 1 - res.var() / d["__Sales"].values.var()


# -------------------------------------------------------------------- helpers
def detect_resignation(df, sp_cols, names):
    """Guess who just left: active in an earlier recent month but zero in the last."""
    last = df.iloc[-1]
    recent = df.iloc[max(0, len(df) - 4):-1]
    gone = [c for c in sp_cols
            if last[c] == 0 and (recent[c] > 0).any()]
    return gone


def margin(total_sales, N, salary, comm, mrate, H):
    return mrate * total_sales - salary * N * H - comm * total_sales


# --------------------------------------------------------------------- report
def advise(csv_path, salary, comm, mrate, H, resigned=None, target=None):
    df, sp_cols, names = load(csv_path)
    model = fit_seasonal_model(df)
    breakeven = salary / (mrate - comm)
    coef, (lo, hi) = model["head_coef"], model["head_ci"]

    cur_head = int(df.iloc[-1]["__head"])
    last_month = int(df.iloc[-1]["__Month"])
    last = df.iloc[-1]
    earners = sorted(((names[c], last[c]) for c in sp_cols if last[c] > 0),
                     key=lambda t: -t[1])

    if resigned is None:
        guesses = detect_resignation(df, sp_cols, names)
        resigned = names[guesses[0]] if guesses else None

    # forecast next H months (sales ~ demand-constrained, ~independent of N)
    fut = [last_month + i for i in range(1, H + 1)]
    sales_keep = sum(model["predict"](m, cur_head) for m in fut)       # N stays
    sales_drop = sum(model["predict"](m, cur_head - 1) for m in fut)   # N-1

    # margins. "Demand-constrained" view: total ~ unchanged when N changes by 1.
    base_sales = (sales_keep + sales_drop) / 2  # midpoint, ~headcount-independent
    m_keep = margin(base_sales, cur_head, salary, comm, mrate, H)
    m_drop = margin(base_sales, cur_head - 1, salary, comm, mrate, H)
    m_keep_generous = margin(base_sales + max(coef, 0) * H, cur_head,
                             salary, comm, mrate, H)

    r2_season = r2_only_season(df, model["steady_from"])

    # ---- decision logic on the MARGINAL contribution vs break-even ----
    if hi < breakeven:
        verdict = "DO NOT REPLACE / consider reducing headcount"
        why = ("the upper 95% bound of a salesperson's marginal sales is still below "
               "break-even - extra seats reliably lose money")
    elif lo > breakeven:
        verdict = "REPLACE (and you may even be understaffed)"
        why = ("even the lower 95% bound of marginal sales clears break-even - seats "
               "pay for themselves")
    else:
        verdict = "DO NOT REPLACE (monitor coverage)"
        why = ("the marginal salesperson sits at the break-even line (CI straddles it) "
               "- backfilling has no expected upside but a certain salary cost")

    # ------------------------------------------------------------- print
    L = []
    P = L.append
    P("=" * 70)
    P("  STORE STAFFING ADVISOR - RECOMMENDATION")
    P("=" * 70)
    P(f"Data: {csv_path}   months 1..{last_month}   current headcount: {cur_head}")
    if resigned:
        P(f"Detected/supplied resignation: {resigned}")
    P(f"Economics: margin_rate={mrate:.0%}  salary={salary}/person/mo  "
      f"commission={comm:.0%}  horizon={H} months")
    P("")
    P(">>> RECOMMENDATION: " + verdict)
    P(f"    Reason: {why}.")
    P("")
    P("-- Key evidence --------------------------------------------------")
    nature = ("DEMAND-constrained (footfall/season-driven; extra staff mostly split "
              "the same pie)" if (model["r2"] - r2_season) < 0.05
              else "STAFF-DRIVEN (each person adds largely independent sales)")
    P(f"1. Store sales look {nature}:")
    P(f"     R^2 season only            = {r2_season:.3f}")
    P(f"     R^2 season+trend+headcount = {model['r2']:.3f}   "
      f"(headcount adds {model['r2']-r2_season:+.3f})")
    P(f"2. Marginal sales per extra salesperson = {coef:.2f}  "
      f"(95% CI {lo:.2f} .. {hi:.2f})")
    P(f"   Break-even a seat must clear            = {breakeven:.2f}   "
      f"(= salary / (margin% - commission%))")
    P(f"   -> marginal head is "
      f"{'BELOW' if coef < breakeven else 'ABOVE'} break-even.")
    if resigned and (model["r2"] - r2_season) < 0.05:
        rec_sales = last[next(c for c in sp_cols if names[c] == resigned)]
        net = (mrate - comm) * rec_sales
        P(f"3. NAIVE trap: {resigned} recorded {rec_sales:.1f} last month "
          f"(looks worth {net:.1f} vs salary {salary}),")
        P(f"   but that demand re-routes to remaining staff - it is NOT incremental.")
    P("")
    P("-- Next %d months (forecast) -------------------------------------" % H)
    for m in fut:
        P(f"     M{m}: {model['predict'](m, cur_head-1):7.1f}")
    P(f"   Forecast total store sales ~ {base_sales:.1f} (~ same at N={cur_head} or N={cur_head-1})")
    P("")
    P("-- 6-month gross margin comparison -------------------------------")
    P(f"     Drop to N={cur_head-1} (don't replace): {m_drop:8.1f}")
    P(f"     Keep  N={cur_head}   (replace), central: {m_keep:8.1f}")
    P(f"     Keep  N={cur_head}   (replace), generous:{m_keep_generous:8.1f}")
    gain_central = m_drop - m_keep
    gain_generous = m_drop - m_keep_generous
    P(f"   => NOT replacing changes margin by {gain_central:+.1f} (central) to "
      f"{gain_generous:+.1f} (generous).")
    P("")
    P("-- Current team (last month sales) -------------------------------")
    P("     " + ", ".join(f"{n}:{v:.1f}" for n, v in earners))
    P("=" * 70)
    out = "\n".join(L)
    print(out)
    return out


def main():
    ap = argparse.ArgumentParser(description="Retail sales-staff right-sizing advisor.")
    ap.add_argument("csv", help="path to monthly sales-by-salesperson CSV")
    ap.add_argument("--salary", type=float, default=3.0, help="salary per person per month")
    ap.add_argument("--commission", type=float, default=0.05, help="commission as fraction of sales")
    ap.add_argument("--margin-rate", type=float, default=0.5, help="gross margin as fraction of sales")
    ap.add_argument("--horizon", type=int, default=6, help="planning horizon in months")
    ap.add_argument("--resigned", default=None, help="name of person who resigned (else auto-detect)")
    args = ap.parse_args()
    try:
        advise(args.csv, args.salary, args.commission, args.margin_rate,
               args.horizon, resigned=args.resigned)
    except FileNotFoundError:
        sys.exit(f"File not found: {args.csv}")


if __name__ == "__main__":
    main()
