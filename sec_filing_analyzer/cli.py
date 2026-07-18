"""Command-line interface.

Usage:
    python -m sec_filing_analyzer analyze AAPL --years 5 --peers MSFT GOOGL
    python -m sec_filing_analyzer analyze AAPL --export out/
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .benchmark import benchmark_peers
from .edgar import EdgarClient, EdgarError
from .financials import extract_annual_financials
from .ratios import compute_ratios
from .report import render_report
from .trends import red_flags, yoy_changes


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="sec_filing_analyzer",
        description="Financial statement analysis from SEC EDGAR filings.",
    )
    sub = p.add_subparsers(dest="command", required=True)

    a = sub.add_parser("analyze", help="Analyze a company by ticker")
    a.add_argument("ticker", help="Ticker symbol, e.g. AAPL")
    a.add_argument("--years", type=int, default=5, help="Fiscal years to include (default 5)")
    a.add_argument("--peers", nargs="*", default=[], help="Peer tickers for benchmarking")
    a.add_argument("--export", metavar="DIR", help="Export financials/ratios CSVs to DIR")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    client = EdgarClient()

    try:
        facts = client.company_facts(args.ticker)
    except EdgarError as e:
        print(f"error: {e}", file=sys.stderr)
        return 1

    fin = extract_annual_financials(facts, years=args.years)
    ratios = compute_ratios(fin)
    flags = red_flags(fin, ratios)

    peer_table, percentiles = (None, None)
    if args.peers:
        peer_table, percentiles = benchmark_peers(
            args.ticker, args.peers, client=client, years=args.years
        )

    name = facts.get("entityName", client.company_name(args.ticker))
    print(render_report(args.ticker, name, fin, ratios, flags, peer_table, percentiles))

    if args.export:
        out = Path(args.export)
        out.mkdir(parents=True, exist_ok=True)
        t = args.ticker.upper()
        fin.to_csv(out / f"{t}_financials.csv")
        ratios.to_csv(out / f"{t}_ratios.csv")
        yoy_changes(ratios).to_csv(out / f"{t}_yoy.csv")
        if peer_table is not None and not peer_table.empty:
            peer_table.to_csv(out / f"{t}_peer_benchmark.csv")
        print(f"\nExported CSVs to {out.resolve()}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
