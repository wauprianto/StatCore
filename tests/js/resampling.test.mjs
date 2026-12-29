import test from "node:test";
import assert from "node:assert/strict";
import { analyze } from "@wauprianto/statcore";

test("bootstrap mean reproduces seeded percentile confidence interval", () => {
  const params = { values: [1, 2, 3, 4, 5], repetitions: 2000, seed: 12345 };
  const r = analyze("bootstrap.mean", params);
  assert.equal(r.status, "ok");
  assert.deepEqual(r, analyze("bootstrap.mean", params));
  assert.equal(r.estimate.value, 3);
  assert.ok(Math.abs(r.confidenceInterval.low - 1.8) < 1e-12);
  assert.ok(Math.abs(r.confidenceInterval.high - 4.2) < 1e-12);
  assert.ok(Math.abs(r.details.bootstrapSE - 0.6358718475473274) < 1e-12);
  assert.equal(r.decision, "not_applicable");
});

test("permutation mean reproduces seeded counts and plus-one probability", () => {
  const params = {
    group_a: [1, 2, 3],
    group_b: [4, 5, 6],
    repetitions: 2000,
    seed: 12345,
  };
  const r = analyze("permutation.mean", params);
  assert.equal(r.status, "ok");
  assert.equal(r.statistic, -3);
  assert.equal(r.details.extremeCount, 238);
  assert.equal(r.pValue, 239 / 2001);
  assert.deepEqual(r, analyze("permutation.mean", params));
});

test("Beta posterior matches scipy quantiles and predictive mean", () => {
  const r = analyze("bayes.beta_binomial", { k: 3, n: 10 });
  assert.equal(r.status, "ok");
  assert.equal(r.estimate.value, 1 / 3);
  assert.ok(Math.abs(r.confidenceInterval.low - 0.10926344381909811) < 1e-11);
  assert.ok(Math.abs(r.confidenceInterval.high - 0.6097425595724213) < 1e-11);
  assert.equal(r.pValue, null);
  assert.equal(r.decision, "not_applicable");
  assert.ok(
    analyze("bayes.beta_binomial", { k: 0, n: 0 }).warnings.includes(
      "PRIOR_ONLY",
    ),
  );
});

test("multiple testing correction preserves original order and ties", () => {
  const values = [0.4, 0.001, 0.01, 0.03],
    expected = {
      holm: [0.4, 0.004, 0.03, 0.06],
      bonferroni: [1, 0.004, 0.04, 0.12],
      bh: [0.4, 0.004, 0.02, 0.04],
    };
  for (const correction of Object.keys(expected)) {
    const r = analyze("adjust.pvalues", { values, correction });
    assert.equal(r.status, "ok");
    for (let i = 0; i < values.length; i++)
      assert.ok(
        Math.abs(r.details.adjustedPValues[i] - expected[correction][i]) <
          1e-12,
      );
    assert.deepEqual(
      r.details.rejected,
      expected[correction].map((x) => x <= 0.05),
    );
  }
});

test("invalid parameters and resources fail closed", () => {
  for (const [m, p, code] of [
    ["bootstrap.mean", { values: [1, 2], seed: 0 }, "INVALID_PARAMETERS"],
    ["bootstrap.mean", { values: [1, null] }, "NONFINITE_VALUE"],
    [
      "bootstrap.mean",
      { values: Array(101).fill(1), repetitions: 20000 },
      "RESOURCE_LIMIT",
    ],
    [
      "permutation.mean",
      { group_a: [1, 2], group_b: [3, 4], alternative: "both" },
      "INVALID_ALTERNATIVE",
    ],
    ["bayes.beta_binomial", { k: 3, n: 2 }, "INVALID_COUNTS"],
    [
      "bayes.beta_binomial",
      { k: 0, n: 0, prior_a: 0.01 },
      "INVALID_PARAMETERS",
    ],
    ["adjust.pvalues", { values: [0.01, 1.01] }, "INVALID_PROBABILITY"],
  ]) {
    const r = analyze(m, p);
    assert.equal(r.status, "invalid", m);
    assert.equal(r.error.code, code, m);
  }
});
