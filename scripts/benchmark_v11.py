"""Reproducible bounded V1.1 SDK micro-benchmarks, not a production load test."""

import argparse
import json
import platform
import random
import statistics
import subprocess
import time

import numpy
import scipy
from statcore_labs import __version__, analyze


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rows", type=int, default=300)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--python-only", action="store_true", help="skip local Node SDK")
    args = parser.parse_args()
    if not 30 <= args.rows <= 1000 or not 1 <= args.repeats <= 20:
        parser.error("rows must be 30–1000 and repeats 1–20")

    seed = 20261230
    rng = random.Random(seed)
    x = [[rng.gauss(0, 1) for _ in range(3)] for _ in range(args.rows)]
    y = [1 + 1.5 * a - b + c / 2 + rng.gauss(0, 0.5 + abs(a)) for a, b, c in x]
    groups = [[rng.gauss(i * 0.5, 1 + i / 4) for _ in range(args.rows)] for i in range(3)]
    cases = [
        ["diagnostics.normality", {"values": groups[0]}],
        ["diagnostics.levene", {"groups": groups}],
        ["diagnostics.outliers", {"values": groups[0]}],
        ["diagnostics.vif", {"x": x}],
        ["spearman", {"group_a": [r[0] for r in x], "group_b": y}],
        ["effect.hedges_g", {"group_a": groups[0], "group_b": groups[1]}],
        ["anova.posthoc_welch", {"groups": groups}],
        ["regression.linear_hc3", {"x": x, "y": y}],
    ]
    results = {}
    for method, params in cases:
        warmup = analyze(method, **params)
        if warmup["status"] != "ok":
            raise RuntimeError(f"Python warmup failed: {method}: {warmup['error']}")
        durations = []
        for _ in range(args.repeats):
            start = time.perf_counter()
            result = analyze(method, **params)
            elapsed = (time.perf_counter() - start) * 1000
            if result["status"] != "ok":
                raise RuntimeError(f"Python benchmark failed: {method}: {result['error']}")
            durations.append(elapsed)
        results[method] = {
            "python_ms_median": statistics.median(durations),
            "python_ms_min": min(durations),
        }

    node_version = None
    if not args.python_only:
        script = """
import { analyze } from "@wauprianto/statcore";
import fs from "node:fs";
const {cases, repeats} = JSON.parse(fs.readFileSync(0,"utf8"));
const timings = {};
for(const [m,p] of cases){
    const warmup=analyze(m,p);
    if(warmup.status!=="ok") throw Error(m+": "+JSON.stringify(warmup.error));
    const times=[];
    for(let i=0;i<repeats;i++){
        const t=performance.now();
        const r=analyze(m,p);
        times.push(performance.now()-t);
        if(r.status!=="ok") throw Error(m+": "+JSON.stringify(r.error));
    }
    times.sort((a,b)=>a-b);
    timings[m]={typescript_ms_median:(times[Math.floor((times.length-1)/2)]
        +times[Math.ceil((times.length-1)/2)])/2,typescript_ms_min:times[0]};
}
console.log(JSON.stringify(timings));
"""
        timed = json.loads(
            subprocess.run(
                ["node", "--input-type=module", "-e", script],
                input=json.dumps({"cases": cases, "repeats": args.repeats}),
                text=True,
                capture_output=True,
                check=True,
            ).stdout
        )
        for method, times in timed.items():
            results[method].update(times)
        node_version = subprocess.check_output(["node", "--version"], text=True).strip()

    print(
        json.dumps(
            {
                "engine": __version__,
                "python": platform.python_version(),
                "numpy": numpy.__version__,
                "scipy": scipy.__version__,
                "node": node_version,
                "platform": platform.platform(),
                "seed": seed,
                "rows_per_group": args.rows,
                "groups": 3,
                "predictors": 3,
                "repeated_runs": args.repeats,
                "scope": "local synthetic data; one warmup; process startup excluded",
                "results": results,
            },
            indent=2,
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
