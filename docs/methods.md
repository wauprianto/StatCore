# Method guide

All 39 method identifiers in StatCore 1.2.1 are available as `statcore_labs.analyze(method, **params)`. For CLI use `statcore test METHOD --input params.json`. Supply just the parameter object in that file. The shared wire format wraps it as `{"method":"ttest.welch","params":{"group_a":[1,2],"group_b":[3,5]}}`. The [registry](../packages/contracts/methods.json) lists direct Python call paths. See the [runtime matrix](studio.md#supported-surface) for the subset of distribution operations available to TypeScript and Studio. JSON Schema validates the message shape. Python validates method-specific combinations and mathematical constraints.

For arrays use finite one-dimensional numbers. The default nan_policy is raise. With omit, NaN and None are dropped, jointly for paired samples. Infinities are invalid. Check sampleSizes and possible selection bias. Tests use alpha 0.05 unless supplied, with two-sided, greater or less alternatives where supported. Direction refers to A minus B. H0 shows the boundary for one-sided tests. Decisions compare unrounded p to alpha with equality counted as rejection. Interpret the magnitude and uncertainty alongside the decision.

| Method | Required params | Calculation and limits |
|---|---|---|
| describe | values | Type 7 linear quartiles, population variance with divisor n and sample variance with divisor n−1. Bias-corrected skew and excess kurtosis require at least 3 and 4 observations and nonconstant values. Undefined moments are null. |
| distribution | family, operation, x | normal with loc and positive scale, standard t or chi2 with positive df, binomial with n and p. Use pdf for continuous laws, pmf for binomial, cdf, sf, logsf or ppf. Quantile probabilities are strictly inside (0,1). Use sf for P(X>x). Nonfinite outputs produce an invalid result. |
| ttest.one | values | Tests mean against mu (default 0). t = (mean−mu)/(s/√n), df=n−1. Cohen d uses sample SD. |
| ttest.paired | group_a, group_b | One-sample t on matched differences with H0 mean difference zero. Use independent pairs. Cohen d uses the difference SD. |
| ttest.welch | group_a, group_b | Independent means. With u=sA²/nA and v=sB²/nB, SE=√(u+v), df=(u+v)²/(u²/(nA−1)+v²/(nB−1)). Default for ttest_independent. |
| ttest.pooled | group_a, group_b | Equal population variances assumed. df=nA+nB−2. Pool variances weighted by their degrees of freedom. Set equal_var=True on ttest_independent. |
| ci.mean | values | Two-sided mean ± t critical × sample SE. Constant data produces a warning and zero width. |
| ci.wilson | k, n | Wilson score interval for a binomial proportion. Allows zero or all successes. |
| ztest.one | k, n, p0 | Normal approximation using SE under H0, √(p0(1−p0)/n). Includes a Wilson interval. |
| ztest.two | k_a, n_a, k_b, n_b | Independent proportions. Under H0 pool successes and trials and multiply pooled variance by (1/nA+1/nB) before taking the square root. |
| chisquare | table | Independence test on a rectangular integer count table. Sum (O−E)²/E, df=(rows−1)(cols−1). No Yates correction. Reports expected counts and Cramér V. |
| pearson | group_a, group_b | H0 population correlation zero. Uses the exact null law of r under independent bivariate normal pairs. At least three complete pairs. Check linearity and influential observations. |
| power.means | delta, sd | Plan equal group sizes given signed difference and assumed common positive SD. |
| power.proportions | p_a, p_b | Plan equal arms for two interior Bernoulli rates. Specify direction consistently with their difference. |

The t family requires at least two observations per sample and a nonzero SE. Assess independent sampling and normality of observations or paired differences for small samples. Reported independent-sample Cohen d uses pooled within-group SD even for Welch. A one-sided t interval uses a null endpoint plus a bound label. Proportion tests use independent Bernoulli trials. A small expected count (below 5) flags possibly unreliable asymptotics in z and chi-square tests. No automatic method substitution occurs.

For sample planning the default power is 0.8. Use 0.5 < power < 1 and 0 < alpha < 0.5. Compute ceiling of ((z_critical S0 + z_power S1)/|delta|)², with minimum 2 per arm. Use upper tail alpha/2 for two-sided, alpha for directional tests. For two means S0=S1=√2 sd. For proportions S0=√(2m(1−m)), m=(pA+pB)/2, S1=√(pA(1−pA)+pB(1−pB)). This planning approximation omits the small opposite tail. Verify assumptions before using the estimate for study design.

## Five more examples

```python
from statcore_labs import analyze

print(analyze("describe", values=[1, 2, 3, 4])["details"]["iqr"])  # 1.5
print(analyze("distribution", family="binomial", operation="pmf", x=2, n=4, p=0.5)["estimate"])
print(analyze("ci.wilson", k=0, n=10)["confidenceInterval"])
print(analyze("chisquare", table=[[30, 20], [20, 30]])["statistic"])  # 4
print(analyze("power.means", delta=1, sd=2)["estimate"]["value"])  # 63 per arm
```

Check status before using results. Invalid requests return a stable error code. Unsupported methods return unsupported. Null fields indicate inapplicable or undefined quantities. Backend versions appear in provenance. Preserve the original input separately to repeat an analysis. Float64 rounding, extreme scales and underflow limit precision. A zero p-value needs a boundary or precision check. No automatic decision should be made from a rounded result.

Technical references include [SciPy t-test](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.ttest_ind.html), [Pearson correlation](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.pearsonr.html) and [NumPy quantile](https://numpy.org/doc/stable/reference/generated/numpy.quantile.html).


## Regression, groups and resampling

See [Advanced statistical intelligence](advanced.md) for regression, ANOVA, rank tests, bounded resampling, Bayesian proportions and multiplicity correction.


The [Research Intelligence guide](research-intelligence.md) covers diagnostics, Spearman correlation, Hedges’ g, HC3 and adjusted pairwise comparisons.

## Numerical range (1.1.3)

Mean contrasts and standardized inference retain nearby origins until comparisons are formed. For scale-dependent variance fields that would overflow or fall below the normal representable range of IEEE 754 binary64, StatCore returns `INVALID_INPUT_OR_RANGE` rather than a fabricated zero. Mean intervals and t tests use scaled SD where possible. If a nonzero interval width is smaller than the representable spacing of the estimate, `INTERVAL_ROUNDED_TO_ESTIMATE` flags rounded bounds. Exact input precision already lost during numeric parsing cannot be recovered. Center or rescale observations when appropriate to the estimand; document that transformation.

## Exact inference and generalized linear models (1.2.0)

### Conditional rank tests

- `rank.mannwhitney_exact`: compute U for group A, counting 1 for A>B and ½ for ties. Conditional on pooled observations and fixed group sizes, dynamic programming counts all allocations of integer doubled midranks. Exchangeability under H0 is essential; an effect should not be interpreted as a median difference without a suitable location-shift model. Max pooled n=64.
- `rank.wilcoxon_exact`: remove zero paired differences, take doubled midranks of absolute nonzero differences, and count each independent random sign pattern. Use the positive-rank sum W+. The exact null is justified by independently symmetric paired differences, not merely equal medians for arbitrary distributions. Max original pairs=64. No nonzero pairs returns `INSUFFICIENT_SAMPLE`.
- Both report inclusive lower and upper conditional tails; a two-sided p-value is min(1, 2 × min(tails)). Conditional ties are retained; counts are exact integers serialized as decimal text, while reported probabilities are binary64. Existing asymptotic rank methods retain their definitions. The [SciPy rank-test guide](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats.mannwhitneyu.html) also distinguishes no-tie exact distributions from conditional permutation inference.

### Distribution-free and exact intervals

- `ci.median_exact`: sort n values and choose the narrowest symmetric rank-index interval [X_(k), X_(n-k+1)] meeting 1−2P(B≤k−1)≥1−α for B∼Binomial(n, 0.5). Report nominal confidence and attained coverage separately. Under independent observations from a common continuous distribution with F(m)=0.5, attained coverage follows directly from the binomial count below the median; ties at a population median can make coverage conservative, not establish continuity. If even sample min/max cannot attain nominal coverage, return `INSUFFICIENT_SAMPLE`. Max n=1,000.
- `ci.proportion_exact`: Clopper–Pearson interval. Use lower beta quantile Beta(k,n−k+1) at α/2 (0 when k=0) and upper beta quantile Beta(k+1,n−k) at 1−α/2 (1 when k=n), with independent common-probability Bernoulli trials. Coverage is conservative and intervals may be wider than Wilson; use for the stated estimand, not complex sampling. Max n=100,000. Reference: [SciPy exact binomial interval](https://docs.scipy.org/doc/scipy/reference/generated/scipy.stats._result_classes.BinomTestResult.proportion_ci.html).

### GLMs

Both methods automatically include an intercept, center/scale predictors internally, and calculate estimates and standard errors in the original predictor units. Require full-rank finite designs (n≤5,000, p≤20), n>p+1, and finite identifiable unpenalized solutions. Constrained numerical range: absolute standardized coefficients and linear predictor at most 30. Complete/quasi separation, unavailable finite solutions and rank problems return an invalid result instead of a fitted model.

- `regression.probit`: independent Bernoulli response, μ=Φ(Xβ). Maximize Σ log Φ((2y−1)Xβ). Newton iterations use the observed negative Hessian (Wald coefficient inference); leverage uses expected information. Brier score and residuals are calculated on the estimation sample. Small outcome counts warn; inference is asymptotic, not a causal or external validation claim.
- `regression.poisson`: independent nonnegative integer counts, μ=exp(Xβ). Maximize Σ(y log μ−μ−log(y!)). Wald SE uses expected Fisher information with model dispersion fixed at 1. Pearson χ² / residual df is a heuristic dispersion diagnostic; greater than 1.5 triggers a warning. If dispersion assumptions fail, ordinary Poisson uncertainty is unreliable. No exposure adjustment, zero-inflated, negative-binomial or quasi-likelihood inference is provided. Counts ≤1e9.

Both test the slope vector against the intercept-only model via an asymptotic likelihood-ratio chi-square. They report coefficient z tests and nominal Wald intervals, in-sample fit, deviance and residual diagnostics; do not treat Brier score, likelihood, AIC/BIC or R² alone as out-of-sample predictive evidence.

[Version 1.2.1](releases/v1.2.1.md) corrects cancellation in TypeScript probit's log likelihood and deviance residuals for well-classified observations. Python already evaluates the log normal CDF directly. Very small finite residuals still do not prove a model's predictive validity. Near-dependent standardized designs are rejected at the QR-rank tolerance; designs above that tolerance may nevertheless be ill-conditioned, so review collinearity and stability. Poisson exposure durations must be comparable under the modeled count mean; differing exposure requires an offset model not supplied here. The overdispersion warning does not automatically adjust inference.
