# API v1 compatibility and migration

This guide covers published [StatCore 1.2.3](releases/v1.2.3.md) and earlier versions. The JSON schema version remains `1.0`; record the exact package version separately in result provenance.

| Consumer | Target | Verification |
| --- | --- | --- |
| Python SDK and CLI | CPython 3.11–3.14 | Linux tests, pinned 3.12 reference environment and clean wheel/sdist installs |
| macOS 15 (Intel) and Windows | CPython 3.12 | CLI replay and adapter smoke test |
| TypeScript SDK | Node 22.12+ (22.x) or 24.11+ (24.x), ESM, TypeScript 7.1 | [Release CI](https://github.com/wauprianto/StatCore/actions/runs/53274899313) executed the JS suite and installed the same clean archive at both LTS floors and current 22.x/24.x; the original 1.2.0 archive was verified with Node 24. |
| Studio and docs | Modern browser with modules, workers and structured data | Playwright Chromium at six viewport widths; separate Firefox and WebKit E2E/keyboard checks. WebKit is not proof of Safari on physical Apple devices. Assistive technologies and physical devices still require separate checks. |

For a separate Apple Silicon check, run **Verify StatCore** manually on the same revision with `apple_silicon` selected. The default macOS job checks Intel only.

## Updating from 1.2.1 to 1.2.3

1.2.3 retains all 39 method identifiers and v1 schemas. It carries forward the 1.2.2 numerical stability and input-handling fixes and corrects the release verification process. Previously affected results may need correction or explicit failure; review the [release notes](releases/v1.2.3.md) and rerun analyses. The 1.2.1 archive and DOI are not the source of 1.2.3 results; cite [the version-specific 1.2.3 archive](https://doi.org/10.5281/zenodo.25894081).

## Updating from 1.2.0 to 1.2.1

Version 1.2.1 keeps all 39 identifiers and the v1 wire schema. TypeScript probit now preserves the small normal-tail likelihood and nonzero deviance residuals of well-classified observations. Rerun affected near-separated binary fits with the updated SDK. The Python likelihood already used a stable log CDF; no change to its method is required. The patch does not extend the documented finite-solution constraints.

## Updating from 1.1.3

Version 1.2.0 adds six method IDs while preserving the 33 existing methods, defaults and v1 wire schema. Consumers hard-coding method enumerations should accept additional values. No change to stored requests is required. The exact tests are distinct method IDs; asymptotic tests are not automatically substituted.

## Updating from 1.1.2

The [1.1.3 numerical reliability patch](releases/v1.1.3.md) preserves the 33 method IDs, defaults, and v1 schema. It changes incorrect results at large offsets and extreme scales; rerun affected analyses. Base sample vectors larger than one million entries now return `RESOURCE_LIMIT` in Python as in TypeScript. Methods requiring an unrepresentable variance fail explicitly with `INVALID_INPUT_OR_RANGE`. A finite but rounded confidence bound may produce `INTERVAL_ROUNDED_TO_ESTIMATE`. Code that interpreted a result without checking its status must be updated.

## Updating from 1.1.1

The [1.1.2 patch](releases/v1.1.2.md) refreshes package documentation and metadata. All 33 method identifiers, numerical algorithms, defaults, dependencies and v1 schemas are unchanged. Both SDKs and Studio used version 1.1.2 for that release.

## Updating from 1.1.0

The [1.1.1 patch](releases/v1.1.1.md) keeps all 33 method IDs and both v1 schemas. No data migration is needed. Rerun analyses that depend on constant groups, cancellation, large offsets or nearly perfect Pearson correlations. A previously reported test result may now carry `DEGENERATE_VARIANCE`. Check `status` before reading the statistic or p-value.

For the JavaScript helper `tTestIndependent`, use the boolean `equalVar: false` for Welch or `equalVar: true` for pooled variance. Passing a string such as `"false"` now returns `INVALID_PARAMETERS`. Compare structured results by error code and numeric fields because hypothesis labels can change.

## Moving from 0.3

Existing calls to `analyze`, direct Python functions, `describe`, `tTestIndependent`, `statcore test` and `statcore describe` continue to work. Existing results retain their shape. There is no migration of user data. Version 1.0 adds the following interfaces.

- [Request schema](../packages/contracts/schemas/input-v1.json) wraps the method ID and its parameter object. For CLI `run`, pass that whole file. For CLI `test`, pass just its parameters. For example, compare [this request](../examples/request.json) to [its parameters](../examples/welch.json) with the default α = 0.05.
- `run_request` and `runRequest` return the [standard result](../packages/contracts/schemas/result-v1.json). Inspect status first. An invalid envelope returns `INVALID_INPUT_OR_RANGE`. An unknown method returns `UNSUPPORTED_METHOD`. TypeScript now rejects missing required names before computation, matching Python. Select logic by error code instead of wording.
- `AnalysisRequest` is a generated TypeScript union for the shared subset. Shape checks cannot establish numerical validity. Consult the [registry](../packages/contracts/methods.json) for defaults and distribution operations. Python also has binomial and log survival. A Python-only request cannot be replayed in Studio.
- [Python](../examples/adapter.py) and [TypeScript](../examples/adapter.ts) adapters transform domain-specific rows into a built-in request. Only pass reviewed local functions. They run with the caller's permissions and exceptions propagate. Keep the converter revision together with the input for reproducibility. JSON cannot register or fetch code.
- JSON results include decisions, hypotheses, assumptions, error codes and runtime provenance. Save input and exact SDK versions independently. Never equate a rounded p-value with the comparison at full precision.

## Native R candidate compatibility

The [R 0.3.0 development package](../packages/r/README.md) implements 39 of 39
1.2.3 method identifiers and returns structured results. The
result schema accepts an additional R provenance variant without removing
the Python or TypeScript variants. R provenance records its own SDK version,
runtime version and reference contract SDK; these versions must not be
treated as interchangeable. Unsupported methods return an explicit error.

Native R requires no Python or Node.js runtime during ordinary use. The
cross-SDK development checks intentionally install all three engines.
The R distribution operation surface matches Python rather than the smaller
TypeScript subset; binomial, log survival and chi-square PDF/PPF requests
are validated on R/Python only. Documented inherited subnormal tail divergence
does not imply that zero and nonzero p-values are interchangeable.
See the [phase-3 validation record](r-sdk-phase3-validation.md).
The separate R distribution is not on CRAN yet; see the
[publication checklist](cran-submission.md).

## Change policy

After 1.0, patches fix defects and document numerical changes. Minor releases may add methods and optional capabilities. Renaming public exports, changing required fields, changing a default estimand or removing a method requires a major version. The public surface consists of the documented SDK exports, CLI commands, registry semantics and v1 request and result schemas. Helper modules, UI layout and wording may evolve.

Before removal, announce a replacement in the changelog, document a migration example and keep the old interface for at least two minor releases through the rest of its major line. Security corrections may require immediate restriction with a published explanation. Current fixtures check the previous schemas, registry defaults, categorical decisions and numerical tolerances. Review any change to frozen snapshots with a compatibility note. Never loosen a test simply to ship a release.
