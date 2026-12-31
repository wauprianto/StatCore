"""Rank correlation, pooled standardized effects and adjusted pairwise comparisons."""

import math
from typing import TypedDict

import numpy as np
from scipy import stats

from .core import (
    Invalid,
    center_parts,
    checked_variance,
    estimate,
    inference,
    mean_contrast,
    register,
    samples,
    scaled_sd,
    sizes,
)
from .group_comparison import _groups

MAX_VALUES = 50000
MAX_MAGNITUDE = 1e100
SMALL_SPEARMAN_WARNING = "ASYMPTOTIC_SPEARMAN_P_SMALL_SAMPLE_USE_PERMUTATION"


class _Pair(TypedDict):
    group1: str
    group2: str
    diff: float
    t: float
    df: float
    pValue: float
    adjustedPValue: float
    reject: bool


def _two_samples(a, b, policy, *, paired=False, minimum=2):
    for data in (a, b):
        if not isinstance(data, (list, tuple, np.ndarray)):
            raise Invalid("INVALID_SHAPE")
        if (isinstance(data, np.ndarray) and data.ndim != 1) or any(
            isinstance(v, (list, tuple, np.ndarray)) for v in data
        ):
            raise Invalid("INVALID_SHAPE")
    if len(a) + len(b) > MAX_VALUES:
        raise Invalid("RESOURCE_LIMIT")
    return samples(a, b, paired=paired, nan_policy=policy, minimum=minimum)


def _moments(a):
    if np.max(np.abs(a)) > MAX_MAGNITUDE:
        raise Invalid("INVALID_INPUT_OR_RANGE")
    # Center first, avoiding overflow and loss of precision for large offsets.
    origin, offset, dev = center_parts(a)
    return len(a), (origin, offset), checked_variance(scaled_sd(dev, len(a) - 1))


@register("spearman")
def spearman(group_a, group_b, alpha=0.05, alternative="two-sided", nan_policy="raise"):
    (a, b), counts = _two_samples(group_a, group_b, nan_policy, paired=True, minimum=3)
    if np.all(a == a[0]) or np.all(b == b[0]):
        raise Invalid("DEGENERATE_VARIANCE")
    n = len(a)
    x, y = stats.rankdata(a) - (n + 1) / 2, stats.rankdata(b) - (n + 1) / 2
    rho = float(np.dot(x, y) / math.sqrt(float(np.dot(x, x)) * float(np.dot(y, y))))
    rho = min(1.0, max(-1.0, rho))
    df = n - 2
    if abs(rho) >= 1 - 2 * np.finfo(float).eps:
        rho = math.copysign(1.0, rho)
        t = None
        p = (
            1.0
            if (rho > 0 and alternative == "less") or (rho < 0 and alternative == "greater")
            else 0.0
        )
    else:
        t = rho * math.sqrt(df / ((1 - rho) * (1 + rho)))
        p = float(
            2 * stats.t.sf(abs(t), df)
            if alternative == "two-sided"
            else stats.t.sf(t if alternative == "greater" else -t, df)
        )
    warnings = [SMALL_SPEARMAN_WARNING] if n < 500 else []
    return inference(
        "Spearman rho",
        0,
        alternative,
        alpha,
        ["independentPairs"],
        statistic=rho,
        df=df,
        pValue=p,
        estimate=estimate("Spearman rho", rho, "correlation"),
        sampleSizes=counts,
        warnings=warnings,
        options=dict(
            nanPolicy=nan_policy, alternative=alternative, pMethod="asymptotic_student_t"
        ),
        details=dict(tStatistic=t),
    )


@register("effect.hedges_g")
def hedges_g(group_a, group_b, nan_policy="raise"):
    (a, b), counts = _two_samples(group_a, group_b, nan_policy)
    na, ma, va = _moments(a)
    nb, mb, vb = _moments(b)
    df = na + nb - 2
    pooled_var = ((na - 1) * va + (nb - 1) * vb) / df
    if pooled_var <= 0:
        raise Invalid("DEGENERATE_VARIANCE")
    pooled_sd = math.sqrt(pooled_var)
    diff = mean_contrast(ma, mb)
    d = diff / pooled_sd
    correction = 1 - 3 / (4 * df - 1)
    g = correction * d
    return dict(
        estimate=estimate("Hedges g", g, "standardized"),
        effectSize=dict(
            name="Hedges g",
            value=g,
            definition="Independent pooled standardized mean difference with J approximation",
        ),
        df=df,
        sampleSizes=counts,
        assumptions=dict(independentSamples="unknown", equalVariances="unknown"),
        options=dict(nanPolicy=nan_policy, correction="J_approximation"),
        details=dict(
            cohenD=d, correctionFactor=correction, pooledSD=pooled_sd, meanDifference=diff
        ),
    )


@register("anova.posthoc_welch")
def posthoc_welch(groups, alpha=0.05):
    arrays = _groups(groups)
    summaries = [_moments(g) for g in arrays]
    pairs: list[_Pair] = []
    for i, (na, ma, va) in enumerate(summaries):
        for j in range(i + 1, len(summaries)):
            nb, mb, vb = summaries[j]
            a, b = va / na, vb / nb
            v = a + b
            if v <= 0:
                raise Invalid("DEGENERATE_VARIANCE")
            # Normalize variance contributions, avoiding squared extreme magnitudes.
            df = 1 / ((a / v) ** 2 / (na - 1) + (b / v) ** 2 / (nb - 1))
            diff = mean_contrast(ma, mb)
            t = diff / math.sqrt(v)
            p = float(2 * stats.t.sf(abs(t), df))
            pairs.append(
                dict(
                    group1=f"G{i + 1}",
                    group2=f"G{j + 1}",
                    diff=diff,
                    t=t,
                    df=df,
                    pValue=p,
                    adjustedPValue=0.0,
                    reject=False,
                )
            )
    adjusted = 0.0
    for i, pair in enumerate(sorted(pairs, key=lambda p: p["pValue"])):
        adjusted = max(adjusted, min(1.0, pair["pValue"] * (len(pairs) - i)))
        pair["adjustedPValue"] = adjusted
        pair["reject"] = adjusted <= alpha
    warnings = ["PAIRWISE_WELCH_HOLM_NOT_AN_OMNIBUS_TEST"]
    if any(p["pValue"] == 0 for p in pairs):
        warnings.append("PAIRWISE_P_ZERO_CHECK_PRECISION_OR_BOUNDARY")
    return dict(
        alpha=alpha,
        sampleSizes={f"G{i + 1}": sizes(len(g)) for i, g in enumerate(arrays)},
        assumptions=dict(independentSamples="unknown", normalityWithinGroups="unknown"),
        warnings=warnings,
        options=dict(correction="holm", method="welch_t"),
        details=dict(pairwise=pairs, comparisonCount=len(pairs)),
    )
