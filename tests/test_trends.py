import pandas as pd
import pytest

from sec_filing_analyzer.financials import extract_annual_financials
from sec_filing_analyzer.ratios import compute_ratios
from sec_filing_analyzer.trends import red_flags, yoy_changes


def test_yoy_changes(sample_facts):
    fin = extract_annual_financials(sample_facts)
    yoy = yoy_changes(fin)
    # revenue 90 -> 100 = +11.11%
    assert yoy.at[2024, "revenue"] == pytest.approx(100 / 90 * 100 - 100)
    assert pd.isna(yoy.at[2022, "revenue"])  # first year has no prior


def test_healthy_company_has_no_flags(sample_facts):
    fin = extract_annual_financials(sample_facts)
    ratios = compute_ratios(fin)
    assert red_flags(fin, ratios) == []


def test_low_current_ratio_flag(sample_facts):
    for e in sample_facts["facts"]["us-gaap"]["LiabilitiesCurrent"]["units"]["USD"]:
        e["val"] = 100e9  # CL > CA
    fin = extract_annual_financials(sample_facts)
    ratios = compute_ratios(fin)
    assert any("Current ratio below 1.0" in f for f in red_flags(fin, ratios))


def test_high_leverage_flag(sample_facts):
    for e in sample_facts["facts"]["us-gaap"]["StockholdersEquity"]["units"]["USD"]:
        e["val"] = 10e9  # D/E = 12
    fin = extract_annual_financials(sample_facts)
    ratios = compute_ratios(fin)
    assert any("Debt-to-equity above 2.0" in f for f in red_flags(fin, ratios))


def test_declining_margin_flag(sample_facts):
    # Make net income fall each year: 30 -> 17 -> 5 (margins 37.5% -> 18.9% -> 5%)
    vals = {2022: 30e9, 2023: 17e9, 2024: 5e9}
    for e in sample_facts["facts"]["us-gaap"]["NetIncomeLoss"]["units"]["USD"]:
        e["val"] = vals[e["fy"]]
    fin = extract_annual_financials(sample_facts)
    ratios = compute_ratios(fin)
    assert any("Net margin declined two consecutive years" in f for f in red_flags(fin, ratios))


def test_negative_fcf_flag(sample_facts):
    for e in sample_facts["facts"]["us-gaap"]["NetCashProvidedByUsedInOperatingActivities"]["units"]["USD"]:
        e["val"] = 1e9  # OCF 1B < capex -> negative FCF (also triggers earnings-quality flag)
    fin = extract_annual_financials(sample_facts)
    ratios = compute_ratios(fin)
    flags = red_flags(fin, ratios)
    assert any("Negative free cash flow" in f for f in flags)


def test_empty_ratios_no_flags():
    assert red_flags(pd.DataFrame(), pd.DataFrame()) == []
