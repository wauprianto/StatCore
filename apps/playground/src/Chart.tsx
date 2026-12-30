import React from "react";
import { density, type Result } from "@wauprianto/statcore";
import { fmt } from "./catalog";

export function Chart({ r }: { r: Result }) {
  const dist = r.method === "distribution";
  const t =
    r.method.startsWith("ttest") ||
    r.method === "ci.mean" ||
    r.options.family === "t";
  const bell =
    t || r.method.startsWith("ztest") || r.options.family === "normal";
  if (!bell) return null;
  const df = t ? Number(r.df ?? r.options.df) : undefined;
  const marker = dist
    ? Number(r.options.operation === "ppf" ? r.estimate?.value : r.options.x)
    : (r.statistic ?? 0);
  const range = Math.min(10, Math.max(4, Math.ceil(Math.abs(marker) + 0.4)));
  const x = (v: number) => 47 + ((v + range) * 466) / (range * 2);
  const base = 167,
    peak = density(0, df);
  const y = (v: number) => base - (133 * density(v, df)) / peak;
  const pts = Array.from({ length: 321 }, (_, i) => (i * range) / 160 - range);
  const path = pts.map((v, i) => (i ? "L" : "M") + x(v) + "," + y(v)).join(" ");
  const m = x(Math.max(-range, Math.min(range, marker)));
  const alt = dist
    ? r.options.operation === "sf"
      ? "greater"
      : r.options.operation === "pdf"
        ? "none"
        : "less"
    : (r.hypothesis?.alternative ?? "none");
  const cut = x(Math.min(range, Math.abs(marker)));
  const name = t ? "Student’s t-distribution" : "Normal distribution";
  const mark =
    r.method === "ci.mean"
      ? null
      : (dist ? "x" : t ? "t" : "z") + " = " + fmt(marker);
  const label = Math.max(94, Math.min(m, 466));
  return (
    <div className="plot">
      <div className="between">
        <strong>{name}</strong>
        {df !== undefined && <small>df = {fmt(df)}</small>}
      </div>
      <svg
        viewBox="0 0 560 215"
        role="img"
        aria-label={name + " · " + (mark || "Centered at zero") + " · " + alt}
      >
        <defs>
          <linearGradient id="area" x1="0" y1="0" x2="0" y2="1">
            <stop stopColor="#428cff" stopOpacity=".43" />
            <stop offset="1" stopColor="#428cff" stopOpacity=".02" />
          </linearGradient>
          <clipPath id="tail">
            {alt === "two-sided" ? (
              <>
                <rect width={560 - cut} height="168" />
                <rect x={cut} width="560" height="168" />
              </>
            ) : alt === "greater" ? (
              <rect x={m} width="560" height="168" />
            ) : alt === "less" ? (
              <rect width={m} height="168" />
            ) : null}
          </clipPath>
        </defs>
        {[34, 78.33, 122.67, 167].map((n) => (
          <g key={n}>
            <path
              d={"M47 " + n + "H513"}
              stroke="var(--line)"
              strokeDasharray={n === 167 ? "0" : "4 5"}
            />
            <text
              x="41"
              y={n + 4}
              textAnchor="end"
              fill="var(--sub)"
              fontSize="10"
            >
              {((peak * (base - n)) / 133).toPrecision(2)}
            </text>
          </g>
        ))}
        {Array.from({ length: 9 }, (_, i) => (
          <g key={i}>
            <path
              d={"M" + (47 + i * 58.25) + " 30V167"}
              stroke="var(--line)"
              strokeDasharray="3 6"
            />
            <text
              x={47 + i * 58.25}
              y="190"
              textAnchor="middle"
              fill="var(--sub)"
              fontSize="12"
            >
              {((i - 4) * range) / 4}
            </text>
          </g>
        ))}
        <path d={path + "V167H47Z"} fill="url(#area)" />
        <path
          d={path + "V167H47Z"}
          clipPath="url(#tail)"
          fill="var(--tail-fill, #ffad60)"
          opacity=".85"
        />
        <path
          d={path}
          fill="none"
          stroke="var(--curve)"
          strokeWidth="2.7"
          strokeLinecap="round"
        />
        <text
          x="280"
          y="211"
          textAnchor="middle"
          fill="var(--sub)"
          fontSize="11"
        >
          {dist ? "x" : t ? "t" : "z"}
        </text>
        {mark && (
          <>
            <path
              d={"M" + m + " 33V167"}
              stroke="var(--tail, var(--amber))"
              strokeDasharray="4 4"
              strokeWidth="1.5"
            />
            <circle
              cx={m}
              cy={y(marker)}
              r="4.5"
              fill="var(--tail, var(--amber))"
            />
            <text
              x={label}
              y="22"
              textAnchor="middle"
              fontSize="13"
              fontWeight="600"
              fill="var(--tail, var(--amber))"
            >
              {mark}
            </text>
          </>
        )}
      </svg>
      <div className="legend">
        <span>
          <i />
          Density
        </span>
        {mark && alt !== "none" && (
          <span>
            <i />
            {dist ? "Selected area" : "p-value area"}
          </span>
        )}
        {Math.abs(marker) > range && <small>Marker outside range</small>}
      </div>
    </div>
  );
}
