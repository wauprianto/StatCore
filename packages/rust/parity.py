"""Compare core moments only, with the two installed SDKs from this checkout."""

import json
import math
import subprocess
from pathlib import Path
from random import Random

from statcore_labs import run_request

ROOT = Path(__file__).resolve().parents[2]
KEYS = ("count", "missing", "mean", "variance", "sd", "sampleVariance", "sampleSd")
probe = ROOT / "packages/rust/target/release/examples/probe"
requests = []


def add(values, policy="raise"):
    requests.append({"method": "describe", "params": {"values": values, "nan_policy": policy}})


for numbers in (
    [],
    [1],
    [0, 0, 0, 0],
    [1, 2, 3, 4, 5],
    [1, None, 4],
    [0, 1e-170],
    [1.5e308, -1.5e308],
    [1e16 + x for x in (0, 2, 4, 6, 10)],
):
    add(numbers)
add([None, 1, None, 3], "omit")
add([None, None], "omit")
random = Random(700103)
for size in (2, 3, 7, 13, 53, 512, 2048):
    for shift in (0, 1e12, -1e12):
        data = [shift + random.randrange(-2048, 2049) / 8 for _ in range(size)]
        add(data)
        add(data[::-1])
        add([None if i % 5 == 0 else x for i, x in enumerate(data)], "omit")

js = """
import fs from 'node:fs';
import {runRequest} from './packages/typescript/dist/index.js';
const requests = JSON.parse(fs.readFileSync(0, 'utf8'));
process.stdout.write(JSON.stringify(requests.map(r => runRequest(r))));
"""
typescript = json.loads(
    subprocess.check_output(
        ["node", "--input-type=module", "-e", js],
        input=json.dumps(requests).encode(),
        cwd=ROOT,
    )
)
lines = []
for request in requests:
    params = request["params"]
    raw = " ".join("NaN" if x is None else repr(x) for x in params["values"])
    lines.append(params["nan_policy"] + " " + raw)
rust = subprocess.check_output(
    [str(probe)],
    input="\n".join(lines) + "\n",
    text=True,
).splitlines()

success = 0
for i, (case, js_result, output) in enumerate(zip(requests, typescript, rust, strict=True)):
    python = run_request(case)
    assert js_result["status"] == python["status"], i
    if python["status"] == "invalid":
        assert output == python["error"]["code"] == js_result["error"]["code"], (i, output)
        continue
    assert python["status"] == "ok"
    success += 1
    for key, literal in zip(KEYS, output.split(), strict=True):
        got = None if literal == "null" else float(literal)
        for sdk in (python, js_result):
            expected = sdk["details"][key]
            if expected is None or key in ("count", "missing"):
                assert expected == got, (i, key, expected, got)
            else:
                # Tighten absolute mean checks at large common offsets to two ULPs.
                if key == "mean":
                    assert abs(got - expected) <= max(1e-12, 2 * math.ulp(expected)), (i, key)
                else:
                    assert math.isclose(expected, got, rel_tol=1e-12, abs_tol=0), (i, key)
print(
    f"Moments parity passed: {len(requests)} requests, {success} valid, {len(requests) - success} invalid"
)
