"""Bounded, reproducible resampling, Bayesian proportions and p-value adjustment.

All Monte Carlo procedures use an explicitly seeded xorshift32 generator, shared
with the TypeScript SDK. The methods report their assumptions, not claims that
those assumptions hold for the input data.
"""

import math
from numbers import Integral

import numpy as np
from scipy import stats

from .core import (
    Invalid,
    estimate,
    inference,
    interval,
    nearby_origin,
    real,
    register,
    scaled_sd,
    sizes,
)

MAX_DRAWS = 2_000_000
MAX_VECTOR = 100_000
MAX_REPETITIONS = 20_000
MAX_COUNT = 100_000


def _integer(x, lo: int, hi: int, code: str = "INVALID_PARAMETERS") -> int:
    if isinstance(x, bool) or not isinstance(x, Integral):
        raise Invalid(code)
    v = int(x)
    if not lo <= v <= hi:
        raise Invalid(code)
    return v


def _vector(x, minimum: int = 2) -> list[float]:
    if not isinstance(x, (list, tuple, np.ndarray)):
        raise Invalid("INVALID_SHAPE")
    if isinstance(x, np.ndarray) and x.ndim != 1:
        raise Invalid("INVALID_SHAPE")
    if any(isinstance(v, (list, tuple, np.ndarray)) for v in x):
        raise Invalid("INVALID_SHAPE")
    if len(x) > MAX_VECTOR:
        raise Invalid("RESOURCE_LIMIT")
    if len(x) < minimum:
        raise Invalid("INSUFFICIENT_SAMPLE")
    values = [real(v) for v in x]
    if any(abs(v) > 1e150 for v in values):
        raise Invalid("INVALID_INPUT_OR_RANGE")
    return values


def _mean(a: list[float]) -> float:
    return math.fsum(a) / len(a)


def _quantile(sorted_values: list[float], q: float) -> float:
    index = (len(sorted_values) - 1) * q
    i = math.floor(index)
    if i == len(sorted_values) - 1:
        return sorted_values[i]
    return sorted_values[i] + (sorted_values[i + 1] - sorted_values[i]) * (index - i)


class _Rng:
    """The same unsigned 32-bit PRNG as the browser SDK; not cryptographic."""

    def __init__(self, seed: int):
        self.state = seed

    def index(self, n: int) -> int:
        x = self.state
        x = (x ^ (x << 13)) & 0xFFFFFFFF
        x = x ^ (x >> 17)
        self.state = (x ^ (x << 5)) & 0xFFFFFFFF
        return math.floor((self.state / 4294967296) * n)


def _resample_options(repetitions, seed, n: int) -> tuple[int, int, _Rng]:
    reps = _integer(repetitions, 100, MAX_REPETITIONS)
    clean_seed = _integer(seed, 1, 0xFFFFFFFF)
    if reps * n > MAX_DRAWS:
        raise Invalid("RESOURCE_LIMIT")
    return reps, clean_seed, _Rng(clean_seed)


@register("bootstrap.mean")
def bootstrap_mean(values, repetitions=2000, seed=12345, alpha=0.05):
    """Percentile bootstrap confidence interval of an iid sample mean."""
    a = _vector(values)
    n = len(a)
    reps, clean_seed, rng = _resample_options(repetitions, seed, n)
    origin = nearby_origin(np.asarray(a))
    shifted = [v - origin for v in a]
    center = origin + math.fsum(shifted) / n
    draws = [math.fsum(shifted[rng.index(n)] for _ in range(n)) / n for _ in range(reps)]
    draw_mean = math.fsum(draws) / reps
    standard_error = scaled_sd(np.asarray(draws) - draw_mean, reps - 1)
    draws.sort()
    warnings = ["MONTE_CARLO_INTERVAL"]
    if min(a) == max(a):
        warnings.append("DEGENERATE_BOOTSTRAP")
    return dict(
        estimate=estimate("mean", center),
        confidenceInterval=interval(
            "mean",
            origin + _quantile(draws, alpha / 2),
            origin + _quantile(draws, 1 - alpha / 2),
            alpha,
            "percentile bootstrap",
        ),
        alpha=alpha,
        assumptions={"independentUnits": "unknown", "representativeSample": "unknown"},
        warnings=warnings,
        sampleSizes={"A": sizes(n)},
        options={"repetitions": reps, "seed": clean_seed},
        details={"bootstrapSE": standard_error},
    )


@register("permutation.mean")
def permutation_mean(
    group_a, group_b, repetitions=2000, seed=12345, alpha=0.05, alternative="two-sided"
):
    """Monte Carlo random-label test of difference in independent sample means."""
    a, b = _vector(group_a), _vector(group_b)
    na, nb = len(a), len(b)
    n = na + nb
    reps, clean_seed, rng = _resample_options(repetitions, seed, n)
    pooled = a + b
    # Translation removes an arbitrary common offset before comparisons.
    origin = nearby_origin(np.asarray(pooled))
    shifted = [x - origin for x in pooled]
    obs = _mean(shifted[:na]) - _mean(shifted[na:])
    extreme = 0
    for _ in range(reps):
        shuffled = shifted[:]
        for i in range(n - 1, 0, -1):
            j = rng.index(i + 1)
            shuffled[i], shuffled[j] = shuffled[j], shuffled[i]
        stat = _mean(shuffled[:na]) - _mean(shuffled[na:])
        # Floating-point tolerance includes values that are equal up to rounding.
        tolerance = 1e-12 * max(abs(obs), abs(stat))
        if alternative == "greater":
            include = stat >= obs - tolerance
        elif alternative == "less":
            include = stat <= obs + tolerance
        else:
            include = abs(stat) >= abs(obs) - tolerance
        extreme += int(include)

    return inference(
        "mean(A)-mean(B)",
        0,
        alternative,
        alpha,
        ["exchangeability", "independentUnits"],
        statistic=obs,
        pValue=(extreme + 1) / (reps + 1),
        estimate=estimate("mean(A)-mean(B)", obs),
        warnings=["MONTE_CARLO_PVALUE"],
        sampleSizes={"A": sizes(na), "B": sizes(nb)},
        options={"repetitions": reps, "seed": clean_seed, "alternative": alternative},
        details={"extremeCount": extreme, "resolution": 1 / (reps + 1)},
    )


@register("bayes.beta_binomial")
def beta_binomial(k, n, prior_a=1, prior_b=1, alpha=0.05):
    """Beta posterior for a Bernoulli probability given binomial counts."""
    # n=0 is a legitimate prior-only analysis.
    n = _integer(n, 0, MAX_COUNT, "INVALID_COUNTS")
    k = _integer(k, 0, n, "INVALID_COUNTS")
    pa, pb = real(prior_a), real(prior_b)
    if not (0.1 <= pa <= 10_000 and 0.1 <= pb <= 10_000):
        raise Invalid("INVALID_PARAMETERS")
    a, b = pa + k, pb + (n - k)
    concentration = a + b
    mean = a / concentration
    posterior_variance = mean * (1 - mean) / (concentration + 1)
    low = float(stats.beta.ppf(alpha / 2, a, b))
    high = float(stats.beta.isf(alpha / 2, a, b))
    warnings = ["CREDIBLE_INTERVAL_NOT_CONFIDENCE_INTERVAL"]
    if n == 0:
        warnings.append("PRIOR_ONLY")
    return dict(
        estimate=estimate("posterior mean", mean, "proportion"),
        confidenceInterval=interval(
            "probability", low, high, alpha, "equal-tailed Beta posterior"
        ),
        alpha=alpha,
        assumptions={"independentBernoulli": "unknown", "constantProbability": "unknown"},
        warnings=warnings,
        sampleSizes={"A": sizes(n)},
        options={"priorA": pa, "priorB": pb},
        details={
            "posteriorAlpha": a,
            "posteriorBeta": b,
            "posteriorVariance": posterior_variance,
            "predictiveSuccessProbability": mean,
        },
    )


@register("adjust.pvalues")
def adjust_pvalues(values, correction="holm", alpha=0.05):
    """Bonferroni, Holm or Benjamini–Hochberg stepwise p-value correction."""
    p = _vector(values, minimum=1)
    if any(not 0 <= x <= 1 for x in p):
        raise Invalid("INVALID_PROBABILITY")
    if correction in ("benjamini-hochberg", "fdr_bh"):
        correction = "bh"
    if correction not in ("holm", "bonferroni", "bh"):
        raise Invalid("INVALID_PARAMETERS")
    n = len(p)
    order = sorted(range(n), key=p.__getitem__)
    adjusted: list[float] = [0.0] * n
    if correction == "bonferroni":
        adjusted = [min(1.0, x * n) for x in p]
    elif correction == "holm":
        running = 0.0
        for i, idx in enumerate(order):
            running = max(running, p[idx] * (n - i))
            adjusted[idx] = min(1.0, running)
    else:
        running = 1.0
        for i in range(n - 1, -1, -1):
            idx = order[i]
            running = min(running, p[idx] * n / (i + 1))
            adjusted[idx] = running
    rejected = [x <= alpha for x in adjusted]
    rejected_count = sum(rejected)
    assumptions = {"validPValues": "unknown"}
    warnings = []
    if correction == "bh":
        assumptions["independenceOrPositiveDependence"] = "unknown"
        warnings = ["BH_DEPENDENCE_ASSUMPTION"]
    return dict(
        estimate=estimate("rejections", rejected_count, "tests"),
        alpha=alpha,
        assumptions=assumptions,
        warnings=warnings,
        sampleSizes={"A": sizes(n)},
        options={"correction": correction},
        details={
            "adjustedPValues": adjusted,
            "rejected": rejected,
            "rejectedCount": rejected_count,
        },
    )
