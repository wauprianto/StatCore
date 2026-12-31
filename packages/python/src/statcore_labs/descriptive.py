import numpy as np
from scipy import stats

from .core import center_parts, checked_variance, register, samples, scaled_sd


@register("describe")
def describe(values, *, nan_policy="raise"):
    """Type 7 quartiles, Bessel sample variance and bias-corrected shape."""
    (a,), n = samples(values, nan_policy=nan_policy, minimum=1)
    origin, offset, dev = center_parts(a)
    mean = origin + offset
    q = np.quantile(a - origin, [0.25, 0.5, 0.75], method="linear")
    sd = scaled_sd(dev, len(a))
    sample_sd = scaled_sd(dev, len(a) - 1) if len(a) > 1 else None
    variance = checked_variance(sd)
    sample = checked_variance(sample_sd) if sample_sd is not None else None
    distinct = sd > 0
    standardized = dev / sd if distinct else dev
    return dict(
        sampleSizes=n,
        options=dict(nanPolicy=nan_policy, quantile="type7"),
        details=dict(
            count=len(a),
            missing=n["A"]["omitted"],
            mean=mean,
            median=origin + q[1],
            min=a.min(),
            max=a.max(),
            q1=origin + q[0],
            q3=origin + q[2],
            iqr=q[2] - q[0],
            variance=variance,
            sd=sd,
            sampleVariance=sample,
            sampleSd=sample_sd,
            skew=stats.skew(standardized, bias=False) if distinct and len(a) > 2 else None,
            excessKurtosis=stats.kurtosis(standardized, bias=False)
            if distinct and len(a) > 3
            else None,
        ),
        warnings=[] if distinct and len(a) > 3 else ["UNDEFINED_MOMENTS_ARE_NULL"],
    )
