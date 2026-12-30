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
const y = [1, 4, 3, 8, 6, 9, 10, 8, 13, 17];
const near = (a, b, tol = 1e-8) =>
  assert.ok(Math.abs(a - b) <= tol * Math.max(1, Math.abs(b)), `${a} != ${b}`);

test("HC3 covariance, Wald F and t inference agree with direct NumPy/SciPy sandwich", () => {
  const r = analyze("regression.linear_hc3", { x, y });
  assert.equal(r.status, "ok");
  assert.equal(r.options.standardErrors, "HC3");
  assert.equal(r.df, 7);
  near(r.statistic, 47.80229694684688);
  near(r.pValue, 8.293910027145977e-5, 1e-10);
  const beta = [0.4917322834645823, 0.8889763779527543, 1.0187007874015748];
  const se = [0.6755579205512333, 0.15050033085506062, 0.41397592530558824];
  const p = [0.49030571168937304, 0.0005953774055338111, 0.04341609969022994];
  const low = [-1.1057083588264556, 0.5330996457401401, 0.039803274848417725];
  r.details.coefficients.forEach((row, j) => {
    near(row.estimate, beta[j]);
    near(row.se, se[j]);
    near(row.pValue, p[j]);
    near(row.ciLow, low[j]);
  });
  assert.ok(r.warnings.includes("HC3_NOT_CLUSTER_ROBUST"));
  assert.ok(r.warnings.includes("HC3_SMALL_SAMPLE_APPROXIMATION"));
});

test("HC3 changes units but not the Wald test", () => {
  const a = analyze("regression.linear_hc3", { x, y });
  const b = analyze("regression.linear_hc3", {
    x: x.map(([u, v]) => [100 * u + 10, 0.1 * v - 20]),
    y,
  });
  assert.equal(a.status, "ok");
  assert.equal(b.status, "ok");
  near(a.statistic, b.statistic);
  near(a.pValue, b.pValue, 1e-10);
  near(a.details.coefficients[1].se / 100, b.details.coefficients[1].se);
  near(a.details.coefficients[2].se / 0.1, b.details.coefficients[2].se);
});

test("HC3 rejects saturated leverage and exact fits without classical fallback", () => {
  for (const [x, y] of [
    [
      [
        [0, 0],
        [1, 0],
        [2, 0],
        [3, 0],
        [4, 1],
      ],
      [0, 1, 4, 3, 8],
    ],
    [
      [[0], [0], [1], [2], [3], [4]],
      [-1, 1, 1, 2, 3, 4],
    ],
    [
      [[0], [1], [2], [3]],
      [0, 1, 2, 3],
    ],
  ]) {
    const r = analyze("regression.linear_hc3", { x, y });
    assert.equal(r.status, "invalid");
    assert.equal(r.error.code, "DEGENERATE_VARIANCE");
    assert.equal(r.pValue, null);
  }
});
