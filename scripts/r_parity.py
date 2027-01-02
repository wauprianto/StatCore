"""Compare installed native R candidate with Python and TypeScript release contracts."""

import json
import math
import os
import subprocess
from collections import Counter
from pathlib import Path
from random import Random

from compare_results import compare
from jsonschema import Draft202012Validator
from statcore_labs import run_request

ROOT = Path(__file__).resolve().parents[1]
METHODS = {
    "adjust.pvalues",
    "chisquare",
    "ci.mean",
    "ci.median_exact",
    "ci.proportion_exact",
    "ci.wilson",
    "describe",
    "pearson",
    "spearman",
    "ttest.one",
    "ttest.paired",
    "ttest.pooled",
    "ttest.welch",
    "ztest.one",
    "ztest.two",
    "anova.oneway",
    "anova.welch",
    "anova.posthoc_welch",
    "rank.kruskal",
    "rank.mannwhitney",
    "rank.mannwhitney_exact",
    "rank.wilcoxon",
    "rank.wilcoxon_exact",
    "diagnostics.levene",
    "diagnostics.normality",
    "diagnostics.outliers",
    "diagnostics.vif",
    "effect.hedges_g",
    "distribution",
}
cases = [
    {"method": method, "params": params}
    for method, params, _ in json.loads((ROOT / "tests/fixtures/reference.json").read_text())
    if method in METHODS
]


def add(method, **params):
    cases.append({"method": method, "params": params})


rng = Random(73016)
for n in (3, 6, 17, 53):
    a = [rng.gauss(7, 2) for _ in range(n)]
    b = [rng.gauss(10, 5) for _ in range(n + 1)]
    add("describe", values=a)
    add("ci.mean", values=b, alpha=0.01)
    for alt in ("two-sided", "less", "greater"):
        for method in ("ttest.welch", "ttest.pooled", "ttest.paired", "pearson", "spearman"):
            add(
                method,
                group_a=a,
                group_b=b if method in ("ttest.welch", "ttest.pooled") else b[:n],
                alpha=0.1,
                alternative=alt,
            )
        add("ttest.one", values=a, mu=1.5, alternative=alt)
for n in (3, 10, 25, 53, 100, 1000):
    for k in sorted({0, 1, n // 2, n - 1, n}):
        add("ci.wilson", k=k, n=n)
        add("ci.proportion_exact", k=k, n=n)
for n in (4, 6, 7, 12, 52, 53, 100, 1000):
    add("ci.median_exact", values=list(range(n)))
    add("ci.median_exact", values=[i // 2 for i in range(n)], alpha=0.1)
add("ci.median_exact", values=[1, 2, 3, 4], alpha=0.125)
for correction in ("holm", "bonferroni", "bh", "benjamini-hochberg", "fdr_bh"):
    add("adjust.pvalues", values=[0.01, 0.01, 0.2, 1, 0], correction=correction)
    add("adjust.pvalues", values=[0.04], correction=correction)
for table in (
    [[1, 5, 0], [3, 0, 2]],
    [[10, 20, 30], [6, 18, 9]],
    [[4, 3], [3, 4]],
    [[4, 3], [3, 4], [5, 6]],
):
    add("chisquare", table=table)
add("describe", values=[1, None, 3], nan_policy="omit")
add("describe", values=[0, 1e-170])
add("describe", values=[1.5e308, -1.5e308])
add("describe", values=[1])
add("describe", values=[2, 2, 2, 2])
add("ttest.one", values=[0, 0])
add("ttest.one", values=[0, 2], mu=1e-5)
add("ttest.paired", group_a=[1, None, 5, 6], group_b=[1, 4, None, 3], nan_policy="omit")
add("ttest.paired", group_a=[1, 2], group_b=[1, 2, 3])
add(
    "ttest.welch",
    group_a=[1e16 + x for x in (0, 2, 4, 6, 10)],
    group_b=[1e16 + x for x in (2, 6, 8, 12, 14)],
)
add("ci.mean", values=[2, 2, 2, 2])
for alt in ("two-sided", "less", "greater"):
    add("pearson", group_a=[1, 2, 3, 4], group_b=[4, 3, 2, 1], alternative=alt)
    add("spearman", group_a=[1, 2, 3, 4], group_b=[4, 3, 2, 1], alternative=alt)
add("pearson", group_a=[1, 1, 1], group_b=[1, 2, 3])
add("spearman", group_a=[1, 2, None, 4], group_b=[1, 2, 3, 4], nan_policy="omit")
add("ci.wilson", k=2**53 - 2, n=2**53 - 1, alpha=1e-16)
add("ci.wilson", k=1, n=2**53 - 1, alpha=1e-16)
add("ci.proportion_exact", k=1, n=100001)
add("ci.median_exact", values=list(range(1001)))
add("adjust.pvalues", values=[-0.1, 0.2])
add("chisquare", table=[[0, 0], [1, 2]])

# Phase 2: ties, paired zero differences, cancellation, uneven variance,
# diagnostics and scalar distribution tails, all against the stable engines.
for size in (3, 8, 21, 32):
    a = [rng.gauss(2, 1) for _ in range(size)]
    b = [rng.gauss(1, 3) for _ in range(size)]
    c = [rng.gauss(0, 2) for _ in range(size + 1)]
    for method in (
        "anova.oneway",
        "anova.welch",
        "anova.posthoc_welch",
        "rank.kruskal",
        "diagnostics.levene",
    ):
        add(method, groups=[a, b, c])
    add("effect.hedges_g", group_a=a, group_b=b)
    add("diagnostics.outliers", values=a)
    add("diagnostics.normality", values=a if size >= 20 else a)
    for alt in ("two-sided", "less", "greater"):
        for method in (
            "rank.mannwhitney",
            "rank.mannwhitney_exact",
            "rank.wilcoxon",
            "rank.wilcoxon_exact",
        ):
            add(method, group_a=a, group_b=b, alternative=alt)
            add(
                method,
                group_a=[i // 2 for i in range(size)],
                group_b=[i // 3 for i in range(size)],
                alternative=alt,
            )
        add("ztest.one", k=size // 2, n=size, p0=0.4, alternative=alt)
        add("ztest.two", k_a=size // 2, n_a=size, k_b=size // 3, n_b=size + 1, alternative=alt)
for method in (
    "anova.oneway",
    "anova.welch",
    "anova.posthoc_welch",
    "rank.kruskal",
    "diagnostics.levene",
):
    add(method, groups=[[1, 1, 1], [1, 1, 1]])
    add(method, groups=[[1, 2], [3, 4, 5]])
    add(method, groups=[[1e16 + x for x in (0, 2, 4, 6)], [1e16 + x for x in (4, 8, 10, 16)]])
for method in ("rank.mannwhitney_exact", "rank.wilcoxon_exact"):
    add(method, group_a=[1], group_b=[2])
    add(method, group_a=[1] * 33, group_b=[2] * 33)
    add(method, group_a=[], group_b=[1])
add("rank.wilcoxon_exact", group_a=list(range(1, 65)), group_b=[0] * 64)
add("rank.wilcoxon_exact", group_a=[1] * 64, group_b=[0] * 64)
add("rank.mannwhitney_exact", group_a=list(range(32)), group_b=list(range(32, 64)))
add("rank.wilcoxon", group_a=[1, 2, 3], group_b=[1, 2, 3])
add("rank.mannwhitney", group_a=[1, 1], group_b=[1, 1])
add("effect.hedges_g", group_a=[1, None, 2, 4], group_b=[2, 3, 5], nan_policy="omit")
add("effect.hedges_g", group_a=[1, 1], group_b=[2, 2])
add("diagnostics.normality", values=[1] * 20)
add("diagnostics.normality", values=list(range(20)))
add("diagnostics.outliers", values=[1, 1, 1, 10])
add("diagnostics.outliers", values=[1, 1, 1, 1])
for rows in [
    [[i, i * i, (-1) ** i] for i in range(1, 15)],
    [[i, 2 * i] for i in range(1, 10)],
    [[i] for i in range(1, 10)],
    [[1, 3], [2, 4]],
]:
    add("diagnostics.vif", x=rows)
for family, kw in (
    ("normal", {}),
    ("normal", {"loc": 8, "scale": 2}),
    ("t", {"df": 7}),
    ("chi2", {"df": 6}),
    ("binomial", {"n": 23, "p": 0.3}),
):
    for op in ("cdf", "sf", "logsf", "pmf" if family == "binomial" else "pdf"):
        for x in (-2, 0, 1.25, 4, 9):
            add("distribution", family=family, operation=op, x=x, **kw)
    for x in (0.001, 0.2, 0.5, 0.95, 0.999):
        add("distribution", family=family, operation="ppf", x=x, **kw)
for kwargs in (
    {"family": "normal", "operation": "sf", "x": 12},
    {"family": "normal", "operation": "logsf", "x": 40},
    {"family": "chi2", "operation": "sf", "x": 120, "df": 8},
    {"family": "chi2", "operation": "cdf", "x": 1, "df": 1e-301},
    {"family": "binomial", "operation": "pmf", "x": 3, "n": 8, "p": 0},
    {"family": "normal", "operation": "ppf", "x": 0},
    {"family": "normal", "operation": "pmf", "x": 2},
    {"family": "normal", "operation": "pdf", "x": 0, "scale": 0},
):
    add("distribution", **kwargs)
N = 2**53 - 1
for k, n, p0 in (
    (N - 1, N, 0.9999999999999998),
    (N // 2, N, 0.5),
    (0, 5, 0.1),
    (5, 5, 0.8),
    (2, 20, 0),
    (5, 15, 1 / 3),
):
    add("ztest.one", k=k, n=n, p0=p0)
for a, n, b, m in (
    (N - 1, N, N - 2, N - 1),
    (N // 2, N, (N - 1) // 2, N - 1),
    (0, 10, 0, 20),
    (3, 10, 1, 4),
):
    add("ztest.two", k_a=a, n_a=n, k_b=b, n_b=m)
# Explicit inherited SciPy subnormal-tail divergences. Mpmath 100-digit
# erfc evaluated at the same binary64 z positions provides independent evidence.
subnormal = [
    (
        dict(method="ztest.two", params=dict(k_a=1590, n_a=3831, k_b=127, n_b=3504)),
        1.9126963247e-320,
    ),
    (
        dict(method="ztest.one", params=dict(k=2679, n=7688, p0=0.5624709360560014)),
        4.415228476068e-313,
    ),
]
cases += [case for case, _ in subnormal]
for method in sorted(METHODS):
    add(method, bogus=1)
    add(method)

schema = Draft202012Validator(
    json.loads((ROOT / "packages/contracts/schemas/result-v1.json").read_text())
)
script = (
    'import {runRequest} from "./packages/typescript/dist/index.js";'
    'import fs from "node:fs";'
    'console.log(JSON.stringify(JSON.parse(fs.readFileSync(0,"utf8")).map(runRequest)))'
)
js = json.loads(
    subprocess.run(
        ["node", "--input-type=module", "-e", script],
        input=json.dumps(cases),
        text=True,
        capture_output=True,
        check=True,
        cwd=ROOT,
    ).stdout
)
r = json.loads(
    subprocess.run(
        [os.getenv("STATCORE_RSCRIPT", "Rscript"), "--vanilla", "scripts/r-parity-runner.R"],
        input=json.dumps(cases),
        text=True,
        capture_output=True,
        check=True,
        cwd=ROOT,
    ).stdout
)
assert len(r) == len(js) == len(cases)
counts = Counter()
statuses = Counter()
scope_counts = Counter()
known_subnormal = dict((json.dumps(case, sort_keys=True), ref) for case, ref in subnormal)
for case, js_result, r_result in zip(cases, js, r, strict=True):
    method = case["method"]
    python = run_request(case)
    for result in [python, js_result, r_result]:
        schema.validate(result)
    assert r_result["provenance"]["sdk"] == "0.2.0"
    assert r_result["provenance"]["contractSdk"] == python["provenance"]["sdk"] == "1.2.3"
    assert r_result["provenance"]["runtime"] == "r"
    assert r_result["provenance"]["reference"] == python["provenance"]["reference"]
    try:
        pf = {k: v for k, v in python.items() if k != "provenance"}
        rf = {k: v for k, v in r_result.items() if k != "provenance"}
        jf = {k: v for k, v in js_result.items() if k != "provenance"}
        params = case["params"]
        outside_js = method == "distribution" and (
            params.get("family") == "binomial"
            or params.get("operation") == "logsf"
            or (params.get("family") == "chi2" and params.get("operation") in {"pdf", "ppf"})
        )
        ref = known_subnormal.get(json.dumps(case, sort_keys=True))
        if ref is not None:
            # The old Python backend returns zero; JS and native R recover
            # a positive representable subnormal. Preserve useful accuracy.
            assert pf["pValue"] == 0 and "P_ZERO_CHECK_PRECISION_OR_BOUNDARY" in pf["warnings"]
            assert (
                rf["pValue"] > 0 and "P_ZERO_CHECK_PRECISION_OR_BOUNDARY" not in rf["warnings"]
            )
            assert abs(rf["pValue"] - ref) <= 2 * math.ulp(ref)
            compare(jf, rf, f"js-r.subnormal.{method}")
            pf["pValue"] = rf["pValue"]
            pf["warnings"] = [
                w for w in pf["warnings"] if w != "P_ZERO_CHECK_PRECISION_OR_BOUNDARY"
            ]
            compare(pf, rf, f"python-r.subnormal.other-fields.{method}")
            scope_counts["known_subnormal_divergence"] += 1
        elif outside_js:
            compare(pf, rf, f"python-r.extended-distribution.{method}")
            assert python["status"] == r_result["status"] == "ok"
            assert js_result["status"] == "invalid" and js_result["error"]["code"] in {
                "INVALID_PARAMETERS",
                "INVALID_OPERATION",
                "INVALID_INPUT_OR_RANGE",
            }
            scope_counts["python_r_extended_distribution"] += 1
        else:
            compare(python, js_result, f"python-js.{method}")
            compare(pf, rf, f"python-r.{method}")
            scope_counts["three_sdk_common"] += 1
    except AssertionError as exc:
        raise AssertionError(f"Case {case}: {exc}") from exc
    counts[method] += 1
    statuses[r_result["status"]] += 1
assert counts.keys() == METHODS
print(f"Python/TypeScript/installed R parity: {len(cases)} cases across {len(METHODS)} methods")
print(f"Status counts (R): {dict(statuses)}")
print(f"Scope counts: {dict(scope_counts)}")
if output := os.getenv("STATCORE_R_PARITY_REPORT"):
    Path(output).write_text(
        json.dumps(
            {
                "cases": len(cases),
                "by_method": counts,
                "by_status": statuses,
                "by_scope": scope_counts,
                "r": r[0]["provenance"],
                "python": "1.2.3",
                "typescript": "1.2.3",
            },
            indent=2,
        )
        + "\n"
    )
