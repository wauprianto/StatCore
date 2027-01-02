import {
  centerParts,
  checkedVariance,
  meanContrast,
  scaledSd,
  sum,
} from "./moments.js";
import { parameters } from "./inputs.js";
import { computeAdvanced } from "./advanced.js";
import { computeDiagnostics } from "./diagnostics.js";
import { computeGroupComparison } from "./groupComparison.js";
import { computeExact } from "./exact.js";
import { computeGlm } from "./glm.js";
import { computeRegression } from "./regression.js";
import { computeResampling } from "./resampling.js";
import {
  critical,
  chiTail,
  probability,
  sf,
  numeric as num,
  requireValue as check,
} from "./probability.js";
export { createAdapter, runRequest } from "./requests.js";
export type { AnalysisRequest } from "./inputs.js";
export { density } from "./probability.js";
export type Alternative = "greater" | "less" | "two-sided";
export type Vector = readonly (number | null)[];
export type Params = Record<string, unknown>;
export interface Result {
  schemaVersion: "1.0";
  method: string;
  status: "ok" | "unsupported" | "invalid";
  statistic: number | null;
  df: number | null;
  pValue: number | null;
  alpha: number | null;
  decision: "reject" | "fail_to_reject" | "not_applicable";
  hypothesis: { H0: string; H1: string; alternative: Alternative } | null;
  estimate: { estimand: string; value: number; unit: string } | null;
  confidenceInterval: {
    estimand: string;
    low: number | null;
    high: number | null;
    level: number;
    method: string;
    bound: "upper" | "lower" | "both";
  } | null;
  effectSize: { name: string; value: number; definition: string } | null;
  assumptions: Record<string, string>;
  warnings: string[];
  options: Params;
  details: Params;
  sampleSizes: Record<
    string,
    { original: number; included: number; omitted: number }
  >;
  error: null | { code: string; message: string };
  provenance: { sdk: string; runtime: string; reference: string };
}
export type Method = keyof typeof parameters;
export const methods = Object.freeze(Object.keys(parameters) as Method[]);
function empty(method: string): Result {
  return {
    schemaVersion: "1.0",
    method,
    status: "ok",
    statistic: null,
    pValue: null,
    df: null,
    alpha: null,
    decision: "not_applicable",
    hypothesis: null,
    estimate: null,
    confidenceInterval: null,
    effectSize: null,
    assumptions: {},
    warnings: [],
    options: {},
    details: {},
    sampleSizes: {},
    error: null,
    provenance: {
      sdk: "1.2.2",
      runtime: "typescript",
      reference: "docs/methods.md",
    },
  };
}
const { sqrt, min, abs } = Math;
// Match the floating-point boundary labels returned by Python's public API.
function literalFor(value: number, floating: boolean) {
  if (value !== 0 && (abs(value) < 1e-4 || abs(value) >= 1e16))
    return value.toExponential().replace(/e-(?=\d$)/, "e-0");
  if (floating && Object.is(value, -0)) return "-0.0";
  return floating && Number.isInteger(value) ? value.toFixed(1) : String(value);
}
function vector(x: unknown, omit: boolean) {
  check(Array.isArray(x) && !x.some(Array.isArray), "INVALID_SHAPE");
  check(x.length <= 1e6, "RESOURCE_LIMIT");
  return Array.from(x, (v) => {
    if (omit && (v === null || Number.isNaN(v))) return NaN;
    check(typeof v === "number" || v === null);
    return num(v);
  });
}
function count(k: unknown, n: unknown) {
  check(
    Number.isSafeInteger(k) &&
      Number.isSafeInteger(n) &&
      num(k) >= 0 &&
      num(n) > 0 &&
      num(k) <= num(n),
    "INVALID_COUNTS",
  );
  return [num(k), num(n)];
}
// Convert a ratio of exact integer counts only after forming the contrast.
// In ztest.one a subnormal null can require a denominator larger than
// binary64's finite range. Scale both integers before converting in that
// case. Interior counts keep the contrast well above the discarded bits.
function integerRatio(numerator: bigint, denominator: bigint) {
  const negative = numerator < 0n;
  let magnitude = negative ? -numerator : numerator;
  const shift = BigInt(Math.max(0, denominator.toString(2).length - 1000));
  if (shift > 0n) {
    magnitude >>= shift;
    denominator >>= shift;
  }
  const value = Number(magnitude) / Number(denominator);
  return negative ? -value : value;
}
// The exact rational represented by a positive binary64 probability.
function probabilityRatio(value: number): [bigint, bigint] {
  const bits = new DataView(new ArrayBuffer(8));
  bits.setFloat64(0, value);
  const raw = bits.getBigUint64(0);
  const exponent = Number((raw >> 52n) & 0x7ffn);
  const mantissa = raw & ((1n << 52n) - 1n);
  return exponent === 0
    ? [mantissa, 1n << 1074n]
    : [mantissa | (1n << 52n), 1n << BigInt(1075 - exponent)];
}
function compute(method: Method, p: Params, r: Result) {
  check(
    p &&
      typeof p === "object" &&
      !Array.isArray(p) &&
      Object.keys(p).every((k) =>
        (parameters[method].allowed as readonly string[]).includes(k),
      ),
  );
  check(parameters[method].required.every((key) => Object.hasOwn(p, key)));
  const { alternative: alt = "two-sided", nan_policy: policy = "raise" } = p;
  const alpha = p.alpha === undefined ? 0.05 : num(p.alpha);
  check(alpha > 0 && alpha < 1 && 1 - alpha !== 1, "INVALID_ALPHA");
  check(
    alt === "two-sided" || alt === "less" || alt === "greater",
    "INVALID_ALTERNATIVE",
  );
  check(policy === "raise" || policy === "omit", "INVALID_POLICY");
  if (method.startsWith("diagnostics."))
    return computeDiagnostics(method, p, r);
  if (
    method === "spearman" ||
    method === "effect.hedges_g" ||
    method === "anova.posthoc_welch"
  )
    return computeAdvanced(method, p, r);
  if (method === "rank.mannwhitney_exact" || method === "rank.wilcoxon_exact" || method === "ci.median_exact" || method === "ci.proportion_exact")
    return computeExact(method, p, r);
  if (method === "regression.probit" || method === "regression.poisson")
    return computeGlm(method, p, r);
  if (method.startsWith("anova.") || method.startsWith("rank."))
    return computeGroupComparison(method, p, r);
  if (method.startsWith("regression.")) return computeRegression(method, p, r);
  if (/^(bootstrap|permutation|bayes|adjust)\./.test(method))
    return computeResampling(method, p, r);
  if (method !== "describe" && method !== "distribution") r.alpha = alpha;
  const tail = alpha / (alt === "two-sided" ? 2 : 1);
  const estimate = (estimand: string, value: number, unit = "data") =>
    (r.estimate = { estimand, value, unit });
  const assumed = (...keys: string[]) =>
    keys.forEach((k) => (r.assumptions[k] = "unknown"));
  function test(label: string, nullValue: number, stat: number, df?: number) {
    r.statistic = stat;
    r.pValue =
      alt === "two-sided"
        ? 2 * sf(abs(stat), df)
        : sf(alt === "less" ? -stat : stat, df);
    const literal = literalFor(nullValue, method === "ttest.one");
    r.hypothesis = {
      H0: label + " = " + literal,
      H1:
        label +
        " " +
        (alt === "two-sided" ? "≠" : alt === "less" ? "<" : ">") +
        " " +
        literal,
      alternative: alt as Alternative,
    };
  }
  function size(key: string, original: number, included = original) {
    r.sampleSizes[key] = { original, included, omitted: original - included };
  }
  function expected(small: boolean) {
    if (small) r.warnings.push("SMALL_EXPECTED_COUNT");
    r.assumptions.expectedCountsAtLeast5 = small ? "violated" : "supported";
  }
  if (method === "distribution") {
    const value = probability(p);
    r.options = { df: null, n: null, p: null, loc: 0, scale: 1, ...p };
    estimate(String(p.operation), value, "scalar");
    if (value === 0 && (p.operation === "sf" || p.operation === "cdf"))
      r.warnings.push("TAIL_ZERO_CHECK_SUPPORT_OR_PRECISION");
    return;
  }
  if (method.startsWith("power.")) {
    let delta,
      s0,
      s1,
      limit = 1;
    const target = p.power === undefined ? 0.8 : num(p.power);
    if (method === "power.means") {
      const sd = num(p.sd);
      check(sd > 0, "INVALID_PARAMETERS");
      delta = num(p.delta);
      s0 = s1 = sqrt(2) * sd;
      r.options = { sd, delta };
    } else {
      const a = num(p.p_a),
        b = num(p.p_b),
        m = (a + b) / 2;
      limit = min(a, b, 1 - a, 1 - b);
      check(limit > 0, "INVALID_PROBABILITY");
      delta = a - b;
      s0 = sqrt(2 * m * (1 - m));
      s1 = sqrt(a * (1 - a) + b * (1 - b));
      r.options = { pA: a, pB: b };
    }
    check(target > 0.5 && target < 1 && alpha < 0.5, "INVALID_PARAMETERS");
    check(
      delta !== 0 &&
        (alt === "two-sided" || (alt === "less" ? delta < 0 : delta > 0)),
      "INVALID_DIRECTION",
    );
    const n = Math.max(
      2,
      Math.ceil(
        ((critical(tail) * s0 + critical(1 - target) * s1) / delta) ** 2,
      ),
    );
    check(n <= 2 ** 52, "RESOURCE_LIMIT");
    if (method === "power.proportions" && limit * n < 5)
      r.warnings.push("SMALL_EXPECTED_COUNT");
    estimate("sample size per arm", n, "observations");
    r.details = { total: 2 * n, delta };
    Object.assign(r.options, { targetPower: target, alternative: alt });
    assumed("independentGroups", "normalApproximation");
    return;
  }
  if (method === "chisquare") {
    const t = p.table;
    check(
      Array.isArray(t) &&
        t.length >= 2 &&
        Array.isArray(t[0]) &&
        t[0].length >= 2 &&
        t.every((row) => Array.isArray(row) && row.length === t[0].length),
      "INVALID_SHAPE",
    );
    check(t.length * t[0].length <= 1e6, "RESOURCE_LIMIT");
    const rows: number[][] = t.map((row) =>
      row.map((v: unknown) => count(v, Number.MAX_SAFE_INTEGER)[0]),
    );
    const rowSum = rows.map(sum),
      total = sum(rowSum),
      col = rows[0].map((_, j) => sum(rows.map((row) => row[j])));
    check(
      Number.isSafeInteger(total) &&
        rowSum.every((v) => v > 0) &&
        col.every((v) => v > 0),
      "INVALID_COUNTS",
    );
    const e = rowSum.map((a) => col.map((b) => (a * b) / total));
    const stat = sum(
      rows.map((row, i) =>
        sum(row.map((v, j) => (v - e[i][j]) ** 2 / e[i][j])),
      ),
    );
    r.df = (col.length - 1) * (rows.length - 1);
    r.statistic = stat;
    r.pValue = chiTail(stat, r.df);
    r.hypothesis = {
      H0: "independent",
      H1: "associated",
      alternative: "greater",
    };
    r.effectSize = {
      name: "Cramer V",
      value: sqrt(stat / (total * (min(col.length, rows.length) - 1))),
      definition: "unadjusted",
    };
    size("A", total);
    assumed("independentUnits");
    expected(e.some((row) => row.some((v) => v < 5)));
    r.details = { expected: e };
    r.options = { correction: false };
    return;
  }
  if (method.startsWith("ztest") || method === "ci.wilson") {
    const two = method === "ztest.two";
    const [k, n] = two ? count(p.k_a, p.n_a) : count(p.k, p.n);
    let label = "proportion",
      value = k / n,
      nullValue = 0;
    size("A", n);
    assumed("independentBernoulli");
    if (!two) {
      // Use success/failure symmetry to calculate the Wilson limits in
      // the lower half, then reflect; only clip representational rounding.
      const reflected = k > n - k,
        successes = min(k, n - k),
        prob = successes / n,
        complement = (n - successes) / n,
        z = critical(tail),
        d = 1 + (z * z) / n,
        c = (prob + (z * z) / (2 * n)) / d,
        h = (z * sqrt((prob * complement + (z * z) / (4 * n)) / n)) / d,
        low = reflected ? 1 - (c + h) : c - h,
        high = reflected ? 1 - (c - h) : c + h;
      r.confidenceInterval = {
        estimand: label,
        low: k === 0 || alt === "less" ? 0 : Math.max(0, min(1, low)),
        high: k === n || alt === "greater" ? 1 : Math.max(0, min(1, high)),
        level: 1 - alpha,
        method: "Wilson",
        bound: "both",
      };
      if (method === "ci.wilson") {
        estimate(label, value, "proportion");
        return;
      }
      nullValue = num(p.p0);
      check(nullValue > 0 && nullValue < 1, "INVALID_PROBABILITY");
    }
    let pooled = nullValue,
      complement = 1 - pooled,
      scale = 1 / sqrt(n),
      contrast: number,
      small: boolean;
    if (two) {
      const [b, m] = count(p.k_b, p.n_b);
      size("B", m);
      const an = BigInt(n),
        bn = BigInt(m),
        successes = BigInt(k) + BigInt(b),
        failures = an - BigInt(k) + (bn - BigInt(b)),
        total = an + bn,
        minCount = successes < failures ? successes : failures;
      pooled = integerRatio(successes, total);
      complement = integerRatio(failures, total);
      scale = Math.hypot(1 / sqrt(n), 1 / sqrt(m));
      small = (an < bn ? an : bn) * minCount < 5n * total;
      label = "p(A)-p(B)";
      value = contrast = integerRatio(BigInt(k) * bn - BigInt(b) * an, an * bn);
      r.details = { pooledProportion: pooled };
    } else {
      const [pn, pd] = probabilityRatio(nullValue),
        total = BigInt(n),
        minCount = pn < pd - pn ? pn : pd - pn;
      // The boundary cases avoid converting an enormous subnormal
      // denominator when the contrast equals the null or its complement.
      contrast =
        k === 0
          ? -nullValue
          : k === n
            ? complement
            : integerRatio(BigInt(k) * pd - total * pn, total * pd);
      small = total * minCount < 5n * pd;
    }
    const se = sqrt(pooled) * sqrt(complement) * scale;
    check(se > 0, "DEGENERATE_VARIANCE");
    expected(small);
    estimate(label, value, "proportion");
    test(label, nullValue, contrast / se);
    r.options = { alternative: alt, null: nullValue };
    return;
  }
  const paired = method === "ttest.paired",
    joint = paired || method === "pearson";
  const two = joint || method === "ttest.welch" || method === "ttest.pooled";
  const raw = vector(two ? p.group_a : p.values, policy === "omit");
  const second = two ? vector(p.group_b, policy === "omit") : [];
  check(!joint || raw.length === second.length, "LENGTH_MISMATCH");
  let a = raw.filter(
    (x, i) => Number.isFinite(x) && (!joint || Number.isFinite(second[i])),
  );
  const b = second.filter(
    (x, i) => Number.isFinite(x) && (!joint || Number.isFinite(raw[i])),
  );
  const n = a.length,
    m = b.length,
    minimum = method === "describe" ? 1 : method === "pearson" ? 3 : 2;
  check(n >= minimum && (!two || m >= minimum), "INSUFFICIENT_SAMPLE");
  size("A", raw.length, n);
  if (two) size("B", second.length, m);
  if (paired) a = a.map((v, i) => v - b[i]);
  r.options = { nanPolicy: policy };
  if (method === "pearson") {
    check(
      !a.every((v) => v === a[0]) && !b.every((v) => v === b[0]),
      "DEGENERATE_VARIANCE",
    );
    function unit(values: number[]) {
      // Scale differences before centering so affine copies share a direction.
      let origin = values[0];
      let span = values.reduce((s, v) => Math.max(s, abs(v - origin)), 0);
      if (span === Infinity) {
        origin = 0;
        span = values.reduce((s, v) => Math.max(s, abs(v)), 0);
      }
      const scaled = values.map((v) => (v - origin) / span);
      const avg = sum(scaled) / values.length;
      const dev = scaled.map((v) => v - avg);
      const norm = sqrt(sum(dev.map((v) => v * v)));
      check(norm >= 1e-12 * abs(origin / span + avg), "NEAR_CONSTANT");
      return dev.map((v) => v / norm);
    }
    const x = unit(a),
      y = unit(b);
    let corr = Math.max(-1, min(1, sum(x.map((v, i) => v * y[i]))));
    // Compute sqrt(1-r²) without subtracting two nearly equal numbers.
    const minus = sum(x.map((v, i) => (v - y[i]) ** 2));
    const plus = sum(x.map((v, i) => (v + y[i]) ** 2));
    const sine = sqrt(minus * plus) / 2;
    if (sine === 0) corr = Math.sign(corr);
    test("rho", 0, (corr * sqrt(n - 2)) / sine, n - 2);
    r.statistic = corr;
    estimate("Pearson r", corr, "correlation");
    assumed("independentPairs", "bivariateNormal");
    r.options.alternative = alt;
    return;
  }
  const A = centerParts(a);
  if (method === "describe") {
    const sorted = a.map((v) => v - A.origin).sort((x, y) => x - y);
    function q(f: number) {
      const k = (n - 1) * f,
        i = Math.floor(k);
      return sorted[i] + (k - i) * (sorted[Math.ceil(k)] - sorted[i]);
    }
    const sd = scaledSd(A.dev, n),
      sampleSd = n > 1 ? scaledSd(A.dev, n - 1) : null,
      variance = checkedVariance(sd),
      sampleVariance = sampleSd === null ? null : checkedVariance(sampleSd);
    const moment = (k: number) => sum(A.dev.map((x) => (x / sd) ** k)) / n;
    r.details = {
      count: n,
      missing: raw.length - n,
      mean: A.mean,
      median: A.origin + q(0.5),
      min: A.origin + sorted[0],
      max: A.origin + sorted[n - 1],
      q1: A.origin + q(0.25),
      q3: A.origin + q(0.75),
      iqr: q(0.75) - q(0.25),
      variance,
      sd,
      sampleVariance,
      sampleSd,
      skew: n > 2 && sd ? (sqrt(n * (n - 1)) / (n - 2)) * moment(3) : null,
      excessKurtosis:
        n > 3 && sd
          ? ((n - 1) / ((n - 2) * (n - 3))) * ((n + 1) * (moment(4) - 3) + 6)
          : null,
    };
    if (!sd || n < 4) r.warnings.push("UNDEFINED_MOMENTS_ARE_NULL");
    r.options.quantile = "type7";
    return;
  }
  const label = two ? "mean(A)-mean(B)" : "mean",
    mu = p.mu === undefined ? 0 : num(p.mu);
  let df = n - 1,
    denom = scaledSd(A.dev, n - 1),
    se = denom / sqrt(n),
    value = A.mean,
    contrast = meanContrast(A, { origin: mu, offset: 0 }),
    definition = paired ? "sample SD of differences" : "sample SD";
  const pooled = method === "ttest.pooled";
  if (two && !paired) {
    const B = centerParts(b);
    value = contrast = meanContrast(A, B);
    df = n + m - 2;
    const sa = denom,
      sb = scaledSd(B.dev, m - 1);
    denom = Math.hypot(sa * sqrt((n - 1) / df), sb * sqrt((m - 1) / df));
    definition = "pooled within-group SD";
    if (pooled) {
      se = denom * sqrt(1 / n + 1 / m);
      assumed("equalVariance");
    } else {
      const x = sa / sqrt(n),
        y = sb / sqrt(m);
      se = Math.hypot(x, y);
      check(
        se > 0,
        sa === 0 && sb === 0 ? "DEGENERATE_VARIANCE" : "INVALID_INPUT_OR_RANGE",
      );
      df = 1 / ((x / se) ** 4 / (n - 1) + (y / se) ** 4 / (m - 1));
    }
  }
  const ci = method === "ci.mean";
  check(ci || denom > 0, "DEGENERATE_VARIANCE");
  check(denom === 0 || se > 0, "INVALID_INPUT_OR_RANGE");
  r.df = df;
  estimate(label, value);
  const h = critical(tail, df) * se;
  const origin = two && !paired ? 0 : A.origin;
  const offset = two && !paired ? value : A.offset;
  r.confidenceInterval = {
    estimand: label,
    low: alt === "less" ? null : sum([origin, offset, -h]),
    high: alt === "greater" ? null : sum([origin, offset, h]),
    level: 1 - alpha,
    method: "Student t",
    bound: alt === "less" ? "upper" : alt === "greater" ? "lower" : "both",
  };
  if (ci) {
    assumed("independent", "normalMeans");
    if (!se) r.warnings.push("CONSTANT_SAMPLE");
    else if (
      r.confidenceInterval.low === value ||
      r.confidenceInterval.high === value
    )
      r.warnings.push("INTERVAL_ROUNDED_TO_ESTIMATE");
    return;
  }
  assumed("independentUnits", "normalMeans");
  if (paired) assumed("matchedPairs");
  test(label, mu, contrast / se, df);
  if (r.confidenceInterval.low === value || r.confidenceInterval.high === value)
    r.warnings.push("INTERVAL_ROUNDED_TO_ESTIMATE");
  r.effectSize = { name: "Cohen d", value: contrast / denom, definition };
  r.options = {
    nanPolicy: policy,
    alternative: alt,
    null: mu,
    equalVar: two && !paired ? pooled : null,
  };
  r.details = { standardError: se };
}
export function analyze(method: string, params: Params): Result {
  const known = typeof method === "string" && Object.hasOwn(parameters, method);
  const r = empty(known ? method : "unknown");
  try {
    check(known, "UNSUPPORTED_METHOD");
    compute(method as Method, params, r);
    if (r.pValue !== null) {
      r.decision = r.pValue <= r.alpha! ? "reject" : "fail_to_reject";
      if (r.pValue === 0) r.warnings.push("P_ZERO_CHECK_PRECISION_OR_BOUNDARY");
    }
    JSON.stringify(r, (_, v) => (typeof v === "number" ? num(v) : v));
    return r;
  } catch (e) {
    const code =
      e instanceof RangeError && /^[A-Z_]+$/.test(e.message)
        ? e.message
        : "INVALID_INPUT_OR_RANGE";
    return {
      ...empty(r.method),
      status: known ? "invalid" : "unsupported",
      error: { code, message: code.toLowerCase().replaceAll("_", " ") },
    };
  }
}
export function tTestIndependent({
  groupA,
  groupB,
  alpha = 0.05,
  alternative = "two-sided",
  nanPolicy = "raise",
  equalVar = false,
}: {
  groupA: Vector;
  groupB: Vector;
  alpha?: number;
  alternative?: Alternative;
  nanPolicy?: "raise" | "omit";
  equalVar?: boolean;
}): Result {
  if (typeof equalVar !== "boolean") {
    return {
      ...empty("ttest.independent"),
      status: "invalid",
      error: { code: "INVALID_PARAMETERS", message: "invalid parameters" },
    };
  }
  return analyze(equalVar ? "ttest.pooled" : "ttest.welch", {
    group_a: groupA,
    group_b: groupB,
    alpha,
    alternative,
    nan_policy: nanPolicy,
  });
}
export function describe(
  values: Vector,
  nanPolicy: "raise" | "omit" = "raise",
) {
  return analyze("describe", { values, nan_policy: nanPolicy });
}
