# Roadmap

## [1.2.3 released](releases/v1.2.3.md)

1.2.3 preserves 39 method IDs and wire schema v1. It carries the 1.2.2 numerical reliability and Studio safeguards and fixes the exact installed CLI release verification. Future releases should continue to require independent regression coverage and full gate verification.

## [1.2.1 released](releases/v1.2.1.md)

The [registry](../packages/contracts/methods.json) defines 39 shared method identifiers for the 1.2.1 release. This patch improves TypeScript probit residuals and adds boundary checks while retaining the six methods introduced in 1.2.0. Both SDKs use the v1 request and result schemas. The available operations for probability distributions differ by runtime. See [compatibility](compatibility.md) for details.

The [release checklist](release.md) covers the archives, their checksums, installation checks and package registries. Use the GitHub release as the reference for each version.

## Maintenance priorities

These are areas for contributions. Scope and dates depend on review.

- Collect independent calculations for boundary cases, especially extreme tails and near-singular fits.
- Expand accessibility checks, browser coverage and native Apple Silicon tests.
- Add bilingual teaching examples and investigate reproducible bug reports before expanding the method list.
- Review upstream security updates and repeat installation tests on supported runtimes.

## Community

Contributions can start with a [worked example](tutorial-id.md), a documentation edit or a synthetic dataset. See [support](../SUPPORT.md) for ways to help. Keep funding proposals separate from the scientific review process.
