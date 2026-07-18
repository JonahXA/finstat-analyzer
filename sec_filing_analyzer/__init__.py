"""SEC Filing Analyzer — automated financial statement analysis from SEC EDGAR."""

__version__ = "1.0.0"

from .edgar import EdgarClient
from .financials import extract_annual_financials
from .ratios import compute_ratios
from .trends import yoy_changes, red_flags
from .benchmark import benchmark_peers

__all__ = [
    "EdgarClient",
    "extract_annual_financials",
    "compute_ratios",
    "yoy_changes",
    "red_flags",
    "benchmark_peers",
]
