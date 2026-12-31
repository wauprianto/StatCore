import test from "node:test";
import assert from "node:assert/strict";
import { analyze } from "@wauprianto/statcore";

const close = (value, ref) =>
  assert.ok(
    Math.abs(value - ref) <= 1e-8 * Math.abs(ref),
    `${value} != ${ref}`,
  );
const a = [6, 4, 4, 2, 0, 2],
  b = [8, 4, 4, 8, 6, 8];

test("translated Welch preserves independently computed estimate, p and decision", () => {
  for (const offset of [0, 1e12, 1e16, -1e16]) {
    const r = analyze("ttest.welch", {
      group_a: a.map((v) => v + offset),
      group_b: b.map((v) => v + offset),
    });
    assert.equal(r.status, "ok");
    close(r.estimate.value, -10 / 3);
    close(r.pValue, 0.017622417457291973);
    assert.equal(r.decision, "reject");
  }
});
test("scaled intervals and tests, no false constant", () => {
  for (const scale of [1e-170, 1e-100, 1, 1e100, 1e170]) {
    const values = [1, 2, 3].map((v) => v * scale);
    const ci = analyze("ci.mean", { values });
    assert.equal(ci.status, "ok");
    close(ci.confidenceInterval.low / scale, -0.484137711719546);
    close(ci.confidenceInterval.high / scale, 4.484137711719546);
    assert.ok(!ci.warnings.includes("CONSTANT_SAMPLE"));
    const r = analyze("ttest.welch", {
      group_a: a.map((v) => v * scale),
      group_b: b.map((v) => v * scale),
    });
    assert.equal(r.status, "ok");
    close(r.pValue, 0.017622417457291973);
  }
});
test("group moments, post-hoc and effect-size preserve contrasts", () => {
  const groups = [
    [0, 2, 4],
    [0, 2, 2],
  ].map((g) => g.map((v) => v + 1e16));
  close(analyze("anova.oneway", { groups }).statistic, 0.25);
  close(analyze("anova.welch", { groups }).statistic, 0.25);
  const p = analyze("anova.posthoc_welch", { groups }).details.pairwise[0];
  close(p.diff, 2 / 3);
  close(p.pValue, 0.6494501780131947);
  close(
    analyze("effect.hedges_g", { group_a: groups[0], group_b: groups[1] })
      .estimate.value,
    0.3265986323710905,
  );
});
test("one sample null contrast, quantiles and explicit range errors", () => {
  close(
    analyze("ttest.one", { values: [0, 2, 2].map((v) => v + 1e16), mu: 1e16 })
      .pValue,
    0.183503419072274,
  );
  const values = [0, 2, 4, 6, 30].map((v) => v + 1e16);
  close(analyze("describe", { values }).details.iqr, 4);
  const o = analyze("diagnostics.outliers", { values });
  close(o.details.iqr, 4);
  assert.deepEqual(
    o.details.outliers.map((v) => v.index),
    [4],
  );
  for (const scale of [1e-170, 1e170])
    assert.equal(
      analyze("describe", { values: [scale, 2 * scale, 3 * scale] }).error.code,
      "INVALID_INPUT_OR_RANGE",
    );
  assert.equal(
    analyze("describe", { values: Array(1000001).fill(1) }).error.code,
    "RESOURCE_LIMIT",
  );
});
