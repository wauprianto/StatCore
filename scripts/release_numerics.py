"""Verified 1.2.3 boundary regressions for the exact installed release archives."""

import json
import math
import os
import subprocess
import sys
import tempfile
from pathlib import Path

from cli_contract import run_cli_json
from release_assets import require


def candidate_cases():
    # Oracles: independent Fraction/SciPy count tests, mpmath at 100 digits for
    # the chi-square tail, and high-precision Wilson formula (80 digits).
    n = 2**53 - 1
    one_n = 1850382919965690
    return [
        (
            "ztest.one",
            {"n": one_n, "k": one_n - 33, "p0": 0.9999999999999749},
            {
                "statistic": 1.970707840161567,
                "pValue": 0.048757303255892906,
                "decision": "reject",
            },
        ),
        (
            "ztest.two",
            {"n_a": n, "k_a": n - 6, "n_b": n, "k_b": n - 15},
            {
                "statistic": 1.9639610121239326,
                "pValue": 0.0495346134356266,
                "decision": "reject",
            },
        ),
        (
            "ci.wilson",
            {"n": n, "k": 1, "alpha": 1e-16},
            {
                "confidenceInterval.low": 1.5646779973132513e-18,
                "confidenceInterval.high": 7.87762828214075e-15,
            },
        ),
        (
            "ci.wilson",
            {"n": n, "k": n - 1, "alpha": 1e-16},
            {"confidenceInterval.low": 0.9999999999999921, "confidenceInterval.high": 1.0},
        ),
        (
            "distribution",
            {"family": "chi2", "operation": "sf", "df": 1e-30, "x": 0.1},
            {"estimate.value": 1.2339492442549873e-30},
        ),
        (
            "distribution",
            {"family": "chi2", "operation": "cdf", "df": 1e-30, "x": 0.1},
            {"estimate.value": 1.0},
        ),
        (
            "distribution",
            {"family": "chi2", "operation": "sf", "df": 1e-301, "x": 0.1},
            {"error.code": "INVALID_INPUT_OR_RANGE"},
        ),
        (
            "rank.wilcoxon",
            {"group_a": [1.5e308, -1.7e308, 1e308], "group_b": [-1e308, 1.7e308, -1e308]},
            {"error.code": "INVALID_INPUT_OR_RANGE"},
        ),
        (
            "rank.wilcoxon",
            {"group_a": [1.5, -1.7, 1], "group_b": [-1, 1.7, -1]},
            {"statistic": 3, "pValue": 1},
        ),
    ]


def check_122_numerics(run_request, version):
    require(version == "1.2.3", "Wrong candidate regression version")
    cases = candidate_cases()
    for method, params, expected in cases:
        result = run_request({"method": method, "params": params})
        require(result["provenance"]["sdk"] == version, f"{method}: wrong installed SDK")
        status = "invalid" if "error.code" in expected else "ok"
        require(result["status"] == status, f"{method}: expected {status}")
        if method == "ci.wilson":
            interval = result["confidenceInterval"]
            require(
                0 <= interval["low"] <= interval["high"] <= 1, "Wilson bounds outside support"
            )
        if method == "distribution" and status == "ok":
            require(0 <= result["estimate"]["value"] <= 1, "Probability outside support")
        for path, target in expected.items():
            actual = result
            for field in path.split("."):
                actual = actual[field]
            # In particular, no fixed absolute tolerance can hide a tiny true tail or bound.
            passed = (
                type(actual) in (int, float)
                and math.isclose(actual, target, rel_tol=1e-8, abs_tol=0)
                if isinstance(target, (int, float))
                else actual == target
            )
            require(passed, f"{method}: {path} regression")
    print(f"Verified {len(cases)} installed 1.2.3 boundary cases")


def installed_checks():
    from statcore_labs import run_request

    check_122_numerics(run_request, "1.2.3")
    with tempfile.TemporaryDirectory() as temporary:
        cwd = Path(temporary)
        request_file = cwd / "request.json"
        cli = Path(sys.executable).with_name("statcore")
        require(cli.is_file(), "Missing installed candidate CLI")

        def run_cli(request):
            request_file.write_text(json.dumps(request, allow_nan=False), encoding="utf-8")
            return run_cli_json(cli, request_file, cwd)

        check_122_numerics(run_cli, "1.2.3")
    node_project = Path(os.environ["STATCORE_NODE_PROJECT"]).resolve(strict=True)
    code = (
        'import {runRequest} from "@wauprianto/statcore";'
        'import {readFileSync} from "node:fs";'
        'console.log(JSON.stringify(runRequest(JSON.parse(readFileSync(0,"utf8")))))'
    )

    def run_js(request):
        return json.loads(
            subprocess.check_output(
                ["node", "--input-type=module", "-e", code],
                input=json.dumps(request, allow_nan=False).encode("utf-8"),
                cwd=node_project,
            )
        )

    check_122_numerics(run_js, "1.2.3")


if __name__ == "__main__":
    installed_checks()
