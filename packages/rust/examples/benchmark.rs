//! Same validated moments subset exercised by scripts/benchmark-rust-engine.py.
use statcore_engine::moments;
use std::{hint::black_box, time::Instant};

fn main() -> Result<(), Box<dyn std::error::Error>> {
    let mut args = std::env::args().skip(1);
    let n: usize = args.next().ok_or("missing n")?.parse()?;
    let repetitions: usize = args.next().ok_or("missing repetitions")?.parse()?;
    if !(2..=statcore_engine::MAX_OBSERVATIONS).contains(&n) || repetitions == 0 {
        return Err("invalid benchmark bounds".into());
    }
    let data: Vec<f64> = (0..n)
        .map(|i| {
            (((i as u64 * 48271 + 17) % 2_147_483_647) % 10007) as f64 / 8.0 - 5003.0 / 8.0 + 1000.0
        })
        .collect();
    for _ in 0..2 {
        black_box(moments(black_box(&data))?);
    }
    let mut result = moments(&data)?;
    let start = Instant::now();
    for _ in 0..repetitions {
        result = black_box(moments(black_box(&data))?);
    }
    let seconds = start.elapsed().as_secs_f64();
    println!(
        "{{\"elapsedSeconds\":{},\"result\":[{},{},{},{},{},{},{},{}]}}",
        seconds,
        result.count,
        result.mean,
        result.min,
        result.max,
        result.variance,
        result.sd,
        result.sample_variance.unwrap(),
        result.sample_sd.unwrap()
    );
    Ok(())
}
