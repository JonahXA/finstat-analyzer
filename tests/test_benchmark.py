import copy

import pandas as pd

from sec_filing_analyzer.benchmark import benchmark_peers, latest_ratios


class FakeClient:
    """EdgarClient stand-in serving canned companyfacts documents."""

    def __init__(self, docs: dict[str, dict]):
        self.docs = {k.upper(): v for k, v in docs.items()}

    def company_facts(self, ticker: str) -> dict:
        return self.docs[ticker.upper()]


def _weaker(facts: dict) -> dict:
    """Clone with half the net income (worse margins/ROE)."""
    clone = copy.deepcopy(facts)
    for e in clone["facts"]["us-gaap"]["NetIncomeLoss"]["units"]["USD"]:
        e["val"] = e["val"] / 2
    return clone


def test_latest_ratios_picks_most_recent_year(sample_facts):
    s = latest_ratios(sample_facts)
    assert s["net_margin"] == 0.20  # FY2024


def test_benchmark_table_shape(sample_facts):
    client = FakeClient({"AAA": sample_facts, "BBB": _weaker(sample_facts)})
    table, pct = benchmark_peers("AAA", ["BBB"], client=client)
    assert list(table.columns) == ["AAA", "BBB"]
    assert "net_margin" in table.index


def test_percentile_orientation(sample_facts):
    # AAA has better net margin than both weaker peers -> 100th percentile
    client = FakeClient(
        {"AAA": sample_facts, "BBB": _weaker(sample_facts), "CCC": _weaker(sample_facts)}
    )
    _, pct = benchmark_peers("AAA", ["BBB", "CCC"], client=client)
    assert pct["net_margin"] == 100.0


def test_failed_peer_is_skipped(sample_facts):
    client = FakeClient({"AAA": sample_facts})  # peer missing -> KeyError inside
    table, _ = benchmark_peers("AAA", ["NOPE"], client=client)
    assert list(table.columns) == ["AAA"]


def test_target_missing_returns_empty(sample_facts):
    client = FakeClient({})
    table, pct = benchmark_peers("AAA", ["BBB"], client=client)
    assert table.empty
    assert isinstance(pct, pd.Series)
