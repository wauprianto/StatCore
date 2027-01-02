//! One deterministic input buffer, warmed kernel, median of 15 samples.
use statcore_moments::{moments, Missing, MAX_VALUES};
use std::hint::black_box;
use std::time::Instant;

fn main() {
    for n in [1_000, 100_000, MAX_VALUES] {
        let data: Vec<f64> = (0..n)
            .map(|i| 1e12 + ((i * 37) % 701) as f64 / 8.)
            .collect();
        let run = || black_box(moments(black_box(&data), Missing::Raise).unwrap());
        assert_eq!(run().count, n);
        let mut samples = [0_u128; 15];
        for value in &mut samples {
            let start = Instant::now();
            run();
            *value = start.elapsed().as_nanos();
        }
        samples.sort_unstable();
        let bytes = std::mem::size_of_val(data.as_slice());
        println!("n={n} input_bytes={bytes} median_ns={}", samples[7]);
    }
}
