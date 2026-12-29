"""Compare complete Python and ESM outputs, excluding only runtime metadata."""

import json
import math
import subprocess
from pathlib import Path
from random import Random

from jsonschema import Draft202012Validator
from statcore_labs import analyze
from statcore_labs.core import METHODS


def load(name):
    return json.loads(Path(name).read_text())


cases = [[name, p] for name, p, _ in load("tests/fixtures/reference.json")]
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
cases.extend([[method, {"bogus": 1}] for method in sorted(METHODS)])
script = 'import {analyze} from "@wauprianto/statcore";import fs from "node:fs";console.log(JSON.stringify(JSON.parse(fs.readFileSync(0,"utf8")).map(([m,p])=>analyze(m,p))))'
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


def compare(a, b, path):
    if isinstance(a, dict):
        assert a.keys() == b.keys(), (path, a.keys(), b.keys())
        for k in a:
            if k != "provenance":
                compare(a[k], b[k], path + "." + k)
    elif isinstance(a, list):
        for x, y in zip(a, b, strict=True):
            compare(x, y, path)
    elif type(a) in (float, int):
        tol = (
            0
            if path.endswith("estimate.value") and "distribution" in path and 0 < a < 1e-10
            else 1e-12
        )
        assert math.isclose(a, b, rel_tol=1e-8, abs_tol=tol), (path, a, b)
    else:
        assert a == b, (path, a, b)


for (m, p), result in zip(cases, actual, strict=True):
    py = analyze(m, **p)
    schema.validate(py)
    schema.validate(result)
    compare(py, result, m)
print(f"Parity verified for {len(cases)} cases across {len(METHODS)} methods")
