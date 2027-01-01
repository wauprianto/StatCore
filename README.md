# StatCore

**Statistical inference in Python, TypeScript and your browser.** MIT

> StatCore **1.2.0** is available on [PyPI](https://pypi.org/project/statcore-labs/1.2.0/) and [npm](https://www.npmjs.com/package/@wauprianto/statcore/v/1.2.0). It provides 39 statistical methods, including exact rank inference, distribution-free median and exact binomial intervals, and probit/Poisson regression.

The source version is **1.2.1**, a numerical reliability and security patch. Check the matching [GitHub Release](https://github.com/wauprianto/StatCore/releases), PyPI/npm versions and Studio deployment independently. Install the exact 1.2.1 registry package only when it is available, or use the verified release archive.

[PyPI](https://pypi.org/project/statcore-labs/) · [npm](https://www.npmjs.com/package/@wauprianto/statcore) · [Release notes](docs/releases/v1.2.1.md) · [Open Studio](https://statcore-studio.vercel.app/) · [API reference](https://statcore-studio.vercel.app/docs/v1/) · [Panduan Indonesia](docs/tutorial-id.md)

StatCore runs locally. A single result format carries the estimate, decision, sample counts, diagnostics and backend versions from Python to the command line. The SDK uses NumPy and SciPy. No account or API key is needed.

## Try Studio and TypeScript

Open [Studio](https://statcore-studio.vercel.app/) directly, or from a tagged checkout with Node 24 run `npm ci` then `npm run dev`. Open the local address printed by Vite. Studio 1.2.0 offers 39 methods with synthetic samples or your own CSV, assumption checks, code generation and reproducible exports. Calculations stay in the browser.

Once 1.2.1 is confirmed on npm, install it in a Node 24 ESM project (see [compatibility and supported runtime checks](docs/compatibility.md)):

```sh
npm install @wauprianto/statcore@1.2.1
```

```typescript
import { tTestIndependent } from "@wauprianto/statcore";

const result = tTestIndependent({
  groupA: [81, 85, 90, 87, 92],
  groupB: [76, 79, 83, 80, 85],
});
console.log(result.pValue);
```

[Studio guide and supported operations](docs/studio.md) · [TypeScript SDK guide](packages/typescript/README.md) · [Changelog](CHANGELOG.md)

## Python 1.2.1

Use Python 3.11–3.14 in a virtual environment. Once 1.2.1 is confirmed on PyPI, install the exact package (the distribution name is `statcore-labs`, the import name is `statcore_labs`).

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install statcore-labs==1.2.1
```

For the CLI examples below, use the [reviewed source checkout](https://github.com/wauprianto/StatCore) or download the corresponding example files.

```sh
statcore run --input examples/request.json --locale id --format text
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

- [Research Intelligence (1.1)](docs/research-intelligence.md) · [Palmer Penguins reproducible case study](docs/research-case-study.md)
- [Method guide and assumptions](docs/methods.md) · [Tutorial Bahasa Indonesia](docs/tutorial-id.md)
- [Input contract](packages/contracts/schemas/input-v1.json) · [Result contract](packages/contracts/schemas/result-v1.json) · [Shared method registry](packages/contracts/methods.json)
- [Validation and releases](docs/validation.md) · [Reference cases](tests/fixtures/reference.json)
- [Community quick start (EN/ID)](docs/community.md) · [Teaching notebook](examples/teaching-quickstart.ipynb)
- [Development](CONTRIBUTING.md) · [Security](SECURITY.md) · [MIT license](LICENSE)

## Replay a result

Studio can export a **Request JSON** containing the method and inputs. Replay it with `statcore run --input my.request.json`, Python `run_request` or TypeScript `runRequest`. Keep inputs private. A regular result export does not include the complete request. Check the method assumptions before interpreting results.

- [Compatibility and migration](docs/compatibility.md) · [Python adapter](examples/adapter.py) · [TypeScript adapter](examples/adapter.ts)
- [Governance](GOVERNANCE.md) · [Conduct](CODE_OF_CONDUCT.md) · [Citation](CITATION.cff)
- [Release checklist](docs/release.md) · [Roadmap](docs/roadmap.md) · [How to support StatCore](SUPPORT.md)

All 39 method identifiers share a result contract across the SDKs. Distribution operations differ by runtime. For a fixed version, use a tagged checkout and the verified files on [GitHub Releases](https://github.com/wauprianto/StatCore/releases). See [1.2.1 release verification](docs/releases/v1.2.1.md).
