<p align="center">
  <a href="https://github.com/sponsors/wauprianto"><img src="docs/assets/readme/sponsor.svg" width="228" alt="Sponsor @wauprianto on GitHub Sponsors"></a>
</p>

<p align="center">
  <img src="docs/assets/readme/banner.svg" width="100%" alt="StatCore · One test, two SDKs. Reproduce the result.">
</p>

<p align="center">
  <strong><a href="https://statcore-studio.vercel.app/">Studio</a> · <a href="https://statcore-studio.vercel.app/docs/v1/">API</a> · <a href="https://pypi.org/project/statcore-labs/">PyPI</a> · <a href="https://www.npmjs.com/package/@wauprianto/statcore">npm</a> · <a href="docs/tutorial-id.md">Bahasa Indonesia</a></strong><br>
  <a href="#interactive-demo">Demo</a> · <a href="#project-impact">Impact</a> · <a href="#real-world-use-cases">Use cases</a> · <a href="#development-roadmap">Roadmap</a> · <a href="#sponsor-wall">Sponsors</a>
</p>

<p align="center">
  <a href="https://github.com/wauprianto/StatCore/actions/workflows/ci.yml"><img src="https://github.com/wauprianto/StatCore/actions/workflows/ci.yml/badge.svg?branch=main" alt="GitHub Actions · main" height="20"></a>
  <a href="https://github.com/wauprianto/StatCore/releases/tag/v1.2.3"><img src="docs/assets/readme/tag-release.svg" alt="Release v1.2.3" height="20"></a>
  <a href="https://doi.org/10.5281/zenodo.25894081"><img src="https://zenodo.org/badge/DOI/10.5281/zenodo.25894081.svg" alt="Zenodo DOI 10.5281/zenodo.25894081 (v1.2.3)" height="20"></a>
  <a href="LICENSE"><img src="docs/assets/readme/tag-license.svg" alt="License MIT" height="20"></a>
</p>

**StatCore** lets you run a statistical test in your browser and reproduce it in Python or TypeScript. A single request keeps the method, data and settings together.

> **Published stable: 1.2.3.** [GitHub release](https://github.com/wauprianto/StatCore/releases/tag/v1.2.3) · [PyPI](https://pypi.org/project/statcore-labs/1.2.3/) · [npm](https://www.npmjs.com/package/@wauprianto/statcore/v/1.2.3) · [verification record](docs/releases/v1.2.3.md). The [Zenodo DOI for 1.2.3](https://doi.org/10.5281/zenodo.25894081) archives the exact release source; the 1.2.1 DOI remains valid for its own version. Studio reports the exact SDK version in result provenance; confirm it when reproducing an analysis.

## Interactive demo

> [**Open the Welch test in Studio**](https://statcore-studio.vercel.app/#ttest.welch) and select **Run analysis**. With ten synthetic scores, the mean difference is **6.4** and the two-sided p-value is **0.03377**.
>
> Change the last score in **Group A** from `92` to `87` and run it again. The difference falls to **5.4**. Select **Reset** to restore the [original inputs](examples/request.json).

## Project impact

<p align="center">
  <picture>
    <source media="(max-width: 640px)" srcset="docs/assets/readme/metrics-mobile.svg">
    <img src="docs/assets/readme/metrics.svg" width="100%" alt="39 Method IDs, 583 Parity cases, 203 Reference & API, 548 Python tests">
  </picture>
</p>

**A small residual can change a model check.** In some nearly separated probit fits, TypeScript rounded tiny residuals to zero. [Version 1.2.1](docs/releases/v1.2.1.md) preserves these differences and checks them against independent SciPy calculations. If you fitted one of these models, [review the upgrade notes](docs/compatibility.md).

The figures above come from the [1.2.3 Python and TypeScript comparisons](https://github.com/wauprianto/StatCore/actions/runs/53274899313) and [Python tests](https://github.com/wauprianto/StatCore/actions/runs/53274899368).

## Run it your way

[conda-forge submission](docs/conda-forge.md) is in upstream review; PyPI and npm are the verified package registries.

**Native R SDK (0.3.0 candidate):** [install from source and review the complete 39-method catalog](packages/r/README.md). This candidate shares the result vocabulary with Python and TypeScript but has its own version and is not yet published on CRAN. See the [phase-3 validation record](docs/r-sdk-phase3-validation.md) and [CRAN readiness plan](docs/cran-submission.md).

**Experimental Rust engine (0.1.0-alpha.1 candidate):** [native source prototype](packages/rust/README.md) for descriptive moments, Pearson coefficient and Welch statistic components, not full statistical inference or a 39-method SDK. See the [numerical validation, local benchmark and crates.io readiness](docs/rust-engine.md). Not published to crates.io.

<p align="center">
  <a href="packages/python/README.md"><img src="docs/assets/readme/tool-py.svg" alt="Python" width="62"></a>
  <a href="packages/typescript/README.md"><img src="docs/assets/readme/tool-ts.svg" alt="TypeScript" width="62"></a>
  <a href="docs/community.md"><img src="docs/assets/readme/tool-term.svg" alt="CLI" width="62"></a>
  <a href="https://statcore-studio.vercel.app/"><img src="docs/assets/readme/tool-web.svg" alt="Studio" width="62"></a>
</p>

[**Support StatCore**](SUPPORT.md) to help maintain independent numerical checks and bilingual lessons, or [contribute a test](CONTRIBUTING.md).

## Real-world use cases

- **Field research.** Do penguins with longer flippers tend to weigh more? The [Palmer Penguins study](docs/research-case-study.md) retains 342 of 344 observations across three species. Among the 151 Adelie penguins, Spearman’s ρ is **0.47549**. [Reproduce the analysis](examples/research-penguins.py) and [check it in R](examples/research-penguins-reference.R).
- **Teaching statistics.** Ask students to explain why a difference of 6.4 points can still have a wide confidence interval. The [English and Indonesian notebook](examples/teaching-quickstart.ipynb) uses synthetic scores so the class can share the full request.
- **Reviewing a report.** [Export a Studio request](#take-a-result-from-studio-to-a-script) and rerun it in another language. Check whether group order, missing values and software versions explain a discrepancy.

## Reproduce one analysis

Run the [original two-sided Welch test](#interactive-demo) in either SDK. Compare the confidence interval as well as the p-value.

| Quantity | Expected result |
| --- | ---: |
| Mean of A / mean of B | 87.0 / 80.6 |
| Difference, A − B | 6.4 |
| 95% confidence interval for the difference | 0.636 to 12.164 |
| Two-sided p-value | 0.03377 |

The interval excludes zero but spans a wide range of effects. With five scores per group, check the sampling design, independence and distribution of each group before drawing conclusions. The example cannot establish causality.

### Python and command line

Use Python 3.11–3.14 in a virtual environment. Install [`statcore-labs`](https://pypi.org/project/statcore-labs/1.2.3/) from PyPI and import it as `statcore_labs`.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install statcore-labs==1.2.3
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`.

```python
from statcore_labs import hypothesis

result = hypothesis.ttest_independent([81, 85, 90, 87, 92], [76, 79, 83, 80, 85])
if result["status"] != "ok":
    raise ValueError(result["error"])
print(result.summary("en"))  # Use "id" for Bahasa Indonesia
print(result["provenance"])
```

### TypeScript and JavaScript

Install the [ESM package](https://www.npmjs.com/package/@wauprianto/statcore/v/1.2.3) on Node 22.12+ within 22.x or 24.11+ within 24.x. It includes TypeScript declarations and has no runtime dependencies.

```sh
npm install @wauprianto/statcore@1.2.3
```

```typescript
import { tTestIndependent } from "@wauprianto/statcore";

const result = tTestIndependent({
  groupA: [81, 85, 90, 87, 92],
  groupB: [76, 79, 83, 80, 85],
});
if (result.status !== "ok") throw Error(result.error?.code);
console.log(result.estimate, result.confidenceInterval, result.pValue);
```

### Take a result from Studio to a script

1. In Studio, choose **Export → Download Request JSON**. Keep this file private because it contains the original observations. The regular result JSON alone cannot replay the analysis.
2. Save the request as `my.request.json` and run `statcore run --input my.request.json --locale id --format text`. In a script, pass the parsed JSON to Python `run_request` or TypeScript `runRequest`.
3. Compare the method, group order, sample counts, interval, warnings and SDK version. Save the input, settings and version together. See the [bilingual walkthrough](docs/community.md).

From a [v1.2.3 checkout](https://github.com/wauprianto/StatCore/tree/v1.2.3), these commands use the included [request](examples/request.json), [CSV](examples/sample.csv) and [parameter file](examples/welch.json).

```sh
statcore run --input examples/request.json --locale id --format text
statcore describe --csv examples/sample.csv --column value --format json
statcore test welch --input examples/welch.json --alpha 0.05 --format text --locale id
```

## Choose a method or check a result

| I want to… | Start here |
| --- | --- |
| Estimate an effect or compare groups | [Tests, intervals and assumptions](docs/methods.md) · [ANOVA, rank tests and resampling](docs/advanced.md) |
| Review a regression or diagnose a model | [Diagnostics and robust inference](docs/research-intelligence.md) · [Probit and Poisson](docs/methods.md#exact-inference-and-generalized-linear-models-120) |
| Teach with a real dataset | [Palmer Penguins case study](docs/research-case-study.md) · [Bilingual notebook](examples/teaching-quickstart.ipynb) |
| Integrate the engine | [Python](packages/python/README.md) · [TypeScript](packages/typescript/README.md) · [Studio setup](docs/studio.md) · [Python adapter](examples/adapter.py) · [TypeScript adapter](examples/adapter.ts) |
| Check a request or result | [Method registry](packages/contracts/methods.json) · [Input schema](packages/contracts/schemas/input-v1.json) · [Result schema](packages/contracts/schemas/result-v1.json) |

Both SDKs recognize the same method IDs. Distribution operations vary by runtime. For example, binomial calculations and log survival require Python. Check the [runtime matrix](docs/studio.md#supported-surface) before sharing requests.

## Evidence behind 1.2.3

The [cross-runtime run](https://github.com/wauprianto/StatCore/actions/runs/53274899313) compared **583 cases** and ran **203 reference and API checks** across 39 methods. Agreement between implementations can miss a shared error. The [reference suite](docs/validation.md) also compares against analytical results, SciPy and frozen R values. Its tolerances and finite examples define what was checked.

For a concrete example, the [Palmer Penguins analysis](docs/research-case-study.md) documents why 342 of 344 observations were used and how to check the reported estimates. Inspect the [fixtures](tests/fixtures/reference.json), [Python CI](https://github.com/wauprianto/StatCore/actions/runs/53274899368) or [release evidence](docs/releases/v1.2.3.md) to reproduce the checks.

## Cite StatCore

For an analysis run with version **1.2.3**, cite [DOI 10.5281/zenodo.25894081](https://doi.org/10.5281/zenodo.25894081); for 1.2.1 use [its version-specific DOI](https://doi.org/10.5281/zenodo.25890500). The [all-versions DOI](https://doi.org/10.5281/zenodo.25890499) identifies the project across releases, not one fixed revision. Record the SDK version and retain the request and result together. See [citation metadata](CITATION.cff) and [archive verification](docs/zenodo.md).

## Development roadmap

The [maintenance roadmap](docs/roadmap.md) sets priorities for review. Dates depend on contributor availability.

- **Numerical checks.** Add independent answers for extreme probabilities and nearly singular regression fits to the [reference suite](docs/validation.md).
- **Studio accessibility.** Expand [keyboard and browser tests](docs/studio.md#reproduce-verification) and check more workflows on Apple Silicon.
- **Teaching.** Add [bilingual lessons](docs/community.md) that show how assumptions and missing observations affect a result.

## Sponsor wall

[**Sponsor StatCore’s maintainer**](https://github.com/sponsors/wauprianto) to help fund independent numerical checks, accessible browser tools and bilingual lessons. We list a partner’s name or logo here only after the partnership is confirmed and the partner approves public recognition.

<!-- Add confirmed, approved sponsor links and logos here. -->

### Support StatCore

[See the work sponsorship can support](SUPPORT.md) · [Contribute a test or translation](CONTRIBUTING.md) · [Cite StatCore](CITATION.cff)

[Changelog](CHANGELOG.md) · [Release process](docs/release.md) · [Governance](GOVERNANCE.md) · [Code of conduct](CODE_OF_CONDUCT.md) · [Security](SECURITY.md) · [MIT license](LICENSE)
