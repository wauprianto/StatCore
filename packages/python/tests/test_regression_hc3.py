"""HC3 sandwich inference checked against independently formed normal equations."""

import numpy as np
import pytest
from scipy import stats
from statcore_labs.regression import linear, linear_hc3

X = [[1, 0], [2, 1], [4, 0], [5, 2], [5, 1], [7, 3], [8, 1], [9, 0], [11, 4], [13, 4]]
Y = [1, 4, 3, 8, 6, 9, 10, 8, 13, 17]


def test_hc3_against_direct_sandwich():
    x = np.column_stack((np.ones(len(X)), X))
    df = len(x) - x.shape[1]
    bread = np.linalg.inv(x.T @ x)
    beta = bread @ x.T @ Y
    resid = np.asarray(Y) - x @ beta
    hat = np.einsum("ij,jk,ik->i", x, bread, x)
    covariance = bread @ (x.T * (resid / (1 - hat)) ** 2) @ x @ bread
    se = np.sqrt(np.diag(covariance))
    f = beta[1:] @ np.linalg.solve(covariance[1:, 1:], beta[1:]) / 2
    result = linear_hc3(X, Y)
    assert result["status"] == "ok"
    assert result["statistic"] == pytest.approx(f)
    assert result["pValue"] == pytest.approx(stats.f.sf(f, 2, df))
    assert result["df"] == df
    assert result["options"]["standardErrors"] == "HC3"
    assert "HC3_NOT_CLUSTER_ROBUST" in result["warnings"]
    assert "HC3_SMALL_SAMPLE_APPROXIMATION" in result["warnings"]
    assert result["statistic"] != pytest.approx(linear(X, Y)["statistic"])
    for j, row in enumerate(result["details"]["coefficients"]):
        assert row["estimate"] == pytest.approx(beta[j])
        assert row["se"] == pytest.approx(se[j])
        assert row["pValue"] == pytest.approx(2 * stats.t.sf(abs(beta[j] / se[j]), df))
        assert row["ciLow"] == pytest.approx(beta[j] - stats.t.isf(0.025, df) * se[j])
    old = linear(X, Y)
    for key in ("fitted", "residuals", "leverage", "cooksDistance", "adjustedR2"):
        assert result["details"][key] == pytest.approx(old["details"][key])


def test_hc3_units_and_alpha():
    transformed = [[a * 100 + 10, b * 0.1 - 20] for a, b in X]
    original = linear_hc3(X, Y)
    scaled = linear_hc3(transformed, Y, alpha=0.10)
    assert scaled["status"] == "ok"
    assert scaled["statistic"] == pytest.approx(original["statistic"])
    assert scaled["pValue"] == pytest.approx(original["pValue"])
    rows = scaled["details"]["coefficients"]
    originals = original["details"]["coefficients"]
    for j, multiplier in [(1, 100), (2, 0.1)]:
        assert rows[j]["se"] == pytest.approx(originals[j]["se"] / multiplier)
        assert rows[j]["estimate"] == pytest.approx(originals[j]["estimate"] / multiplier)
    assert (
        rows[1]["ciHigh"] - rows[1]["ciLow"]
        < (originals[1]["ciHigh"] - originals[1]["ciLow"]) / 100
    )


@pytest.mark.parametrize(
    "x,y,code",
    [
        ([[0, 0], [1, 0], [2, 0], [3, 0], [4, 1]], [0, 1, 4, 3, 8], "DEGENERATE_VARIANCE"),
        ([[0], [0], [1], [2], [3], [4]], [-1, 1, 1, 2, 3, 4], "DEGENERATE_VARIANCE"),
        ([[0], [1], [2], [3]], [0, 1, 2, 3], "DEGENERATE_VARIANCE"),
        ([[1, 2], [2, 4], [3, 6], [4, 8], [5, 10]], [1, 4, 7, 1, 2], "DEGENERATE_VARIANCE"),
        ([[0]], [1], "INSUFFICIENT_SAMPLE"),
    ],
)
def test_hc3_invalid(x, y, code):
    result = linear_hc3(x, y)
    assert result["status"] == "invalid"
    assert result["error"]["code"] == code
    assert result["pValue"] is None
