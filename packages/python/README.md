# StatCore — Python SDK

**Reliable. Explainable. Reproducible.**

[![PyPI version](https://img.shields.io/pypi/v/statcore-labs)](https://pypi.org/project/statcore-labs/)
[![Python 3.11–3.14](https://img.shields.io/badge/Python-3.11%E2%80%933.14-blue)](https://pypi.org/project/statcore-labs/)
[![CI](https://github.com/wauprianto/StatCore/actions/workflows/ci.yml/badge.svg?branch=main)](https://github.com/wauprianto/StatCore/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-green)](https://github.com/wauprianto/StatCore/blob/main/LICENSE)

[Documentation](https://statcore-studio.vercel.app/docs/v1/) · [**Bahasa Indonesia**](https://github.com/wauprianto/StatCore/blob/main/docs/tutorial-id.md) · [Studio](https://statcore-studio.vercel.app/) · [Method guide](https://github.com/wauprianto/StatCore/blob/main/docs/methods.md) · [GitHub](https://github.com/wauprianto/StatCore)

StatCore is an open-source statistical computing toolkit for students, researchers, data scientists and developers. It brings familiar NumPy and SciPy computations into a consistent, explainable interface: estimates, effect sizes, intervals, assumptions, warnings and version provenance come together in structured results.

**Your analysis runs locally.** No account, database or API key is required. Use Python or the command line, or replay supported analyses with the companion [TypeScript SDK](https://www.npmjs.com/package/@wauprianto/statcore) and browser-based Studio.

## Installation

> This source and package target version 1.2.3. At release preparation, the verified public stable version is 1.2.1. Registry publication is a separate decision: verify the exact 1.2.3 release on [PyPI](https://pypi.org/project/statcore-labs/1.2.3/) before using the command below. For source review before publication, use an isolated virtual environment and `python -m pip install ./packages/python` from the reviewed checkout. Historical test counts below refer to 1.2.1.

**StatCore 1.2.3** targets numerical reliability and Studio hardening, retaining all 39 method identifiers, including exact rank inference, exact median/binomial intervals, probit and Poisson regression. See the [versioned release history and assets](https://github.com/wauprianto/StatCore/releases).

Use Python 3.11–3.14 in a virtual environment. When the exact 1.2.3 package is verified on PyPI, install it with the commands below; otherwise use the verified prior version 1.2.1 or the reviewed source. See the [release checklist](https://github.com/wauprianto/StatCore/blob/main/docs/release.md) for the publication and installation gates.

```bash
python -m venv .venv
. .venv/bin/activate
python -m pip install statcore-labs==1.2.3
```

Windows PowerShell: activate with `.venv\Scripts\Activate.ps1`.

The PyPI distribution is **`statcore-labs`**, while the Python import name is **`statcore_labs`**. To reproduce an analysis, pin the exact SDK version recorded in the result's provenance, including `statcore-labs==1.2.3` only for a result actually produced by that version.

## Quick start

Compare two independent groups with Welch's t-test, which does not assume equal group variances.

```python
from statcore_labs import hypothesis

result = hypothesis.ttest_independent(
    group_a=[81, 85, 90, 87, 92],
    group_b=[76, 79, 83, 80, 85],
)

if result["status"] == "ok":
    print(f"p-value: {result['pValue']:.5f}")
    print(result.summary("en"))
    print(result.to_json())
```

The synthetic example gives a difference of **6.4 units**, a two-sided **p ≈ 0.03377** and a 95% confidence interval of approximately **[0.636, 12.164]**. It does not establish independence or causation; inspect the study design before interpreting results. Use `result.summary("id")` for an Indonesian summary.

## Statistical methods

StatCore provides 39 registered method identifiers. All results follow the shared v1 contract.

| Category | Supported methods |
| --- | --- |
| Descriptive statistics | Mean, quantiles, dispersion, shape and missing counts |
| Probability distributions | Normal, Student t, chi-square, binomial; density/mass, CDF, survival, quantiles |
| Hypothesis tests | One-sample, paired, Welch and pooled t-tests; one/two-proportion z-tests; chi-square independence |
| Intervals and association | Mean, Wilson, exact median and Clopper–Pearson intervals, Pearson and Spearman correlations, effect sizes including Hedges' g |
| Regression and group comparisons | OLS, HC3 robust inference, logistic, probit and Poisson regression, classical/Welch ANOVA, Holm-adjusted pairwise Welch comparisons |
| Rank methods | Mann–Whitney and Wilcoxon signed-rank (asymptotic and exact conditional); Kruskal–Wallis (asymptotic) |
| Diagnostics | D'Agostino–Pearson normality, Brown–Forsythe variance test, Tukey IQR flags, VIF |
| Research methods | Seeded bootstrap/permutation, Beta–Binomial Bayesian analysis, multiplicity correction, sample-size planning |

Not every distribution operation is shared across runtimes. Review the [method registry](https://github.com/wauprianto/StatCore/blob/main/packages/contracts/methods.json), [advanced methods](https://github.com/wauprianto/StatCore/blob/main/docs/advanced.md) and [Research Intelligence guide](https://github.com/wauprianto/StatCore/blob/main/docs/research-intelligence.md) for defaults, assumptions and limits.

### Explore data and model results

```python
from statcore_labs import analyze

summary = analyze("describe", values=[1, 2, 3, 4])
print(summary["details"]["iqr"])  # 1.5

fit = analyze(
    "regression.linear_hc3",
    x=[[1, 2], [2, 1], [3, 4], [4, 2], [5, 5], [6, 3]],
    y=[5, 8, 9, 12, 12, 17],
)
if fit["status"] == "ok":
    print(fit["details"]["coefficients"])
```

## A consistent result format

Use the structured result as a dictionary or serialize it to JSON.

| Field | Purpose |
| --- | --- |
| `status` | Successful, invalid or unsupported result |
| `statistic`, `pValue`, `df` | Test statistic, probability and degrees of freedom where applicable |
| `estimate`, `confidenceInterval`, `effectSize` | Estimated effect and uncertainty |
| `decision`, `assumptions`, `warnings` | Decision and interpretation context |
| `sampleSizes`, `details` | Sample counts and method-specific diagnostics |
| `provenance` | SDK and numerical backend versions |

Always check `status` and warnings. Inapplicable or undefined fields are null. Bayesian results label their credible intervals; not every method has a p-value or confidence interval. No automatic method substitution or scientific recommendation is implied.

## Command line and reproducibility

Save the following as `request.json`:

```json
{
  "method": "ttest.welch",
  "params": {
    "group_a": [81, 85, 90, 87, 92],
    "group_b": [76, 79, 83, 80, 85]
  }
}
```

```bash
statcore run --input request.json --locale id --format text
statcore run --input request.json --format json
```

The same request can be exported from [StatCore Studio](https://statcore-studio.vercel.app/) and passed to Python with `run_request`.

```python
from statcore_labs import run_request

request = {
    "method": "ttest.welch",
    "params": {
        "group_a": [81, 85, 90, 87, 92],
        "group_b": [76, 79, 83, 80, 85],
    },
}
result = run_request(request)
print(result["provenance"])
```

Record the input data version or digest, method parameters, missing-data rules, random seeds and exact SDK version alongside the results. Review exported requests and reports for private data before sharing.

## Numerical validation and research quality

StatCore's verification includes independent analytical examples, SciPy references, property tests, frozen R reference values and seeded cross-SDK comparisons. The [1.2.1 verification run](https://github.com/wauprianto/StatCore/actions/runs/53113689936) and [Python CI](https://github.com/wauprianto/StatCore/actions/runs/53113689964) covered **567 cross-runtime cases**, **203 reference and API checks**, 333 Python tests, 81 TypeScript tests per checked Node runtime and all **39 method identifiers**. These are finite checks with documented tolerances, not a claim of correctness for every dataset.

- [Validation methodology](https://github.com/wauprianto/StatCore/blob/main/docs/validation.md)
- [Palmer Penguins reproducible case study](https://github.com/wauprianto/StatCore/blob/main/docs/research-case-study.md)
- [Request schema](https://github.com/wauprianto/StatCore/blob/main/packages/contracts/schemas/input-v1.json) and [result schema](https://github.com/wauprianto/StatCore/blob/main/packages/contracts/schemas/result-v1.json)
- [Releases and checksums](https://github.com/wauprianto/StatCore/releases) and [compatibility policy](https://github.com/wauprianto/StatCore/blob/main/docs/compatibility.md)

Float64 arithmetic, extreme inputs, sampling assumptions and model limitations can affect results. Inspect diagnostics and compare with independent implementations where the scientific decision warrants it.

## Documentation and community

- [Python and CLI documentation](https://github.com/wauprianto/StatCore)
- [Tutorial Bahasa Indonesia](https://github.com/wauprianto/StatCore/blob/main/docs/tutorial-id.md)
- [Changelog](https://github.com/wauprianto/StatCore/blob/main/CHANGELOG.md)
- [Citation](https://github.com/wauprianto/StatCore/blob/main/CITATION.cff)
- [Contributing](https://github.com/wauprianto/StatCore/blob/main/CONTRIBUTING.md) · [Issues](https://github.com/wauprianto/StatCore/issues) · [Security](https://github.com/wauprianto/StatCore/security/policy)

Licensed under the [MIT License](https://github.com/wauprianto/StatCore/blob/main/LICENSE).

[Sponsor Prian on GitHub](https://github.com/sponsors/wauprianto) to help maintain independent numerical checks and bilingual lessons, or [contribute a reproducible test](https://github.com/wauprianto/StatCore/blob/main/SUPPORT.md).
