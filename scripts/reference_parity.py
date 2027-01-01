"""Replay the same requests in both installed SDKs, independently checking references."""

import json
import math
import os
import subprocess
import sys
from pathlib import Path
from pydoc import locate

from compare_results import compare
from jsonschema import Draft202012Validator
from statcore_labs import __version__, analyze, create_adapter, hypothesis, run_request
from statcore_labs.core import METHODS

ROOT = Path(__file__).resolve().parents[1]


def load(name):
    return json.loads((ROOT / name).read_text(encoding="utf8"))


def edge_cases():
    repeated = [0.1] * 6
    constant = dict(values=repeated)
    degenerate = {"error.code": "DEGENERATE_VARIANCE"}
    yield (
        "describe",
        constant,
        {
            "details.variance": 0,
            "details.sampleSd": 0,
            "details.skew": None,
            "details.excessKurtosis": None,
            "warnings": ["UNDEFINED_MOMENTS_ARE_NULL"],
        },
    )
    yield (
        "ci.mean",
        constant,
        {
            "confidenceInterval.low": 0.1,
            "confidenceInterval.high": 0.1,
            "warnings": ["CONSTANT_SAMPLE"],
        },
    )
    yield "ttest.one", constant, degenerate
    for method in ("ttest.welch", "ttest.pooled", "ttest.paired", "pearson"):
        yield method, dict(group_a=repeated, group_b=[0.2] * 6), degenerate
    for method in ("anova.oneway", "anova.welch"):
        yield method, dict(groups=[repeated, [0.2] * 6]), degenerate
    yield "describe", {"values": [1e16, 1, -1e16]}, {"details.mean": 1 / 3}
    # Translation must preserve the moments of [1, 2, 4].
    yield (
        "describe",
        {"values": [1e12 + 1, 1e12 + 2, 1e12 + 4]},
        {
            "details.sampleVariance": 7 / 3,
            "details.skew": 10 / (7 / 3) ** 1.5 / 3,
        },
    )
    offset = 10**16
    groups = [[offset + v for v in g] for g in ([0, 2, 4], [0, 2, 2])]
    yield (
        "ttest.welch",
        {
            "group_a": [offset + v for v in [6, 4, 4, 2, 0, 2]],
            "group_b": [offset + v for v in [8, 4, 4, 8, 6, 8]],
        },
        {"estimate.value": -10 / 3, "pValue": 0.017622417457291973, "decision": "reject"},
    )
    yield (
        "ttest.one",
        {"values": [offset, offset + 2, offset + 2], "mu": offset},
        {"pValue": 0.183503419072274},
    )
    for method in ("anova.oneway", "anova.welch"):
        yield method, {"groups": groups}, {"statistic": 0.25}
    yield (
        "anova.posthoc_welch",
        {"groups": groups},
        {"details.pairwise.0.diff": 2 / 3, "details.pairwise.0.pValue": 0.6494501780131947},
    )
    yield (
        "effect.hedges_g",
        {"group_a": groups[0], "group_b": groups[1]},
        {"estimate.value": 0.3265986323710905},
    )
    yield (
        "describe",
        {"values": [1e-170, 2e-170, 3e-170]},
        {"error.code": "INVALID_INPUT_OR_RANGE"},
    )
    yield "ci.mean", {"values": [1e-170, 2e-170, 3e-170]}, {"warnings": []}
    yield (
        "ttest.one",
        {"values": [1e-170, 2e-170, 3e-170], "mu": 1e-170},
        {"pValue": 0.22540333075851673},
    )
    for sign in (1, -1):
        a = list(range(6))
        yield (
            "pearson",
            dict(group_a=a, group_b=[sign * i + 1 for i in a]),
            {
                "statistic": sign,
                "pValue": 0,
                "warnings": ["P_ZERO_CHECK_PRECISION_OR_BOUNDARY"],
            },
        )
    yield (
        "pearson",
        dict(group_a=[1, 2, 4], group_b=[93, 86, 72]),
        {
            "statistic": -1,
            "pValue": 0,
            "warnings": ["P_ZERO_CHECK_PRECISION_OR_BOUNDARY"],
        },
    )
    # At n=3 the null distribution gives p = 2*acos(|r|)/pi.
    eps = 1e-7
    yield (
        "pearson",
        dict(group_a=[-1, 0, 1], group_b=[-1, eps, 1]),
        {
            "pValue": 2 * math.atan(eps / math.sqrt(3)) / math.pi,
        },
    )
    for value, literal in [(1e-5, "1e-05"), (1e-7, "1e-07"), (1e16, "1e+16")]:
        yield (
            "ttest.one",
            dict(values=[1, 2, 3], mu=value),
            {"hypothesis.H0": "mean = " + literal},
        )
    yield "ztest.one", dict(k=1, n=10, p0=1e-5), {"hypothesis.H0": "proportion = 1e-05"}
    yield (
        "distribution",
        dict(family="normal", operation="sf", x=10),
        {
            "estimate.value": 7.61985302416047e-24,
        },
    )


def p1_edges():
    """Additional public-API boundary checks with independent analytic references."""
    for family, params, expected in (
        ("normal", {"x": 20}, math.erfc(20 / math.sqrt(2)) / 2),
        ("t", {"x": 1e10, "df": 1}, math.atan(1e-10) / math.pi),
        ("chi2", {"x": 100, "df": 2}, math.exp(-50)),
    ):
        yield (
            "distribution",
            dict(family=family, operation="sf", **params),
            {"estimate.value": expected},
        )
    # Rank allocation enumeration yields inclusive tails 10/20 and 13/20.
    # Signed-rank enumeration gives 14/16 and 4/16, omitting one zero.
    for method, a, b, stat, tails, permutations in (
        ("rank.mannwhitney_exact", [1, 1, 3], [1, 2, 2], 4, (10, 13), 20),
        ("rank.wilcoxon_exact", [1, 4, 4, 9, 2], [3, 2, 4, 6, 1], 7.5, (14, 4), 16),
    ):
        lo, hi = (v / permutations for v in tails)
        for alternative, expected in (
            ("less", lo),
            ("greater", hi),
            ("two-sided", min(1, 2 * min(lo, hi))),
        ):
            yield (
                method,
                dict(group_a=a, group_b=b, alternative=alternative),
                {
                    "statistic": stat,
                    "pValue": expected,
                    "details.permutations": str(permutations),
                },
            )
    # Near-dependent columns (not exactly identical): never report trustworthy inference.
    x = [[i, i + (i % 2) * 1e-12] for i in range(10)]
    binary = [0, 1, 0, 1, 1, 0, 0, 1, 0, 1]
    count = [0, 12, 0, 1, 0, 20, 0, 3, 0, 30]
    for method in (
        "regression.linear",
        "regression.linear_hc3",
        "regression.logistic",
        "regression.probit",
        "regression.poisson",
    ):
        y = binary if method in ("regression.logistic", "regression.probit") else count
        yield method, dict(x=x, y=y), {"error.code": "DEGENERATE_VARIANCE"}
    # Finite near-separation and overdispersion: original-unit SciPy score roots.
    yield (
        "regression.probit",
        dict(x=[[i] for i in range(-10, 11)], y=[0] * 10 + [1, 0] + [1] * 9),
        {"details.coefficients.1.estimate": 0.7815638386327889},
    )
    yield (
        "regression.probit",
        dict(x=[[i] for i in range(8)], y=[0] * 4 + [1] * 4),
        {"error.code": "DEGENERATE_VARIANCE"},
    )
    yield (
        "regression.poisson",
        dict(x=[[i] for i in range(8)], y=[0] * 8),
        {"error.code": "DEGENERATE_VARIANCE"},
    )
    yield (
        "regression.poisson",
        dict(
            x=[
                [1, 0],
                [2, 1],
                [4, 0],
                [5, 2],
                [5, 1],
                [7, 3],
                [8, 1],
                [9, 0],
                [11, 4],
                [13, 4],
            ],
            y=count,
        ),
        {
            "details.dispersion": 10.310725113117414,
            "statistic": 50.95322590798952,
            "warnings": ["POISSON_OVERDISPERSION"],
        },
    )
    # Unknown exposure parameters must not be silently ignored.
    yield (
        "regression.poisson",
        dict(x=[[i] for i in range(10)], y=count, exposure=[1] * 10),
        {"error.code": "INVALID_INPUT_OR_RANGE"},
    )


def penguins():
    report = json.loads(
        subprocess.check_output(
            [sys.executable, ROOT / "examples/research-penguins.py"],
            text=True,
        )
    )
    ref = load("tests/fixtures/penguins-r-reference.json")
    assert report["dataset"] == ref["dataset"] and report["observations_included"] == 342
    # Order follows dput() in examples/research-penguins-reference.R.
    fields = {
        "variance_by_species": ["statistic"],
        "omnibus_welch": ["statistic"],
        "pairwise_welch_holm": [
            f"details.pairwise.{i}.{key}"
            for key in ("pValue", "adjustedPValue")
            for i in range(3)
        ],
        "outlier_adelie_mass": ["details.lowerFence", "details.upperFence"],
        "rank_flipper_and_mass": ["statistic", "pValue"],
        "vif_adelie_predictors": [f"details.predictors.{i}.vif" for i in range(3)],
        "hc3_adelie_mass": [
            f"details.coefficients.{i}.{key}" for key in ("estimate", "se") for i in range(4)
        ],
    }
    numbers = iter(ref["values"])
    expected = {label: {key: next(numbers) for key in keys} for label, keys in fields.items()}
    assert not list(numbers)
    assert fields.keys() <= report["analyses"].keys()
    for label, analysis in report["analyses"].items():
        yield analysis["method"], analysis["parameters"], expected.get(label, {})


def verify(result, targets, name):
    schema.validate(result)
    assert result["provenance"]["sdk"] == __version__ == version
    assert result["status"] == ("invalid" if "error.code" in targets else "ok"), (
        name,
        result["status"],
        result["error"],
    )
    for path, expected in targets.items():
        value = result
        for field in path.split("."):
            value = value[int(field)] if isinstance(value, list) else value[field]
        compare(expected, value, f"{name}.{path}")


version = load("packages/typescript/package.json")["version"]
schema = Draft202012Validator(load("packages/contracts/schemas/result-v1.json"))
registry = load("packages/contracts/methods.json")
reference = load("tests/fixtures/reference.json")
assert {m for m, _, _ in reference} == set(METHODS) == set(registry)
cases = {f"fixture/{m}": (m, p, t) for m, p, t in reference}
for method, params, _ in reference:
    spec = registry[method]
    assert locate(spec["python"]) is METHODS[method]
    for key in spec["required"]:
        incomplete = {k: v for k, v in params.items() if k != key}
        cases[f"missing/{method}/{key}"] = (
            method,
            incomplete,
            {"error.code": "INVALID_INPUT_OR_RANGE"},
        )
    cases[f"extra/{method}"] = (
        method,
        dict(params, bogus=1),
        {"error.code": "INVALID_INPUT_OR_RANGE"},
    )
for i, (m, p, t) in enumerate(edge_cases()):
    cases[f"edge/{i}/{m}"] = m, p, t
for i, (m, p, t) in enumerate(p1_edges()):
    cases[f"p1-edge/{i}/{m}"] = m, p, t
for m, p, t in penguins():
    cases[f"penguins/{m}"] = m, p, t
requests = [dict(method=m, params=p) for m, p, _ in cases.values()]
# Module resolution is relative to the selected consumer, never a hardcoded dist path.
node = json.loads(
    subprocess.run(
        [
            "node",
            "--input-type=module",
            "-e",
            (ROOT / "scripts/reference_runner.mjs").read_text(),
        ],
        input=json.dumps(requests, allow_nan=False),
        text=True,
        check=True,
        stdout=subprocess.PIPE,
        cwd=os.getenv("STATCORE_NODE_PROJECT", ROOT),
    ).stdout
)
assert set(node["methods"]) == set(registry)
adapter = create_adapter(lambda request: request)
failures = {}
for (label, (m, p, targets)), request, js in zip(
    cases.items(), requests, node["results"], strict=True
):
    py = run_request(request)
    try:
        assert py == analyze(m, **p) == adapter(request) == METHODS[m](**p)
        for language, result in (("Python", py), ("JS", js)):
            verify(result, targets, f"{language}/{label}")
        compare(py, js, label)
    except AssertionError as error:
        failures[label] = str(error)
flag = hypothesis.ttest_independent([3, 5, 11], [2, 8, 7, 1], equal_var="false")
try:
    schema.validate(flag)
    schema.validate(node["invalidFlag"])
    compare(flag, node["invalidFlag"], "equalVar")
    assert flag["error"]["code"] == "INVALID_PARAMETERS"
except AssertionError as error:
    failures["equalVar"] = str(error)
print(f"{len(cases) + 1} checks, {len(registry)} methods, {len(failures)} failures")
for label, error in failures.items():
    print(label, error)
if failures:
    sys.exit(1)
