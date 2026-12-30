import assert from "node:assert/strict";
import test from "node:test";
import { analyze } from "@wauprianto/statcore";

const near = (a, b, tol = 1e-10) =>
  assert.ok(Math.abs(a - b) <= tol * Math.max(1, Math.abs(b)), `${a} != ${b}`);

test("D'Agostino-Pearson reference and exact symmetry", () => {
  const values = Array.from({ length: 24 }, (_, i) => ((i * i) % 17) + i / 8);
  const r = analyze("diagnostics.normality", { values });
  assert.equal(r.status, "ok");
  near(r.statistic, 5.330403721208195);
  near(r.pValue, 0.06958530558363152);
  assert.equal(r.df, 2);
  assert.equal(r.decision, "fail_to_reject");
  const a = analyze("diagnostics.normality", {
    values: Array.from({ length: 21 }, (_, i) => i - 10),
  });
  near(a.details.skewZ, 0);
  near(a.statistic, a.details.kurtosisZ ** 2);
});

test("median Levene agrees with scipy", () => {
  const r = analyze("diagnostics.levene", {
    groups: [
      [1, 2, 3, 4, 5],
      [1, 4, 8, 10, 15],
      [4, 6, 7, 8, 13],
    ],
  });
  assert.equal(r.status, "ok");
  near(r.statistic, 1.89937106918239);
  near(r.pValue, 0.19202262920067922);
  assert.equal(r.df, 12);
});

test("Tukey flags retain original indices without inference", () => {
  const r = analyze("diagnostics.outliers", { values: [99, 4, 1, 2, 3] });
  assert.equal(r.status, "ok");
  assert.deepEqual(r.details.outliers, [{ index: 0, value: 99 }]);
  assert.equal(r.pValue, null);
  assert.equal(r.alpha, null);
  assert.equal(r.decision, "not_applicable");
  assert.ok(
    analyze("diagnostics.outliers", {
      values: [1, 1, 1, 1, 3],
    }).warnings.includes("ZERO_IQR"),
  );
});

test("VIF agrees with analytic reference without inference", () => {
  const x = [
    [1, 3],
    [2, 5],
    [3, 6],
    [4, 4],
    [5, 5],
    [6, 4],
  ];
  for (const rows of [x, x.map(([a, b]) => [a * 1e30, b * 1e-30])]) {
    const r = analyze("diagnostics.vif", { x: rows });
    assert.equal(r.status, "ok");
    near(r.details.maxVif, 1.0239361702127665);
    for (const col of r.details.predictors) {
      near(col.vif, 1.0239361702127665);
      near(col.tolerance, 0.9766233766233761);
    }
    assert.equal(r.pValue, null);
  }
});

test("invalid diagnostic inputs and rank deficiency are rejected", () => {
  for (const [method, params, code] of [
    [
      "diagnostics.normality",
      { values: Array(20).fill(1) },
      "DEGENERATE_VARIANCE",
    ],
    [
      "diagnostics.normality",
      { values: Array(19).fill(1) },
      "INSUFFICIENT_SAMPLE",
    ],
    [
      "diagnostics.levene",
      {
        groups: [
          [1, 1, 1],
          [2, 2, 2],
        ],
      },
      "DEGENERATE_VARIANCE",
    ],
    [
      "diagnostics.outliers",
      { values: [1, 2, 3, Infinity] },
      "NONFINITE_VALUE",
    ],
    [
      "diagnostics.outliers",
      { values: [1, 2, 3, 1e101] },
      "INVALID_INPUT_OR_RANGE",
    ],
    [
      "diagnostics.vif",
      {
        x: [
          [1, 2],
          [2, 4],
          [3, 6],
          [4, 8],
        ],
      },
      "DEGENERATE_VARIANCE",
    ],
  ]) {
    const r = analyze(method, params);
    assert.equal(r.status, "invalid", method);
    assert.equal(r.error.code, code, method);
  }
});
