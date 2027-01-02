# Experimental Rust moments kernel

A small, dependency-free calculation for the numeric subset of StatCore `describe`. The crate is private (`publish = false`) and has no release on crates.io. Python, TypeScript and R work independently of it.

```rust
use statcore_moments::{moments, Missing};

let x = moments(&[2.0, f64::NAN, 4.0, 6.0], Missing::Omit).unwrap();
assert_eq!((x.count, x.missing), (3, 1));
assert_eq!(x.mean, 4.0);
assert_eq!(x.sample_variance, Some(4.0));
```

The function borrows a slice of up to one million observations. It makes at most four linear passes and uses constant auxiliary memory. Missing values are represented by NaN. Choose `Raise` or `Omit` explicitly. Infinities, empty effective samples and nonzero spreads with unrepresentable variance return an error. A singleton has zero population variance and absent sample statistics.

The mean uses a nearby origin and compensated addition. The variance uses scaled deviations and separate population and sample denominators. Cancellation and extreme magnitudes still require independent checks. The API covers counts, mean and spread. Quantiles, higher moments, the result envelope and bindings remain outside this experiment.

## Verification

Run from `packages/rust` with a current stable Rust toolchain.

```sh
cargo test --locked --offline --release
cargo clippy --locked --offline --all-targets -- -D warnings
cargo build --locked --offline --release --examples
cargo package --locked --offline
./target/release/examples/measure
```

The repository CI installs the locked Python environment and builds TypeScript from the same checkout. Run `python packages/rust/parity.py` from the repository root on Linux after building the examples. It compares seven fields or the explicit error code for each fixed input, including reversed samples, shifted data and missing values. The probe is a development adapter for these fixtures.

The measurement executable times 15 warm runs per input and prints the median duration in nanoseconds and input buffer size in bytes. The Linux job also records peak resident memory for the process, including input and runtime overhead. Treat timing as an observation on that runner. No speed ranking or performance threshold is inferred.

## Bahasa Indonesia

Prototipe ini menghitung jumlah data valid dan hilang, rata-rata, varians, serta simpangan baku populasi dan sampel. Data asli tidak diubah. Pilih kebijakan data hilang secara eksplisit. Sampel satu observasi tidak memiliki varians sampel. Pemeriksaan membandingkan tujuh nilai atau kode galat dengan Python dan TypeScript. Hasil waktu dan memori bergantung pada mesin yang digunakan. Paket belum diterbitkan dan belum menggantikan perhitungan SDK lain.
