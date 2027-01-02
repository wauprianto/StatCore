# StatCore

**Run a statistical analysis in your browser, then reproduce it in Python or TypeScript.**

[![PyPI](https://img.shields.io/pypi/v/statcore-labs)](https://pypi.org/project/statcore-labs/)
[![npm](https://img.shields.io/npm/v/%40wauprianto%2Fstatcore)](https://www.npmjs.com/package/@wauprianto/statcore)
[![Verify StatCore](https://github.com/wauprianto/StatCore/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/wauprianto/StatCore/actions/workflows/ci.yml)
[![MIT license](https://img.shields.io/badge/license-MIT-16826c)](LICENSE)
[![Sponsor Prian](https://img.shields.io/badge/Sponsor-%40wauprianto-bf3989)](https://github.com/sponsors/wauprianto)

[Try a worked example](https://statcore-studio.vercel.app/#ttest.welch) · [API reference](https://statcore-studio.vercel.app/docs/v1/) · [Panduan Indonesia](docs/tutorial-id.md) · [Support the project](SUPPORT.md)

StatCore pairs each estimate with the information needed to interpret it, including uncertainty, assumptions, warnings and software versions. Studio runs locally in your browser. Use the same request in a script or a teaching notebook without an account or API key.

**[Version 1.2.1](https://github.com/wauprianto/StatCore/releases/tag/v1.2.1)** fixes a TypeScript probit regression issue that could round small residuals to zero. It preserves all **39 method IDs** and the v1 request and result formats. If you fitted a nearly separated binary response, [check the upgrade notes](docs/compatibility.md).

## Reproduce one analysis

Do two independent groups have different means? Start with ten synthetic scores and a two-sided Welch test. [Open the example in Studio](https://statcore-studio.vercel.app/#ttest.welch), or run either example below.

| Quantity | Expected result |
| --- | ---: |
| Mean of A / mean of B | 87.0 / 80.6 |
| Difference, A − B | 6.4 |
| 95% confidence interval for the difference | 0.636 to 12.164 |
| Two-sided p-value | 0.03377 |

The interval excludes zero but spans a wide range of effects. With five scores per group, check the sampling design, independence and distribution of each group before drawing conclusions. The example cannot establish causality.

### Python and command line

Use Python 3.11–3.14 in a virtual environment. Install [`statcore-labs`](https://pypi.org/project/statcore-labs/1.2.1/) from PyPI and import it as `statcore_labs`.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install statcore-labs==1.2.1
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

Install the [ESM package](https://www.npmjs.com/package/@wauprianto/statcore/v/1.2.1) on Node 22.12+ within 22.x or 24.11+ within 24.x. It includes TypeScript declarations and has no runtime dependencies.

```sh
npm install @wauprianto/statcore@1.2.1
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

From a [v1.2.1 checkout](https://github.com/wauprianto/StatCore/tree/v1.2.1), these commands use the included [request](examples/request.json), [CSV](examples/sample.csv) and [parameter file](examples/welch.json).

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

## Evidence behind 1.2.1

The [cross-runtime run](https://github.com/wauprianto/StatCore/actions/runs/53113689936) compared **567 cases** and ran **203 reference and API checks** across 39 methods. Agreement between implementations can miss a shared error. The [reference suite](docs/validation.md) also compares against analytical results, SciPy and frozen R values. Its tolerances and finite examples define what was checked.

For a concrete example, the [Palmer Penguins analysis](docs/research-case-study.md) documents why 342 of 344 observations were used and how to check the reported estimates. Inspect the [fixtures](tests/fixtures/reference.json), [Python CI](https://github.com/wauprianto/StatCore/actions/runs/53113689964) or [release evidence](docs/releases/v1.2.1.md) to reproduce the checks.

## Support StatCore

A rounded result can hide a small numerical error. The 1.2.1 probit fix shows why the project needs independent reference calculations and tests that preserve tiny, meaningful differences. [Sponsor Prian on GitHub](https://github.com/sponsors/wauprianto) to help maintain these checks, accessible browser tools and English–Indonesian teaching materials.

[See the work sponsorship can support](SUPPORT.md) · [Contribute a test or translation](CONTRIBUTING.md) · [Cite StatCore](CITATION.cff) · [Roadmap](docs/roadmap.md)

[Changelog](CHANGELOG.md) · [Release process](docs/release.md) · [Governance](GOVERNANCE.md) · [Code of conduct](CODE_OF_CONDUCT.md) · [Security](SECURITY.md) · [MIT license](LICENSE)
