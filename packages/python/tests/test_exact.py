import itertools
import math

import pytest
from scipy import stats
from statcore_labs.exact import (
    mann_whitney_exact,
    median_exact,
    proportion_exact,
    wilcoxon_exact,
)


def inclusive_tail(values, observed, alternative):
    low = sum(v <= observed for v in values) / len(values)
    high = sum(v >= observed for v in values) / len(values)
    return (
        low
        if alternative == "less"
        else high
        if alternative == "greater"
        else min(1, 2 * min(low, high))
    )


@pytest.mark.parametrize(
    "a,b", [([1, 2, 2], [2, 3]), ([1, 2, 3], [4, 5]), ([1, 1], [1, 1]), ([1], [2])]
)
@pytest.mark.parametrize("alternative", ["less", "greater", "two-sided"])
def test_mann_whitney_exact_enumeration(a, b, alternative):
    all_ranks = stats.rankdata(a + b)
    observed = sum(all_ranks[: len(a)])
    values = [sum(combination) for combination in itertools.combinations(all_ranks, len(a))]
    r = mann_whitney_exact(a, b, alternative=alternative)
    assert r["status"] == "ok"
    assert r["statistic"] == observed - len(a) * (len(a) + 1) / 2
    assert r["pValue"] == pytest.approx(inclusive_tail(values, observed, alternative))
    assert r["details"]["permutations"] == str(len(values))


@pytest.mark.parametrize(
    "a,b", [([2, 4, 2, 8], [1, 3, 2, 10]), ([2, 4, 7], [1, 2, 4]), ([1], [2])]
)
@pytest.mark.parametrize("alternative", ["less", "greater", "two-sided"])
def test_wilcoxon_exact_enumeration(a, b, alternative):
    diffs = [x - y for x, y in zip(a, b) if x != y]
    ranks = stats.rankdata([abs(v) for v in diffs])
    observed = sum(r for r, d in zip(ranks, diffs) if d > 0)
    values = [
        sum(r for r, flag in zip(ranks, signs) if flag)
        for signs in itertools.product([0, 1], repeat=len(diffs))
    ]
    r = wilcoxon_exact(a, b, alternative=alternative)
    assert r["status"] == "ok"
    assert r["statistic"] == observed
    assert r["pValue"] == pytest.approx(inclusive_tail(values, observed, alternative))
    assert r["details"]["zerosOmitted"] == len(a) - len(diffs)


@pytest.mark.parametrize(
    "n,alpha", [(6, 0.05), (10, 0.05), (11, 0.05), (1000, 0.01), (6, 0.15)]
)
def test_exact_median(n, alpha):
    r = median_exact(list(range(1, n + 1)), alpha)
    k = r["details"]["lowerOrder"]
    coverage = 1 - 2 * stats.binom.cdf(k - 1, n, 0.5)
    assert r["confidenceInterval"]["low"] == k
    assert r["confidenceInterval"]["high"] == n - k + 1
    assert r["details"]["attainedCoverage"] == pytest.approx(coverage)
    assert coverage >= 1 - alpha
    assert 1 - 2 * stats.binom.cdf(k, n, 0.5) < 1 - alpha


@pytest.mark.parametrize(
    "k,n",
    [(0, 1), (1, 1), (0, 100000), (100000, 100000), (1, 100000), (50000, 100000), (3, 10)],
)
def test_clopper_pearson(k, n):
    r = proportion_exact(k, n)
    expected = stats.binomtest(k, n).proportion_ci(method="exact")
    assert r["confidenceInterval"]["low"] == pytest.approx(expected.low, abs=1e-10)
    assert r["confidenceInterval"]["high"] == pytest.approx(expected.high, abs=1e-10)


def test_exact_resource_and_invalid_bounds():
    assert median_exact([1, 2, 3, 4, 5])["error"]["code"] == "INSUFFICIENT_SAMPLE"
    assert median_exact([1] * 1001)["error"]["code"] == "RESOURCE_LIMIT"
    assert proportion_exact(2, 100001)["error"]["code"] == "RESOURCE_LIMIT"
    assert wilcoxon_exact([1, 2], [1, 2])["error"]["code"] == "INSUFFICIENT_SAMPLE"
    assert mann_whitney_exact([1] * 33, [2] * 32)["error"]["code"] == "RESOURCE_LIMIT"
    # Count exceeds JS safe integer, still exact by BigInt/integers.
    r = mann_whitney_exact(list(range(32)), list(range(32, 64)))
    assert r["details"]["permutations"] == str(math.comb(64, 32))
    assert r["pValue"] == pytest.approx(2 / math.comb(64, 32), rel=1e-12, abs=0)


@pytest.mark.parametrize("alpha", [2**-53, 1 - 2**-53])
@pytest.mark.parametrize("k,n", [(0, 100000), (1, 100000), (50000, 100000), (100000, 100000)])
def test_clopper_pearson_extreme_alpha(k, n, alpha):
    r = proportion_exact(k, n, alpha)
    assert r["status"] == "ok"
    low = stats.beta.ppf(alpha / 2, k, n - k + 1) if k else 0
    high = 1 - stats.beta.ppf(alpha / 2, n - k, k + 1) if k < n else 1
    assert r["confidenceInterval"]["low"] == pytest.approx(low, rel=1e-8, abs=0)
    assert r["confidenceInterval"]["high"] == pytest.approx(high, rel=1e-8, abs=0)


def test_extreme_exact_rank_and_median_ties():
    a = list(range(1, 65))
    r = wilcoxon_exact(a, [0] * 64)
    assert r["details"]["permutations"] == str(2**64)
    assert r["pValue"] == 2**-63
    const = median_exact([7] * 64, 2**-53)
    assert const["confidenceInterval"]["low"] == const["confidenceInterval"]["high"] == 7
    assert const["details"]["attainedCoverage"] >= 1 - 2**-53
    assert "TIES_COVERAGE_AT_LEAST_NOMINAL" in const["warnings"]
    assert median_exact(range(10))["error"]["code"] == "INVALID_SHAPE"
    assert median_exact(list(range(10)), 2**-53)["error"]["code"] == "INSUFFICIENT_SAMPLE"
    assert median_exact(list(range(10)), 2**-54)["error"]["code"] == "INVALID_ALPHA"
