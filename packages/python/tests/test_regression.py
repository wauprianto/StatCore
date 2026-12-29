import math

import numpy as np
import pytest
from scipy import optimize, special, stats
from statcore_labs.regression import linear, logistic

X = [[1, 0], [2, 1], [4, 0], [5, 2], [5, 1], [7, 3], [8, 1], [9, 0], [11, 4], [13, 4]]
Y_LINEAR = [1, 4, 3, 8, 6, 9, 10, 8, 13, 17]
Y_BINARY = [0, 1, 0, 1, 1, 0, 0, 1, 0, 1]


def test_ols_against_numpy_and_scipy():
    result = linear(X, Y_LINEAR)
    assert result["status"] == "ok"
    n = len(X)
    design = np.column_stack((np.ones(n), X))
    coef = np.linalg.lstsq(design, Y_LINEAR, rcond=None)[0]
    fitted = design @ coef
    residual = Y_LINEAR - fitted
    sse = float(residual @ residual)
    centered = Y_LINEAR - np.mean(Y_LINEAR)
    sst = float(centered @ centered)
    cov = np.linalg.inv(design.T @ design) * sse / (n - 3)
    se = np.sqrt(np.diag(cov))
    ref_f = (sst - sse) / 2 / (sse / (n - 3))
    assert result["statistic"] == pytest.approx(ref_f)
    assert result["pValue"] == pytest.approx(stats.f.sf(ref_f, 2, n - 3))
    assert result["estimate"]["value"] == pytest.approx(1 - sse / sst)
    details = result["details"]
    assert details["fitted"] == pytest.approx(fitted)
    assert details["residuals"] == pytest.approx(residual)
    assert sum(details["leverage"]) == pytest.approx(3)
    assert sum(details["residuals"]) == pytest.approx(0, abs=1e-12)
    assert min(details["varianceInflationFactors"]) >= 1 - 1e-12
    expected_cook = residual**2 / (3 * sse / (n - 3)) * np.array(details["leverage"])
    expected_cook /= (1 - np.array(details["leverage"])) ** 2
    assert details["cooksDistance"] == pytest.approx(expected_cook)
    for i, row in enumerate(details["coefficients"]):
        assert row["estimate"] == pytest.approx(coef[i])
        assert row["se"] == pytest.approx(se[i])
        assert row["pValue"] == pytest.approx(2 * stats.t.sf(abs(coef[i] / se[i]), n - 3))
        assert row["ciLow"] == pytest.approx(coef[i] - se[i] * stats.t.isf(0.025, n - 3))


def test_logistic_against_independent_score_equation():
    result = logistic(X, Y_BINARY)
    assert result["status"] == "ok"
    n = len(X)
    design = np.column_stack((np.ones(n), X))
    y = np.array(Y_BINARY)

    def score(b):
        return design.T @ (special.expit(design @ b) - y)

    def jac(b):
        p = special.expit(design @ b)
        return (design.T * (p * (1 - p))) @ design

    ref = optimize.root(score, [0, 0, 0], jac=jac, tol=1e-11)
    assert ref.success
    coef = ref.x
    pred = special.expit(design @ coef)
    ll = float(np.sum(y * np.log(pred) + (1 - y) * np.log1p(-pred)))
    rate = np.mean(y)
    nullll = n * (rate * math.log(rate) + (1 - rate) * math.log1p(-rate))
    se = np.sqrt(np.diag(np.linalg.inv(jac(coef))))
    assert result["statistic"] == pytest.approx(2 * (ll - nullll))
    assert result["pValue"] == pytest.approx(stats.chi2.sf(2 * (ll - nullll), 2))
    assert result["details"]["converged"] is True
    assert result["details"]["fitted"] == pytest.approx(pred)
    assert result["details"]["logLikelihood"] == pytest.approx(ll)
    assert sum(result["details"]["leverage"]) == pytest.approx(3)
    assert result["details"]["brierScore"] == pytest.approx(np.mean((y - pred) ** 2))
    assert result["details"]["deviance"] == pytest.approx(
        sum(v**2 for v in result["details"]["devianceResiduals"])
    )
    for i, row in enumerate(result["details"]["coefficients"]):
        assert row["estimate"] == pytest.approx(coef[i])
        assert row["se"] == pytest.approx(se[i])
        assert row["pValue"] == pytest.approx(2 * stats.norm.sf(abs(coef[i] / se[i])))


def test_regression_high_leverage_reports_unavailable_diagnostics():
    x = [[0, 0], [1, 0], [2, 0], [3, 0], [4, 1]]
    result = linear(x, [0, 1, 4, 3, 8])
    assert result["status"] == "ok"
    assert result["details"]["leverage"][-1] == pytest.approx(1)
    assert result["details"]["standardizedResiduals"][-1] is None
    assert result["details"]["cooksDistance"][-1] is None
    assert "HIGH_LEVERAGE_DIAGNOSTIC_UNDEFINED" in result["warnings"]


@pytest.mark.parametrize(
    "call,code",
    [
        (lambda: linear([], []), "INVALID_SHAPE"),
        (lambda: linear([[1], [2, 3], [3]], [1, 2, 3]), "INVALID_SHAPE"),
        (lambda: linear([[1], [2], [3]], [[1], [2], [3]]), "INVALID_SHAPE"),
        (lambda: linear([[1], [2], [3]], [1, 2]), "LENGTH_MISMATCH"),
        (lambda: linear([[1], [2]], [1, 2]), "INSUFFICIENT_SAMPLE"),
        (lambda: linear([[1], [None], [3]], [1, 2, 3]), "NONFINITE_VALUE"),
        (lambda: linear([[1], [2], [True]], [1, 2, 3]), "NONFINITE_VALUE"),
        (lambda: linear([[1e120], [2], [3]], [1, 2, 3]), "INVALID_INPUT_OR_RANGE"),
        (lambda: linear([[3], [3], [3]], [1, 2, 3]), "DEGENERATE_VARIANCE"),
        (lambda: linear([[1e15], [1e15 + 1], [1e15 + 2]], [1, 2, 3]), "NEAR_CONSTANT"),
        (lambda: linear([[1], [2], [3]], [1, 1, 1]), "DEGENERATE_VARIANCE"),
        (lambda: linear([[1], [2], [3]], [1e15, 1e15 + 1, 1e15 + 2]), "NEAR_CONSTANT"),
        (lambda: linear([[1], [2], [3]], [2, 4, 6]), "DEGENERATE_VARIANCE"),
        (lambda: linear([[1, 2], [2, 4], [3, 6], [4, 8]], [1, 2, 5, 2]), "DEGENERATE_VARIANCE"),
        (lambda: linear([[1] * 21] * 50, [1] * 50), "RESOURCE_LIMIT"),
        (lambda: logistic([[1], [2], [3]], [1, 1, 1]), "DEGENERATE_VARIANCE"),
        (lambda: logistic([[1], [2], [3]], [0, 1, 2]), "INVALID_PARAMETERS"),
        (lambda: logistic([[i] for i in range(8)], [0] * 4 + [1] * 4), "DEGENERATE_VARIANCE"),
    ],
)
def test_regression_rejects_undefined_and_unsafe_inputs(call, code):
    result = call()
    assert result["status"] == "invalid"
    assert result["error"]["code"] == code
