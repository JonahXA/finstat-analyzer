"""Year-over-year trend analysis and rule-based red flags."""

from __future__ import annotations

import pandas as pd


def yoy_changes(df: pd.DataFrame) -> pd.DataFrame:
    """Year-over-year change for every column.

    Percentage change for level metrics (revenue, assets, FCF, ...) and
    absolute change (in points) for ratio columns would mix units, so this
    returns simple percent change throughout; interpret ratio rows as relative
    change in the ratio.
    """
    return df.pct_change(fill_method=None) * 100


def red_flags(fin: pd.DataFrame, ratios: pd.DataFrame) -> list[str]:
    """Rule-based warning flags evaluated on the most recent fiscal years.

    Returns human-readable strings; empty list means no flags fired.
    """
    flags: list[str] = []
    if ratios.empty:
        return flags

    latest = ratios.index[-1]

    def _val(col: str, year=None):
        year = year if year is not None else latest
        if col in ratios.columns and year in ratios.index:
            v = ratios.at[year, col]
            return None if pd.isna(v) else float(v)
        return None

    # Liquidity
    cr = _val("current_ratio")
    if cr is not None and cr < 1.0:
        flags.append(f"Current ratio below 1.0 in FY{latest} ({cr:.2f}) — potential short-term liquidity pressure")

    # Leverage
    de = _val("debt_to_equity")
    if de is not None and de > 2.0:
        flags.append(f"Debt-to-equity above 2.0 in FY{latest} ({de:.2f}) — high leverage")
    if de is not None and de < 0:
        flags.append(f"Negative stockholders' equity in FY{latest} — liabilities exceed assets attributable to shareholders")
    ic = _val("interest_coverage")
    if ic is not None and 0 <= ic < 2.0:
        flags.append(f"Interest coverage below 2x in FY{latest} ({ic:.1f}x) — earnings thinly cover interest")

    # Profitability trends (two consecutive declines)
    for col, label in [("net_margin", "Net margin"), ("operating_margin", "Operating margin"), ("gross_margin", "Gross margin")]:
        if col in ratios.columns:
            s = ratios[col].dropna()
            if len(s) >= 3 and s.iloc[-1] < s.iloc[-2] < s.iloc[-3]:
                flags.append(f"{label} declined two consecutive years ({s.iloc[-3]:.1%} → {s.iloc[-2]:.1%} → {s.iloc[-1]:.1%})")

    nm = _val("net_margin")
    if nm is not None and nm < 0:
        flags.append(f"Net loss in FY{latest} (net margin {nm:.1%})")

    # Cash flow
    fcf = _val("fcf")
    if fcf is not None and fcf < 0:
        flags.append(f"Negative free cash flow in FY{latest} (${fcf/1e6:,.0f}M)")
    ni_pos = "net_income" in fin.columns and latest in fin.index and pd.notna(fin.at[latest, "net_income"]) and fin.at[latest, "net_income"] > 0
    ocf = fin.at[latest, "operating_cash_flow"] if "operating_cash_flow" in fin.columns and latest in fin.index else None
    if ni_pos and ocf is not None and pd.notna(ocf) and ocf < fin.at[latest, "net_income"] * 0.5:
        flags.append(f"Operating cash flow well below net income in FY{latest} — possible earnings-quality concern")

    # Growth
    if "revenue" in fin.columns:
        rev = fin["revenue"].dropna()
        if len(rev) >= 3 and rev.iloc[-1] < rev.iloc[-2] < rev.iloc[-3]:
            flags.append("Revenue declined two consecutive years")

    return flags
