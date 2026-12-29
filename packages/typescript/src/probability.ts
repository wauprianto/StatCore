// Lanczos log gamma for positive arguments. DLMF §§8.7, 8.9, 8.17
// give the series and continued fractions used below.
const { exp, log, log1p, abs, sqrt, PI } = Math;
export function requireValue(
  ok: unknown,
  code = "INVALID_INPUT_OR_RANGE",
): asserts ok {
  if (!ok) throw new RangeError(code);
}
export function numeric(x: unknown): number {
  requireValue(typeof x === "number" && Number.isFinite(x), "NONFINITE_VALUE");
  return x;
}
function lg(z: number): number {
  const coef = [
    676.5203681218851, -1259.1392167224028, 771.3234287776531,
    -176.6150291621406, 12.507343278686905, -0.13857109526572012,
    9.984369578019572e-6, 1.5056327351493116e-7,
  ];
  if (z < 0.5) return lg(z + 1) - log(z);
  const t = z + 6.5;
  return (
    0.5 * log(2 * PI) +
    (z - 0.5) * log(t) -
    t +
    log(coef.reduce((s, v, i) => s + v / (z + i), 0.9999999999998099))
  );
}
const guard = (v: number) => (abs(v) < 1e-280 ? 1e-280 : v);
function fraction(b: number, term: (i: number) => [number, number]) {
  let c = 1e280,
    d = 1 / guard(b),
    value = d;
  for (let i = 1; i <= 20000; i++) {
    const [a, next] = term(i);
    c = guard(next + a / c);
    d = 1 / guard(next + a * d);
    const factor = c * d;
    value *= factor;
    if (abs(factor - 1) < 2e-15) return value;
  }
  throw new RangeError("INVALID_INPUT_OR_RANGE");
}
function gamma(a: number, x: number, upper: boolean) {
  if (x <= 0) return upper ? 1 : 0;
  if (x === Infinity) return upper ? 0 : 1;
  const weight = exp(a * log(x) - x - lg(a));
  if (x < a + 1) {
    let s = 1 / a,
      t = s;
    for (let i = 1; i < 20000; i++) {
      t *= x / (a + i);
      s += t;
      if (t < s * 1e-15) return upper ? 1 - s * weight : s * weight;
    }
    throw new RangeError("INVALID_INPUT_OR_RANGE");
  }
  const q =
    weight * fraction(x + 1 - a, (i) => [i * (a - i), x + 1 - a + 2 * i]);
  return upper ? q : 1 - q;
}
function beta(a: number, b: number, x: number, flip = false): number {
  if (x <= 0) return flip ? 1 : 0;
  if (x >= 1) return flip ? 0 : 1;
  if (x > (a + 1) / (a + b + 2)) return beta(b, a, 1 - x, !flip);
  const weight =
    exp(lg(a + b) - lg(a) - lg(b) + a * log(x) + b * log1p(-x)) / a;
  const p =
    weight *
    fraction(1, (i) => {
      const m = Math.floor(i / 2);
      const top = i % 2 ? -(a + m) * (a + b + m) : m * (b - m);
      return [(x * top) / ((a + i - 1) * (a + i)), 1];
    });
  return flip ? 1 - p : p;
}
export function sf(x: number, df?: number) {
  if (x === 0) return 0.5;
  const half =
    (df === undefined
      ? gamma(0.5, (x * x) / 2, true)
      : x * x < df
        ? beta(0.5, df / 2, (x * x) / (df + x * x), true)
        : beta(df / 2, 0.5, df / (df + x * x))) / 2;
  return x > 0 ? half : 1 - half;
}
export function critical(p: number, df?: number): number {
  if (p > 0.5) return -critical(1 - p, df);
  if (p === 0.5) return 0;
  let lo = 0,
    hi = 1;
  while (sf(hi, df) > p && hi < 1e150) hi *= 2;
  requireValue(sf(hi, df) <= p);
  for (let i = 0; i < 75; i++) {
    const mid = (lo + hi) / 2;
    if (sf(mid, df) > p) lo = mid;
    else hi = mid;
  }
  return (lo + hi) / 2;
}
export function density(x: number, df?: number) {
  return df === undefined
    ? exp((-x * x) / 2) / sqrt(2 * PI)
    : exp(
        lg((df + 1) / 2) - lg(df / 2) - ((df + 1) / 2) * log1p((x * x) / df),
      ) / sqrt(df * PI);
}
export const chiTail = (x: number, df: number) => gamma(df / 2, x / 2, true);
export function probability(p: Record<string, unknown>) {
  const { family, operation: op, loc = 0, scale = 1, df = null } = p,
    x = numeric(p.x);
  requireValue(
    family === "normal" || family === "t" || family === "chi2",
    "INVALID_PARAMETERS",
  );
  requireValue(p.n == null && p.p == null, "INVALID_PARAMETERS");
  const d = family === "normal" ? undefined : numeric(df);
  requireValue(
    d === undefined
      ? df === null && numeric(scale) > 0
      : d > 0 && d <= 1e6 && loc === 0 && scale === 1,
    "INVALID_PARAMETERS",
  );
  const z = (x - numeric(loc)) / numeric(scale);
  if (op === "ppf") {
    requireValue(x > 0 && x < 1, "INVALID_PROBABILITY");
    requireValue(family !== "chi2", "INVALID_OPERATION");
    return numeric(loc) - numeric(scale) * critical(x, d);
  }
  if (family === "chi2") {
    requireValue(op === "cdf" || op === "sf", "INVALID_OPERATION");
    return gamma(d! / 2, z / 2, op === "sf");
  }
  if (op === "pdf") return density(z, d) / numeric(scale);
  requireValue(op === "cdf" || op === "sf", "INVALID_OPERATION");
  return sf(op === "cdf" ? -z : z, d);
}

// F survival probability and regularized beta CDF for V3 methods.
export const fTail = (x: number, df1: number, df2: number) =>
  beta(df2 / 2, df1 / 2, df2 / (df2 + df1 * x));
export const betaCdf = (x: number, a: number, b: number) => beta(a, b, x);
