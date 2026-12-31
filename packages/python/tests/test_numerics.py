import json
import math
from pathlib import Path
from statistics import NormalDist

import numpy as np
import pytest
from hypothesis import given, settings
from hypothesis import strategies as st
from jsonschema import Draft202012Validator
from scipy import stats
from statcore_labs import analyze, describe, intervals, power
from statcore_labs import distributions as dist
from statcore_labs import hypothesis as h
from statcore_labs.core import METHODS

root = Path(__file__).resolve().parents[3]


def load(path):
    return json.loads((root / path).read_text(encoding="utf8"))


def schema(name):
    data = load("packages/contracts/schemas/" + name + "-v1.json")
    Draft202012Validator.check_schema(data)
    return Draft202012Validator(data)


input_schema = schema("input")
result_schema = schema("result")
cases = load("tests/fixtures/reference.json")


def test_registry():
    assert (
        {name for name, *_ in cases}
        == set(METHODS)
        == set(load("packages/contracts/methods.json"))
    )
    assert not input_schema.is_valid({"method": "describe", "params": {"values": ["x"]}})
    assert not result_schema.is_valid({"status": "ok"})
    result_schema.validate(analyze("not-registered"))


@pytest.mark.parametrize("name,params,expected", cases)
def test_reference(name, params, expected):
    input_schema.validate({"method": name, "params": params})
    out = analyze(name, **params)
    result_schema.validate(json.loads(out.to_json()))
    assert out["status"] == "ok"
    assert out.summary() and out.summary("id")
    for path, value in expected.items():
        actual = out
        for key in path.split("."):
            actual = actual[int(key)] if isinstance(actual, list) else actual[key]
        assert actual == pytest.approx(value, rel=1e-8, abs=1e-12)
    invalid = analyze(name, **params, bogus=1)
    assert invalid["status"] == "invalid"
    result_schema.validate(invalid)


def test_welch_independent_quadrature():
    # Direct quadrature of the t density, independent of SciPy.
    import mpmath as mp

    with mp.workdps(40):
        a, b = mp.mpf(37) / 10, mp.mpf(123) / 50
        df = (a + b) ** 2 / (a * a / 4 + b * b / 4)
        statistic = mp.mpf("6.4") / mp.sqrt(a + b)

        def tail(x):
            c = mp.gamma((df + 1) / 2) / (mp.sqrt(df * mp.pi) * mp.gamma(df / 2))
            return mp.quad(lambda t: c * (1 + t * t / df) ** (-(df + 1) / 2), [x, mp.inf])

        out = analyze("ttest.welch", **load("examples/welch.json"))
        assert out["pValue"] == pytest.approx(float(2 * tail(statistic)), abs=1e-12)
        for side in ["low", "high"]:
            q = abs(mp.mpf("6.4") - out["confidenceInterval"][side]) / mp.sqrt(a + b)
            assert float(tail(q)) == pytest.approx(0.025, abs=1e-10)


@pytest.mark.parametrize("alt", ["two-sided", "less", "greater"])
@pytest.mark.parametrize("pooled", [True, False])
def test_independent(alt, pooled):
    a, b = [1, 2, 3, 4], [0, 6, 7, 9, 11]
    out = h.ttest_independent(a, b, equal_var=pooled, alternative=alt)
    ref = stats.ttest_ind(a, b, equal_var=pooled, alternative=alt)
    assert out["pValue"] == pytest.approx(ref.pvalue)
    assert out["df"] == pytest.approx(ref.df)
    ci = ref.confidence_interval()
    for key, val in zip(("low", "high"), ci):
        assert out["confidenceInterval"][key] == (
            pytest.approx(val) if math.isfinite(val) else None
        )


@pytest.mark.parametrize(
    "call,code",
    [
        (lambda: describe([]), "INSUFFICIENT_SAMPLE"),
        (lambda: describe([[1]]), "INVALID_SHAPE"),
        (lambda: describe([True]), "INVALID_INPUT_OR_RANGE"),
        (lambda: describe([None]), "NONFINITE_VALUE"),
        (lambda: describe([1], nan_policy="bad"), "INVALID_POLICY"),
        (lambda: describe([1, float("inf")], nan_policy="omit"), "NONFINITE_VALUE"),
        (lambda: h.welch([0, 0], [1, 1]), "DEGENERATE_VARIANCE"),
        (lambda: h.ttest_one([2, 2]), "DEGENERATE_VARIANCE"),
        (lambda: h.ttest_paired([1, 2], [1]), "LENGTH_MISMATCH"),
        (lambda: h.ztest_one(1, 2, 1), "INVALID_PROBABILITY"),
        (lambda: h.ztest_two(0, 10, 0, 10), "DEGENERATE_VARIANCE"),
        (lambda: h.chi_square([[0, 0], [2, 3]]), "INVALID_COUNTS"),
        (lambda: h.chi_square([1, 2]), "INVALID_SHAPE"),
        (lambda: h.pearson([1] * 3, [2, 3, 4]), "DEGENERATE_VARIANCE"),
        (lambda: h.pearson([1e15, 1e15 + 1, 1e15 + 2], [1, 2, 3]), "NEAR_CONSTANT"),
        (lambda: h.ttest_independent([], [], equal_var=1), "INVALID_PARAMETERS"),
        (lambda: intervals.wilson(True, 2), "INVALID_COUNTS"),
        (lambda: intervals.wilson(3, 2), "INVALID_COUNTS"),
        (lambda: intervals.mean([1, 2], alpha=1), "INVALID_ALPHA"),
        (lambda: power.means(0, 1), "INVALID_DIRECTION"),
        (lambda: power.means(1, 2, power=1), "INVALID_PARAMETERS"),
        (lambda: power.means(1, 0), "INVALID_PARAMETERS"),
        (lambda: power.means(1e-10, 2), "RESOURCE_LIMIT"),
        (lambda: power.proportions(0, 0.2), "INVALID_PROBABILITY"),
        (lambda: h.ttest_one([2, 3], alternative="up"), "INVALID_ALTERNATIVE"),
        (lambda: dist.evaluate("normal", "ppf", 1), "INVALID_PROBABILITY"),
        (lambda: dist.evaluate("normal", "pmf", 1), "INVALID_OPERATION"),
        (lambda: dist.evaluate("t", "cdf", 1, df=-1), "INVALID_PARAMETERS"),
    ],
)
def test_errors(call, code):
    out = call()
    assert out["error"]["code"] == code
    result_schema.validate(out)
    assert out.summary() == code


def test_missing_and_small_counts():
    assert describe([1])["details"]["sampleSd"] is None
    assert intervals.mean([1, 1])["warnings"]
    assert h.ztest_one(1, 3, 0.5)["warnings"]
    assert h.chi_square([[1, 2], [2, 1]])["warnings"]
    assert power.proportions(0.999, 0.01)["warnings"]
    out = h.ttest_paired([2, None, 6, 7], [1, 0, None, 4], nan_policy="omit")
    assert out["sampleSizes"]["A"]["omitted"] == 2
    assert out["estimate"]["value"] == 2
    assert h.ttest_one([1, 2, 3], mu=2)["decision"] == "fail_to_reject"
    assert h.ztest_one(10000, 10000, 0.5)["warnings"]
    assert intervals.wilson(5, 5)["confidenceInterval"]["high"] == 1


@pytest.mark.parametrize(
    "family,op,x,params,value",
    [
        ("t", "cdf", 1, {"df": 1}, 0.75),
        ("chi2", "sf", 4, {"df": 2}, math.exp(-2)),
        ("normal", "pdf", 0, {}, 1 / math.sqrt(2 * math.pi)),
        ("normal", "ppf", 0.975, {}, NormalDist().inv_cdf(0.975)),
        ("normal", "sf", 10, {}, math.erfc(10 / math.sqrt(2)) / 2),
        ("normal", "logsf", 0, {}, math.log(0.5)),
        ("binomial", "pmf", 2, {"n": 4, "p": 0.5}, 0.375),
        ("binomial", "cdf", 1, {"n": 4, "p": 0.5}, 0.3125),
    ],
)
def test_distribution(family, op, x, params, value):
    assert dist.evaluate(family, op, x, **params)["estimate"]["value"] == pytest.approx(
        value, rel=1e-12, abs=0
    )


@given(st.lists(st.integers(-1000, 1000), min_size=3, max_size=30))
@settings(max_examples=40, deadline=None)
def test_permutation_translation(xs):
    if len(set(xs)) == 1:
        return
    data = np.array(xs, dtype=float)
    result = h.ttest_one(data)
    assert result["pValue"] == pytest.approx(h.ttest_one(data[::-1] + 20, 20)["pValue"])
    assert 0 <= result["pValue"] <= 1
    assert list(data) == xs


def test_power_normal():
    normal = NormalDist()
    for alt, q in [("two-sided", 0.975), ("greater", 0.95)]:
        n = power.means(1, 2, alternative=alt)["estimate"]["value"]
        assert n == math.ceil(8 * (normal.inv_cdf(q) + normal.inv_cdf(0.8)) ** 2)


@pytest.mark.parametrize("seed", range(5))
def test_unbalanced_welch(seed):
    rng = np.random.default_rng(seed)
    for i in range(8):
        a = rng.normal(size=2 + i)
        b = rng.normal(1, 2, size=4 + i)
        result = h.welch(a, b)
        ref = stats.ttest_ind(a, b, equal_var=False)
        assert result["pValue"] == pytest.approx(ref.pvalue, abs=1e-12)
        assert result["statistic"] == pytest.approx(ref.statistic, abs=1e-12)
        assert result["effectSize"]["definition"] == "pooled within-group SD"


@pytest.mark.parametrize("alt", ["less", "greater", "two-sided"])
def test_pearson_against_scipy(alt):
    a, b = [1, 4, 4, 7, 9, 2], [2, 6, 9, 11, 8, -1]
    ref = stats.pearsonr(a, b, alternative=alt)
    out = h.pearson(a, b, alternative=alt)
    assert out["statistic"] == pytest.approx(ref.statistic, rel=1e-12)
    assert out["pValue"] == pytest.approx(ref.pvalue, rel=1e-12)


def test_pearson_exact_and_near_boundary():
    exact = h.pearson([-1e308, 0, 1e308], [3, 2, 1])
    assert exact["statistic"] == -1 and exact["pValue"] == 0
    eps = 1e-7
    near = h.pearson([-1, 0, 1], [-1, eps, 1])
    expected = 2 * math.atan(eps / math.sqrt(3)) / math.pi
    assert near["pValue"] == pytest.approx(expected, rel=1e-8, abs=0)
