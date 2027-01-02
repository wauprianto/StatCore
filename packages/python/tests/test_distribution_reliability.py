"""High-precision independently evaluated incomplete-gamma tails."""

import json
import math
from pathlib import Path

import pytest
from statcore_labs import analyze

ROOT = Path(__file__).resolve().parents[3]
CASES = json.loads((ROOT / "tests/fixtures/distribution-tails.json").read_text())["cases"]


@pytest.mark.parametrize("case", CASES, ids=lambda row: f"{row['df']}:{row['x']}")
@pytest.mark.parametrize("operation", ["cdf", "sf"])
def test_fractional_chi2_reference(case, operation):
    result = analyze(
        "distribution", family="chi2", operation=operation, df=case["df"], x=case["x"]
    )
    assert result["status"] == "ok", result
    value = result["estimate"]["value"]
    assert 0 <= value <= 1
    # No absolute tolerance for small tails: a bogus zero cannot pass.
    assert math.isclose(value, case[operation], rel_tol=1e-8, abs_tol=0)


@pytest.mark.parametrize("operation", ["cdf", "sf", "logsf"])
@pytest.mark.parametrize("df,x", [(1e-301, 0.1), (1e-30, math.nextafter(0, 1))])
def test_chi2_unresolved_subnormal_range(df, x, operation):
    result = analyze("distribution", family="chi2", operation=operation, df=df, x=x)
    assert result["status"] == "invalid"
    assert result["error"]["code"] == "INVALID_INPUT_OR_RANGE"


def test_chi2_boundary_and_underflow_warning():
    for operation, expected in [("cdf", 0), ("sf", 1)]:
        for x in [-1, 0]:
            result = analyze("distribution", family="chi2", operation=operation, df=1e-30, x=x)
            assert result["estimate"]["value"] == expected
    result = analyze("distribution", family="chi2", operation="sf", df=2, x=2000)
    assert result["estimate"]["value"] == 0
    assert "TAIL_ZERO_CHECK_SUPPORT_OR_PRECISION" in result["warnings"]
    result = analyze("distribution", family="chi2", operation="logsf", df=2, x=2000)
    assert result["error"]["code"] == "INVALID_INPUT_OR_RANGE"


def test_chi2_log_survival_preserves_small_nonzero_log_tail():
    # df=2 has an exponential survival probability exp(-x/2).
    for x in [1e-30, 1e-10, 0.1, 1.0, 100.0]:
        result = analyze("distribution", family="chi2", operation="logsf", df=2, x=x)
        assert result["status"] == "ok"
        assert math.isclose(result["estimate"]["value"], -x / 2, rel_tol=1e-12, abs_tol=0)
