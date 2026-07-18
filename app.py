"""SEC Filing Analyzer — Streamlit dashboard.

Run with:  streamlit run app.py
"""

from __future__ import annotations

import pandas as pd
import plotly.express as px
import streamlit as st

from sec_filing_analyzer.benchmark import benchmark_peers
from sec_filing_analyzer.edgar import EdgarClient, EdgarError
from sec_filing_analyzer.financials import extract_annual_financials
from sec_filing_analyzer.ratios import RATIO_META, compute_ratios
from sec_filing_analyzer.trends import red_flags

st.set_page_config(page_title="SEC Filing Analyzer", page_icon="📊", layout="wide")


@st.cache_resource
def get_client() -> EdgarClient:
    return EdgarClient()


@st.cache_data(ttl=60 * 60 * 12, show_spinner=False)
def load_company(ticker: str, years: int):
    client = get_client()
    facts = client.company_facts(ticker)
    fin = extract_annual_financials(facts, years=years)
    ratios = compute_ratios(fin)
    name = facts.get("entityName", client.company_name(ticker))
    return name, fin, ratios


st.title("📊 SEC Filing Analyzer")
st.caption("Automated financial statement analysis from SEC EDGAR filings")

with st.sidebar:
    ticker = st.text_input("Ticker", value="AAPL").strip().upper()
    years = st.slider("Fiscal years", 2, 10, 5)
    peers_raw = st.text_input("Peer tickers (comma-separated)", value="")
    peers = [p.strip().upper() for p in peers_raw.split(",") if p.strip()]
    run = st.button("Analyze", type="primary", use_container_width=True)

if not run:
    st.info("Enter a ticker in the sidebar and click **Analyze**.")
    st.stop()

try:
    with st.spinner(f"Fetching {ticker} filings from SEC EDGAR…"):
        name, fin, ratios = load_company(ticker, years)
except EdgarError as e:
    st.error(str(e))
    st.stop()

if ratios.empty:
    st.warning("No annual financial data found for this ticker.")
    st.stop()

st.header(f"{ticker} — {name}")

# ---- Red flags
flags = red_flags(fin, ratios)
if flags:
    st.subheader("🚩 Red flags")
    for f in flags:
        st.warning(f)
else:
    st.success("No red flags detected.")

# ---- Key financials
st.subheader("Key financials")
fin_display = (fin / 1e9).round(2)
fin_display.index = [f"FY{y}" for y in fin.index]
st.dataframe(fin_display.T.style.format("{:,.2f}", na_rep="—"), use_container_width=True)
st.caption("All values in $ billions except per-share figures.")

# ---- Ratios
st.subheader("Financial ratios")
pct_cols = [r for r, (_, is_pct) in RATIO_META.items() if is_pct and r in ratios.columns]
ratio_display = ratios.copy()
ratio_display[pct_cols] = ratio_display[pct_cols] * 100
ratio_display.index = [f"FY{y}" for y in ratios.index]
st.dataframe(ratio_display.T.style.format("{:,.2f}", na_rep="—"), use_container_width=True)
st.caption("Percentage ratios shown in %. Working capital and FCF in dollars.")

# ---- Trend charts
st.subheader("Ratio trends")
chartable = [c for c in ratios.columns if ratios[c].notna().sum() >= 2]
selected = st.multiselect(
    "Ratios to chart",
    chartable,
    default=[c for c in ("net_margin", "roe", "current_ratio", "debt_to_equity") if c in chartable],
)
if selected:
    long = (
        ratios[selected]
        .reset_index(names="fiscal_year")
        .melt(id_vars="fiscal_year", var_name="ratio", value_name="value")
    )
    fig = px.line(long, x="fiscal_year", y="value", color="ratio", markers=True)
    fig.update_layout(height=420, xaxis_title="Fiscal year", yaxis_title="")
    st.plotly_chart(fig, use_container_width=True)

# ---- Peer benchmark
if peers:
    st.subheader("Peer benchmark (latest fiscal year)")
    with st.spinner("Fetching peer filings…"):
        table, percentiles = benchmark_peers(ticker, peers, client=get_client(), years=years)
    if table.empty:
        st.warning("Could not build peer comparison.")
    else:
        bench = table.copy()
        pct_rows = [r for r in pct_cols if r in bench.index]
        bench.loc[pct_rows] = bench.loc[pct_rows] * 100
        st.dataframe(bench.style.format("{:,.2f}", na_rep="—"), use_container_width=True)
        if not percentiles.empty:
            pctl = percentiles.sort_values()
            fig = px.bar(
                pctl,
                orientation="h",
                labels={"value": f"{ticker} percentile vs peers (100 = best)", "index": ""},
            )
            fig.update_layout(height=500, showlegend=False)
            st.plotly_chart(fig, use_container_width=True)

st.divider()
st.caption("Data: SEC EDGAR XBRL company facts. Educational use only — not investment advice.")
