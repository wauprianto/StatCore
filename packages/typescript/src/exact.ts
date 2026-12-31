import type { Params, Result, Alternative } from "./index.js";
import {
  betaCdf,
  numeric as num,
  requireValue as check,
} from "./probability.js";
const TAIL = "twice min of inclusive tails, capped at 1";
const size = (n: number, m = n) => ({
  original: n,
  included: m,
  omitted: n - m,
});
function vector(x: unknown, cap: number) {
  check(Array.isArray(x) && !x.some(Array.isArray), "INVALID_SHAPE");
  check(x.length <= cap, "RESOURCE_LIMIT");
  check(x.length >= 1, "INSUFFICIENT_SAMPLE");
  return Array.from(x, num);
}
function ranks2(values: number[]) {
  const order = values
      .map((v, i) => ({ v, i }))
      .sort((a, b) => (a.v < b.v ? -1 : a.v > b.v ? 1 : 0)),
    ranks = Array<number>(values.length);
  let ties = 0;
  for (let i = 0; i < order.length;) {
    let j = i + 1;
    while (j < order.length && order[j].v === order[i].v) j++;
    for (let q = i; q < j; q++) ranks[order[q].i] = i + 1 + j;
    if (j - i > 1) ties += j - i;
    i = j;
  }
  return { ranks, ties };
}
function add(map: Map<number, bigint>, k: number, v: bigint) {
  map.set(k, (map.get(k) ?? 0n) + v);
}
function tail(map: Map<number, bigint>, obs: number, alt: Alternative) {
  let low = 0n,
    high = 0n,
    total = 0n;
  for (const [k, v] of map) {
    total += v;
    if (k <= obs) low += v;
    if (k >= obs) high += v;
  }
  const both = 2n * (low < high ? low : high),
    mult =
      alt === "less"
        ? low
        : alt === "greater"
          ? high
          : both > total
            ? total
            : both;
  return { pValue: Number(mult) / Number(total), permutations: String(total) };
}
const sum = (a: number[]) => a.reduce((s, v) => s + v, 0);
function hypothesis(name: string, alternative: Alternative) {
  return {
    H0: name + " = 0",
    H1:
      name +
      " " +
      (alternative === "two-sided" ? "≠" : alternative === "less" ? "<" : ">") +
      " 0",
    alternative,
  };
}
function betaQuantile(p: number, a: number, b: number) {
  let lo = -745,
    hi = 40;
  const logistic = (x: number) =>
    x >= 0 ? 1 / (1 + Math.exp(-x)) : Math.exp(x) / (1 + Math.exp(x));
  for (let i = 0; i < 100; i++) {
    const mid = (lo + hi) / 2;
    if (betaCdf(logistic(mid), a, b) < p) lo = mid;
    else hi = mid;
  }
  return logistic((lo + hi) / 2);
}
export function computeExact(method: string, p: Params, r: Result) {
  const alpha = p.alpha === undefined ? 0.05 : num(p.alpha),
    alt = (p.alternative ?? "two-sided") as Alternative;
  r.alpha = alpha;
  if (method === "rank.mannwhitney_exact") {
    const a = vector(p.group_a, 64),
      b = vector(p.group_b, 64),
      n = a.length,
      m = b.length;
    check(n + m <= 64, "RESOURCE_LIMIT");
    const { ranks, ties } = ranks2([...a, ...b]);
    const dp = Array.from({ length: n + 1 }, () => new Map<number, bigint>());
    dp[0].set(0, 1n);
    ranks.forEach((v, i) => {
      for (let j = Math.min(n, i + 1); j > 0; j--)
        for (const [k, c] of dp[j - 1]) add(dp[j], k + v, c);
    });
    const obs = sum(ranks.slice(0, n)),
      u = (obs - n * (n + 1)) / 2,
      exact = tail(dp[n], obs, alt);
    r.statistic = u;
    r.pValue = exact.pValue;
    r.hypothesis = hypothesis("rank location", alt);
    r.sampleSizes = { A: size(n), B: size(m) };
    r.assumptions = {
      independentUnits: "unknown",
      exchangeableUnderNull: "unknown",
      similarShapeForLocation: "unknown",
    };
    r.warnings = ties ? ["TIES_CONDITIONAL_EXACT"] : [];
    r.options = {
      method: "conditional exact permutation",
      alternative: alt,
      twoSidedConvention: TAIL,
    };
    r.details = {
      uOther: n * m - u,
      tiedObservations: ties,
      permutations: exact.permutations,
    };
    r.effectSize = {
      name: "rank biserial",
      value: (2 * u) / (n * m) - 1,
      definition: "2U/(nA*nB)-1",
    };
    return;
  }
  if (method === "rank.wilcoxon_exact") {
    const a = vector(p.group_a, 64),
      b = vector(p.group_b, 64);
    check(a.length === b.length, "LENGTH_MISMATCH");
    const d = a.map((v, i) => v - b[i]).filter((v) => v !== 0),
      n = d.length;
    check(n > 0, "INSUFFICIENT_SAMPLE");
    check(d.every(Number.isFinite), "INVALID_INPUT_OR_RANGE");
    const { ranks, ties } = ranks2(d.map(Math.abs)),
      dp = new Map<number, bigint>([[0, 1n]]);
    for (const v of ranks)
      for (const [k, c] of Array.from(dp)) add(dp, k + v, c);
    const obs = sum(ranks.filter((_, i) => d[i] > 0)),
      pos = obs / 2,
      neg = (sum(ranks) - obs) / 2,
      exact = tail(dp, obs, alt);
    r.statistic = pos;
    r.pValue = exact.pValue;
    r.hypothesis = hypothesis("signed rank location", alt);
    r.sampleSizes = { A: size(a.length, n), B: size(b.length, n) };
    r.assumptions = {
      independentPairs: "unknown",
      symmetricDifferences: "unknown",
    };
    r.warnings = [
      ...(ties ? ["TIES_CONDITIONAL_EXACT"] : []),
      ...(n !== a.length ? ["ZERO_DIFFERENCES_OMITTED"] : []),
    ];
    r.options = {
      method: "conditional exact sign permutation",
      alternative: alt,
      zeroMethod: "wilcox",
      twoSidedConvention: TAIL,
    };
    r.details = {
      wNegative: neg,
      zerosOmitted: a.length - n,
      tiedObservations: ties,
      permutations: exact.permutations,
    };
    r.effectSize = {
      name: "rank biserial",
      value: (pos - neg) / (pos + neg),
      definition: "(W+ - W-)/(W+ + W-)",
    };
    return;
  }
  if (method === "ci.median_exact") {
    const x = vector(p.values, 1000).sort((a, b) =>
        a < b ? -1 : a > b ? 1 : 0,
      ),
      n = x.length,
      total = 2n ** BigInt(n);
    let cumulative = 0n,
      choose = 1n,
      k = 0;
    for (let j = 0; j < Math.floor((n + 1) / 2); j++) {
      const candidate = cumulative + choose;
      if (Number(2n * candidate) / Number(total) > alpha) break;
      cumulative = candidate;
      k = j + 1;
      choose = (choose * BigInt(n - j)) / BigInt(j + 1);
    }
    check(k > 0, "INSUFFICIENT_SAMPLE");
    const i = Math.floor(n / 2),
      s = x[i - 1] + x[i],
      mid = n % 2 ? x[i] : Number.isFinite(s) ? s / 2 : x[i - 1] / 2 + x[i] / 2;
    r.estimate = { estimand: "median", value: mid, unit: "data" };
    r.sampleSizes = { A: size(n) };
    r.confidenceInterval = {
      estimand: "median",
      low: x[k - 1],
      high: x[n - k],
      level: 1 - alpha,
      method: "exact order statistics",
      bound: "both",
    };
    r.assumptions = {
      independent: "unknown",
      commonDistribution: "unknown",
      continuousAtMedian: "unknown",
    };
    r.details = {
      attainedCoverage: 1 - Number(2n * cumulative) / Number(total),
      lowerOrder: k,
      upperOrder: n - k + 1,
    };
    r.warnings = [
      "CONSERVATIVE_DISCRETE_COVERAGE",
      ...(new Set(x).size < n ? ["TIES_COVERAGE_AT_LEAST_NOMINAL"] : []),
    ];
    return;
  }
  const k = p.k,
    n = p.n;
  check(
    typeof k === "number" &&
      typeof n === "number" &&
      Number.isSafeInteger(k) &&
      Number.isSafeInteger(n) &&
      n >= 1 &&
      k >= 0 &&
      k <= n,
    "INVALID_COUNTS",
  );
  check(n <= 100000, "RESOURCE_LIMIT");
  const low = k === 0 ? 0 : betaQuantile(alpha / 2, k, n - k + 1),
    high = k === n ? 1 : 1 - betaQuantile(alpha / 2, n - k, k + 1);
  r.estimate = { estimand: "proportion", value: k / n, unit: "proportion" };
  r.sampleSizes = { A: size(n) };
  r.confidenceInterval = {
    estimand: "proportion",
    low,
    high,
    level: 1 - alpha,
    method: "Clopper-Pearson",
    bound: "both",
  };
  r.assumptions = {
    independentBernoulli: "unknown",
    constantProbability: "unknown",
  };
  r.warnings = ["CONSERVATIVE_DISCRETE_COVERAGE"];
}
