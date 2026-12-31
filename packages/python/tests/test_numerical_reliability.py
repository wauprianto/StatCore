"""Independent, translated/scaled counterexamples for 1.1.3."""

import math
from fractions import Fraction

import numpy as np
import pytest
from scipy import stats
from statcore_labs import analyze

A = [6, 4, 4, 2, 0, 2]
B = [8, 4, 4, 8, 6, 8]


@pytest.mark.parametrize("method,equal", [("ttest.welch", False), ("ttest.pooled", True)])
@pytest.mark.parametrize("offset", [0, 10**12, 10**16, -(10**16)])
@pytest.mark.parametrize("alternative", ["two-sided", "less", "greater"])
def test_contrast_reference(method, equal, offset, alternative):
    a, b = [[float(x + offset) for x in g] for g in (A, B)]
    expected = stats.ttest_ind(A, B, equal_var=equal, alternative=alternative)
    result = analyze(method, group_a=a, group_b=b, alternative=alternative)
    assert result["status"] == "ok"
    assert result["estimate"]["value"] == pytest.approx(
        float(Fraction(sum(A), len(A)) - Fraction(sum(B), len(B)))
    )
    assert result["statistic"] == pytest.approx(expected.statistic)
    assert result["pValue"] == pytest.approx(expected.pvalue)


@pytest.mark.parametrize("scale", [1e-170, 1e-100, 1.0, 1e100, 1e170])
def test_t_and_mean_interval_scale(scale):
    sample = [scale * v for v in [1, 2, 3]]
    result = analyze("ci.mean", values=sample)
    ref = stats.t.interval(0.95, df=2, loc=2, scale=1 / math.sqrt(3))
    assert result["status"] == "ok"
    assert result["confidenceInterval"]["low"] / scale == pytest.approx(ref[0])
    assert result["confidenceInterval"]["high"] / scale == pytest.approx(ref[1])
    assert "CONSTANT_SAMPLE" not in result["warnings"]
    t = analyze("ttest.one", values=sample, mu=scale)
    assert t["status"] == "ok"
    assert t["pValue"] == pytest.approx(stats.ttest_1samp([1, 2, 3], 1).pvalue)
    w = analyze("ttest.welch", group_a=[scale * v for v in A], group_b=[scale * v for v in B])
    assert w["status"] == "ok"
    assert w["pValue"] == pytest.approx(stats.ttest_ind(A, B, equal_var=False).pvalue)


def test_group_methods_translate():
    a, b = [0, 2, 4], [0, 2, 2]
    g = [[float(x + 10**16) for x in v] for v in (a, b)]
    classic = analyze("anova.oneway", groups=g)
    welch = analyze("anova.welch", groups=g)
    assert classic["statistic"] == pytest.approx(stats.f_oneway(a, b).statistic)
    assert welch["statistic"] == pytest.approx(
        stats.ttest_ind(a, b, equal_var=False).statistic ** 2
    )
    post = analyze("anova.posthoc_welch", groups=g)["details"]["pairwise"][0]
    assert post["diff"] == pytest.approx(2 / 3)
    assert post["pValue"] == pytest.approx(stats.ttest_ind(a, b, equal_var=False).pvalue)
    e = analyze("effect.hedges_g", group_a=g[0], group_b=g[1])
    pooled = math.sqrt((np.var(a, ddof=1) + np.var(b, ddof=1)) / 2)
    assert e["estimate"]["value"] == pytest.approx((2 / 3) / pooled * (1 - 3 / 15))


def test_one_sample_and_diagnostics():
    offset = 10**16
    vals = [0, 2, 2]
    r = analyze("ttest.one", values=[offset + x for x in vals], mu=offset)
    assert r["pValue"] == pytest.approx(stats.ttest_1samp(vals, 0).pvalue)
    from decimal import Decimal

    ref = stats.t.interval(0.95, 2, loc=np.mean(vals), scale=stats.sem(vals))
    expected = [float(Decimal(offset) + Decimal(str(v))) for v in ref]
    assert [r["confidenceInterval"]["low"], r["confidenceInterval"]["high"]] == expected
    a, b = [0, 2, 4, 6], [0, 2, 2, 2]
    g = [[offset + x for x in v] for v in (a, b)]
    assert analyze("diagnostics.levene", groups=g)["statistic"] == pytest.approx(
        stats.levene(a, b, center="median").statistic
    )
    raw = [0, 2, 4, 6, 30]
    shifted = [offset + x for x in raw]
    d = analyze("describe", values=shifted)["details"]
    assert d["iqr"] == pytest.approx(4)
    o = analyze("diagnostics.outliers", values=shifted)["details"]
    assert o["iqr"] == pytest.approx(4)
    assert [r["index"] for r in o["outliers"]] == [4]
    b0 = analyze("bootstrap.mean", values=raw, repetitions=100, seed=123)
    b1 = analyze("bootstrap.mean", values=shifted, repetitions=100, seed=123)
    assert b1["details"]["bootstrapSE"] == pytest.approx(b0["details"]["bootstrapSE"])


def test_explicit_range_and_vector_cap():
    for values in ([1e-170, 2e-170, 3e-170], [1e170, 2e170, 3e170]):
        r = analyze("describe", values=values)
        assert r["status"] == "invalid" and r["error"]["code"] == "INVALID_INPUT_OR_RANGE"
    r = analyze("describe", values=[1.0] * 1_000_001)
    assert r["error"]["code"] == "RESOURCE_LIMIT"
