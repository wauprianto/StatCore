"""StatCore Python public API."""

from . import distributions, hypothesis, intervals, power
from .core import VERSION as __version__
from .core import Result, analyze
from .descriptive import describe

__all__ = [
    "Result",
    "analyze",
    "describe",
    "distributions",
    "hypothesis",
    "intervals",
    "power",
    "__version__",
]
