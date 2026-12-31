import type { Params, Result } from "./index.js";
import {
  chiTail,
  critical,
  fTail,
  numeric as num,
  requireValue as check,
  sf,
} from "./probability.js";

const MAX_ROWS = 5000;
const MAX_PREDICTORS = 20;
const RANK_TOL = 1e-10;
const CONVERGENCE_TOL = 1e-8;
const MAX_ITERATIONS = 100;
type Matrix = number[][];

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
function dot(a: number[], b: number[]) {
  let s = 0,
    c = 0;
  for (let i = 0; i < a.length; i++) {
    const y = a[i] * b[i] - c,
      t = s + y;
    c = t - s - y;
    s = t;
  }
  return s;
}
function design(p: Params) {
  const x = p.x,
    y = p.y;
  check(Array.isArray(x) && x.length > 0 && Array.isArray(y), "INVALID_SHAPE");
  check(Array.isArray(x[0]) && x[0].length > 0, "INVALID_SHAPE");
  const n = x.length,
    m = x[0].length;
  check(n <= MAX_ROWS && m <= MAX_PREDICTORS, "RESOURCE_LIMIT");
  check(
    x.every((row) => Array.isArray(row) && row.length === m) &&
      !y.some(Array.isArray),
    "INVALID_SHAPE",
  );
  check(n === y.length, "LENGTH_MISMATCH");
  check(n > m + 1, "INSUFFICIENT_SAMPLE");
  const raw = x.map((row) => Array.from(row, num)),
    response = Array.from(y, num);
  check(
    raw.every((row) => row.every((v) => Math.abs(v) <= 1e100)) &&
      response.every((v) => Math.abs(v) <= 1e100),
  );
  const means = Array.from(
      { length: m },
      (_, j) => sum(raw.map((row) => row[j])) / n,
    ),
    centered = raw.map((row) => row.map((v, j) => v - means[j])),
    scales = means.map((_, j) =>
      Math.sqrt(sum(centered.map((row) => row[j] ** 2)) / n),
    );
  check(
    scales.every((v) => v > 0),
    "DEGENERATE_VARIANCE",
  );
  check(
    scales.every((v, j) => v >= 1e-13 * Math.abs(means[j])),
    "NEAR_CONSTANT",
  );
  const a = centered.map((row) => [1, ...row.map((v, j) => v / scales[j])]);
  const transform = Array.from({ length: m + 1 }, (_, i) =>
    Array.from({ length: m + 1 }, (_, j) =>
      i === 0 && j > 0
        ? -means[j - 1] / scales[j - 1]
        : i === j
          ? i === 0
            ? 1
            : 1 / scales[i - 1]
          : 0,
    ),
  );
  return { a, y: response, transform };
}

/** Thin Householder QR; unlike normal equations, avoids squaring condition number. */
function qr(input: Matrix, withQ = true) {
  const a = input.map((row) => row.slice()),
    n = a.length,
    k = a[0].length;
  const reflectors: { column: number; v: number[]; factor: number }[] = [];
  for (let j = 0; j < k; j++) {
    const v = a.slice(j).map((row) => row[j]),
      norm = Math.sqrt(dot(v, v));
    check(norm > 0, "DEGENERATE_VARIANCE");
    const alpha = v[0] >= 0 ? -norm : norm;
    v[0] -= alpha;
    const factor = 2 / dot(v, v);
    for (let col = j; col < k; col++) {
      let projection = 0;
      for (let i = j; i < n; i++) projection += v[i - j] * a[i][col];
      projection *= factor;
      for (let i = j; i < n; i++) a[i][col] -= projection * v[i - j];
    }
    a[j][j] = alpha;
    for (let i = j + 1; i < n; i++) a[i][j] = 0;
    if (withQ) reflectors.push({ column: j, v, factor });
  }
  const r = a.slice(0, k),
    diagonal = r.map((row, j) => Math.abs(row[j]));
  check(
    Math.min(...diagonal) > RANK_TOL * Math.max(...diagonal),
    "DEGENERATE_VARIANCE",
  );
  const q: Matrix = withQ
    ? Array.from({ length: n }, (_, i) =>
        Array.from({ length: k }, (_, j) => Number(i === j)),
      )
    : [];
  for (let ii = reflectors.length - 1; ii >= 0; ii--) {
    const { column: j, v, factor } = reflectors[ii];
    for (let col = 0; col < k; col++) {
      let projection = 0;
      for (let i = j; i < n; i++) projection += v[i - j] * q[i][col];
      projection *= factor;
      for (let i = j; i < n; i++) q[i][col] -= projection * v[i - j];
    }
  }
  return { q, r };
}

function solveUpper(r: Matrix, y: number[]) {
  const x = y.slice();
  for (let i = x.length - 1; i >= 0; i--) {
    for (let j = i + 1; j < x.length; j++) x[i] -= r[i][j] * x[j];
    x[i] /= r[i][i];
  }
  return x;
}
function solveLowerTranspose(r: Matrix, y: number[]) {
  const x = y.slice();
  for (let i = 0; i < x.length; i++) {
    for (let j = 0; j < i; j++) x[i] -= r[j][i] * x[j];
    x[i] /= r[i][i];
  }
  return x;
}
function transpose(a: Matrix): Matrix {
  return a[0].map((_, j) => a.map((row) => row[j]));
}
function inverseUpper(r: Matrix): Matrix {
  return transpose(
    r.map((_, j) =>
      solveUpper(
        r,
        r.map((_, i) => Number(i === j)),
      ),
    ),
  );
}
function multiply(a: Matrix, b: Matrix): Matrix {
  const bt = transpose(b);
  return a.map((row) => bt.map((col) => dot(row, col)));
}
function matvec(a: Matrix, x: number[]) {
  return a.map((row) => dot(row, x));
}
function coefficients(
  beta: number[],
  se: number[],
  alpha: number,
  df?: number,
) {
  const quantile = critical(alpha / 2, df);
  check(
    se.every((v) => v > 0),
    "DEGENERATE_VARIANCE",
  );
  return beta.map((estimate, j) => {
    const err = se[j],
      statistic = estimate / err;
    return {
      term: j === 0 ? "intercept" : "x" + j,
      estimate,
      se: err,
      statistic,
      pValue: 2 * sf(Math.abs(statistic), df),
      ciLow: estimate - quantile * err,
      ciHigh: estimate + quantile * err,
    };
  });
}
function inference(
  r: Result,
  statistic: number,
  pValue: number,
  df: number,
  alpha: number,
) {
  r.statistic = statistic;
  r.pValue = pValue;
  r.df = df;
  r.alpha = alpha;
  r.hypothesis = {
    H0: "all predictor coefficients = 0",
    H1: "at least one predictor coefficient ≠ 0",
    alternative: "greater",
  };
}

function logisticValues(a: Matrix, y: number[], beta: number[]) {
  const z = matvec(a, beta),
    t = z.map((v) => Math.exp(-Math.abs(v))),
    p = z.map((v, i) => (v >= 0 ? 1 : t[i]) / (1 + t[i])),
    w = t.map((v) => v / ((1 + v) * (1 + v))),
    residual = z.map((v, i) =>
      y[i] === 1 ? (v >= 0 ? t[i] : 1) / (1 + t[i]) : -p[i],
    ),
    losses = z.map(
      (v, i) => Math.max(0, (1 - 2 * y[i]) * v) + Math.log1p(t[i]),
    ),
    ll = -sum(losses);
  return { p, w, residual, losses, ll };
}
function logisticFit(a: Matrix, y: number[]) {
  const n = a.length,
    rate = sum(y) / n;
  let beta = a[0].map(() => 0);
  beta[0] = Math.log(rate / (1 - rate));
  for (let iteration = 0; iteration < MAX_ITERATIONS; iteration++) {
    const { w, residual, ll } = logisticValues(a, y, beta);
    const { r } = qr(
      a.map((row, i) => row.map((v) => v * Math.sqrt(w[i]))),
      false,
    );
    const grad = matvec(transpose(a), residual),
      step = solveUpper(r, solveLowerTranspose(r, grad));
    if (Math.max(...step.map(Math.abs)) <= CONVERGENCE_TOL) return beta;
    let accepted = false;
    for (let j = 0; j < 25; j++) {
      const candidate = beta.map((v, i) => v + step[i] * 0.5 ** j);
      if (Math.max(...candidate.map(Math.abs)) > 30) continue;
      const next = logisticValues(a, y, candidate);
      if (next.ll >= ll - 1e-12 * Math.max(1, n)) {
        beta = candidate;
        accepted = true;
        break;
      }
    }
    if (!accepted) break;
  }
  throw new RangeError("DEGENERATE_VARIANCE");
}

export function computeRegression(method: string, p: Params, r: Result): void {
  const alpha = p.alpha === undefined ? 0.05 : num(p.alpha);
  check(alpha > 0 && alpha < 1 && 1 - alpha !== 1, "INVALID_ALPHA");
  const { a, y, transform } = design(p),
    n = a.length,
    k = a[0].length;
  r.sampleSizes = { A: { original: n, included: n, omitted: 0 } };
  if (method === "regression.linear" || method === "regression.linear_hc3") {
    const robust = method === "regression.linear_hc3";
    const df = n - k,
      mean = sum(y) / n,
      centered = y.map((v) => v - mean),
      sst = dot(centered, centered);
    check(sst > 0, "DEGENERATE_VARIANCE");
    check(Math.sqrt(sst / n) >= 1e-13 * Math.abs(mean), "NEAR_CONSTANT");
    const { q, r: upper } = qr(a),
      gamma = solveUpper(upper, matvec(transpose(q), centered)),
      predictedCentered = matvec(a, gamma),
      residual = centered.map((v, i) => v - predictedCentered[i]),
      sse = dot(residual, residual);
    check(sse > sst * 1e-24, "DEGENERATE_VARIANCE");
    const mse = sse / df,
      invR = inverseUpper(upper),
      coef = matvec(transform, gamma);
    coef[0] += mean;
    let se = multiply(transform, invR).map((row) =>
        Math.sqrt(mse * dot(row, row)),
      ),
      leverage = q.map((row) => Math.max(0, Math.min(1, dot(row, row)))),
      standardized = residual.map((e, i) => {
        const rem = 1 - leverage[i];
        return rem > 1e-12 ? e / Math.sqrt(mse * rem) : null;
      }),
      cooks = residual.map((e, i) => {
        const h = leverage[i],
          rem = 1 - h;
        return rem > 1e-12 ? (e * e * h) / (k * mse * rem * rem) : null;
      }),
      r2 = Math.max(0, Math.min(1, 1 - sse / sst)),
      f = Math.max(0, sst - sse) / (k - 1) / mse;
    if (standardized.some((v) => v === null))
      r.warnings.push("HIGH_LEVERAGE_DIAGNOSTIC_UNDEFINED");
    let modelStatistic = f;
    if (robust) {
      check(
        leverage.every((h) => 1 - h > 1e-12),
        "DEGENERATE_VARIANCE",
      );
      const weightedQ = q.map((row, i) =>
        row.map((v) => (v * residual[i]) / (1 - leverage[i])),
      );
      const factor = multiply(invR, transpose(weightedQ));
      const scale = Math.max(
        ...factor.map((row) => Math.max(...row.map(Math.abs))),
      );
      check(scale > 0 && Number.isFinite(scale), "DEGENERATE_VARIANCE");
      const normalized = factor.map((row) => row.map((v) => v / scale));
      qr(transpose(normalized), false);
      const originalFactor = multiply(transform, factor);
      se = originalFactor.map((row) => Math.sqrt(dot(row, row)));
      const { r: robustR } = qr(transpose(normalized.slice(1)), false);
      const z = solveLowerTranspose(
        robustR,
        gamma.slice(1).map((v) => v / scale),
      );
      modelStatistic = dot(z, z) / (k - 1);
      r.warnings.push("HC3_NOT_CLUSTER_ROBUST");
      if (n < 50 || df < 20) r.warnings.push("HC3_SMALL_SAMPLE_APPROXIMATION");
      if (Math.max(...leverage) > 0.5) r.warnings.push("HC3_HIGH_LEVERAGE");
    }
    inference(r, modelStatistic, fTail(modelStatistic, k - 1, df), df, alpha);
    r.estimate = { estimand: "R squared", value: r2, unit: "proportion" };
    r.assumptions = {
      independentErrors: "unknown",
      linearMean: "unknown",
      homoskedasticErrors: "unknown",
      normalErrors: "unknown",
    };
    r.options = { intercept: true, standardErrors: "classical" };
    if (robust) {
      r.assumptions = {
        independentErrors: "unknown",
        linearMean: "unknown",
        largeSampleApproximation: "unknown",
      };
      r.options = {
        intercept: true,
        standardErrors: "HC3",
        coefficientInference: "t",
        modelInference: "Wald F",
      };
    }
    const differences = residual.slice(1).map((v, i) => v - residual[i]);
    r.details = {
      modelDf: k - 1,
      residualDf: df,
      coefficients: coefficients(coef, se, alpha, df),
      adjustedR2: 1 - ((1 - r2) * (n - 1)) / df,
      sse,
      sst,
      rmse: Math.sqrt(sse / n),
      residualStandardError: Math.sqrt(mse),
      fitted: predictedCentered.map((v) => v + mean),
      residuals: residual,
      leverage,
      standardizedResiduals: standardized,
      cooksDistance: cooks,
      varianceInflationFactors: invR.slice(1).map((row) => n * dot(row, row)),
      durbinWatson: dot(differences, differences) / sse,
    };
    return;
  }
  check(method === "regression.logistic", "UNSUPPORTED_METHOD");
  check(
    y.every((v) => v === 0 || v === 1),
    "INVALID_PARAMETERS",
  );
  const rate = sum(y) / n;
  check(rate > 0 && rate < 1, "DEGENERATE_VARIANCE");
  qr(a, false);
  const gamma = logisticFit(a, y),
    fit = logisticValues(a, y, gamma),
    { q, r: upper } = qr(
      a.map((row, i) => row.map((v) => v * Math.sqrt(fit.w[i]))),
    ),
    se = multiply(transform, inverseUpper(upper)).map((row) =>
      Math.sqrt(dot(row, row)),
    ),
    nullLL = n * (rate * Math.log(rate) + (1 - rate) * Math.log1p(-rate)),
    likelihoodRatio = Math.max(0, 2 * (fit.ll - nullLL)),
    r2 = Math.max(0, 1 - fit.ll / nullLL);
  if (Math.min(sum(y), n - sum(y)) < 10 * k)
    r.warnings.push("LOW_EVENTS_PER_PARAMETER");
  inference(r, likelihoodRatio, chiTail(likelihoodRatio, k - 1), k - 1, alpha);
  r.estimate = {
    estimand: "McFadden R squared",
    value: r2,
    unit: "proportion",
  };
  r.assumptions = {
    independentUnits: "unknown",
    linearLogit: "unknown",
    binaryResponse: "supported",
    largeSampleApproximation: "unknown",
  };
  r.options = { intercept: true, standardErrors: "Wald" };
  r.details = {
    converged: true,
    modelDf: k - 1,
    coefficients: coefficients(matvec(transform, gamma), se, alpha),
    logLikelihood: fit.ll,
    nullLogLikelihood: nullLL,
    deviance: -2 * fit.ll,
    nullDeviance: -2 * nullLL,
    aic: 2 * k - 2 * fit.ll,
    bic: k * Math.log(n) - 2 * fit.ll,
    brierScore: dot(fit.residual, fit.residual) / n,
    fitted: fit.p,
    residuals: fit.residual,
    pearsonResiduals: fit.residual.map((v, i) => v / Math.sqrt(fit.w[i])),
    devianceResiduals: fit.losses.map(
      (v, i) => Math.sign(fit.residual[i]) * Math.sqrt(2 * v),
    ),
    leverage: q.map((row) => Math.max(0, Math.min(1, dot(row, row)))),
  };
}

// Internal numerical helpers shared with the additive GLM implementation.
export {
  design,
  qr,
  solveUpper,
  solveLowerTranspose,
  transpose,
  inverseUpper,
  multiply,
  matvec,
  coefficients,
  inference,
  dot,
  sum,
};
