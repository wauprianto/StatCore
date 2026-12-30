"""Diagnostic regression and independent analytic/reference comparisons."""

import math

import numpy as np
import pytest
from scipy import stats
from statcore_labs import diagnostics as d


@pytest.mark.parametrize(
    "sample",
    [
        [i * i % 17 + i / 8 for i in range(24)],
        np.random.default_rng(3).normal(size=100).tolist(),
        np.random.default_rng(9).lognormal(size=80).tolist(),
    ],
)
def test_normality_against_scipy(sample):
    result = d.normality(sample)
    ref = stats.normaltest(sample)
    assert result["status"] == "ok"
    assert result["statistic"] == pytest.approx(ref.statistic, rel=1e-10)
    assert result["pValue"] == pytest.approx(ref.pvalue, rel=1e-10)
    assert result["df"] == 2


def test_normality_exact_symmetry_is_continuous():
    # Skewness transformation is exactly zero, including SciPy versions whose
    # skewtest has a discontinuity when the computed sample skew equals zero.
    result = d.normality(list(range(-10, 11)))
    assert result["details"]["skewZ"] == pytest.approx(0, abs=1e-14)
    assert result["statistic"] == pytest.approx(result["details"]["kurtosisZ"] ** 2)


@pytest.mark.parametrize(
    "groups",
    [
        [[1, 2, 3, 4, 5], [1, 4, 8, 10, 15], [4, 6, 7, 8, 13]],
        [[1, 1, 1], [1, 2, 5, 8]],
        [[2, 3, 4, 8], [2, 3, 4, 8]],
    ],
)
def test_levene_reference(groups):
    result = d.levene(groups)
    ref = stats.levene(*groups, center="median")
    assert result["statistic"] == pytest.approx(ref.statistic, abs=1e-12)
    assert result["pValue"] == pytest.approx(ref.pvalue, abs=1e-12)


def test_outliers_original_order_and_zero_iqr():
    a = [99, 4, 1, 2, 3]
    result = d.outliers(a)
    assert result["details"]["outliers"] == [{"index": 0, "value": 99.0}]
    assert result["pValue"] is None
    assert d.outliers([1, 1, 1, 1, 3])["details"]["count"] == 1
    assert "ZERO_IQR" in d.outliers([1, 1, 1, 1, 3])["warnings"]


def test_vif_reference_and_scale_invariance():
    x = np.array([[1, 3], [2, 5], [3, 6], [4, 4], [5, 5], [6, 4]])
    expected = 1 / (1 - np.corrcoef(x.T)[0, 1] ** 2)
    for data in [x, x * np.array([1e30, 1e-30])]:
        result = d.vif(data)
        assert result["status"] == "ok"
        for predictor in result["details"]["predictors"]:
            assert predictor["vif"] == pytest.approx(expected)
            assert predictor["tolerance"] == pytest.approx(1 / expected)
        assert result["pValue"] is None


@pytest.mark.parametrize(
    "fn,args,code",
    [
        (d.normality, ([1] * 20,), "DEGENERATE_VARIANCE"),
        (d.normality, (list(range(19)),), "INSUFFICIENT_SAMPLE"),
        (d.levene, ([[1] * 4, [2] * 4],), "DEGENERATE_VARIANCE"),
        (d.outliers, ([1, 2, 3, math.inf],), "NONFINITE_VALUE"),
        (d.outliers, ([1, 2, 3, 1e101],), "INVALID_INPUT_OR_RANGE"),
        (d.outliers, ([True, 2, 3, 4],), "NONFINITE_VALUE"),
        (d.vif, ([[1, 2], [2, 4], [3, 6], [4, 8]],), "DEGENERATE_VARIANCE"),
    ],
)
def test_invalid_diagnostics(fn, args, code):
    result = fn(*args)
    assert result["status"] == "invalid"
    assert result["error"]["code"] == code


@pytest.mark.parametrize(
    "fn,args,code",
    [
        (d.normality, ("not a sample",), "INVALID_SHAPE"),
        (d.outliers, (np.ones((4, 1)),), "INVALID_SHAPE"),
        (d.outliers, ([[1], [2], [3], [4]],), "INVALID_SHAPE"),
        (d.outliers, ([0] * 50001,), "RESOURCE_LIMIT"),
        (d.levene, ([[1, 2, 3]],), "INVALID_SHAPE"),
        (d.levene, ([[1, 2, 3]] * 31,), "RESOURCE_LIMIT"),
        (d.levene, ([list(range(25001)), list(range(25001))],), "RESOURCE_LIMIT"),
        (d.vif, ("bad",), "INVALID_SHAPE"),
        (d.vif, (np.ones(4),), "INVALID_SHAPE"),
        (d.vif, ([],), "INVALID_SHAPE"),
        (d.vif, ([[1, 2]] * 5001,), "RESOURCE_LIMIT"),
        (d.vif, ([1, 2, 3, 4],), "INVALID_SHAPE"),
        (d.vif, ([[1] * 21] * 24,), "RESOURCE_LIMIT"),
        (d.vif, ([[1, 2], [2], [3, 4], [4, 5]],), "INVALID_SHAPE"),
        (d.vif, ([[1, 2], [2, 3], [3, 5]],), "INSUFFICIENT_SAMPLE"),
    ],
)
def test_diagnostic_shape_and_resource_limits(fn, args, code):
    assert fn(*args)["error"]["code"] == code


def test_vif_heuristic_flag_and_near_collinearity():
    rows = [[i, i + (0.001 if i % 2 else 0)] for i in range(1, 11)]
    result = d.vif(rows)
    assert result["status"] == "ok"
    assert result["details"]["maxVif"] > 10
    assert "VIF_HIGH" in result["warnings"]
