# Validation and release notes

Reference cases are synthetic and deterministic. For t with 1 df, use the Cauchy law. For t with 2 df the two-sided tail is 1−|t|/√(2+t²). For Welch the test integrates the t density with mpmath at 40 decimal digits and verifies the tails at both CI endpoints. For Wilson with zero successes, the upper limit is z²/(n+z²). The two z tests and the 2×2 table share z²=4, giving a normal two-sided tail of about 0.0455003. Pearson uses centered orthogonal vectors. Planning cases use the documented equal-arm formula. Other tests include SciPy comparisons for unequal sample sizes, both variance choices and three alternatives, stdlib NormalDist and erfc, and Hypothesis invariants.

For ordinary golden cases compare with pytest.approx using relative 1e-8 or absolute 1e-12. Use strict relative checks for small nonzero tails. CI requires at least 90% statement and 85% branch coverage. Validate the JSON Schema and regenerate the manifest on changes. These checks cannot establish correctness for every input. [Studio verification](studio.md#reproduce-verification) adds seeded comparisons against Python and tests the shared distribution subset.

The CI workflow runs tests on Linux and builds a wheel and sdist. It verifies each distribution in a separate virtual environment. The [release checklist](release.md) describes the explicit 1.0.0 authorization, TestPyPI check, independent OIDC jobs and post-publication checks. Other versions retain the general enablement gates. Keep credentials out of source.

Reference lock targets Linux Python 3.12. Direct requirements for additional Python versions are maintained separately. Review advisory reports for those resolutions too. Windows and macOS have a focused import, adapter and CLI smoke job on Python 3.12. They do not run the entire Linux matrix.


V3 adds numerical comparison to SciPy for group and rank inference, NumPy least squares/SciPy root solving for regression, exact/analytic and SciPy references for resampling and Beta posteriors, negative/degenerate cases, and seeded cross-runtime full-envelope parity. `scripts/benchmark_v3.py` measures synthetic workloads without network requests. The V3 Studio tests also cover regression CSV mapping, reproducible Markdown export and credible-interval/multiplicity labels. Funding activation is separate from release verification.
