# Research Intelligence · StatCore 1.1

Research Intelligence extends the existing statistical engine. Python uses
`analyze(method, **params)`; TypeScript uses `analyze(method, params)`. Both
return structured results, warnings, sample sizes, options and provenance.
The scientific validity of a study depends on its design, not merely whether
an engine returns status `ok`.

## Method guide

| Method ID | Parameters | Target and interpretation |
| --- | --- | --- |
| `diagnostics.normality` | `values`, `alpha` | D'Agostino–Pearson skewness and kurtosis omnibus normality test, approximate chi-square reference distribution |
| `diagnostics.levene` | `groups`, `alpha` | Median-centered Levene (Brown–Forsythe) test of equal population variances |
| `diagnostics.outliers` | `values` | Tukey's 1.5-IQR fences, with linearly interpolated quartiles; flags are exploratory |
| `diagnostics.vif` | numeric predictor matrix `x` (observations in rows) | Variance inflation factor per predictor: 1/(1−R²) of its auxiliary regression |
| `spearman` | `group_a`, `group_b`, `alpha`, `alternative`, `nan_policy` | Average-tie rank correlation, approximate p-value |
| `effect.hedges_g` | independent `group_a`, `group_b`, `nan_policy` | Bias-corrected pooled standardized mean difference; A minus B |
| `anova.posthoc_welch` | `groups`, `alpha` | Pairwise Welch two-sided t-tests with Holm family-wise error adjustment; not Tukey HSD or Games–Howell |
| `regression.linear_hc3` | numeric predictor matrix `x`, numeric outcome `y`, `alpha` | OLS coefficients with HC3 heteroskedasticity-consistent covariance and finite-sample t-reference inference |

### A diagnostic is not a gatekeeper

- Normality: skewness and kurtosis detect specific departures from normality.
  The null is normal sampling, not "the data are good". Failure to reject does
  not establish normality; large samples may detect small departures, whereas
  small samples lack power. The engine requires at least 20 observations;
  inspect Q–Q plots. For regression, examine residuals conditional on the
  model/design rather than demanding that every marginal variable be normal.
- Variance: median-centered Levene compares absolute deviations around each
  group median. Independent groups and meaningful quantitative observations are
  required. Failure to reject does not prove equal variances. Welch methods
  may be specified in advance without using Levene as a binary switch.
- Outliers: report fences and flagged observations, not an inferential test.
  Legitimate observations can lie outside fences, especially in skewed
  distributions. Inspect source records, measurement process and sensitivity
  to influential points before deciding to exclude anything; never silently
  remove records based on this diagnostic.
- VIF: high values indicate inflated coefficient variance due to linear
  relationships among predictors. Values like 5 or 10 are context-dependent
  rules of thumb, not universal decision thresholds. Centering/scaling improves
  numerical conditioning but does not remove multicollinearity. Constant or
  linearly dependent columns prevent unique coefficient estimation. VIF does
  not detect all nonlinear dependencies, omitted confounding or poor fit.

### Match the method to the scientific question

| Question | Candidate analysis | Important check |
| --- | --- | --- |
| Difference between two independent means | Welch t-test by default; Hedges g complements the raw difference | Independent units, meaningful mean; inspect sample variation and outliers |
| Difference between two paired means | Paired t-test | Intra-pair differences, independent pairs |
| Differences among ≥3 independent means | Welch ANOVA and prespecified Holm-adjusted pairwise Welch contrasts | Independent units, positive within-group variance |
| Monotonic association of paired measurements | Spearman rank correlation | Independent observation pairs, ties, monotonic pattern; not causal evidence |
| Conditional mean relationship with quantitative outcome | OLS with HC3 robust standard errors | Independence, linear conditional mean, adequate sample size, full rank and leverage |
| Distribution/variance questions | Normality or Levene as descriptive inferential diagnostics | Consider plots, context, sample size and the design |

Do not choose whichever method gives the smallest p-value. The table is
guidance, not an automatic statistical decision. Repeated measures, clustered
sampling, time dependence and survey weights require different models or
design-based methods; HC3 does not correct those dependencies. A failure to
reject is not acceptance of the null, and a rejection is not a scientific or
practical recommendation. Report the effect, uncertainty and study limitations.

### Advanced inference

Spearman is Pearson correlation on the ranks, using average ranks for tied
observations. The asymptotic p-value can be unreliable with small samples
or many ties. SciPy recommends permutation approaches for smaller samples;
this implementation does not claim exact permutation inference. Listwise
omission, if requested, must preserve pair alignment.

Hedges g multiplies the pooled-standard-deviation standardized mean
difference by the small-sample correction approximation J = 1 − 3/(4df−1), where
df = nA+nB−2. Its magnitude depends on the
chosen standardization; heterogeneity of variances complicates interpretation.
It is not a p-value or a universal measure of practical importance. Report raw
group summaries as well as the standardized estimate.

For multiple pairwise comparisons, choose the family in advance. With k
groups, all pairs form k(k−1)/2 hypotheses. Holm's step-down procedure adjusts
the ordered p-values cumulatively and controls family-wise error under arbitrary
dependence between valid constituent p-values. The individual Welch t-tests
are approximate and assume independent observations and adequate sample
behavior. Unadjusted p-values and nominal intervals must not be mistaken for
family-wise adjusted inference. No omnibus p-value is implied by the pairwise
method; an omnibus test and a planned contrast family serve distinct questions.

HC3 retains the OLS coefficient estimates. Let X include an intercept, e be
OLS residuals, and h be diagonal elements of the hat matrix. The robust
covariance is (X'X)^(-1) X' diag(e²/(1−h)²) X (X'X)^(-1), subject to usable rank
and leverage. Coefficient inference using the residual degrees of freedom is
approximate. HC3 can be numerically unstable at leverage approaching one; it
does not cure outliers, misspecification, endogeneity or confounding. Treat an
invalid fit as invalid, not as evidence of a zero effect.

## Reproducible research

Record the input data version or hash, variable choices, units, exclusion and
missing-data rules, prespecified hypotheses and alpha, method parameters,
engine version, result JSON and any random seed. Distinguish simulated data from
observed data. Graphs should use the exact input values or fitted values and
clear units, not illustrative curves presented as results. Save raw and
adjusted p-values separately. Explain all warnings and failed assumptions.

The browser computing design is local; nevertheless, exported reports may
contain sensitive values, labels, residuals or identifying information. Review
and redact reports before sharing, and never place private datasets into public
issues, logs or examples. See [the open Palmer Penguins case study](research-case-study.md)
for a fully reproducible public-data example.

## Primary numerical references

- SciPy, [normaltest](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.normaltest.html)
  and [levene](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.levene.html).
- R, [quantile, type 7](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/quantile.html).
- SciPy, [spearmanr](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.spearmanr.html).
- SciPy, [ttest_ind](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ttest_ind.html);
  R, [t.test](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/t.test.html)
  and [p.adjust](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/p.adjust.html).
- R, [lm](https://stat.ethz.ch/R-manual/R-devel/library/stats/html/lm.html);
  Statsmodels, [OLSResults.cov_HC3](https://www.statsmodels.org/stable/generated/statsmodels.regression.linear_model.OLSResults.cov_HC3.html)
  and [variance inflation factor](https://www.statsmodels.org/stable/generated/statsmodels.stats.outliers_influence.variance_inflation_factor.html).
- Hedges, L. V. (1981), *Distribution Theory for Glass's Estimator of Effect
  Size and Related Estimators*, [doi:10.3102/10769986006002107](https://doi.org/10.3102/10769986006002107).

### Ringkasan (Indonesia)

Periksa desain penelitian, independensi, visualisasi data, asumsi dan ukuran
efek sebelum menafsirkan p-value. Uji diagnostik bukan penentu metode otomatis;
HC3 tidak mengatasi perancu atau autokorelasi. Dokumentasikan data dan keputusan
analisis serta simpan versi engine dan hasil JSON agar dapat direproduksi.
