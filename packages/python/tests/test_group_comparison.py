import numpy as np
import pytest
from scipy import stats
from statcore_labs import analyze

GROUPS = [[12, 13, 11, 15, 14], [16, 18, 17, 19, 15], [13, 14, 15, 12, 15]]


@pytest.mark.parametrize("equal_var", [True, False])
def test_anova_against_scipy(equal_var):
    results = analyze("anova.oneway" if equal_var else "anova.welch", groups=GROUPS)
    ref = stats.f_oneway(*GROUPS, equal_var=equal_var)
    assert results["statistic"] == pytest.approx(ref.statistic, rel=1e-12)
    assert results["pValue"] == pytest.approx(ref.pvalue, rel=1e-12)
    assert results["sampleSizes"]["G3"]["included"] == 5


@pytest.mark.parametrize("alternative", ["two-sided", "less", "greater"])
def test_mann_whitney_ties(alternative):
    a, b = [1, 3, 3, 8, 12, 14, 14, 17], [2, 3, 4, 4, 6, 10, 13, 15, 18]
    out = analyze("rank.mannwhitney", group_a=a, group_b=b, alternative=alternative)
    ref = stats.mannwhitneyu(
        a, b, alternative=alternative, method="asymptotic", use_continuity=False
    )
    assert out["statistic"] == pytest.approx(ref.statistic)
    assert out["pValue"] == pytest.approx(ref.pvalue, abs=1e-12)


@pytest.mark.parametrize("alternative", ["two-sided", "less", "greater"])
def test_wilcoxon_with_ties_and_zeros(alternative):
    a = [10, 4, 9, 8, 5, 6, 12, 11, 10]
    b = [9, 5, 7, 8, 7, 3, 8, 7, 9]
    out = analyze("rank.wilcoxon", group_a=a, group_b=b, alternative=alternative)
    ref = stats.wilcoxon(
        np.array(a) - np.array(b),
        alternative=alternative,
        method="asymptotic",
        correction=False,
    )
    assert out["pValue"] == pytest.approx(ref.pvalue, abs=1e-12)
    assert out["details"]["zerosOmitted"] == 1


@pytest.mark.parametrize("groups", [GROUPS, [[1, 3, 4], [3, 7, 6, 5], [1, 2, 2, 2, 3]]])
def test_kruskal_tie_corrected(groups):
    out = analyze("rank.kruskal", groups=groups)
    ref = stats.kruskal(*groups)
    assert out["statistic"] == pytest.approx(ref.statistic, abs=1e-12)
    assert out["pValue"] == pytest.approx(ref.pvalue, abs=1e-12)


@pytest.mark.parametrize(
    "method,params,code",
    [
        ("anova.oneway", {"groups": [[1, 1], [2, 2]]}, "DEGENERATE_VARIANCE"),
        ("anova.welch", {"groups": [[1, 1], [2, 3]]}, "DEGENERATE_VARIANCE"),
        ("anova.welch", {"groups": [[1, 2]]}, "INVALID_SHAPE"),
        ("anova.oneway", {"groups": [[1], [2, 3]]}, "INSUFFICIENT_SAMPLE"),
        ("anova.oneway", {"groups": [[1, None], [2, 3]]}, "NONFINITE_VALUE"),
        ("anova.oneway", {"groups": [[1, [2]], [2, 3]]}, "INVALID_SHAPE"),
        ("anova.oneway", {"groups": [[1, 2]] * 31}, "RESOURCE_LIMIT"),
        ("anova.oneway", {"groups": [[1, 2] * 15000, [2, 3] * 15000]}, "RESOURCE_LIMIT"),
        ("rank.mannwhitney", {"group_a": [1, 1], "group_b": [1, 1]}, "DEGENERATE_VARIANCE"),
        ("rank.mannwhitney", {"group_a": [1, 2] * 30000, "group_b": [1, 2]}, "RESOURCE_LIMIT"),
        (
            "rank.mannwhitney",
            {"group_a": [1, 2] * 15000, "group_b": [1, 2] * 15000},
            "RESOURCE_LIMIT",
        ),
        ("rank.wilcoxon", {"group_a": [1, 2], "group_b": [1, 2, 3]}, "LENGTH_MISMATCH"),
        ("rank.wilcoxon", {"group_a": [1, 2], "group_b": [1, 2]}, "INSUFFICIENT_SAMPLE"),
        ("rank.kruskal", {"groups": [[1, 1], [1, 1]]}, "DEGENERATE_VARIANCE"),
        ("rank.kruskal", {"groups": [[1, 2], "oops"]}, "INVALID_SHAPE"),
    ],
)
def test_group_rejections(method, params, code):
    r = analyze(method, **params)
    assert r["status"] == "invalid"
    assert r["error"]["code"] == code
