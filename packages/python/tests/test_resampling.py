"""Independent analytic/SciPy references and resampling error paths."""

import math

import numpy as np
import pytest
from scipy import stats
from statcore_labs.resampling import (
    MAX_DRAWS,
    _quantile,
    adjust_pvalues,
    beta_binomial,
    bootstrap_mean,
    permutation_mean,
)


def test_bootstrap_is_reproducible_and_matches_independent_scipy():
    a = [1, 2, 3, 4, 5]
    result = bootstrap_mean(a, repetitions=10000, seed=231)
    assert result.to_json() == bootstrap_mean(a, repetitions=10000, seed=231).to_json()
    assert result["estimate"]["value"] == np.mean(a)
    oracle = stats.bootstrap(
        (np.array(a),),
        np.mean,
        n_resamples=10000,
        method="percentile",
        rng=np.random.default_rng(935),
    )
    ci = result["confidenceInterval"]
    assert ci["low"] == pytest.approx(oracle.confidence_interval.low, abs=0.2)
    assert ci["high"] == pytest.approx(oracle.confidence_interval.high, abs=0.2)
    assert result["details"]["bootstrapSE"] == pytest.approx(oracle.standard_error, abs=0.025)
    assert "MONTE_CARLO_INTERVAL" in result["warnings"]
    assert _quantile([1, 2, 3], 1.0) == 3


def test_bootstrap_constant_and_array():
    result = bootstrap_mean(np.array([9.0, 9.0, 9.0]), repetitions=100, seed=1)
    assert result["details"]["bootstrapSE"] == 0
    assert result["confidenceInterval"]["low"] == result["confidenceInterval"]["high"] == 9
    assert "DEGENERATE_BOOTSTRAP" in result["warnings"]


@pytest.mark.parametrize("alternative", ["two-sided", "greater", "less"])
def test_permutation_agrees_with_exact_reference(alternative):
    a, b = [1, 2, 3, 4], [5, 6, 7, 8]
    result = permutation_mean(a, b, repetitions=10000, seed=621, alternative=alternative)
    oracle = stats.permutation_test(
        (a, b),
        lambda x, y: float(np.mean(x) - np.mean(y)),
        alternative=alternative,
        n_resamples=np.inf,
    )
    assert result["pValue"] == pytest.approx(oracle.pvalue, abs=0.01)
    assert result["pValue"] >= 1 / 10001
    assert result["statistic"] == -4
    assert result["details"]["resolution"] == 1 / 10001


@pytest.mark.parametrize(
    "k,n,a,b,alpha",
    [
        (3, 10, 1, 1, 0.05),
        (0, 0, 1, 1, 0.10),
        (0, 125, 0.5, 0.5, 0.05),
        (1000, 1000, 0.1, 2, 0.01),
        (5, 15, 2.5, 0.7, 0.05),
        (50000, 100000, 10000, 10000, 0.025),
        (0, 100000, 0.1, 1, 0.05),
    ],
)
def test_beta_binomial_reference(k, n, a, b, alpha):
    result = beta_binomial(k, n, prior_a=a, prior_b=b, alpha=alpha)
    posterior = stats.beta(a + k, b + n - k)
    assert result["estimate"]["value"] == pytest.approx(posterior.mean(), rel=1e-12)
    assert result["details"]["posteriorVariance"] == pytest.approx(posterior.var(), rel=1e-9)
    ci = result["confidenceInterval"]
    assert ci["low"] == pytest.approx(posterior.ppf(alpha / 2), rel=1e-12, abs=1e-14)
    assert ci["high"] == pytest.approx(posterior.isf(alpha / 2), rel=1e-12, abs=1e-14)
    assert result["pValue"] is None
    assert result["decision"] == "not_applicable"
    assert ("PRIOR_ONLY" in result["warnings"]) is (n == 0)


@pytest.mark.parametrize(
    "correction,expected",
    [
        ("holm", [0.4, 0.004, 0.03, 0.06]),
        ("bonferroni", [1, 0.004, 0.04, 0.12]),
        ("bh", [0.4, 0.004, 0.02, 0.04]),
        ("fdr_bh", [0.4, 0.004, 0.02, 0.04]),
        ("benjamini-hochberg", [0.4, 0.004, 0.02, 0.04]),
    ],
)
def test_multiplicity_known_values_and_order(correction, expected):
    result = adjust_pvalues([0.4, 0.001, 0.01, 0.03], correction=correction)
    assert result["details"]["adjustedPValues"] == pytest.approx(expected)
    assert result["details"]["rejected"] == [v <= 0.05 for v in expected]
    assert result["estimate"]["value"] == sum(v <= 0.05 for v in expected)
    assert result["pValue"] is None


def test_ties_and_boundary_p_values():
    for m in ("holm", "bh", "bonferroni"):
        p = adjust_pvalues([1, 0, 0.01, 0.01], correction=m)["details"]["adjustedPValues"]
        assert p[0] == 1 and p[1] == 0 and p[2] == p[3]


@pytest.mark.parametrize(
    "function,kwargs,code",
    [
        (bootstrap_mean, {"values": []}, "INSUFFICIENT_SAMPLE"),
        (bootstrap_mean, {"values": 3}, "INVALID_SHAPE"),
        (bootstrap_mean, {"values": [[1], [2]]}, "INVALID_SHAPE"),
        (bootstrap_mean, {"values": np.array([[1], [2]])}, "INVALID_SHAPE"),
        (bootstrap_mean, {"values": [1, None]}, "NONFINITE_VALUE"),
        (bootstrap_mean, {"values": [1, math.inf]}, "NONFINITE_VALUE"),
        (bootstrap_mean, {"values": [1, True]}, "NONFINITE_VALUE"),
        (bootstrap_mean, {"values": [1, 1e170]}, "INVALID_INPUT_OR_RANGE"),
        (bootstrap_mean, {"values": [1] * (100001)}, "RESOURCE_LIMIT"),
        (bootstrap_mean, {"values": [1, 2], "seed": 0}, "INVALID_PARAMETERS"),
        (bootstrap_mean, {"values": [1, 2], "seed": 1.5}, "INVALID_PARAMETERS"),
        (bootstrap_mean, {"values": [1, 2], "repetitions": 99}, "INVALID_PARAMETERS"),
        (bootstrap_mean, {"values": [1, 2], "repetitions": 20001}, "INVALID_PARAMETERS"),
        (
            bootstrap_mean,
            {"values": [1] * (MAX_DRAWS // 20000 + 1), "repetitions": 20000},
            "RESOURCE_LIMIT",
        ),
        (
            permutation_mean,
            {"group_a": [1, 2], "group_b": [1, 2], "alternative": "both"},
            "INVALID_ALTERNATIVE",
        ),
        (beta_binomial, {"k": 2, "n": 1}, "INVALID_COUNTS"),
        (beta_binomial, {"k": False, "n": 1}, "INVALID_COUNTS"),
        (beta_binomial, {"k": 1, "n": 100001}, "INVALID_COUNTS"),
        (beta_binomial, {"k": 0, "n": 0, "prior_a": 0.01}, "INVALID_PARAMETERS"),
        (beta_binomial, {"k": 0, "n": 0, "prior_b": 10001}, "INVALID_PARAMETERS"),
        (adjust_pvalues, {"values": [0.01, 1.1]}, "INVALID_PROBABILITY"),
        (adjust_pvalues, {"values": [0.01], "correction": "none"}, "INVALID_PARAMETERS"),
        (adjust_pvalues, {"values": [0.01], "alpha": 0}, "INVALID_ALPHA"),
    ],
)
def test_invalid_input(function, kwargs, code):
    result = function(**kwargs)
    assert result["status"] == "invalid"
    assert result["error"]["code"] == code
