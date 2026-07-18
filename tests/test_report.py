from sec_filing_analyzer.financials import extract_annual_financials
from sec_filing_analyzer.ratios import compute_ratios
from sec_filing_analyzer.report import render_report
from sec_filing_analyzer.trends import red_flags


def test_report_renders(sample_facts):
    fin = extract_annual_financials(sample_facts)
    ratios = compute_ratios(fin)
    text = render_report("AAA", "Synthetic Corp", fin, ratios, red_flags(fin, ratios))
    assert "Synthetic Corp" in text
    assert "FY2024" in text
    assert "Net margin" in text
    assert "none detected" in text


def test_report_shows_flags(sample_facts):
    for e in sample_facts["facts"]["us-gaap"]["LiabilitiesCurrent"]["units"]["USD"]:
        e["val"] = 100e9
    fin = extract_annual_financials(sample_facts)
    ratios = compute_ratios(fin)
    text = render_report("AAA", "Synthetic Corp", fin, ratios, red_flags(fin, ratios))
    assert "Current ratio below 1.0" in text


def test_report_empty_data():
    import pandas as pd

    text = render_report("AAA", "Empty Corp", pd.DataFrame(), pd.DataFrame(), [])
    assert "No annual financial data" in text
