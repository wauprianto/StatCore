import numpy as np
from scipy import stats

from .core import register, samples


@register("describe")
def describe(values, *, nan_policy="raise"):
    """Type 7 quartiles, Bessel sample variance and bias-corrected shape."""
    (a,), n = samples(values, nan_policy=nan_policy, minimum=1)
    q = np.quantile(a, [0, 0.25, 0.5, 0.75, 1], method="linear")
    distinct = q[0] != q[-1]
    return dict(
        sampleSizes=n,
        options=dict(nanPolicy=nan_policy, quantile="type7"),
        details=dict(
            count=len(a),
            missing=n["A"]["omitted"],
            mean=a.mean(),
            median=q[2],
            min=q[0],
            max=q[-1],
            q1=q[1],
            q3=q[3],
            iqr=q[3] - q[1],
            variance=a.var(),
            sd=a.std(),
            sampleVariance=a.var(ddof=1) if len(a) > 1 else None,
            sampleSd=a.std(ddof=1) if len(a) > 1 else None,
            skew=stats.skew(a, bias=False) if distinct and len(a) > 2 else None,
            excessKurtosis=stats.kurtosis(a, bias=False) if distinct and len(a) > 3 else None,
        ),
        warnings=[] if distinct and len(a) > 3 else ["UNDEFINED_MOMENTS_ARE_NULL"],
    )
