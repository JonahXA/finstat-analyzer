"""Plain-text report rendering for the CLI."""

from __future__ import annotations

import pandas as pd

from .ratios import RATIO_META

LABELS = {"roa": "ROA", "roe": "ROE", "fcf": "FCF", "fcf_margin": "FCF margin",
          "ocf_to_liabilities": "OCF to liabilities"}


def _label(ratio: str) -> str:
    return LABELS.get(ratio, ratio.replace("_", " ").capitalize())


def _fmt(ratio: str, v) -> str:
    if pd.isna(v):
        return "   —  "
    _, is_pct = RATIO_META.get(ratio, ("", False))
    if is_pct:
        return f"{v:7.1%}"
    if abs(v) >= 1e6:  # dollar amounts (working capital, FCF)
        return f"{v/1e9:6.1f}B"
    return f"{v:7.2f}"


def render_report(
    ticker: str,
    name: str,
    fin: pd.DataFrame,
    ratios: pd.DataFrame,
    flags: list[str],
    peer_table: pd.DataFrame | None = None,
    percentiles: pd.Series | None = None,
) -> str:
    lines: list[str] = []
    title = f"SEC Filing Analyzer — {ticker.upper()} ({name})"
    lines += [title, "=" * len(title), ""]

    if ratios.empty:
        lines.append("No annual financial data found.")
        return "\n".join(lines)

    years = [f"FY{y}" for y in ratios.index]
    header_pad = 26

    # Key financials
    lines.append("Key financials ($B)")
    for metric, label in [
        ("revenue", "Revenue"), ("gross_profit", "Gross profit"),
        ("operating_income", "Operating income"), ("net_income", "Net income"),
        ("total_assets", "Total assets"), ("equity", "Stockholders' equity"),
        ("operating_cash_flow", "Operating cash flow"),
    ]:
        if metric in fin.columns and fin[metric].notna().any():
            vals = "".join(
                f"{fin.at[y, metric]/1e9:9.1f}" if pd.notna(fin.at[y, metric]) else "      —  "
                for y in ratios.index
            )
            lines.append(f"  {label:<{header_pad}}{vals}")
    lines.append("")

    # Ratios grouped by category
    by_cat: dict[str, list[str]] = {}
    for ratio, (cat, _) in RATIO_META.items():
        by_cat.setdefault(cat, []).append(ratio)

    year_header = "".join(f"{y:>9}" for y in years)
    for cat, ratio_names in by_cat.items():
        lines.append(f"{cat:<{header_pad + 2}}{year_header}")
        for r in ratio_names:
            if r not in ratios.columns or ratios[r].isna().all():
                continue
            vals = "".join(f"{_fmt(r, ratios.at[y, r]):>9}" for y in ratios.index)
            lines.append(f"  {_label(r):<{header_pad}}{vals}")
        lines.append("")

    # Red flags
    lines.append("Red flags")
    if flags:
        lines += [f"  ⚠ {f}" for f in flags]
    else:
        lines.append("  none detected")
    lines.append("")

    # Peer benchmark
    if peer_table is not None and not peer_table.empty and len(peer_table.columns) > 1:
        lines.append("Peer benchmark (latest fiscal year)")
        cols = "".join(f"{c:>9}" for c in peer_table.columns)
        pct_col = f"{'%ile':>7}" if percentiles is not None and not percentiles.empty else ""
        lines.append(f"  {'Ratio':<{header_pad}}{cols}{pct_col}")
        for r in peer_table.index:
            if peer_table.loc[r].isna().all():
                continue
            vals = "".join(f"{_fmt(r, peer_table.at[r, c]):>9}" for c in peer_table.columns)
            pct = ""
            if percentiles is not None and r in percentiles.index:
                pct = f"{percentiles[r]:6.0f} "
            lines.append(f"  {_label(r):<{header_pad}}{vals}{pct}")
        lines.append("")

    lines.append("Data: SEC EDGAR XBRL company facts. Educational use only — not investment advice.")
    return "\n".join(lines)
