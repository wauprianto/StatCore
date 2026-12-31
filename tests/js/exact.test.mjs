import assert from "node:assert/strict";
import test from "node:test";
import { analyze } from "@wauprianto/statcore";
const near = (a, b, tol = 1e-10) =>
  assert.ok(Math.abs(a - b) <= tol, `${a} != ${b}`);
test("conditional exact Mann–Whitney tails with tied midranks and large permutation counts", () => {
  for (const [alternative, p] of [
    ["two-sided", 0.6],
    ["less", 0.3],
    ["greater", 1],
  ]) {
    const r = analyze("rank.mannwhitney_exact", {
      group_a: [1, 2, 2],
      group_b: [2, 3],
      alternative,
    });
    assert.equal(r.status, "ok");
    assert.equal(r.statistic, 1);
    near(r.pValue, p);
    assert.equal(r.details.permutations, "10");
    assert.deepEqual(r.warnings, ["TIES_CONDITIONAL_EXACT"]);
  }
  const r = analyze("rank.mannwhitney_exact", {
    group_a: Array.from({ length: 32 }, (_, i) => i),
    group_b: Array.from({ length: 32 }, (_, i) => i + 32),
  });
  assert.equal(r.details.permutations, "1832624140942590534");
  assert.ok(Math.abs(r.pValue / (2 / 1832624140942590534) - 1) < 1e-12);
});
test("exact signed-rank ties, zero omission and tails", () => {
  const r = analyze("rank.wilcoxon_exact", {
    group_a: [2, 4, 2, 8],
    group_b: [1, 3, 2, 10],
  });
  assert.equal(r.status, "ok");
  assert.equal(r.statistic, 3);
  assert.equal(r.pValue, 1);
  assert.equal(r.details.permutations, "8");
  assert.equal(r.details.zerosOmitted, 1);
  assert.deepEqual(r.warnings, [
    "TIES_CONDITIONAL_EXACT",
    "ZERO_DIFFERENCES_OMITTED",
  ]);
  const s = analyze("rank.wilcoxon_exact", {
    group_a: [2, 4, 7],
    group_b: [1, 2, 4],
    alternative: "greater",
  });
  assert.equal(s.pValue, 0.125);
});
test("exact median CI conservative attained coverage and insufficient finite interval", () => {
  const r = analyze("ci.median_exact", {
    values: Array.from({ length: 10 }, (_, i) => i + 1),
  });
  assert.equal(r.status, "ok");
  assert.equal(r.estimate.value, 5.5);
  assert.equal(r.confidenceInterval.low, 2);
  assert.equal(r.confidenceInterval.high, 9);
  assert.equal(r.details.attainedCoverage, 0.978515625);
  assert.equal(
    analyze("ci.median_exact", { values: [1, 2, 3, 4, 5] }).error.code,
    "INSUFFICIENT_SAMPLE",
  );
});
test("Clopper–Pearson agrees with SciPy including n=100000 and boundary counts", () => {
  for (const [k, n, low, high] of [
    [0, 1, 0, 0.975],
    [1, 1, 0.025, 1],
    [0, 100000, 0, 3.6888114157924206e-5],
    [100000, 100000, 0.9999631118858421, 1],
    [1, 100000, 2.531780477933314e-7, 5.571516034774276e-5],
    [50000, 100000, 0.4968960624918004, 0.5031039375081996],
    [3, 10, 0.06673951117773447, 0.6524528500599973],
  ]) {
    const r = analyze("ci.proportion_exact", { k, n });
    assert.equal(r.status, "ok");
    near(r.confidenceInterval.low, low);
    near(r.confidenceInterval.high, high);
  }
});
test("resource caps and undefined signed-rank distribution are explicit", () => {
  assert.equal(
    analyze("rank.wilcoxon_exact", { group_a: [1, 2], group_b: [1, 2] }).error
      .code,
    "INSUFFICIENT_SAMPLE",
  );
  assert.equal(
    analyze("rank.mannwhitney_exact", {
      group_a: Array(33).fill(1),
      group_b: Array(32).fill(2),
    }).error.code,
    "RESOURCE_LIMIT",
  );
  assert.equal(
    analyze("ci.proportion_exact", { k: 2, n: 100001 }).error.code,
    "RESOURCE_LIMIT",
  );
  assert.equal(
    analyze("ci.median_exact", { values: Array(1001).fill(1) }).error.code,
    "RESOURCE_LIMIT",
  );
});

test("Extreme alpha, constant median, and maximum signed-rank counts", () => {
  for (const [alpha, k, n, low, high] of [
    [2 ** -53, 1, 100000, 5.551115123125783e-22, 0.00041163428462709373],
    [2 ** -53, 50000, 100000, 0.486885914611213, 0.513114085388787],
    [1 - 2 ** -53, 1, 100000, 6.93144778300426e-6, 1.6783412975174272e-5],
    [1 - 2 ** -53, 50000, 100000, 0.4999950000166667, 0.5000049999833334],
    [2 ** -53, 0, 100000, 0, 0.00037422943619203064],
    [2 ** -53, 100000, 100000, 0.999625770563808, 1],
  ]) {
    const r = analyze("ci.proportion_exact", { k, n, alpha });
    assert.equal(r.status, "ok");
    if (low > 0) assert.ok(Math.abs(r.confidenceInterval.low / low - 1) < 1e-8);
    else assert.equal(r.confidenceInterval.low, 0);
    assert.ok(Math.abs(r.confidenceInterval.high / high - 1) < 1e-8);
  }
  const w = analyze("rank.wilcoxon_exact", {
    group_a: Array.from({ length: 64 }, (_, i) => i + 1),
    group_b: Array(64).fill(0),
  });
  assert.equal(w.details.permutations, String(2n ** 64n));
  assert.equal(w.pValue, 2 ** -63);
  const c = analyze("ci.median_exact", {
    values: Array(64).fill(7),
    alpha: 2 ** -53,
  });
  assert.equal(c.confidenceInterval.low, 7);
  assert.equal(c.confidenceInterval.high, 7);
  assert.ok(c.details.attainedCoverage >= 1 - 2 ** -53);
  assert.ok(c.warnings.includes("TIES_COVERAGE_AT_LEAST_NOMINAL"));
  assert.equal(
    analyze("ci.median_exact", { values: Array(10).fill(7), alpha: 2 ** -53 })
      .error.code,
    "INSUFFICIENT_SAMPLE",
  );
  assert.equal(
    analyze("ci.median_exact", { values: Array(10).fill(7), alpha: 2 ** -54 })
      .error.code,
    "INVALID_ALPHA",
  );
});
