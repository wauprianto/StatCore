import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import Ajv from "ajv/dist/2020.js";
import {
  analyze,
  methods,
  describe,
  tTestIndependent,
} from "@wauprianto/statcore";
const read = (p) => JSON.parse(readFileSync(p, "utf8"));
const schema = new Ajv().compile(
  read("packages/contracts/schemas/result-v1.json"),
);
const cases = read("tests/fixtures/reference.json");
for (const [method, params, expected] of cases) {
  test(method, () => {
    const actual = analyze(method, params);
    assert.ok(schema(actual), JSON.stringify(schema.errors));
    assert.equal(actual.status, "ok");
    for (const [path, num] of Object.entries(expected)) {
      const val = path.split(".").reduce((a, k) => a[k], actual);
      assert.ok(Math.abs(val - num) <= 1e-12 + 1e-8 * Math.abs(num), path);
    }
    assert.equal(analyze(method, { bogus: true }).status, "invalid");
  });
}
test("registry and input safety", () => {
  assert.deepEqual(methods.slice().sort(), cases.map(([m]) => m).sort());
  const a = Object.freeze([3, 2, 1]);
  assert.equal(describe(a).details.median, 2);
  assert.equal(describe([1, null, 2], "omit").details.missing, 1);
  assert.equal(describe([1, Infinity], "omit").status, "invalid");
  assert.equal(analyze("__proto__", {}).status, "unsupported");
  assert.equal(
    tTestIndependent({ groupA: a, groupB: [4, 3, 2] }).method,
    "ttest.welch",
  );
  assert.equal(
    analyze("ttest.paired", { group_a: a, group_b: [3, 4] }).error.code,
    "LENGTH_MISMATCH",
  );
  assert.equal(
    analyze("ttest.one", { values: a, alpha: 1 }).error.code,
    "INVALID_ALPHA",
  );
});
test("survival probabilities preserve extreme tails", () => {
  const value = analyze("distribution", {
    family: "normal",
    operation: "sf",
    x: 10,
  }).estimate.value;
  assert.ok(Math.abs(value / 7.619853024160477e-24 - 1) < 1e-12);
});
test("the public registry matches the ESM surface", () => {
  const registry = read("packages/contracts/methods.json");
  assert.deepEqual(
    Object.keys(registry)
      .filter((k) => registry[k].typescript)
      .sort(),
    [...methods].sort(),
  );
  for (const [family, ops] of Object.entries(
    registry.distribution.typescriptOperations,
  )) {
    for (const operation of ["cdf", "sf", "pdf", "ppf", "logsf", "pmf"]) {
      const r = analyze("distribution", {
        family,
        operation,
        x: 0.5,
        ...(family === "normal" ? {} : { df: 7 }),
      });
      assert.equal(r.status === "ok", ops.includes(operation));
      assert.ok(schema(r));
    }
  }
});

test("decimal constants have zero variance and undefined shape", () => {
  const values = Array(6).fill(0.1);
  const { details } = describe(values);
  assert.equal(details.variance, 0);
  assert.equal(details.skew, null);
  assert.equal(details.excessKurtosis, null);
  assert.equal(
    analyze("ttest.one", { values }).error.code,
    "DEGENERATE_VARIANCE",
  );
});

test("Pearson preserves the limiting tail and handles an overflowing span", () => {
  const result = analyze("pearson", {
    group_a: [-1e308, 0, 1e308],
    group_b: [3, 2, 1],
  });
  assert.equal(result.statistic, -1);
  assert.equal(result.pValue, 0);
  assert.deepEqual(result.warnings, ["P_ZERO_CHECK_PRECISION_OR_BOUNDARY"]);
});
