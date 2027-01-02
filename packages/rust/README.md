# StatCore Engine (Rust) — experimental alpha

**Source candidate only:** `statcore-engine` version `0.1.0-alpha.1`.
Not yet published to crates.io. This dependency-free native Rust prototype is
a small numerical kernel, **not** another implementation of all 39 StatCore
statistical method identifiers or the v1 wire format.

## Try locally

Rust 1.70+ is the declared minimum (locally tested on Linux with Rust 1.70.0
and 1.101.0; hosted Windows/macOS checks remain pending). From the repository root:

```sh
cargo test --manifest-path packages/rust/Cargo.toml --locked
cargo run --manifest-path packages/rust/Cargo.toml --example demo --release
```

To use this unpublished candidate in another local Cargo project:

```toml
[dependencies]
statcore-engine = { path = "/path/to/StatCore/packages/rust" }
```

```rust
use statcore_engine::{moments, pearson_r, welch_components, StatError};

fn main() -> Result<(), StatError> {
    let a = [81.0, 85.0, 90.0, 87.0, 92.0];
    let b = [76.0, 79.0, 83.0, 80.0, 85.0];
    let d = moments(&a)?;
    let r = pearson_r(&a, &b)?;
    let w = welch_components(&a, &b)?;
    assert!((w.mean_difference - 6.4).abs() < 1e-12);
    println!("{d:?} {r} {w:?}");
    Ok(())
}
```

| Kernel | Outputs | Explicit exclusions |
|---|---|---|
| `moments` | Count, mean, min/max, population and optional sample SD/variance | Quantiles, median, skew, kurtosis, missing-value omission |
| `pearson_r` | Paired sample correlation coefficient only | Significance test, p-value, confidence interval |
| `welch_components` | Signed mean difference, standard error, t statistic, Satterthwaite df | Full hypothesis-test result, p-value, confidence interval, effect size |

All slices must contain finite binary64 values. Maximum one million
observations per slice; minimum one for moments, three complete pairs for
Pearson, two per Welch group. The prototype borrows slices and makes no
working vector allocation. It uses compensated summation, a nearby origin
for translated data and normalized deviations before squared terms. These
strategies reduce rounding and overflow risk but cannot recover lost input
precision. Detected nonrepresentable intermediate/result values, underflowed
nonzero variances, and range limits return a typed error, not a fabricated
result. Welch rejects a nonzero subnormal group SD, SE or t statistic rather
than presenting low-precision test components. Ordinary binary64 rounding
remains: tiny covariance products may round away, and an accepted result is
not a uniform precision guarantee at every input.
Correlation rejects constant and near-constant series; both Welch groups
constant is invalid. One-observation sample variance and SD are `None`.

This alpha does not expose Python, Node, WASM or R bindings. It does not
change existing Python, TypeScript, R, or Studio behavior. Validate study
design and assumptions separately; do not equate a primitive t statistic
with a statistically justified test.

License: MIT. See `LICENSE`.
