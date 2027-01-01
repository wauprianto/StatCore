import assert from "node:assert/strict";
import test from "node:test";
import { computeGlm } from "../../packages/typescript/dist/glm.js";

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
const near = (a, b, t = 1e-8) =>
  assert.ok(Math.abs(a - b) <= t * Math.max(1, Math.abs(b)), `${a} != ${b}`);
const run = (method, y, X = x, alpha = 0.05) => {
  const r = { warnings: [] };
  computeGlm(method, { x: X, y, alpha }, r);
  return r;
};
test("probit coefficients, observed information and LR agree with independent SciPy score solution", () => {
  const r = run("regression.probit", [0, 1, 0, 1, 1, 0, 0, 1, 0, 1]);
  near(r.statistic, 0.13386344976162867);
  near(r.pValue, 0.9352590540803617);
  near(r.details.logLikelihood, -6.86454008071864);
  near(r.details.deviance, 13.729080161437277);
  const expected = [
    [-0.21025722905491986, 0.8184796814023237],
    [0.05629081460738782, 0.1549477646709295],
    [-0.09613283391212249, 0.37856569944965773],
  ];
  r.details.coefficients.forEach((c, i) => {
    near(c.estimate, expected[i][0]);
    near(c.se, expected[i][1]);
  });
  near(
    r.details.leverage.reduce((s, v) => s + v, 0),
    3,
  );
  assert.deepEqual(r.warnings, ["LOW_EVENTS_PER_PARAMETER"]);
  assert.equal(r.options.information, "observed");
});
test("Poisson likelihood/deviance distinguish saturated count likelihood and use original units", () => {
  const y = [0, 1, 3, 2, 4, 5, 2, 1, 7, 6],
    r = run("regression.poisson", y);
  near(r.statistic, 11.128509986705419);
  near(r.pValue, 0.0038324346712466963);
  near(r.details.logLikelihood, -16.610291526976624);
  near(r.details.deviance, 6.7900000081457375);
  near(r.details.aic, 39.22058305395325);
  near(r.details.dispersion, 0.8784222511403629);
  const expected = [
    [0.23624770789219254, 0.44281904444689],
    [0.03167096255609858, 0.07995988597378051],
    [0.3219392590114036, 0.19376439672465554],
  ];
  r.details.coefficients.forEach((c, i) => {
    near(c.estimate, expected[i][0]);
    near(c.se, expected[i][1]);
  });
  const scaled = run(
    "regression.poisson",
    y,
    x.map(([a, b]) => [10 + 2 * a, -5 + 3 * b]),
  );
  scaled.details.fitted.forEach((v, i) => near(v, r.details.fitted[i]));
  near(
    scaled.details.coefficients[1].estimate,
    r.details.coefficients[1].estimate / 2,
  );
});
test("GLM guards fail closed for nonexistence, invalid count and binary response", () => {
  const X = Array.from({ length: 8 }, (_, i) => [i]);
  assert.throws(
    () => run("regression.probit", [0, 0, 0, 0, 1, 1, 1, 1], X),
    /DEGENERATE_VARIANCE/,
  );
  assert.throws(
    () => run("regression.probit", [0, 1, 0, 1, 0, 1, 0, 2], X),
    /INVALID_PARAMETERS/,
  );
  assert.throws(
    () => run("regression.poisson", Array(8).fill(0), X),
    /DEGENERATE_VARIANCE/,
  );
  assert.throws(
    () => run("regression.poisson", [0, 1, 0.5, 2, 1, 2, 1, 2], X),
    /INVALID_PARAMETERS/,
  );
  assert.throws(
    () => run("regression.poisson", [0, 1, -1, 2, 1, 2, 1, 2], X),
    /INVALID_PARAMETERS/,
  );
  assert.throws(
    () => run("regression.poisson", [0, 1, 1, 2, 1, 2, 1, 1e10], X),
    /INVALID_PARAMETERS/,
  );
  assert.throws(
    () =>
      run(
        "regression.poisson",
        [0, 0, 0, 0, 1, 3, 2, 4],
        [[0], [0], [0], [0], [1], [1], [1], [1]],
      ),
    /DEGENERATE_VARIANCE/,
  );
  const over = run("regression.poisson", [0, 12, 0, 1, 0, 20, 0, 3, 0, 30]);
  assert.ok(over.warnings.includes("POISSON_OVERDISPERSION"));
});

test("near-separated finite probit stays estimable; quasi-separation and large count stability", () => {
  const x = Array.from({ length: 21 }, (_, i) => [i - 10]);
  const fit = run(
    "regression.probit",
    [...Array(10).fill(0), 1, 0, ...Array(9).fill(1)],
    x,
  );
  near(fit.details.coefficients[1].estimate, 0.7815638386327889);
  // Independent root of the original-unit SciPy score and log_ndtr:
  // deviance residuals in the well-classified tails must remain nonzero
  // and accurate on a relative scale, not merely pass an absolute tolerance.
  for (const [i, expected] of [
    [0, -1.5095717425332857e-8],
    [10, 1.4530055145290581],
    [11, -1.4530055145290575],
    [20, 3.3600934645459555e-7],
  ]) {
    assert.ok(Math.abs(fit.details.devianceResiduals[i] / expected - 1) < 1e-8);
  }
  assert.throws(
    () =>
      run(
        "regression.probit",
        [0, 0, 0, 1, 1, 1, 1, 1],
        [[0], [0], [0], [0], [1], [1], [1], [1]],
      ),
    /DEGENERATE_VARIANCE/,
  );
  const large = run(
    "regression.poisson",
    x.map((_, i) => 900000000 + (i % 3)),
    x,
  );
  assert.ok(large.details.deviance > 0 && large.details.deviance < 1e-6);
});
