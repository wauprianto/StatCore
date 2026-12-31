import React, { useState } from "react";
import { analyze, type Params, type Result } from "@wauprianto/statcore";
import { fmt } from "./catalog";

const finiteArray = (v: unknown): v is number[] =>
  Array.isArray(v) &&
  v.every((x) => typeof x === "number" && Number.isFinite(x));

function DetailGrid({
  title,
  rows,
  columns,
}: {
  title: string;
  rows: Params[];
  columns: [string, string][];
}) {
  const [limit, setLimit] = useState(20);
  return (
    <div className="plot research-plot">
      <div className="between">
        <strong>{title}</strong>
        <small>{rows.length} rows</small>
      </div>
      <div
        className="research-detail-table"
        tabIndex={0}
        role="region"
        aria-label={title}
      >
        <table>
          <thead>
            <tr>
              {columns.map(([key, label]) => (
                <th key={key} scope="col">
                  {label}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.slice(0, limit).map((row, i) => (
              <tr key={i}>
                {columns.map(([key]) => (
                  <td key={key}>
                    {typeof row[key] === "boolean"
                      ? row[key]
                        ? "Yes"
                        : "No"
                      : fmt(row[key])}
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      {rows.length > 20 && (
        <button
          type="button"
          className="btn"
          onClick={() => setLimit(limit === rows.length ? 20 : rows.length)}
        >
          {limit === rows.length ? "Show fewer rows" : "Show all rows"}
        </button>
      )}
    </div>
  );
}
type Point = { x: number; y: number; flag?: boolean };
function PointPlot({
  points,
  title,
  xLabel,
  yLabel,
}: {
  points: Point[];
  title: string;
  xLabel: string;
  yLabel: string;
}) {
  const stride = Math.max(1, Math.ceil(points.length / 500));
  const visible = points.filter((_, i) => i % stride === 0);
  const [index, setIndex] = useState(0);
  if (!visible.length) return null;
  const selected = visible[Math.min(index, visible.length - 1)];
  // Normalize first, preventing overflow for large finite input values.
  const normal = (key: "x" | "y") => {
    let scale = 1;
    for (const p of points) scale = Math.max(scale, Math.abs(p[key]));
    let low = Infinity,
      high = -Infinity;
    for (const p of points) {
      low = Math.min(low, p[key] / scale);
      high = Math.max(high, p[key] / scale);
    }
    return {
      low: low * scale,
      high: high * scale,
      unit: (v: number) =>
        high === low ? 0.5 : (v / scale - low) / (high - low),
    };
  };
  const xx = normal("x"),
    yy = normal("y");
  const x = (v: number) => 54 + 472 * xx.unit(v),
    y = (v: number) => 166 - 138 * yy.unit(v);
  return (
    <div className="plot research-plot">
      <div className="between">
        <strong>{title}</strong>
        <small>{points.length} observations</small>
      </div>
      <svg
        viewBox="0 0 560 215"
        role="img"
        aria-label={title + "; " + xLabel + " by " + yLabel}
      >
        {[28, 74, 120, 166].map((v) => (
          <line
            key={v}
            x1="54"
            x2="526"
            y1={v}
            y2={v}
            stroke="var(--line)"
            strokeDasharray="4 5"
          />
        ))}
        <text x="50" y="32" textAnchor="end" fill="var(--sub)" fontSize="10">
          {fmt(yy.high)}
        </text>
        <text x="50" y="170" textAnchor="end" fill="var(--sub)" fontSize="10">
          {fmt(yy.low)}
        </text>
        <text x="54" y="183" fill="var(--sub)" fontSize="10">
          {fmt(xx.low)}
        </text>
        <text x="526" y="183" textAnchor="end" fill="var(--sub)" fontSize="10">
          {fmt(xx.high)}
        </text>
        <text
          x="290"
          y="203"
          textAnchor="middle"
          fill="var(--sub)"
          fontSize="12"
        >
          {xLabel} · {yLabel}
        </text>
        {visible.map((pt, i) => (
          <circle
            key={i}
            cx={x(pt.x)}
            cy={y(pt.y)}
            r={pt === selected ? 6 : 3.5}
            stroke={pt === selected ? "var(--text)" : "none"}
            fill={pt.flag ? "var(--amber)" : "var(--curve)"}
            opacity=".85"
            onClick={() => setIndex(i)}
          >
            <title>
              {xLabel} {fmt(pt.x)}; {yLabel} {fmt(pt.y)}
            </title>
          </circle>
        ))}
      </svg>
      <div className="point-control">
        <label>
          Inspect plotted point{" "}
          <input
            type="range"
            aria-valuetext={`Point ${Math.min(index, visible.length - 1) + 1} of ${visible.length}: ${xLabel} ${fmt(selected.x)}, ${yLabel} ${fmt(selected.y)}${selected.flag ? ", flagged" : ""}`}
            min="0"
            max={visible.length - 1}
            value={Math.min(index, visible.length - 1)}
            onChange={(e) => setIndex(Number(e.target.value))}
          />
        </label>
        <small>
          {xLabel}: {fmt(selected.x)} · {yLabel}: {fmt(selected.y)}
          {selected.flag ? " · Flagged" : ""}
        </small>
      </div>
      {stride > 1 && (
        <small>
          Display deterministically thinned to {visible.length} points; analysis
          uses all valid observations.
        </small>
      )}
    </div>
  );
}
const number = (x: unknown): x is number =>
  typeof x === "number" && Number.isFinite(x);
function AdvancedPlot({ r, params }: { r: Result; params: Params }) {
  if (r.method === "diagnostics.outliers") {
    const flags = Array.isArray(r.details.outliers)
      ? (r.details.outliers as Params[])
      : [];
    const lo = r.details.lowerFence,
      hi = r.details.upperFence;
    const values = Array.isArray(params.values) ? params.values : [];
    const points = values.flatMap((v, i) =>
      number(v)
        ? [
            {
              x: i + 1,
              y: v,
              flag: number(lo) && number(hi) && (v < lo || v > hi),
            },
          ]
        : [],
    );
    return (
      <>
        <PointPlot
          title="Observations and IQR flags"
          points={points}
          xLabel="Observation"
          yLabel="Value"
        />
        <DetailGrid
          title="Flagged observations"
          rows={flags}
          columns={[
            ["index", "Index (0-based)"],
            ["value", "Value"],
          ]}
        />
        <small>
          Review reasons for flagged values before considering exclusion.
        </small>
      </>
    );
  }
  if (r.method === "diagnostics.vif" && Array.isArray(r.details.predictors)) {
    const rows = r.details.predictors as Params[];
    return (
      <DetailGrid
        title="Variance inflation by predictor"
        rows={rows}
        columns={[
          ["term", "Predictor"],
          ["vif", "VIF"],
          ["tolerance", "Tolerance"],
        ]}
      />
    );
  }
  if (r.method === "anova.posthoc_welch" && Array.isArray(r.details.pairwise))
    return (
      <DetailGrid
        title="Pairwise Welch comparisons"
        rows={r.details.pairwise as Params[]}
        columns={[
          ["group1", "Group 1"],
          ["group2", "Group 2"],
          ["diff", "Difference"],
          ["t", "t"],
          ["df", "df"],
          ["pValue", "Raw p"],
          ["adjustedPValue", "Adjusted p"],
          ["reject", "Reject H₀"],
        ]}
      />
    );
  if (r.method === "spearman") {
    const a = Array.isArray(params.x)
      ? params.x
      : Array.isArray(params.group_a)
        ? params.group_a
        : [];
    const b = Array.isArray(params.y)
      ? params.y
      : Array.isArray(params.group_b)
        ? params.group_b
        : [];
    const points = a.flatMap((v, i) =>
      number(v) && number(b[i]) ? [{ x: v, y: b[i] }] : [],
    );
    return (
      <PointPlot
        title="Observed pairs (original values)"
        points={points}
        xLabel="X"
        yLabel="Y"
      />
    );
  }
  if (r.method === "diagnostics.levene" || r.method === "effect.hedges_g") {
    const groups =
      r.method === "diagnostics.levene" && Array.isArray(params.groups)
        ? params.groups
        : [params.group_a, params.group_b];
    const points = groups.flatMap((group, i) =>
      Array.isArray(group)
        ? group.filter(number).map((y) => ({ x: i + 1, y }))
        : [],
    );
    return (
      <PointPlot
        points={points}
        title="Observed values by group"
        xLabel="Group"
        yLabel="Value"
      />
    );
  }
  if (r.method === "diagnostics.normality") {
    const v = (Array.isArray(params.values) ? params.values : [])
      .filter(number)
      .sort((a, b) => a - b);
    // At most 500 quantiles, sampled by original rank (including both extremes).
    // This display does not change the full-sample normality test.
    const count = Math.min(v.length, 500);
    const points = Array.from({ length: count }, (_, j) => {
      const i = Math.round((j * (v.length - 1)) / Math.max(1, count - 1));
      const quantile = analyze("distribution", {
        family: "normal",
        operation: "ppf",
        x: (i + 0.5) / v.length,
      }).estimate?.value;
      return number(quantile) ? [{ x: quantile, y: v[i] }] : [];
    }).flat();
    return (
      <>
        <PointPlot
          title="Normal Q–Q plot"
          points={points}
          xLabel="Theoretical normal quantile"
          yLabel="Observed quantile"
        />
        <small>
          Approximately linear alignment supports visual consistency with a
          normal distribution, not proof.
          {count < v.length
            ? ` Display shows ${count} of ${v.length} ordered observations; the test uses all.`
            : ""}
        </small>
      </>
    );
  }
  return null;
}

export function ResearchPlot({ r, params }: { r: Result; params: Params }) {
  if (
    r.method.startsWith("diagnostics.") ||
    r.method === "spearman" ||
    r.method === "anova.posthoc_welch" ||
    r.method === "effect.hedges_g"
  )
    return <AdvancedPlot r={r} params={params} />;
  if (r.method === "regression.probit" || r.method === "regression.poisson") {
    if (
      !finiteArray(r.details.fitted) ||
      !finiteArray(r.details.pearsonResiduals) ||
      !r.details.fitted.length ||
      r.details.fitted.length !== r.details.pearsonResiduals.length
    )
      return null;
    const residuals = r.details.pearsonResiduals;
    return (
      <>
        <PointPlot
          title="Pearson residuals vs fitted"
          points={r.details.fitted.map((x, i) => ({ x, y: residuals[i] }))}
          xLabel={
            r.method === "regression.probit"
              ? "Fitted response probability"
              : "Fitted expected count"
          }
          yLabel="Pearson residual"
        />
        <p className="glm-plot-note">
          Training observations only. Review residual patterns and influential
          observations; this plot does not establish conditional independence,
          model specification or adequate predictive performance.
        </p>
      </>
    );
  }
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
