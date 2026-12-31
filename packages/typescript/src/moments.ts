// Neumaier compensation also preserves small terms when large terms cancel.
export function sum(a: number[]) {
  let total = 0,
    correction = 0;
  for (const v of a) {
    const next = total + v;
    correction +=
      Math.abs(total) >= Math.abs(v) ? total - next + v : v - next + total;
    total = next;
  }
  return total + correction;
}

export function nearbyOrigin(a: number[]) {
  return a.every((x) => Math.abs(x - a[0]) <= Math.abs(a[0]) / 2) ? a[0] : 0;
}

export function centerParts(a: number[]) {
  // Shift a tight cluster before averaging, including repeated decimals.
  const origin = nearbyOrigin(a);
  const dev = a.map((x) => x - origin);
  const avg = sum(dev) / a.length;
  for (let i = 0; i < dev.length; i++) dev[i] -= avg;
  return { origin, offset: avg, mean: origin + avg, dev };
}

type SplitMean = { origin: number; offset: number };
export function meanContrast(a: SplitMean, b: SplitMean) {
  const value = sum([a.origin, -b.origin, a.offset, -b.offset]);
  if (!Number.isFinite(value)) throw new RangeError("INVALID_INPUT_OR_RANGE");
  return value;
}

// Shared scaled sum of squares. Never square the original scale before taking SD.
export function scaledSd(dev: number[], df: number) {
  const scale = dev.reduce((m, v) => Math.max(m, Math.abs(v)), 0);
  if (scale === 0) return 0;
  const sd = scale * Math.sqrt(sum(dev.map((v) => (v / scale) ** 2)) / df);
  if (!Number.isFinite(sd) || sd === 0)
    throw new RangeError("INVALID_INPUT_OR_RANGE");
  return sd;
}

export function checkedVariance(sd: number) {
  const variance = sd * sd;
  if (sd !== 0 && (!Number.isFinite(variance) || variance < 2 ** -1022))
    throw new RangeError("INVALID_INPUT_OR_RANGE");
  return variance;
}
