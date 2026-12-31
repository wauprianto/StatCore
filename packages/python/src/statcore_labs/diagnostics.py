"""Statistical diagnostics with explicitly limited inferential claims."""

import math

import numpy as np
from scipy import stats

from .core import Invalid, center_parts, nearby_origin, real, register, sizes

MAX_VALUES = 50000


def _bounded(value):
    value = real(value)
    if abs(value) > 1e100:
        raise Invalid("INVALID_INPUT_OR_RANGE")
    return value


def _array(values, minimum=2):
    if not isinstance(values, (list, tuple, np.ndarray)):
        raise Invalid("INVALID_SHAPE")
    if isinstance(values, np.ndarray) and values.ndim != 1:
        raise Invalid("INVALID_SHAPE")
    if len(values) > MAX_VALUES:
        raise Invalid("RESOURCE_LIMIT")
    if len(values) < minimum:
        raise Invalid("INSUFFICIENT_SAMPLE")
    if any(isinstance(v, (list, tuple, np.ndarray)) for v in values):
        raise Invalid("INVALID_SHAPE")
    return [_bounded(v) for v in values]


def _center(values):
    origin, offset, dev = center_parts(np.asarray(values))
    scale = float(np.max(np.abs(dev)))
    if scale <= 1e-13 * abs(origin + offset) or scale == 0:
        raise Invalid("DEGENERATE_VARIANCE")
    return (dev / scale).tolist()


def _skew_kurtosis(values):
    # Scale before forming moments: the test is location/scale invariant.
    a = _center(values)
    n = len(a)
    m2 = math.fsum(v**2 for v in a) / n
    skew = (math.fsum(v**3 for v in a) / n) / m2**1.5
    kurtosis = (math.fsum(v**4 for v in a) / n) / m2**2
    y = skew * math.sqrt((n + 1) * (n + 3) / (6 * (n - 2)))
    b2 = 3 * (n * n + 27 * n - 70) * (n + 1) * (n + 3) / ((n - 2) * (n + 5) * (n + 7) * (n + 9))
    w2 = -1 + math.sqrt(2 * (b2 - 1))
    # Continuous transform, including exactly zero sample skew.
    skew_z = math.asinh(y / math.sqrt(2 / (w2 - 1))) / math.sqrt(0.5 * math.log(w2))
    expected = 3 * (n - 1) / (n + 1)
    var = 24 * n * (n - 2) * (n - 3) / ((n + 1) ** 2 * (n + 3) * (n + 5))
    x = (kurtosis - expected) / math.sqrt(var)
    beta = (
        6
        * (n * n - 5 * n + 2)
        / ((n + 7) * (n + 9))
        * math.sqrt(6 * (n + 3) * (n + 5) / (n * (n - 2) * (n - 3)))
    )
    a_term = 6 + 8 / beta * (2 / beta + math.sqrt(1 + 4 / beta**2))
    denominator = 1 + x * math.sqrt(2 / (a_term - 4))
    if denominator == 0:
        raise Invalid("INVALID_INPUT_OR_RANGE")
    term = math.copysign(((1 - 2 / a_term) / abs(denominator)) ** (1 / 3), denominator)
    kurtosis_z = (1 - 2 / (9 * a_term) - term) / math.sqrt(2 / (9 * a_term))
    return skew_z, kurtosis_z


@register("diagnostics.normality")
def normality(values, alpha=0.05):
    a = _array(values, 20)
    skew_z, kurtosis_z = _skew_kurtosis(a)
    k2 = skew_z**2 + kurtosis_z**2
    return dict(
        hypothesis=dict(
            H0="population is normally distributed",
            H1="population is not normally distributed",
            alternative="greater",
        ),
        statistic=k2,
        df=2,
        pValue=math.exp(-k2 / 2),
        alpha=alpha,
        sampleSizes={"A": sizes(len(a))},
        assumptions=dict(independentUnits="unknown"),
        warnings=["NONREJECTION_DOES_NOT_PROVE_NORMALITY"],
        options=dict(method="D'Agostino-Pearson K2"),
        details=dict(skewZ=skew_z, kurtosisZ=kurtosis_z),
    )


@register("diagnostics.levene")
def levene(groups, alpha=0.05):
    if not isinstance(groups, (list, tuple)) or len(groups) < 2:
        raise Invalid("INVALID_SHAPE")
    if len(groups) > 30:
        raise Invalid("RESOURCE_LIMIT")
    arrays = [_array(g, 3) for g in groups]
    n, k = sum(len(g) for g in arrays), len(arrays)
    if n > MAX_VALUES:
        raise Invalid("RESOURCE_LIMIT")
    # Center each group before common scaling so large location offsets do
    # not erase small but representable within-group differences.
    shifted = [(np.asarray(g) - nearby_origin(np.asarray(g))).tolist() for g in arrays]
    medians = [_quantile(g, 0.5) for g in shifted]
    raw = [[abs(v - median) for v in g] for g, median in zip(shifted, medians, strict=True)]
    scale = max(v for g in raw for v in g)
    if scale == 0:
        raise Invalid("DEGENERATE_VARIANCE")
    deviations = [[v / scale for v in g] for g in raw]
    means = [math.fsum(g) / len(g) for g in deviations]
    grand = math.fsum(len(g) * m for g, m in zip(deviations, means, strict=True)) / n
    between = math.fsum(
        len(g) * (m - grand) ** 2 for g, m in zip(deviations, means, strict=True)
    )
    within = math.fsum((v - m) ** 2 for g, m in zip(deviations, means, strict=True) for v in g)
    if within <= 0:
        raise Invalid("DEGENERATE_VARIANCE")
    d1, d2 = k - 1, n - k
    f = (between / d1) / (within / d2)
    return dict(
        hypothesis=dict(
            H0="all group variances equal",
            H1="at least one group variance differs",
            alternative="greater",
        ),
        statistic=f,
        df=d2,
        pValue=float(stats.f.sf(f, d1, d2)),
        alpha=alpha,
        sampleSizes={f"G{i + 1}": sizes(len(g)) for i, g in enumerate(arrays)},
        assumptions=dict(independentUnits="unknown"),
        warnings=["NONREJECTION_DOES_NOT_PROVE_EQUAL_VARIANCE"],
        options=dict(center="median"),
        details=dict(dfBetween=d1, dfWithin=d2, center="median"),
    )


def _quantile(values, p):
    a = sorted(values)
    h = (len(a) - 1) * p
    i = int(h)
    return a[i] + (a[min(i + 1, len(a) - 1)] - a[i]) * (h - i)


@register("diagnostics.outliers")
def outliers(values):
    a = _array(values, 4)
    origin = nearby_origin(np.asarray(a))
    shifted = [v - origin for v in a]
    q1, q3 = _quantile(shifted, 0.25), _quantile(shifted, 0.75)
    iqr = q3 - q1
    low, high = q1 - 1.5 * iqr, q3 + 1.5 * iqr
    flags = [
        dict(index=i, value=v) for i, v in enumerate(a) if shifted[i] < low or shifted[i] > high
    ]
    warnings = ["OUTLIER_FLAGS_DO_NOT_JUSTIFY_REMOVAL"]
    if iqr == 0:
        warnings.append("ZERO_IQR")
    return dict(
        sampleSizes={"A": sizes(len(a))},
        warnings=warnings,
        options=dict(method="Tukey", multiplier=1.5, quantile="linear"),
        details=dict(
            q1=origin + q1,
            q3=origin + q3,
            iqr=iqr,
            lowerFence=origin + low,
            upperFence=origin + high,
            outliers=flags,
            count=len(flags),
        ),
    )


@register("diagnostics.vif")
def vif(x):
    if not isinstance(x, (list, tuple, np.ndarray)):
        raise Invalid("INVALID_SHAPE")
    if isinstance(x, np.ndarray) and x.ndim != 2:
        raise Invalid("INVALID_SHAPE")
    if len(x) == 0:
        raise Invalid("INVALID_SHAPE")
    if len(x) > 5000:
        raise Invalid("RESOURCE_LIMIT")
    if any(not isinstance(row, (list, tuple, np.ndarray)) for row in x):
        raise Invalid("INVALID_SHAPE")
    n, p = len(x), len(x[0])
    if any(len(row) > 20 for row in x):
        raise Invalid("RESOURCE_LIMIT")
    if any(len(row) != p for row in x):
        raise Invalid("INVALID_SHAPE")
    rows = [_array(row, 1) for row in x]
    if n <= p + 1:
        raise Invalid("INSUFFICIENT_SAMPLE")
    columns = [_center(list(col)) for col in zip(*rows, strict=True)]
    norms = [math.sqrt(math.fsum(t * t for t in col)) for col in columns]
    unit = np.asarray(
        [[v / norm for v in col] for col, norm in zip(columns, norms, strict=True)]
    ).T
    _, r = np.linalg.qr(unit, mode="reduced")
    diagonal = np.abs(np.diag(r))
    if np.min(diagonal) <= 1e-10 * np.max(diagonal):
        raise Invalid("DEGENERATE_VARIANCE")
    inv = np.linalg.solve(r, np.eye(p))
    vifs = np.maximum(1, np.sum(inv**2, axis=1))
    predictors = [
        dict(term=f"x{i + 1}", vif=float(v), tolerance=float(1 / v)) for i, v in enumerate(vifs)
    ]
    maximum = float(np.max(vifs))
    warnings = ["VIF_THRESHOLDS_ARE_HEURISTIC"]
    if maximum > 10:
        warnings.append("VIF_HIGH")
    return dict(
        sampleSizes={"A": sizes(n)},
        warnings=warnings,
        options=dict(centered=True, standardized=True),
        details=dict(predictors=predictors, maxVif=maximum),
    )
