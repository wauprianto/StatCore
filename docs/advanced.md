# Advanced methods · API v1

All methods use `analyze(method, **params)` in Python and `analyze(method, params)` in TypeScript. Studio performs calculation inside its existing worker; no data upload or backend is required. The result retains contract v1 with structured assumptions, warnings, decisions, intervals, diagnostics and SDK provenance. A method being available does not establish its scientific assumptions.

See also [HC3 and post-hoc tests](research-intelligence.md), [probit and Poisson regression](methods.md#glms) and the [complete registry](../packages/contracts/methods.json).

## Method identifiers and input

| Method | Parameters | Interpretation |
|---|---|---|
| `regression.linear` | `x` numeric row-major predictor matrix, `y` numeric outcomes, optional `alpha` | OLS with intercept, overall F-test, classical (not heteroskedastic-robust) standard errors, coefficients and R² |
| `regression.logistic` | numeric matrix `x`, binary 0/1 `y`, `alpha` | Unpenalized logistic MLE with intercept, likelihood-ratio test, Wald coefficient intervals, McFadden R² |
| `anova.oneway` | `groups` array of independent numeric vectors, `alpha` | Classical F; equal residual variances and independent observations |
| `anova.welch` | same groups | Welch-corrected F, unequal variances; requires positive sample variances |
| `rank.mannwhitney` | `group_a`, `group_b`, `alpha`, `alternative` | U for A, tie-corrected normal approximation without continuity correction |
| `rank.wilcoxon` | paired `group_a`, `group_b`, `alpha`, `alternative` | W+ (positive rank sum), zero differences omitted, tie-corrected normal approximation |
| `rank.kruskal` | `groups`, `alpha` | Tie-corrected H, asymptotic chi-square, equality of rank distributions |
| `bootstrap.mean` | `values`, optional `repetitions`, `seed`, `alpha` | Percentile Monte Carlo confidence interval and bootstrap standard error |
| `permutation.mean` | `group_a`, `group_b`, optional `repetitions`, `seed`, `alpha`, `alternative` | Seeded random reallocations, conservative plus-one p-value |
| `bayes.beta_binomial` | successes `k`, trials `n`, optional `prior_a`, `prior_b`, `alpha` | Beta posterior, equal-tailed credible interval (not confidence interval), predictive success probability |
| `adjust.pvalues` | `values` (p-values), optional `correction`, `alpha` | Holm, Bonferroni or Benjamini–Hochberg (BH) adjusted p-values for a prespecified testing family |

### Model diagnostics and interpretation

Regression outputs coefficient estimates, standard errors, p-values and intervals in the original predictor units. Linear diagnostics include residuals, fitted values, adjusted R², leverage, Cook's distances, variance inflation factors and Durbin–Watson. Logistic diagnostics include log likelihood, deviance, AIC/BIC, Brier score, fitted probabilities and residuals. They are in-sample diagnostics, not out-of-sample validation or causal evidence. Rank-deficient models, unusable variance, complete/separated or nonconvergent logistic fits return invalid rather than invented finite inferential values. Regressions permit at most 5,000 rows and 20 predictors; missing/nonfinite values are rejected, not silently imputed. Inspect residuals, independent sampling, link/model specification, and influential observations. Coefficient p-values are not corrected automatically.

Classical ANOVA follows the common within-group variance assumption; Welch ANOVA relaxes that assumption, not independence. An omnibus rejection does not identify differing pairs. The rank tests are not automatically tests of medians unless suitable distributional assumptions hold. The signed-rank method assumes symmetric nonzero differences; warnings mark small-sample asymptotic inference. For exact conditional inference, explicitly select [`rank.mannwhitney_exact` or `rank.wilcoxon_exact`](methods.md#conditional-rank-tests). These separate IDs have smaller sample limits. Kruskal–Wallis uses the asymptotic reference distribution. Group comparisons allow up to 30 groups and 50,000 observations. Degenerate samples fail closed.

Resampling uses shared xorshift32 with integer seeds 1 to 2³²−1, default 12345, 100–20,000 repetitions and a bounded draw budget. Percentile bootstrap assumes independent units and may be inappropriate for skewed small samples or dependence. Permutations require exchangeability under the null; the plus-one adjustment avoids a simulated p-value of zero. Save seed and repetitions to reproduce results. The Beta prior shapes are in [0.1, 10,000]; trials range from 0 to 100,000. The posterior depends on prior and likelihood; it is not frequentist coverage. Holm/Bonferroni control family-wise error; BH controls FDR under appropriate independence/positive dependence. Define the test family before examining p-values.

## Reproducible examples

```python
from statcore_labs import analyze

fit = analyze(
    "regression.linear",
    x=[[1, 2], [2, 1], [3, 4], [4, 2], [5, 5], [6, 3]],
    y=[5, 8, 9, 12, 12, 17],
)
if fit["status"] == "ok":
    print(fit["details"]["coefficients"])

posterior = analyze("bayes.beta_binomial", k=14, n=20, prior_a=1, prior_b=1)
print(posterior.to_json())
```

```typescript
import { analyze } from "@wauprianto/statcore";
const result = analyze("anova.welch", {
  groups: [[12,13,11,15,14],[16,18,17,19,15],[13,14,15,12,15]]
});
console.log(result);
```

These examples use the local SDKs. Studio supports numeric rows or CSV column selection for regression, one group per line for ANOVA/rank groups and exports JSON/CSV or a Markdown research record with parameters, result and provenance. The report may contain original inputs; review before sharing. All calculation history is session-local. No third-party AI or database is involved.

Run `python scripts/benchmark_v3.py` after building the TypeScript SDK to measure repeated local runtimes on synthetic inputs. Timings are hardware/environment dependent and exclude process startup. The benchmark is not a claim of production concurrency or universal method accuracy.
