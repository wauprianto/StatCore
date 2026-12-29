"""Reproducible local timings for selected V3 methods, not a server load test."""

import json
import random
import statistics
import subprocess
import time

from statcore_labs import analyze

rng = random.Random(20261229)
x = [[rng.gauss(0, 1), rng.gauss(0, 1), rng.gauss(0, 1)] for _ in range(500)]
y = [1 + 2 * a - 0.5 * b + 0.3 * c + rng.gauss(0, 1) for a, b, c in x]
binary = [int(rng.random() < 0.45 + 0.15 * (a > 0)) for a, _, _ in x]
groups = [[rng.gauss(i * 0.25, 1) for _ in range(200)] for i in range(3)]
cases = [
    ["regression.linear", dict(x=x, y=y)],
    ["regression.logistic", dict(x=x, y=binary)],
    ["anova.welch", dict(groups=groups)],
    ["rank.kruskal", dict(groups=groups)],
    ["bootstrap.mean", dict(values=groups[0], repetitions=1000, seed=12345)],
    [
        "permutation.mean",
        dict(group_a=groups[0], group_b=groups[1], repetitions=1000, seed=12345),
    ],
    ["bayes.beta_binomial", dict(k=120, n=200)],
    ["adjust.pvalues", dict(values=[rng.random() for _ in range(500)], correction="bh")],
]
runs = 5
results = {}
for method, p in cases:
    assert analyze(method, **p)["status"] == "ok", method
    timings = []
    for _ in range(runs):
        t = time.perf_counter()
        result = analyze(method, **p)
        assert result["status"] == "ok"
        timings.append((time.perf_counter() - t) * 1000)
    results[method] = {"python_ms_median": statistics.median(timings)}
script = """import {analyze} from "@wauprianto/statcore";import fs from "node:fs";
const cases=JSON.parse(fs.readFileSync(0,"utf8")); const out={};
for(const [m,p] of cases){if(analyze(m,p).status!=="ok")throw Error(m);const times=[];
for(let i=0;i<5;i++){const t=performance.now();const r=analyze(m,p);if(r.status!=="ok")throw Error(m);times.push(performance.now()-t)}out[m]=times.sort((a,b)=>a-b)[2];}
console.log(JSON.stringify(out));"""
actual = json.loads(
    subprocess.run(
        ["node", "--input-type=module", "-e", script],
        input=json.dumps(cases),
        text=True,
        capture_output=True,
        check=True,
    ).stdout
)
for m, v in actual.items():
    results[m]["typescript_ms_median"] = v
print(
    json.dumps(
        dict(
            seed=20261229,
            repeated_runs=runs,
            environment="local Python and Node, synthetic data, process startup excluded",
            results=results,
        ),
        indent=2,
    )
)
