from scipy import stats

from .core import Invalid, count, estimate, real, register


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
    value = getattr(rv, operation)(x)
    return dict(
        estimate=estimate(operation, value, "scalar"),
        options=dict(
            family=family, operation=operation, x=x, df=df, n=n, p=p, loc=loc, scale=scale
        ),
        warnings=["TAIL_ZERO_CHECK_SUPPORT_OR_PRECISION"]
        if value == 0 and operation in ("sf", "cdf")
        else [],
    )
