/** Reproducible, bounded resampling and Bayesian methods (browser-compatible). */
import type { Params, Result } from "./index.js";
import { nearbyOrigin, scaledSd, sum as stableSum } from "./moments.js";
import {
  betaCdf,
  numeric as num,
  requireValue as check,
} from "./probability.js";

const MAX_DRAWS = 2_000_000,
  MAX_VECTOR = 100_000,
  MAX_REPETITIONS = 20_000,
  MAX_COUNT = 100_000;

function integer(
  x: unknown,
  lo: number,
  hi: number,
  code = "INVALID_PARAMETERS",
) {
  check(
    typeof x === "number" && Number.isSafeInteger(x) && x >= lo && x <= hi,
    code,
  );
  return x;
}
function vector(x: unknown, minimum = 2): number[] {
  check(Array.isArray(x) && !x.some(Array.isArray), "INVALID_SHAPE");
  check(x.length <= MAX_VECTOR, "RESOURCE_LIMIT");
  check(x.length >= minimum, "INSUFFICIENT_SAMPLE");
  const values = Array.from(x, num);
  check(
    values.every((v) => Math.abs(v) <= 1e150),
    "INVALID_INPUT_OR_RANGE",
  );
  return values;
}
function mean(a: number[]) {
  return stableSum(a) / a.length;
}
function quantile(sorted: number[], q: number) {
  const index = (sorted.length - 1) * q,
    i = Math.floor(index);
  return i === sorted.length - 1
    ? sorted[i]
    : sorted[i] + (sorted[i + 1] - sorted[i]) * (index - i);
}
function resampleOptions(p: Params, n: number) {
  const repetitions = integer(
      p.repetitions === undefined ? 2000 : p.repetitions,
      100,
      MAX_REPETITIONS,
    ),
    seed = integer(p.seed === undefined ? 12345 : p.seed, 1, 0xffffffff);
  check(repetitions * n <= MAX_DRAWS, "RESOURCE_LIMIT");
  let state = seed;
  function index(bound: number) {
    state ^= state << 13;
    state ^= state >>> 17;
    state = (state ^ (state << 5)) >>> 0;
    return Math.floor((state / 4294967296) * bound);
  }
  return { repetitions, seed, index };
}
function size(n: number) {
  return { original: n, included: n, omitted: 0 };
}
function estimate(estimand: string, value: number, unit = "data") {
  return { estimand, value, unit };
}
function interval(
  estimand: string,
  low: number,
  high: number,
  alpha: number,
  method: string,
) {
  return {
    estimand,
    low,
    high,
    level: 1 - alpha,
    method,
    bound: "both" as const,
  };
}
function logistic(x: number) {
  if (x >= 0) return 1 / (1 + Math.exp(-x));
  const exp = Math.exp(x);
  return exp / (1 + exp);
}
/** Inverse CDF in logit space avoids tiny-quantile cancellation. */
function betaQuantile(p: number, a: number, b: number) {
  let lo = -745,
    hi = 40;
  for (let i = 0; i < 100; i++) {
    const mid = (lo + hi) / 2;
    if (betaCdf(logistic(mid), a, b) < p) lo = mid;
    else hi = mid;
  }
  return logistic((lo + hi) / 2);
}

export function computeResampling(method: string, p: Params, r: Result): void {
  const alpha = p.alpha === undefined ? 0.05 : num(p.alpha);
  check(alpha > 0 && alpha < 1 && 1 - alpha !== 1, "INVALID_ALPHA");
  r.alpha = alpha;

  if (method === "bootstrap.mean") {
    const a = vector(p.values),
      n = a.length;
    const { repetitions, seed, index } = resampleOptions(p, n);
    const draws: number[] = [];
    const origin = nearbyOrigin(a),
      shifted = a.map((v) => v - origin);
    let lowest = a[0],
      highest = a[0];
    for (const value of a) {
      lowest = Math.min(lowest, value);
      highest = Math.max(highest, value);
    }
    for (let i = 0; i < repetitions; i++) {
      const drawn = Array.from({ length: n }, () => shifted[index(n)]);
      draws.push(mean(drawn));
    }
    const drawMean = mean(draws),
      bootstrapSE = scaledSd(
        draws.map((x) => x - drawMean),
        repetitions - 1,
      );
    draws.sort((x, y) => x - y);
    r.estimate = estimate("mean", origin + mean(shifted));
    r.confidenceInterval = interval(
      "mean",
      origin + quantile(draws, alpha / 2),
      origin + quantile(draws, 1 - alpha / 2),
      alpha,
      "percentile bootstrap",
    );
    r.assumptions = {
      independentUnits: "unknown",
      representativeSample: "unknown",
    };
    r.warnings =
      lowest === highest
        ? ["MONTE_CARLO_INTERVAL", "DEGENERATE_BOOTSTRAP"]
        : ["MONTE_CARLO_INTERVAL"];
    r.sampleSizes = { A: size(n) };
    r.options = { repetitions, seed };
    r.details = { bootstrapSE };
    return;
  }

  if (method === "permutation.mean") {
    const a = vector(p.group_a),
      b = vector(p.group_b),
      na = a.length,
      nb = b.length,
      n = na + nb;
    const alternative =
      p.alternative === undefined ? "two-sided" : p.alternative;
    check(
      alternative === "greater" ||
        alternative === "less" ||
        alternative === "two-sided",
      "INVALID_ALTERNATIVE",
    );
    const { repetitions, seed, index } = resampleOptions(p, n);
    const pooled = [...a, ...b],
      origin = nearbyOrigin(pooled),
      shifted = pooled.map((x) => x - origin),
      obs = mean(shifted.slice(0, na)) - mean(shifted.slice(na));
    let extreme = 0;
    for (let rep = 0; rep < repetitions; rep++) {
      const shuffled = shifted.slice();
      for (let i = n - 1; i > 0; i--) {
        const j = index(i + 1);
        [shuffled[i], shuffled[j]] = [shuffled[j], shuffled[i]];
      }
      const stat = mean(shuffled.slice(0, na)) - mean(shuffled.slice(na)),
        tolerance = 1e-12 * Math.max(Math.abs(obs), Math.abs(stat));
      if (
        alternative === "greater"
          ? stat >= obs - tolerance
          : alternative === "less"
            ? stat <= obs + tolerance
            : Math.abs(stat) >= Math.abs(obs) - tolerance
      )
        extreme++;
    }
    r.statistic = obs;
    r.estimate = estimate("mean(A)-mean(B)", obs);
    r.pValue = (extreme + 1) / (repetitions + 1);
    r.hypothesis = {
      H0: "mean(A)-mean(B) = 0",
      H1:
        "mean(A)-mean(B) " +
        (alternative === "greater" ? ">" : alternative === "less" ? "<" : "≠") +
        " 0",
      alternative,
    };
    r.assumptions = { exchangeability: "unknown", independentUnits: "unknown" };
    r.warnings = ["MONTE_CARLO_PVALUE"];
    r.sampleSizes = { A: size(na), B: size(nb) };
    r.options = { repetitions, seed, alternative };
    r.details = { extremeCount: extreme, resolution: 1 / (repetitions + 1) };
    return;
  }

  if (method === "bayes.beta_binomial") {
    const n = integer(p.n, 0, MAX_COUNT, "INVALID_COUNTS"),
      k = integer(p.k, 0, n, "INVALID_COUNTS"),
      pa = p.prior_a === undefined ? 1 : num(p.prior_a),
      pb = p.prior_b === undefined ? 1 : num(p.prior_b);
    check(
      pa >= 0.1 && pa <= 10_000 && pb >= 0.1 && pb <= 10_000,
      "INVALID_PARAMETERS",
    );
    const a = pa + k,
      b = pb + (n - k),
      concentration = a + b,
      posteriorMean = a / concentration,
      posteriorVariance =
        (posteriorMean * (1 - posteriorMean)) / (concentration + 1);
    const low = betaQuantile(alpha / 2, a, b),
      high = 1 - betaQuantile(alpha / 2, b, a);
    r.estimate = estimate("posterior mean", posteriorMean, "proportion");
    r.confidenceInterval = interval(
      "probability",
      low,
      high,
      alpha,
      "equal-tailed Beta posterior",
    );
    r.assumptions = {
      independentBernoulli: "unknown",
      constantProbability: "unknown",
    };
    r.warnings = [
      "CREDIBLE_INTERVAL_NOT_CONFIDENCE_INTERVAL",
      ...(n === 0 ? ["PRIOR_ONLY"] : []),
    ];
    r.sampleSizes = { A: size(n) };
    r.options = { priorA: pa, priorB: pb };
    r.details = {
      posteriorAlpha: a,
      posteriorBeta: b,
      posteriorVariance,
      predictiveSuccessProbability: posteriorMean,
    };
    return;
  }

  check(method === "adjust.pvalues", "UNSUPPORTED_METHOD");
  const values = vector(p.values, 1),
    n = values.length;
  check(
    values.every((x) => x >= 0 && x <= 1),
    "INVALID_PROBABILITY",
  );
  const rawCorrection = p.correction === undefined ? "holm" : p.correction,
    correction =
      rawCorrection === "benjamini-hochberg" || rawCorrection === "fdr_bh"
        ? "bh"
        : rawCorrection;
  check(
    correction === "holm" || correction === "bonferroni" || correction === "bh",
    "INVALID_PARAMETERS",
  );
  const order = values.map((_, i) => i).sort((i, j) => values[i] - values[j]),
    adjusted = Array<number>(n).fill(0);
  if (correction === "bonferroni") {
    for (let i = 0; i < n; i++) adjusted[i] = Math.min(1, values[i] * n);
  } else if (correction === "holm") {
    let running = 0;
    for (let i = 0; i < n; i++) {
      running = Math.max(running, values[order[i]] * (n - i));
      adjusted[order[i]] = Math.min(1, running);
    }
  } else {
    let running = 1;
    for (let i = n - 1; i >= 0; i--) {
      running = Math.min(running, (values[order[i]] * n) / (i + 1));
      adjusted[order[i]] = running;
    }
  }
  const rejected = adjusted.map((x) => x <= alpha),
    rejectedCount = rejected.filter(Boolean).length;
  r.estimate = estimate("rejections", rejectedCount, "tests");
  r.assumptions = { validPValues: "unknown" };
  if (correction === "bh") {
    r.assumptions.independenceOrPositiveDependence = "unknown";
    r.warnings.push("BH_DEPENDENCE_ASSUMPTION");
  }
  r.sampleSizes = { A: size(n) };
  r.options = { correction };
  r.details = { adjustedPValues: adjusted, rejected, rejectedCount };
}
