import {
  centerParts,
  checkedVariance,
  meanContrast,
  scaledSd,
} from "./moments.js";
import type { Params, Result, Alternative } from "./index.js";
import { numeric as num, requireValue as check, sf } from "./probability.js";

const MAX_VALUES = 50000;
const MAX_MAGNITUDE = 1e100;
const sum = (values: number[]) => values.reduce((acc, v) => acc + v, 0);
const size = (original: number, included = original) => ({
  original,
  included,
  omitted: original - included,
});

function vector(
  data: unknown,
  allowMissing: boolean,
  group = false,
): (number | null)[] {
  check(Array.isArray(data) && !data.some(Array.isArray), "INVALID_SHAPE");
  check(data.length <= MAX_VALUES, "RESOURCE_LIMIT");
  return data.map((v) => {
    if (v === null || (typeof v === "number" && Number.isNaN(v))) {
      check(allowMissing, "NONFINITE_VALUE");
      return null;
    }
    check(
      typeof v === "number",
      group ? "NONFINITE_VALUE" : "INVALID_INPUT_OR_RANGE",
    );
    return num(v);
  });
}
function twoSamples(p: Params, r: Result, paired = false, minimum = 2) {
  const policy = p.nan_policy ?? "raise";
  check(policy === "raise" || policy === "omit", "INVALID_POLICY");
  const rawA = vector(p.group_a, policy === "omit"),
    rawB = vector(p.group_b, policy === "omit");
  check(rawA.length + rawB.length <= MAX_VALUES, "RESOURCE_LIMIT");
  if (paired) check(rawA.length === rawB.length, "LENGTH_MISMATCH");
  const a: number[] = [],
    b: number[] = [];
  if (paired) {
    for (let i = 0; i < rawA.length; i++) {
      if (rawA[i] !== null && rawB[i] !== null) {
        a.push(rawA[i]!);
        b.push(rawB[i]!);
      }
    }
  } else {
    a.push(...rawA.filter((v): v is number => v !== null));
    b.push(...rawB.filter((v): v is number => v !== null));
  }
  check(a.length >= minimum && b.length >= minimum, "INSUFFICIENT_SAMPLE");
  r.sampleSizes = {
    A: size(rawA.length, a.length),
    B: size(rawB.length, b.length),
  };
  return { a, b, policy };
}
function ranks(a: number[]) {
  const sorted = a
    .map((v, i) => ({ v, i }))
    .sort((a, b) => (a.v < b.v ? -1 : a.v > b.v ? 1 : 0));
  const out = Array<number>(a.length);
  for (let i = 0; i < sorted.length;) {
    let j = i + 1;
    while (j < sorted.length && sorted[j].v === sorted[i].v) j++;
    for (let k = i; k < j; k++) out[sorted[k].i] = (i + 1 + j) / 2;
    i = j;
  }
  return out;
}
function moments(values: number[]) {
  check(values.every((v) => Math.abs(v) <= MAX_MAGNITUDE));
  const parts = centerParts(values),
    n = values.length;
  return {
    n,
    ...parts,
    variance: checkedVariance(scaledSd(parts.dev, n - 1)),
  };
}
export function computeAdvanced(method: string, p: Params, r: Result) {
  if (method === "spearman") {
    const { a, b, policy } = twoSamples(p, r, true, 3);
    const alpha = p.alpha === undefined ? 0.05 : num(p.alpha),
      alt = (p.alternative ?? "two-sided") as Alternative;
    const n = a.length,
      x = ranks(a).map((v) => v - (n + 1) / 2),
      y = ranks(b).map((v) => v - (n + 1) / 2);
    const sx = sum(x.map((v) => v * v)),
      sy = sum(y.map((v) => v * v));
    check(sx > 0 && sy > 0, "DEGENERATE_VARIANCE");
    let rho = Math.max(
      -1,
      Math.min(1, sum(x.map((v, i) => v * y[i])) / Math.sqrt(sx * sy)),
    );
    const df = n - 2;
    let t: number | null = null;
    if (Math.abs(rho) >= 1 - 2 * Number.EPSILON) {
      rho = Math.sign(rho);
      r.pValue =
        (rho > 0 && alt === "less") || (rho < 0 && alt === "greater") ? 1 : 0;
    } else {
      t = rho * Math.sqrt(df / ((1 - rho) * (1 + rho)));
      r.pValue =
        alt === "two-sided"
          ? 2 * sf(Math.abs(t), df)
          : sf(alt === "greater" ? t : -t, df);
    }
    r.hypothesis = {
      H0: "Spearman rho = 0",
      H1:
        "Spearman rho " +
        (alt === "two-sided" ? "≠" : alt === "less" ? "<" : ">") +
        " 0",
      alternative: alt,
    };
    r.alpha = alpha;
    r.statistic = rho;
    r.df = df;
    r.estimate = { estimand: "Spearman rho", value: rho, unit: "correlation" };
    r.assumptions = { independentPairs: "unknown" };
    r.options = {
      nanPolicy: policy,
      alternative: alt,
      pMethod: "asymptotic_student_t",
    };
    r.details = { tStatistic: t };
    if (n < 500)
      r.warnings.push("ASYMPTOTIC_SPEARMAN_P_SMALL_SAMPLE_USE_PERMUTATION");
  } else if (method === "effect.hedges_g") {
    const { a, b, policy } = twoSamples(p, r);
    const x = moments(a),
      y = moments(b),
      df = x.n + y.n - 2;
    const pooledVar = ((x.n - 1) * x.variance + (y.n - 1) * y.variance) / df;
    check(pooledVar > 0, "DEGENERATE_VARIANCE");
    const pooledSD = Math.sqrt(pooledVar),
      meanDifference = meanContrast(x, y);
    const cohenD = meanDifference / pooledSD,
      correctionFactor = 1 - 3 / (4 * df - 1),
      g = correctionFactor * cohenD;
    check(Number.isFinite(g));
    r.estimate = { estimand: "Hedges g", value: g, unit: "standardized" };
    r.effectSize = {
      name: "Hedges g",
      value: g,
      definition:
        "Independent pooled standardized mean difference with J approximation",
    };
    r.df = df;
    r.assumptions = {
      independentSamples: "unknown",
      equalVariances: "unknown",
    };
    r.options = { nanPolicy: policy, correction: "J_approximation" };
    r.details = { cohenD, correctionFactor, pooledSD, meanDifference };
  } else if (method === "anova.posthoc_welch") {
    const alpha = p.alpha === undefined ? 0.05 : num(p.alpha);
    check(Array.isArray(p.groups) && p.groups.length >= 2, "INVALID_SHAPE");
    check(p.groups.length <= 30, "RESOURCE_LIMIT");
    const a = p.groups.map((g) => {
      const v = vector(g, false, true) as number[];
      check(v.length >= 2, "INSUFFICIENT_SAMPLE");
      return v;
    });
    check(sum(a.map((g) => g.length)) <= MAX_VALUES, "RESOURCE_LIMIT");
    const summaries = a.map(moments);
    const pairs = [];
    for (let i = 0; i < summaries.length; i++) {
      for (let j = i + 1; j < summaries.length; j++) {
        const x = summaries[i],
          y = summaries[j];
        const a = x.variance / x.n,
          b = y.variance / y.n,
          v = a + b;
        check(v > 0, "DEGENERATE_VARIANCE");
        const df = 1 / ((a / v) ** 2 / (x.n - 1) + (b / v) ** 2 / (y.n - 1));
        const diff = meanContrast(x, y),
          t = diff / Math.sqrt(v);
        check(Number.isFinite(t));
        pairs.push({
          group1: "G" + (i + 1),
          group2: "G" + (j + 1),
          diff,
          t,
          df,
          pValue: 2 * sf(Math.abs(t), df),
          adjustedPValue: 0,
          reject: false,
        });
      }
    }
    let adjusted = 0;
    [...pairs]
      .sort((a, b) => a.pValue - b.pValue)
      .forEach((pair, i) => {
        adjusted = Math.max(
          adjusted,
          Math.min(1, pair.pValue * (pairs.length - i)),
        );
        pair.adjustedPValue = adjusted;
        pair.reject = adjusted <= alpha;
      });
    r.alpha = alpha;
    r.sampleSizes = Object.fromEntries(
      a.map((g, i) => ["G" + (i + 1), size(g.length)]),
    );
    r.assumptions = {
      independentSamples: "unknown",
      normalityWithinGroups: "unknown",
    };
    r.warnings = ["PAIRWISE_WELCH_HOLM_NOT_AN_OMNIBUS_TEST"];
    if (pairs.some((pair) => pair.pValue === 0))
      r.warnings.push("PAIRWISE_P_ZERO_CHECK_PRECISION_OR_BOUNDARY");
    r.options = { correction: "holm", method: "welch_t" };
    r.details = { pairwise: pairs, comparisonCount: pairs.length };
  } else {
    check(false, "UNSUPPORTED_METHOD");
  }
}
