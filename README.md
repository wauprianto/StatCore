# StatCore

**Statistical inference in Python, TypeScript and your browser.** Advanced beta · MIT

StatCore runs locally. A single result format carries the estimate, decision, sample counts, diagnostics and backend versions from Python to the command line. The SDK uses NumPy and SciPy. No account or API key is needed.

## Try Studio and TypeScript

From the repository root with Node 24, run `npm ci` then `npm run dev`. Open the local address printed by Vite. Explore 25 methods with synthetic samples or your own CSV, inspect assumptions, generate code and export JSON or CSV. Calculations stay in the browser.

[Studio guide and supported operations](docs/studio.md) · [TypeScript SDK 0.3.0-beta.1](packages/typescript/README.md) · [Changelog](CHANGELOG.md)

## Python advanced beta 0.3.0b1

From a checkout of this repository, use Python 3.11+ in a virtual environment. The distribution name is provisional. Install from the local directory.

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install ./packages/python
statcore describe --csv examples/sample.csv --column value --format json
statcore test welch --input examples/welch.json --alpha 0.05 --format text --locale id
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`.

```python
from statcore_labs import hypothesis

result = hypothesis.ttest_independent([81, 85, 90, 87, 92], [76, 79, 83, 80, 85])
print(result.summary("id"))
print(result.to_json())
```

The synthetic groups differ by 6.4 units (A minus B). Welch's two-sided p-value is approximately 0.03377 with a 95% CI from 0.636 to 12.164. Interpretation depends on the study design. The sample alone cannot establish independence or causation.

## Explore

- [Method guide and assumptions](docs/methods.md) · [Tutorial Bahasa Indonesia](docs/tutorial-id.md)
- [Input contract](packages/contracts/schemas/input-v1.json) · [Result contract](packages/contracts/schemas/result-v1.json) · [Shared method registry](packages/contracts/methods.json)
- [Validation and releases](docs/validation.md) · [Reference cases](tests/fixtures/reference.json)
- [Development](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT license](LICENSE)

V3 adds multiple linear and binary logistic regression, classical and Welch ANOVA, three rank methods, bootstrap and permutation inference, a Beta–Binomial posterior and multiplicity correction. The 25 method identifiers share the same result contract across both runtimes, with a documented subset of distribution operations. Stable public APIs and package publication remain V4 work. The preview API may change. There is no automatic publication to a registry.
