import type { Params, Result } from "./index.js";
import { centerParts, nearbyOrigin } from "./moments.js";
import { numeric as num, requireValue as check, fTail } from "./probability.js";

const MAX_VALUES = 50000;
function sum(a: number[]) {
  let s = 0,
    c = 0;
  for (const v of a) {
    const y = v - c,
      t = s + y;
    c = t - s - y;
    s = t;
  }
  return s;
}
const mean = (a: number[]) => sum(a) / a.length;
const sizes = (n: number) => ({ original: n, included: n, omitted: 0 });
function array(data: unknown, minimum = 2): number[] {
  check(Array.isArray(data) && !data.some(Array.isArray), "INVALID_SHAPE");
  check(data.length <= MAX_VALUES, "RESOURCE_LIMIT");
  check(data.length >= minimum, "INSUFFICIENT_SAMPLE");
  return Array.from(data, (v) => {
    const x = num(v);
    check(Math.abs(x) <= 1e100);
    return x;
  });
}
function center(values: number[]) {
  const parts = centerParts(values);
  const scale = parts.dev.reduce((s, v) => Math.max(s, Math.abs(v)), 0);
  check(
    scale > 1e-13 * Math.abs(parts.mean) && scale > 0,
    "DEGENERATE_VARIANCE",
  );
  return parts.dev.map((v) => v / scale);
}
function quantile(values: number[], p: number) {
  const a = [...values].sort((x, y) => x - y),
    h = (a.length - 1) * p;
  const i = Math.floor(h);
  return a[i] + (a[Math.min(i + 1, a.length - 1)] - a[i]) * (h - i);
}

function skewKurtosis(values: number[]) {
  const a = center(values),
    n = a.length;
  const m2 = mean(a.map((v) => v ** 2));
  const skew = mean(a.map((v) => v ** 3)) / m2 ** 1.5;
  const kurtosis = mean(a.map((v) => v ** 4)) / m2 ** 2;
  const y = skew * Math.sqrt(((n + 1) * (n + 3)) / (6 * (n - 2)));
  const b2 =
    (3 * (n * n + 27 * n - 70) * (n + 1) * (n + 3)) /
    ((n - 2) * (n + 5) * (n + 7) * (n + 9));
  const w2 = -1 + Math.sqrt(2 * (b2 - 1));
  const skewZ =
    Math.asinh(y / Math.sqrt(2 / (w2 - 1))) / Math.sqrt(0.5 * Math.log(w2));
  const expected = (3 * (n - 1)) / (n + 1);
  const variance =
    (24 * n * (n - 2) * (n - 3)) / ((n + 1) ** 2 * (n + 3) * (n + 5));
  const x = (kurtosis - expected) / Math.sqrt(variance);
  const beta =
    ((6 * (n * n - 5 * n + 2)) / ((n + 7) * (n + 9))) *
    Math.sqrt((6 * (n + 3) * (n + 5)) / (n * (n - 2) * (n - 3)));
  const A = 6 + (8 / beta) * (2 / beta + Math.sqrt(1 + 4 / beta ** 2));
  const denominator = 1 + x * Math.sqrt(2 / (A - 4));
  check(denominator !== 0);
  const term = Math.cbrt((1 - 2 / A) / denominator);
  const kurtosisZ = (1 - 2 / (9 * A) - term) / Math.sqrt(2 / (9 * A));
  return { skewZ, kurtosisZ };
}

function vif(rows: number[][]) {
  const n = rows.length,
    p = rows[0].length;
  check(p <= 20, "RESOURCE_LIMIT");
  check(
    rows.every((row) => row.length === p),
    "INVALID_SHAPE",
  );
  check(n > p + 1, "INSUFFICIENT_SAMPLE");
  const columns = Array.from({ length: p }, (_, j) =>
    center(rows.map((row) => row[j])),
  );
  const unit = columns.map((col) => {
    const norm = Math.sqrt(sum(col.map((v) => v * v)));
    return col.map((v) => v / norm);
  });
  // Modified Gram-Schmidt with a second orthogonalization pass.
  const r = Array.from({ length: p }, () => Array<number>(p).fill(0));
  const q: number[][] = [];
  for (let j = 0; j < p; j++) {
    const v = [...unit[j]];
    for (let pass = 0; pass < 2; pass++) {
      for (let i = 0; i < j; i++) {
        const dot = sum(v.map((t, k) => t * q[i][k]));
        r[i][j] += dot;
        for (let k = 0; k < n; k++) v[k] -= dot * q[i][k];
      }
    }
    r[j][j] = Math.sqrt(sum(v.map((t) => t * t)));
    check(r[j][j] > 1e-10, "DEGENERATE_VARIANCE");
    q.push(v.map((t) => t / r[j][j]));
  }
  // Each column of R inverse is found by back substitution.
  const inverse = Array.from({ length: p }, () => Array<number>(p).fill(0));
  for (let k = 0; k < p; k++) {
    for (let i = p - 1; i >= 0; i--) {
      let b = i === k ? 1 : 0;
      for (let j = i + 1; j < p; j++) b -= r[i][j] * inverse[j][k];
      inverse[i][k] = b / r[i][i];
    }
  }
  return inverse.map((row, i) => {
    const vif = Math.max(1, sum(row.map((v) => v * v)));
    return { term: "x" + (i + 1), vif, tolerance: 1 / vif };
  });
}

export function computeDiagnostics(method: string, p: Params, r: Result) {
  if (method === "diagnostics.normality") {
    const a = array(p.values, 20),
      { skewZ, kurtosisZ } = skewKurtosis(a);
    r.alpha = p.alpha === undefined ? 0.05 : num(p.alpha);
    r.hypothesis = {
      H0: "population is normally distributed",
      H1: "population is not normally distributed",
      alternative: "greater",
    };
    r.statistic = skewZ ** 2 + kurtosisZ ** 2;
    r.df = 2;
    r.pValue = Math.exp(-r.statistic / 2);
    r.sampleSizes = { A: sizes(a.length) };
    r.assumptions = { independentUnits: "unknown" };
    r.warnings = ["NONREJECTION_DOES_NOT_PROVE_NORMALITY"];
    r.options = { method: "D'Agostino-Pearson K2" };
    r.details = { skewZ, kurtosisZ };
    return;
  }
  if (method === "diagnostics.levene") {
    check(Array.isArray(p.groups) && p.groups.length >= 2, "INVALID_SHAPE");
    check(p.groups.length <= 30, "RESOURCE_LIMIT");
    const groups = p.groups.map((g) => array(g, 3));
    const n = sum(groups.map((g) => g.length)),
      k = groups.length;
    check(n <= MAX_VALUES, "RESOURCE_LIMIT");
    // Center before scaling to preserve representable within-group variation.
    const raw = groups.map((g) => {
      const origin = nearbyOrigin(g);
      const shifted = g.map((v) => v - origin);
      const median = quantile(shifted, 0.5);
      return shifted.map((v) => Math.abs(v - median));
    });
    const scale = raw.reduce(
      (s, g) => g.reduce((a, v) => Math.max(a, v), s),
      0,
    );
    check(scale > 0, "DEGENERATE_VARIANCE");
    const deviations = raw.map((g) => g.map((v) => v / scale));
    const means = deviations.map(mean),
      grand = sum(means.map((m, i) => m * groups[i].length)) / n;
    const between = sum(
      means.map((m, i) => groups[i].length * (m - grand) ** 2),
    );
    const within = sum(
      deviations.map((g, i) => sum(g.map((v) => (v - means[i]) ** 2))),
    );
    check(within > 0, "DEGENERATE_VARIANCE");
    const d1 = k - 1,
      d2 = n - k;
    r.alpha = p.alpha === undefined ? 0.05 : num(p.alpha);
    r.hypothesis = {
      H0: "all group variances equal",
      H1: "at least one group variance differs",
      alternative: "greater",
    };
    r.statistic = between / d1 / (within / d2);
    r.df = d2;
    r.pValue = fTail(r.statistic, d1, d2);
    r.sampleSizes = Object.fromEntries(
      groups.map((g, i) => ["G" + (i + 1), sizes(g.length)]),
    );
    r.assumptions = { independentUnits: "unknown" };
    r.warnings = ["NONREJECTION_DOES_NOT_PROVE_EQUAL_VARIANCE"];
    r.options = { center: "median" };
    r.details = { dfBetween: d1, dfWithin: d2, center: "median" };
    return;
  }
  if (method === "diagnostics.outliers") {
    const a = array(p.values, 4),
      origin = nearbyOrigin(a),
      shifted = a.map((v) => v - origin),
      q1 = quantile(shifted, 0.25),
      q3 = quantile(shifted, 0.75);
    const iqr = q3 - q1,
      lowerFence = q1 - 1.5 * iqr,
      upperFence = q3 + 1.5 * iqr;
    const outliers = a
      .map((value, index) => ({ index, value }))
      .filter(
        ({ index }) =>
          shifted[index] < lowerFence || shifted[index] > upperFence,
      );
    r.sampleSizes = { A: sizes(a.length) };
    r.options = { method: "Tukey", multiplier: 1.5, quantile: "linear" };
    r.warnings = ["OUTLIER_FLAGS_DO_NOT_JUSTIFY_REMOVAL"];
    if (iqr === 0) r.warnings.push("ZERO_IQR");
    r.details = {
      q1: origin + q1,
      q3: origin + q3,
      iqr,
      lowerFence: origin + lowerFence,
      upperFence: origin + upperFence,
      outliers,
      count: outliers.length,
    };
    return;
  }
  check(method === "diagnostics.vif");
  check(Array.isArray(p.x) && p.x.length > 0, "INVALID_SHAPE");
  check(p.x.length <= 5000, "RESOURCE_LIMIT");
  check(p.x.every(Array.isArray), "INVALID_SHAPE");
  check(
    p.x.every((row) => row.length <= 20),
    "RESOURCE_LIMIT",
  );
  const rows = p.x.map((row) => array(row, 1));
  const predictors = vif(rows),
    maxVif = Math.max(...predictors.map((p) => p.vif));
  r.sampleSizes = { A: sizes(rows.length) };
  r.options = { centered: true, standardized: true };
  r.warnings = ["VIF_THRESHOLDS_ARE_HEURISTIC"];
  if (maxVif > 10) r.warnings.push("VIF_HIGH");
  r.details = { predictors, maxVif };
}
