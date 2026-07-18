# SEC Filing Analyzer

**Automated financial statement analysis from SEC EDGAR filings.**

SEC Filing Analyzer pulls XBRL company facts directly from the SEC EDGAR API for any U.S. public company, extracts annual (10-K) financials, computes a full suite of liquidity, leverage, profitability, and efficiency ratios, flags year-over-year trends and red flags, and benchmarks a company against its peers — all from a ticker symbol.

![Python](https://img.shields.io/badge/python-3.10+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Tests](https://github.com/JonahXA/sec-filing-analyzer/actions/workflows/tests.yml/badge.svg)

## Features

- **SEC EDGAR integration** — ticker-to-CIK resolution and XBRL `companyfacts` retrieval with polite rate limiting and an on-disk cache (no API key required)
- **Robust statement extraction** — maps prioritized US-GAAP tag fallbacks (e.g., `RevenueFromContractWithCustomerExcludingAssessedTax` → `Revenues` → `SalesRevenueNet`) to normalized annual line items
- **15+ financial ratios** — current/quick/cash ratio, debt-to-equity, debt-to-assets, interest coverage, gross/operating/net margin, ROA, ROE, asset turnover, inventory turnover, free cash flow & FCF margin
- **Trend analysis & red flags** — year-over-year deltas plus rule-based flags (deteriorating margins, sub-1 current ratio, negative FCF, rising leverage)
- **Peer benchmarking** — side-by-side latest-year ratio comparison with percentile ranks across any peer set
- **Two interfaces** — a CLI (`python -m sec_filing_analyzer analyze AAPL --peers MSFT GOOGL`) and an interactive Streamlit dashboard

## Quick start

```bash
git clone https://github.com/JonahXA/sec-filing-analyzer.git
cd sec-filing-analyzer
pip install -r requirements.txt
```

Set your identity for SEC's fair-access policy (any contact string works):

```bash
export EDGAR_USER_AGENT="Your Name your-email@example.com"
```

### CLI

```bash
# Full analysis: financials, ratios, trends, red flags
python -m sec_filing_analyzer analyze AAPL --years 5

# Benchmark against peers
python -m sec_filing_analyzer analyze AAPL --years 5 --peers MSFT GOOGL

# Export to CSV/JSON
python -m sec_filing_analyzer analyze AAPL --export out/
```

### Dashboard

```bash
streamlit run app.py
```

Enter a ticker and optional peers to get interactive tables, ratio trend charts, and a red-flag panel.

## Example output

```
SEC Filing Analyzer — AAPL (Apple Inc.)
====================================

Profitability            FY2021   FY2022   FY2023   FY2024   FY2025
  Gross margin            41.8%    43.3%    44.1%    46.2%    46.5%
  Operating margin        29.8%    30.3%    29.8%    31.5%    31.8%
  Net margin              25.9%    25.3%    25.3%    23.9%    24.3%
  ROE                    147.4%   175.5%   171.9%   157.4%   151.3%
...
Red flags
  ⚠ Current ratio below 1.0 in FY2025 (0.87)
```

## Architecture

```
sec_filing_analyzer/
├── edgar.py        # EDGAR API client (ticker→CIK, companyfacts, caching, rate limiting)
├── financials.py   # XBRL tag mapping → normalized annual financials DataFrame
├── ratios.py       # Ratio computation suite
├── trends.py       # YoY analysis + rule-based red flags
├── benchmark.py    # Peer comparison and percentile ranking
├── report.py       # Text report rendering
└── cli.py          # argparse CLI (python -m sec_filing_analyzer)
app.py              # Streamlit dashboard
tests/              # pytest suite (offline, mocked EDGAR fixtures)
```

## Data notes & limitations

- Data comes from company XBRL filings via SEC EDGAR; tag usage varies by company and era, so some line items may be missing for some issuers (extraction uses prioritized fallbacks to minimize gaps).
- Annual figures are taken from 10-K/20-F filings (fiscal-year duration facts); amendments supersede originals by filing date.
- This tool is for educational and research purposes only and is **not investment advice**.

## Testing

```bash
pytest
```

The test suite runs fully offline against fixture data — no network required.

## License

MIT
