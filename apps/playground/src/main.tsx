import React, {
  useState,
  useEffect,
  useLayoutEffect,
  useRef,
  useMemo,
} from "react";
import { createRoot } from "react-dom/client";
import { version as studioVersion } from "../package.json";
import {
  Activity,
  ArrowRight,
  BarChart3,
  Search,
  BookOpen,
  Check,
  ChevronRight,
  Code2,
  Copy,
  Download,
  FileSpreadsheet,
  FlaskConical,
  History,
  Info,
  Menu,
  Moon,
  Play,
  RotateCcw,
  ShieldCheck,
  Sun,
  Upload,
  X,
  ChartSpline,
  Calculator,
  ChevronDown,
  PanelLeft,
  Clock3,
  Table2,
  Database,
  FileText,
  Layers3,
  Target,
} from "lucide-react";
import "@fontsource-variable/inter/index.css";
import type { Method, Params, Result } from "@wauprianto/statcore";
import {
  matches,
  initial,
  catalog,
  groups,
  labels,
  fieldLabel,
  manualInputTooLarge,
  manualInputError,
  sameForm,
  arrayKeys,
  usesNanPolicy,
  usesAlternative,
  usesAlpha,
  usesMatrixX,
  fmt,
  snippets,
  type Form,
} from "./catalog";
import { Chart } from "./Chart";
import { ResearchPlot } from "./ResearchPlot";
import {
  GroupComparison,
  IntervalCard,
  independentGroupStats,
  type GroupStat,
} from "./ScientificResults";
import "./style.css";
import "./research.css";
import "./scientific-glass.css";
import "./scientific-glass-fidelity.css";
import "./accessibility.css";
import { interpretResearch, researchReport } from "./ResearchReport";

type Run = { method: Method; params: Params; form: Form; result: Result };
type Csv = { headers: string[]; rows: string[][] };
const docRoot = "/docs/v1/";
function initialMethod(): Method {
  const id = location.hash.slice(1);
  return Object.hasOwn(catalog, id) ? (id as Method) : "ttest.welch";
}
const tabs = ["Results", "Details", "Code"] as const;
type MobilePane = "input" | "results" | "interpret";
function scrollWorkspaceTop() {
  document.querySelector(".workspace")?.scrollTo({ top: 0 });
  window.scrollTo({ top: 0 });
}
function visibleFocusTarget(target: HTMLElement | null): target is HTMLElement {
  return Boolean(
    target?.isConnected &&
    target !== document.body &&
    target.getClientRects().length &&
    !target.closest("[inert]") &&
    !(target instanceof HTMLButtonElement && target.disabled),
  );
}
function nextFocus(target: HTMLElement | null, fallback?: HTMLElement | null) {
  requestAnimationFrame(() => {
    const next = visibleFocusTarget(target) ? target : fallback;
    if (visibleFocusTarget(next ?? null)) next!.focus({ preventScroll: true });
  });
}
function currentFocus() {
  return document.activeElement instanceof HTMLElement
    ? document.activeElement
    : null;
}
const icons: Record<string, typeof Activity> = {
  "Hypothesis tests": FlaskConical,
  Explore: BarChart3,
  "Sample planning": Calculator,
  "Modeling & groups": ChartSpline,
  "Statistical diagnostics": ShieldCheck,
  "Rank methods": Activity,
  "Research methods": BookOpen,
};
const errorLabels: Form = {
  INVALID_INPUT_OR_RANGE: "Check the input values and supported numeric range.",
  NONFINITE_VALUE:
    "Some values are missing or non-finite. Check your data or select Omit.",
  INSUFFICIENT_SAMPLE: "Add more valid observations.",
  DEGENERATE_VARIANCE: "The sample has no usable variation.",
  LENGTH_MISMATCH: "Paired groups must have equal length.",
  INVALID_COUNTS: "Use integer counts. Successes cannot exceed trials.",
  INVALID_DIRECTION: "Use a nonzero effect consistent with your alternative.",
  INVALID_PROBABILITY: "Enter a probability strictly between 0 and 1.",
  INVALID_PARAMETERS: "Check the method parameters and target power.",
  INVALID_SHAPE: "Check the number of rows and columns.",
  RESOURCE_LIMIT:
    "The input exceeds this method’s supported size. Review the method guide.",
};
function download(
  r: Result,
  type: "json" | "csv" | "md" | "request",
  params: Params,
) {
  const rows = [
    ["field", "value"],
    ...Object.entries(r).map(([k, v]) => [k, JSON.stringify(v)]),
  ];
  const body =
    type === "request"
      ? JSON.stringify({ method: r.method, params }, null, 2)
      : type === "md"
        ? researchReport(r, params)
        : type === "json"
          ? JSON.stringify(r, null, 2)
          : rows
              .map((row) =>
                row
                  .map(
                    (s) =>
                      '"' +
                      (/^[=+@\-\t\r]/.test(s) && !Number.isFinite(Number(s))
                        ? "'"
                        : "") +
                      s.replaceAll('"', '""') +
                      '"',
                  )
                  .join(","),
              )
              .join("\r\n");
  const url = URL.createObjectURL(
    new Blob([body], {
      type:
        type === "csv"
          ? "text/csv"
          : type === "md"
            ? "text/markdown"
            : "application/json",
    }),
  );
  const a = document.createElement("a");
  a.href = url;
  a.download =
    "statcore-" + r.method + "." + (type === "request" ? "request.json" : type);
  a.click();
  setTimeout(() => URL.revokeObjectURL(url), 1000);
}
function Results({
  run,
  onReport,
  groupStats,
}: {
  run: Run;
  onReport: (target: HTMLButtonElement) => void;
  groupStats: GroupStat[];
}) {
  const { result: r, method: m, params } = run;
  const [tab, setTab] = useState<(typeof tabs)[number]>("Results"),
    [lang, setLang] = useState<"Python" | "TypeScript">("Python"),
    [copy, setCopy] = useState("");
  const code = snippets(m, params)[lang];
  const ci = r.confidenceInterval;
  const interpretation = interpretResearch(r);
  const [interpretationLang, setInterpretationLang] = useState<"en" | "id">(
    "en",
  );
  const statisticName =
    m === "spearman"
      ? "Spearman ρ"
      : m === "diagnostics.normality"
        ? "Normality statistic"
        : m === "diagnostics.levene"
          ? "Levene statistic"
          : m === "pearson"
            ? "Pearson r"
            : m === "chisquare" || m === "rank.kruskal"
              ? "χ² statistic"
              : m.startsWith("ztest")
                ? "z-statistic"
                : m.startsWith("anova") || m.startsWith("regression.linear")
                  ? "F statistic"
                  : m.startsWith("regression.")
                    ? "Likelihood-ratio χ²"
                    : m.startsWith("rank.mannwhitney")
                      ? "U statistic"
                      : m.startsWith("rank.wilcoxon")
                        ? "W+ statistic"
                        : m === "permutation.mean"
                          ? "Mean difference"
                          : "t-statistic";
  const observedN = Object.values(r.sampleSizes).reduce(
    (n, x) => n + x.included,
    0,
  );
  const pairedCorrelation = m === "pearson" || m === "spearman";
  const metrics =
    r.hypothesis && r.pValue !== null
      ? [
          [statisticName, r.statistic],
          ["p-value", r.pValue],
          r.df !== null
            ? ["Degrees of freedom", r.df]
            : m.startsWith("rank.wilcoxon")
              ? ["Nonzero pairs", r.sampleSizes.A?.included ?? observedN]
              : pairedCorrelation
                ? ["Pairs", r.sampleSizes.A?.included ?? observedN]
                : ["Observations", observedN],
        ]
      : m === "effect.hedges_g"
        ? [
            ["Hedges’ g", r.estimate?.value],
            ["Mean difference", r.details.meanDifference],
            ["Pooled SD", r.details.pooledSD],
          ]
        : m === "anova.posthoc_welch"
          ? [
              ["Comparisons", r.details.comparisonCount],
              ["α", r.alpha],
            ]
          : m === "diagnostics.outliers"
            ? [
                ["Flagged", r.details.count],
                ["IQR", r.details.iqr],
                ["Observations", observedN],
              ]
            : m === "diagnostics.vif"
              ? [
                  ["Max VIF", r.details.maxVif],
                  [
                    "Predictors",
                    Array.isArray(r.details.predictors)
                      ? r.details.predictors.length
                      : null,
                  ],
                  ["Observations", observedN],
                ]
              : m === "describe"
                ? [
                    ["Mean", r.details.mean],
                    ["Median", r.details.median],
                    ["Sample SD", r.details.sampleSd],
                  ]
                : ci
                  ? [
                      ["Estimate", r.estimate?.value],
                      ["Lower", ci.low],
                      ["Upper", ci.high],
                    ]
                  : m === "distribution"
                    ? [
                        [
                          String(params.operation).toUpperCase(),
                          r.estimate?.value,
                        ],
                        ["Input", params.x],
                      ]
                    : m === "adjust.pvalues"
                      ? [
                          ["Rejected", r.details.rejectedCount],
                          [
                            "Total tests",
                            Array.isArray(r.details.adjustedPValues)
                              ? r.details.adjustedPValues.length
                              : null,
                          ],
                          ["α", r.alpha],
                        ]
                      : [
                          ["Per group", r.estimate?.value],
                          ["Total required", r.details.total],
                        ];
  const newGlm = m === "regression.probit" || m === "regression.poisson";
  const exactRank =
    m === "rank.mannwhitney_exact" || m === "rank.wilcoxon_exact";
  const table = (data: Params) => (
    <dl>
      {Object.entries(data).map(([k, v]) => (
        <div key={k}>
          <dt>{k.replace(/([a-z])([A-Z])/g, "$1 $2")}</dt>
          <dd>
            {typeof v === "object" && v !== null ? JSON.stringify(v) : fmt(v)}
          </dd>
        </div>
      ))}
    </dl>
  );
  return (
    <div className="result-layout">
      <section className="panel results" aria-label="Analysis results">
        <div className="tabs" role="group" aria-label="Result views">
          {tabs.map((t, i) => {
            const Icon = [Activity, Table2, Code2][i];
            return (
              <button
                key={t}
                aria-pressed={tab === t}
                aria-controls="result-view"
                onClick={() => setTab(t)}
              >
                <Icon size={16} />
                {t}
              </button>
            );
          })}
        </div>
        <div className="content" id="result-view">
          {tab === "Results" ? (
            <>
              <div className="metrics">
                {metrics.map(([label, val]) => (
                  <div
                    key={String(label)}
                    className={label === "p-value" ? "metric-primary" : ""}
                  >
                    <small>{String(label)}</small>
                    <b>
                      {label === "t-statistic"
                        ? "t = "
                        : label === "Degrees of freedom"
                          ? "df = "
                          : ""}
                      {pairedCorrelation &&
                      label === statisticName &&
                      typeof val === "number" &&
                      Math.abs(Number(fmt(val))) === 1 &&
                      (Math.abs(val) < 1 ||
                        (r.hypothesis?.alternative === "two-sided" &&
                          (r.pValue ?? 0) > 0))
                        ? `≈ ${fmt(val)}`
                        : fmt(val)}
                    </b>
                    {label === "p-value" &&
                      r.alpha !== null &&
                      r.decision !== "not_applicable" && (
                        <span className="metric-decision">
                          {r.decision === "reject"
                            ? "Reject H₀"
                            : "Fail to reject H₀"}{" "}
                          · α {fmt(r.alpha)}
                        </span>
                      )}
                  </div>
                ))}
              </div>
              <Chart r={r} />
              <ResearchPlot r={r} params={params} />
              {exactRank && (
                <section
                  className="glass-summary exact-context"
                  aria-label="Exact null distribution"
                >
                  <strong>Exact null distribution</strong>
                  {table({
                    "Allocations counted": r.details.permutations,
                    "Tied observations": r.details.tiedObservations,
                    ...(m === "rank.wilcoxon_exact"
                      ? { "Zero differences omitted": r.details.zerosOmitted }
                      : {}),
                  })}
                  <small>
                    Inclusive tail probabilities; two-sided p is twice the
                    smaller tail, capped at one. No normal approximation.
                  </small>
                </section>
              )}
              {newGlm && (
                <section
                  className="glass-summary glm-context"
                  aria-label="Generalized linear model diagnostics"
                >
                  <strong>Model fit · in-sample diagnostics</strong>
                  {table({
                    "McFadden R² (pseudo)": r.estimate?.value,
                    "Residual degrees of freedom": r.details.residualDf,
                    Deviance: r.details.deviance,
                    AIC: r.details.aic,
                    BIC: r.details.bic,
                    ...(m === "regression.poisson"
                      ? {
                          "Pearson chi-square": r.details.pearsonChiSquared,
                          "Pearson dispersion": r.details.dispersion,
                        }
                      : { "Brier score": r.details.brierScore }),
                  })}
                  <small>
                    {m === "regression.poisson"
                      ? "Coefficients use log mean count units. Dispersion is a model diagnostic, not a guarantee of adequate fit. Equal exposure assumed; no offset or robust covariance."
                      : "Coefficients are on a latent normal scale, not odds ratios or probability changes. The Brier score uses training observations, not independent validation."}
                  </small>
                </section>
              )}
              <div className="supporting-results">
                <GroupComparison groups={groupStats} />
                {ci && <IntervalCard result={r} />}
              </div>
              {m.startsWith("regression.") &&
                Array.isArray(r.details.coefficients) && (
                  <div
                    className="preview advanced-coefficients"
                    tabIndex={0}
                    role="region"
                    aria-label="Model coefficients"
                  >
                    <h3>Model coefficients</h3>
                    <table>
                      <thead>
                        <tr>
                          <th scope="col">Term</th>
                          <th scope="col">Estimate</th>
                          <th scope="col">SE</th>
                          <th scope="col">p-value</th>
                          <th scope="col">CI lower</th>
                          <th scope="col">CI upper</th>
                        </tr>
                      </thead>
                      <tbody>
                        {(r.details.coefficients as Params[]).map((c, i) => (
                          <tr key={i}>
                            <td>{String(c.term)}</td>
                            <td>{fmt(c.estimate)}</td>
                            <td>{fmt(c.se)}</td>
                            <td>{fmt(c.pValue)}</td>
                            <td>{fmt(c.ciLow)}</td>
                            <td>{fmt(c.ciHigh)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              {m === "adjust.pvalues" &&
                Array.isArray(r.details.adjustedPValues) && (
                  <div
                    className="preview"
                    tabIndex={0}
                    role="region"
                    aria-label="Adjusted p-values"
                  >
                    <h3>Adjusted p-values</h3>
                    <table>
                      <thead>
                        <tr>
                          <th scope="col">Test</th>
                          <th scope="col">Raw p</th>
                          <th scope="col">Adjusted p</th>
                          <th scope="col">Decision</th>
                        </tr>
                      </thead>
                      <tbody>
                        {(r.details.adjustedPValues as number[]).map((v, i) => (
                          <tr key={i}>
                            <td>{i + 1}</td>
                            <td>{fmt((params.values as number[])[i])}</td>
                            <td>{fmt(v)}</td>
                            <td>
                              {v <= Number(r.alpha)
                                ? "Reject H₀"
                                : "Fail to reject"}
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                )}
              {r.effectSize && (
                <div className="between interval">
                  <span>{r.effectSize.name}</span>
                  <b>{fmt(r.effectSize.value)}</b>
                </div>
              )}
              {m === "describe" && table(r.details)}
            </>
          ) : tab === "Details" ? (
            <>
              {r.hypothesis && (
                <>
                  <h3>Hypotheses</h3>
                  {table(r.hypothesis)}
                </>
              )}
              <h3>Assumptions</h3>
              {Object.keys(r.assumptions).length ? (
                table(r.assumptions)
              ) : (
                <p>See method definition.</p>
              )}
              <p>
                Unknown assumptions need to be checked against your study
                design.
              </p>
              {Object.keys(r.sampleSizes).length > 0 && (
                <>
                  <h3>Sample sizes</h3>
                  {table(r.sampleSizes)}
                </>
              )}
              {r.estimate && table(r.estimate)}
              {r.effectSize && table(r.effectSize)}
              {table(r.options)}
              {table(r.details)}
              <a href={docRoot + "#" + m} target="_blank" rel="noreferrer">
                Method guide ↗
              </a>
            </>
          ) : (
            <>
              <div className="between">
                <select
                  aria-label="Language"
                  value={lang}
                  onChange={(e) => {
                    setLang(e.target.value as typeof lang);
                    setCopy("");
                  }}
                >
                  <option>Python</option>
                  <option>TypeScript</option>
                </select>
                <button
                  className="btn"
                  onClick={async () => {
                    try {
                      await navigator.clipboard.writeText(code);
                      setCopy("Copied");
                    } catch {
                      setCopy("Select text below");
                    }
                  }}
                >
                  <Copy size={15} />
                  {copy || "Copy code"}
                </button>
              </div>
              <pre>{code}</pre>
              <p>
                This snippet includes the current inputs. Check for sensitive
                data before sharing.
              </p>
              <a href={docRoot + "#install"} target="_blank" rel="noreferrer">
                Local installation guide ↗
              </a>
            </>
          )}
        </div>
      </section>
      <section
        className="panel interpretation-rail"
        aria-label="Research interpretation"
      >
        <div className="rail-head">
          <Target size={18} />
          <h2>Research interpretation</h2>
        </div>
        <div className="insight">
          <div>
            <Target size={17} />
            <strong>Interpretation</strong>
          </div>
          <div
            className="research-language"
            role="group"
            aria-label="Interpretation language"
          >
            <button
              type="button"
              aria-pressed={interpretationLang === "en"}
              onClick={() => setInterpretationLang("en")}
            >
              English
            </button>
            <button
              type="button"
              aria-pressed={interpretationLang === "id"}
              onClick={() => setInterpretationLang("id")}
            >
              Indonesia
            </button>
          </div>
          <p lang={interpretationLang}>{interpretation[interpretationLang]}</p>
          {r.warnings.map((w) => (
            <small key={w}>{w.replaceAll("_", " ")}</small>
          ))}
        </div>
        <div className="rail-section">
          <h3>
            <ShieldCheck size={17} /> Assumptions
          </h3>
          {Object.keys(r.assumptions).length ? (
            <ul className="assumption-list">
              {Object.entries(r.assumptions).map(([key, value]) => (
                <li key={key}>
                  <Info size={15} />
                  <div>
                    <strong>{key.replace(/([a-z])([A-Z])/g, "$1 $2")}</strong>
                    <span>
                      {value === "unknown"
                        ? "Review study design"
                        : value.replaceAll("_", " ")}
                    </span>
                  </div>
                </li>
              ))}
            </ul>
          ) : (
            <p>Review the method guide for the study design and assumptions.</p>
          )}
          <p className="assumption-note">
            Assumptions are not automatically established by the analysis.
          </p>
        </div>
        <div className="rail-section">
          <h3>
            <Layers3 size={17} /> Provenance
          </h3>
          <dl className="provenance-list">
            <div>
              <dt>Method</dt>
              <dd>{r.method}</dd>
            </div>
            <div>
              <dt>SDK</dt>
              <dd>v{r.provenance.sdk}</dd>
            </div>
            <div>
              <dt>Runtime</dt>
              <dd>{r.provenance.runtime}</dd>
            </div>
            <div>
              <dt>Processing</dt>
              <dd>Local device</dd>
            </div>
          </dl>
          <button
            type="button"
            className="btn rail-export"
            onClick={(e) => onReport(e.currentTarget)}
          >
            <FileText size={17} /> Export research report{" "}
            <ChevronRight size={15} />
          </button>
        </div>
      </section>
    </div>
  );
}
function App() {
  const [method, setMethod] = useState<Method>(initialMethod),
    [form, setForm] = useState(initial(method)),
    [run, setRun] = useState<Run | null>(null),
    [history, setHistory] = useState<Run[]>([]);
  const [light, setLight] = useState(true),
    [nav, setNav] = useState(false),
    [hidden, setHidden] = useState(false),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [dialog, setDialog] = useState(""),
    [csv, setCsv] = useState<Csv | null>(null),
    [paste, setPaste] = useState(""),
    [map, setMap] = useState<number[]>([0, 1]);
  const [query, setQuery] = useState("");
  const [openGroups, setOpenGroups] = useState<string[]>(() => [
    groups.find(([, keys]) => keys.includes(method))?.[0] ?? "Hypothesis tests",
  ]);
  const [mobilePane, setMobilePane] = useState<MobilePane>("results");
  const search = useRef<HTMLInputElement>(null);
  const navPanel = useRef<HTMLElement>(null);
  const navReturn = useRef<HTMLElement | null>(null);
  const modalReturn = useRef<HTMLElement | null>(null);
  const runButton = useRef<HTMLButtonElement>(null);
  const heading = useRef<HTMLHeadingElement>(null);
  function openNav(target: HTMLElement | null, focusSearch = false) {
    navReturn.current = target;
    setNav(true);
    requestAnimationFrame(() => {
      const el = focusSearch
        ? search.current
        : navPanel.current?.querySelector<HTMLButtonElement>(".brand .mobile");
      el?.focus({ preventScroll: true });
    });
  }
  function closeNav(restore = true) {
    const previous = navReturn.current;
    setNav(false);
    if (restore)
      nextFocus(
        previous,
        document.querySelector<HTMLButtonElement>("header .mobile"),
      );
    navReturn.current = null;
  }
  const filtered = groups
    .map(([label, keys]): [string, Method[]] => [
      label,
      keys.filter((k) => matches(k, query, label)),
    ])
    .filter(([, keys]) => keys.length > 0);
  useEffect(() => {
    function shortcut(e: KeyboardEvent) {
      if (
        e.key !== "/" ||
        e.ctrlKey ||
        e.metaKey ||
        e.altKey ||
        document.querySelector("dialog[open]") ||
        (e.target instanceof HTMLElement &&
          e.target.closest("input, textarea, select, [contenteditable]"))
      )
        return;
      e.preventDefault();
      setHidden(false);
      if (window.innerWidth <= 1120) {
        // If already in the drawer, keep its original return target.
        if (!navPanel.current?.contains(document.activeElement))
          openNav(currentFocus(), true);
        else search.current?.focus({ preventScroll: true });
      } else requestAnimationFrame(() => search.current?.focus());
    }
    window.addEventListener("keydown", shortcut);
    return () => window.removeEventListener("keydown", shortcut);
  }, []);
  const task = useRef<Worker | null>(null),
    timer = useRef<number>(0),
    modal = useRef<HTMLDialogElement>(null),
    output = useRef<HTMLDivElement>(null);
  // Worker messages batch state updates in React. Transfer keyboard focus
  // after the corresponding DOM commit, when the new mobile pane is visible.
  const [manualFocus, setManualFocus] = useState<{
    target: "output" | "run";
  } | null>(null);
  useLayoutEffect(() => {
    if (manualFocus?.target === "output") {
      if (window.innerWidth < 860) scrollWorkspaceTop();
      output.current?.focus({ preventScroll: true });
    } else if (manualFocus?.target === "run") {
      runButton.current?.focus();
    }
  }, [manualFocus]);
  const [title, desc, defaults] = catalog[method];
  const regressionMode = method.startsWith("regression.");
  const matrixMode = usesMatrixX(method);
  const columns = Object.keys(defaults).filter(
    (k) => arrayKeys.includes(k) && !(matrixMode && k === "x"),
  );
  const [predictorColumns, setPredictorColumns] = useState<number[]>([]);

  const dirty = !run || run.method !== method || !sameForm(form, run.form);
  const groupStats = useMemo(
    () => (!dirty && run ? independentGroupStats(run) : []),
    [run, dirty],
  );
  function stop() {
    task.current?.terminate();
    task.current = null;
    clearTimeout(timer.current);
    setBusy(false);
  }
  function work<T>(
    payload: object,
    success: (data: T) => void,
    onError?: () => void,
  ) {
    stop();
    setError("");
    setBusy(true);
    const worker = (task.current = new Worker(
      new URL("./worker.ts", import.meta.url),
      { type: "module" },
    ));
    worker.onmessage = ({ data }) => {
      if (task.current !== worker) return;
      stop();
      if (data.message) {
        setError(data.message);
        onError?.();
      } else success(data);
    };
    worker.onerror = () => {
      if (task.current !== worker) return;
      stop();
      setError("Calculation failed. Reload and try again.");
      onError?.();
    };
    timer.current = window.setTimeout(() => {
      stop();
      setError("Time limit reached. Try fewer rows.");
      onError?.();
    }, 10000);
    worker.postMessage(payload);
  }
  function calculate(m: Method, f: Form, scroll = false) {
    try {
      stop();
      if (manualInputTooLarge(f)) throw Error(manualInputError);
      // Parse and calculate within the same cancellable worker budget.
      work<{ result: Result; params: Params }>(
        { method: m, form: f },
        ({ result, params }) => {
          if (result.error) {
            setError(errorLabels[result.error.code] || result.error.message);
            if (scroll) setManualFocus({ target: "run" });
            return;
          }
          const data = { method: m, params, result, form: f };
          setRun(data);
          setHistory((prev) =>
            [
              data,
              ...prev.filter((h) => h.method !== m || !sameForm(h.form, f)),
            ].slice(0, 5),
          );
          if (scroll) {
            if (window.innerWidth < 860) setMobilePane("results");
            setManualFocus({ target: "output" });
          }
        },
        () => {
          if (scroll) setManualFocus({ target: "run" });
        },
      );
    } catch (e) {
      setError((e as Error).message);
      if (scroll) setManualFocus({ target: "run" });
    }
  }
  useEffect(() => {
    calculate(method, form);
    const wide = window.matchMedia("(min-width: 1121px)");
    const reset = () => {
      if (wide.matches && navPanel.current?.contains(document.activeElement))
        nextFocus(heading.current);
      closeNav(false);
    };
    wide.addEventListener("change", reset);
    return () => {
      stop();
      wide.removeEventListener("change", reset);
    };
  }, []);
  useEffect(() => {
    if (dialog && !modal.current?.open) modal.current?.showModal();
    else if (!dialog && modal.current?.open) modal.current.close();
  }, [dialog]);
  function closeDialog(restore = true) {
    const previous = modalReturn.current;
    modalReturn.current = null;
    setDialog("");
    setError("");
    setCsv(null);
    setPaste("");
    setMap([0, 1]);
    setPredictorColumns([]);
    if (restore) nextFocus(previous, heading.current);
  }
  function open(name: string, trigger: HTMLElement | null = currentFocus()) {
    if (!name) {
      closeDialog();
      return;
    }
    // A dialog launched from the narrow drawer returns to its opener, not
    // the drawer's now-hidden footer button.
    modalReturn.current = nav ? navReturn.current : trigger;
    setError("");
    setDialog(name);
    closeNav(false);
    setCsv(null);
    setPaste("");
    setMap([0, 1]);
    setPredictorColumns([]);
  }
  function choose(m: Method, f = initial(m)) {
    stop();
    setMethod(m);
    const groupName = groups.find(([, keys]) => keys.includes(m))?.[0];
    if (groupName)
      setOpenGroups((previous) =>
        previous.includes(groupName) ? previous : [...previous, groupName],
      );
    setMobilePane("input");
    setQuery("");
    if (location.hash && location.hash !== "#" + m)
      window.history.replaceState(null, "", location.pathname);
    setForm(f);
    closeNav(false);
    closeDialog(false);
    nextFocus(heading.current);
    setError("");
    calculate(m, f);
    scrollWorkspaceTop();
  }
  function set(k: string, v: string) {
    if (manualInputTooLarge(form, k, v.length)) {
      setError(manualInputError + " New input was not applied.");
      return;
    }
    setError("");
    setMobilePane("input");
    setForm((old) => ({
      ...old,
      [k]: v,
      ...(k === "family" ? { operation: "cdf" } : {}),
    }));
  }
  function select(k: string, items: string[], names?: string[]) {
    return (
      <select
        aria-label={labels[k] || k}
        value={form[k]}
        onChange={(e) => set(k, e.target.value)}
      >
        {items.map((v, i) => (
          <option key={v} value={v}>
            {names?.[i] || v}
          </option>
        ))}
      </select>
    );
  }
  function parse(csv: string) {
    if (csv.length > 5000000) {
      setError("CSV exceeds 5 MB.");
      return;
    }
    work<{ csv: Csv }>({ csv }, (d) => {
      setCsv(d.csv);
      setMap([0, d.csv.headers.length > 1 ? 1 : 0]);
      setPredictorColumns(
        regressionMode
          ? d.csv.headers.length > 1
            ? [1]
            : []
          : d.csv.headers.map((_, i) => i),
      );
    });
  }
  function apply() {
    if (!csv) return;
    try {
      const f = { ...form };
      if (matrixMode) {
        const predictors = predictorColumns
          .filter((i) => !regressionMode || i !== map[0])
          .sort((a, b) => a - b);
        if (!predictors.length || (!regressionMode && predictors.length < 2))
          throw Error(
            regressionMode
              ? "Choose at least one predictor column distinct from the outcome."
              : "Choose at least two predictor columns.",
          );
        const read = (row: string[], index: number) => {
          const v = row[index]?.trim();
          if (!v || !Number.isFinite(Number(v)))
            throw Error("Predictor matrices require numeric, complete rows.");
          return v;
        };
        if (regressionMode)
          f.y = csv.rows.map((row) => read(row, map[0])).join(", ");
        f.x = csv.rows
          .map((row) => predictors.map((i) => read(row, i)).join(", "))
          .join("\n");
      } else
        for (const [i, k] of columns.entries()) {
          f[k] = csv.rows
            .map((row) => {
              const s = row[map[i]].trim();
              if (!s || /^(na|nan|null)$/i.test(s)) return "NA";
              if (
                !/^[+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?$/.test(s) ||
                !Number.isFinite(+s)
              )
                throw Error("Select numeric columns only.");
              return s;
            })
            .join(", ");
        }
      if (manualInputTooLarge(f)) throw Error(manualInputError);
      setForm(f);
      setMobilePane("input");
      closeDialog();
    } catch (e) {
      setError((e as Error).message);
    }
  }
  const group = groups.find((g) => g[1].includes(method))![0];
  return (
    <div
      className={
        "shell" +
        (light ? " light" : "") +
        (nav ? " show" : "") +
        (hidden ? " collapsed" : "")
      }
      onKeyDown={(e) => {
        if (e.key === "Escape" && nav) {
          e.preventDefault();
          closeNav();
        }
        // The narrow drawer is the only interactive surface while open.
        if (nav && e.key === "Tab" && navPanel.current) {
          const controls = Array.from(
            navPanel.current.querySelectorAll<HTMLElement>(
              "button:not(:disabled), a[href], input:not(:disabled)",
            ),
          ).filter(visibleFocusTarget);
          const first = controls[0],
            last = controls.at(-1);
          if (!first || !last) return;
          if (
            !navPanel.current.contains(document.activeElement) ||
            (e.shiftKey
              ? document.activeElement === first
              : document.activeElement === last)
          ) {
            e.preventDefault();
            (e.shiftKey ? last : first).focus();
          }
        }
      }}
    >
      {!nav && (
        <a
          className="skip-link"
          href="#workspace-heading"
          onClick={(e) => {
            e.preventDefault();
            heading.current?.focus();
          }}
        >
          Skip to analysis workspace
        </a>
      )}
      {nav && (
        <div className="shade" aria-hidden="true" onClick={() => closeNav()} />
      )}
      <aside
        id="method-menu"
        ref={navPanel}
        aria-label="Method menu"
        role={nav ? "dialog" : undefined}
        aria-modal={nav || undefined}
      >
        <div className="brand">
          <img src="/scientific-mark.svg" width="33" alt="" />
          <div className="brand-name">
            StatCore <span>Studio</span>
            <small>SCIENTIFIC GLASS 2.0</small>
          </div>
          <button
            className="mobile"
            aria-label="Close menu"
            onClick={() => closeNav()}
          >
            <X />
          </button>
        </div>
        <div className="methodSearch">
          <Search size={16} />
          <input
            type="search"
            aria-label="Search methods"
            placeholder="Search methods"
            ref={search}
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && filtered.length)
                choose(filtered[0][1][0]);
              if (e.key === "Escape" && query) {
                e.preventDefault();
                e.stopPropagation();
                setQuery("");
              }
            }}
          />
          {!query && <kbd>/</kbd>}
        </div>
        <nav aria-label="Statistical methods">
          {!filtered.length && (
            <p role="status" className="noMatch">
              No matching methods. Try a name such as “Welch”.
            </p>
          )}
          {filtered.map(([name, keys], index) => {
            const Icon = icons[name] ?? Activity;
            const expanded = Boolean(query.trim()) || openGroups.includes(name);
            return (
              <div className="method-group" data-method-group key={name}>
                <h4>
                  <button
                    type="button"
                    className="group-toggle"
                    aria-expanded={expanded}
                    aria-controls={"method-group-" + index}
                    onClick={() =>
                      setOpenGroups((old) =>
                        old.includes(name)
                          ? old.filter((g) => g !== name)
                          : [...old, name],
                      )
                    }
                  >
                    <Icon size={18} />
                    <span>{name}</span>
                    <ChevronDown size={15} className="group-chevron" />
                  </button>
                </h4>
                <div
                  id={"method-group-" + index}
                  className="group-options"
                  hidden={!expanded}
                >
                  {keys.map((k) => (
                    <button
                      key={k}
                      data-method={k}
                      aria-current={method === k ? "page" : undefined}
                      onClick={() => choose(k)}
                    >
                      <span>{catalog[k][0]}</span>
                      {method === k && <ChevronRight size={15} />}
                    </button>
                  ))}
                </div>
              </div>
            );
          })}
        </nav>
        <footer>
          <a href={docRoot} target="_blank" rel="noreferrer">
            <BookOpen />
            Documentation
          </a>
          <button onClick={(e) => open("Recent analyses", e.currentTarget)}>
            <History />
            Recent analyses
          </button>
        </footer>
      </aside>
      <main inert={nav}>
        <header>
          <div className="desktop-masthead">
            <div className="masthead-brand">
              <img src="/scientific-mark.svg" alt="" />
              <strong>StatCore Studio</strong>
            </div>
            <div className="masthead-title">
              Scientific Glass 2.0 <span>v{studioVersion}</span>
            </div>
          </div>
          <button
            className="mobile"
            aria-label="Open navigation"
            aria-expanded={nav}
            aria-controls="method-menu"
            onClick={(e) => openNav(e.currentTarget)}
          >
            <Menu />
          </button>
          <button
            className="desktop"
            aria-label="Toggle sidebar"
            aria-expanded={!hidden}
            aria-controls="method-menu"
            onClick={() => setHidden(!hidden)}
          >
            <PanelLeft />
          </button>
          <span className="crumb">
            Research workspace <ChevronRight size={14} />
            {group}
          </span>
          <div className="mobile mobile-brand">
            <img src="/scientific-mark.svg" width="32" alt="" />
            <div>
              <strong>StatCore Studio</strong>
              <small>
                Scientific Glass 2.0 <span>v{studioVersion}</span>
              </small>
            </div>
          </div>
          <div className="spacer" />
          <small className="privacy">
            <ShieldCheck size={16} />
            <span className="privacy-long">Local processing</span>
            <span className="privacy-short">Local</span>
          </small>
          <button
            aria-label="Change theme"
            aria-pressed={!light}
            title={light ? "Use dark theme" : "Use light theme"}
            onClick={() => setLight(!light)}
          >
            {light ? <Moon /> : <Sun />}
          </button>
          <button
            className="btn header-export"
            aria-label="Export"
            disabled={busy || dirty}
            onClick={(e) => open("Export results", e.currentTarget)}
          >
            <Download size={16} />
            <span>Export</span>
            <ChevronDown size={14} />
          </button>
        </header>
        <div className="workspace">
          <div className="heading">
            <div className="workspace-kicker">
              <span className="kicker-line" /> {group}{" "}
              <ChevronRight size={12} /> Analysis workspace
            </div>
            <div className="between intro">
              <h1 id="workspace-heading" tabIndex={-1} ref={heading}>
                {title}
              </h1>
              <span className="sr-only" role="status">
                {busy
                  ? "Calculating"
                  : !dirty && run
                    ? "Analysis results ready"
                    : "Ready to analyze"}
              </span>
              <div className="heading-tools">
                {method === "ttest.welch" && (
                  <span className="method-badge">Welch method</span>
                )}
                <span
                  className={"result-state " + (!dirty && run ? "ready" : "")}
                >
                  <span />
                  {busy
                    ? "Calculating"
                    : !dirty && run
                      ? "Results ready"
                      : "Ready to analyze"}
                </span>
                <a
                  href={docRoot + "#" + method}
                  target="_blank"
                  rel="noreferrer"
                  className="guide"
                  aria-label="Open method reference"
                >
                  <BookOpen />
                  <span>Method guide</span>
                </a>
              </div>
            </div>
            <div className="heading-meta">
              <p>{desc}</p>
            </div>
          </div>
          <details className="method-selector panel">
            <summary>
              Choose a statistical method{" "}
              <span>Study design first · diagnostics second</span>
            </summary>
            <div className="method-selector-body">
              <p>
                Review independence, measurement scale and study design first.
                Diagnostics inform judgment but cannot prove model assumptions.
              </p>
              <div className="method-selector-grid">
                {[
                  ["Compare independent means", "ttest.welch"],
                  ["Compare paired measurements", "ttest.paired"],
                  ["Check normality", "diagnostics.normality"],
                  ["Check group spread", "diagnostics.levene"],
                  ["Inspect potential outliers", "diagnostics.outliers"],
                  ["Check predictor dependence", "diagnostics.vif"],
                  ["Monotonic association", "spearman"],
                  ["Standardized difference", "effect.hedges_g"],
                  ["Multiple group comparisons", "anova.posthoc_welch"],
                  ["Model with robust SE", "regression.linear_hc3"],
                  [
                    "Exact ranks · independent groups",
                    "rank.mannwhitney_exact",
                  ],
                  ["Exact ranks · matched pairs", "rank.wilcoxon_exact"],
                  ["Exact population median interval", "ci.median_exact"],
                  ["Exact binomial proportion interval", "ci.proportion_exact"],
                  ["Binary outcomes · probit link", "regression.probit"],
                  ["Count outcomes · Poisson log link", "regression.poisson"],
                ]
                  .filter(([, id]) => Object.hasOwn(catalog, id))
                  .map(([label, id]) => (
                    <button
                      className="btn"
                      key={id}
                      disabled={busy}
                      type="button"
                      onClick={(e) => {
                        e.currentTarget
                          .closest("details")
                          ?.removeAttribute("open");
                        choose(id as Method);
                      }}
                    >
                      {label}
                      <ArrowRight size={14} />
                    </button>
                  ))}
              </div>
            </div>
          </details>
          <div
            className="mobile-workspace-tabs"
            role="group"
            aria-label="Mobile workspace"
          >
            {(["input", "results", "interpret"] as const).map((pane) => (
              <button
                key={pane}
                type="button"
                aria-label={
                  "Show " + (pane === "interpret" ? "interpretation" : pane)
                }
                aria-pressed={mobilePane === pane}
                onClick={() => {
                  setMobilePane(pane);
                  scrollWorkspaceTop();
                }}
              >
                {pane === "input"
                  ? "Input"
                  : pane === "results"
                    ? "Results"
                    : "Interpret"}
              </button>
            ))}
          </div>
          <div className="workspaceGrid" data-mobile-pane={mobilePane}>
            <section className="panel inputs" aria-label="Analysis inputs">
              <div className="bar between">
                <strong>
                  <Table2 size={18} />
                  Analysis inputs
                </strong>
                <button disabled={busy} onClick={() => choose(method)}>
                  <RotateCcw size={14} />
                  Reset
                </button>
              </div>
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  calculate(method, form, true);
                }}
              >
                <fieldset disabled={busy}>
                  {Object.keys(defaults)
                    .concat(
                      method === "distribution" && form.family !== "normal"
                        ? ["df"]
                        : [],
                    )
                    .map((k) => (
                      <label key={k}>
                        {k === "x" && matrixMode
                          ? "Predictors (one observation per row; no intercept column)"
                          : k === "x" && form.operation === "ppf"
                            ? "Cumulative probability"
                            : fieldLabel(method, k)}
                        {arrayKeys.includes(k) ||
                        k === "table" ||
                        k === "groups" ||
                        (k === "x" && matrixMode) ? (
                          <textarea
                            onPaste={(e) => {
                              const field = e.currentTarget;
                              const length =
                                field.value.length -
                                (field.selectionEnd - field.selectionStart) +
                                e.clipboardData.getData("text/plain").length;
                              if (manualInputTooLarge(form, k, length)) {
                                e.preventDefault();
                                setError(
                                  manualInputError + " Paste was not applied.",
                                );
                              }
                            }}
                            rows={
                              k === "table" ||
                              k === "groups" ||
                              (k === "x" && matrixMode)
                                ? 5
                                : 2
                            }
                            value={form[k]}
                            spellCheck={false}
                            onChange={(e) => set(k, e.target.value)}
                          />
                        ) : k === "correction" ? (
                          select(
                            k,
                            ["holm", "bonferroni", "bh"],
                            ["Holm", "Bonferroni", "Benjamini–Hochberg"],
                          )
                        ) : k === "family" ? (
                          select(
                            k,
                            ["normal", "t", "chi2"],
                            ["Normal", "Student’s t", "Chi-square"],
                          )
                        ) : k === "operation" ? (
                          select(
                            k,
                            form.family === "chi2"
                              ? ["cdf", "sf"]
                              : ["cdf", "sf", "pdf", "ppf"],
                            [
                              "Cumulative probability",
                              "Upper tail",
                              "Density",
                              "Quantile",
                            ],
                          )
                        ) : (
                          <input
                            required
                            type="number"
                            step="any"
                            value={form[k]}
                            onChange={(e) => set(k, e.target.value)}
                          />
                        )}
                        {(k === "group_a" || k === "group_b") &&
                          groupStats.length === 2 &&
                          (() => {
                            const summary = groupStats[k === "group_a" ? 0 : 1];
                            return (
                              <small className="input-sample-stats">
                                n = {summary.count} · Mean = {fmt(summary.mean)}{" "}
                                {summary.sd !== null && (
                                  <> · SD = {fmt(summary.sd)}</>
                                )}
                              </small>
                            );
                          })()}
                      </label>
                    ))}
                  {(columns.length > 0 || matrixMode) && (
                    <small className="hint">
                      Separate numbers with commas or new lines. Manual input:
                      up to 5 MB total.
                    </small>
                  )}
                  {usesAlpha(method) && (
                    <label>
                      {method === "bayes.beta_binomial"
                        ? "Posterior tail probability (α)"
                        : method === "bootstrap.mean" ||
                            method.startsWith("ci.")
                          ? "Interval tail probability (α)"
                          : "Significance level (α)"}
                      {select(
                        "alpha",
                        ["0.01", "0.05", "0.1"],
                        ["0.01  ·  1%", "0.05  ·  5%", "0.10  ·  10%"],
                      )}
                    </label>
                  )}
                  {(method === "rank.mannwhitney_exact" ||
                    method === "rank.wilcoxon_exact" ||
                    method === "ci.median_exact" ||
                    method === "ci.proportion_exact" ||
                    method === "regression.probit" ||
                    method === "regression.poisson") && (
                    <small className="hint">
                      {
                        {
                          "rank.mannwhitney_exact":
                            "At most 64 pooled observations; ties are retained in the conditional exact distribution.",
                          "rank.wilcoxon_exact":
                            "At most 64 original pairs; matching is required, ties are retained and zero differences are omitted.",
                          "ci.median_exact":
                            "At most 1,000 observations; select a confidence level with finite exact order-statistic bounds.",
                          "ci.proportion_exact":
                            "Enter integer successes and at most 100,000 trials, under a common binomial probability.",
                          "regression.probit":
                            "Use only 0/1 outcomes, one per predictor row. At most 5,000 rows and 20 predictors.",
                          "regression.poisson":
                            "Use nonnegative integer outcomes no greater than 1e9. At most 5,000 rows and 20 predictors. No exposure offset.",
                        }[method]
                      }
                    </small>
                  )}
                  {usesAlternative(method) && (
                    <div>
                      <div id="alternative-label" className="field-label">
                        Alternative
                      </div>
                      <div
                        className="seg"
                        role="group"
                        aria-labelledby="alternative-label"
                      >
                        {["two-sided", "less", "greater"].map((a, i) => (
                          <button
                            type="button"
                            key={a}
                            aria-pressed={form.alternative === a}
                            onClick={() => set("alternative", a)}
                          >
                            {["Two-sided", "Less", "Greater"][i]}
                          </button>
                        ))}
                      </div>
                    </div>
                  )}
                  {usesNanPolicy(method) && (
                    <label className="omit">
                      <input
                        type="checkbox"
                        checked={form.nan_policy === "omit"}
                        onChange={(e) =>
                          set("nan_policy", e.target.checked ? "omit" : "raise")
                        }
                      />
                      Omit missing values
                    </label>
                  )}
                  {(columns.length > 0 || matrixMode) && (
                    <button
                      className="import"
                      type="button"
                      onClick={(e) => open("Import CSV", e.currentTarget)}
                    >
                      <Upload size={16} />
                      Import CSV
                    </button>
                  )}
                </fieldset>
                {!dialog && error && (
                  <p className="error" role="alert">
                    {error}
                  </p>
                )}
                {busy ? (
                  <button
                    type="button"
                    ref={runButton}
                    onClick={() => {
                      stop();
                      setManualFocus({ target: "run" });
                    }}
                    className="btn primary"
                  >
                    Cancel
                  </button>
                ) : (
                  <button ref={runButton} className="btn primary" type="submit">
                    <Play size={16} fill="currentColor" />
                    Run analysis
                  </button>
                )}
              </form>
            </section>
            <div
              ref={output}
              className="output"
              role="region"
              aria-label="Analysis output"
              tabIndex={-1}
              aria-busy={busy}
            >
              {!dirty && run ? (
                <Results
                  run={run}
                  groupStats={groupStats}
                  onReport={(target) => open("Export results", target)}
                  key={JSON.stringify(run.params).slice(0, 100) + method}
                />
              ) : (
                <div className="panel empty">
                  <ChartSpline size={48} />
                  <h3>{busy ? "Calculating…" : "Ready to analyze"}</h3>
                  <p>Run the analysis to see results for these inputs.</p>
                </div>
              )}
            </div>
          </div>
        </div>
        <div className="mobile-dock" role="group" aria-label="Mobile controls">
          <button
            type="button"
            aria-label="Open methods"
            aria-expanded={nav}
            aria-controls="method-menu"
            onClick={(e) => openNav(e.currentTarget, true)}
          >
            <FlaskConical size={22} />
            <span>Methods</span>
          </button>
          <button
            type="button"
            aria-label="Open data"
            aria-pressed={mobilePane === "input"}
            onClick={() => {
              setMobilePane("input");
              scrollWorkspaceTop();
            }}
          >
            <Database size={22} />
            <span>Data</span>
          </button>
          <button
            type="button"
            aria-label="Open results"
            aria-pressed={
              mobilePane === "results" || mobilePane === "interpret"
            }
            onClick={() => {
              setMobilePane("results");
              scrollWorkspaceTop();
            }}
          >
            <BarChart3 size={22} />
            <span>Results</span>
          </button>
          <button
            type="button"
            aria-label="Open report"
            disabled={busy || dirty}
            onClick={(e) => open("Export results", e.currentTarget)}
          >
            <FileText size={22} />
            <span>Report</span>
          </button>
        </div>
      </main>
      <dialog
        aria-labelledby="dialog-title"
        ref={modal}
        onCancel={(e) => {
          e.preventDefault();
          stop();
          closeDialog();
        }}
      >
        <div className="between">
          <h2 id="dialog-title">{dialog}</h2>
          <button
            aria-label="Close dialog"
            onClick={() => {
              stop();
              open("");
            }}
          >
            <X />
          </button>
        </div>
        {dialog === "Import CSV" &&
          (!csv ? (
            <>
              <p>
                Files stay on this device. Include a header row. Maximum 5 MB
                and 100,000 rows.
              </p>
              <input
                type="file"
                aria-label="Choose CSV"
                accept=".csv,.tsv,.txt"
                onChange={async (e) => {
                  const file = e.target.files?.[0];
                  if (!file) return;
                  if (file.size > 5000000) {
                    setError("CSV exceeds 5 MB.");
                    return;
                  }
                  try {
                    parse(await file.text());
                  } catch {
                    setError("Unable to read file.");
                  }
                }}
              />
              <label>
                Or paste CSV
                <textarea
                  rows={5}
                  value={paste}
                  onChange={(e) => setPaste(e.target.value)}
                  placeholder={"Before,After\n81,76\n85,79"}
                />
              </label>
              <button
                className="btn primary"
                disabled={!paste || busy}
                onClick={() => parse(paste)}
              >
                Preview data <ArrowRight size={16} />
              </button>
            </>
          ) : (
            <>
              <p>
                {csv.rows.length} rows · {csv.headers.length} columns
              </p>
              <div
                className="preview"
                tabIndex={0}
                role="region"
                aria-label="CSV data preview"
              >
                <table>
                  <thead>
                    <tr>
                      {csv.headers.map((k) => (
                        <th key={k} scope="col">
                          {k}
                        </th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {csv.rows.slice(0, 4).map((row, i) => (
                      <tr key={i}>
                        {row.map((v, j) => (
                          <td key={j}>{v}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              {columns.map((k, i) => (
                <label key={k}>
                  {fieldLabel(method, k)}
                  <select
                    value={map[i]}
                    onChange={(e) =>
                      setMap(map.map((v, j) => (i === j ? +e.target.value : v)))
                    }
                  >
                    {csv.headers.map((v, j) => (
                      <option key={v} value={j}>
                        {v}
                      </option>
                    ))}
                  </select>
                </label>
              ))}
              {matrixMode && (
                <fieldset className="predictors">
                  <legend>Predictor columns</legend>
                  {csv.headers.map((v, j) => (
                    <label key={j} className="omit">
                      <input
                        type="checkbox"
                        disabled={regressionMode && j === map[0]}
                        checked={
                          predictorColumns.includes(j) &&
                          (!regressionMode || j !== map[0])
                        }
                        onChange={(e) =>
                          setPredictorColumns((old) =>
                            e.target.checked
                              ? [...old, j]
                              : old.filter((x) => x !== j),
                          )
                        }
                      />
                      {v}
                    </label>
                  ))}
                </fieldset>
              )}
              <button className="btn primary" onClick={apply}>
                <Check size={17} />
                Use columns
              </button>
            </>
          ))}
        {dialog === "Recent analyses" && (
          <>
            <p>Last five runs in this tab. Reload to clear all data.</p>
            {history.length > 0 ? (
              <button className="btn" onClick={() => setHistory([])}>
                Clear history
              </button>
            ) : (
              <p>No recent analyses.</p>
            )}
            {history.map((h, i) => (
              <button
                className="choice"
                key={i}
                onClick={() => choose(h.method, h.form)}
              >
                <Clock3 size={16} />
                {catalog[h.method][0]}
                <small>
                  {h.result.pValue !== null
                    ? "p = " + fmt(h.result.pValue)
                    : fmt(h.result.estimate?.value ?? h.result.details.mean)}
                </small>
              </button>
            ))}
          </>
        )}
        {dialog === "Export results" && run && (
          <>
            <p>
              JSON and CSV contain results. The request and Markdown report also
              include your inputs. Check for sensitive data before sharing.
            </p>
            {(["json", "csv", "request", "md"] as const).map((t) => (
              <button
                key={t}
                className="choice"
                onClick={() => {
                  download(run.result, t, run.params);
                  open("");
                }}
              >
                <FileSpreadsheet size={17} />
                Download{" "}
                {t === "md"
                  ? "Research report"
                  : t === "request"
                    ? "Request JSON"
                    : t.toUpperCase()}
                <Download size={16} />
              </button>
            ))}
          </>
        )}
        {dialog && error && (
          <p className="error" role="alert">
            {error}
          </p>
        )}
      </dialog>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<App />);
