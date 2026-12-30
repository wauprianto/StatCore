"""Multiple ordinary least squares and binary logistic regression.

An intercept is fitted automatically. Predictors are centered and scaled
internally; public coefficients, standard errors and intervals are in the
original feature units. Diagnostics are in-sample, not validation metrics.
"""

import math

import numpy as np
from scipy import stats

from .core import Invalid, estimate, real, register, sizes

MAX_ROWS = 5_000
MAX_PREDICTORS = 20
RANK_TOL = 1e-10
CONVERGENCE_TOL = 1e-8
MAX_ITERATIONS = 100


def _design(x, y):
    if (
        not isinstance(x, (list, tuple, np.ndarray))
        or len(x) < 1
        or not isinstance(y, (list, tuple, np.ndarray))
    ):
        raise Invalid("INVALID_SHAPE")
    if isinstance(x, np.ndarray) and x.ndim != 2:
        raise Invalid("INVALID_SHAPE")
    if isinstance(y, np.ndarray) and y.ndim != 1:
        raise Invalid("INVALID_SHAPE")
    if not isinstance(x[0], (list, tuple, np.ndarray)) or len(x[0]) < 1:
        raise Invalid("INVALID_SHAPE")
    n, p = len(x), len(x[0])
    if n > MAX_ROWS or p > MAX_PREDICTORS:
        raise Invalid("RESOURCE_LIMIT")
    if any(
        not isinstance(row, (list, tuple, np.ndarray))
        or (isinstance(row, np.ndarray) and row.ndim != 1)
        or len(row) != p
        for row in x
    ) or any(isinstance(v, (list, tuple, np.ndarray)) for v in y):
        raise Invalid("INVALID_SHAPE")
    if n != len(y):
        raise Invalid("LENGTH_MISMATCH")
    if n <= p + 1:
        raise Invalid("INSUFFICIENT_SAMPLE")
    a = np.array([[real(v) for v in row] for row in x], dtype=float)
    b = np.array([real(v) for v in y], dtype=float)
    # Conservative finite arithmetic bound, applied identically in both SDKs.
    if np.max(np.abs(a)) > 1e100 or np.max(np.abs(b)) > 1e100:
        raise Invalid("INVALID_INPUT_OR_RANGE")
    means = a.mean(axis=0)
    centered = a - means
    scales = np.sqrt((centered * centered).mean(axis=0))
    if np.any(scales == 0):
        raise Invalid("DEGENERATE_VARIANCE")
    if np.any(scales < 1e-13 * np.abs(means)):
        raise Invalid("NEAR_CONSTANT")
    design = np.column_stack((np.ones(n), centered / scales))
    transform = np.diag(np.concatenate((np.ones(1), 1 / scales)))
    transform[0, 1:] = -means / scales
    return design, b, transform


def _qr(a, *, with_q=True):
    if with_q:
        q, r = np.linalg.qr(a, mode="reduced")
    else:
        q, r = None, np.asarray(np.linalg.qr(a, mode="r"))
    diagonals = np.abs(np.diag(r))
    if np.min(diagonals) <= RANK_TOL * np.max(diagonals):
        raise Invalid("DEGENERATE_VARIANCE")
    return q, r


def _coefficient_rows(coefficients, se, alpha, df=None):
    critical = stats.norm.isf(alpha / 2) if df is None else stats.t.isf(alpha / 2, df)
    rows = []
    if np.any(se <= 0):
        raise Invalid("DEGENERATE_VARIANCE")
    for j, (coef, err) in enumerate(zip(coefficients, se, strict=True)):
        statistic = coef / err
        tail = stats.norm.sf(abs(statistic)) if df is None else stats.t.sf(abs(statistic), df)
        rows.append(
            dict(
                term="intercept" if j == 0 else f"x{j}",
                estimate=coef,
                se=err,
                statistic=statistic,
                pValue=2 * tail,
                ciLow=coef - critical * err,
                ciHigh=coef + critical * err,
            )
        )
    return rows


def _inference(statistic, p_value, df, alpha):
    return dict(
        statistic=statistic,
        pValue=p_value,
        df=df,
        alpha=alpha,
        hypothesis=dict(
            H0="all predictor coefficients = 0",
            H1="at least one predictor coefficient ≠ 0",
            alternative="greater",
        ),
    )


@register("regression.linear")
def linear(x, y, alpha=0.05):
    """Fit a full-rank OLS model with classical (not robust) standard errors."""
    design, response, transform = _design(x, y)
    n, k = design.shape
    df = n - k
    mean = response.mean()
    centered = response - mean
    sst = float(centered @ centered)
    if sst == 0:
        raise Invalid("DEGENERATE_VARIANCE")
    if math.sqrt(sst / n) < 1e-13 * abs(mean):
        raise Invalid("NEAR_CONSTANT")
    q, r = _qr(design)
    gamma = np.linalg.solve(r, q.T @ centered)
    prediction_centered = design @ gamma
    residual = centered - prediction_centered
    sse = float(residual @ residual)
    # Perfect or numerically exact fits cannot support classical t/F inference.
    if sse <= sst * 1e-24:
        raise Invalid("DEGENERATE_VARIANCE")
    mse = sse / df
    fitted = mean + prediction_centered
    coefficients = transform @ gamma
    coefficients[0] += mean
    inv_r = np.linalg.solve(r, np.eye(k))
    cov_factor = transform @ inv_r
    standard_errors = np.sqrt(mse * (cov_factor * cov_factor).sum(axis=1))
    h = np.clip((q * q).sum(axis=1), 0, 1)
    standardized = []
    cooks = []
    warnings = []
    for e, leverage in zip(residual, h, strict=True):
        rem = 1 - leverage
        standardized.append(e / math.sqrt(mse * rem) if rem > 1e-12 else None)
        cooks.append(e * e * leverage / (k * mse * rem * rem) if rem > 1e-12 else None)
    if any(v is None for v in standardized):
        warnings.append("HIGH_LEVERAGE_DIAGNOSTIC_UNDEFINED")
    r2 = max(0.0, min(1.0, 1 - sse / sst))
    f = (max(0.0, sst - sse) / (k - 1)) / mse
    return dict(
        **_inference(f, stats.f.sf(f, k - 1, df), df, alpha),
        estimate=estimate("R squared", r2, "proportion"),
        sampleSizes={"A": sizes(n)},
        assumptions=dict.fromkeys(
            ("independentErrors", "linearMean", "homoskedasticErrors", "normalErrors"),
            "unknown",
        ),
        options={"intercept": True, "standardErrors": "classical"},
        warnings=warnings,
        details=dict(
            modelDf=k - 1,
            residualDf=df,
            coefficients=_coefficient_rows(coefficients, standard_errors, alpha, df),
            adjustedR2=1 - (1 - r2) * (n - 1) / df,
            sse=sse,
            sst=sst,
            rmse=math.sqrt(sse / n),
            residualStandardError=math.sqrt(mse),
            fitted=fitted.tolist(),
            residuals=residual.tolist(),
            leverage=h.tolist(),
            standardizedResiduals=standardized,
            cooksDistance=cooks,
            varianceInflationFactors=(n * (inv_r * inv_r).sum(axis=1)[1:]).tolist(),
            durbinWatson=float(np.dot(np.diff(residual), np.diff(residual))) / sse,
        ),
    )


@register("regression.linear_hc3")
def linear_hc3(x, y, alpha=0.05):
    """Fit OLS with HC3 sandwich errors and residual-df t/F approximations."""
    design, response, transform = _design(x, y)
    n, k = design.shape
    df = n - k
    mean = response.mean()
    centered = response - mean
    sst = float(centered @ centered)
    if sst == 0:
        raise Invalid("DEGENERATE_VARIANCE")
    if math.sqrt(sst / n) < 1e-13 * abs(mean):
        raise Invalid("NEAR_CONSTANT")
    q, r = _qr(design)
    gamma = np.linalg.solve(r, q.T @ centered)
    prediction_centered = design @ gamma
    residual = centered - prediction_centered
    sse = float(residual @ residual)
    # Perfect or numerically exact fits cannot support classical t/F inference.
    if sse <= sst * 1e-24:
        raise Invalid("DEGENERATE_VARIANCE")
    mse = sse / df
    fitted = mean + prediction_centered
    coefficients = transform @ gamma
    coefficients[0] += mean
    inv_r = np.linalg.solve(r, np.eye(k))
    h = np.clip((q * q).sum(axis=1), 0, 1)
    if np.any(1 - h <= 1e-12):
        raise Invalid("DEGENERATE_VARIANCE")
    # C @ C.T = HC3 covariance in standardized predictor units.
    # Form its square-root factor directly; do not square the conditioning.
    factor = inv_r @ (q * (residual / (1 - h))[:, None]).T
    scale = float(np.max(np.abs(factor)))
    if scale == 0 or not math.isfinite(scale):
        raise Invalid("DEGENERATE_VARIANCE")
    # Full covariance must be estimable. Fail closed if numerically singular.
    _qr((factor / scale).T, with_q=False)
    original_factor = transform @ factor
    standard_errors = np.sqrt((original_factor * original_factor).sum(axis=1))
    # Joint Wald F test of slopes is invariant to predictor scaling.
    # Solve against the covariance square-root instead of inverting covariance.
    _, robust_r = _qr((factor[1:] / scale).T, with_q=False)
    z = np.linalg.solve(robust_r.T, gamma[1:] / scale)
    robust_f = float(z @ z) / (k - 1)
    standardized = []
    cooks = []
    warnings = ["HC3_NOT_CLUSTER_ROBUST"]
    if n < 50 or df < 20:
        warnings.append("HC3_SMALL_SAMPLE_APPROXIMATION")
    if np.max(h) > 0.5:
        warnings.append("HC3_HIGH_LEVERAGE")
    for e, leverage in zip(residual, h, strict=True):
        rem = 1 - leverage
        standardized.append(e / math.sqrt(mse * rem) if rem > 1e-12 else None)
        cooks.append(e * e * leverage / (k * mse * rem * rem) if rem > 1e-12 else None)
    if any(v is None for v in standardized):
        warnings.append("HIGH_LEVERAGE_DIAGNOSTIC_UNDEFINED")
    r2 = max(0.0, min(1.0, 1 - sse / sst))
    return dict(
        **_inference(robust_f, stats.f.sf(robust_f, k - 1, df), df, alpha),
        estimate=estimate("R squared", r2, "proportion"),
        sampleSizes={"A": sizes(n)},
        assumptions=dict.fromkeys(
            ("independentErrors", "linearMean", "largeSampleApproximation"),
            "unknown",
        ),
        options={
            "intercept": True,
            "standardErrors": "HC3",
            "coefficientInference": "t",
            "modelInference": "Wald F",
        },
        warnings=warnings,
        details=dict(
            modelDf=k - 1,
            residualDf=df,
            coefficients=_coefficient_rows(coefficients, standard_errors, alpha, df),
            adjustedR2=1 - (1 - r2) * (n - 1) / df,
            sse=sse,
            sst=sst,
            rmse=math.sqrt(sse / n),
            residualStandardError=math.sqrt(mse),
            fitted=fitted.tolist(),
            residuals=residual.tolist(),
            leverage=h.tolist(),
            standardizedResiduals=standardized,
            cooksDistance=cooks,
            varianceInflationFactors=(n * (inv_r * inv_r).sum(axis=1)[1:]).tolist(),
            durbinWatson=float(np.dot(np.diff(residual), np.diff(residual))) / sse,
        ),
    )


def _logistic_values(a, y, beta):
    z = a @ beta
    abs_z = np.abs(z)
    t = np.exp(-abs_z)
    p = np.where(z >= 0, 1 / (1 + t), t / (1 + t))
    w = t / ((1 + t) * (1 + t))
    # Stable residual and log-likelihood when p rounds to 1 or 0.
    positive_residual = np.where(z >= 0, t / (1 + t), 1 / (1 + t))
    residual = np.where(y == 1, positive_residual, -p)
    s = (1 - 2 * y) * z
    ll = -float(np.sum(np.maximum(s, 0) + np.log1p(t)))
    return z, p, w, residual, ll


def _logistic_fit(design, y):
    n, k = design.shape
    beta = np.zeros(k)
    rate = y.mean()
    beta[0] = math.log(rate / (1 - rate))
    for _ in range(MAX_ITERATIONS):
        _, _, w, residual, ll = _logistic_values(design, y, beta)
        _, r = _qr(design * np.sqrt(w)[:, None], with_q=False)
        grad = design.T @ residual
        step = np.linalg.solve(r, np.linalg.solve(r.T, grad))
        if np.max(np.abs(step)) <= CONVERGENCE_TOL:
            return beta
        accepted = False
        for j in range(25):
            candidate = beta + step * (0.5**j)
            if np.max(np.abs(candidate)) > 30:
                continue
            *_, next_ll = _logistic_values(design, y, candidate)
            if next_ll >= ll - 1e-12 * max(1, n):
                beta = candidate
                accepted = True
                break
        if not accepted:
            break
    # No finite, reliable unpenalized solution: e.g. complete/quasi separation.
    raise Invalid("DEGENERATE_VARIANCE")


@register("regression.logistic")
def logistic(x, y, alpha=0.05):
    """Fit binary, unpenalized maximum-likelihood logistic regression."""
    design, response, transform = _design(x, y)
    n, k = design.shape
    if not np.all((response == 0) | (response == 1)):
        raise Invalid("INVALID_PARAMETERS")
    rate = response.mean()
    if rate == 0 or rate == 1:
        raise Invalid("DEGENERATE_VARIANCE")
    # Check design rank independent of the fitted weights.
    _qr(design, with_q=False)
    gamma = _logistic_fit(design, response)
    z, p, w, residual, ll = _logistic_values(design, response, gamma)
    q, r = _qr(design * np.sqrt(w)[:, None])
    inv_r = np.linalg.solve(r, np.eye(k))
    cov_factor = transform @ inv_r
    coefficients = transform @ gamma
    se = np.sqrt((cov_factor * cov_factor).sum(axis=1))
    null_ll = n * (rate * math.log(rate) + (1 - rate) * math.log1p(-rate))
    likelihood_ratio = max(0.0, 2 * (ll - null_ll))
    r2 = max(0.0, 1 - ll / null_ll)
    s = (1 - 2 * response) * z
    deviance_residuals = np.sign(residual) * np.sqrt(
        2 * (np.maximum(s, 0) + np.log1p(np.exp(-np.abs(z))))
    )
    h = np.clip((q * q).sum(axis=1), 0, 1)
    warnings = (
        ["LOW_EVENTS_PER_PARAMETER"] if min(response.sum(), n - response.sum()) < 10 * k else []
    )
    return dict(
        **_inference(likelihood_ratio, stats.chi2.sf(likelihood_ratio, k - 1), k - 1, alpha),
        estimate=estimate("McFadden R squared", r2, "proportion"),
        sampleSizes={"A": sizes(n)},
        assumptions=dict(
            independentUnits="unknown",
            linearLogit="unknown",
            binaryResponse="supported",
            largeSampleApproximation="unknown",
        ),
        options={"intercept": True, "standardErrors": "Wald"},
        warnings=warnings,
        details=dict(
            converged=True,
            modelDf=k - 1,
            coefficients=_coefficient_rows(coefficients, se, alpha),
            logLikelihood=ll,
            nullLogLikelihood=null_ll,
            deviance=-2 * ll,
            nullDeviance=-2 * null_ll,
            aic=2 * k - 2 * ll,
            bic=k * math.log(n) - 2 * ll,
            brierScore=float(residual @ residual) / n,
            fitted=p.tolist(),
            residuals=residual.tolist(),
            pearsonResiduals=(residual / np.sqrt(w)).tolist(),
            devianceResiduals=deviance_residuals.tolist(),
            leverage=h.tolist(),
        ),
    )
