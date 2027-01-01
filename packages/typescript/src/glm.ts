import type { Params, Result } from "./index.js";
import {
  chiTail,
  critical,
  numeric as num,
  requireValue as check,
  sf,
  density,
} from "./probability.js";
import {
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
} from "./regression.js";

function saturated(y: number) {
  if (y === 0) return 0;
  if (y < 20)
    return (
      y * Math.log(y) -
      y -
      sum(Array.from({ length: y }, (_, j) => Math.log(j + 1)))
    );
  const z = 1 / y;
  return (
    -0.5 * Math.log(2 * Math.PI * y) -
    z * (1 / 12 - z * z * (1 / 360 - z * z * (1 / 1260 - (z * z) / 1680)))
  );
}
function poissonLoss(y: number, mu: number) {
  if (y === 0) return mu;
  const t = (y - mu) / mu;
  if (Math.abs(t) < 1e-4)
    return (
      mu * t * t * (0.5 + t * (-1 / 6 + t * (1 / 12 + t * (-1 / 20 + t / 30))))
    );
  return Math.max(0, y * Math.log(y / mu) - y + mu);
}
function values(a: number[][], y: number[], b: number[], probit: boolean) {
  const z = matvec(a, b);
  check(
    z.every((v) => Math.abs(v) <= 30),
    "DEGENERATE_VARIANCE",
  );
  const rows = z.map((v, i) => {
    if (probit) {
      const sign = 2 * y[i] - 1,
        t = sign * v,
        // For t >= 0, log1p retains the small complement even when Phi(t) rounds to 1.
        loss = t >= 0 ? -Math.log1p(-sf(t)) : -Math.log(sf(-t)),
        pdf = density(v);
      const mills = Math.exp((-t * t) / 2 - 0.5 * Math.log(2 * Math.PI) + loss);
      const w = mills * (mills + t),
        mu = sf(-v),
        survival = sf(v),
        variance = mu * survival;
      return {
        mu,
        residual: y[i] === 1 ? survival : -mu,
        w,
        variance,
        expected: (pdf * pdf) / variance,
        score: sign * mills,
        loss,
      };
    }
    const mu = Math.exp(v),
      residual = y[i] - mu,
      loss = poissonLoss(y[i], mu);
    return {
      mu,
      residual,
      w: mu,
      variance: mu,
      expected: mu,
      score: residual,
      loss,
    };
  });
  return {
    mu: rows.map((v) => v.mu),
    res: rows.map((v) => v.residual),
    w: rows.map((v) => v.w),
    variance: rows.map((v) => v.variance),
    expected: rows.map((v) => v.expected),
    score: rows.map((v) => v.score),
    loss: rows.map((v) => v.loss),
  };
}
export function computeGlm(method: string, p: Params, r: Result) {
  const probit = method === "regression.probit";
  check(probit || method === "regression.poisson", "UNSUPPORTED_METHOD");
  const alpha = p.alpha === undefined ? 0.05 : num(p.alpha);
  check(alpha > 0 && alpha < 1 && 1 - alpha !== 1, "INVALID_ALPHA");
  const { a, y, transform } = design(p),
    n = a.length,
    k = a[0].length,
    rate = sum(y) / n;
  check(
    y.every((v) =>
      probit ? v === 0 || v === 1 : v >= 0 && v <= 1e9 && Number.isInteger(v),
    ),
    "INVALID_PARAMETERS",
  );
  check(rate > 0 && (!probit || rate < 1), "DEGENERATE_VARIANCE");
  qr(a, false);
  const init = probit ? critical(1 - rate) : Math.log(rate);
  let b = a[0].map((_, j) => (j === 0 ? init : 0)),
    converged = false;
  for (let i = 0; i < 100; i++) {
    const fit = values(a, y, b, probit),
      loss = sum(fit.loss);
    const { r: upper } = qr(
      a.map((row, j) => row.map((v) => v * Math.sqrt(fit.w[j]))),
      false,
    );
    const grad = matvec(transpose(a), fit.score),
      step = solveUpper(upper, solveLowerTranspose(upper, grad));
    if (Math.max(...step.map(Math.abs)) <= 1e-8) {
      converged = true;
      break;
    }
    let accepted = false;
    for (let j = 0; j < 25; j++) {
      const candidate = b.map((v, l) => v + step[l] * 0.5 ** j);
      if (
        candidate.some((v) => Math.abs(v) > 30) ||
        matvec(a, candidate).some((v) => Math.abs(v) > 30)
      )
        continue;
      if (
        sum(values(a, y, candidate, probit).loss) <=
        loss + 1e-12 * Math.max(1, n)
      ) {
        b = candidate;
        accepted = true;
        break;
      }
    }
    if (!accepted) break;
  }
  check(converged, "DEGENERATE_VARIANCE");
  const fit = values(a, y, b, probit);
  const { r: upper } = qr(
    a.map((row, j) => row.map((v) => v * Math.sqrt(fit.w[j]))),
    false,
  );
  const { q } = qr(
    a.map((row, j) => row.map((v) => v * Math.sqrt(fit.expected[j]))),
  );
  const se = multiply(transform, inverseUpper(upper)).map((row) =>
    Math.sqrt(dot(row, row)),
  );
  const nullLoss = sum(
      values(
        a,
        y,
        a[0].map((_, j) => (j === 0 ? init : 0)),
        probit,
      ).loss,
    ),
    loss = sum(fit.loss);
  const sat = probit ? 0 : sum(y.map(saturated)),
    ll = sat - loss,
    nullLL = sat - nullLoss,
    lr = Math.max(0, 2 * (nullLoss - loss));
  const pearson = fit.res.map((v, i) => v / Math.sqrt(fit.variance[i])),
    chi = dot(pearson, pearson),
    phi = chi / (n - k);
  const warnings: string[] = [];
  if (probit && Math.min(sum(y), n - sum(y)) < 10 * k)
    warnings.push("LOW_EVENTS_PER_PARAMETER");
  if (!probit && phi > 1.5) warnings.push("POISSON_OVERDISPERSION");
  inference(r, lr, chiTail(lr, k - 1), k - 1, alpha);
  r.estimate = {
    estimand: "McFadden R squared",
    value: Math.max(0, 1 - ll / nullLL),
    unit: "proportion",
  };
  r.sampleSizes = { A: { original: n, included: n, omitted: 0 } };
  r.assumptions = probit
    ? {
        independentUnits: "unknown",
        largeSampleApproximation: "unknown",
        linearProbit: "unknown",
        binaryResponse: "supported",
      }
    : {
        independentUnits: "unknown",
        largeSampleApproximation: "unknown",
        linearLogMean: "unknown",
        countResponse: "supported",
        equidispersion: "unknown",
      };
  r.options = {
    intercept: true,
    standardErrors: "Wald",
    information: probit ? "observed" : "expected",
  };
  r.warnings.push(...warnings);
  r.details = {
    converged: true,
    modelDf: k - 1,
    residualDf: n - k,
    coefficients: coefficients(matvec(transform, b), se, alpha),
    logLikelihood: ll,
    nullLogLikelihood: nullLL,
    deviance: 2 * loss,
    nullDeviance: 2 * nullLoss,
    aic: 2 * k - 2 * ll,
    bic: k * Math.log(n) - 2 * ll,
    fitted: fit.mu,
    residuals: fit.res,
    pearsonResiduals: pearson,
    devianceResiduals: fit.loss.map(
      (v, j) => Math.sign(fit.res[j]) * Math.sqrt(2 * v),
    ),
    leverage: q.map((row) => Math.max(0, Math.min(1, dot(row, row)))),
    ...(probit
      ? { brierScore: dot(fit.res, fit.res) / n }
      : {
          pearsonChiSquared: chi,
          dispersion: phi,
          rmse: Math.sqrt(dot(fit.res, fit.res) / n),
        }),
  };
}
