import React, { useState, useEffect, useRef } from "react";
import { createRoot } from "react-dom/client";
import {
  ArrowUpRight,
  ArrowRight,
  BookOpen,
  Boxes,
  Terminal,
  Copy,
  Search,
  Check,
  ChevronRight,
  Play,
  Menu,
  X,
  Code2,
  Moon,
  Sun,
} from "lucide-react";
import "@fontsource-variable/inter/index.css";
import { type Method, runRequest } from "@wauprianto/statcore";
import registry from "../../../packages/contracts/methods.json";
import {
  groups,
  catalog,
  initial,
  parameters,
  fieldLabel,
  matches,
  usesMatrixX,
  snippets,
  fmt,
} from "./catalog";
import { notes } from "./guide";
import "./docs.css";
const repo = "https://github.com/wauprianto/StatCore";
const start = [
  ["overview", "Overview", BookOpen],
  ["install", "Installation", Terminal],
  ["requests", "Replay & adapters", Boxes],
] as const;
function Code({ source }: { source: string }) {
  const [feedback, set] = useState("");
  return (
    <div className="code">
      <button
        aria-label="Copy example"
        onClick={async () => {
          try {
            await navigator.clipboard.writeText(source);
            set("Copied");
          } catch {
            set("Select text");
          }
          setTimeout(() => set(""), 2000);
        }}
      >
        {feedback || <Copy size={16} />}
      </button>
      <pre>{source}</pre>
    </div>
  );
}
function Curve() {
  const bell = (x: number, c: number, w: number) =>
    Math.exp(-0.5 * ((x - c) / w) ** 2);
  return (
    <svg
      className="spectrum"
      viewBox="0 0 310 184"
      fill="none"
      aria-hidden="true"
    >
      {Array.from({ length: 18 }, (_, i) => (
        <path
          key={i}
          stroke={i < 9 ? "#65dcde" : "#80abff"}
          strokeOpacity={0.3 + i * 0.034}
          strokeWidth="1.45"
          d={Array.from({ length: 156 }, (_, j) => {
            const x = j * 2;
            return (
              (j ? "L" : "M") +
              x +
              " " +
              (165 -
                2 * i -
                (120 - 4 * i) * bell(x, 80 + 7.5 * i, 29 + i * 1.25) -
                23 * bell(x, 235 - i * 5, 28))
            );
          }).join(" ")}
        />
      ))}
    </svg>
  );
}
function Home() {
  return (
    <>
      <div className="cover">
        <Curve />
        <div>
          <small>Developer guide · v1</small>
          <h1>StatCore Docs</h1>
          <p>
            Run the same statistical analysis in Python, TypeScript and your
            browser.
          </p>
          <a className="primary" href="#install">
            Get started <ArrowRight size={16} />
          </a>
        </div>
      </div>
      <section className="columns">
        <a href="#requests">
          <Boxes />
          <b>One request, two SDKs</b>
          <p>Replay a saved analysis and connect your own data.</p>
        </a>
        <a href="#ttest.welch">
          <Code2 />
          <b>Compare two means</b>
          <p>Walk through Welch’s test with a worked example.</p>
        </a>
      </section>
      <p>
        Explore the{" "}
        <a href={repo + "/blob/main/docs/validation.md"}>numerical checks</a> or{" "}
        <a href={repo + "/blob/main/SUPPORT.md"}>support the project</a> through
        tests, translations or sponsorship.
      </p>
      <h2>Method directory</h2>
      <p>Choose a method for assumptions, parameters and a runnable example.</p>
      {groups.map(([name, keys]) => (
        <section key={name}>
          <h3>{name}</h3>
          {keys.map((id) => (
            <a className="entry" key={id} href={"#" + id}>
              <b>{catalog[id][0]}</b>
              <code>{id}</code>
              <ChevronRight size={15} />
            </a>
          ))}
        </section>
      ))}
    </>
  );
}
function MethodPage({ id }: { id: Method }) {
  const [lang, set] = useState<"Python" | "TypeScript" | "JSON">("Python");
  const [title, desc] = catalog[id];
  const [calculation, interpretation, cost] = notes[id];
  const spec = registry[id];
  const defaults: Record<string, unknown> = spec.defaults;
  const params = parameters(id, initial(id));
  const request = { method: id, params };
  const result = runRequest(request);
  const stats = [
    ["Statistic", result.statistic],
    ["p-value", result.pValue],
    [result.estimate?.estimand, result.estimate?.value],
    ["Mean", result.details.mean],
    ["Rejected", result.details.rejectedCount],
    [
      "Flagged observations",
      result.method === "diagnostics.outliers" ? result.details.count : null,
    ],
    ["Maximum VIF", result.details.maxVif],
    ["Pairwise comparisons", result.details.comparisonCount],
    ["Interval lower limit", result.confidenceInterval?.low],
    ["Interval upper limit", result.confidenceInterval?.high],
    [
      "Exact binomial coverage (%)",
      typeof result.details.attainedCoverage === "number"
        ? 100 * result.details.attainedCoverage
        : null,
    ],
    [
      "Pearson dispersion",
      result.method === "regression.poisson" ? result.details.dispersion : null,
    ],
    [
      "Brier score (in-sample)",
      result.method === "regression.probit" ? result.details.brierScore : null,
    ],
  ].filter(([, v]) => typeof v === "number");
  return (
    <>
      <div className="label">
        <code>{id}</code>
        <a className="primary" href={"/#" + id}>
          Try in Studio <Play size={14} />
        </a>
      </div>
      <h1>{title}</h1>
      <p className="lead">{desc}</p>
      <h2>Calculation</h2>
      <p>{calculation}</p>
      {result.hypothesis && (
        <div className="hyp">
          <div>H₀ &nbsp; {result.hypothesis.H0}</div>
          <div>H₁ &nbsp; {result.hypothesis.H1}</div>
        </div>
      )}
      <p className="note">{interpretation}</p>
      <h2>Example</h2>
      <div className="switch">
        {(["Python", "TypeScript", "JSON"] as const).map((l) => (
          <button aria-pressed={lang === l} onClick={() => set(l)} key={l}>
            {l}
          </button>
        ))}
      </div>
      <Code
        key={lang}
        source={
          lang === "JSON"
            ? JSON.stringify(request, null, 2)
            : snippets(id, params)[lang]
        }
      />
      <div className="summary">
        {stats.map(([label, value]) => (
          <span key={String(label)}>
            {String(label)} <b>{fmt(value)}</b>
          </span>
        ))}
      </div>
      <h2>Parameters</h2>
      <div className="table">
        <table>
          <thead>
            <tr>
              <th>Name</th>
              <th>Meaning</th>
              <th>Default</th>
            </tr>
          </thead>
          <tbody>
            {spec.parameters.map((k) => (
              <tr key={k}>
                <td>
                  <code>{k}</code>
                </td>
                <td>
                  {k === "x" && usesMatrixX(id)
                    ? "Predictor matrix, one row per observation"
                    : (
                        {
                          alpha: "Significance level",
                          alternative: "Direction of the test",
                          nan_policy: "Missing value policy",
                          p: "Success probability",
                          loc: "Location",
                          scale: "Scale",
                        } as Record<string, string>
                      )[k] || fieldLabel(id, k)}
                </td>
                <td>
                  {Object.hasOwn(defaults, k)
                    ? defaults[k] === null
                      ? "Omit"
                      : String(defaults[k])
                    : "Required"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <h2>Implementation</h2>
      <p>Approximate time cost · {cost}</p>
      <p>
        Python · <code>{spec.python}</code>
      </p>
      <p>
        TypeScript · <code>runRequest</code> from{" "}
        <code>@wauprianto/statcore</code>
      </p>
      <a
        className="jump"
        href={
          [
            "rank.mannwhitney_exact",
            "rank.wilcoxon_exact",
            "ci.median_exact",
            "ci.proportion_exact",
            "regression.probit",
            "regression.poisson",
          ].includes(id)
            ? repo + "/blob/main/docs/methods.md"
            : [
                  "diagnostics.normality",
                  "diagnostics.levene",
                  "diagnostics.outliers",
                  "diagnostics.vif",
                  "spearman",
                  "effect.hedges_g",
                  "anova.posthoc_welch",
                  "regression.linear_hc3",
                ].includes(id)
              ? repo + "/blob/main/docs/research-intelligence.md"
              : repo +
                "/blob/main/docs/" +
                (groups.slice(3).some(([, ids]) => ids.includes(id))
                  ? "advanced"
                  : "methods") +
                ".md"
        }
      >
        Read the method notes on GitHub <ArrowUpRight size={15} />
      </a>
    </>
  );
}
function Install() {
  return (
    <>
      <small>Getting started</small>
      <h1>Install StatCore</h1>
      <p className="lead">
        The published SDK version is v1.2.1. This documentation checkout is
        part of the unreleased 1.2.3 source candidate. The installation commands
        below reproduce 1.2.1; compare the exact SDK versions shown in result
        provenance before comparing results.
      </p>
      <h2>Python 3.11–3.14</h2>
      <p>
        Activate a virtual environment first. On Windows use the activation
        script in .venv/Scripts.
      </p>
      <Code
        source={
          "python -m venv .venv\n. .venv/bin/activate\npython -m pip install statcore-labs==1.2.1"
        }
      />
      <h2>TypeScript and Studio</h2>
      <p>
        Use Node 24 with npm 11 to build Studio. The SDK supports Node 22.12+ in
        22.x or Node 24.11+ in 24.x. Install the published SDK or open Studio in
        this browser.
      </p>
      <Code source={"npm install @wauprianto/statcore@1.2.1"} />
      <h2>Source checkout and examples</h2>
      <p>
        The v1.2.1 tag includes the sample data, replayable requests and Studio
        source. Run these commands in a fresh directory.
      </p>
      <Code
        source={
          "git clone --branch v1.2.1 --depth 1 https://github.com/wauprianto/StatCore.git\ncd StatCore\npython -m pip install ./packages/python\nnpm ci\nnpm run dev"
        }
      />
      <a className="jump" href="#requests">
        Replay an analysis <ArrowRight size={17} />
      </a>
    </>
  );
}
function Replay() {
  return (
    <>
      <small>Integration</small>
      <h1>Replay & adapters</h1>
      <p className="lead">
        In Studio choose Export → Download Request JSON. Keep it private if it
        contains sensitive observations.
      </p>
      <h2>Replay a file</h2>
      <p>
        Use the sample file below or replace its path with your request. The
        result has a status, method, diagnostics and runtime provenance. Check
        status before using numeric fields.
      </p>
      <Code source={"statcore run --input examples/request.json"} />
      <Code
        source={
          'import json\nfrom pathlib import Path\nfrom statcore_labs import run_request\n\nr = run_request(json.loads(Path("examples/request.json").read_text()))\nprint(r.summary("id"))'
        }
      />
      <Code
        source={
          'import { readFileSync } from "node:fs";\nimport { runRequest } from "@wauprianto/statcore";\n\nconst r = runRequest(JSON.parse(readFileSync("examples/request.json","utf8")));\nconsole.log(r.status, r.pValue);'
        }
      />
      <h2>Connect local data</h2>
      <p>
        Pass an explicitly trusted converter to a local adapter. It returns a
        built-in method and parameters. Converter exceptions propagate to your
        application. Never load code from a data file.
      </p>
      <Code
        source={
          'from statcore_labs import create_adapter\n\nscores = create_adapter(lambda rows: {\n    "method": "describe",\n    "params": {"values": [row["score"] for row in rows]}\n})\nprint(scores([{"score": 8}, {"score": 12}])["details"]["mean"])'
        }
      />
      <Code
        source={
          'import { createAdapter } from "@wauprianto/statcore";\n\nconst scores = createAdapter((rows: {score: number}[]) => ({\n  method: "describe", params: {values: rows.map(x => x.score)}\n}));\nconsole.log(scores([{score: 8}, {score: 12}]).details.mean);'
        }
      />
    </>
  );
}
function Docs() {
  const current = () => location.hash.slice(1) || "overview";
  const [id, set] = useState(current),
    [q, search] = useState(""),
    [open, toggle] = useState(false),
    [light, setLight] = useState(true);
  const menuButton = useRef<HTMLButtonElement>(null);
  const navigation = useRef<HTMLElement>(null);
  const searchInput = useRef<HTMLInputElement>(null);
  const close = (restore = false) => {
    toggle(false);
    search("");
    if (restore) menuButton.current?.focus();
  };
  useEffect(() => {
    if (!open) return;
    searchInput.current?.focus();
    const media = window.matchMedia("(max-width: 810px)");
    const resize = () => {
      if (!media.matches) toggle(false);
    };
    media.addEventListener("change", resize);
    return () => media.removeEventListener("change", resize);
  }, [open]);
  useEffect(() => {
    function update() {
      set(current());
      close();
      window.scrollTo(0, 0);
      document.getElementById("article")?.focus();
    }
    window.addEventListener("hashchange", update);
    return () => window.removeEventListener("hashchange", update);
  }, []);
  const found = groups
    .map(([g, ids]): [string, Method[]] => [
      g,
      ids.filter((k) => matches(k, q, g)),
    ])
    .filter(([, keys]) => keys.length);
  return (
    <div
      className={
        "docs-shell" + (open ? " opened" : "") + (light ? " docs-light" : "")
      }
      onKeyDown={(e) => {
        if (open && e.key === "Escape") {
          e.preventDefault();
          close(true);
        }
        if (open && e.key === "Tab") {
          const controls = Array.from(
            navigation.current?.querySelectorAll<HTMLElement>(
              "button:not([disabled]), input:not([disabled]), a[href]",
            ) ?? [],
          ).filter((element) => element.getClientRects().length > 0);
          if (!controls.length) return;
          const first = controls[0],
            last = controls[controls.length - 1];
          if (
            e.shiftKey &&
            (document.activeElement === first ||
              !navigation.current?.contains(document.activeElement))
          ) {
            e.preventDefault();
            last.focus();
          } else if (
            !e.shiftKey &&
            (document.activeElement === last ||
              !navigation.current?.contains(document.activeElement))
          ) {
            e.preventDefault();
            first.focus();
          }
        }
      }}
    >
      <a
        className="docs-skip"
        href="#article"
        onClick={(e) => {
          e.preventDefault();
          document.getElementById("article")?.focus();
        }}
      >
        Skip to documentation
      </a>
      <header>
        <button
          ref={menuButton}
          aria-label="Toggle documentation menu"
          aria-expanded={open}
          aria-controls="docs-navigation"
          onClick={() => (open ? close(true) : toggle(true))}
        >
          {open ? <X /> : <Menu />}
        </button>
        <a href="#overview" className="logo" onClick={() => close()}>
          <img src="/scientific-mark.svg" width="30" alt="" />
          StatCore <span>Docs</span>
        </a>
        <code>v1.2.3 candidate</code>
        <button
          className="docs-theme"
          aria-label="Change documentation theme"
          aria-pressed={!light}
          onClick={() => setLight(!light)}
        >
          {light ? <Moon size={18} /> : <Sun size={18} />}
        </button>
        <a href={repo} className="git">
          GitHub <ArrowUpRight size={15} />
        </a>
        <a href="/" className="studio">
          Studio <ArrowUpRight size={15} />
        </a>
      </header>
      {open && (
        <button
          className="mask"
          aria-label="Close menu"
          tabIndex={-1}
          onClick={() => close(true)}
        />
      )}
      <div className="layout">
        <aside
          id="docs-navigation"
          ref={navigation}
          role={open ? "dialog" : undefined}
          aria-modal={open || undefined}
          aria-label="Documentation navigation"
        >
          {open && (
            <button className="docs-menu-close" onClick={() => close(true)}>
              <X size={18} /> Close navigation
            </button>
          )}
          <label>
            <Search size={17} />
            <input
              ref={searchInput}
              type="search"
              aria-label="Find a method"
              value={q}
              onChange={(e) => search(e.target.value)}
              placeholder="Search methods"
            />
          </label>
          <nav>
            {!q && (
              <>
                <h4>Getting started</h4>
                {start.map(([k, t, Icon]) => (
                  <a
                    key={k}
                    href={"#" + k}
                    onClick={() => close()}
                    aria-current={id === k ? "page" : undefined}
                  >
                    <Icon size={16} />
                    {t}
                  </a>
                ))}
              </>
            )}
            {found.map(([g, keys]) => (
              <section key={g}>
                <h4>{g}</h4>
                {keys.map((k) => (
                  <a
                    href={"#" + k}
                    onClick={() => close()}
                    key={k}
                    aria-current={id === k ? "page" : undefined}
                  >
                    {catalog[k][0]}
                  </a>
                ))}
              </section>
            ))}
            {!found.length && <p role="status">No matching methods.</p>}
          </nav>
        </aside>
        <main id="article" tabIndex={-1} inert={open}>
          {Object.hasOwn(catalog, id) ? (
            <MethodPage key={id} id={id as Method} />
          ) : id === "install" ? (
            <Install />
          ) : id === "requests" ? (
            <Replay />
          ) : (
            <Home />
          )}
          <footer>
            <span>
              <Check size={15} />
              Local calculations
            </span>
            <a href={repo + "/blob/main/docs/tutorial-id.md"}>
              Panduan Indonesia ↗
            </a>
            <a href={repo + "/blob/main/docs/compatibility.md"}>
              Compatibility ↗
            </a>
          </footer>
        </main>
      </div>
    </div>
  );
}
createRoot(document.getElementById("root")!).render(<Docs />);
