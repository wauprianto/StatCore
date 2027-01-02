"""Independent phase-2 numerical reference checks against exhaustive ranks, SciPy and mpmath."""

import itertools
import json
import math
import os
import pathlib
import subprocess
import warnings
from fractions import Fraction

import mpmath as mp
import numpy as np
from scipy import stats

mp.mp.dps = 100


def normal_p(z):
    p = float(stats.norm.sf(abs(z)) * 2)
    return p if p else float(mp.erfc(abs(mp.mpf(float(z))) / mp.sqrt(2)))


rng = np.random.default_rng(913577)
root = pathlib.Path(__file__).resolve().parents[1]
cases = []
refs = []


def add(method, params, ref):
    cases.append({"method": method, "params": params})
    refs.append(ref)


def tail(vals, obs, alt):
    lo = sum(v <= obs for v in vals) / len(vals)
    hi = sum(v >= obs for v in vals) / len(vals)
    return {"less": lo, "greater": hi, "two-sided": min(1, 2 * min(lo, hi))}[alt]


def both(x, y):
    return {"group_a": x.tolist(), "group_b": y.tolist()}


for i in range(36):
    n, m = 2 + i % 5, 3 + (i // 5) % 5
    a = rng.integers(-3, 5, n)
    b = rng.integers(-3, 5, m)
    r = stats.rankdata(np.r_[a, b])
    obs = sum(r[:n])
    vals = [sum(r[list(s)]) for s in itertools.combinations(range(n + m), n)]
    for alt in ["less", "greater", "two-sided"]:
        add(
            "rank.mannwhitney_exact",
            {**both(a, b), "alternative": alt},
            {
                "statistic": obs - n * (n + 1) / 2,
                "pValue": tail(vals, obs, alt),
                "details.permutations": str(math.comb(n + m, n)),
            },
        )
    d = rng.integers(-4, 5, 2 + i % 10)
    d[0] = 1
    d0 = d[d != 0]
    r = stats.rankdata(abs(d0))
    obs = sum(r[d0 > 0])
    vals = [
        sum(r[list(s)]) if s else 0
        for k in range(len(r) + 1)
        for s in itertools.combinations(range(len(r)), k)
    ]
    for alt in ["less", "greater", "two-sided"]:
        add(
            "rank.wilcoxon_exact",
            {**both(d, np.zeros(len(d), dtype=int)), "alternative": alt},
            {
                "statistic": obs,
                "pValue": tail(vals, obs, alt),
                "details.permutations": str(2 ** len(r)),
            },
        )
for i in range(12):
    a = rng.normal(2, 1, 10 + i)
    b = rng.normal(3, 1.7, 12 + i)
    c = rng.normal(1.6, 0.8, 15 + i)
    gs = [a, b, c]
    gl = [g.tolist() for g in gs]
    f, p = stats.f_oneway(*gs)
    add("anova.oneway", {"groups": gl}, {"statistic": f, "pValue": p})
    f, p = stats.f_oneway(*gs, equal_var=False)
    add("anova.welch", {"groups": gl}, {"statistic": f, "pValue": p})
    f, p = stats.levene(*gs, center="median")
    add("diagnostics.levene", {"groups": gl}, {"statistic": f, "pValue": p})
    f, p = stats.kruskal(*gs)
    add("rank.kruskal", {"groups": gl}, {"statistic": f, "pValue": p})
    f, p = stats.normaltest(np.concatenate(gs))
    add(
        "diagnostics.normality",
        {"values": np.concatenate(gs).tolist()},
        {"statistic": f, "pValue": p},
    )
    pooled = np.sqrt(
        ((len(a) - 1) * a.var(ddof=1) + (len(b) - 1) * b.var(ddof=1)) / (len(a) + len(b) - 2)
    )
    hedges = (a.mean() - b.mean()) / pooled * (1 - 3 / (4 * (len(a) + len(b) - 2) - 1))
    add("effect.hedges_g", both(a, b), {"estimate.value": hedges})
    x = rng.normal(size=(40, 4))
    x[:, 3] = 0.8 * x[:, 0] + 0.3 * x[:, 1] + 0.4 * x[:, 3]
    v = np.diag(np.linalg.inv(np.corrcoef(x, rowvar=False)))
    add(
        "diagnostics.vif",
        {"x": x.tolist()},
        {"details.maxVif": max(v), "details.predictors.0.vif": v[0]},
    )
    w = stats.mannwhitneyu(a, b, use_continuity=False, method="asymptotic")
    add("rank.mannwhitney", both(a, b), {"statistic": w.statistic, "pValue": w.pvalue})
    d = a - b[: len(a)]
    z = stats.wilcoxon(
        a, b[: len(a)], method="asymptotic", correction=False, alternative="greater"
    )
    add(
        "rank.wilcoxon",
        {**both(a, b[: len(a)]), "alternative": "greater"},
        {"statistic": z.statistic, "pValue": z.pvalue},
    )
    q = np.quantile(a, [0.25, 0.75])
    iq = q[1] - q[0]
    add(
        "diagnostics.outliers",
        {"values": a.tolist()},
        {
            "details.q1": q[0],
            "details.q3": q[1],
            "details.iqr": iq,
            "details.count": int(((a < q[0] - 1.5 * iq) | (a > q[1] + 1.5 * iq)).sum()),
        },
    )
    post = {}
    ps = []
    for j, (u, v) in enumerate(itertools.combinations(gs, 2)):
        out = stats.ttest_ind(u, v, equal_var=False)
        post[f"details.pairwise.{j}.t"] = out.statistic
        post[f"details.pairwise.{j}.pValue"] = out.pvalue
        ps.append(out.pvalue)
    sort = np.argsort(ps)
    hs = np.maximum.accumulate(np.array(ps)[sort] * np.arange(len(ps), 0, -1))
    for j, pidx in enumerate(sort):
        post[f"details.pairwise.{pidx}.adjustedPValue"] = min(1, hs[j])
    add("anova.posthoc_welch", {"groups": gl}, post)
for i in range(30):
    n, m = int(rng.integers(2, 10000)), int(rng.integers(2, 10000))
    a, b = int(rng.integers(0, n + 1)), int(rng.integers(0, m + 1))
    p0 = float(rng.uniform(0.01, 0.99))
    z = float(Fraction(a, n) - Fraction.from_float(p0)) / math.sqrt(p0 * (1 - p0) / n)
    add("ztest.one", {"k": a, "n": n, "p0": p0}, {"statistic": z, "pValue": normal_p(z)})
    p = (a + b) / (n + m)
    z = float(Fraction(a, n) - Fraction(b, m)) / math.sqrt(p * (1 - p) * (1 / n + 1 / m))
    add(
        "ztest.two",
        {"k_a": a, "n_a": n, "k_b": b, "n_b": m},
        {"statistic": z, "pValue": normal_p(z)},
    )
for fam, dist, params, xs in [
    (
        "normal",
        stats.norm(loc=3, scale=2),
        {"loc": 3, "scale": 2},
        [-20.0, -2.0, 0.0, 3.0, 5.0, 20.0, 60.0],
    ),
    ("t", stats.t(7), {"df": 7}, [-20.0, -2.0, 0.0, 3.0, 5.0, 20.0, 60.0]),
    ("chi2", stats.chi2(5), {"df": 5}, [0.01, 1.0, 3.0, 20.0, 60.0, 100.0, 600.0]),
    (
        "binomial",
        stats.binom(40, 0.35),
        {"n": 40, "p": 0.35},
        [0.0, 1.0, 3.0, 20.0, 30.0, 39.0, 40.0],
    ),
]:
    for op in ["cdf", "sf", "logsf", "pmf" if fam == "binomial" else "pdf", "ppf"]:
        for x in [1e-6, 0.01, 0.2, 0.6, 0.95, 0.999] if op == "ppf" else xs:
            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                y = getattr(dist, op)(x)
            if math.isfinite(y):
                add(
                    "distribution",
                    {"family": fam, "operation": op, "x": x, **params},
                    {"estimate.value": y},
                )
# Direct execution with native installed R package through its public JSON API.
res = subprocess.run(
    [
        os.getenv("STATCORE_RSCRIPT", "Rscript"),
        "--vanilla",
        str(root / "scripts/r-parity-runner.R"),
    ],
    input=json.dumps(cases),
    text=True,
    capture_output=True,
    check=True,
    cwd=root,
)
results = json.loads(res.stdout)
assert len(results) == len(cases)
assert {r["provenance"]["sdk"] for r in results} == {"0.3.0"}
assert {r["provenance"]["runtime"] for r in results} == {"r"}
print("R runtime:", results[0]["provenance"]["rVersion"])
failed = []
checks = 0
for c, ref, r in zip(cases, refs, results):
    if r["status"] != "ok":
        failed.append((c["method"], c["params"], "status", r["error"]))
        continue
    for key, v in ref.items():
        a = r
        for k in key.split("."):
            a = a[int(k)] if isinstance(a, list) else a[k]
        checks += 1
        good = (
            a == v
            if isinstance(v, str)
            else math.isclose(
                a,
                v,
                rel_tol=2e-7,
                abs_tol=0
                if key.endswith("pValue")
                or (c["method"] == "distribution" and 0 < abs(v) < 1e-10)
                else 1e-10,
            )
        )
        if isinstance(v, (float, np.floating)) and 0 < abs(v) < 2.2250738585072014e-308:
            good = abs(a - v) <= 2 * math.ulp(v)
        if not good:
            failed.append((c["method"], c["params"], key, a, v))
print("cases", len(cases), "quantities", checks, "failed", len(failed))
for f in failed[:25]:
    print(str(f)[:900])
if output := os.getenv("STATCORE_R_REFERENCE_REPORT"):
    pathlib.Path(output).write_text(
        json.dumps(
            {"cases": len(cases), "quantities": checks, "failed": failed},
            indent=2,
            default=float,
        )
    )
assert len(cases) == 543 and checks == 1263 and not failed
