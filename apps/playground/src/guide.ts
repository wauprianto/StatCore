import type { Method } from "@wauprianto/statcore";

// Calculation, interpretation and approximate time cost for n observations.
export const notes: Record<Method, [string, string, string]> = {
  describe: [
    "Sort observations for type 7 quantiles. Sample variance uses n − 1 and population variance uses n.",
    "Review the omitted count and outliers before choosing a measure of center. Undefined moments appear as null.",
    "O(n log n)",
  ],
  distribution: [
    "Use cdf for P(X ≤ x), sf for P(X > x), pdf for density and ppf for quantiles. A quantile input must lie strictly between 0 and 1.",
    "Normal and Student t support these four operations. Chi-square supports cdf and sf in TypeScript. Use Python for binomial or logsf. A tiny tail can round to zero.",
    "Scalar, iterative",
  ],
  "ttest.one": [
    "t = (mean − μ₀) / (s / √n) with n − 1 degrees of freedom.",
    "Use independent observations. For a small sample check for strong skew or outliers. Cohen’s d scales the difference by sample SD.",
    "O(n)",
  ],
  "ttest.welch": [
    "With u = s²A/nA and v = s²B/nB, divide mean(A) − mean(B) by √(u + v). The reference t distribution uses Welch–Satterthwaite degrees of freedom.",
    "Choose independent groups. Unequal variances are allowed. A positive effect means group A has the larger sample mean. Check outliers and the interval as well as p.",
    "O(n)",
  ],
  "ttest.pooled": [
    "Pool within-group variance using nA − 1 and nB − 1 as weights. Divide the mean difference by the resulting pooled standard error.",
    "Use independent samples with a defensible common population variance. Consider Welch when this assumption is doubtful.",
    "O(n)",
  ],
  "ttest.paired": [
    "Apply a one-sample t-test to the row-wise differences A − B. The null mean difference is zero.",
    "Match the same unit across columns. Assess independence between pairs and the distribution of differences. Omission removes both entries in a pair.",
    "O(n)",
  ],
  "ztest.one": [
    "Compare k/n to the null proportion p₀ using √(p₀(1 − p₀)/n) as standard error.",
    "Use independent Bernoulli trials. Review small expected counts before relying on a normal approximation.",
    "O(1)",
  ],
  "ztest.two": [
    "Compare kA/nA − kB/nB using a pooled success rate under the equal-proportion null.",
    "Count independent trials in separate groups. Low expected successes or failures weaken the approximation.",
    "O(1)",
  ],
  chisquare: [
    "Sum (O − E)²/E over the cells of a contingency table. Degrees of freedom equal (rows − 1)(columns − 1). No continuity correction is applied.",
    "Use integer counts with independent units. Inspect expected counts and Cramér’s V. A rejection alone cannot identify responsible cells.",
    "O(rows × columns)",
  ],
  pearson: [
    "Standardize the centered cross-product to obtain r. Test zero population correlation under the bivariate normal model.",
    "Use at least three independent pairs. Plot the observations first to check linearity and influential points. Correlation alone cannot establish causality.",
    "O(n)",
  ],
  "ci.mean": [
    "Add and subtract the critical Student t quantile times s/√n from the sample mean.",
    "For independent sampling, repeated intervals have the stated coverage under the model. Check normality for small samples.",
    "O(n)",
  ],
  "ci.wilson": [
    "Invert the two-sided score test for a binomial success proportion. The interval stays within [0, 1].",
    "Use independent trials with a common probability. Zero or all successes still yield an interval with positive width.",
    "O(1)",
  ],
  "ci.median_exact": [
    "Invert a binomial sign test at probability 1/2 and select the corresponding sample order statistics as confidence limits.",
    "Use independent observations from the same distribution. The interval is discrete and may be conservative. Very small samples may not admit two finite bounds at the requested level; the SDK returns an error instead of reporting misleading coverage. At most 1,000 observations. Inspect the attained coverage and limits.",
    "O(n log n)",
  ],
  "ci.proportion_exact": [
    "Invert the binomial tails to obtain two-sided Clopper–Pearson limits; the endpoints are zero or one for all-failure or all-success samples.",
    "Use integer successes k and positive trials n with independent Bernoulli outcomes and a common success probability. The interval is generally conservative, especially with small samples. At most 100,000 trials.",
    "Scalar, iterative",
  ],
  "power.means": [
    "For equal groups, round up 2σ²(zcritical + zpower)²/δ². δ is the signed target difference.",
    "Use a realistic common SD and choose the direction in advance. Report the per-group size separately from the total. Allow for attrition.",
    "Scalar, iterative",
  ],
  "power.proportions": [
    "Combine a pooled normal standard error under the null with separate alternative rates. Divide the squared weighted sum by (pA − pB)² and round up.",
    "Enter two distinct rates strictly between zero and one. The normal approximation can be poor for rare outcomes.",
    "Scalar, iterative",
  ],
  "regression.linear": [
    "Fit a full-rank design with an intercept by QR. The overall F-test compares all slopes to zero. Coefficients use original units.",
    "Check independent errors, linearity, constant variance and residual diagnostics. Classical standard errors assume a correctly specified model. Supply at most 5,000 rows and 20 predictors.",
    "O(np²), p predictors",
  ],
  "regression.logistic": [
    "Model log odds through an intercept and slopes. The likelihood-ratio test compares the model to an intercept alone. Coefficient intervals use Wald standard errors.",
    "Use 0/1 responses and independent observations. Check separation and convergence. These fitted probabilities describe the training sample. At most 5,000 rows and 20 predictors.",
    "O(iterations × np²)",
  ],
  "regression.probit": [
    "Fit a binomial model with P(Y=1 | X)=Φ(Xβ), where Φ is the standard-normal CDF. Compare the fitted model with an intercept-only model using a likelihood-ratio chi-square reference.",
    "Supply binary 0/1 outcomes, a full-rank numeric predictor matrix and independent observations; an intercept is automatic. Coefficients are on the latent normal scale, not odds ratios. Wald intervals and likelihood-ratio p-values are approximate. Review separation, convergence and in-sample fit. At most 5,000 rows and 20 predictors.",
    "O(iterations × np²)",
  ],
  "regression.poisson": [
    "Fit a Poisson generalized linear model with E(Y | X)=exp(Xβ). Compare the fitted model with the intercept-only model using a likelihood-ratio chi-square reference.",
    "Supply independent nonnegative integer counts (at most 1e9 each). Conditional variance equals the mean under the Poisson model; check the Pearson dispersion diagnostic. Model-based Wald intervals and p-values are not robust to overdispersion or dependence. The model fits counts, not rates with an exposure offset. At most 5,000 rows and 20 predictors.",
    "O(iterations × np²)",
  ],
  "anova.oneway": [
    "Compare between-group to within-group mean squares with an F-test of equal population means.",
    "Use independent groups, approximately normal errors and a shared variance. A rejection alone does not identify which means differ.",
    "O(n)",
  ],
  "anova.welch": [
    "Weight groups by sample size divided by sample variance. Use the corrected F reference for the equal-means null.",
    "Groups must be independent with positive sample variances. Check group distributions and plan any follow-up comparisons separately.",
    "O(n)",
  ],
  "rank.mannwhitney": [
    "Compute U for sample A from pooled midranks. The normal approximation accounts for ties and omits continuity correction.",
    "Use independent samples. Differences in distribution shape can also affect the test. Avoid a median-only interpretation without similar shapes.",
    "O(n log n)",
  ],
  "rank.mannwhitney_exact": [
    "Compute U for sample A and evaluate its exact conditional null distribution over allocations of pooled midranks. Ties are retained; a two-sided p-value is twice the smaller inclusive tail, capped at one.",
    "Use independent groups under the exchangeability null, at most 64 pooled observations. Exact inference does not prove a pure median shift; examine group shapes and report the chosen alternative.",
    "Bounded dynamic programming",
  ],
  "rank.wilcoxon": [
    "Remove zero paired differences, rank absolute differences and sum ranks with a positive sign. Use the tie-corrected normal approximation.",
    "Check pairing and approximate symmetry of differences. Verify the remaining pair count. For small samples with a valid exact setup, consider Exact Wilcoxon signed-rank.",
    "O(n log n)",
  ],
  "rank.wilcoxon_exact": [
    "Omit zero differences, rank nonzero absolute differences using midranks, sum positive ranks, and evaluate the exact conditional null distribution of sign allocations. The two-sided p-value is twice the smaller inclusive tail, capped at one.",
    "Check matching, independence between pairs and symmetry of differences under the null. At most 64 original pairs. Report the chosen alternative, tied ranks and zero omissions.",
    "Bounded dynamic programming",
  ],
  "rank.kruskal": [
    "Compare pooled rank sums across groups using tie-corrected H with an asymptotic chi-square reference.",
    "Use independent samples. A significant result indicates distributional differences. Comparing medians requires extra assumptions about shape.",
    "O(n log n)",
  ],
  "bootstrap.mean": [
    "Resample observations with replacement and compute the requested percentiles of the B resampled means.",
    "The data should represent independent sampling units. For small or skewed samples, check stability across seeds. Save the seed and repetition count.",
    "O(Bn + B log B)",
  ],
  "permutation.mean": [
    "Randomly reassign labels under the exchangeability null. Use (extreme count + 1)/(B + 1) for B permutations.",
    "Group labels must be exchangeable under the null. This simulation has finite resolution. Record the seed and the alternative.",
    "O(Bn)",
  ],
  "bayes.beta_binomial": [
    "A Beta(a, b) prior updated by k successes among n trials yields Beta(a + k, b + n − k). Report the posterior mean and equal-tailed limits.",
    "The credible interval depends on the prior and binomial sampling assumptions. Vary the prior to check sensitivity. Zero trials return the prior.",
    "Scalar, iterative",
  ],
  "adjust.pvalues": [
    "Adjust a predefined family of p-values. Holm and Bonferroni control family-wise error. Benjamini–Hochberg targets false discovery rate.",
    "Define the family before testing. Check independence or positive dependence for BH. Compare adjusted values to your chosen α.",
    "O(n log n)",
  ],
  "diagnostics.normality": [
    "Combine transformed skewness and kurtosis into K² = Z²skew + Z²kurtosis, compared with chi-square(2).",
    "Requires at least 20 independent observations; the approximation may be weak near the lower bound. A non-significant result does not prove normality. Inspect the Q–Q plot and study design.",
    "O(n)",
  ],
  "diagnostics.levene": [
    "Apply one-way ANOVA to absolute deviations from each group median (Brown–Forsythe).",
    "Groups must be independent. Unequal variance is not established or disproved by a single diagnostic; prefer a test compatible with the study design.",
    "O(n log n)",
  ],
  "diagnostics.outliers": [
    "Compute type-7 quartiles and flag values below Q₁ − 1.5×IQR or above Q₃ + 1.5×IQR.",
    "These descriptive flags are not tests of contamination. Investigate data quality and retain original observations unless justified otherwise.",
    "O(n log n)",
  ],
  "diagnostics.vif": [
    "Compute variance inflation factor 1/(1−R²ⱼ) for each predictor in a centered full-rank predictor matrix.",
    "Perfect collinearity is undefined and reported as invalid. VIF is descriptive; common cutoffs (5 or 10) are contextual heuristics, not universal rules.",
    "O(np²), p predictors",
  ],
  spearman: [
    "Correlate average ranks. Approximate the null test using a t reference with n−2 degrees of freedom.",
    "Use independent paired observations and inspect ties. The p-value is approximate, especially with small samples. A monotonic association is not causal.",
    "O(n log n)",
  ],
  "effect.hedges_g": [
    "Multiply the pooled-SD standardized mean difference by 1−3/(4df−1), with df=nA+nB−2.",
    "Use independent groups and check the plausibility of the pooled standardization. This effect estimate alone has no confidence interval or significance test.",
    "O(n)",
  ],
  "anova.posthoc_welch": [
    "Apply the Welch unequal-variance t-test to every pair and adjust all p-values together using Holm’s step-down method.",
    "Define the full comparison family in advance. The method reports each adjusted decision, not an omnibus p-value or a Tukey HSD test.",
    "O(n + k² log k), k groups",
  ],
  "regression.linear_hc3": [
    "Fit OLS by QR, then compute HC3 sandwich covariance using squared residuals divided by (1−leverage)².",
    "Robust inference addresses heteroskedasticity, not correlated errors or model misspecification. Reference coefficient t and joint Wald F tests are approximations; high leverage requires caution.",
    "O(np²)",
  ],
};
