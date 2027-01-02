# Changelog

## 1.2.3 · Release verification repair (2027-01-02)

[Release notes and verification record](docs/releases/v1.2.3.md). Preserve the 1.2.2 statistical algorithms and all supported method IDs; verify successful CLI calls exit 0 and expected invalid results exit 2. Reject malformed JSON, inconsistent status/exit codes and unrelated process failures. Exercise the exact installed wheel and source archive in CI, including nine boundary cases, before distribution. The original TestPyPI, PyPI, npm and signed bundle checks are recorded in the release notes.

## 1.2.2 · Numerical reliability and Studio hardening (GitHub and TestPyPI only)

[Historical status and evidence](docs/releases/v1.2.2.md). The signed GitHub assets and TestPyPI files matched. The hosted verifier rejected an expected CLI exit code, so the production registries and Studio were held. Preserve this tag and artifacts rather than replacing them.

## 1.2.1 · Numerical reliability and security (2027-01-01)

[Release evidence](docs/releases/v1.2.1.md) · [GitHub release](https://github.com/wauprianto/StatCore/releases/tag/v1.2.1) · [PyPI](https://pypi.org/project/statcore-labs/1.2.1/) · [npm](https://www.npmjs.com/package/@wauprianto/statcore/v/1.2.1)

- Preserve small TypeScript probit likelihood terms using a stable normal-tail complement; validate finite near-separated fits and extreme residuals against independent SciPy score roots.
- Extend cross-SDK boundary checks for exact ranks, analytic tails, near-dependent regression designs and Poisson limitations.
- Add Node LTS engine metadata and test the same ESM archive at Node 22.12.0, current 22.x, 24.11.0 and current 24.x; clarify browser coverage and remaining physical-device checks.
- Preserve the blocking local CodeQL gate and add scoped dashboard uploads for trusted upstream runs. Refresh SHA-pinned checkout and artifact actions to their reviewed Node 24 releases.
- Keep all 39 methods, request defaults and v1 schemas. GitHub release, registry publication and Studio deployment are separately authorized.

## 1.2.0 · Exact Inference & Generalized Linear Models (2026-12-31)

- Add exact conditional Mann–Whitney and Wilcoxon signed-rank, distribution-free median CI and exact Clopper–Pearson proportion CI.
- Add probit and Poisson regression with maximum likelihood, diagnostics and explicit unsupported-input limits.
- Extend both SDKs, the shared registry, browser Studio and reference suites; preserve all 33 previous methods and wire schema v1.
- Harden Python registry availability checks after a verified upload without repeating publication.

## 1.1.3 · Numerical reliability and accessibility

- Preserve split mean contrasts before rounding in t tests, ANOVA, Hedges g and post-hoc comparisons; compute ratios from scaled standard deviations.
- Handle extreme dispersion without inventing zero variance; explicitly reject unrepresentable requested variance fields. Preserve shifted quartile differences, median-based Levene computations, and seeded bootstrap standard errors.
- Enforce common base vector resource limits, add regression references and re-run prior method tests. Keep 33 method IDs and v1 schemas.
- Improve Studio accessibility and community onboarding, introduce a bilingual teaching notebook and contribution guide.

## 1.1.2 · Package documentation and metadata

- Replace the short Python package description with a full PyPI-friendly introduction, badges, method overview, verified examples, CLI replay, provenance, numerical validation and community links.
- Clarify Python package metadata, supported interpreter versions and project links. Keep the Python, TypeScript and Studio versions aligned.
- Preserve the 1.1.1 numerical methods, defaults, dependencies, and v1 request/result schemas.

## 1.1.1 · Numerical fixes for both SDKs

- Correct repeated decimal samples in descriptive statistics, mean intervals, t tests, Pearson correlation and one-way ANOVA. Constant groups no longer acquire artificial within-group variation.
- Improve summation and centering for mixed magnitudes and large offsets. Evaluate Pearson tails using normalized vector distances near perfect correlation.
- Reject non-boolean `equalVar` in JavaScript and align scientific notation in null hypotheses with Python.
- Check both SDKs against the same frozen references, including the Palmer Penguins R results, during `npm run parity`.

## 1.1.0 · Research Intelligence

- Add cross-language diagnostics: normality (D’Agostino–Pearson), Brown–Forsythe variance test, Tukey IQR flags and multicollinearity (VIF).
- Add Spearman association, Hedges’ g, Holm-adjusted pairwise Welch comparisons and HC3 ordinary least squares inference.
- Extend the local Studio with method guidance, research reporting and research visualizations.
- Keep the existing v1 wire contract and the 25 baseline methods; new features extend the existing contract.

## 1.0.0 · Stable

- Release both SDKs and the CLI with a shared version and the existing v1 wire format. Preserve all 25 method identifiers, the numerical algorithms and the candidate's statistical defaults.
- Provide [download and verification instructions](docs/releases/v1.0.0.md), reference calculations and component inventories for the release archives.
- Check Studio with TypeScript 7.1, Vite 8 and Vite's browser declarations, and refresh the pinned Node and Python setup actions. Run a CodeQL review for each language before release.
- Keep the GitHub Sponsors proposal separate from the software release.

## V4 · 1.0.0-rc.1 · release candidate

- Preserve the V3 JSON schemas and 25 method IDs. Generate typed requests and defaults from the registry.
- Replay exported requests through Python, TypeScript and the CLI. Add explicit local input adapters.
- Add searchable method docs, synthetic examples, Studio search, history clearing and request export. Fix the Wilcoxon pair count and normalize missing-parameter errors.
- Verify package installations, run example checks, produce CycloneDX inventories and gate manual registry jobs.
- Add governance, community templates, citation metadata and a compatibility policy. No registry or sponsorship activation.

## V3 · Advanced Statistical Intelligence (0.3.0 beta)

- Added 11 shared methods: two regression models, two ANOVA tests, three rank tests, bootstrap, permutation, Beta–Binomial, and p-value adjustment.
- Studio adds advanced forms, regression CSV mapping, residual plots, group means, posterior intervals, coefficient/adjusted p-value tables and reproducible Markdown reports.
- Added independent reference tests, randomized Python–TypeScript parity, validation for rank deficiency, model non-convergence and degenerate samples, plus reproducible synthetic benchmarks.
- No account, server, registry publication or private application dependencies.

## V2 · Studio and TypeScript 0.2.0-beta.1

- Added ESM and declarations, shared result provenance and a distribution capability matrix.
- Added local analysis in a browser worker, CSV mapping, plots, code examples and exports.
- Added cross-runtime validation, Chromium tests and an offline SDK installation check. Python remains at 0.1.0a1.

## 0.1.0a1 · Python preview

- Added a Python SDK and CLI covering 14 method identifiers with JSON Schema v1.
- Added English and Indonesian summaries, synthetic data and a worked Welch tutorial.
- Added method fixtures, independent numerical checks, build verification, tracked-file scanning and dependency audit.
- Registry distribution is pending. Install the preview from the source tree.
