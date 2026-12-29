import assert from "node:assert/strict";
import test from "node:test";
import { analyze } from "@wauprianto/statcore";

const x = [
  [1, 0],
  [2, 1],
  [4, 0],
  [5, 2],
  [5, 1],
  [7, 3],
  [8, 1],
  [9, 0],
  [11, 4],
  [13, 4],
];
const near = (a, b, tol = 1e-8) =>
  assert.ok(Math.abs(a - b) <= tol * Math.max(1, Math.abs(b)), `${a} != ${b}`);

test("multiple OLS coefficients and diagnostics agree with reference", () => {
  const r = analyze("regression.linear", {
    x,
    y: [1, 4, 3, 8, 6, 9, 10, 8, 13, 17],
  });
  assert.equal(r.status, "ok");
  near(r.statistic, 84.85452186355585);
  near(r.pValue, 1.2371929076470967e-5, 1e-12);
  near(r.estimate.value, 0.9603868605004169);
  near(r.details.coefficients[0].estimate, 0.4917322834645663);
  near(r.details.coefficients[1].estimate, 0.8889763779527561);
  near(r.details.coefficients[2].estimate, 1.0187007874015748);
  near(r.details.coefficients[0].se, 0.7019440989637878);
  near(
    r.details.leverage.reduce((s, v) => s + v, 0),
    3,
  );
  near(
    r.details.residuals.reduce((s, v) => s + v, 0),
    0,
  );
});

test("binary logistic regression produces finite MLE and LR test", () => {
  const r = analyze("regression.logistic", {
    x,
    y: [0, 1, 0, 1, 1, 0, 0, 1, 0, 1],
  });
  assert.equal(r.status, "ok");
  assert.equal(r.details.converged, true);
  near(r.statistic, 0.13295663803998892);
  near(r.pValue, 0.9356832021652141);
  near(r.details.coefficients[0].estimate, -0.33609554835860445);
  near(r.details.coefficients[1].estimate, 0.08909164576624808);
  near(r.details.coefficients[2].estimate, -0.1515417340746856);
  near(
    r.details.leverage.reduce((s, v) => s + v, 0),
    3,
  );
  assert.ok(r.details.fitted.every((p) => p >= 0 && p <= 1));
  assert.ok(r.warnings.includes("LOW_EVENTS_PER_PARAMETER"));
});

test("regression rejects rank deficiency, separation, undefined variance and invalid shapes", () => {
  for (const [method, params, code] of [
    [
      "regression.linear",
      { x: [[1], [2], [3]], y: [2, 4, 6] },
      "DEGENERATE_VARIANCE",
    ],
    [
      "regression.linear",
      {
        x: [
          [1, 2],
          [2, 4],
          [3, 6],
          [4, 8],
        ],
        y: [1, 2, 5, 2],
      },
      "DEGENERATE_VARIANCE",
    ],
    [
      "regression.logistic",
      { x: [[1], [2], [3], [4], [5], [6]], y: [0, 0, 0, 1, 1, 1] },
      "DEGENERATE_VARIANCE",
    ],
    [
      "regression.logistic",
      { x: [[1], [2], [3]], y: [0, 1, 3] },
      "INVALID_PARAMETERS",
    ],
    ["regression.linear", { x: [[1], [2], [3]], y: [1, 2] }, "LENGTH_MISMATCH"],
    [
      "regression.linear",
      { x: [[1], [null], [3]], y: [1, 2, 3] },
      "NONFINITE_VALUE",
    ],
  ]) {
    const r = analyze(method, params);
    assert.equal(r.status, "invalid");
    assert.equal(r.error.code, code);
  }
});

test("OLS leverage 1 does not invent Cook's distance", () => {
  const r = analyze("regression.linear", {
    x: [
      [0, 0],
      [1, 0],
      [2, 0],
      [3, 0],
      [4, 1],
    ],
    y: [0, 1, 4, 3, 8],
  });
  assert.equal(r.status, "ok");
  assert.equal(r.details.cooksDistance.at(-1), null);
  assert.equal(r.details.standardizedResiduals.at(-1), null);
  assert.ok(r.warnings.includes("HIGH_LEVERAGE_DIAGNOSTIC_UNDEFINED"));
});
