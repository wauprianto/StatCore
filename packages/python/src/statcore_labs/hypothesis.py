"""Parametric inference with explicit estimands and assumptions."""

from math import fsum, hypot, inf, sqrt

import numpy as np
from scipy import stats

from .core import (
    Invalid,
    center_parts,
    count,
    estimate,
    inference,
    mean_contrast,
    real,
    register,
    samples,
    scaled_sd,
    sizes,
)
from .intervals import score, t_bounds


def tail(rv, x, alt):
    if alt == "two-sided":
        return 2 * rv.sf(abs(x))
    return rv.cdf(x) if alt == "less" else rv.sf(x)


def _t(a, b, ns, mu, alpha, alt, policy, pooled=False, paired=False):
    assumptions = ["independentUnits", "normalMeans"]
    label = "mean" if b is None else "mean(A)-mean(B)"
    if paired:
        a, b = a - b, None
        assumptions.append("matchedPairs")
    n = len(a)
    ao, am, dev = center_parts(a)
    value = ao + am
    contrast = mean_contrast((ao, am), (mu, 0.0))
    df = float(n - 1)
    denom = scaled_sd(dev, n - 1)
    se = denom / sqrt(n)
    definition = "sample SD of differences" if paired else "sample SD"
    if b is not None:
        bo, bm, bdev = center_parts(b)
        value = contrast = mean_contrast((ao, am), (bo, bm))
        m = len(b)
        df = float(n + m - 2)
        sa, sb = denom, scaled_sd(bdev, m - 1)
        denom = hypot(sa * sqrt((n - 1) / df), sb * sqrt((m - 1) / df))
        definition = "pooled within-group SD"
        if pooled:
            assumptions.append("equalVariance")
            se = denom * sqrt(1 / n + 1 / m)
        else:
            x, y = sa / sqrt(n), sb / sqrt(m)
            se = hypot(x, y)
            if se == 0:
                raise Invalid(
                    "DEGENERATE_VARIANCE" if sa == sb == 0 else "INVALID_INPUT_OR_RANGE"
                )
            df = 1 / ((x / se) ** 4 / (n - 1) + (y / se) ** 4 / (m - 1))
    if denom == 0:
        raise Invalid("DEGENERATE_VARIANCE")
    if se == 0:
        raise Invalid("INVALID_INPUT_OR_RANGE")
    t = contrast / se
    ci = t_bounds(label, value, se, df, alpha, alt, parts=(ao, am) if b is None else None)
    warnings = ["INTERVAL_ROUNDED_TO_ESTIMATE"] if value in (ci["low"], ci["high"]) else []
    return inference(
        label,
        mu,
        alt,
        alpha,
        assumptions,
        statistic=t,
        pValue=tail(stats.t(df), t, alt),
        df=df,
        sampleSizes=ns,
        estimate=estimate(label, value),
        confidenceInterval=ci,
        warnings=warnings,
        effectSize=dict(name="Cohen d", value=contrast / denom, definition=definition),
        options=dict(
            nanPolicy=policy,
            alternative=alt,
            null=mu,
            equalVar=pooled if b is not None else None,
        ),
        details={"standardError": se},
    )


@register("ttest.one")
def ttest_one(values, mu=0, *, alpha=0.05, alternative="two-sided", nan_policy="raise"):
    (a,), ns = samples(values, nan_policy=nan_policy)
    return _t(a, None, ns, real(mu), alpha, alternative, nan_policy)


@register("ttest.welch")
def welch(group_a, group_b, *, alpha=0.05, alternative="two-sided", nan_policy="raise"):
    (a, b), ns = samples(group_a, group_b, nan_policy=nan_policy)
    return _t(a, b, ns, 0, alpha, alternative, nan_policy)


@register("ttest.pooled")
def pooled(group_a, group_b, *, alpha=0.05, alternative="two-sided", nan_policy="raise"):
    (a, b), ns = samples(group_a, group_b, nan_policy=nan_policy)
    return _t(a, b, ns, 0, alpha, alternative, nan_policy, pooled=True)


def ttest_independent(group_a, group_b, *, equal_var=False, **kwargs):
    if type(equal_var) is not bool:
        from .core import envelope

        return envelope("ttest.independent", "INVALID_PARAMETERS")
    return (pooled if equal_var else welch)(group_a, group_b, **kwargs)


@register("ttest.paired")
def ttest_paired(group_a, group_b, *, alpha=0.05, alternative="two-sided", nan_policy="raise"):
    (a, b), ns = samples(group_a, group_b, nan_policy=nan_policy, paired=True)
    return _t(a, b, ns, 0, alpha, alternative, nan_policy, paired=True)


def _z(value, null, contrast, se, alt, alpha, ns, label, small, **extra):
    if se == 0:
        raise Invalid("DEGENERATE_VARIANCE")
    z = contrast / se
    out = inference(
        label,
        null,
        alt,
        alpha,
        ["independentBernoulli"],
        statistic=z,
        pValue=tail(stats.norm, z, alt),
        sampleSizes=ns,
        estimate=estimate(label, value, "proportion"),
        warnings=["SMALL_EXPECTED_COUNT"] if small else [],
        options=dict(alternative=alt, null=null),
        **extra,
    )
    out["assumptions"]["expectedCountsAtLeast5"] = "violated" if small else "supported"
    return out


@register("ztest.one")
def ztest_one(k, n, p0, *, alpha=0.05, alternative="two-sided"):
    k, n = count(k, n)
    p0 = real(p0)
    if not 0 < p0 < 1:
        raise Invalid("INVALID_PROBABILITY")
    # Subtract the null as an exact binary64 rational before rounding.
    # Dividing k/n first can erase a statistically material contrast.
    numerator, denominator = p0.as_integer_ratio()
    contrast = (k * denominator - n * numerator) / (n * denominator)
    return _z(
        k / n,
        p0,
        contrast,
        sqrt(p0) * sqrt(1 - p0) / sqrt(n),
        alternative,
        alpha,
        {"A": sizes(n)},
        "proportion",
        n * min(numerator, denominator - numerator) < 5 * denominator,
        confidenceInterval=score(k, n, alpha, alternative),
    )


@register("ztest.two")
def ztest_two(k_a, n_a, k_b, n_b, *, alpha=0.05, alternative="two-sided"):
    a, n = count(k_a, n_a)
    b, m = count(k_b, n_b)
    successes = a + b
    failures = (n - a) + (m - b)
    total = n + m
    p, q = successes / total, failures / total
    # Form the signed contrast with exact integer products; compute the
    # pooled complement from failure counts, not subtraction from 1.
    contrast = (a * m - b * n) / (n * m)
    return _z(
        contrast,
        0,
        contrast,
        sqrt(p) * sqrt(q) * hypot(1 / sqrt(n), 1 / sqrt(m)),
        alternative,
        alpha,
        {"A": sizes(n), "B": sizes(m)},
        "p(A)-p(B)",
        min(n, m) * min(successes, failures) < 5 * total,
        details={"pooledProportion": p},
    )


@register("chisquare")
def chi_square(table, *, alpha=0.05):
    x = np.asarray(table, dtype=object)
    if x.ndim != 2 or min(x.shape) < 2:
        raise Invalid("INVALID_SHAPE")
    if x.size > 1_000_000:
        raise Invalid("RESOURCE_LIMIT")
    for v in x.flat:
        count(v, 2**53 - 1)
    if x.sum() > 2**53 - 1 or any((x.sum(axis=i) == 0).any() for i in (0, 1)):
        raise Invalid("INVALID_COUNTS")
    stat, p, df, expected = stats.chi2_contingency(x.astype(float), correction=False)
    small = expected.min() < 5
    return dict(
        statistic=stat,
        pValue=p,
        df=df,
        alpha=alpha,
        hypothesis=dict(H0="independent", H1="associated", alternative="greater"),
        sampleSizes={"A": sizes(int(x.sum()))},
        assumptions={
            "independentUnits": "unknown",
            "expectedCountsAtLeast5": "violated" if small else "supported",
        },
        warnings=["SMALL_EXPECTED_COUNT"] if small else [],
        options={"correction": False},
        details={"expected": expected.tolist()},
        effectSize=dict(
            name="Cramer V",
            value=sqrt(stat / (x.sum() * (min(x.shape) - 1))),
            definition="unadjusted",
        ),
    )


@register("pearson")
def pearson(group_a, group_b, *, alpha=0.05, alternative="two-sided", nan_policy="raise"):
    (a, b), ns = samples(group_a, group_b, nan_policy=nan_policy, paired=True, minimum=3)
    if a.min() == a.max() or b.min() == b.max():
        raise Invalid("DEGENERATE_VARIANCE")

    def unit(values):
        # Scale differences before centering so affine copies share a direction.
        origin = float(values[0])
        span = max(abs(float(values.min()) - origin), abs(float(values.max()) - origin))
        if span == inf:
            origin = 0.0
            span = float(np.max(np.abs(values)))
        scaled = (values - origin) / span
        avg = fsum(scaled) / len(values)
        dev = scaled - avg
        norm = sqrt(fsum(dev * dev))
        if norm < 1e-12 * abs(origin / span + avg):
            raise Invalid("NEAR_CONSTANT")
        return dev / norm

    x, y = unit(a), unit(b)
    r = min(1.0, max(-1.0, fsum(x * y)))
    # ||x-y|| ||x+y|| / 2 = sqrt(1-r²). Preserve the tail near ±1.
    sine = sqrt(fsum((x - y) ** 2) * fsum((x + y) ** 2)) / 2
    if sine == 0:
        r = 1.0 if r > 0 else -1.0
    df = len(a) - 2
    t = r * sqrt(df) / sine if sine else r * inf
    p = tail(stats.t(df), t, alternative)
    return inference(
        "rho",
        0,
        alternative,
        alpha,
        ["independentPairs", "bivariateNormal"],
        statistic=r,
        pValue=p,
        estimate=estimate("Pearson r", r, "correlation"),
        sampleSizes=ns,
        options=dict(alternative=alternative, nanPolicy=nan_policy),
    )
