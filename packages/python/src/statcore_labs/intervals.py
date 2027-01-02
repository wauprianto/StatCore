from math import fsum, sqrt

from scipy import stats

from .core import Invalid, center_parts, count, estimate, interval, register, samples, scaled_sd


def t_bounds(label, mean, se, df, alpha, alt, *, parts=None):
    width = stats.t.isf(alpha / (2 if alt == "two-sided" else 1), df) * se
    origin, offset = parts if parts is not None else (0.0, mean)
    return interval(
        label,
        None if alt == "less" else fsum((origin, offset, -width)),
        None if alt == "greater" else fsum((origin, offset, width)),
        alpha,
        "Student t",
    )


@register("ci.mean")
def mean(values, *, alpha=0.05, nan_policy="raise"):
    (a,), ns = samples(values, nan_policy=nan_policy)
    origin, offset, dev = center_parts(a)
    avg = origin + offset
    s = scaled_sd(dev, len(a) - 1)
    se = s / sqrt(len(a))
    if s and not se:
        raise Invalid("INVALID_INPUT_OR_RANGE")
    ci = t_bounds("mean", avg, se, len(a) - 1, alpha, "two-sided", parts=(origin, offset))
    warnings = ["CONSTANT_SAMPLE"] if not s else []
    if s and (ci["low"] == avg or ci["high"] == avg):
        warnings.append("INTERVAL_ROUNDED_TO_ESTIMATE")
    return dict(
        estimate=estimate("mean", avg),
        df=len(a) - 1,
        sampleSizes=ns,
        alpha=alpha,
        confidenceInterval=ci,
        warnings=warnings,
        options=dict(nanPolicy=nan_policy),
        assumptions={"independent": "unknown", "normalMeans": "unknown"},
    )


def score(k, n, alpha, alt="two-sided"):
    # Compute in the lower half of the probability domain and reflect.
    # This preserves the complement for counts close to n and prevents
    # cancellation from producing an upper endpoint greater than 1.
    reflected = k > n - k
    successes = min(k, n - k)
    p, q = successes / n, (n - successes) / n
    z = stats.norm.isf(alpha / (2 if alt == "two-sided" else 1))
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * sqrt((p * q + z * z / (4 * n)) / n) / d
    low, high = c - h, c + h
    if reflected:
        low, high = 1 - high, 1 - low
    return interval(
        "proportion",
        0 if k == 0 or alt == "less" else max(0.0, min(1.0, low)),
        1 if k == n or alt == "greater" else max(0.0, min(1.0, high)),
        alpha,
        "Wilson",
    )


@register("ci.wilson")
def wilson(k, n, *, alpha=0.05):
    from .core import sizes

    k, n = count(k, n)
    return dict(
        estimate=estimate("proportion", k / n, "proportion"),
        alpha=alpha,
        sampleSizes={"A": sizes(n)},
        confidenceInterval=score(k, n, alpha),
        assumptions={"independentBernoulli": "unknown"},
    )
