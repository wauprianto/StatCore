use statcore_engine::{moments, pearson_r, welch_components, StatError, MAX_OBSERVATIONS};

fn parse(csv: &str) -> Vec<f64> {
    if csv.is_empty() {
        Vec::new()
    } else {
        csv.split(',').map(|v| v.parse().unwrap()).collect()
    }
}
fn close(got: f64, expected: f64, context: &str) {
    // Relative tolerance for all nonzero expected values, even tiny
    // quantities; zero only permits the usual coefficient rounding scale.
    let tol = if expected == 0.0 {
        1e-14
    } else {
        expected.abs() * 1e-10
    };
    assert!(
        (got - expected).abs() <= tol,
        "{context}: {got:e} != {expected:e}"
    );
}
#[test]
fn independent_high_precision_reference() {
    let mut count = 0;
    for (i, row) in include_str!("reference.txt").lines().enumerate() {
        if row.starts_with('#') || row.is_empty() {
            continue;
        }
        let parts: Vec<_> = row.split('|').collect();
        let a = parse(parts[1]);
        let b = parse(parts[2]);
        let expected = parse(parts[3]);
        let got = match parts[0] {
            "moments" => {
                let r = moments(&a).unwrap();
                assert_eq!(r.count, a.len());
                vec![
                    r.mean,
                    r.min,
                    r.max,
                    r.variance,
                    r.sd,
                    r.sample_variance.unwrap(),
                    r.sample_sd.unwrap(),
                ]
            }
            "pearson" => vec![pearson_r(&a, &b).unwrap()],
            "welch" => {
                let r = welch_components(&a, &b).unwrap();
                vec![r.mean_difference, r.standard_error, r.statistic, r.df]
            }
            _ => unreachable!(),
        };
        assert_eq!(got.len(), expected.len());
        for (j, (g, e)) in got.iter().zip(expected).enumerate() {
            close(*g, e, &format!("{} row {i} field {j}", parts[0]));
        }
        count += 1;
    }
    assert_eq!(count, 97);
}
#[test]
fn single_observation_and_constant_moments() {
    let r = moments(&[10.0]).unwrap();
    assert_eq!((r.count, r.mean, r.variance, r.sd), (1, 10.0, 0.0, 0.0));
    assert_eq!((r.sample_variance, r.sample_sd), (None, None));
    let r = moments(&[0.1; 20]).unwrap();
    assert_eq!((r.variance, r.sample_variance), (0.0, Some(0.0)));
    assert_eq!(r.mean, 0.1);
}
#[test]
fn invalid_inputs_and_resource_cap() {
    assert_eq!(moments(&[]), Err(StatError::InsufficientSample));
    assert_eq!(moments(&[f64::NAN]), Err(StatError::NonfiniteValue));
    assert_eq!(
        moments(&[1.0, f64::INFINITY]),
        Err(StatError::NonfiniteValue)
    );
    assert_eq!(
        moments(&vec![0.0; MAX_OBSERVATIONS + 1]),
        Err(StatError::ResourceLimit)
    );
    assert_eq!(
        pearson_r(&[1.0, 2.0, 3.0], &[2.0]),
        Err(StatError::LengthMismatch)
    );
    assert_eq!(
        pearson_r(&[1.0, 2.0], &[2.0, 3.0]),
        Err(StatError::InsufficientSample)
    );
    assert_eq!(
        pearson_r(&[1.0, 1.0, 1.0], &[1.0, 2.0, 3.0]),
        Err(StatError::DegenerateVariance)
    );
    let y = [1.0, 2.0, 3.0];
    assert_eq!(
        pearson_r(&[1e16, 1e16 + 2.0, 1e16 + 4.0], &y),
        Err(StatError::NearConstant)
    );
    assert_eq!(
        welch_components(&[1.0], &y),
        Err(StatError::InsufficientSample)
    );
    assert_eq!(
        welch_components(&[1.0, 1.0], &[2.0, 2.0]),
        Err(StatError::DegenerateVariance)
    );
    assert_eq!(
        welch_components(&[1.0, f64::NEG_INFINITY], &y),
        Err(StatError::NonfiniteValue)
    );
}
#[test]
fn unresolved_range_is_not_zero_variance() {
    for values in [
        [1e-170, 2e-170, 3e-170],
        [1e170, 2e170, 3e170],
        [f64::MAX, 0.0, -f64::MAX],
        [1e308, 1e-300, -1e308],
    ] {
        assert_eq!(moments(&values), Err(StatError::InvalidInputOrRange));
    }
    assert_eq!(
        pearson_r(&[1e308, 1e-300, -1e308], &[1.0, 2.0, 3.0]),
        Err(StatError::InvalidInputOrRange)
    );
}
#[test]
fn error_codes_are_stable() {
    let errors = [
        (StatError::InsufficientSample, "INSUFFICIENT_SAMPLE"),
        (StatError::NonfiniteValue, "NONFINITE_VALUE"),
        (StatError::ResourceLimit, "RESOURCE_LIMIT"),
        (StatError::LengthMismatch, "LENGTH_MISMATCH"),
        (StatError::DegenerateVariance, "DEGENERATE_VARIANCE"),
        (StatError::NearConstant, "NEAR_CONSTANT"),
        (StatError::InvalidInputOrRange, "INVALID_INPUT_OR_RANGE"),
    ];
    for (error, value) in errors {
        assert_eq!(error.code(), value);
        assert_eq!(error.to_string(), value);
    }
}

#[test]
fn welch_underflow_and_near_overflow_limits() {
    assert_eq!(
        welch_components(&[1e-300, 1e-300], &[-1e150, 1e150]),
        Err(StatError::InvalidInputOrRange)
    );
    assert_eq!(
        welch_components(&[1e-320, 2e-320, 3e-320], &[0.0, 0.0, 0.0]),
        Err(StatError::InvalidInputOrRange)
    );
    let extreme = moments(&[f64::MAX, f64::MAX]).unwrap();
    assert_eq!(extreme.mean, f64::MAX);
    assert_eq!(extreme.variance, 0.0);
    let high = 2.0_f64.powi(1000);
    let step = f64::from_bits(high.to_bits() + 1) - high;
    let a = [high, high + 2.0 * step, high + 4.0 * step];
    let b = [high + step, high + 3.0 * step, high + 5.0 * step];
    let w = welch_components(&a, &b).unwrap();
    close(w.mean_difference, -step, "large offset contrast");
    close(
        w.standard_error,
        2.0 * step * (2.0_f64 / 3.0).sqrt(),
        "large offset se",
    );
    close(w.statistic, -(3.0_f64 / 8.0).sqrt(), "large offset t");
    close(w.df, 4.0, "large offset df");
}
