"""Common result contract, validation and stable failure codes."""

import json
import math
from functools import wraps
from inspect import signature
from numbers import Integral, Real

import numpy as np
import scipy

VERSION = "1.2.0"
METHODS: dict = {}


class Invalid(ValueError):
    pass


class Result(dict):
    def to_json(self) -> str:
        return json.dumps(self, allow_nan=False, ensure_ascii=False)

    def summary(self, locale="en") -> str:
        if self["error"]:
            return self["error"]["code"]
        ind = locale == "id"
        parts = [self["method"]]
        if self["hypothesis"]:
            hyp = self["hypothesis"]
            parts.append(f"H0: {hyp['H0']} | H1: {hyp['H1']}")
            reject = self["decision"] == "reject"
            verdict = (
                ("Tolak H0" if reject else "Gagal menolak H0")
                if ind
                else ("Reject H0" if reject else "Fail to reject H0")
            )
            p = self["pValue"]
            parts.append(
                f"p = {p:.8g}, α = {self['alpha']:g} — {verdict}"
                if p
                else f"p < machine precision — {verdict}"
            )
            parts.append(
                "Periksa asumsi dan besarnya efek."
                if ind
                else "Check assumptions and effect magnitude."
            )
        if self["estimate"]:
            est = self["estimate"]
            parts.append(f"{est['estimand']} = {est['value']:.8g}")
        if self["confidenceInterval"]:
            ci = self["confidenceInterval"]
            interval_label = (
                "credible interval" if self["method"].startswith("bayes.") else "CI"
            )
            if ind and self["method"].startswith("bayes."):
                interval_label = "interval kredibel"
            parts.append(
                f"{ci['level']:.3%} {interval_label} [{ci['low'] if ci['low'] is not None else '-∞'}, {ci['high'] if ci['high'] is not None else '+∞'}]"
            )
        if self["details"]:
            parts.append(json.dumps(self["details"], ensure_ascii=False))
        return "\n".join(parts + self["warnings"])


def envelope(method, code=None, **data):
    out = Result(
        schemaVersion="1.0",
        method=method,
        status="ok",
        hypothesis=None,
        statistic=None,
        pValue=None,
        df=None,
        estimate=None,
        confidenceInterval=None,
        effectSize=None,
        alpha=None,
        decision="not_applicable",
        sampleSizes={},
        assumptions={},
        warnings=[],
        options={},
        details={},
        error=None,
        provenance={
            "sdk": VERSION,
            "numpy": np.__version__,
            "scipy": scipy.__version__,
            "reference": "docs/methods.md",
        },
    )
    if code:
        out.update(
            status="unsupported" if code == "UNSUPPORTED_METHOD" else "invalid",
            error={"code": code, "message": code.replace("_", " ").lower()},
        )
    out.update(data)
    if out["pValue"] is not None:
        out["decision"] = "reject" if out["pValue"] <= out["alpha"] else "fail_to_reject"
        if out["pValue"] == 0:
            out["warnings"].append("P_ZERO_CHECK_PRECISION_OR_BOUNDARY")
    return out


def plain(x):
    if isinstance(x, dict):
        return {k: plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    if isinstance(x, np.generic):
        return x.item()
    return x


def register(name):
    def decorate(fn):
        sig = signature(fn)

        @wraps(fn)
        def run(*args, **kwargs):
            try:
                bound = sig.bind(*args, **kwargs)
                bound.apply_defaults()
                params = bound.arguments
                if "alpha" in params:
                    check_alpha(params["alpha"])
                if params.get("alternative", "two-sided") not in (
                    "two-sided",
                    "less",
                    "greater",
                ):
                    raise Invalid("INVALID_ALTERNATIVE")
                with np.errstate(over="raise", invalid="raise", divide="raise"):
                    result = envelope(name, **plain(fn(*args, **kwargs)))
                result.to_json()
                return result
            except Invalid as exc:
                return envelope(name, str(exc))
            except (ArithmeticError, ValueError, TypeError):
                return envelope(name, "INVALID_INPUT_OR_RANGE")

        METHODS[name] = run
        return run

    return decorate


def analyze(method, **kwargs):
    if not isinstance(method, str) or method not in METHODS:
        return envelope("unknown", "UNSUPPORTED_METHOD")
    return METHODS[method](**kwargs)


def real(value):
    if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value):
        raise Invalid("NONFINITE_VALUE")
    return float(value)


def check_alpha(alpha):
    if not 0 < real(alpha) < 1 or 1 - alpha == 1:
        raise Invalid("INVALID_ALPHA")


def count(k, n):
    if (
        any(isinstance(v, bool) or not isinstance(v, Integral) for v in (k, n))
        or not 0 <= k <= n
        or n < 1
        or n > 2**53 - 1
    ):
        raise Invalid("INVALID_COUNTS")
    return int(k), int(n)


def samples(*groups, paired=False, nan_policy="raise", minimum=2):
    if nan_policy not in ("raise", "omit"):
        raise Invalid("INVALID_POLICY")
    arrays = []
    for data in groups:
        if not isinstance(data, (list, tuple, np.ndarray)) or np.ndim(data) != 1:
            raise Invalid("INVALID_SHAPE")
        if len(data) > 1_000_000:
            raise Invalid("RESOURCE_LIMIT")
        if any(
            x is not None and (isinstance(x, bool) or not isinstance(x, Real)) for x in data
        ):
            raise Invalid("INVALID_INPUT_OR_RANGE")
        a = np.asarray(data, dtype=float)
        if np.isinf(a).any() or (nan_policy == "raise" and np.isnan(a).any()):
            raise Invalid("NONFINITE_VALUE")
        arrays.append(a)
    if paired and len(arrays[0]) != len(arrays[1]):
        raise Invalid("LENGTH_MISMATCH")
    masks = [np.isfinite(a) for a in arrays]
    if paired:
        masks = [masks[0] & masks[1]] * 2
    good = [a[m] for a, m in zip(arrays, masks)]
    if any(len(a) < minimum for a in good):
        raise Invalid("INSUFFICIENT_SAMPLE")
    return good, {label: sizes(len(a), len(b)) for label, a, b in zip("AB", arrays, good)}


def nearby_origin(a):
    origin = float(a[0])
    if max(abs(float(a.min()) - origin), abs(float(a.max()) - origin)) > abs(origin) / 2:
        return 0.0
    return origin


def center_parts(a):
    """Retain origin and offset separately until contrasts have been formed."""
    origin = nearby_origin(a)
    shifted = a - origin
    avg = math.fsum(shifted) / len(a)
    return origin, avg, shifted - avg


def centered(a):
    origin, avg, dev = center_parts(a)
    return origin + avg, dev


def mean_contrast(a, b):
    """Difference of two split means, without rounding either absolute mean first."""
    return math.fsum((a[0], -b[0], a[1], -b[1]))


def scaled_sd(dev, df):
    scale = float(np.max(np.abs(dev)))
    if scale == 0:
        return 0.0
    normalized = dev / scale
    sd = scale * math.sqrt(math.fsum(normalized * normalized) / df)
    if not math.isfinite(sd) or sd == 0:
        raise Invalid("INVALID_INPUT_OR_RANGE")
    return sd


def checked_variance(sd):
    variance = sd * sd
    # Subnormal variance cannot reliably represent the squared scale; fail
    # explicitly rather than silently reporting a constant or inaccurate sample.
    if sd and (not math.isfinite(variance) or variance < np.finfo(float).tiny):
        raise Invalid("INVALID_INPUT_OR_RANGE")
    return variance


def sample_moments(a):
    origin, avg, dev = center_parts(a)
    return origin + avg, checked_variance(scaled_sd(dev, len(a) - 1))


def sizes(n, m=None):
    m = n if m is None else m
    return dict(original=n, included=m, omitted=n - m)


def estimate(name, value, unit="data"):
    return dict(estimand=name, value=value, unit=unit)


def interval(name, low, high, alpha, method):
    return dict(
        estimand=name,
        low=low,
        high=high,
        level=1 - alpha,
        method=method,
        bound="upper" if low is None else "lower" if high is None else "both",
    )


def inference(name, null, alt, alpha, assumptions, **fields):
    sign = {"two-sided": "≠", "less": "<", "greater": ">"}[alt]
    return dict(
        hypothesis=dict(H0=f"{name} = {null}", H1=f"{name} {sign} {null}", alternative=alt),
        alpha=alpha,
        assumptions=dict.fromkeys(assumptions, "unknown"),
        **fields,
    )
