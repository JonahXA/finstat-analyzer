"""Extract normalized annual financials from an EDGAR companyfacts document.

Companies tag the same economic concept with different US-GAAP tags depending
on era and preparer. Each normalized metric therefore maps to a prioritized
list of tag fallbacks; the first tag with usable annual data wins.
"""

from __future__ import annotations

from datetime import date

import pandas as pd

# Metric -> (unit, [tag fallbacks in priority order])
# unit: "USD", "USD/shares", or "shares"
TAG_MAP: dict[str, tuple[str, list[str]]] = {
    "revenue": (
        "USD",
        [
            "RevenueFromContractWithCustomerExcludingAssessedTax",
            "RevenueFromContractWithCustomerIncludingAssessedTax",
            "Revenues",
            "SalesRevenueNet",
            "SalesRevenueGoodsNet",
        ],
    ),
    "cost_of_revenue": (
        "USD",
        ["CostOfRevenue", "CostOfGoodsAndServicesSold", "CostOfGoodsSold"],
    ),
    "gross_profit": ("USD", ["GrossProfit"]),
    "operating_income": ("USD", ["OperatingIncomeLoss"]),
    "net_income": ("USD", ["NetIncomeLoss", "ProfitLoss"]),
    "interest_expense": (
        "USD",
        ["InterestExpense", "InterestExpenseDebt", "InterestAndDebtExpense"],
    ),
    "total_assets": ("USD", ["Assets"]),
    "current_assets": ("USD", ["AssetsCurrent"]),
    "total_liabilities": ("USD", ["Liabilities"]),
    "current_liabilities": ("USD", ["LiabilitiesCurrent"]),
    "equity": (
        "USD",
        [
            "StockholdersEquity",
            "StockholdersEquityIncludingPortionAttributableToNoncontrollingInterest",
        ],
    ),
    "cash": (
        "USD",
        [
            "CashAndCashEquivalentsAtCarryingValue",
            "CashCashEquivalentsRestrictedCashAndRestrictedCashEquivalents",
        ],
    ),
    "short_term_investments": ("USD", ["ShortTermInvestments", "MarketableSecuritiesCurrent"]),
    "inventory": ("USD", ["InventoryNet"]),
    "receivables": ("USD", ["AccountsReceivableNetCurrent"]),
    "long_term_debt": (
        "USD",
        ["LongTermDebtNoncurrent", "LongTermDebt", "LongTermDebtAndCapitalLeaseObligations"],
    ),
    "operating_cash_flow": (
        "USD",
        [
            "NetCashProvidedByUsedInOperatingActivities",
            "NetCashProvidedByUsedInOperatingActivitiesContinuingOperations",
        ],
    ),
    "capex": (
        "USD",
        [
            "PaymentsToAcquirePropertyPlantAndEquipment",
            "PaymentsToAcquireProductiveAssets",
        ],
    ),
    "eps_diluted": ("USD/shares", ["EarningsPerShareDiluted", "EarningsPerShareBasic"]),
}

ANNUAL_FORMS = ("10-K", "10-K/A", "20-F", "20-F/A")

# Balance-sheet items are instant facts (no start date); everything else is a
# fiscal-year duration fact.
INSTANT_METRICS = {
    "total_assets",
    "current_assets",
    "total_liabilities",
    "current_liabilities",
    "equity",
    "cash",
    "short_term_investments",
    "inventory",
    "receivables",
    "long_term_debt",
}


def _iso(d: str) -> date:
    return date.fromisoformat(d)


def _annual_series(tag_data: dict, unit: str, instant: bool) -> dict[int, float]:
    """Return {fiscal_year: value} for one tag, keeping the latest filing."""
    units = tag_data.get("units", {})
    entries = units.get(unit, [])
    if not entries and unit == "USD/shares":
        entries = units.get("USD/share", [])

    best: dict[int, tuple[str, float]] = {}  # fy -> (filed_date, value)
    for e in entries:
        if e.get("form", "") not in ANNUAL_FORMS:
            continue
        end = e.get("end")
        val = e.get("val")
        if end is None or val is None:
            continue
        if not instant:
            start = e.get("start")
            if start is None:
                continue
            days = (_iso(end) - _iso(start)).days
            if not 330 <= days <= 400:  # keep only full-fiscal-year durations
                continue
        else:
            # Instant facts in a 10-K include prior-year comparatives; the
            # fp=="FY" filter keeps the fiscal-year-end snapshot.
            if e.get("fp") != "FY":
                continue
        fy = _iso(end).year
        filed = e.get("filed", "")
        if fy not in best or filed >= best[fy][0]:
            best[fy] = (filed, float(val))
    return {fy: v for fy, (_, v) in best.items()}


def extract_annual_financials(facts: dict, years: int = 5) -> pd.DataFrame:
    """Build a DataFrame of normalized annual financials.

    Parameters
    ----------
    facts:
        An EDGAR ``companyfacts`` document.
    years:
        Number of most recent fiscal years to keep.

    Returns
    -------
    DataFrame indexed by fiscal year (int), one column per metric in
    ``TAG_MAP``. Missing values are NaN.
    """
    gaap = facts.get("facts", {}).get("us-gaap", {})
    columns: dict[str, dict[int, float]] = {}

    for metric, (unit, tags) in TAG_MAP.items():
        series: dict[int, float] = {}
        for tag in tags:
            if tag in gaap:
                series = _annual_series(gaap[tag], unit, metric in INSTANT_METRICS)
                if series:
                    break
        columns[metric] = series

    df = pd.DataFrame(columns)
    if df.empty:
        return df
    df = df.sort_index()

    # Derive gross profit if not tagged directly
    if "gross_profit" in df and "revenue" in df and "cost_of_revenue" in df:
        derived = df["revenue"] - df["cost_of_revenue"]
        df["gross_profit"] = df["gross_profit"].fillna(derived)

    return df.tail(years)
