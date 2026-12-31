import React from "react";
import { analyze, type Params, type Result } from "@wauprianto/statcore";
import { fmt } from "./catalog";

type DisplayRun = { result: Result; params: Params };
export type GroupStat = {
  label: string;
  mean: number;
  sd: number | null;
  count: number | undefined;
};

// Scale the display without a fixed floor (which would flatten tiny values)
// or overflow if two finite endpoints are far apart.
function percent(value: number, low: number, high: number): number | null {
  if (![value, low, high].every(Number.isFinite) || low > high) return null;
  if (low === high) return 0;
  const width = high - low;
  const magnitude = Math.max(Math.abs(low), Math.abs(high));
  const fraction = Number.isFinite(width)
    ? (value - low) / width
    : (value / magnitude - low / magnitude) /
      (high / magnitude - low / magnitude);
  return Number.isFinite(fraction)
    ? Math.min(100, Math.max(0, 100 * fraction))
    : null;
}

// Descriptive summaries use the same SDK as the worker. Bound synchronous
// presentation work; the inferential result always comes from the worker.
export function independentGroupStats({
  result,
  params,
}: DisplayRun): GroupStat[] {
  if (!["ttest.welch", "ttest.pooled"].includes(result.method)) return [];
  return (["group_a", "group_b"] as const).flatMap((key, index) => {
    const values = params[key];
    if (!Array.isArray(values) || values.length > 10000) return [];
    const summary = analyze("describe", {
      values,
      nan_policy: params.nan_policy ?? "raise",
    });
    if (
      summary.status !== "ok" ||
      typeof summary.details.mean !== "number" ||
      !Number.isFinite(summary.details.mean)
    )
      return [];
    return [
      {
        label: index === 0 ? "Group A" : "Group B",
        mean: summary.details.mean,
        sd:
          typeof summary.details.sampleSd === "number" &&
          Number.isFinite(summary.details.sampleSd)
            ? summary.details.sampleSd
            : null,
        count: result.sampleSizes[index === 0 ? "A" : "B"]?.included,
      },
    ];
  });
}
export function GroupComparison({ groups }: { groups: GroupStat[] }) {
  if (groups.length !== 2) return null;
  const low = Math.min(0, ...groups.map((g) => g.mean));
  const high = Math.max(0, ...groups.map((g) => g.mean));
  const zero = percent(0, low, high) ?? 0;
  return (
    <section className="glass-summary group-comparison">
      <div className="between">
        <strong>Group comparison</strong>
        <small>Observed means</small>
      </div>
      <div
        className="vertical-bars"
        role="img"
        aria-label={groups
          .map((g) => `${g.label}, mean ${fmt(g.mean)}, n ${g.count}`)
          .join("; ")}
      >
        <div className="bar-axis" aria-hidden="true">
          <span>{fmt(high)}</span>
          <span>{fmt(low)}</span>
        </div>
        <div className="bar-plot" aria-hidden="true">
          <div className="bar-zero-line" style={{ top: 100 - zero + "%" }} />
          {groups.map((g, index) => {
            const value = percent(g.mean, low, high) ?? zero;
            return (
              <div key={g.label} className="bar-observation">
                <div
                  className={"group-fill group-fill-" + index}
                  style={{
                    top: 100 - Math.max(zero, value) + "%",
                    height: Math.abs(value - zero) + "%",
                  }}
                >
                  <span
                    className={"bar-value " + (value < zero ? "below" : "")}
                  >
                    {fmt(g.mean)}
                  </span>
                </div>
              </div>
            );
          })}
        </div>
      </div>
      <div className="bar-labels" aria-hidden="true">
        {groups.map((g) => (
          <span key={g.label}>
            {g.label}
            <br />
            <small>n = {g.count}</small>
          </span>
        ))}
      </div>
      <small>Means only; uncertainty is shown separately.</small>
    </section>
  );
}

export function IntervalCard({ result }: { result: Result }) {
  const ci = result.confidenceInterval;
  if (!ci) return null;
  const estimate =
    result.estimate?.estimand === ci.estimand ? result.estimate.value : null;
  const marker =
    ci.low !== null &&
    ci.high !== null &&
    ci.high > ci.low &&
    estimate !== null &&
    estimate >= ci.low &&
    estimate <= ci.high
      ? percent(estimate, ci.low, ci.high)
      : null;
  return (
    <section className="glass-summary interval ci-card">
      <strong>
        {fmt(ci.level * 100)}%{" "}
        {result.method.startsWith("bayes.")
          ? "credible interval"
          : "confidence interval"}
      </strong>
      <small>{ci.estimand}</small>
      {(result.method === "ci.median_exact" ||
        result.method === "ci.proportion_exact") && <small>{ci.method}</small>}
      {result.method === "ci.median_exact" &&
        typeof result.details.attainedCoverage === "number" && (
          <small>
            Exact binomial coverage ≥{" "}
            {fmt(result.details.attainedCoverage * 100)}% under the stated
            assumptions
            {typeof result.details.lowerOrder === "number" &&
              typeof result.details.upperOrder === "number" && (
                <>
                  {" "}
                  · Order positions {result.details.lowerOrder}–
                  {result.details.upperOrder}
                </>
              )}
          </small>
        )}
      {estimate !== null && (
        <span className="ci-estimate">
          Estimate: <b>{fmt(estimate)}</b>
        </span>
      )}
      <b className="ci-bounds">
        [{ci.low === null ? "−∞" : fmt(ci.low)},{" "}
        {ci.high === null ? "+∞" : fmt(ci.high)}]
      </b>
      {marker !== null && (
        <div
          className="ci-track"
          role="img"
          aria-label={`Interval from ${fmt(ci.low)} to ${fmt(ci.high)}, estimate ${fmt(estimate)}`}
        >
          <i style={{ left: marker + "%" }} />
        </div>
      )}
      {marker !== null && (
        <div className="ci-axis">
          <small>{fmt(ci.low)}</small>
          <small>{fmt(ci.high)}</small>
        </div>
      )}
    </section>
  );
}
