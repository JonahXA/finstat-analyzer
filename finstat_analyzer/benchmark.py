"""Peer benchmarking: latest-year ratio comparison and percentile ranks."""

from __future__ import annotations

import pandas as pd

from .edgar import EdgarClient
from .financials import extract_annual_financials
from .ratios import compute_ratios

# Higher is better for these; used to orient percentile ranks.
HIGHER_IS_BETTER = {
    "current_ratio", "quick_ratio", "cash_ratio", "working_capital",
    "interest_coverage", "gross_margin", "operating_margin", "net_margin",
    "roa", "roe", "asset_turnover", "inventory_turnover",
    "receivables_turnover", "fcf", "fcf_margin", "ocf_to_liabilities",
}


def latest_ratios(facts: dict, years: int = 5) -> pd.Series:
    """Most recent fiscal year's ratios for one companyfacts document."""
    fin = extract_annual_financials(facts, years=years)
    ratios = compute_ratios(fin)
    if ratios.empty:
        return pd.Series(dtype=float)
    return ratios.iloc[-1]


def benchmark_peers(
    target: str,
    peers: list[str],
    client: EdgarClient | None = None,
    years: int = 5,
) -> tuple[pd.DataFrame, pd.Series]:
    """Compare target vs peers on latest-year ratios.

    Returns
    -------
    (table, percentiles):
        ``table`` — ratios as rows, one column per ticker.
        ``percentiles`` — target's percentile rank (0–100) within the group
        for each ratio, oriented so 100 = best.
    """
    client = client or EdgarClient()
    tickers = [target] + [p for p in peers if p.upper() != target.upper()]

    cols: dict[str, pd.Series] = {}
    for t in tickers:
        try:
            cols[t.upper()] = latest_ratios(client.company_facts(t), years=years)
        except Exception:
            continue  # skip peers that fail to resolve

    table = pd.DataFrame(cols)
    if table.empty or target.upper() not in table.columns:
        return table, pd.Series(dtype=float)

    pct = {}
    for ratio in table.index:
        row = table.loc[ratio].dropna()
        if target.upper() not in row.index or len(row) < 2:
            continue
        rank = (row < row[target.upper()]).sum() / (len(row) - 1) * 100
        if ratio not in HIGHER_IS_BETTER:  # lower is better -> invert
            rank = 100 - rank
        pct[ratio] = rank
    return table, pd.Series(pct, name="percentile")
