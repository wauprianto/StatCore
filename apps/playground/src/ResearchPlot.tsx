import React from "react";
import type { Result } from "@wauprianto/statcore";
import { fmt } from "./catalog";

const finiteArray = (v: unknown): v is number[] =>
  Array.isArray(v) &&
  v.every((x) => typeof x === "number" && Number.isFinite(x));

export function ResearchPlot({ r }: { r: Result }) {
  if (
    r.method.startsWith("regression.") &&
    finiteArray(r.details.fitted) &&
    finiteArray(r.details.residuals)
  ) {
    const xx = r.details.fitted,
      yy = r.details.residuals;
    if (!xx.length || xx.length !== yy.length) return null;
    const lo = Math.min(...xx),
      hi = Math.max(...xx),
      extent = Math.max(1e-12, ...yy.map(Math.abs));
    const x = (v: number) => 50 + (480 * (v - lo)) / (hi - lo || 1),
      y = (v: number) => 94 - (68 * v) / extent;
    const step = Math.max(1, Math.ceil(xx.length / 1000));
    return (
      <div className="plot research-plot">
        <div className="between">
          <strong>Residuals vs fitted</strong>
          <small>{xx.length} observations</small>
        </div>
        <svg
          viewBox="0 0 560 215"
          role="img"
          aria-label="Scatterplot of model residuals against fitted values"
        >
          {[26, 60, 94, 128, 162].map((v) => (
            <line
              key={v}
              x1="50"
              x2="530"
              y1={v}
              y2={v}
              stroke="var(--line)"
              strokeDasharray={v === 94 ? "0" : "4 5"}
            />
          ))}
          <line
            x1="50"
            y1="94"
            x2="530"
            y2="94"
            stroke="var(--curve)"
            strokeDasharray="6 4"
          />
          {xx.map((v, i) =>
            i % step === 0 ? (
              <circle
                key={i}
                cx={x(v)}
                cy={y(yy[i])}
                r={Math.min(4, Math.max(1.6, 25 / Math.sqrt(xx.length)))}
                fill="var(--curve)"
                opacity=".66"
              />
            ) : null,
          )}
          <text x="44" y="29" textAnchor="end" fill="var(--sub)" fontSize="11">
            {fmt(extent)}
          </text>
          <text x="44" y="98" textAnchor="end" fill="var(--sub)" fontSize="11">
            0
          </text>
          <text x="44" y="166" textAnchor="end" fill="var(--sub)" fontSize="11">
            {fmt(-extent)}
          </text>
          <text x="50" y="181" fill="var(--sub)" fontSize="11">
            {fmt(lo)}
          </text>
          <text
            x="530"
            y="181"
            textAnchor="end"
            fill="var(--sub)"
            fontSize="11"
          >
            {fmt(hi)}
          </text>
          <text
            x="290"
            y="201"
            textAnchor="middle"
            fill="var(--sub)"
            fontSize="12"
          >
            Fitted value
          </text>
        </svg>
        <small>
          Review pattern, spread and outliers; a residual plot alone does not
          establish model assumptions.
          {step > 1 ? " Points deterministically thinned for display." : ""}
        </small>
      </div>
    );
  }
  if (r.method.startsWith("anova.") && Array.isArray(r.details.groups)) {
    const v = (r.details.groups as { mean: number; n: number }[]).map(
      (g) => g.mean,
    );
    if (!v.length || !finiteArray(v)) return null;
    const lo = Math.min(0, ...v),
      hi = Math.max(0, ...v),
      y = (n: number) => 155 - (120 * (n - lo)) / (hi - lo || 1),
      width = 440 / v.length;
    return (
      <div className="plot research-plot">
        <div className="between">
          <strong>Observed group means</strong>
          <small>{v.length} groups</small>
        </div>
        <svg
          viewBox="0 0 560 200"
          role="img"
          aria-label="Bar chart of observed group means"
        >
          <line x1="50" x2="530" y1={y(0)} y2={y(0)} stroke="var(--sub)" />
          {v.map((x, i) => (
            <g key={i}>
              <rect
                x={65 + width * i}
                y={Math.min(y(0), y(x))}
                width={width * 0.66}
                height={Math.abs(y(x) - y(0))}
                fill="var(--curve)"
                opacity=".8"
                rx="4"
              />
              <text
                x={65 + width * i + width * 0.33}
                y={Math.max(14, Math.min(y(0), y(x)) - 5)}
                textAnchor="middle"
                fill="var(--sub)"
                fontSize={v.length > 10 ? 8 : 11}
              >
                {v.length <= 12 ? fmt(x) : ""}
              </text>
              <text
                x={65 + width * i + width * 0.33}
                y="182"
                textAnchor="middle"
                fill="var(--sub)"
                fontSize={v.length > 10 ? 8 : 11}
              >
                {i + 1}
              </text>
            </g>
          ))}
        </svg>
        <small>
          Observed means only; not confidence intervals. Inspect ANOVA method
          assumptions before interpretation.
        </small>
      </div>
    );
  }
  if (
    r.method === "bayes.beta_binomial" &&
    r.confidenceInterval?.low != null &&
    r.confidenceInterval.high != null &&
    r.estimate
  ) {
    const x = (v: number) => 40 + 480 * v;
    return (
      <div className="plot research-plot">
        <div className="between">
          <strong>Posterior credible interval</strong>
          <small>{fmt(r.confidenceInterval.level * 100)}%</small>
        </div>
        <svg
          viewBox="0 0 560 105"
          role="img"
          aria-label="Posterior credible interval from zero to one"
        >
          <line
            x1="40"
            x2="520"
            y1="43"
            y2="43"
            stroke="var(--line)"
            strokeWidth="8"
            strokeLinecap="round"
          />
          <line
            x1={x(r.confidenceInterval.low)}
            x2={x(r.confidenceInterval.high)}
            y1="43"
            y2="43"
            stroke="var(--curve)"
            strokeWidth="11"
            strokeLinecap="round"
          />
          <circle cx={x(r.estimate.value)} cy="43" r="7" fill="var(--amber)" />
          {[0, 0.25, 0.5, 0.75, 1].map((v) => (
            <text
              key={v}
              x={x(v)}
              y="70"
              textAnchor="middle"
              fill="var(--sub)"
              fontSize="12"
            >
              {v}
            </text>
          ))}
          <text
            x="280"
            y="96"
            textAnchor="middle"
            fill="var(--sub)"
            fontSize="12"
          >
            Success probability
          </text>
        </svg>
        <small>
          Dot = posterior mean. Shaded segment = equal-tailed interval
          conditional on the prior and observed data.
        </small>
      </div>
    );
  }
  return null;
}
