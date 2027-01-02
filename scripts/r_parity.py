"""Compare installed native R candidate with Python and TypeScript release contracts."""

import json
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
    "anova.oneway",
    "anova.welch",
    "chisquare",
    "ci.mean",
    "ci.median_exact",
    "ci.proportion_exact",
    "ci.wilson",
    "describe",
    "pearson",
    "rank.kruskal",
    "spearman",
    "ttest.one",
    "ttest.paired",
    "ttest.pooled",
    "ttest.welch",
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
for method in ("anova.oneway", "anova.welch", "rank.kruskal"):
    tied = [[1, 1, 2, 3, 4], [3, 4, 7, 8, 12, 20], [1, 3, 3, 8]]
    add(method, groups=tied, alpha=0.01)
    add(method, groups=[[1e12 + v for v in group] for group in tied])
    add(method, groups=[[i, i + 1, i + 2, i + 4, i + 5] for i in range(12)])
    add(method, groups=[[1, 1], [2, 3]])
    add(method, groups=[[1, 1], [1, 1]])
    add(method, groups=[[1, 2], [3]])
    add(method, groups=[[1, 2], [3, None]])
    add(method, groups=[[1, 2]] * 31)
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
for case, js_result, r_result in zip(cases, js, r, strict=True):
    method = case["method"]
    python = run_request(case)
    for result in [python, js_result, r_result]:
        schema.validate(result)
    assert r_result["provenance"]["sdk"] == "0.1.0"
    assert r_result["provenance"]["contractSdk"] == python["provenance"]["sdk"] == "1.2.3"
    assert r_result["provenance"]["runtime"] == "r"
    assert r_result["provenance"]["reference"] == python["provenance"]["reference"]
    compare(python, js_result, f"python-js.{method}")
    try:
        compare(
            {k: v for k, v in python.items() if k != "provenance"},
            {k: v for k, v in r_result.items() if k != "provenance"},
            f"python-r.{method}",
        )
    except AssertionError as exc:
        raise AssertionError(f"Case {case}: {exc}") from exc
    counts[method] += 1
    statuses[r_result["status"]] += 1
assert counts.keys() == METHODS
print(f"Python/TypeScript/installed R parity: {len(cases)} cases across {len(METHODS)} methods")
print(f"Status counts: {dict(statuses)}")
if output := os.getenv("STATCORE_R_PARITY_REPORT"):
    Path(output).write_text(
        json.dumps(
            {
                "cases": len(cases),
                "by_method": counts,
                "by_status": statuses,
                "r": r[0]["provenance"],
                "python": "1.2.3",
                "typescript": "1.2.3",
            },
            indent=2,
        )
        + "\n"
    )
