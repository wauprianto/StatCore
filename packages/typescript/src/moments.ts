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

export function centered(a: number[]) {
  // Shift a tight cluster before averaging, including repeated decimals.
  const origin = a.every((x) => Math.abs(x - a[0]) <= Math.abs(a[0]) / 2)
    ? a[0]
    : 0;
  const dev = a.map((x) => x - origin);
  const avg = sum(dev) / a.length;
  for (let i = 0; i < dev.length; i++) dev[i] -= avg;
  return { mean: origin + avg, dev };
}

export function moments(a: number[]) {
  const { mean, dev } = centered(a);
  const ss = sum(dev.map((x) => x * x));
  return { mean, dev, ss, v: ss / (a.length - 1) };
}
