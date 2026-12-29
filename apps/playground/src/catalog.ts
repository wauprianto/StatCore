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
    ],
  ],
  ["Explore", ["describe", "distribution", "ci.mean", "ci.wilson"]],
  ["Sample planning", ["power.means", "power.proportions"]],
];
const a = [81, 85, 90, 87, 92],
  b = [76, 79, 83, 80, 85];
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
  family: "Distribution",
  operation: "Function",
};
export type Form = Record<string, string>;
export function initial(m: Method): Form {
  return {
    ...Object.fromEntries(
      Object.entries(catalog[m][2]).map(([k, v]) => [
        k,
        k === "table"
          ? "30, 20\n20, 30"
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
export const arrayKeys = ["group_a", "group_b", "values"];
export function parameters(m: Method, f: Form): Params {
  const p: Params = {};
  for (const k of Object.keys(catalog[m][2])) {
    if (arrayKeys.includes(k)) {
      if (!f[k].trim()) throw Error("Enter sample values.");
      p[k] = vector(f[k]);
      p.nan_policy = f.nan_policy;
    } else if (k === "table") p[k] = f[k].trim().split("\n").map(vector);
    else if (["family", "operation"].includes(k)) p[k] = f[k];
    else p[k] = parseNumber(f[k]);
  }
  if (m === "distribution" && f.family !== "normal") p.df = parseNumber(f.df);
  if (!["describe", "distribution"].includes(m)) p.alpha = parseNumber(f.alpha);
  if (/^(ttest|ztest|pearson|power)/.test(m)) p.alternative = f.alternative;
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
