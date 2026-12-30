import math

import numpy as np
import pytest
from scipy import stats
from statcore_labs.advanced import hedges_g, posthoc_welch, spearman


@pytest.mark.parametrize("alternative", ["two-sided", "less", "greater"])
def test_spearman_reference_with_ties(alternative):
    a = [1, 1, 3, 4, 5, 8, 10]
    b = [2, 3, 1, 5, 4, 4, 9]
    ref = stats.spearmanr(a, b, alternative=alternative)
    out = spearman(a, b, alternative=alternative)
    assert out["status"] == "ok"
    assert out["statistic"] == pytest.approx(ref.statistic)
    assert out["pValue"] == pytest.approx(ref.pvalue, abs=1e-12)
    assert out["df"] == 5
    assert len(out["warnings"]) > 0


def test_spearman_pairwise_omission_and_boundary():
    out = spearman([1, None, 3, 4, 5], [8, 7, None, 2, 1], nan_policy="omit")
    assert out["sampleSizes"]["A"] == {"original": 5, "included": 3, "omitted": 2}
    assert out["statistic"] == -1
    assert out["pValue"] == 0
    assert out["details"]["tStatistic"] is None
    assert spearman([1, 2, 3], [3, 2, 1], alternative="greater")["pValue"] == 1


@pytest.mark.parametrize(
    "a,b,error",
    [
        ([1, 2, 3], [1, 2], "LENGTH_MISMATCH"),
        ([1, 1, 1], [1, 2, 3], "DEGENERATE_VARIANCE"),
        ([1, 2], [1, 2], "INSUFFICIENT_SAMPLE"),
        ([1, 2, math.inf], [1, 2, 3], "NONFINITE_VALUE"),
        ([1, 2, None], [1, 2, 3], "NONFINITE_VALUE"),
        ([1] * 25001, [1] * 25001, "RESOURCE_LIMIT"),
    ],
)
def test_spearman_invalid(a, b, error):
    assert spearman(a, b)["error"]["code"] == error


def test_hedges_g_reference():
    a, b = [1, 4, 6, 7], [5, 8, 9]
    out = hedges_g(a, b)
    ref = (
        (np.mean(a) - np.mean(b))
        / math.sqrt(
            ((len(a) - 1) * np.var(a, ddof=1) + (len(b) - 1) * np.var(b, ddof=1))
            / (len(a) + len(b) - 2)
        )
        * (1 - 3 / (4 * (len(a) + len(b) - 2) - 1))
    )
    assert out["estimate"]["value"] == pytest.approx(ref)
    assert out["effectSize"]["value"] == pytest.approx(ref)
    assert out["pValue"] is None
    assert out["decision"] == "not_applicable"
    assert hedges_g(b, a)["estimate"]["value"] == pytest.approx(-ref)
    assert hedges_g([1, None, 2, 3], [4, 5, 6], nan_policy="omit")["estimate"][
        "value"
    ] == pytest.approx(-2.4)
    assert hedges_g([1, 1], [2, 2])["error"]["code"] == "DEGENERATE_VARIANCE"


def test_posthoc_reference():
    groups = [[1, 2, 3], [4, 5, 6], [3, 4, 8]]
    out = posthoc_welch(groups)
    assert out["status"] == "ok"
    assert out["decision"] == "not_applicable"
    assert out["pValue"] is None
    pairs = out["details"]["pairwise"]
    assert out["details"]["comparisonCount"] == 3
    refs = [
        stats.ttest_ind(groups[i], groups[j], equal_var=False)
        for i, j in [(0, 1), (0, 2), (1, 2)]
    ]
    for pair, ref in zip(pairs, refs):
        assert pair["t"] == pytest.approx(ref.statistic)
        assert pair["df"] == pytest.approx(ref.df)
        assert pair["pValue"] == pytest.approx(ref.pvalue)
    adjusted = np.minimum(
        1, np.maximum.accumulate(np.sort([r.pvalue for r in refs]) * [3, 2, 1])
    )
    for pair, expect in zip(sorted(pairs, key=lambda p: p["pValue"]), adjusted):
        assert pair["adjustedPValue"] == pytest.approx(expect)
        assert pair["reject"] == (expect <= 0.05)


def test_posthoc_checks():
    assert posthoc_welch([[1, 1], [2, 2]])["error"]["code"] == "DEGENERATE_VARIANCE"
    assert posthoc_welch([[1, 1], [2, 3]])["status"] == "ok"
    assert posthoc_welch([[1, 2]], alpha=0.05)["error"]["code"] == "INVALID_SHAPE"
    assert posthoc_welch([[1, 2]] * 31)["error"]["code"] == "RESOURCE_LIMIT"
