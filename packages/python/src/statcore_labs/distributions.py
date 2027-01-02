import math

from scipy import stats

from .core import Invalid, count, estimate, real, register

MIN_CHI2_TAIL_DF = 1e-300


def _probability(value):
    if not math.isfinite(value) or not 0 <= value <= 1:
        raise Invalid("INVALID_INPUT_OR_RANGE")
    return value


@register("distribution")
def evaluate(family, operation, x, *, df=None, n=None, p=None, loc=0, scale=1):
    """Evaluate a scalar PDF/PMF, CDF, quantile or survival function."""
    x = real(x)
    loc, scale = real(loc), real(scale)
    if family == "normal" and scale > 0 and df is n is p is None:
        rv = stats.norm(loc, scale)
    elif (
        family in ("t", "chi2") and n is p is None and loc == 0 and scale == 1 and real(df) > 0
    ):
        rv = (stats.t if family == "t" else stats.chi2)(df)
    elif family == "binomial" and df is None and loc == 0 and scale == 1 and 0 <= real(p) <= 1:
        count(0, n)
        rv = stats.binom(n, p)
    else:
        raise Invalid("INVALID_PARAMETERS")
    if operation not in ("cdf", "sf", "logsf", "pmf" if family == "binomial" else "pdf", "ppf"):
        raise Invalid("INVALID_OPERATION")
    if operation == "ppf" and not 0 < x < 1:
        raise Invalid("INVALID_PROBABILITY")
    if family == "chi2" and operation in ("cdf", "sf", "logsf"):
        # The gamma-shape and argument divisions can erase subnormal inputs.
        # Use the directly evaluated upper tail, not 1 - raw CDF; SciPy's
        # lower incomplete gamma may round above one for small positive df.
        if df < MIN_CHI2_TAIL_DF or (x > 0 and x / 2 == 0):
            raise Invalid("INVALID_INPUT_OR_RANGE")
        upper = _probability(float(rv.sf(x)))
        if operation == "sf":
            value = upper
        elif operation == "cdf":
            value = 1 - upper if upper < 0.5 else rv.cdf(x)
        elif upper > 0:
            value = (
                math.log1p(-_probability(float(rv.cdf(x)))) if upper >= 0.5 else math.log(upper)
            )
        else:
            # Do not turn an underflowed probability into a finite log tail.
            raise Invalid("INVALID_INPUT_OR_RANGE")
    else:
        value = getattr(rv, operation)(x)
    if operation in ("cdf", "sf", "pmf"):
        value = _probability(float(value))
    elif operation == "logsf" and (not math.isfinite(value) or value > 0):
        raise Invalid("INVALID_INPUT_OR_RANGE")
    return dict(
        estimate=estimate(operation, value, "scalar"),
        options=dict(
            family=family, operation=operation, x=x, df=df, n=n, p=p, loc=loc, scale=scale
        ),
        warnings=["TAIL_ZERO_CHECK_SUPPORT_OR_PRECISION"]
        if value == 0 and operation in ("sf", "cdf")
        else [],
    )
