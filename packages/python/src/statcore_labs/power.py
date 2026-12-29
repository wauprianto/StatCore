"""Equal-size arms under the normal approximation."""

from math import ceil, sqrt

from scipy.stats import norm

from .core import Invalid, estimate, real, register


def plan(delta, s0, s1, target, alpha, alt, options):
    if not 0.5 < real(target) < 1 or alpha >= 0.5:
        raise Invalid("INVALID_PARAMETERS")
    if not delta or (alt == "less" and delta > 0) or (alt == "greater" and delta < 0):
        raise Invalid("INVALID_DIRECTION")
    critical = norm.isf(alpha / (2 if alt == "two-sided" else 1))
    n = ceil(((critical * s0 + norm.ppf(target) * s1) / abs(delta)) ** 2)
    if n > 2**52:
        raise Invalid("RESOURCE_LIMIT")
    n = max(2, n)
    return dict(
        estimate=estimate("sample size per arm", n, "observations"),
        alpha=alpha,
        assumptions={"independentGroups": "unknown", "normalApproximation": "unknown"},
        details=dict(total=2 * n, delta=delta),
        options=dict(targetPower=target, alternative=alt, **options),
    )


@register("power.means")
def means(delta, sd, *, power=0.8, alpha=0.05, alternative="two-sided"):
    if real(sd) <= 0:
        raise Invalid("INVALID_PARAMETERS")
    return plan(
        real(delta),
        sqrt(2) * sd,
        sqrt(2) * sd,
        power,
        alpha,
        alternative,
        dict(sd=sd, delta=delta),
    )


@register("power.proportions")
def proportions(p_a, p_b, *, power=0.8, alpha=0.05, alternative="two-sided"):
    if not (0 < real(p_a) < 1 and 0 < real(p_b) < 1):
        raise Invalid("INVALID_PROBABILITY")
    p = (p_a + p_b) / 2
    result = plan(
        p_a - p_b,
        sqrt(2 * p * (1 - p)),
        sqrt(p_a * (1 - p_a) + p_b * (1 - p_b)),
        power,
        alpha,
        alternative,
        dict(pA=p_a, pB=p_b),
    )
    if result["estimate"]["value"] * min(p_a, 1 - p_a, p_b, 1 - p_b) < 5:
        result["warnings"] = ["SMALL_EXPECTED_COUNT"]
    return result
