"""SEC EDGAR API client.

Handles ticker→CIK resolution and XBRL companyfacts retrieval with polite
rate limiting (SEC fair-access: max 10 req/s) and an optional on-disk cache.
No API key is required, but SEC asks for a descriptive User-Agent.
"""

from __future__ import annotations

import json
import os
import time
from pathlib import Path

import requests

TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
FACTS_URL = "https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json"
DEFAULT_USER_AGENT = os.environ.get(
    "EDGAR_USER_AGENT", "sec-filing-analyzer contact@example.com"
)


class EdgarError(RuntimeError):
    """Raised when EDGAR data cannot be retrieved or a ticker is unknown."""


class EdgarClient:
    """Small client for the SEC EDGAR XBRL API.

    Parameters
    ----------
    user_agent:
        Identifying string sent to SEC per their fair-access policy.
        Set the ``EDGAR_USER_AGENT`` env var or pass explicitly.
    cache_dir:
        Directory for cached JSON responses. ``None`` disables disk caching.
    min_interval:
        Minimum seconds between requests (rate limiting).
    """

    def __init__(
        self,
        user_agent: str = DEFAULT_USER_AGENT,
        cache_dir: str | Path | None = ".edgar_cache",
        min_interval: float = 0.15,
    ) -> None:
        self.session = requests.Session()
        self.session.headers.update(
            {"User-Agent": user_agent, "Accept-Encoding": "gzip, deflate"}
        )
        self.cache_dir = Path(cache_dir) if cache_dir else None
        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)
        self.min_interval = min_interval
        self._last_request = 0.0
        self._ticker_map: dict[str, dict] | None = None

    # ------------------------------------------------------------------ http

    def _get_json(self, url: str, cache_key: str | None = None) -> dict:
        if cache_key and self.cache_dir:
            path = self.cache_dir / f"{cache_key}.json"
            if path.exists():
                return json.loads(path.read_text())

        # Rate limit
        elapsed = time.monotonic() - self._last_request
        if elapsed < self.min_interval:
            time.sleep(self.min_interval - elapsed)

        try:
            resp = self.session.get(url, timeout=30)
        except requests.RequestException as e:
            raise EdgarError(f"Network error reaching EDGAR: {e}") from e
        self._last_request = time.monotonic()
        if resp.status_code != 200:
            raise EdgarError(f"EDGAR request failed ({resp.status_code}): {url}")
        data = resp.json()

        if cache_key and self.cache_dir:
            (self.cache_dir / f"{cache_key}.json").write_text(json.dumps(data))
        return data

    # --------------------------------------------------------------- lookups

    def _load_ticker_map(self) -> dict[str, dict]:
        if self._ticker_map is None:
            raw = self._get_json(TICKERS_URL, cache_key="company_tickers")
            self._ticker_map = {
                entry["ticker"].upper(): entry for entry in raw.values()
            }
        return self._ticker_map

    def ticker_to_cik(self, ticker: str) -> int:
        """Resolve a ticker symbol to its SEC CIK number."""
        entry = self._load_ticker_map().get(ticker.upper())
        if entry is None:
            raise EdgarError(f"Unknown ticker: {ticker!r}")
        return int(entry["cik_str"])

    def company_name(self, ticker: str) -> str:
        entry = self._load_ticker_map().get(ticker.upper())
        return entry["title"] if entry else ticker.upper()

    def company_facts(self, ticker: str) -> dict:
        """Fetch the full XBRL companyfacts document for a ticker."""
        cik = self.ticker_to_cik(ticker)
        return self._get_json(
            FACTS_URL.format(cik=cik), cache_key=f"facts_CIK{cik:010d}"
        )
