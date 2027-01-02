"""Independent phase-three references, using direct analytic formulas and score roots."""

import json
import math
import os
import subprocess
from pathlib import Path

import numpy as np
from scipy import optimize, special, stats

rng = np.random.default_rng(971105)
ROOT = Path(__file__).resolve().parents[1]
cases = []
refs = []


def add(method, params, values=None, invalid=None):
    cases.append({"method": method, "params": params})
    refs.append((values or {}, invalid))


def data(x, y):
    return {"x": x.tolist(), "y": y.tolist()}


def coefficient_ref(beta, se, alpha, df=None):
    d = {}
    law = stats.norm if df is None else stats.t(df)
    crit = law.isf(alpha / 2)
    for j, (b, s) in enumerate(zip(beta, se)):
        root = f"details.coefficients.{j}."
        d.update(
            {
                root + "estimate": float(b),
                root + "se": float(s),
                root + "statistic": float(b / s),
                root + "pValue": float(2 * law.sf(abs(b / s))),
                root + "ciLow": float(b - crit * s),
                root + "ciHigh": float(b + crit * s),
            }
        )
    return d


def glm_reference(x, y, kind, alpha):
    a = np.column_stack([np.ones(len(y)), x])
    n, k = a.shape
    rate = y.mean()
    sign = 2 * y - 1
    if kind == "logistic":

        def f(b):
            eta = a @ b
            mu = special.expit(eta)
            w = special.expit(eta) * special.expit(-eta)
            return mu, a.T @ (y - mu), w, w, -np.logaddexp(0, -sign * eta).sum()

        null = math.log(rate / (1 - rate))
    elif kind == "probit":

        def f(b):
            eta = a @ b
            z = sign * eta
            mu = stats.norm.cdf(eta)
            logcdf = special.log_ndtr(z)
            ratio = np.exp(stats.norm.logpdf(z) - logcdf)
            return (
                mu,
                a.T @ (sign * ratio),
                ratio * (ratio + z),
                np.exp(
                    2 * stats.norm.logpdf(eta) - special.log_ndtr(eta) - special.log_ndtr(-eta)
                ),
                logcdf.sum(),
            )

        null = stats.norm.ppf(rate)
    elif kind == "poisson":

        def f(b):
            eta = a @ b
            mu = np.exp(eta)
            return (
                mu,
                a.T @ (y - mu),
                mu,
                mu,
                (y * eta - mu - special.gammaln(y + 1)).sum(),
            )

        null = math.log(rate)
    b0 = np.r_[null, np.zeros(k - 1)]
    # Independent root solver (hybr), directly in original predictor units.
    fit = optimize.root(lambda b: f(b)[1], b0, jac=lambda b: -(a.T * f(b)[2]) @ a, tol=1e-11)
    beta = fit.x
    mu, grad, w, expected, ll = f(beta)
    assert np.max(np.abs(grad)) < 2e-7 and np.all(np.isfinite(beta)), (
        kind,
        fit.message,
        grad,
    )
    cov = np.linalg.inv((a.T * w) @ a)
    se = np.sqrt(np.diag(cov))
    null_ll = f(b0)[-1]
    lr = max(0.0, 2 * (ll - null_ll))
    h = np.sum((a @ np.linalg.inv((a.T * expected) @ a)) * a, axis=1) * expected
    d = coefficient_ref(beta, se, alpha)
    d.update(
        {
            "statistic": lr,
            "pValue": stats.chi2.sf(lr, k - 1),
            "estimate.value": max(0, 1 - ll / null_ll),
            "details.logLikelihood": ll,
            "details.nullLogLikelihood": null_ll,
            "details.aic": 2 * k - 2 * ll,
            "details.bic": k * math.log(n) - 2 * ll,
        }
    )
    for i in [0, n // 3, n // 2, n - 1]:
        d[f"details.fitted.{i}"] = mu[i]
        d[f"details.residuals.{i}"] = y[i] - mu[i]
        d[f"details.leverage.{i}"] = h[i]
    if kind != "poisson":
        d["details.brierScore"] = np.mean((y - mu) ** 2)
    else:
        d["details.dispersion"] = np.sum((y - mu) ** 2 / mu) / (n - k)
        d["details.pearsonChiSquared"] = np.sum((y - mu) ** 2 / mu)
    return d


# Distinct seeded models spanning predictor counts, units and sample sizes.
for i in range(30):
    p = 1 + i % 4
    n = 42 + 5 * i
    alpha = [0.01, 0.05, 0.1][i % 3]
    x = rng.normal(size=(n, p))
    x = x * np.linspace(0.5, 2, p) + np.linspace(-3, 3, p)
    a = np.column_stack([np.ones(n), x])
    k = p + 1
    slopes = np.linspace(-0.38, 0.41, p) if p > 1 else np.array([0.51])
    beta = np.r_[1.1, slopes]
    y = a @ beta + rng.normal(0, 0.6 + 0.18 * np.abs(x[:, 0]), n)
    xtx = np.linalg.inv(a.T @ a)
    b = xtx @ a.T @ y
    fitted = a @ b
    res = y - fitted
    h = np.sum((a @ xtx) * a, axis=1)
    sse = res @ res
    sst = np.sum((y - y.mean()) ** 2)
    df = n - k
    for method in ("regression.linear", "regression.linear_hc3"):
        if method.endswith("hc3"):
            cov = xtx @ ((a.T * (res / (1 - h)) ** 2) @ a) @ xtx
            f = b[1:] @ np.linalg.solve(cov[1:, 1:], b[1:]) / p
        else:
            cov = xtx * sse / df
            f = (sst - sse) / p / (sse / df)
        d = coefficient_ref(b, np.sqrt(np.diag(cov)), alpha, df)
        d.update(
            {
                "statistic": f,
                "pValue": stats.f.sf(f, p, df),
                "estimate.value": 1 - sse / sst,
                "details.sse": sse,
                "details.sst": sst,
                "details.durbinWatson": np.sum(np.diff(res) ** 2) / sse,
                "details.rmse": math.sqrt(sse / n),
                "details.residualStandardError": math.sqrt(sse / df),
            }
        )
        for j in [0, n // 2, n - 1]:
            d[f"details.fitted.{j}"] = fitted[j]
            d[f"details.residuals.{j}"] = res[j]
            d[f"details.leverage.{j}"] = h[j]
        add(method, {**data(x, y), "alpha": alpha}, d)
    for kind in ("logistic", "probit", "poisson"):
        coef = np.r_[-0.15, slopes * 0.45]
        eta = a @ coef
        if kind == "logistic":
            yy = rng.binomial(1, special.expit(eta))
        elif kind == "probit":
            yy = rng.binomial(1, stats.norm.cdf(eta))
        else:
            yy = rng.poisson(np.exp(eta))
        add(
            "regression." + kind,
            {**data(x, yy), "alpha": alpha},
            glm_reference(x, yy, kind, alpha),
        )

for i in range(40):
    alpha = [0.01, 0.025, 0.05, 0.1][i % 4]
    pw = [0.65, 0.8, 0.9, 0.99][i % 4]
    delta = float(rng.uniform(0.02, 4)) * (-1 if i % 2 else 1)
    sd = float(rng.uniform(0.4, 5))
    alt = ["two-sided", "less" if delta < 0 else "greater"][i % 2]
    z = stats.norm.isf(alpha / (2 if alt == "two-sided" else 1))
    n = max(2, math.ceil(2 * (sd * (z + stats.norm.ppf(pw)) / abs(delta)) ** 2))
    add(
        "power.means",
        {"delta": delta, "sd": sd, "power": pw, "alpha": alpha, "alternative": alt},
        {"estimate.value": n, "details.total": 2 * n},
    )
    pa, pb = sorted(rng.uniform(0.015, 0.985, 2), reverse=delta > 0)
    p = (pa + pb) / 2
    n = max(
        2,
        math.ceil(
            (
                (
                    z * math.sqrt(2 * p * (1 - p))
                    + stats.norm.ppf(pw) * math.sqrt(pa * (1 - pa) + pb * (1 - pb))
                )
                / abs(pa - pb)
            )
            ** 2
        ),
    )
    add(
        "power.proportions",
        {"p_a": pa, "p_b": pb, "power": pw, "alpha": alpha, "alternative": alt},
        {"estimate.value": n, "details.total": 2 * n},
    )
for i in range(50):
    n = [0, 1, 10, 100, 1000, 100000][i % 6]
    k = int(rng.integers(0, n + 1))
    pa, pb = np.exp(rng.uniform(math.log(0.1), math.log(10000), 2))
    alpha = [0.001, 0.05, 0.1][i % 3]
    a, b = pa + k, pb + n - k
    dist = stats.beta(a, b)
    add(
        "bayes.beta_binomial",
        {"k": k, "n": n, "prior_a": pa, "prior_b": pb, "alpha": alpha},
        {
            "estimate.value": dist.mean(),
            "details.posteriorVariance": dist.var(),
            "confidenceInterval.low": dist.ppf(alpha / 2),
            "confidenceInterval.high": dist.isf(alpha / 2),
        },
    )


# Independent integer xorshift and Fisher-Yates reference. Exact integer index
# rule uses product and bit shift, without R/JS implementation's division.
def stream(seed):
    x = seed
    while True:
        x = (x ^ (x << 13)) % 2**32
        x ^= x >> 17
        x = (x ^ (x << 5)) % 2**32
        yield x


def draw(s, n):
    return next(s) * n >> 32


for i in range(40):
    n = 3 + i % 11
    m = 3 + (i * 3) % 9
    reps = 100 + i % 5 * 40
    seed = [1, 2, 0x80000000, 0xFFFFFFFF, 0x7FFFFFFF, 12345, 199886][i % 7]
    alpha = [0.02, 0.05, 0.1, 0.2][i % 4]
    a = rng.integers(-9, 12, n).tolist()
    b = rng.integers(-9, 12, m).tolist()
    s = stream(seed)
    boot = [math.fsum(a[draw(s, n)] for _ in range(n)) / n for _ in range(reps)]
    lo, hi = np.quantile(boot, [alpha / 2, 1 - alpha / 2])
    add(
        "bootstrap.mean",
        {"values": a, "repetitions": reps, "seed": seed, "alpha": alpha},
        {
            "estimate.value": np.mean(a),
            "details.bootstrapSE": np.std(boot, ddof=1),
            "confidenceInterval.low": lo,
            "confidenceInterval.high": hi,
        },
    )
    alt = ["two-sided", "less", "greater"][i % 3]
    s = stream(seed)
    obs = sum(a) * m - sum(b) * n
    count = 0
    pool = a + b
    for _ in range(reps):
        v = pool.copy()
        for j in range(n + m - 1, 0, -1):
            k = draw(s, j + 1)
            v[j], v[k] = v[k], v[j]
        stat = sum(v[:n]) * m - sum(v[n:]) * n
        count += (
            abs(stat) >= abs(obs)
            if alt == "two-sided"
            else stat <= obs
            if alt == "less"
            else stat >= obs
        )
    add(
        "permutation.mean",
        {
            "group_a": a,
            "group_b": b,
            "repetitions": reps,
            "seed": seed,
            "alpha": alpha,
            "alternative": alt,
        },
        {
            "statistic": obs / (n * m),
            "pValue": (count + 1) / (reps + 1),
            "details.extremeCount": count,
        },
    )

# Independently justified invalid cases (rank deficiency, complete separation,
# perfect OLS fit, unsupported counts and invalid resampling configuration).
x = np.arange(1.0, 13.0)
a = np.c_[x, x]
nondeg = np.sin(x)
for kind in ("linear", "linear_hc3", "logistic", "poisson", "probit"):
    y = (
        (x > 6).astype(int)
        if kind in ("logistic", "probit")
        else np.arange(12)
        if kind == "poisson"
        else nondeg
    )
    add("regression." + kind, data(a, y), invalid="DEGENERATE_VARIANCE")
for kind in ("logistic", "probit"):
    add(
        "regression." + kind,
        data(x[:, None], (x > 6).astype(int)),
        invalid="DEGENERATE_VARIANCE",
    )
for kind in ("linear", "linear_hc3"):
    add("regression." + kind, data(x[:, None], 2 * x + 1), invalid="DEGENERATE_VARIANCE")
add(
    "regression.poisson",
    data(x[:, None], np.full(12, -1)),
    invalid="INVALID_PARAMETERS",
)
add(
    "regression.logistic",
    data(x[:, None], np.full(12, 2)),
    invalid="INVALID_PARAMETERS",
)
add(
    "power.means",
    {"delta": 1, "sd": 2, "alternative": "less"},
    invalid="INVALID_DIRECTION",
)
add("power.proportions", {"p_a": 0, "p_b": 0.2}, invalid="INVALID_PROBABILITY")
add("bayes.beta_binomial", {"n": 2, "k": 3}, invalid="INVALID_COUNTS")
add("bootstrap.mean", {"values": [1, 2, 3], "seed": 0}, invalid="INVALID_PARAMETERS")
add(
    "permutation.mean",
    {"group_a": [1, 2], "group_b": [3, 4], "repetitions": 99},
    invalid="INVALID_PARAMETERS",
)

process = subprocess.run(
    [
        os.getenv("STATCORE_RSCRIPT", "Rscript"),
        "--vanilla",
        str(ROOT / "scripts/r-parity-runner.R"),
    ],
    input=json.dumps(cases),
    text=True,
    capture_output=True,
    check=True,
    cwd=ROOT,
)
results = json.loads(process.stdout)
assert {r["provenance"]["runtime"] for r in results} == {"r"}
assert {r["provenance"]["sdk"] for r in results} == {"0.3.0"}
runtime = results[0]["provenance"]["rVersion"]
assert len(results) == len(cases)
failed = []
checks = 0
for i, (case, (ref, invalid), r) in enumerate(zip(cases, refs, results)):
    if invalid:
        checks += 1
        if r["status"] != "invalid" or r["error"]["code"] != invalid:
            failed.append(
                (
                    i,
                    case["method"],
                    "invalid expected",
                    invalid,
                    r["status"],
                    r["error"],
                )
            )
        continue
    if r["status"] != "ok":
        failed.append((i, case["method"], "status", r["error"]))
        continue
    for key, v in ref.items():
        try:
            z = r
            for k in key.split("."):
                z = z[int(k)] if isinstance(z, list) else z[k]
        except (KeyError, IndexError, TypeError):
            failed.append((i, case["method"], key, "missing"))
            continue
        checks += 1
        # Statistical reference uses a separate optimization stopping condition;
        # relative tolerance 2e-5 for p values and diagnostic estimates; 2e-7
        # absolute other quantities. Integer decisions/counts checked exactly.
        if isinstance(v, (int, np.integer)):
            good = z == v
        else:
            good = math.isclose(
                z,
                v,
                rel_tol=2e-5,
                abs_tol=0 if key.endswith("pValue") and abs(v) > 1e-300 else 2e-7,
            )
        if not good:
            failed.append((i, case["method"], key, z, v))
print(
    "R runtime",
    runtime,
    "cases",
    len(cases),
    "quantities",
    checks,
    "failed",
    len(failed),
)
for f in failed[:35]:
    print(f)
if output := os.getenv("STATCORE_R_REFERENCE_REPORT"):
    Path(output).write_text(
        json.dumps(
            {
                "runtime": runtime,
                "cases": len(cases),
                "quantities": checks,
                "failed": failed,
            },
            indent=2,
            default=float,
        )
    )
assert len(cases) == 376 and checks == 6596 and not failed
