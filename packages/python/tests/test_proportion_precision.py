"""Independent rational oracles for the proportion boundary corrections."""

from fractions import Fraction
from math import sqrt

import pytest
from scipy import stats
from statcore_labs import analyze

MAX_COUNT = 2**53 - 1
N_ONE = 1850382919965690
P_ONE = 0.9999999999999749


def pvalue(z, alternative):
    return float(
        2 * stats.norm.sf(abs(z))
        if alternative == "two-sided"
        else stats.norm.sf(z if alternative == "greater" else -z)
    )


@pytest.mark.parametrize("alternative", ["two-sided", "less", "greater"])
@pytest.mark.parametrize("reverse", [False, True])
def test_one_proportion_uses_exact_null_rational(alternative, reverse):
    k, n, p = N_ONE - 33, N_ONE, P_ONE
    if reverse:
        k, p = n - k, 1 - p
    null = Fraction.from_float(p)
    delta = Fraction(k, n) - null
    z = float(delta) / sqrt(float(null * (1 - null) / n))
    expected = pvalue(z, alternative)
    result = analyze("ztest.one", k=k, n=n, p0=p, alternative=alternative)
    assert result["status"] == "ok"
    assert result["statistic"] == pytest.approx(z, rel=2e-14)
    assert result["pValue"] == pytest.approx(expected, rel=2e-14)
    assert result["decision"] == ("reject" if expected <= 0.05 else "fail_to_reject")
    assert result["warnings"] == []
    if alternative == "two-sided":
        assert result["decision"] == "reject"


@pytest.mark.parametrize("alternative", ["two-sided", "less", "greater"])
@pytest.mark.parametrize("n,m", [(MAX_COUNT, MAX_COUNT), (MAX_COUNT, MAX_COUNT // 2)])
@pytest.mark.parametrize("swap,reverse", [(False, False), (True, False), (False, True)])
def test_two_proportion_exact_count_products(alternative, n, m, swap, reverse):
    a, b = n - 6, m - 15
    if swap:
        a, n, b, m = b, m, a, n
    if reverse:
        a, b = n - a, m - b
    pooled = Fraction(a + b, n + m)
    delta = Fraction(a, n) - Fraction(b, m)
    variance = pooled * (1 - pooled) * (Fraction(1, n) + Fraction(1, m))
    z = float(delta) / sqrt(float(variance))
    expected = pvalue(z, alternative)
    result = analyze("ztest.two", k_a=a, n_a=n, k_b=b, n_b=m, alternative=alternative)
    assert result["status"] == "ok"
    assert result["estimate"]["value"] == pytest.approx(float(delta), rel=2e-14, abs=0)
    assert result["statistic"] == pytest.approx(z, rel=2e-14)
    assert result["pValue"] == pytest.approx(expected, rel=2e-14)
    assert result["decision"] == ("reject" if expected <= 0.05 else "fail_to_reject")
    assert result["warnings"] == []
    if n == m and alternative == "two-sided":
        assert result["decision"] == "reject"


@pytest.mark.parametrize(
    "n,k,alpha",
    [
        (MAX_COUNT, MAX_COUNT - 1, 1e-16),
        (2**52 - 1, 2**52 - 2, 0.0001),
        (100, 99, 0.05),
        (100, 0, 0.05),
        (100, 100, 0.05),
    ],
)
def test_wilson_probability_domain_and_symmetry(n, k, alpha):
    for method, extra in [("ci.wilson", {}), ("ztest.one", {"p0": 0.5})]:
        r = analyze(method, k=k, n=n, alpha=alpha, **extra)
        s = analyze(method, k=n - k, n=n, alpha=alpha, **extra)
        assert r["status"] == "ok" and s["status"] == "ok"
        a, b = r["confidenceInterval"], s["confidenceInterval"]
        assert 0 <= a["low"] <= a["high"] <= 1
        assert 0 <= b["low"] <= b["high"] <= 1
        assert a["low"] == pytest.approx(1 - b["high"], abs=2e-16, rel=0)
        assert a["high"] == pytest.approx(1 - b["low"], abs=2e-16, rel=0)


@pytest.mark.parametrize("alpha", [0.05, 0.7])
def test_directional_wilson_bounds_reflect(alpha):
    n, k = MAX_COUNT, MAX_COUNT - 1
    greater = analyze("ztest.one", n=n, k=k, p0=0.9, alpha=alpha, alternative="greater")
    less = analyze("ztest.one", n=n, k=n - k, p0=0.1, alpha=alpha, alternative="less")
    assert greater["status"] == "ok" and less["status"] == "ok"
    a, b = greater["confidenceInterval"], less["confidenceInterval"]
    assert a["high"] == 1 and b["low"] == 0
    assert a["low"] == pytest.approx(1 - b["high"], rel=0, abs=2e-16)


def test_smallest_positive_null_does_not_underflow_standard_error():
    # Both kinds of finite probability boundary are well defined even when
    # computing p*(1-p)/n directly would round to zero.
    r = analyze("ztest.one", k=0, n=10, p0=5e-324)
    assert r["status"] == "ok"
    assert r["statistic"] < 0
    assert r["pValue"] == 1
    assert "SMALL_EXPECTED_COUNT" in r["warnings"]


def test_asymptotic_wilcoxon_rejects_overflowed_pairs():
    a, b = [1.5e308, -1.7e308, 1e308], [-1e308, 1.7e308, -1e308]
    r = analyze("rank.wilcoxon", group_a=a, group_b=b)
    assert r["status"] == "invalid"
    assert r["error"]["code"] == "INVALID_INPUT_OR_RANGE"
    s = analyze("rank.wilcoxon", group_a=[v / 1e308 for v in a], group_b=[v / 1e308 for v in b])
    assert s["status"] == "ok" and s["statistic"] == 3
    assert s["pValue"] == 1
