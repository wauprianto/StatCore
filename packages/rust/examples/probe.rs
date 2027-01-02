//! Development adapter for deterministic test vectors, separate from the library.
use statcore_moments::{moments, Error, Missing};
use std::io::{self, BufRead};

fn optional(value: Option<f64>) -> String {
    value.map_or_else(|| "null".to_owned(), |v| format!("{v:e}"))
}

fn main() {
    for line in io::stdin().lock().lines() {
        let line = line.expect("fixture line");
        let mut words = line.split_ascii_whitespace();
        let policy = match words.next() {
            Some("omit") => Missing::Omit,
            Some("raise") => Missing::Raise,
            _ => panic!("unknown fixture policy"),
        };
        let values: Vec<f64> = words.map(|s| s.parse().expect("fixture value")).collect();
        match moments(&values, policy) {
            Ok(m) => println!(
                "{} {} {:e} {:e} {:e} {} {}",
                m.count,
                m.missing,
                m.mean,
                m.variance,
                m.sd,
                optional(m.sample_variance),
                optional(m.sample_sd)
            ),
            Err(error) => {
                let code = match error {
                    Error::InsufficientSample => "INSUFFICIENT_SAMPLE",
                    Error::NonfiniteValue => "NONFINITE_VALUE",
                    Error::InvalidInputOrRange => "INVALID_INPUT_OR_RANGE",
                    Error::ResourceLimit => "RESOURCE_LIMIT",
                };
                println!("{code}");
            }
        }
    }
}
