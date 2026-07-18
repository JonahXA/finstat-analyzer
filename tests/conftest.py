"""Shared fixtures: a synthetic EDGAR companyfacts document (offline)."""

from __future__ import annotations

import pytest


def _duration(fy: int, val: float, form: str = "10-K") -> dict:
    return {
        "start": f"{fy - 1}-10-01",
        "end": f"{fy}-09-30",
        "val": val,
        "form": form,
        "fp": "FY",
        "fy": fy,
        "filed": f"{fy}-11-01",
    }


def _instant(fy: int, val: float, form: str = "10-K", fp: str = "FY") -> dict:
    return {
        "end": f"{fy}-09-30",
        "val": val,
        "form": form,
        "fp": fp,
        "fy": fy,
        "filed": f"{fy}-11-01",
    }


def _tag(entries: list[dict], unit: str = "USD") -> dict:
    return {"units": {unit: entries}}


@pytest.fixture
def sample_facts() -> dict:
    """Three fiscal years (2022–2024) of a healthy synthetic company.

    Round numbers chosen so expected ratios are exact:
    FY2024: revenue 100, COGS 60, opinc 25, NI 20, assets 200, CA 80,
            CL 40, liabilities 120, equity 80, cash 30, inventory 20,
            OCF 30, capex 10, LTD 50, interest 5.
    """
    B = 1e9
    gaap = {
        "RevenueFromContractWithCustomerExcludingAssessedTax": _tag(
            [_duration(2022, 80 * B), _duration(2023, 90 * B), _duration(2024, 100 * B)]
        ),
        "CostOfRevenue": _tag(
            [_duration(2022, 50 * B), _duration(2023, 55 * B), _duration(2024, 60 * B)]
        ),
        "OperatingIncomeLoss": _tag(
            [_duration(2022, 18 * B), _duration(2023, 21 * B), _duration(2024, 25 * B)]
        ),
        "NetIncomeLoss": _tag(
            [_duration(2022, 14 * B), _duration(2023, 17 * B), _duration(2024, 20 * B)]
        ),
        "InterestExpense": _tag(
            [_duration(2022, 4 * B), _duration(2023, 4.5 * B), _duration(2024, 5 * B)]
        ),
        "Assets": _tag(
            [_instant(2022, 170 * B), _instant(2023, 185 * B), _instant(2024, 200 * B)]
        ),
        "AssetsCurrent": _tag(
            [_instant(2022, 70 * B), _instant(2023, 75 * B), _instant(2024, 80 * B)]
        ),
        "Liabilities": _tag(
            [_instant(2022, 100 * B), _instant(2023, 110 * B), _instant(2024, 120 * B)]
        ),
        "LiabilitiesCurrent": _tag(
            [_instant(2022, 35 * B), _instant(2023, 38 * B), _instant(2024, 40 * B)]
        ),
        "StockholdersEquity": _tag(
            [_instant(2022, 70 * B), _instant(2023, 75 * B), _instant(2024, 80 * B)]
        ),
        "CashAndCashEquivalentsAtCarryingValue": _tag(
            [_instant(2022, 25 * B), _instant(2023, 28 * B), _instant(2024, 30 * B)]
        ),
        "InventoryNet": _tag(
            [_instant(2022, 15 * B), _instant(2023, 18 * B), _instant(2024, 20 * B)]
        ),
        "LongTermDebtNoncurrent": _tag(
            [_instant(2022, 45 * B), _instant(2023, 48 * B), _instant(2024, 50 * B)]
        ),
        "NetCashProvidedByUsedInOperatingActivities": _tag(
            [_duration(2022, 22 * B), _duration(2023, 26 * B), _duration(2024, 30 * B)]
        ),
        "PaymentsToAcquirePropertyPlantAndEquipment": _tag(
            [_duration(2022, 8 * B), _duration(2023, 9 * B), _duration(2024, 10 * B)]
        ),
        "EarningsPerShareDiluted": _tag(
            [_duration(2022, 1.4), _duration(2023, 1.7), _duration(2024, 2.0)],
            unit="USD/shares",
        ),
    }
    return {"entityName": "Synthetic Corp", "facts": {"us-gaap": gaap}}
