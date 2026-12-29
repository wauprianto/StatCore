"""Replay the common wire format or adapt local data with an explicit function."""

from collections.abc import Callable
from typing import TypeVar

from .core import Result, analyze, envelope

T = TypeVar("T")


def run_request(request: object) -> Result:
    """Run a decoded {method, params} object without resolving code from its contents."""
    if isinstance(request, dict) and request.keys() == {"method", "params"}:
        method, params = request["method"], request["params"]
        if (
            isinstance(method, str)
            and isinstance(params, dict)
            and "method" not in params
            and all(isinstance(key, str) for key in params)
        ):
            return analyze(method, **params)
    return envelope("unknown", "INVALID_INPUT_OR_RANGE")


def create_adapter(prepare: Callable[[T], dict]) -> Callable[[T], Result]:
    """Wrap a trusted local input converter. Its own exceptions propagate to the caller."""
    if not callable(prepare):
        raise TypeError("Expected a local callable")

    def run(data: T) -> Result:
        return run_request(prepare(data))

    return run
