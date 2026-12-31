"""Unpenalized binary probit and Poisson log-link GLMs. In-sample diagnostics."""

import math

import numpy as np
from scipy import special, stats

from .core import Invalid, estimate, register, sizes
from .regression import _coefficient_rows, _design, _inference, _qr


def _sat(y):
    if y == 0:
        return 0.0
    if y < 20:
        return y * math.log(y) - y - sum(math.log(j) for j in range(1, int(y) + 1))
    z = 1 / y
    return -0.5 * math.log(2 * math.pi * y) - z * (
        1 / 12 - z * z * (1 / 360 - z * z * (1 / 1260 - z * z / 1680))
    )


def _poisson_loss(y, mu):
    if y == 0:
        return float(mu)
    t = (y - mu) / mu
    if abs(t) < 1e-4:
        # deviance/2, Taylor series of (1+t)log(1+t)-t.
        return float(mu * t * t * (0.5 + t * (-1 / 6 + t * (1 / 12 + t * (-1 / 20 + t / 30)))))
    return max(0.0, float(y) * math.log(float(y) / float(mu)) - float(y) + float(mu))


def _values(a, y, b, probit):
    z = a @ b
    if np.max(np.abs(z)) > 30:
        raise Invalid("DEGENERATE_VARIANCE")
    if probit:
        sign = 2 * y - 1
        t = sign * z
        loss = -special.log_ndtr(t)
        pdf = np.exp(-z * z / 2) / math.sqrt(2 * math.pi)
        mills = np.exp(-t * t / 2 - 0.5 * math.log(2 * math.pi) + loss)
        w = mills * (mills + t)
        mu = special.ndtr(z)
        sf = special.ndtr(-z)
        residual = np.where(y == 1, sf, -mu)
        var = mu * sf
        expected = pdf * pdf / var
        score = sign * mills
    else:
        mu = np.exp(z)
        residual = y - mu
        loss = np.array([_poisson_loss(v, m) for v, m in zip(y, mu)])
        w = var = expected = mu
        score = residual
    return mu, residual, w, var, expected, score, loss


def _glm(x, y, alpha, probit):
    a, y, transform = _design(x, y)
    n, k = a.shape
    if probit:
        if not np.all((y == 0) | (y == 1)):
            raise Invalid("INVALID_PARAMETERS")
    elif not np.all((y >= 0) & (y <= 1e9) & (y == np.floor(y))):
        raise Invalid("INVALID_PARAMETERS")
    rate = y.mean()
    if rate == 0 or (probit and rate == 1):
        raise Invalid("DEGENERATE_VARIANCE")
    _qr(a, with_q=False)
    b = np.zeros(k)
    b[0] = stats.norm.ppf(rate) if probit else math.log(rate)
    for iteration in range(100):
        fit = _values(a, y, b, probit)
        loss = float(fit[-1].sum())
        _, r = _qr(a * np.sqrt(fit[2])[:, None], with_q=False)
        step = np.linalg.solve(r, np.linalg.solve(r.T, a.T @ fit[5]))
        if np.max(np.abs(step)) <= 1e-8:
            break
        accepted = False
        for j in range(25):
            c = b + step * 0.5**j
            if np.max(np.abs(c)) > 30:
                continue
            try:
                next_fit = _values(a, y, c, probit)
            except Invalid:
                continue
            if next_fit[-1].sum() <= loss + 1e-12 * max(1, n):
                b = c
                accepted = True
                break
        if not accepted:
            raise Invalid("DEGENERATE_VARIANCE")
    else:
        raise Invalid("DEGENERATE_VARIANCE")
    mu, res, w, var, expected, score, loss = _values(a, y, b, probit)
    _, r = _qr(a * np.sqrt(w)[:, None], with_q=False)
    q, _ = _qr(a * np.sqrt(expected)[:, None])
    se = np.sqrt(((transform @ np.linalg.solve(r, np.eye(k))) ** 2).sum(axis=1))
    null_loss = _values(
        a,
        y,
        np.array([stats.norm.ppf(rate) if probit else math.log(rate), *([0.0] * (k - 1))]),
        probit,
    )[-1].sum()
    sat_ll = 0.0 if probit else sum(_sat(v) for v in y)
    ll = sat_ll - float(loss.sum())
    null_ll = sat_ll - float(null_loss)
    lr = max(0.0, 2 * (float(null_loss) - float(loss.sum())))
    pearson = res / np.sqrt(var)
    phi = float(pearson @ pearson) / (n - k)
    warnings = []
    if probit and min(y.sum(), n - y.sum()) < 10 * k:
        warnings.append("LOW_EVENTS_PER_PARAMETER")
    if not probit and phi > 1.5:
        warnings.append("POISSON_OVERDISPERSION")
    details = dict(
        converged=True,
        modelDf=k - 1,
        residualDf=n - k,
        coefficients=_coefficient_rows(transform @ b, se, alpha),
        logLikelihood=ll,
        nullLogLikelihood=null_ll,
        deviance=2 * float(loss.sum()),
        nullDeviance=2 * float(null_loss),
        aic=2 * k - 2 * ll,
        bic=k * math.log(n) - 2 * ll,
        fitted=mu.tolist(),
        residuals=res.tolist(),
        pearsonResiduals=pearson.tolist(),
        devianceResiduals=(np.sign(res) * np.sqrt(2 * loss)).tolist(),
        leverage=np.clip((q * q).sum(axis=1), 0, 1).tolist(),
    )
    if probit:
        details["brierScore"] = float(res @ res) / n
    else:
        details.update(
            pearsonChiSquared=float(pearson @ pearson),
            dispersion=phi,
            rmse=math.sqrt(float(res @ res) / n),
        )
    assumptions = {"independentUnits": "unknown", "largeSampleApproximation": "unknown"}
    assumptions.update(
        linearProbit="unknown", binaryResponse="supported"
    ) if probit else assumptions.update(
        linearLogMean="unknown", countResponse="supported", equidispersion="unknown"
    )
    return dict(
        **_inference(lr, stats.chi2.sf(lr, k - 1), k - 1, alpha),
        estimate=estimate("McFadden R squared", max(0.0, 1 - ll / null_ll), "proportion"),
        sampleSizes={"A": sizes(n)},
        assumptions=assumptions,
        options={
            "intercept": True,
            "standardErrors": "Wald",
            "information": "observed" if probit else "expected",
        },
        warnings=warnings,
        details=details,
    )


@register("regression.probit")
def probit(x, y, alpha=0.05):
    return _glm(x, y, alpha, True)


@register("regression.poisson")
def poisson(x, y, alpha=0.05):
    return _glm(x, y, alpha, False)
