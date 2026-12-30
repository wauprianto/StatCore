# Case study: Palmer Penguins · reproducible exploration

**Question:** How does body mass vary by penguin species, and how is body mass
associated with flipper and bill dimensions within Adelie penguins?

This educational analysis uses observations from adult foraging penguins from
the Palmer Archipelago, Antarctica. The original scientific study concerns
sexual dimorphism and environmental variability. Our narrower exploratory
analysis illustrates the SDK; it is not a replacement for that study.

## Dataset, analysis choices and reproduction

- Source: Horst, Hill and Gorman's curated [Palmer Penguins dataset](https://allisonhorst.github.io/palmerpenguins/reference/penguins.html),
  [DOI](https://doi.org/10.5281/zenodo.3960218). The original research is
  [Gorman, Williams and Fraser (2014)](https://doi.org/10.1371/journal.pone.0090081).
- Data: 344 records from three species. Four quantitative measurements are
  required; two incomplete records are omitted listwise. Included: 342, of
  which 151 Adelie, 68 Chinstrap, and 123 Gentoo. No record is excluded as an
  outlier. Sex, island and year are not used as model predictors.
- Data license: CC0, confirmed by the [authors](https://allisonhorst.github.io/palmerpenguins/articles/intro.html).
  See [attribution and fixed snapshot checksum](../examples/research-penguins-ATTRIBUTION.md).
- Units: body mass in grams; bill length/depth and flipper length in mm.
- Method specification: alpha 0.05, two-sided inference for rank correlation
  and Welch pairwise contrasts, all three species contrasts treated as one Holm
  family. Regression uses the three measurements as continuous predictors
  within Adelie only. These are pedagogical analysis choices, not a
  preregistered design.

From the repository root, in an environment with dependencies installed:

```sh
PYTHONPATH=packages/python/src python examples/research-penguins.py > penguins-report.json
Rscript examples/research-penguins-reference.R
```

The Python script verifies the data checksum, computes nine actual StatCore
methods, and exports parameters, complete-case policy, group order and structured
results (including SDK version). A separately runnable base R reference is
provided for the methods it supports. It uses no external packages. The
normality test and Hedges g do not rely on a base R test function here; the R
cross-check instead includes median Levene, Welch ANOVA and contrasts, VIF,
Spearman, Tukey fences and HC3.

## Observed results

The following were calculated locally from the fixed snapshot using StatCore
1.1 during development, with SciPy/NumPy independent reference calculations.
Rounded for presentation; the JSON output preserves full precision. An independent base R 4.6.0 run (WebR) matched all 23 compared numeric quantities from seven methods (relative tolerance 1e-8, absolute floor 1e-100), including F statistics, raw and adjusted pairwise p-values, IQR fences, Spearman rho and p-value, VIFs, HC3 coefficients and standard errors. Normality and Hedges g were checked against SciPy or analytic formulas, not base R here.

| Species | Included | Mean mass (g) | Sample SD (g) |
| --- | ---: | ---: | ---: |
| Adelie | 151 | 3700.66 | 458.57 |
| Chinstrap | 68 | 3733.09 | 384.34 |
| Gentoo | 123 | 5076.02 | 504.12 |

| Method | Result |
| --- | --- |
| Adelie mass normality | K² = 5.7212; p = 0.05723 |
| Median-centered Levene | F = 5.1203; p = 0.006445 |
| Adelie mass IQR | Q1 = 3350g; Q3 = 4000g; fences [2375, 4975]g; 0 flags |
| Welch ANOVA | F = 317.5723; p ≈ 3.09 × 10⁻⁶¹ |
| Adelie mass vs flipper length | Spearman ρ = 0.47549; approximate p ≈ 6.85 × 10⁻¹⁰ |
| Adelie vs Chinstrap mass | Hedges g ≈ −0.07395 |

Welch contrasts (order is first species minus second):

| Comparison | Mean difference (g) | Holm-adjusted p |
| --- | ---: | ---: |
| Adelie – Chinstrap | −32.43 | 0.58786 |
| Adelie – Gentoo | −1375.35 | 2.31 × 10⁻⁶⁴ |
| Chinstrap – Gentoo | −1342.93 | 6.83 × 10⁻⁴⁸ |

These results describe evidence for differing population means under the test
assumptions, not proof of an intrinsic species effect. The equal-variance null
is rejected, making Welch's unequal-variance design sensible; it was chosen in
advance for this example. Failure to reject normality for Adelie is not a
demonstration that its body masses are normally distributed. Spearman's
approximate p-value is specifically flagged for this sample size; its
correlation estimate remains descriptive.

Within Adelie, OLS with HC3 covariance produces in-sample R² = 0.50820 and
the following coefficients (the intercept is not meaningful outside the
observed measurement range):

| Predictor | Coefficient (g/mm) | HC3 standard error | VIF |
| --- | ---: | ---: | ---: |
| Bill length | 55.368 | 10.705 | 1.250 |
| Bill depth | 140.895 | 23.260 | 1.234 |
| Flipper length | 17.421 | 4.139 | 1.169 |

Low observed predictor VIFs do not address potential confounding. Sex, island,
year and other ecological measurements may matter, and the independence
assumption and nonlinear patterns have not been established. The simple
complete-case analysis may be biased if missingness is informative. We report
an exploratory association, not prediction validation, a causal estimate,
or a biological conclusion that applies outside the studied population.

## Benchmarking

Run the bounded synthetic benchmark from the repository root following
dependency installation and local TypeScript build:

```sh
PYTHONPATH=packages/python/src python scripts/benchmark_v11.py
PYTHONPATH=packages/python/src python scripts/benchmark_v11.py --python-only
```

The default benchmark uses seed 20261230, 300 observations per group, three
groups and three predictors, a warmup and five timed repeats. It times all
eight new methods, verifies successful results and reports median/minimum local
runtimes plus environment versions. Limits are 30–1000 rows and 1–20 repeats.
These timings are not numerical-accuracy tests, browser responsiveness
metrics or service throughput; machine-specific values may vary.
