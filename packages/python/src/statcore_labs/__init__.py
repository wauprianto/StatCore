"""StatCore Python public API."""

from . import (
    distributions,
    group_comparison,
    hypothesis,
    intervals,
    power,
    regression,
    resampling,
)
from .core import VERSION as __version__
from .core import Result, analyze
from .descriptive import describe

__all__ = [
    "Result",
    "analyze",
    "describe",
    "distributions",
    "hypothesis",
    "group_comparison",
    "regression",
    "resampling",
    "intervals",
    "power",
    "__version__",
]
