"""Finite conditional exact rank distributions and conservative intervals."""

import math

import numpy as np
from scipy import stats

from .core import Invalid, count, estimate, inference, interval, real, register, sizes

MAX_RANK = 64
MAX_MEDIAN = 1000
MAX_COUNT = 100000
TAIL = "twice min of inclusive tails, capped at 1"


def vector(x, cap):
    if (
        not isinstance(x, (list, tuple, np.ndarray))
        or (isinstance(x, np.ndarray) and x.ndim != 1)
        or any(isinstance(v, (list, tuple, np.ndarray)) for v in x)
    ):
        raise Invalid("INVALID_SHAPE")
    if len(x) > cap:
        raise Invalid("RESOURCE_LIMIT")
    if not len(x):
        raise Invalid("INSUFFICIENT_SAMPLE")
    return [real(v) for v in x]


def ranks2(values):
    """Integer doubled midranks preserve half-rank ties."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    ranks = [0] * len(order)
    i = ties = 0
    while i < len(order):
        j = i + 1
        while j < len(order) and values[order[j]] == values[order[i]]:
            j += 1
        for q in order[i:j]:
            ranks[q] = i + 1 + j
        ties += j - i if j - i > 1 else 0
        i = j
    return ranks, ties


def tail(counts, obs, alt):
    total = sum(counts.values())
    low = sum(v for k, v in counts.items() if k <= obs)
    high = sum(v for k, v in counts.items() if k >= obs)
    return (
        low if alt == "less" else high if alt == "greater" else min(total, 2 * min(low, high))
    ) / total


@register("rank.mannwhitney_exact")
def mann_whitney_exact(group_a, group_b, alpha=0.05, alternative="two-sided"):
    a, b = vector(group_a, MAX_RANK), vector(group_b, MAX_RANK)
    ns = dict(A=sizes(len(a)), B=sizes(len(b)))
    n, m = len(a), len(b)
    if n + m > MAX_RANK:
        raise Invalid("RESOURCE_LIMIT")
    ranks, ties = ranks2([*a, *b])
    dp: list[dict[int, int]] = [{} for _ in range(n + 1)]
    dp[0][0] = 1
    for i, v in enumerate(ranks):
        for j in range(min(n, i + 1), 0, -1):
            for k, c in dp[j - 1].items():
                dp[j][k + v] = dp[j].get(k + v, 0) + c
    obs = sum(ranks[:n])
    u = (obs - n * (n + 1)) / 2
    return inference(
        "rank location",
        0,
        alternative,
        alpha,
        ["independentUnits", "exchangeableUnderNull", "similarShapeForLocation"],
        statistic=u,
        pValue=tail(dp[n], obs, alternative),
        sampleSizes=ns,
        warnings=["TIES_CONDITIONAL_EXACT"] if ties else [],
        options=dict(
            method="conditional exact permutation",
            alternative=alternative,
            twoSidedConvention=TAIL,
        ),
        details=dict(
            uOther=n * m - u, tiedObservations=ties, permutations=str(math.comb(n + m, n))
        ),
        effectSize=dict(
            name="rank biserial", value=2 * u / (n * m) - 1, definition="2U/(nA*nB)-1"
        ),
    )


@register("rank.wilcoxon_exact")
def wilcoxon_exact(group_a, group_b, alpha=0.05, alternative="two-sided"):
    a, b = vector(group_a, MAX_RANK), vector(group_b, MAX_RANK)
    if len(a) != len(b):
        raise Invalid("LENGTH_MISMATCH")
    if len(a) > MAX_RANK:
        raise Invalid("RESOURCE_LIMIT")
    d = [float(x) - float(y) for x, y in zip(a, b, strict=True) if x != y]
    if not d:
        raise Invalid("INSUFFICIENT_SAMPLE")
    if not all(math.isfinite(v) for v in d):
        raise Invalid("INVALID_INPUT_OR_RANGE")
    n = len(d)
    ranks, ties = ranks2([abs(v) for v in d])
    dp = {0: 1}
    for v in ranks:
        previous = dp.copy()
        for k, c in previous.items():
            dp[k + v] = dp.get(k + v, 0) + c
    obs = sum(r for r, v in zip(ranks, d, strict=True) if v > 0)
    pos, neg = obs / 2, (sum(ranks) - obs) / 2
    warnings = (["TIES_CONDITIONAL_EXACT"] if ties else []) + (
        ["ZERO_DIFFERENCES_OMITTED"] if n != len(a) else []
    )
    return inference(
        "signed rank location",
        0,
        alternative,
        alpha,
        ["independentPairs", "symmetricDifferences"],
        statistic=pos,
        pValue=tail(dp, obs, alternative),
        sampleSizes=dict(A=sizes(len(a), n), B=sizes(len(b), n)),
        warnings=warnings,
        options=dict(
            method="conditional exact sign permutation",
            alternative=alternative,
            zeroMethod="wilcox",
            twoSidedConvention=TAIL,
        ),
        details=dict(
            wNegative=neg,
            zerosOmitted=len(a) - n,
            tiedObservations=ties,
            permutations=str(2**n),
        ),
        effectSize=dict(
            name="rank biserial",
            value=(pos - neg) / (pos + neg),
            definition="(W+ - W-)/(W+ + W-)",
        ),
    )


@register("ci.median_exact")
def median_exact(values, alpha=0.05):
    a = vector(values, MAX_MEDIAN)
    ns = {"A": sizes(len(a))}
    x = sorted(a)
    n = len(x)
    if n > MAX_MEDIAN:
        raise Invalid("RESOURCE_LIMIT")
    total = 2**n
    cumulative = 0
    k = 0
    for j in range((n + 1) // 2):
        candidate = cumulative + math.comb(n, j)
        if 2 * candidate / total > alpha:
            break
        cumulative = candidate
        k = j + 1
    if not k:
        raise Invalid("INSUFFICIENT_SAMPLE")
    if n % 2:
        mid = x[n // 2]
    else:
        left, right = x[n // 2 - 1], x[n // 2]
        total_mid = left + right
        mid = total_mid / 2 if math.isfinite(total_mid) else left / 2 + right / 2
    return dict(
        alpha=alpha,
        estimate=estimate("median", mid),
        sampleSizes=ns,
        confidenceInterval=interval(
            "median", x[k - 1], x[n - k], alpha, "exact order statistics"
        ),
        assumptions=dict(
            independent="unknown", commonDistribution="unknown", continuousAtMedian="unknown"
        ),
        details=dict(
            attainedCoverage=1 - 2 * cumulative / total, lowerOrder=k, upperOrder=n - k + 1
        ),
        warnings=["CONSERVATIVE_DISCRETE_COVERAGE"]
        + (["TIES_COVERAGE_AT_LEAST_NOMINAL"] if len(set(x)) < n else []),
    )


@register("ci.proportion_exact")
def proportion_exact(k, n, alpha=0.05):
    k, n = count(k, n)
    if n > MAX_COUNT:
        raise Invalid("RESOURCE_LIMIT")
    low = 0 if k == 0 else float(stats.beta.ppf(alpha / 2, k, n - k + 1))
    high = 1 if k == n else 1 - float(stats.beta.ppf(alpha / 2, n - k, k + 1))
    return dict(
        alpha=alpha,
        estimate=estimate("proportion", k / n, "proportion"),
        sampleSizes={"A": sizes(n)},
        confidenceInterval=interval("proportion", low, high, alpha, "Clopper-Pearson"),
        assumptions=dict(independentBernoulli="unknown", constantProbability="unknown"),
        warnings=["CONSERVATIVE_DISCRETE_COVERAGE"],
    )
