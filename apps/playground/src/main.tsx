import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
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
} from "lucide-react";
import "@fontsource-variable/inter/index.css";
import type { Method, Params, Result } from "@wauprianto/statcore";
import {
  matches,
  initial,
  catalog,
  groups,
  labels,
  parameters,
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
import "./style.css";
import "./research.css";
import { interpretResearch, researchReport } from "./ResearchReport";

type Run = { method: Method; params: Params; form: Form; result: Result };
type Csv = { headers: string[]; rows: string[][] };
const docRoot = "/docs/v1/";
function initialMethod(): Method {
  const id = location.hash.slice(1);
  return Object.hasOwn(catalog, id) ? (id as Method) : "ttest.welch";
}
const tabs = ["Results", "Details", "Code"] as const;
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
function Results({ run }: { run: Run }) {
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
                  : m === "regression.logistic"
                    ? "Likelihood-ratio χ²"
                    : m === "rank.mannwhitney"
                      ? "U statistic"
                      : m === "rank.wilcoxon"
                        ? "W+ statistic"
                        : m === "permutation.mean"
                          ? "Mean difference"
                          : "t-statistic";
  const observedN = Object.values(r.sampleSizes).reduce(
    (n, x) => n + x.included,
    0,
  );
  const metrics =
    r.hypothesis && r.pValue !== null
      ? [
          [statisticName, r.statistic],
          ["p-value", r.pValue],
          r.df !== null
            ? ["Degrees of freedom", r.df]
            : m === "rank.wilcoxon"
              ? ["Nonzero pairs", r.sampleSizes.A?.included ?? observedN]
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
    <section className="panel results">
      <div className="tabs">
        {tabs.map((t, i) => {
          const Icon = [Activity, Table2, Code2][i];
          return (
            <button key={t} aria-pressed={tab === t} onClick={() => setTab(t)}>
              <Icon size={16} />
              {t}
            </button>
          );
        })}
      </div>
      <div className="content" aria-live="polite">
        {tab === "Results" ? (
          <>
            <div className="metrics">
              {metrics.map(([label, val]) => (
                <div key={String(label)}>
                  <small>{String(label)}</small>
                  <b>{fmt(val)}</b>
                </div>
              ))}
            </div>
            <Chart r={r} />
            <ResearchPlot r={r} params={params} />
            {m.startsWith("regression.") &&
              Array.isArray(r.details.coefficients) && (
                <div className="preview advanced-coefficients">
                  <h3>Model coefficients</h3>
                  <table>
                    <thead>
                      <tr>
                        <th>Term</th>
                        <th>Estimate</th>
                        <th>SE</th>
                        <th>p-value</th>
                        <th>CI lower</th>
                        <th>CI upper</th>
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
                <div className="preview">
                  <h3>Adjusted p-values</h3>
                  <table>
                    <thead>
                      <tr>
                        <th>Test</th>
                        <th>Raw p</th>
                        <th>Adjusted p</th>
                        <th>Decision</th>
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
            {ci && (
              <div className="between interval">
                <span>
                  {fmt(ci.level * 100)}%{" "}
                  {m.startsWith("bayes.")
                    ? "credible interval"
                    : "confidence interval"}
                </span>
                <b>
                  [{ci.low === null ? "−∞" : fmt(ci.low)},{" "}
                  {ci.high === null ? "+∞" : fmt(ci.high)}]
                </b>
              </div>
            )}
            {r.effectSize && (
              <div className="between interval">
                <span>{r.effectSize.name}</span>
                <b>{fmt(r.effectSize.value)}</b>
              </div>
            )}
            {m === "describe" && table(r.details)}
            <div className="insight">
              <div>
                <Info size={17} />
                <strong>Interpretation</strong>
              </div>
              <div
                className="research-language"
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
              <p lang={interpretationLang}>
                {interpretation[interpretationLang]}
              </p>
              {r.warnings.map((w) => (
                <small key={w}>{w.replaceAll("_", " ")}</small>
              ))}
            </div>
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
              Unknown assumptions need to be checked against your study design.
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
              This snippet includes the current inputs. Check for sensitive data
              before sharing.
            </p>
            <a href={docRoot + "#install"} target="_blank" rel="noreferrer">
              Local installation guide ↗
            </a>
          </>
        )}
      </div>
    </section>
  );
}
function App() {
  const [method, setMethod] = useState<Method>(initialMethod),
    [form, setForm] = useState(initial(method)),
    [run, setRun] = useState<Run | null>(null),
    [history, setHistory] = useState<Run[]>([]);
  const [light, setLight] = useState(false),
    [nav, setNav] = useState(false),
    [hidden, setHidden] = useState(false),
    [busy, setBusy] = useState(false),
    [error, setError] = useState(""),
    [dialog, setDialog] = useState(""),
    [csv, setCsv] = useState<Csv | null>(null),
    [paste, setPaste] = useState(""),
    [map, setMap] = useState<number[]>([0, 1]);
  const [query, setQuery] = useState("");
  const search = useRef<HTMLInputElement>(null);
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
      setNav(window.innerWidth <= 1120);
      requestAnimationFrame(() => search.current?.focus());
    }
    window.addEventListener("keydown", shortcut);
    return () => window.removeEventListener("keydown", shortcut);
  }, []);
  const task = useRef<Worker | null>(null),
    timer = useRef<number>(0),
    modal = useRef<HTMLDialogElement>(null),
    output = useRef<HTMLDivElement>(null);
  const [title, desc, defaults] = catalog[method];
  const regressionMode = method.startsWith("regression.");
  const matrixMode = usesMatrixX(method);
  const columns = Object.keys(defaults).filter(
    (k) => arrayKeys.includes(k) && !(matrixMode && k === "x"),
  );
  const [predictorColumns, setPredictorColumns] = useState<number[]>([]);

  const dirty =
    !run ||
    run.method !== method ||
    JSON.stringify(form) !== JSON.stringify(run.form);
  function stop() {
    task.current?.terminate();
    task.current = null;
    clearTimeout(timer.current);
    setBusy(false);
  }
  function work(
    payload: object,
    success: (data: { csv: Csv; result: Result }) => void,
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
      if (data.message) setError(data.message);
      else success(data);
    };
    worker.onerror = () => {
      if (task.current !== worker) return;
      stop();
      setError("Calculation failed. Reload and try again.");
    };
    timer.current = window.setTimeout(() => {
      stop();
      setError("Time limit reached. Try fewer rows.");
    }, 10000);
    worker.postMessage(payload);
  }
  function calculate(m: Method, f: Form, scroll = false) {
    try {
      const params = parameters(m, f);
      work({ method: m, params }, ({ result }) => {
        if (result.error) {
          setError(errorLabels[result.error.code] || result.error.message);
          return;
        }
        const data = { method: m, params, result, form: f };
        setRun(data);
        setHistory((prev) =>
          [
            data,
            ...prev.filter(
              (h) =>
                h.method !== m || JSON.stringify(h.form) !== JSON.stringify(f),
            ),
          ].slice(0, 5),
        );
        if (scroll && window.innerWidth < 860)
          requestAnimationFrame(() =>
            output.current?.scrollIntoView({ block: "start" }),
          );
      });
    } catch (e) {
      setError((e as Error).message);
    }
  }
  useEffect(() => {
    calculate(method, form);
    const wide = window.matchMedia("(min-width: 1121px)");
    const reset = () => setNav(false);
    wide.addEventListener("change", reset);
    return () => {
      stop();
      wide.removeEventListener("change", reset);
    };
  }, []);
  useEffect(() => {
    if (dialog) modal.current?.showModal();
    else modal.current?.close();
  }, [dialog]);
  function open(name: string) {
    setError("");
    setDialog(name);
    setNav(false);
    setCsv(null);
    setPaste("");
    setMap([0, 1]);
    setPredictorColumns([]);
  }
  function choose(m: Method, f = initial(m)) {
    stop();
    setMethod(m);
    setQuery("");
    if (location.hash && location.hash !== "#" + m)
      window.history.replaceState(null, "", location.pathname);
    requestAnimationFrame(() =>
      document
        .querySelector<HTMLElement>("main h1")
        ?.focus({ preventScroll: true }),
    );
    setForm(f);
    setNav(false);
    setDialog("");
    setError("");
    calculate(m, f);
    window.scrollTo(0, 0);
  }
  function set(k: string, v: string) {
    setError("");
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
    work({ csv }, (d) => {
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
      setForm(f);
      setDialog("");
      setCsv(null);
      setPaste("");
      setError("");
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
          setNav(false);
          requestAnimationFrame(() =>
            document
              .querySelector<HTMLButtonElement>("header .mobile")
              ?.focus(),
          );
        }
      }}
    >
      {nav && (
        <button
          className="shade"
          aria-label="Close navigation"
          onClick={() => setNav(false)}
        />
      )}
      <aside aria-label="Method menu">
        <div className="brand">
          <img src="/core.svg" width="33" alt="" />
          StatCore <span>Studio</span>
          <button
            className="mobile"
            aria-label="Close menu"
            onClick={() => setNav(false)}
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
          {filtered.map(([name, keys]) => {
            const Icon = icons[name] ?? Activity;
            return (
              <div key={name}>
                <h4>
                  <Icon size={14} />
                  {name}
                </h4>
                {keys.map((k) => (
                  <button
                    key={k}
                    aria-current={method === k ? "page" : undefined}
                    onClick={() => choose(k)}
                  >
                    {catalog[k][0]}
                    {method === k && <ChevronRight size={15} />}
                  </button>
                ))}
              </div>
            );
          })}
        </nav>
        <footer>
          <a href={docRoot} target="_blank" rel="noreferrer">
            <BookOpen />
            Documentation
          </a>
          <button onClick={() => open("Recent analyses")}>
            <History />
            Recent analyses
          </button>
        </footer>
      </aside>
      <main inert={nav}>
        <header>
          <button
            className="mobile"
            aria-label="Open navigation"
            onClick={() => {
              setNav(true);
              requestAnimationFrame(() =>
                document
                  .querySelector<HTMLButtonElement>("aside .mobile")
                  ?.focus(),
              );
            }}
          >
            <Menu />
          </button>
          <button
            className="desktop"
            aria-label="Toggle sidebar"
            onClick={() => setHidden(!hidden)}
          >
            <PanelLeft />
          </button>
          <span className="crumb">
            Playground <ChevronRight size={14} />
            {group}
          </span>
          <strong className="mobile">StatCore Studio</strong>
          <div className="spacer" />
          <small className="privacy">
            <ShieldCheck size={16} />
            Local processing
          </small>
          <button aria-label="Change theme" onClick={() => setLight(!light)}>
            {light ? <Moon /> : <Sun />}
          </button>
          <button
            className="btn"
            disabled={busy || dirty}
            onClick={() => open("Export results")}
          >
            <Download size={16} />
            Export
            <ChevronDown size={14} />
          </button>
        </header>
        <div className="workspace">
          <div className="heading">
            <div className="between intro">
              <h1 tabIndex={-1}>{title}</h1>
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
            <p>{desc}</p>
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
                ]
                  .filter(([, id]) => Object.hasOwn(catalog, id))
                  .map(([label, id]) => (
                    <button
                      className="btn"
                      key={id}
                      disabled={busy}
                      type="button"
                      onClick={() => choose(id as Method)}
                    >
                      {label}
                      <ArrowRight size={14} />
                    </button>
                  ))}
              </div>
            </div>
          </details>
          <div className="workspaceGrid">
            <section className="panel inputs">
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
                  {(columns.length > 0 || matrixMode) && (
                    <button
                      className="import"
                      type="button"
                      onClick={() => open("Import CSV")}
                    >
                      <Upload size={16} />
                      Import CSV
                    </button>
                  )}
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
                            : labels[k]}
                        {arrayKeys.includes(k) ||
                        k === "table" ||
                        k === "groups" ||
                        (k === "x" && matrixMode) ? (
                          <textarea
                            maxLength={5000000}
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
                      </label>
                    ))}
                  {(columns.length > 0 || matrixMode) && (
                    <small className="hint">
                      Separate numbers with commas or new lines.
                    </small>
                  )}
                  {usesAlpha(method) && (
                    <label>
                      {method === "bayes.beta_binomial"
                        ? "Posterior tail probability (α)"
                        : method === "bootstrap.mean"
                          ? "Interval tail probability (α)"
                          : "Significance level (α)"}
                      {select(
                        "alpha",
                        ["0.01", "0.05", "0.1"],
                        ["0.01  ·  1%", "0.05  ·  5%", "0.10  ·  10%"],
                      )}
                    </label>
                  )}
                  {usesAlternative(method) && (
                    <div>
                      <label>Alternative</label>
                      <div className="seg">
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
                </fieldset>
                {!dialog && error && (
                  <p className="error" role="alert">
                    {error}
                  </p>
                )}
                {busy ? (
                  <button type="button" onClick={stop} className="btn primary">
                    Cancel
                  </button>
                ) : (
                  <button className="btn primary" type="submit">
                    <Play size={16} fill="currentColor" />
                    Run analysis
                  </button>
                )}
              </form>
            </section>
            <div ref={output} className="output">
              {!dirty && run ? (
                <Results
                  run={run}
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
      </main>
      <dialog
        aria-labelledby="dialog-title"
        ref={modal}
        onCancel={() => {
          stop();
          open("");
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
              <div className="preview">
                <table>
                  <thead>
                    <tr>
                      {csv.headers.map((k) => (
                        <th key={k}>{k}</th>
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
                  {labels[k]}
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
