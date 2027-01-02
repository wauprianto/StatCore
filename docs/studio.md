# StatCore Studio and TypeScript · API v1

Studio is a static React application. The public release is 1.2.1; this checkout targets the unreleased [1.2.3 candidate](releases/v1.2.3.md). The hosted app may advance separately; check the exact SDK version in the exported result before comparing it with a local candidate. The TypeScript engine runs inside a dedicated Web Worker. [Version 1.2.1](releases/v1.2.1.md) corrects small probit residuals. When reproducing a fit, check `provenance.sdk` in the exported JSON. No Python server, database, API key or external font service is required.

## Run locally

Use Node 24.11+ within 24.x and npm 11 from the repository root.

```sh
npm ci
npm run dev
```

Open the local address printed by Vite. For the production bundle, run `npm run build` and serve `apps/playground/dist` over HTTP. Use the headers in [vercel.json](../vercel.json) on a static host. The development server uses a local connection for hot reload.

Visit the [documentation portal](https://statcore-studio.vercel.app/docs/v1/) for all 39 method guides. Check the hosted version before comparing it with a local build. In Studio press `/` to focus method search and Enter to open the first match. The active method links to its worked example. Recent analyses can be cleared without reloading. Clearing history leaves the active form and result on screen. Reload to clear the tab state.

## First analysis

1. Start with Welch's t-test. The synthetic two-sided example reports p ≈ 0.03377 and an estimated mean difference of 6.4. Open Details to check hypotheses, assumptions and sample counts.
2. Select Import CSV and paste the example below. Preview and verify the column order. For paired tests, each row must represent the same unit in both groups.
3. Choose significance level and direction before interpreting the results. Click Run analysis. Reset restores the synthetic example.
4. Code provides Python and TypeScript snippets including the selected data. Review sensitive fields before copying or sharing. Studio never executes the snippets.
5. Select **Download Request JSON** for an input file compatible with `statcore run --input FILE`. Requests and Markdown reports can contain all observations.
6. Export saves the current result as JSON or a two-column field/value CSV. Nested fields are JSON. Spreadsheet formula prefixes on non-numeric values are guarded with an apostrophe. Prefer JSON for programmatic use.

```csv
A,B
81,76
85,79
90,83
87,80
92,85
```

**Panduan singkat.** Pilih metode sesuai desain studi. Impor CSV dengan judul kolom unik, lalu periksa urutan A dan B. Untuk data berpasangan, satu baris harus merujuk pada subjek yang sama. Aktifkan *Omit missing values* hanya jika penghapusan data kosong dapat dibenarkan. Periksa jumlah observasi yang terpakai di *Details*. Lihat [contoh interpretasi](tutorial-id.md).

## Supported surface

| Method IDs | Scope in the SDK and Studio |
| --- | --- |
| describe | Mean, quantiles, sample dispersion, shape and missing counts |
| ttest.one, ttest.paired, ttest.welch, ttest.pooled | Mean tests, intervals and standardized differences |
| ztest.one, ztest.two | One or two proportions |
| ci.mean, ci.wilson, ci.median_exact, ci.proportion_exact | Student t mean, Wilson, distribution-free median and exact Clopper–Pearson proportion intervals |
| chisquare, pearson | Contingency counts and paired linear association |
| power.means, power.proportions | Equal-arm planning by normal approximation |
| distribution | Normal and t support cdf, sf, pdf and ppf. Chi-square supports cdf and sf. |
| anova.oneway, anova.welch, anova.posthoc_welch | Classical/Welch ANOVA and Holm-adjusted pairwise comparisons |
| regression.linear, regression.linear_hc3, regression.logistic, regression.probit, regression.poisson | OLS, HC3 robust standard errors, binary logistic/probit and Poisson count regression |
| rank.kruskal, rank.mannwhitney, rank.mannwhitney_exact, rank.wilcoxon, rank.wilcoxon_exact, spearman | Rank tests, exact conditional rank tests and rank association |
| diagnostics.normality, diagnostics.levene, diagnostics.outliers, diagnostics.vif | Normality, equality of dispersion, IQR flags, multicollinearity |
| effect.hedges_g | Standardized mean difference with small-sample correction |
| bootstrap.mean, permutation.mean | Seeded resampling |
| bayes.beta_binomial, adjust.pvalues | Beta–Binomial posterior and multiplicity correction |

See the [registry](../packages/contracts/methods.json), [SDK example](../packages/typescript/README.md) and [assumptions](methods.md). For normal location and scale use the SDK. Studio plots standard normal and Student t curves with numeric alternatives. Binomial, log survival and additional distribution operations remain Python-only. The shared input schema also describes Python options. Consult the registry before dispatching to TypeScript.

## Data and limits

- Upload or paste header-based UTF-8 CSV for sample methods. Use decimal points. Blank cells, NA, NaN and null are missing. Entirely blank lines are skipped. Missing values are rejected by default. Omission removes pairs jointly for paired methods and samples separately for independent tests.
- CSV limits are 5,000,000 bytes, 100,000 data rows, 100 columns and 1,000,000 cells including headers. Each worker has a 10-second budget. Cancel stops the current computation. Base SDK vectors are limited to one million observations per vector in both languages; group comparisons, regression and resampling have smaller method-specific limits. Use safe integer counts and finite numbers.
- The last five analyses live in tab memory. Reload to clear them. Exports and clipboard copies remain on your device. The host receives ordinary requests for the page and its assets. Documentation links open GitHub on request. No analytics or URL-based dataset import is configured.
- The SDK uses double precision, gamma and beta series or continued fractions, and quantile bisection. Distribution df must be positive and at most one million. Extreme scales or tails may underflow or exceed numerical limits. Review warnings. A displayed zero need not imply an impossible event. For sensitive decisions, check the method and compare with the Python reference.

## Reproduce verification

```sh
npm test
npm run build
npm run smoke
python -m pip install ./packages/python jsonschema==4.26.0 playwright==1.62.0
npm run parity
python -m playwright install chromium
npm run e2e
```

Smoke tests install an npm tarball offline into an empty directory, compile a strict consumer and run it. Parity tests compare schema-validated results except runtime provenance. Chromium exercises the built site at widths 320, 375, 768, 860, 1121 and 1440 and blocks requests outside its static file list. CI also runs E2E and keyboard checks using Playwright Firefox and WebKit (run with `STATCORE_BROWSER=firefox npm run e2e` or `STATCORE_BROWSER=webkit npm run e2e` after installing that browser). Playwright WebKit is not a substitute for physical Safari/iOS testing; physical Android/iOS and screen readers remain separate verification.


## Research tools

Open Modeling & groups, Rank methods, or Research methods in the left navigation. Regression accepts one predictor observation per line, with one numeric/binary outcome per observation; CSV import supports choosing an outcome and multiple numeric predictors. Do not include a constant/intercept column. ANOVA and Kruskal–Wallis accept one independent group per line. Resampling exposes repetitions and seed. Bayesian output labels the posterior credible interval. Multiple correction lists original and adjusted p-values. The Details tab exposes the complete diagnostics and assumptions; the Export menu offers a reproducible Markdown report with original inputs and provenance. Review reports for private data before sharing. See [Advanced methods](advanced.md).


## Research Intelligence (1.1)

Version 1.1 adds a design-first method selector, Normal Q–Q plot with point inspection, group-value and IQR plots, Spearman scatterplot, VIF and Holm-adjusted comparison tables, HC3 coefficient inference, and bilingual result interpretation. Research reports include the exact request, complete result, assumptions and version provenance. VIF CSV import selects predictors only; no outcome is needed. See [the method guide](research-intelligence.md) and [reproducible case study](research-case-study.md). Check the hosted Studio version; version 1.0 does not include these additions.
