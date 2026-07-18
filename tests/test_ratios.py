import pytest

from sec_filing_analyzer.financials import extract_annual_financials
from sec_filing_analyzer.ratios import compute_ratios


@pytest.fixture
def ratios(sample_facts):
    return compute_ratios(extract_annual_financials(sample_facts))


def test_current_ratio(ratios):
    assert ratios.at[2024, "current_ratio"] == pytest.approx(80 / 40)


def test_quick_ratio_excludes_inventory(ratios):
    assert ratios.at[2024, "quick_ratio"] == pytest.approx((80 - 20) / 40)


def test_debt_to_equity(ratios):
    assert ratios.at[2024, "debt_to_equity"] == pytest.approx(120 / 80)


def test_interest_coverage(ratios):
    assert ratios.at[2024, "interest_coverage"] == pytest.approx(25 / 5)


def test_margins(ratios):
    assert ratios.at[2024, "gross_margin"] == pytest.approx(0.40)
    assert ratios.at[2024, "operating_margin"] == pytest.approx(0.25)
    assert ratios.at[2024, "net_margin"] == pytest.approx(0.20)


def test_roe_roa(ratios):
    assert ratios.at[2024, "roe"] == pytest.approx(20 / 80)
    assert ratios.at[2024, "roa"] == pytest.approx(20 / 200)


def test_fcf(ratios):
    assert ratios.at[2024, "fcf"] == pytest.approx(20e9)
    assert ratios.at[2024, "fcf_margin"] == pytest.approx(0.20)


def test_inventory_turnover_uses_cogs(ratios):
    assert ratios.at[2024, "inventory_turnover"] == pytest.approx(60 / 20)


def test_zero_denominator_gives_nan(sample_facts):
    for e in sample_facts["facts"]["us-gaap"]["LiabilitiesCurrent"]["units"]["USD"]:
        e["val"] = 0
    ratios = compute_ratios(extract_annual_financials(sample_facts))
    assert ratios["current_ratio"].isna().all()


def test_empty_input():
    import pandas as pd

    out = compute_ratios(pd.DataFrame())
    assert out.empty
