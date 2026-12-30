from math import sqrt

from scipy import stats

from .core import count, estimate, interval, register, sample_moments, samples


def t_bounds(label, mean, se, df, alpha, alt):
    width = stats.t.isf(alpha / (2 if alt == "two-sided" else 1), df) * se
    return interval(
        label,
        None if alt == "less" else mean - width,
        None if alt == "greater" else mean + width,
        alpha,
        "Student t",
    )


@register("ci.mean")
def mean(values, *, alpha=0.05, nan_policy="raise"):
    (a,), ns = samples(values, nan_policy=nan_policy)
    avg, variance = sample_moments(a)
    s = sqrt(variance)
    return dict(
        estimate=estimate("mean", avg),
        df=len(a) - 1,
        sampleSizes=ns,
        alpha=alpha,
        confidenceInterval=t_bounds(
            "mean", avg, s / sqrt(len(a)), len(a) - 1, alpha, "two-sided"
        ),
        warnings=["CONSTANT_SAMPLE"] if not s else [],
        options=dict(nanPolicy=nan_policy),
        assumptions={"independent": "unknown", "normalMeans": "unknown"},
    )


def score(k, n, alpha, alt="two-sided"):
    p = k / n
    z = stats.norm.isf(alpha / (2 if alt == "two-sided" else 1))
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * sqrt((p * (1 - p) + z * z / (4 * n)) / n) / d
    return interval(
        "proportion",
        0 if k == 0 or alt == "less" else c - h,
        1 if k == n or alt == "greater" else c + h,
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
