import pandas as pd

from sec_filing_analyzer.financials import extract_annual_financials


def test_extracts_three_fiscal_years(sample_facts):
    fin = extract_annual_financials(sample_facts, years=5)
    assert list(fin.index) == [2022, 2023, 2024]


def test_years_limit(sample_facts):
    fin = extract_annual_financials(sample_facts, years=2)
    assert list(fin.index) == [2023, 2024]


def test_revenue_values(sample_facts):
    fin = extract_annual_financials(sample_facts)
    assert fin.at[2024, "revenue"] == 100e9
    assert fin.at[2022, "revenue"] == 80e9


def test_gross_profit_derived_from_revenue_minus_cogs(sample_facts):
    # No GrossProfit tag in fixture -> must be derived
    fin = extract_annual_financials(sample_facts)
    assert fin.at[2024, "gross_profit"] == 40e9


def test_instant_facts_extracted(sample_facts):
    fin = extract_annual_financials(sample_facts)
    assert fin.at[2024, "total_assets"] == 200e9
    assert fin.at[2024, "equity"] == 80e9


def test_quarterly_forms_ignored(sample_facts):
    # Add a 10-Q entry with a bogus value; it must not leak in
    tag = sample_facts["facts"]["us-gaap"]["NetIncomeLoss"]
    tag["units"]["USD"].append(
        {
            "start": "2024-07-01",
            "end": "2024-09-30",
            "val": 999e9,
            "form": "10-Q",
            "fp": "Q3",
            "filed": "2024-10-15",
        }
    )
    fin = extract_annual_financials(sample_facts)
    assert fin.at[2024, "net_income"] == 20e9


def test_amendment_supersedes_original(sample_facts):
    tag = sample_facts["facts"]["us-gaap"]["NetIncomeLoss"]
    tag["units"]["USD"].append(
        {
            "start": "2023-10-01",
            "end": "2024-09-30",
            "val": 21e9,
            "form": "10-K/A",
            "fp": "FY",
            "filed": "2025-01-15",
        }
    )
    fin = extract_annual_financials(sample_facts)
    assert fin.at[2024, "net_income"] == 21e9


def test_missing_tag_yields_nan_column(sample_facts):
    del sample_facts["facts"]["us-gaap"]["InventoryNet"]
    fin = extract_annual_financials(sample_facts)
    assert fin["inventory"].isna().all()


def test_empty_facts_returns_empty_frame():
    fin = extract_annual_financials({"facts": {"us-gaap": {}}})
    assert isinstance(fin, pd.DataFrame)
    assert fin.empty
