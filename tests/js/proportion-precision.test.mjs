import test from "node:test";
import assert from "node:assert/strict";
import { analyze } from "@wauprianto/statcore";

const MAX_COUNT = Number.MAX_SAFE_INTEGER;
const close = (actual, expected, relative = 2e-12, absolute = 0) =>
  assert.ok(
    Math.abs(actual - expected) <=
      Math.max(absolute, relative * Math.abs(expected)),
    `${actual} != ${expected}`,
  );

// Independent Python Fraction oracles; normal survival probabilities from
// SciPy, not the other StatCore runtime.
test("one-proportion z test preserves the exact binary64 null contrast", () => {
  const n = 1850382919965690,
    p0 = 0.9999999999999749,
    z = 1.970707840161567,
    two = 0.048757303255892906,
    greater = 0.024378651627946453,
    less = 0.9756213483720535;
  for (const reverse of [false, true]) {
    for (const alternative of ["two-sided", "greater", "less"]) {
      const r = analyze("ztest.one", {
        n,
        k: reverse ? 33 : n - 33,
        p0: reverse ? 1 - p0 : p0,
        alternative,
      });
      const expectedP =
        alternative === "two-sided"
          ? two
          : alternative === "greater"
            ? reverse
              ? less
              : greater
            : reverse
              ? greater
              : less;
      assert.equal(r.status, "ok");
      close(r.statistic, reverse ? -z : z);
      close(r.pValue, expectedP);
      assert.equal(r.decision, expectedP <= 0.05 ? "reject" : "fail_to_reject");
      assert.deepEqual(r.warnings, []);
    }
  }
});

test("two-proportion contrast and pooled complement retain exact count products", () => {
  for (const [m, z, two, greater, less] of [
    [
      MAX_COUNT,
      1.9639610121239326,
      0.0495346134356266,
      0.0247673067178133,
      0.9752326932821866,
    ],
    [
      Math.floor(MAX_COUNT / 2),
      3.703280399090209,
      0.00021282941901437413,
      0.00010641470950718707,
      0.9998935852904928,
    ],
  ]) {
    for (const [swap, reverse] of [
      [false, false],
      [true, false],
      [false, true],
      [true, true],
    ]) {
      const sign = swap === reverse ? 1 : -1;
      for (const alternative of ["two-sided", "greater", "less"]) {
        const a = reverse ? 6 : MAX_COUNT - 6,
          b = reverse ? 15 : m - 15;
        const r = analyze("ztest.two", {
          k_a: swap ? b : a,
          n_a: swap ? m : MAX_COUNT,
          k_b: swap ? a : b,
          n_b: swap ? MAX_COUNT : m,
          alternative,
        });
        const expectedP =
          alternative === "two-sided"
            ? two
            : alternative === "greater"
              ? sign > 0
                ? greater
                : less
              : sign > 0
                ? less
                : greater;
        assert.equal(r.status, "ok");
        close(r.estimate.value, sign * (15 / m - 6 / MAX_COUNT));
        close(r.statistic, sign * z);
        close(r.pValue, expectedP);
        assert.equal(
          r.decision,
          expectedP <= 0.05 ? "reject" : "fail_to_reject",
        );
        assert.deepEqual(r.warnings, []);
      }
    }
  }
});

test("Wilson intervals remain within probability support and reflect success/failure", () => {
  for (const [n, k, alpha] of [
    [MAX_COUNT, MAX_COUNT - 1, 1e-16],
    [2 ** 52 - 1, 2 ** 52 - 2, 0.0001],
    [100, 99, 0.05],
    [100, 0, 0.05],
    [100, 100, 0.05],
  ]) {
    for (const [method, extra] of [
      ["ci.wilson", {}],
      ["ztest.one", { p0: 0.5 }],
    ]) {
      const r = analyze(method, { k, n, alpha, ...extra }),
        s = analyze(method, { k: n - k, n, alpha, ...extra });
      assert.equal(r.status, "ok");
      assert.equal(s.status, "ok");
      const a = r.confidenceInterval,
        b = s.confidenceInterval;
      assert.ok(0 <= a.low && a.low <= a.high && a.high <= 1);
      assert.ok(0 <= b.low && b.low <= b.high && b.high <= 1);
      close(a.low, 1 - b.high, 0, 2e-16);
      close(a.high, 1 - b.low, 0, 2e-16);
    }
  }
});

test("one-sided Wilson bounds reflect for either sign of the critical value", () => {
  for (const alpha of [0.05, 0.7]) {
    const a = analyze("ztest.one", {
      n: MAX_COUNT,
      k: MAX_COUNT - 1,
      p0: 0.9,
      alpha,
      alternative: "greater",
    });
    const b = analyze("ztest.one", {
      n: MAX_COUNT,
      k: 1,
      p0: 0.1,
      alpha,
      alternative: "less",
    });
    assert.equal(a.status, "ok");
    assert.equal(b.status, "ok");
    assert.equal(a.confidenceInterval.high, 1);
    assert.equal(b.confidenceInterval.low, 0);
    close(a.confidenceInterval.low, 1 - b.confidenceInterval.high, 0, 2e-16);
  }
});

test("smallest positive null has finite nonzero standard error", () => {
  const r = analyze("ztest.one", { k: 0, n: 10, p0: Number.MIN_VALUE });
  assert.equal(r.status, "ok");
  assert.ok(r.statistic < 0);
  assert.equal(r.pValue, 1);
  assert.ok(r.warnings.includes("SMALL_EXPECTED_COUNT"));
});

test("asymptotic Wilcoxon rejects overflowed differences instead of ranking infinities", () => {
  const a = [1.5e308, -1.7e308, 1e308],
    b = [-1e308, 1.7e308, -1e308];
  const r = analyze("rank.wilcoxon", { group_a: a, group_b: b });
  assert.equal(r.status, "invalid");
  assert.equal(r.error.code, "INVALID_INPUT_OR_RANGE");
  const s = analyze("rank.wilcoxon", {
    group_a: a.map((v) => v / 1e308),
    group_b: b.map((v) => v / 1e308),
  });
  assert.equal(s.status, "ok");
  assert.equal(s.statistic, 3);
  assert.equal(s.pValue, 1);
});
