import {
  centerParts,
  checkedVariance,
  meanContrast,
  scaledSd,
  sum as stableSum,
} from "./moments.js";
import type { Params, Result, Alternative } from "./index.js";
import {
  numeric as num,
  requireValue as check,
  fTail,
  sf,
  chiTail,
} from "./probability.js";
const MAX_VALUES = 50000;
const sum = (a: number[]) => a.reduce((s, v) => s + v, 0);

const sizes = (original: number, included = original) => ({
  original,
  included,
  omitted: original - included,
});
function array(data: unknown, minimum = 2): number[] {
  check(Array.isArray(data) && !data.some(Array.isArray), "INVALID_SHAPE");
  check(data.length <= MAX_VALUES, "RESOURCE_LIMIT");
  check(data.length >= minimum, "INSUFFICIENT_SAMPLE");
  return data.map((v) => num(v));
}
function groups(data: unknown) {
  check(Array.isArray(data) && data.length >= 2, "INVALID_SHAPE");
  check(data.length <= 30, "RESOURCE_LIMIT");
  const a = data.map((v) => array(v));
  check(sum(a.map((g) => g.length)) <= MAX_VALUES, "RESOURCE_LIMIT");
  return a;
}
function summary(a: number[][]) {
  const anchor = centerParts(a[0]);
  const relative: number[] = [];
  const stats = a.map((g) => {
    const parts = centerParts(g);
    relative.push(meanContrast(parts, anchor));
    return {
      n: g.length,
      mean: parts.mean,
      variance: checkedVariance(scaledSd(parts.dev, g.length - 1)),
    };
  });
  return { stats, relative, anchor };
}
function rank(a: number[]) {
  const sorted = a.map((v, i) => ({ v, i })).sort((a, b) => a.v - b.v),
    ranks = Array<number>(a.length);
  let ties = 0;
  for (let i = 0; i < sorted.length;) {
    let j = i + 1;
    while (j < sorted.length && sorted[j].v === sorted[i].v) j++;
    for (let k = i; k < j; k++) ranks[sorted[k].i] = (i + 1 + j) / 2;
    const t = j - i;
    ties += t ** 3 - t;
    i = j;
  }
  return { ranks, ties };
}
function normalP(z: number, alt: Alternative) {
  return alt === "two-sided"
    ? 2 * sf(Math.abs(z))
    : sf(alt === "greater" ? z : -z);
}
function rankHypothesis(label: string, alt: Alternative) {
  return {
    H0: label + " = 0",
    H1:
      label +
      " " +
      (alt === "two-sided" ? "≠" : alt === "less" ? "<" : ">") +
      " 0",
    alternative: alt,
  };
}
export function computeGroupComparison(method: string, p: Params, r: Result) {
  const alpha = p.alpha === undefined ? 0.05 : num(p.alpha);
  r.alpha = alpha;
  const alt = (p.alternative ?? "two-sided") as Alternative;
  if (method.startsWith("anova.") || method === "rank.kruskal") {
    const a = groups(p.groups),
      k = a.length,
      n = sum(a.map((g) => g.length));
    r.sampleSizes = Object.fromEntries(
      a.map((g, i) => ["G" + (i + 1), sizes(g.length)]),
    );
    if (method === "rank.kruskal") {
      const { ranks, ties } = rank(a.flat());
      const factor = 1 - ties / (n ** 3 - n);
      check(factor > 0, "DEGENERATE_VARIANCE");
      let offset = 0,
        total = 0;
      const meanRanks: number[] = [];
      for (const g of a) {
        const rs = sum(ranks.slice(offset, offset + g.length));
        offset += g.length;
        meanRanks.push(rs / g.length);
        total += rs ** 2 / g.length;
      }
      const h = Math.max(
        0,
        ((12 * total) / (n * (n + 1)) - 3 * (n + 1)) / factor,
      );
      r.hypothesis = {
        H0: "all group rank distributions equal",
        H1: "at least one group differs",
        alternative: "greater",
      };
      r.statistic = h;
      r.df = k - 1;
      r.pValue = chiTail(h, k - 1);
      r.assumptions = {
        independentUnits: "unknown",
        similarShapeForLocation: "unknown",
      };
      if (Math.min(...a.map((g) => g.length)) < 5)
        r.warnings.push("SMALL_SAMPLE_ASYMPTOTIC");
      r.effectSize = {
        name: "epsilon squared",
        value: Math.max(0, (h - k + 1) / (n - k)),
        definition: "max(0,(H-k+1)/(N-k))",
      };
      r.options = { method: "tie-corrected asymptotic" };
      r.details = { meanRanks, tieCorrection: factor };
      return;
    }
    const { stats, relative, anchor } = summary(a);
    r.hypothesis = {
      H0: "all group means equal",
      H1: "at least one group mean differs",
      alternative: "greater",
    };
    if (method === "anova.oneway") {
      const avg = stableSum(stats.map((s, i) => s.n * relative[i])) / n;
      const between = stableSum(
          stats.map((s, i) => s.n * (relative[i] - avg) ** 2),
        ),
        within = sum(stats.map((s) => (s.n - 1) * s.variance));
      check(within > 0, "DEGENERATE_VARIANCE");
      const d1 = k - 1,
        d2 = n - k,
        f = between / d1 / (within / d2);
      r.statistic = f;
      r.df = d2;
      r.pValue = fTail(f, d1, d2);
      r.assumptions = {
        independentUnits: "unknown",
        normalResiduals: "unknown",
        equalVariance: "unknown",
      };
      r.effectSize = {
        name: "eta squared",
        value: between / (between + within),
        definition: "SS between / SS total",
      };
      r.options = { method: "classical" };
      r.details = {
        dfBetween: d1,
        dfWithin: d2,
        ssBetween: between,
        ssWithin: within,
        groups: stats,
      };
      return;
    }
    check(
      stats.every((s) => s.variance > 0),
      "DEGENERATE_VARIANCE",
    );
    const weights = stats.map((s) => s.n / s.variance),
      total = sum(weights);
    const avg = stableSum(
      stats.map((_, i) => (weights[i] / total) * relative[i]),
    );
    const term = sum(
      stats.map((s, i) => (1 - weights[i] / total) ** 2 / (s.n - 1)),
    );
    const d1 = k - 1,
      d2 = (k * k - 1) / (3 * term),
      f =
        stableSum(stats.map((_, i) => weights[i] * (relative[i] - avg) ** 2)) /
        d1 /
        (1 + (2 * (k - 2) * term) / (k * k - 1));
    r.statistic = f;
    r.df = d2;
    r.pValue = fTail(f, d1, d2);
    r.assumptions = {
      independentUnits: "unknown",
      normalMeans: "unknown",
      equalVariance: "not_applicable",
    };
    r.options = { method: "Welch" };
    r.details = {
      dfBetween: d1,
      dfWithin: d2,
      weightedMean: stableSum([anchor.origin, anchor.offset, avg]),
      groups: stats,
    };
    return;
  }
  const a = array(p.group_a),
    b = array(p.group_b),
    n = a.length,
    m = b.length;
  if (method === "rank.mannwhitney") {
    check(n + m <= MAX_VALUES, "RESOURCE_LIMIT");
    const { ranks, ties } = rank(a.concat(b)),
      u = sum(ranks.slice(0, n)) - (n * (n + 1)) / 2;
    const variance =
      ((n * m) / 12) * (n + m + 1 - ties / ((n + m) * (n + m - 1)));
    check(variance > 0, "DEGENERATE_VARIANCE");
    const z = (u - (n * m) / 2) / Math.sqrt(variance);
    r.hypothesis = rankHypothesis("rank location", alt);
    r.statistic = u;
    r.pValue = normalP(z, alt);
    r.sampleSizes = { A: sizes(n), B: sizes(m) };
    r.assumptions = {
      independentUnits: "unknown",
      similarShapeForLocation: "unknown",
    };
    if (Math.min(n, m) < 8) r.warnings.push("SMALL_SAMPLE_ASYMPTOTIC");
    r.effectSize = {
      name: "rank biserial",
      value: (2 * u) / (n * m) - 1,
      definition: "2U/(nA*nB)-1",
    };
    r.options = {
      method: "normal approximation",
      continuityCorrection: false,
      alternative: alt,
    };
    r.details = { z, uOther: n * m - u, tieSum: ties };
    return;
  }
  check(n === m, "LENGTH_MISMATCH");
  const d = a.map((v, i) => v - b[i]).filter((v) => v !== 0);
  check(d.every(Number.isFinite), "INVALID_INPUT_OR_RANGE");
  const count = d.length;
  check(count >= 2, "INSUFFICIENT_SAMPLE");
  const { ranks, ties } = rank(d.map(Math.abs)),
    positive = sum(ranks.filter((_, i) => d[i] > 0)),
    negative = sum(ranks.filter((_, i) => d[i] < 0));
  const variance = (count * (count + 1) * (2 * count + 1)) / 24 - ties / 48;
  check(variance > 0, "DEGENERATE_VARIANCE");
  const z = (positive - (count * (count + 1)) / 4) / Math.sqrt(variance);
  r.hypothesis = rankHypothesis("signed rank location", alt);
  r.statistic = positive;
  r.pValue = normalP(z, alt);
  r.sampleSizes = { A: sizes(n, count), B: sizes(m, count) };
  r.assumptions = {
    independentPairs: "unknown",
    symmetricDifferences: "unknown",
  };
  if (count < 8) r.warnings.push("SMALL_SAMPLE_ASYMPTOTIC");
  r.effectSize = {
    name: "rank biserial",
    value: (positive - negative) / (positive + negative),
    definition: "(W+ - W-)/(W+ + W-)",
  };
  r.options = {
    method: "normal approximation",
    continuityCorrection: false,
    alternative: alt,
    zeroMethod: "wilcox",
  };
  r.details = { z, wNegative: negative, zerosOmitted: n - count, tieSum: ties };
}
