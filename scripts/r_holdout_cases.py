"""Independent holdout: public Palmer Penguins and synthetic edge cases."""

import csv
import random
from pathlib import Path


def build_cases(root: Path):
    with (root / "examples/research-penguins.csv").open(encoding="utf-8", newline="") as f:
        rows = list(csv.DictReader(f))
    cols = ["bill_length_mm", "bill_depth_mm", "flipper_length_mm", "body_mass_g"]
    rows = [r for r in rows if all(r[c] not in ("", "NA") for c in cols)]
    assert len(rows) == 342
    a = [r for r in rows if r["species"] == "Adelie"]
    c = [r for r in rows if r["species"] == "Chinstrap"]
    g = [r for r in rows if r["species"] == "Gentoo"]
    assert list(map(len, [a, c, g])) == [151, 68, 123]

    def col(rs, key):
        return [float(r[key]) for r in rs]

    mass = col(a, "body_mass_g")
    gentoo = col(g, "body_mass_g")
    flipper = col(a, "flipper_length_mm")
    bill_length = col(a, "bill_length_mm")
    bill_depth = col(a, "bill_depth_mm")
    cases = []

    def add(method, **params):
        cases.append(dict(method=method, params=params))

    # Real data; paired comparisons of bill measurements illustrate computational
    # parity only, not a scientific hypothesis about these two different dimensions.
    add("describe", values=mass)
    add("ci.mean", values=mass, alpha=0.025)
    add("ci.median_exact", values=mass, alpha=0.1)
    add("ttest.one", values=mass, mu=3700, alpha=0.1, alternative="greater")
    add("ttest.paired", group_a=bill_length, group_b=bill_depth, alternative="less")
    add("ttest.pooled", group_a=mass, group_b=col(c, "body_mass_g"))
    add("ttest.welch", group_a=mass, group_b=gentoo, alternative="less")
    add("pearson", group_a=flipper, group_b=mass, alpha=0.01)
    add("spearman", group_a=flipper, group_b=mass, alternative="greater")
    add(
        "chisquare",
        table=[
            [sum(r["sex"] == sex for r in s) for sex in ["male", "female"]] for s in [a, c, g]
        ],
    )
    add(
        "ci.proportion_exact",
        k=sum(r["sex"] == "female" for r in a),
        n=sum(r["sex"] in ["female", "male"] for r in a),
    )
    add("ci.wilson", k=sum(r["year"] == "2009" for r in rows), n=len(rows))
    add("adjust.pvalues", values=[0.0002, 0.013, 0.021, 0.05, 0.19, 0.99], correction="bh")
    # Independent deterministic synthetic holdout.
    rng = random.Random(20270102)
    for alt in ["two-sided", "less", "greater"]:
        xs = [round(rng.gauss(2, 0.5), 4) for _ in range(17)]
        ys = [round(rng.gauss(1.7, 1.1), 4) for _ in range(23)]
        add("ttest.one", values=xs, mu=2, alternative=alt, alpha=0.025)
        add("ttest.pooled", group_a=xs, group_b=ys, alternative=alt, alpha=0.025)
        add("ttest.welch", group_a=xs, group_b=ys, alternative=alt, alpha=0.025)
        add("ttest.paired", group_a=xs, group_b=ys[:17], alternative=alt, alpha=0.025)
        add("pearson", group_a=xs, group_b=ys[:17], alternative=alt, alpha=0.025)
        add(
            "spearman",
            group_a=[round(x) for x in xs],
            group_b=[round(y) for y in ys[:17]],
            alternative=alt,
        )
    add("describe", values=[-3.5, 0, None, 12.875, 12.875], nan_policy="omit")
    add("describe", values=[-9.0])
    add(
        "ttest.paired",
        group_a=[1, None, 5, 6, 8],
        group_b=[0, 2, None, 4, 6],
        nan_policy="omit",
    )
    add("ttest.one", values=[9, 9, 9])
    add("ttest.welch", group_a=[1, 2], group_b=[3])
    add("pearson", group_a=[1, 2, 3, 4], group_b=[-2, -4, -6, -8], alternative="greater")
    add("spearman", group_a=[1, 2, 2, 4], group_b=[4, 2, 2, 1], alternative="less")
    add("ci.mean", values=[1e16, 1e16 + 2, 1e16 + 6, 1e16 + 10], alpha=0.1)
    add("ci.wilson", k=0, n=11, alpha=0.01)
    add("ci.wilson", k=11, n=11, alpha=0.01)
    add("ci.proportion_exact", k=0, n=11, alpha=0.01)
    add("ci.proportion_exact", k=11, n=11, alpha=0.01)
    add("ci.median_exact", values=[-1, 0, 10], alpha=0.05)
    add("chisquare", table=[[1, 0, 3], [0, 4, 1]])
    add("chisquare", table=[[1, 0], [2, 0]])
    add("adjust.pvalues", values=[0, 0.034, 0.034, 1, 0.0001], correction="holm")
    add("adjust.pvalues", values=[0, 0.034, 0.034, 1, 0.0001], correction="bonferroni")
    # Phase-2 public-data holdout, disjoint from generated parity fixtures.
    # A computational demonstration; no causal or scientific hypothesis asserted.
    masses = [mass, col(c, "body_mass_g"), gentoo]
    add("anova.oneway", groups=masses)
    add("anova.welch", groups=masses)
    add("anova.posthoc_welch", groups=masses)
    add("rank.kruskal", groups=masses)
    add("rank.mannwhitney", group_a=mass, group_b=gentoo)
    add("rank.mannwhitney_exact", group_a=mass[:28], group_b=gentoo[:30])
    add("rank.wilcoxon", group_a=bill_length, group_b=bill_depth)
    add("rank.wilcoxon_exact", group_a=bill_length[:48], group_b=bill_depth[:48])
    add("diagnostics.levene", groups=masses)
    add("diagnostics.normality", values=mass)
    add("diagnostics.outliers", values=mass)
    add("diagnostics.vif", x=[[float(r[key]) for key in cols] for r in rows])
    add("effect.hedges_g", group_a=mass, group_b=gentoo)

    def female(rs):
        return sum(r["sex"] == "female" for r in rs)

    def known(rs):
        return sum(r["sex"] in ("male", "female") for r in rs)

    add("ztest.one", k=female(a), n=known(a), p0=0.5)
    add("ztest.two", k_a=female(a), n_a=known(a), k_b=female(g), n_b=known(g))
    add("distribution", family="normal", operation="cdf", x=3700, loc=3700, scale=500)
    # Phase-3 public teaching observations, no causal/confirmatory claims.
    # Predictors use measurements, not IDs or response-derived values.
    predictors = [[float(r["bill_length_mm"]), float(r["bill_depth_mm"])] for r in a]
    add("regression.linear", x=predictors, y=mass)
    add("regression.linear_hc3", x=predictors, y=mass)
    sexed = [r for r in a if r["sex"] in ("female", "male")]
    binary_x = [[float(r["bill_length_mm"]), float(r["bill_depth_mm"])] for r in sexed]
    binary_y = [int(r["sex"] == "male") for r in sexed]
    add("regression.logistic", x=binary_x, y=binary_y)
    add("regression.probit", x=binary_x, y=binary_y)
    # A synthetic count response is clearly labelled rather than pretending
    # a continuous biological measurement is a Poisson count.
    poisson_x = [[i / 10, (i % 5) - 2] for i in range(45)]
    poisson_y = [(i * i + 3 * i) % 7 for i in range(45)]
    add("regression.poisson", x=poisson_x, y=poisson_y)
    add("power.means", delta=125, sd=400, power=0.9, alternative="greater")
    add("power.proportions", p_a=0.4, p_b=0.5, power=0.85)
    add("bayes.beta_binomial", k=female(a), n=known(a), prior_a=0.5, prior_b=0.5)
    add(
        "permutation.mean",
        group_a=mass[:20],
        group_b=gentoo[:20],
        repetitions=333,
        seed=4294967295,
    )
    add("bootstrap.mean", values=mass[:30], repetitions=333, seed=2147483648)
    return cases
