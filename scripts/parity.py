"""Compare complete Python and ESM outputs, excluding only runtime metadata."""

import json
import os
import subprocess
from collections import Counter
from pathlib import Path
from random import Random

from compare_results import compare
from jsonschema import Draft202012Validator
from statcore_labs import __version__, run_request
from statcore_labs.core import METHODS


def load(name):
    return json.loads(Path(name).read_text())


cases = [[name, p] for name, p, _ in load("tests/fixtures/reference.json")]
studio = json.loads(subprocess.check_output(["node", "scripts/studio-examples.mjs"], text=True))
assert {method for method, _ in studio} == set(METHODS)
cases.extend(studio)
rng = Random(516)
for alt in ["greater", "less", "two-sided"]:
    for size in [3, 6, 21, 40]:
        a = [rng.gauss(2, 4) for _ in range(size)]
        b = [rng.gauss(3, 7) for _ in range(size + 1)]
        options = {"alternative": alt, "alpha": 0.1}
        for m in ["ttest.paired", "ttest.welch", "ttest.pooled", "pearson"]:
            cases.append(
                [
                    m,
                    dict(
                        group_a=a,
                        group_b=b[:size] if m in ("ttest.paired", "pearson") else b,
                        **options,
                    ),
                ]
            )
        cases.extend(
            [
                ["ttest.one", dict(values=a, mu=1, **options)],
                ["describe", dict(values=b)],
                ["ci.mean", dict(values=a)],
            ]
        )
    for name, params in [
        (x[0], x[1]) for x in load("tests/fixtures/reference.json") if x[0].startswith("ztest")
    ]:
        cases.append([name, dict(params, alternative=alt)])
    sign = -1 if alt == "less" else 1
    cases.extend(
        [
            ["power.means", dict(delta=sign * 0.5, sd=3, power=0.9, alternative=alt)],
            ["power.proportions", dict(p_a=0.5 + sign * 0.1, p_b=0.5, alternative=alt)],
        ]
    )
for family, df in [("normal", None), ("t", 1), ("t", 12.5), ("chi2", 3), ("chi2", 15)]:
    for op in ["cdf", "sf"] if family == "chi2" else ["cdf", "sf", "pdf", "ppf"]:
        for x in [0.001, 0.1, 0.5, 0.95, 0.999] if op == "ppf" else [-2, 0, 0.75, 3, 10, 25]:
            cases.append(
                [
                    "distribution",
                    dict(family=family, operation=op, x=x, **({"df": df} if df else {})),
                ]
            )
cases.extend(
    [
        ["describe", {"values": [1, None, 3], "nan_policy": "omit"}],
        [
            "ttest.paired",
            {"group_a": [1, None, 5, 6], "group_b": [1, 4, None, 3], "nan_policy": "omit"},
        ],
        ["chisquare", {"table": [[1, 5, 0], [3, 0, 2]]}],
        ["ttest.one", {"values": [0, 0]}],
        ["ztest.two", {"k_a": 0, "k_b": 0, "n_a": 2, "n_b": 5}],
    ]
)
# V1.2.2 count/rank reliability: independently checked near-boundary
# decisions also need full result-contract parity, not just p-value agreement.
large_n = 2**53 - 1
for alt in ["two-sided", "less", "greater"]:
    for flip in [False, True]:
        n = 1850382919965690
        p0 = 0.9999999999999749
        cases.append(
            [
                "ztest.one",
                dict(k=33 if flip else n - 33, n=n, p0=1 - p0 if flip else p0, alternative=alt),
            ]
        )
        cases.append(
            [
                "ztest.two",
                dict(
                    k_a=6 if flip else large_n - 6,
                    n_a=large_n,
                    k_b=15 if flip else large_n - 15,
                    n_b=large_n,
                    alternative=alt,
                ),
            ]
        )
cases.extend(
    [
        ["ci.wilson", dict(k=large_n - 1, n=large_n, alpha=1e-16)],
        ["ci.wilson", dict(k=1, n=large_n, alpha=1e-16)],
        ["ztest.one", dict(k=0, n=10, p0=5e-324)],
        [
            "rank.wilcoxon",
            dict(group_a=[1.5e308, -1.7e308, 1e308], group_b=[-1e308, 1.7e308, -1e308]),
        ],
    ]
)
# V3 parity: seeded resampling, tied/zero ranks, model diagnostics,
# unequal groups, and skewed/boundary posterior distributions.
for alt in ["two-sided", "less", "greater"]:
    for n in [4, 8, 19]:
        a = [rng.randrange(1, 10) for _ in range(n)]
        b = [rng.randrange(1, 10) for _ in range(n)]
        cases.extend(
            [
                ["rank.mannwhitney", dict(group_a=a, group_b=b, alternative=alt)],
                ["rank.wilcoxon", dict(group_a=a, group_b=b, alternative=alt)],
                [
                    "permutation.mean",
                    dict(group_a=a, group_b=b, alternative=alt, repetitions=100, seed=516),
                ],
                ["bootstrap.mean", dict(values=a, repetitions=100, seed=4294967295)],
            ]
        )
for n in [4, 10, 30]:
    groups = [[rng.gauss(i, i + 1) for _ in range(n + i)] for i in range(3)]
    for method in ["anova.oneway", "anova.welch", "rank.kruskal"]:
        cases.append([method, dict(groups=groups)])
for n in [16, 31, 50]:
    x = [[rng.gauss(0, 1), rng.gauss(0, 1)] for _ in range(n)]
    yy = [1 + row[0] * 2 - row[1] + rng.gauss(0, 1) for row in x]
    binary = [int(i % 3 == 0 or i % 7 == 0) for i in range(n)]
    cases.extend(
        [["regression.linear", dict(x=x, y=yy)], ["regression.logistic", dict(x=x, y=binary)]]
    )
for k, n in [(0, 0), (0, 100000), (100000, 100000), (50000, 100000)]:
    for a, b in [(0.1, 0.5), (1, 1), (10000, 10000)]:
        for alpha in [0.05, 0.001, 1e-10]:
            cases.append(
                ["bayes.beta_binomial", dict(k=k, n=n, prior_a=a, prior_b=b, alpha=alpha)]
            )
for correction in ["holm", "bonferroni", "bh"]:
    cases.append(["adjust.pvalues", dict(values=[0, 1, 0.01, 0.01], correction=correction)])
cases.extend(
    [
        ["anova.oneway", dict(groups=[[1, 1], [2, 2]])],
        ["anova.welch", dict(groups=[[1, 1], [2, 3]])],
        ["rank.kruskal", dict(groups=[[1, 1], [1, 1]])],
        ["rank.wilcoxon", dict(group_a=[1, 2], group_b=[1, 2, 3])],
        ["regression.linear", dict(x=[[1, 2], [2, 4], [3, 6], [4, 8]], y=[2, 3, 5, 6])],
    ]
)

# V1.1: independent numerical diagnostics, robust inference and comparative studies.
for n in [20, 40, 80]:
    values = [rng.gauss(0.7, 1.3) + (i % 9 == 0) * 2 for i in range(n)]
    related = [v + rng.gauss(0, 0.7) for v in values]
    design = [[v, w] for v, w in zip(values, related, strict=True)]
    response = [2 + 0.4 * v - 1.1 * w + rng.gauss(0, 0.5 + abs(v)) for v, w in design]
    grouped = [
        values[: n // 3],
        related[: n // 2],
        [rng.gauss(1, 0.8) for _ in range(n // 2 + 2)],
    ]
    cases.extend(
        [
            ["diagnostics.normality", dict(values=values)],
            ["diagnostics.levene", dict(groups=grouped)],
            ["diagnostics.outliers", dict(values=values)],
            ["diagnostics.vif", dict(x=design)],
            ["regression.linear_hc3", dict(x=design, y=response)],
            ["effect.hedges_g", dict(group_a=values, group_b=related[: n - 2])],
            ["anova.posthoc_welch", dict(groups=grouped, alpha=0.01)],
        ]
    )
    for alt in ["two-sided", "less", "greater"]:
        cases.append(
            [
                "spearman",
                dict(group_a=[round(v) for v in values], group_b=related, alternative=alt),
            ]
        )
cases.extend(
    [
        ["diagnostics.normality", dict(values=list(range(20)))],
        ["diagnostics.normality", dict(values=[1] * 20)],
        ["diagnostics.normality", dict(values=[1, 2, 3])],
        ["diagnostics.levene", dict(groups=[[1, 1, 1], [2, 2, 2]])],
        ["diagnostics.outliers", dict(values=[1, 1, 1, 1, 1, 10])],
        ["diagnostics.outliers", dict(values=[1, 2, None, 4])],
        ["diagnostics.vif", dict(x=[[1], [2], [3], [4], [5]])],
        ["diagnostics.vif", dict(x=[[1, 2], [2, 4], [3, 6], [4, 8], [5, 10]])],
        [
            "spearman",
            dict(group_a=[1, None, 3, 5, 6], group_b=[1, 3, 4, None, 8], nan_policy="omit"),
        ],
        ["spearman", dict(group_a=[1, 2, 3, 4, 5], group_b=[5, 4, 3, 2, 1])],
        ["spearman", dict(group_a=[1, 1, 1], group_b=[1, 2, 3])],
        [
            "effect.hedges_g",
            dict(group_a=[1, None, 3, 4], group_b=[3, 4, 5], nan_policy="omit"),
        ],
        ["effect.hedges_g", dict(group_a=[1, 1], group_b=[2, 2])],
        ["anova.posthoc_welch", dict(groups=[[1, 2, 3], [3, 3, 3]])],
        [
            "regression.linear_hc3",
            dict(x=[[1, 2], [2, 4], [3, 6], [4, 8], [5, 10]], y=[2, 3, 4, 5, 6]),
        ],
    ]
)
cases.extend([[method, {"bogus": 1}] for method in sorted(METHODS)])
cases.extend([[method, {}] for method in sorted(METHODS)])
cases.extend(
    [
        ["distribution", dict(family="normal", operation="sf", x=10, loc=1, scale=2)],
        ["describe", dict(values=[1, None, 4])],
        ["ci.wilson", dict(k=12, n=11)],
        ["ttest.one", dict(values=[0, 2], alpha=0.49)],
        ["ttest.one", dict(values=[0, 2], alpha=0.51)],
        ["unknown", {}],
    ]
)
# Regression cases for the numerical reliability patch.
offset = 10**16
groups = [[offset + v for v in g] for g in ([0, 2, 4], [0, 2, 2])]
for method in ("ttest.welch", "ttest.pooled", "effect.hedges_g"):
    cases.append([method, {"group_a": groups[0], "group_b": groups[1]}])
for method in ("anova.oneway", "anova.welch", "anova.posthoc_welch", "diagnostics.levene"):
    cases.append([method, {"groups": groups}])
for scale in (1e-170, 1e170):
    for method in ("describe", "ci.mean", "ttest.one", "bootstrap.mean"):
        cases.append([method, {"values": [scale, 2 * scale, 3 * scale]}])
cases.append(["ttest.one", {"values": [offset, offset + 2, offset + 2], "mu": offset}])
# V1.2 exact methods: asymmetric tails, conditional ties/zeros, boundaries and limits.
for alt in ("two-sided", "less", "greater"):
    for a, b in [([1, 2, 2], [2, 3]), ([10, 10, 10], [10, 10]), ([1, 2, 3], [4, 5, 6])]:
        cases.append(["rank.mannwhitney_exact", dict(group_a=a, group_b=b, alternative=alt)])
    for a, b in [
        ([2, 4, 2, 8], [1, 3, 2, 10]),
        ([1, 2, 3], [1, 2, 3]),
        ([1, 3, 5, 7], [0, 1, 2, 3]),
    ]:
        cases.append(["rank.wilcoxon_exact", dict(group_a=a, group_b=b, alternative=alt)])
for alpha in (0.05, 0.01, 0.5):
    for n in (5, 10, 64):
        cases.append(["ci.median_exact", dict(values=list(range(n)), alpha=alpha)])
    for k, n in ((0, 10), (1, 10), (10, 10), (1, 100000), (50000, 100000), (99999, 100000)):
        cases.append(["ci.proportion_exact", dict(k=k, n=n, alpha=alpha)])
cases.extend(
    [
        ["rank.mannwhitney_exact", dict(group_a=list(range(33)), group_b=list(range(32)))],
        ["rank.wilcoxon_exact", dict(group_a=list(range(65)), group_b=list(range(65)))],
        ["rank.wilcoxon_exact", dict(group_a=[1, 2], group_b=[1])],
        ["ci.proportion_exact", dict(k=2, n=1)],
        ["ci.proportion_exact", dict(k=2, n=100001)],
        ["regression.probit", dict(x=[[1], [2], [3], [4], [5], [6]], y=[0, 0, 0, 1, 1, 1])],
        ["regression.probit", dict(x=[[1], [2], [3], [4], [5], [6]], y=[0, 1, 0, 2, 0, 1])],
        ["regression.poisson", dict(x=[[1], [2], [3], [4], [5], [6]], y=[0, 0, 0, 0, 0, 0])],
        ["regression.poisson", dict(x=[[1], [2], [3], [4], [5], [6]], y=[0, 1, 1.5, 2, 0, 1])],
        ["regression.poisson", dict(x=[[1], [2], [3], [4], [5], [6]], y=[0, 1, -1, 2, 0, 1])],
    ]
)
script = 'import {runRequest} from "@wauprianto/statcore";import fs from "node:fs";console.log(JSON.stringify(JSON.parse(fs.readFileSync(0,"utf8")).map(([m,p])=>runRequest({method:m,params:p}))))'
actual = json.loads(
    subprocess.run(
        ["node", "--input-type=module", "-e", script],
        input=json.dumps(cases),
        text=True,
        capture_output=True,
        check=True,
    ).stdout
)
schema = Draft202012Validator(load("packages/contracts/schemas/result-v1.json"))

for (m, p), result in zip(cases, actual, strict=True):
    py = run_request({"method": m, "params": p})
    schema.validate(py)
    schema.validate(result)
    compare(py, result, m)
print(f"Parity verified for {len(cases)} cases across {len(METHODS)} methods")

if path := os.getenv("STATCORE_PARITY_REPORT"):
    Path(path).write_text(
        json.dumps(
            {
                "python": __version__,
                "typescript": actual[0]["provenance"]["sdk"],
                "schema": "1.0",
                "cases": len(cases),
                "byMethod": Counter(m for m, _ in cases),
                "status": Counter(r["status"] for r in actual),
                "seed": 516,
                "relativeTolerance": 1e-8,
                "absoluteTolerance": 1e-12,
                "tailRule": "Relative only for p-values, variance, sample SD and tiny distribution values (<1e-10)",
                "comparison": "Complete outputs excluding backend-specific provenance",
            },
            indent=2,
            sort_keys=True,
        )
        + "\n"
    )
