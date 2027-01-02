import test from "node:test";
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { analyze } from "@wauprianto/statcore";

const { cases } = JSON.parse(
  readFileSync(
    new URL("../fixtures/distribution-tails.json", import.meta.url),
    "utf8",
  ),
);
for (const { df, x, cdf, sf } of cases) {
  for (const [operation, expected] of [
    ["cdf", cdf],
    ["sf", sf],
  ]) {
    test(`high-precision chi2 ${operation} df=${df}, x=${x}`, () => {
      const result = analyze("distribution", {
        family: "chi2",
        operation,
        df,
        x,
      });
      assert.equal(result.status, "ok");
      const value = result.estimate.value;
      assert.ok(
        value >= 0 && value <= 1,
        `outside probability range: ${value}`,
      );
      // No absolute tolerance: a bogus zero cannot pass for a tiny true tail.
      assert.ok(
        Math.abs(value / expected - 1) <= 1e-8,
        `${value} != ${expected}`,
      );
    });
  }
}

test("unresolved chi2 subnormal shape and argument fail closed", () => {
  for (const [df, x] of [
    [1e-301, 0.1],
    [1e-30, Number.MIN_VALUE],
  ])
    for (const operation of ["cdf", "sf"]) {
      const result = analyze("distribution", {
        family: "chi2",
        operation,
        df,
        x,
      });
      assert.equal(result.status, "invalid");
      assert.equal(result.error.code, "INVALID_INPUT_OR_RANGE");
    }
});

test("chi2 support boundaries and underflow warning", () => {
  for (const [operation, expected] of [
    ["cdf", 0],
    ["sf", 1],
  ]) {
    for (const x of [-1, 0])
      assert.equal(
        analyze("distribution", { family: "chi2", operation, df: 1e-30, x })
          .estimate.value,
        expected,
      );
  }
  const result = analyze("distribution", {
    family: "chi2",
    operation: "sf",
    df: 2,
    x: 2000,
  });
  assert.equal(result.estimate.value, 0);
  assert.ok(result.warnings.includes("TAIL_ZERO_CHECK_SUPPORT_OR_PRECISION"));
});
