"""StatCore Python public API."""

from . import (
    advanced,
    diagnostics,
    distributions,
    exact,
    glm,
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
from .requests import create_adapter, run_request

__all__ = [
    "Result",
    "create_adapter",
    "run_request",
    "analyze",
    "describe",
    "advanced",
    "diagnostics",
    "distributions",
    "hypothesis",
    "exact",
    "glm",
    "group_comparison",
    "regression",
    "resampling",
    "intervals",
    "power",
    "__version__",
]
