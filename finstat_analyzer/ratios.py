"""Financial ratio computation.

All functions take the normalized annual financials DataFrame produced by
``financials.extract_annual_financials`` (fiscal years as index) and return a
DataFrame of ratios with the same index. Missing inputs yield NaN rather than
raising errors.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# Ratio -> (category, is_percentage)
RATIO_META: dict[str, tuple[str, bool]] = {
    "current_ratio": ("Liquidity", False),
    "quick_ratio": ("Liquidity", False),
    "cash_ratio": ("Liquidity", False),
    "working_capital": ("Liquidity", False),
    "debt_to_equity": ("Leverage", False),
    "debt_to_assets": ("Leverage", False),
    "interest_coverage": ("Leverage", False),
    "gross_margin": ("Profitability", True),
    "operating_margin": ("Profitability", True),
    "net_margin": ("Profitability", True),
    "roa": ("Profitability", True),
    "roe": ("Profitability", True),
    "asset_turnover": ("Efficiency", False),
    "inventory_turnover": ("Efficiency", False),
    "receivables_turnover": ("Efficiency", False),
    "fcf": ("Cash flow", False),
    "fcf_margin": ("Cash flow", True),
    "ocf_to_liabilities": ("Cash flow", False),
}


def _col(df: pd.DataFrame, name: str) -> pd.Series:
    """Column as float Series, or all-NaN if absent."""
    if name in df.columns:
        return df[name].astype(float)
    return pd.Series(np.nan, index=df.index, dtype=float)


def _safe_div(a: pd.Series, b: pd.Series) -> pd.Series:
    return a / b.replace(0, np.nan)


def compute_ratios(fin: pd.DataFrame) -> pd.DataFrame:
    """Compute the full ratio suite from annual financials."""
    if fin.empty:
        return pd.DataFrame(columns=list(RATIO_META))

    rev = _col(fin, "revenue")
    ni = _col(fin, "net_income")
    gp = _col(fin, "gross_profit")
    oi = _col(fin, "operating_income")
    ta = _col(fin, "total_assets")
    ca = _col(fin, "current_assets")
    tl = _col(fin, "total_liabilities")
    cl = _col(fin, "current_liabilities")
    eq = _col(fin, "equity")
    cash = _col(fin, "cash")
    sti = _col(fin, "short_term_investments").fillna(0)
    inv = _col(fin, "inventory")
    ar = _col(fin, "receivables")
    ltd = _col(fin, "long_term_debt")
    ie = _col(fin, "interest_expense")
    ocf = _col(fin, "operating_cash_flow")
    capex = _col(fin, "capex").fillna(0)

    out = pd.DataFrame(index=fin.index)

    # Liquidity
    out["current_ratio"] = _safe_div(ca, cl)
    out["quick_ratio"] = _safe_div(ca - inv.fillna(0), cl)
    out["cash_ratio"] = _safe_div(cash + sti, cl)
    out["working_capital"] = ca - cl

    # Leverage
    out["debt_to_equity"] = _safe_div(tl, eq)
    out["debt_to_assets"] = _safe_div(tl, ta)
    out["interest_coverage"] = _safe_div(oi, ie)

    # Profitability
    out["gross_margin"] = _safe_div(gp, rev)
    out["operating_margin"] = _safe_div(oi, rev)
    out["net_margin"] = _safe_div(ni, rev)
    out["roa"] = _safe_div(ni, ta)
    out["roe"] = _safe_div(ni, eq)

    # Efficiency
    out["asset_turnover"] = _safe_div(rev, ta)
    out["inventory_turnover"] = _safe_div(_col(fin, "cost_of_revenue"), inv)
    out["receivables_turnover"] = _safe_div(rev, ar)

    # Cash flow
    out["fcf"] = ocf - capex
    out["fcf_margin"] = _safe_div(out["fcf"], rev)
    out["ocf_to_liabilities"] = _safe_div(ocf, tl)

    return out
