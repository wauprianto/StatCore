import type { Method, Params, Result } from "@wauprianto/statcore";
export const groups: [string, Method[]][] = [
  [
    "Hypothesis tests",
    [
      "ttest.welch",
      "ttest.one",
      "ttest.paired",
      "ttest.pooled",
      "ztest.one",
      "ztest.two",
      "chisquare",
      "pearson",
      "spearman",
    ],
  ],
  [
    "Explore",
    [
      "describe",
      "distribution",
      "ci.mean",
      "ci.wilson",
      "ci.median_exact",
      "ci.proportion_exact",
    ],
  ],
  ["Sample planning", ["power.means", "power.proportions"]],
  [
    "Modeling & groups",
    [
      "regression.linear",
      "regression.linear_hc3",
      "regression.logistic",
      "regression.probit",
      "regression.poisson",
      "anova.oneway",
      "anova.welch",
      "anova.posthoc_welch",
    ],
  ],
  [
    "Statistical diagnostics",
    [
      "diagnostics.normality",
      "diagnostics.levene",
      "diagnostics.outliers",
      "diagnostics.vif",
    ],
  ],
  [
    "Rank methods",
    [
      "rank.mannwhitney",
      "rank.mannwhitney_exact",
      "rank.wilcoxon",
      "rank.wilcoxon_exact",
      "rank.kruskal",
    ],
  ],
  [
    "Research methods",
    [
      "bootstrap.mean",
      "permutation.mean",
      "bayes.beta_binomial",
      "adjust.pvalues",
      "effect.hedges_g",
    ],
  ],
];
const a = [81, 85, 90, 87, 92],
  b = [76, 79, 83, 80, 85];
// Distinct full-rank synthetic design with no separated binary responses.
const glmPredictors = [
  [1, 0],
  [2, 1],
  [4, 0],
  [5, 2],
  [5, 1],
  [7, 3],
  [8, 1],
  [9, 0],
  [11, 4],
  [13, 4],
];
export const catalog: Record<Method, [string, string, Params]> = {
  "ttest.welch": [
    "Welch’s t-test",
    "Compare two independent means without assuming equal variance.",
    { group_a: a, group_b: b },
  ],
  "ttest.one": [
    "One-sample t-test",
    "Compare a sample mean with a specified population mean.",
    { values: a, mu: 80 },
  ],
  "ttest.paired": [
    "Paired t-test",
    "Test mean differences within matched pairs.",
    { group_a: a, group_b: b },
  ],
  "ttest.pooled": [
    "Pooled t-test",
    "Compare independent sample means assuming equal variance.",
    { group_a: a, group_b: b },
  ],
  "ztest.one": [
    "One-proportion z-test",
    "Compare an observed rate with a hypothesized rate.",
    { k: 60, n: 100, p0: 0.5 },
  ],
  "ztest.two": [
    "Two-proportion z-test",
    "Compare success rates across independent groups.",
    { k_a: 30, n_a: 50, k_b: 20, n_b: 50 },
  ],
  chisquare: [
    "Chi-square test",
    "Test independence in a contingency table of counts.",
    {
      table: [
        [30, 20],
        [20, 30],
      ],
    },
  ],
  pearson: [
    "Pearson correlation",
    "Measure linear association between paired observations.",
    { group_a: a, group_b: b },
  ],
  describe: [
    "Summary statistics",
    "Explore central tendency, variability and distribution shape.",
    { values: [5, 6, 8, 11, 11, 14, 15, 16, 19, 22, 25, 27] },
  ],
  distribution: [
    "Distributions",
    "Explore density, cumulative probability and tail areas.",
    { family: "normal", operation: "cdf", x: 1.96 },
  ],
  "ci.mean": [
    "Mean interval",
    "Estimate a population mean using a Student t interval.",
    { values: a },
  ],
  "ci.wilson": [
    "Wilson interval",
    "Estimate a binomial proportion using a score interval.",
    { k: 50, n: 125 },
  ],
  "ci.median_exact": [
    "Exact median interval",
    "Estimate a population median using binomial order-statistic limits.",
    { values: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10] },
  ],
  "ci.proportion_exact": [
    "Exact binomial proportion interval",
    "Estimate a success probability with Clopper–Pearson confidence limits.",
    { k: 3, n: 10 },
  ],
  "power.means": [
    "Two means",
    "Plan equal group sizes for a target difference in means.",
    { delta: 1, sd: 2, power: 0.8 },
  ],
  "power.proportions": [
    "Two proportions",
    "Plan equal group sizes for an expected change in rates.",
    { p_a: 0.6, p_b: 0.4, power: 0.8 },
  ],
  "regression.linear": [
    "Multiple linear regression",
    "Fit an intercept and numeric predictors; inspect coefficients and model diagnostics.",
    {
      x: [
        [1, 2],
        [2, 1],
        [3, 4],
        [4, 2],
        [5, 5],
        [6, 3],
        [7, 6],
        [8, 4],
      ],
      y: [5, 8, 9, 12, 12, 17, 17, 20],
    },
  ],
  "regression.logistic": [
    "Binary logistic regression",
    "Estimate binomial log-odds from numeric predictors and report model diagnostics.",
    {
      x: [
        [1, 2],
        [2, 1],
        [3, 4],
        [4, 2],
        [5, 5],
        [6, 3],
        [7, 6],
        [8, 4],
        [9, 4],
        [10, 3],
      ],
      y: [0, 1, 0, 0, 1, 0, 1, 1, 0, 1],
    },
  ],
  "regression.probit": [
    "Binary probit regression",
    "Estimate binary response probabilities with a standard-normal cumulative link.",
    { x: glmPredictors, y: [0, 1, 0, 1, 1, 0, 0, 1, 0, 1] },
  ],
  "regression.poisson": [
    "Poisson regression",
    "Model expected nonnegative integer counts using a log link and numeric predictors.",
    { x: glmPredictors, y: [0, 1, 3, 2, 4, 5, 2, 1, 7, 6] },
  ],
  "anova.oneway": [
    "One-way ANOVA",
    "Compare means of independent groups under a common-variance model.",
    {
      groups: [
        [12, 13, 11, 15, 14],
        [16, 18, 17, 19, 15],
        [13, 14, 15, 12, 15],
      ],
    },
  ],
  "anova.welch": [
    "Welch ANOVA",
    "Compare independent group means without assuming equal variances.",
    {
      groups: [
        [12, 13, 11, 15, 14],
        [16, 18, 17, 19, 15],
        [13, 14, 15, 12, 15],
      ],
    },
  ],
  "rank.mannwhitney": [
    "Mann–Whitney U",
    "Rank independent samples using a tie-corrected normal approximation.",
    { group_a: a, group_b: b },
  ],
  "rank.mannwhitney_exact": [
    "Exact Mann–Whitney U",
    "Compute small-sample rank inference from the exact null distribution.",
    { group_a: [1, 2, 2], group_b: [2, 3] },
  ],
  "rank.wilcoxon": [
    "Wilcoxon signed-rank",
    "Rank paired nonzero differences; report the positive rank sum.",
    { group_a: a, group_b: b },
  ],
  "rank.wilcoxon_exact": [
    "Exact Wilcoxon signed-rank",
    "Test paired differences using the exact sign-allocation null distribution.",
    { group_a: [2, 4, 2, 8], group_b: [1, 3, 2, 10] },
  ],
  "rank.kruskal": [
    "Kruskal–Wallis",
    "Compare rank distributions across independent groups.",
    {
      groups: [
        [12, 13, 11, 15, 14],
        [16, 18, 17, 19, 15],
        [13, 14, 15, 12, 15],
      ],
    },
  ],
  "bootstrap.mean": [
    "Bootstrap mean interval",
    "Reproducible percentile interval from seeded resampling.",
    {
      values: [5, 6, 8, 11, 14, 15, 16, 19, 22, 25],
      repetitions: 2000,
      seed: 12345,
    },
  ],
  "permutation.mean": [
    "Permutation test",
    "Seeded random allocations with a conservative plus-one p-value.",
    { group_a: a, group_b: b, repetitions: 2000, seed: 12345 },
  ],
  "bayes.beta_binomial": [
    "Beta–Binomial posterior",
    "Update a Beta prior after observing binomial successes; compute equal-tailed posterior credible limits.",
    { k: 14, n: 20, prior_a: 1, prior_b: 1 },
  ],
  "diagnostics.normality": [
    "Normality (D’Agostino–Pearson)",
    "Assess departure from normality with skewness and kurtosis; not proof of normality.",
    {
      values: [
        4, 7, 8, 9, 11, 12, 13, 14, 14, 15, 16, 16, 17, 18, 19, 20, 20, 21, 22,
        23, 24, 26, 29, 38,
      ],
    },
  ],
  "diagnostics.levene": [
    "Brown–Forsythe variance test",
    "Compare absolute deviations from group medians to assess variance homogeneity.",
    {
      groups: [
        [12, 13, 11, 15, 14],
        [16, 18, 17, 19, 15],
        [8, 14, 15, 12, 20],
      ],
    },
  ],
  "diagnostics.outliers": [
    "Tukey IQR outlier flags",
    "Flag observations outside quartile fences without deleting any data.",
    { values: [6, 8, 9, 10, 11, 12, 13, 14, 45] },
  ],
  "diagnostics.vif": [
    "Multicollinearity (VIF)",
    "Assess predictor variance inflation without a response variable.",
    {
      x: [
        [1, 2],
        [2, 1],
        [3, 4],
        [4, 2],
        [5, 5],
        [6, 3],
        [7, 6],
        [8, 4],
      ],
    },
  ],
  spearman: [
    "Spearman correlation",
    "Measure monotonic association using average ranks and approximate inference.",
    { group_a: [1, 2, 2, 4, 5, 7, 8, 9], group_b: [2, 3, 5, 4, 6, 6, 9, 8] },
  ],
  "effect.hedges_g": [
    "Hedges’ g",
    "Estimate the standardized mean difference with small-sample correction.",
    { group_a: a, group_b: b },
  ],
  "anova.posthoc_welch": [
    "Post-hoc Welch comparisons",
    "Compare all pairs of group means with Holm multiplicity adjustment.",
    {
      groups: [
        [12, 13, 11, 15, 14],
        [16, 18, 17, 19, 15],
        [8, 14, 15, 12, 20],
      ],
    },
  ],
  "regression.linear_hc3": [
    "Robust linear regression (HC3)",
    "Fit ordinary least squares with heteroskedasticity-consistent HC3 covariance.",
    {
      x: [
        [1, 2],
        [2, 1],
        [3, 4],
        [4, 2],
        [5, 5],
        [6, 3],
        [7, 6],
        [8, 4],
      ],
      y: [5, 8, 9, 12, 12, 17, 17, 20],
    },
  ],
  "adjust.pvalues": [
    "Multiple testing correction",
    "Adjust a family of p-values using Holm, Bonferroni or Benjamini–Hochberg.",
    { values: [0.003, 0.02, 0.04, 0.16, 0.7], correction: "holm" },
  ],
};
export const labels: Record<string, string> = {
  group_a: "Group A",
  group_b: "Group B",
  values: "Sample values",
  mu: "Null mean",
  k: "Successes",
  n: "Trials",
  k_a: "Successes A",
  n_a: "Trials A",
  k_b: "Successes B",
  n_b: "Trials B",
  p0: "Null proportion",
  p_a: "Expected rate A",
  p_b: "Expected rate B",
  power: "Target power",
  delta: "Expected difference",
  sd: "Common SD",
  df: "Degrees of freedom",
  x: "Value",
  table: "Counts by row",
  groups: "Independent groups (one group per line)",
  y: "Outcome values (one per predictor row)",
  prior_a: "Prior α (shape)",
  prior_b: "Prior β (shape)",
  repetitions: "Resampling repetitions",
  seed: "Random seed",
  correction: "Multiplicity correction",
  family: "Distribution",
  operation: "Function",
};
export function fieldLabel(m: Method, k: string) {
  if (k === "y") {
    if (m === "regression.logistic" || m === "regression.probit")
      return "Binary outcomes (0 or 1; one per predictor row)";
    if (m === "regression.poisson")
      return "Outcome counts (nonnegative integers; one per predictor row)";
  }
  return labels[k] || k;
}
export type Form = Record<string, string>;
export const MANUAL_INPUT_LIMIT = 5_000_000;
export const manualInputError =
  "Manual input exceeds 5 MB total. Use fewer observations.";
// The cheap character-count guard runs before posting to a worker, creating
// arrays or copying clipboard content into React state. UTF-8 bytes are checked
// in parameters() inside the worker before parsing.
export function manualInputTooLarge(form: Form, key?: string, length?: number) {
  let count = 0;
  for (const [name, value] of Object.entries(form)) {
    count += name === key && length !== undefined ? length : value.length;
    if (count > MANUAL_INPUT_LIMIT) return true;
  }
  if (key !== undefined && !Object.hasOwn(form, key)) count += length ?? 0;
  return count > MANUAL_INPUT_LIMIT;
}
export function sameForm(a: Form, b: Form) {
  const keys = Object.keys(a);
  return (
    keys.length === Object.keys(b).length &&
    keys.every((key) => Object.hasOwn(b, key) && a[key] === b[key])
  );
}
export function initial(m: Method): Form {
  return {
    ...Object.fromEntries(
      Object.entries(catalog[m][2]).map(([k, v]) => [
        k,
        Array.isArray(v) && v.some(Array.isArray)
          ? v.map((row) => (row as number[]).join(", ")).join("\n")
          : Array.isArray(v)
            ? v.join(", ")
            : String(v),
      ]),
    ),
    alpha: "0.05",
    alternative: "two-sided",
    nan_policy: "raise",
    df: "8",
  };
}
export function vector(v: string) {
  return v
    .trim()
    .split(/[,;\n\t]/)
    .flatMap((token) => token.trim().split(/\s+/))
    .map((t) => (!t || /^(nan|null|na)$/i.test(t) ? null : parseNumber(t)));
}
function parseNumber(v: string) {
  if (
    !/^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/.test(v.trim()) ||
    !Number.isFinite(+v)
  )
    throw Error("Use finite numbers separated by commas or line breaks.");
  return +v;
}
export const arrayKeys = ["group_a", "group_b", "values", "y"];
export const matrixKeys = ["table", "groups", "x"];
export const usesNanPolicy = (m: Method) =>
  /^(describe|ttest\.|ci\.mean|pearson$|spearman$|effect\.hedges_g$)/.test(m);
export const usesAlternative = (m: Method) =>
  /^(ttest|ztest|pearson|spearman|power|rank\.mannwhitney|rank\.wilcoxon|permutation)/.test(
    m,
  );
export const usesAlpha = (m: Method) =>
  ![
    "describe",
    "distribution",
    "diagnostics.outliers",
    "diagnostics.vif",
    "effect.hedges_g",
  ].includes(m);
export const usesMatrixX = (m: Method) =>
  m.startsWith("regression.") || m === "diagnostics.vif";
export function parameters(m: Method, f: Form): Params {
  if (manualInputTooLarge(f)) throw Error(manualInputError);
  let bytes = 0;
  const encoder = new TextEncoder();
  for (const value of Object.values(f)) {
    bytes += encoder.encode(value).length;
    if (bytes > MANUAL_INPUT_LIMIT) throw Error(manualInputError);
  }
  const p: Params = {};
  for (const k of Object.keys(catalog[m][2])) {
    if (arrayKeys.includes(k)) {
      if (!f[k].trim()) throw Error("Enter sample values.");
      p[k] = vector(f[k]);
      if (usesNanPolicy(m)) p.nan_policy = f.nan_policy;
    } else if (k === "table" || k === "groups" || (k === "x" && usesMatrixX(m)))
      p[k] = f[k].trim().split("\n").map(vector);
    else if (["family", "operation", "correction"].includes(k)) p[k] = f[k];
    else p[k] = parseNumber(f[k]);
  }
  if (m === "distribution" && f.family !== "normal") p.df = parseNumber(f.df);
  if (usesAlpha(m)) p.alpha = parseNumber(f.alpha);
  if (usesAlternative(m)) p.alternative = f.alternative;
  return p;
}
export const fmt = (x: unknown) =>
  typeof x === "number"
    ? x !== 0 && (Math.abs(x) < 0.0001 || Math.abs(x) >= 1e7)
      ? x.toExponential(3)
      : String(Number(x.toFixed(5)))
    : x == null
      ? "—"
      : String(x);
export function snippets(m: Method, p: Params) {
  const data = JSON.stringify(p);
  const py = data.replace(/\bnull\b/g, "None");
  return {
    Python:
      "from statcore_labs import analyze\n\nparams = " +
      py +
      '\nresult = analyze("' +
      m +
      '", **params)\nprint(result.summary("id"))',
    TypeScript:
      'import { analyze } from "@wauprianto/statcore";\n\nconst params = ' +
      data +
      ';\nconst result = analyze("' +
      m +
      '", params);\nconsole.log(result);',
  };
}
export function explain(r: Result) {
  if (r.method === "diagnostics.normality")
    return (
      (r.decision === "reject"
        ? "The test detects departure from normality."
        : "The test does not detect sufficient evidence of departure from normality.") +
      " This does not establish normality; examine a Q–Q plot, sample size and study design."
    );
  if (r.method === "diagnostics.levene")
    return (
      (r.decision === "reject"
        ? "The test indicates different group variances."
        : "There is insufficient evidence of different group variances.") +
      " Equal variance is not established by a non-significant result."
    );
  if (r.method === "diagnostics.outliers")
    return "Tukey fences flag unusual observations for investigation. A flag does not prove error and no observations are automatically removed.";
  if (r.method === "diagnostics.vif")
    return "VIF quantifies coefficient variance inflation due to predictor dependence. Thresholds are heuristics, not tests; consider design and interpretability.";
  if (r.method === "effect.hedges_g")
    return "Hedges’ g is the bias-adjusted mean difference (A minus B) standardized by the pooled sample SD. No p-value or interval is estimated by this method.";
  if (r.method === "anova.posthoc_welch")
    return "Review Holm-adjusted p-values for the whole family of pairwise Welch tests. No omnibus decision is returned; preserve the comparison family and study design.";
  if (r.method === "regression.linear_hc3")
    return "OLS coefficients are estimated with HC3 robust covariance. The robust joint F and coefficient t reference distributions are approximate; HC3 does not correct dependence, omitted variables or misspecification.";
  if (r.method === "regression.probit")
    return "Probit coefficients describe changes on a latent normal scale, not odds ratios or marginal probability changes. Review independent binary outcomes, convergence and model fit.";
  if (r.method === "regression.poisson")
    return "Poisson coefficients are on the log mean count scale. Exponentiating a coefficient gives a multiplicative expected-count ratio with other predictors fixed. Review overdispersion and study design; exposure offsets are not supported.";
  if (r.method === "ci.median_exact")
    return "The order-statistic confidence interval targets the population median under independent sampling. Discrete limits can have coverage above the nominal level; a wide interval is not an error.";
  if (r.method === "ci.proportion_exact")
    return "The two-sided Clopper–Pearson interval targets a common binomial success probability. Its coverage is at least nominal under independent Bernoulli trials; it does not estimate causality.";
  if (
    r.method === "rank.mannwhitney_exact" ||
    r.method === "rank.wilcoxon_exact"
  )
    return (
      (r.decision === "reject" ? "Reject H₀." : "Fail to reject H₀.") +
      " Interpret the exact null reference with the design and assumptions, not as proof of a median difference or equivalence."
    );
  if (r.method === "bayes.beta_binomial")
    return "The credible interval describes posterior uncertainty in the success probability, conditional on the Beta prior and observed data. It is not a frequentist confidence interval.";
  if (r.method === "bootstrap.mean")
    return "The seeded percentile bootstrap estimates sampling uncertainty under independent observations. Reuse the same seed and repetitions for reproducibility; very small or skewed samples can be unreliable.";
  if (r.method === "adjust.pvalues")
    return "Interpret adjusted p-values against α for the whole family of tests; Holm and Bonferroni control family-wise error, whereas Benjamini–Hochberg controls false discovery rate under suitable dependence assumptions.";
  if (r.pValue !== null)
    return (
      (r.decision === "reject"
        ? "Reject H₀. The data provide evidence against the null hypothesis"
        : "Fail to reject H₀. The evidence is insufficient to reject the null hypothesis") +
      " at α = " +
      r.alpha +
      ". " +
      (r.warnings.includes("SMALL_EXPECTED_COUNT")
        ? "Small expected counts may make the approximation unreliable."
        : "Check study design and practical importance before drawing conclusions.")
    );
  if (r.method === "describe")
    return (
      "Sample SD uses n − 1. Quartiles use linear interpolation. Missing values omitted: " +
      r.details.missing +
      "."
    );
  if (r.method === "distribution")
    return (
      {
        cdf: "Probability at or below x.",
        sf: "Probability above x.",
        pdf: "Density at x. Use an interval to obtain a probability.",
        ppf: "The x value corresponding to the specified cumulative probability.",
      } as Form
    )[String(r.options.operation)];
  if (r.method.startsWith("power"))
    return (
      "Plan for " +
      r.estimate?.value +
      " observations per group under the normal approximation. Allow separately for missing observations."
    );
  return (
    "The interval estimates the population " +
    r.estimate?.estimand +
    " using the " +
    r.confidenceInterval?.method +
    " method."
  );
}

export function matches(id: Method, search: string, group: string) {
  const tag: Partial<Record<Method, string>> = {
    "regression.linear": "ols regresi",
    "regression.linear_hc3": "hc3 robust standard errors heteroscedasticity",
    "diagnostics.normality": "normality normalitas skew kurtosis",
    "diagnostics.levene": "homogenitas variance levene brown forsythe",
    "diagnostics.outliers": "outlier iqr pencilan",
    "diagnostics.vif": "multicollinearity multikolinearitas vif",
    "anova.posthoc_welch": "post hoc multiple comparisons holm",
    "effect.hedges_g": "effect size cohen d hedges",
    spearman: "rank correlation korelasi",
    "regression.logistic": "logit regresi",
    "regression.probit": "probit regresi biner binary normal glm",
    "regression.poisson": "poisson regresi count cacah glm",
    "rank.mannwhitney_exact":
      "uji mann whitney eksak independent small sample nonparametric",
    "rank.wilcoxon_exact":
      "uji wilcoxon signed rank eksak paired small sample nonparametric",
    "ci.median_exact":
      "median interval kepercayaan eksak robust order statistic",
    "ci.proportion_exact":
      "proporsi interval kepercayaan binomial exact clopper pearson",
    "ttest.welch": "uji t independent",
    describe: "deskriptif mean median",
    chisquare: "chi2 chi kuadrat",
    "adjust.pvalues": "bonferroni holm benjamini hochberg fdr bh",
    "ci.wilson": "proportion proporsi",
    distribution: "normal t chi2 distribusi pdf cdf ppf sf",
    "bayes.beta_binomial": "bayesian",
  };
  const text = [group, id, catalog[id][0], tag[id] || ""]
    .join(" ")
    .toLowerCase()
    .replace(/[’'–.\-_]/g, " ");
  return search
    .toLowerCase()
    .trim()
    .split(/[\s’'–.\-_]+/)
    .every((word) => text.includes(word));
}
