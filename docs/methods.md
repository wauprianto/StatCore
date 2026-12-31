# Method guide

All 33 method identifiers in StatCore 1.1.3 are available as `statcore_labs.analyze(method, **params)`. For CLI use `statcore test METHOD --input params.json`. Supply just the parameter object in that file. The shared wire format wraps it as `{"method":"ttest.welch","params":{"group_a":[1,2],"group_b":[3,5]}}`. The registry lists direct Python call paths. JSON Schema validates the message shape. Python validates method-specific combinations and mathematical constraints.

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


## V3 advanced methods

See [Advanced statistical intelligence](advanced.md) for regression, ANOVA, rank tests, bounded resampling, Bayesian proportions and multiplicity correction.


The original 25 stable identifiers remain supported; new diagnostics and advanced results are documented in the [Research Intelligence guide](research-intelligence.md).

## Numerical range (1.1.3)

Mean contrasts and standardized inference retain nearby origins until comparisons are formed. For scale-dependent variance fields that would overflow or fall below the normal representable range of IEEE 754 binary64, StatCore returns `INVALID_INPUT_OR_RANGE` rather than a fabricated zero. Mean intervals and t tests use scaled SD where possible. If a nonzero interval width is smaller than the representable spacing of the estimate, `INTERVAL_ROUNDED_TO_ESTIMATE` flags rounded bounds. Exact input precision already lost during numeric parsing cannot be recovered. Center or rescale observations when appropriate to the estimand; document that transformation.
