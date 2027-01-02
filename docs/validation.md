# Validation and release notes

Reference cases are synthetic and deterministic. For t with 1 df, use the Cauchy law. For t with 2 df the two-sided tail is 1−|t|/√(2+t²). For Welch the test integrates the t density with mpmath at 40 decimal digits and verifies the tails at both CI endpoints. For Wilson with zero successes, the upper limit is z²/(n+z²). The two z tests and the 2×2 table share z²=4, giving a normal two-sided tail of about 0.0455003. Pearson uses centered orthogonal vectors. Planning cases use the documented equal-arm formula. Other tests include SciPy comparisons for unequal sample sizes, both variance choices and three alternatives, stdlib NormalDist and erfc, and Hypothesis invariants.

For ordinary golden cases compare with pytest.approx using relative 1e-8 or absolute 1e-12. Use strict relative checks for small nonzero tails. CI requires at least 90% statement and 85% branch coverage. Validate the JSON Schema and regenerate the manifest on changes. These checks cannot establish correctness for every input. [Studio verification](studio.md#reproduce-verification) adds seeded comparisons against Python and tests the shared distribution subset.

The CI workflow runs tests on Linux and builds a wheel and sdist. It verifies each distribution in a separate virtual environment. The [release checklist](release.md) describes version-specific authorization, TestPyPI check, independent OIDC jobs and post-publication checks. The release workflows are version-specific. Keep credentials out of source.

Reference lock targets Linux Python 3.12. Direct requirements for additional Python versions are maintained separately. Review advisory reports for those resolutions too. Windows and macOS have a focused import, adapter and CLI smoke job on Python 3.12. They do not run the entire Linux matrix.


The suite includes numerical comparison to SciPy for group and rank inference, NumPy least squares/SciPy root solving for regression, exact/analytic and SciPy references for resampling and Beta posteriors, negative/degenerate cases, and seeded cross-runtime full-envelope parity. `scripts/benchmark_v3.py` measures synthetic workloads without network requests. The Studio tests also cover regression CSV mapping, reproducible Markdown export and credible-interval/multiplicity labels.

## Cross-runtime reference checks

From the repository root, install the Python package and development dependencies in a virtual environment. With Node 24, run `npm ci`, `npm run sdk` and `npm run parity`. The last command runs both the seeded comparison and the [reference suite](../scripts/reference_parity.py). The latter also runs independently with `python scripts/reference_parity.py`. To check installed archives, use a Python environment containing the wheel and jsonschema, and set `STATCORE_NODE_PROJECT` to a consumer directory with the npm package installed. Leave the source directory off PYTHONPATH when testing the wheel.

Both runtimes receive identical JSON. Check public method names, direct calls, request replay, adapters, required parameters, unknown parameters, SDK version and result schema. The [shared fixtures](../tests/fixtures/reference.json) cover all 39 methods. The [Penguins example](../examples/research-penguins.py) verifies the CSV digest and constructs nine requests from the same 342 complete records. Each runtime is checked separately against [23 frozen R values](../tests/fixtures/penguins-r-reference.json) and against the other runtime. Running these checks does not require R. The [R script](../examples/research-penguins-reference.R) documents the independent calculations.

Use relative tolerance 1e-8 and absolute tolerance 1e-12. P-values, adjusted p-values, variance, sample SD and distribution values below 1e-10 use zero absolute tolerance. Compare categories and error codes exactly. Runtime-specific provenance fields may differ. The distribution operations available only in Python remain outside the shared API.

Boundary cases include constant decimal data, cancellation, large offsets, directional tests and exact or nearly perfect correlation. For three observations with x = (−1, 0, 1) and y = (−1, ε, 1), the two-sided Pearson p-value is 2 atan(|ε|/√3)/π. This checks the small tail without rounding the correlation to one.

The 1.1.3 edge suite checks translated, exactly representable offsets against independently centered SciPy t tests and analytic mean contrasts, scaled intervals and t tests across 1e-170 to 1e170, correct failure for unrepresentable variances, ANOVA/post-hoc contrast invariance and the shared vector limit. Tests distinguish an accurately computed small quantity from a falsely rounded zero.

## 1.2.0 independent validation

The six new method fixtures use independent explicit enumeration (Mann–Whitney and Wilcoxon inclusive tails), binomial order-statistic coverage, SciPy Clopper–Pearson, and independent SciPy score-equation roots / analytic information matrices for original-unit GLM coefficients and standard errors. The fixture uses original-unit predictors, separate from the SDK optimizer. Additional tests include bounded large rank-distribution counts, ties, zero differences, extreme confidence levels, boundary binomial counts, binary response validity, count validity, rank/separation checks and scaled Poisson likelihood cancellation cases. Older 1.1.3 numerical fixtures remain in the gate.

Use the [1.2.0 release notes](releases/v1.2.0.md) for model limitations and the exact significance conventions. Successful numerical comparisons do not independently verify a user's study assumptions.


## 1.2.3 release verification

The exact release main commit passed 548 Python tests (97.63% line, 92.45% branch coverage), 263 TypeScript tests, 583 cross-SDK parity cases, and 203 reference/API checks across 39 methods; all 13 CI jobs succeeded. Independent CI-archive replay also passed 9 boundary cases each through the Python SDK, installed CLI and TypeScript SDK. [Release verification record](releases/v1.2.3.md) links the exact CI and distribution checks. These finite tests do not prove validity of every possible analysis.

## 1.2.1 boundary and security validation

Cross-runtime public API replay adds analytical Normal, Cauchy/t and chi-square tails; mixed tied-rank allocations and signed patterns with zero omission; near-dependent designs for all five regression methods; finite near-separated probit and invalid complete separation; zero-count and overdispersed Poisson, and explicitly unsupported exposure. The probit correction uses the normal survival complement with `log1p` for well-classified observations; independent SciPy score solutions and `log_ndtr` verify both positive and negative small deviance residuals with relative tolerances.

The [1.2.1 Studio run](https://github.com/wauprianto/StatCore/actions/runs/53113689936) tested the ESM archive and JavaScript suite on Node 22.12.0, 24.11.0 and the 22.x and 24.x patches resolved for that run. It recorded 567 cross-runtime cases and 203 reference/API checks across 39 method IDs. These counts describe different test suites and should be reported separately.

Both languages passed the local SARIF review and GitHub upload steps in the [CodeQL run](https://github.com/wauprianto/StatCore/actions/runs/53113689984). This records completion of the configured steps. The checks cannot establish sampling assumptions, coverage of every device or the absence of undiscovered vulnerabilities. [Release evidence](releases/v1.2.1.md) links the publication and installation checks to the same commit.
