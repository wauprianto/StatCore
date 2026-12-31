"""Group comparison and rank inference using explicit asymptotic conventions."""

import math

import numpy as np
from scipy import stats

from .core import (
    Invalid,
    center_parts,
    checked_variance,
    mean_contrast,
    real,
    register,
    scaled_sd,
    sizes,
)

MAX_VALUES = 50000


def _array(data, minimum=2):
    if not isinstance(data, (list, tuple, np.ndarray)):
        raise Invalid("INVALID_SHAPE")
    if (isinstance(data, np.ndarray) and data.ndim != 1) or any(
        isinstance(v, (list, tuple, np.ndarray)) for v in data
    ):
        raise Invalid("INVALID_SHAPE")
    if len(data) > MAX_VALUES:
        raise Invalid("RESOURCE_LIMIT")
    if len(data) < minimum:
        raise Invalid("INSUFFICIENT_SAMPLE")
    if any(v is None for v in data):
        raise Invalid("NONFINITE_VALUE")
    return np.asarray([real(v) for v in data], dtype=float)


def _groups(groups):
    if not isinstance(groups, (list, tuple)) or len(groups) < 2:
        raise Invalid("INVALID_SHAPE")
    if len(groups) > 30:
        raise Invalid("RESOURCE_LIMIT")
    arrays = [_array(g) for g in groups]
    if sum(len(a) for a in arrays) > MAX_VALUES:
        raise Invalid("RESOURCE_LIMIT")
    return arrays


def _summary(arrays):
    result, relative = [], []
    anchor = center_parts(arrays[0])[:2]
    for a in arrays:
        origin, offset, dev = center_parts(a)
        variance = checked_variance(scaled_sd(dev, len(a) - 1))
        result.append(dict(n=len(a), mean=origin + offset, variance=variance))
        relative.append(mean_contrast((origin, offset), anchor))
    return result, relative, anchor


def _group_sizes(arrays):
    return {f"G{i + 1}": sizes(len(a)) for i, a in enumerate(arrays)}


def _group_hypothesis():
    return dict(
        H0="all group means equal", H1="at least one group mean differs", alternative="greater"
    )


@register("anova.oneway")
def anova_oneway(groups, alpha=0.05):
    arrays = _groups(groups)
    summary, relative, _ = _summary(arrays)
    k, n = len(arrays), sum(len(x) for x in arrays)
    mean = math.fsum(s["n"] * v for s, v in zip(summary, relative, strict=True)) / n
    between = math.fsum(
        s["n"] * (v - mean) ** 2 for s, v in zip(summary, relative, strict=True)
    )
    within = sum((s["n"] - 1) * s["variance"] for s in summary)
    if within <= 0:
        raise Invalid("DEGENERATE_VARIANCE")
    d1, d2 = k - 1, n - k
    f = (between / d1) / (within / d2)
    return dict(
        alpha=alpha,
        hypothesis=_group_hypothesis(),
        statistic=f,
        df=d2,
        pValue=float(stats.f.sf(f, d1, d2)),
        sampleSizes=_group_sizes(arrays),
        assumptions=dict(
            independentUnits="unknown", normalResiduals="unknown", equalVariance="unknown"
        ),
        effectSize=dict(
            name="eta squared",
            value=between / (between + within),
            definition="SS between / SS total",
        ),
        details=dict(
            dfBetween=d1, dfWithin=d2, ssBetween=between, ssWithin=within, groups=summary
        ),
        options=dict(method="classical"),
    )


@register("anova.welch")
def anova_welch(groups, alpha=0.05):
    arrays = _groups(groups)
    summary, relative, anchor = _summary(arrays)
    k = len(arrays)
    if any(s["variance"] <= 0 for s in summary):
        raise Invalid("DEGENERATE_VARIANCE")
    weights = [s["n"] / s["variance"] for s in summary]
    total = sum(weights)
    mean = math.fsum((w / total) * v for w, v in zip(weights, relative, strict=True))
    term = sum(
        (1 - w / total) ** 2 / (s["n"] - 1) for w, s in zip(weights, summary, strict=True)
    )
    d1, d2 = k - 1, (k * k - 1) / (3 * term)
    numerator = (
        math.fsum(w * (v - mean) ** 2 for w, v in zip(weights, relative, strict=True)) / d1
    )
    f = numerator / (1 + 2 * (k - 2) * term / (k * k - 1))
    return dict(
        alpha=alpha,
        hypothesis=_group_hypothesis(),
        statistic=f,
        df=d2,
        pValue=float(stats.f.sf(f, d1, d2)),
        sampleSizes=_group_sizes(arrays),
        assumptions=dict(
            independentUnits="unknown", normalMeans="unknown", equalVariance="not_applicable"
        ),
        options=dict(method="Welch"),
        details=dict(
            dfBetween=d1, dfWithin=d2, weightedMean=math.fsum((*anchor, mean)), groups=summary
        ),
    )


def _rank(values):
    ranks = stats.rankdata(values, method="average")
    _, counts = np.unique(values, return_counts=True)
    return ranks, float(np.sum(counts.astype(float) ** 3 - counts))


def _rank_hypothesis(label, alternative):
    return dict(
        H0=f"{label} = 0",
        H1=f"{label} " + {"two-sided": "≠", "less": "<", "greater": ">"}[alternative] + " 0",
        alternative=alternative,
    )


def _normal_p(z, alternative):
    if alternative == "two-sided":
        return float(2 * stats.norm.sf(abs(z)))
    return float(stats.norm.sf(z if alternative == "greater" else -z))


@register("rank.mannwhitney")
def mann_whitney(group_a, group_b, alpha=0.05, alternative="two-sided"):
    a, b = _array(group_a), _array(group_b)
    n, m = len(a), len(b)
    if n + m > MAX_VALUES:
        raise Invalid("RESOURCE_LIMIT")
    ranks, ties = _rank(np.concatenate((a, b)))
    u = float(np.sum(ranks[:n]) - n * (n + 1) / 2)
    var = n * m / 12 * ((n + m + 1) - ties / ((n + m) * (n + m - 1)))
    if var <= 0:
        raise Invalid("DEGENERATE_VARIANCE")
    z = (u - n * m / 2) / math.sqrt(var)
    return dict(
        alpha=alpha,
        hypothesis=_rank_hypothesis("rank location", alternative),
        statistic=u,
        pValue=_normal_p(z, alternative),
        sampleSizes=dict(A=sizes(n), B=sizes(m)),
        assumptions=dict(independentUnits="unknown", similarShapeForLocation="unknown"),
        warnings=["SMALL_SAMPLE_ASYMPTOTIC"] if min(n, m) < 8 else [],
        effectSize=dict(
            name="rank biserial", value=2 * u / (n * m) - 1, definition="2U/(nA*nB)-1"
        ),
        options=dict(
            method="normal approximation", continuityCorrection=False, alternative=alternative
        ),
        details=dict(z=z, uOther=n * m - u, tieSum=ties),
    )


@register("rank.wilcoxon")
def wilcoxon(group_a, group_b, alpha=0.05, alternative="two-sided"):
    a, b = _array(group_a), _array(group_b)
    if len(a) != len(b):
        raise Invalid("LENGTH_MISMATCH")
    d = a - b
    d = d[d != 0]
    n = len(d)
    if n < 2:
        raise Invalid("INSUFFICIENT_SAMPLE")
    ranks, ties = _rank(np.abs(d))
    positive = float(np.sum(ranks[d > 0]))
    negative = float(np.sum(ranks[d < 0]))
    var = n * (n + 1) * (2 * n + 1) / 24 - ties / 48
    if var <= 0:
        raise Invalid("DEGENERATE_VARIANCE")
    z = (positive - n * (n + 1) / 4) / math.sqrt(var)
    return dict(
        alpha=alpha,
        hypothesis=_rank_hypothesis("signed rank location", alternative),
        statistic=positive,
        pValue=_normal_p(z, alternative),
        sampleSizes=dict(A=sizes(len(a), n), B=sizes(len(b), n)),
        assumptions=dict(independentPairs="unknown", symmetricDifferences="unknown"),
        warnings=["SMALL_SAMPLE_ASYMPTOTIC"] if n < 8 else [],
        effectSize=dict(
            name="rank biserial",
            value=(positive - negative) / (positive + negative),
            definition="(W+ - W-)/(W+ + W-)",
        ),
        options=dict(
            method="normal approximation",
            continuityCorrection=False,
            alternative=alternative,
            zeroMethod="wilcox",
        ),
        details=dict(z=z, wNegative=negative, zerosOmitted=len(a) - n, tieSum=ties),
    )


@register("rank.kruskal")
def kruskal(groups, alpha=0.05):
    arrays = _groups(groups)
    n = sum(len(g) for g in arrays)
    k = len(arrays)
    ranks, ties = _rank(np.concatenate(arrays))
    factor = 1 - ties / (n**3 - n)
    if factor <= 0:
        raise Invalid("DEGENERATE_VARIANCE")
    total = 0.0
    offset = 0
    mean_ranks = []
    for group in arrays:
        rank_sum = float(np.sum(ranks[offset : offset + len(group)]))
        offset += len(group)
        mean_ranks.append(rank_sum / len(group))
        total += rank_sum**2 / len(group)
    h = max(0.0, (12 * total / (n * (n + 1)) - 3 * (n + 1)) / factor)
    return dict(
        alpha=alpha,
        hypothesis=dict(
            H0="all group rank distributions equal",
            H1="at least one group differs",
            alternative="greater",
        ),
        statistic=h,
        df=k - 1,
        pValue=float(stats.chi2.sf(h, k - 1)),
        sampleSizes=_group_sizes(arrays),
        assumptions=dict(independentUnits="unknown", similarShapeForLocation="unknown"),
        warnings=["SMALL_SAMPLE_ASYMPTOTIC"] if min(len(g) for g in arrays) < 5 else [],
        effectSize=dict(
            name="epsilon squared",
            value=max(0.0, (h - k + 1) / (n - k)),
            definition="max(0,(H-k+1)/(N-k))",
        ),
        options=dict(method="tie-corrected asymptotic"),
        details=dict(meanRanks=mean_ranks, tieCorrection=factor),
    )
