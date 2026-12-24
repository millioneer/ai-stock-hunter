import pandas as pd
import numpy as np

def clip(v, lo=0, hi=100):
    try:
        if pd.isna(v): return 0.0
        return float(max(lo, min(hi, v)))
    except Exception:
        return 0.0

def score_universe(df):
    if df.empty: return df
    x = df.copy()
    for col in ["revenue_growth_yoy", "gross_margin", "cash_runway_months", "market_cap", "avg_volume", "price"]:
        if col not in x: x[col] = np.nan
    for col in ["cash", "total_debt"]:
        if col not in x: x[col] = np.nan
    growth = x.revenue_growth_yoy.apply(lambda v: clip((v + .10) / .50 * 100))
    margin = x.gross_margin.apply(lambda v: clip(v / .60 * 100))
    runway = x.cash_runway_months.apply(lambda v: 100 if pd.notna(v) and v >= 24 else clip(v / 24 * 100))
    liquidity = x.avg_volume.apply(lambda v: clip(v / 1_000_000 * 100))
    cap = x.market_cap.apply(lambda v: 100 if pd.notna(v) and 300e6 <= v <= 2e9 else 40)
    cash_debt = x.apply(lambda r: 75 if pd.isna(r.get("cash")) or pd.isna(r.get("total_debt")) else
                        (100 if r["cash"] >= r["total_debt"] else clip(r["cash"] / max(r["total_debt"], 1) * 100)), axis=1)
    completeness = x[["revenue_growth_yoy","gross_margin","cash_runway_months","cash","total_debt"]].notna().sum(axis=1) / 5 * 100
    positive_growth = x.revenue_growth_yoy.apply(lambda v: 100 if pd.notna(v) and v > 0 else 0)
    x["business_quality_score"] = (growth*.25 + margin*.15 + runway*.15 +
                                   liquidity*.10 + cap*.10 + cash_debt*.10 +
                                   completeness*.10 + positive_growth*.05).round(1)
    x["investment_opportunity_score"] = np.nan
    x["risk_flags"] = x.apply(risk_flags, axis=1)
    x["score_explanation"] = x.apply(explain, axis=1)
    return x

def risk_flags(r):
    flags = []
    if pd.notna(r.get("cash_runway_months")) and r["cash_runway_months"] < 12: flags.append("cash runway < 12m")
    if pd.notna(r.get("gross_margin")) and r["gross_margin"] < .20: flags.append("gross margin < 20%")
    if pd.notna(r.get("avg_volume")) and r["avg_volume"] < 1_000_000: flags.append("liquidity review")
    if pd.notna(r.get("price")) and r["price"] < 3: flags.append("share price < $3")
    return "; ".join(flags) if flags else "Needs filing-level review"

def explain(r):
    bits = []
    if pd.notna(r.get("revenue_growth_yoy")): bits.append(f"выручка YoY {r['revenue_growth_yoy']*100:.1f}%")
    if pd.notna(r.get("gross_margin")): bits.append(f"валовая маржа {r['gross_margin']*100:.1f}%")
    if pd.notna(r.get("cash_runway_months")): bits.append(f"денежный запас ~{r['cash_runway_months']:.0f} мес.")
    return "; ".join(bits) if bits else "Недостаточно фундаментальных данных"
