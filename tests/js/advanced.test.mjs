import assert from "node:assert/strict";
import test from "node:test";
import { analyze } from "@wauprianto/statcore";

const near = (a, b, tol = 1e-10) =>
  assert.ok(Math.abs(a - b) <= tol * Math.max(1, Math.abs(b)), `${a} != ${b}`);

test("Spearman tied ranks and asymptotic p-value", () => {
  const r = analyze("spearman", {
    group_a: [1, 1, 3, 4, 5],
    group_b: [2, 3, 1, 5, 4],
  });
  assert.equal(r.status, "ok");
  near(r.statistic, 0.5642880936468347);
  near(r.pValue, 0.3217233358243003);
  assert.equal(r.df, 3);
  assert.ok(
    r.warnings.includes("ASYMPTOTIC_SPEARMAN_P_SMALL_SAMPLE_USE_PERMUTATION"),
  );
  const perfect = analyze("spearman", {
    group_a: [1, null, 3, 4, 5],
    group_b: [8, 7, null, 2, 1],
    nan_policy: "omit",
    alternative: "greater",
  });
  assert.equal(perfect.statistic, -1);
  assert.equal(perfect.pValue, 1);
  assert.equal(perfect.sampleSizes.A.included, 3);
  assert.equal(perfect.details.tStatistic, null);
  assert.equal(
    analyze("spearman", { group_a: [1, 1, 1], group_b: [1, 2, 3] }).error.code,
    "DEGENERATE_VARIANCE",
  );
});

test("Hedges g is descriptive only, signed and bias corrected", () => {
  const r = analyze("effect.hedges_g", {
    group_a: [1, 2, 3],
    group_b: [4, 5, 6],
  });
  assert.equal(r.status, "ok");
  near(r.effectSize.value, -2.4);
  near(r.details.correctionFactor, 0.8);
  assert.equal(r.pValue, null);
  assert.equal(r.decision, "not_applicable");
  assert.equal(
    analyze("effect.hedges_g", { group_a: [1, 1], group_b: [2, 2] }).error.code,
    "DEGENERATE_VARIANCE",
  );
});

test("Pairwise Welch with Holm correction agrees with SciPy reference", () => {
  const r = analyze("anova.posthoc_welch", {
    groups: [
      [1, 2, 3],
      [4, 5, 6],
      [3, 4, 8],
    ],
  });
  assert.equal(r.status, "ok");
  assert.equal(r.pValue, null);
  assert.equal(r.decision, "not_applicable");
  assert.equal(r.details.comparisonCount, 3);
  near(r.details.pairwise[0].t, -3.6742346141747673);
  near(r.details.pairwise[0].df, 4);
  near(r.details.pairwise[0].pValue, 0.021311641128756713);
  near(r.details.pairwise[0].adjustedPValue, 0.06393492338627013);
  near(r.details.pairwise[1].adjustedPValue, 0.3581935847542133);
  assert.equal(r.details.pairwise[2].adjustedPValue, 1);
  assert.equal(r.details.pairwise[0].reject, false);
  assert.equal(
    analyze("anova.posthoc_welch", {
      groups: [
        [1, 1],
        [2, 2],
      ],
    }).error.code,
    "DEGENERATE_VARIANCE",
  );
});
