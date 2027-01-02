# Experimental Rust computation engine (0.1.0-alpha.1 candidate)

**Status: local source prototype; not published to crates.io.** The source
crate is [packages/rust](../packages/rust/README.md). It is independent of
StatCore Python/TypeScript/R release numbering, the Studio deployment and
the public v1 wire schema. The Python/TypeScript core remains 1.2.3; this
does not modify or replace any existing methods.

## Scope and validation

The dependency-free native Rust crate implements three typed numerical
kernels: validated descriptive moments (count, mean, min/max, population
and optional sample variance/SD), Pearson sample correlation coefficient
only, and Welch mean contrast/SE/t/df components only. It does not compute
a complete Pearson or Welch hypothesis test, p-value, effect size,
confidence interval, quantiles, higher moments, regression, or a JSON
result envelope. It does not include language bindings or WASM.

The source borrows slices and uses fixed-size stack state, compensated
summation, nearby-origin translation and scaled deviations. No working
input copy or heap allocation is required by the kernels. Ordinary
binary64 rounding remains; not every lost low-order term is detectable.
Finite-only input validation, bounded sample sizes, error vocabulary,
constant/near-constant checks and explicit detected overflow/underflow
guards prevent deliberately presenting a fabricated result.

A separate 100-decimal-digit mpmath reference generator
[`scripts/rust_reference_cases.py`](../scripts/rust_reference_cases.py)
calculates the relevant formulas on the **exact represented finite
binary64 observations**, independently of the Rust implementation. The
97 stored cases comprise 33 moments, 31 Pearson and 33 Welch cases:
seeded synthetic data, cancellation, translated large offsets, constants,
unequal groups, positive and negative correlations and scales from
1e-300 to 1e170 where the relevant output remains representable. Relative
tolerance is 1e-10 for each nonzero expected field; zero comparisons use
1e-14 absolute tolerance. Separate tests verify nonfinite/size/shape
guards, sample-size semantics and deliberate range rejections. These
tests do not prove the correctness of every possible finite input.

An independently prepared holdout used Decimal 180-digit arithmetic on
exact binary64 inputs (seed 901788), with 120 additional synthetic sample
pairs across translations, lengths and scales 1e-140–1e140. All 960
quantity comparisons passed (eight fields per pair, relative tolerance
3e-10, absolute 1e-13 only for zero). The generator
[`scripts/rust_holdout_cases.py`](../scripts/rust_holdout_cases.py) reproduces
the frozen fixture; its SHA-256 is
`9f88dab6e37bb3747bc6495f2eb925a5b1b3c58d73efafa32789125b5bf0a5d8`.

Local Linux x86-64 Rust 1.101.0 test execution passed seven grouped tests
(including the 97 primary and 120 independent holdout rows) in debug and optimized
release profiles; rustfmt and Clippy (`-D warnings`) passed. The declared
minimum Rust 1.70.0 also passed all seven grouped debug tests on the same
Linux x86-64 environment and ran the optimized release example. Both
release examples returned Welch mean difference 6.4, SE 2.481934729198171,
t 2.5786334848812174 and df 7.688454836487417. A read-only GitHub Actions
workflow has been prepared for Linux, macOS, Windows and minimum Rust
version; these hosted jobs have not been dispatched or verified. No claim of full SDK parity or production certification follows.

## Local speed and memory benchmark

The reproducible [benchmark script](../scripts/benchmark-rust-engine.py)
uses the same deterministic synthetic integer-derived binary64 vector
and computes exactly the same eight validated moment fields in all
three implementations. The Python and TypeScript runners reuse their
existing stable SDK internal numerical functions with equivalent finite
vector validation and their current copy/filter patterns; Rust borrows
the input. The computation excludes `describe` quantiles, higher shape
moments, result-envelope construction and package startup. Input
construction and two warm-up calls are also excluded from timing. Each
sample size uses five fresh processes per runtime, rotating order,
and all 45 process outputs agreed fieldwise (relative 1e-10, absolute
1e-12).

Observed medians on one shared Linux x86-64 cloud environment
(Intel Xeon Platinum 8573C, rustc 1.101.0 release profile, Python 3.12.16,
NumPy 2.3.5/SciPy 1.17.0, Node 24.24.0):

| n | Rust ms / call | Python ms / call | TypeScript ms / call | Rust RSS MiB | Python RSS MiB | TS RSS MiB |
|---:|---:|---:|---:|---:|---:|---:|
| 1,000 | 0.0101 | 0.7337 | 0.5061 | 9.14 | 78.50 | 47.20 |
| 100,000 | 1.3824 | 66.6823 | 60.5719 | 9.15 | 82.98 | 208.80 |
| 1,000,000 | 10.2758 | 786.6535 | 718.4038 | 9.15 | 124.19 | 440.71 |

Read the [raw per-trial measurements and output values](rust-engine-benchmark-local.json)
rather than treating median ratios as general SDK estimates. Peak RSS is
whole-process Linux `wait4` high-water memory in KiB (converted to MiB
above), including the runtime, input, libraries, allocator/GC and process
startup; it is not live heap usage or an allocator-level measurement.
A fork/exec launcher may also impose a small process memory floor. This
is a local sequential benchmark on a shared machine with variable CPU
contention; it is not a controlled hardware or cross-platform study.
Only this moment subset was benchmarked, not Rust Welch/Pearson or full
public Python/TypeScript methods. Do not use the figures to claim a
universal speedup or memory reduction across StatCore.

To reproduce from the repository root (Linux, required Python and
TypeScript project dependencies already installed):

```sh
cargo build --manifest-path packages/rust/Cargo.toml --example benchmark --release --locked
npm run sdk
python scripts/rust_reference_cases.py
python scripts/rust_holdout_cases.py
python scripts/benchmark-rust-engine.py --output /tmp/statcore-rust-benchmark.json
```

## crates.io preparation

Proposed crate: `statcore-engine` 0.1.0-alpha.1, MIT, no third-party Rust
dependencies. Public index lookup returned no entry for this name on
2 January 2027; availability may change and must be rechecked before
any real publication. Local Cargo package verification and explicit
`cargo publish --dry-run` succeeded, with Cargo explicitly aborting the
upload. The isolated Cargo home contained no registry authentication
credentials. A package is not accepted by a registry until that registry
actually receives and confirms it.

The new workflow verifies source, lint and package assembly and runs
only the explicit dry-run; it has read-only repository permissions and
no publishing secrets. Do not add release tags or trigger production
deployments for this separate alpha automatically.

Before first real publication:

1. Review the crate manifest, license, archived contents, numerical
   checks, hosted compatibility results and exact prerelease identifier.
2. Review current official [Cargo publishing guidance](https://doc.rust-lang.org/cargo/reference/publishing.html)
   and [crates.io Trusted Publishing guidance](https://crates.io/docs/trusted-publishing/).
3. Confirm the crate name again. The initial upload requires authorized
   user-controlled crates.io authentication (a narrowly scoped,
   short-lived publish-new token if supported). Never put credentials
   in source, chat, package contents, CI logs or command history.
4. Obtain separate maintainer approval for the first actual upload.
   Only after bootstrap publication and verified owner/package access,
   configure Trusted Publishing for the exact GitHub repository,
   workflow and protected environment if supported. Avoid a long-lived
   CI publication token; revoke temporary credentials and verify the
   published artifact against the reviewed source independently.

No crates.io upload, account change, token creation, GitHub push or
release has been performed during candidate preparation.
