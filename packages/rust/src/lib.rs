//! Experimental, allocation-free subset of StatCore's descriptive statistics.
//! All passes operate on a borrowed slice. No global state or external services.
#![forbid(unsafe_code)]

/// Limit applies before dropping missing observations.
pub const MAX_VALUES: usize = 1_000_000;

/// A NaN represents a missing observation. Infinity is always an error.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Missing {
    Raise,
    Omit,
}

/// Failures corresponding to StatCore's sample and numeric limits.
#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Error {
    ResourceLimit,
    NonfiniteValue,
    InsufficientSample,
    InvalidInputOrRange,
}

/// Sample statistics use Bessel's correction and are absent for singletons.
#[derive(Debug, Clone, Copy, PartialEq)]
pub struct Moments {
    pub count: usize,
    pub missing: usize,
    pub mean: f64,
    pub variance: f64,
    pub sd: f64,
    pub sample_variance: Option<f64>,
    pub sample_sd: Option<f64>,
}

// Neumaier compensation retains low-order terms when magnitudes differ.
fn compensated(terms: impl Iterator<Item = f64>) -> f64 {
    let (mut sum, mut correction) = (0.0_f64, 0.0);
    for term in terms {
        let next = sum + term;
        correction += if sum.abs() >= term.abs() {
            (sum - next) + term
        } else {
            (term - next) + sum
        };
        sum = next;
    }
    sum + correction
}

fn spread(scale: f64, squares: f64, df: usize) -> Result<(f64, f64), Error> {
    if scale == 0.0 {
        return Ok((0.0, 0.0));
    }
    let sd = scale * (squares / df as f64).sqrt();
    let variance = sd * sd;
    if !variance.is_normal() {
        return Err(Error::InvalidInputOrRange);
    }
    Ok((sd, variance))
}

/// Compute the mean, population and sample spreads using O(1) auxiliary space.
///
/// # Errors
///
/// Rejects oversized, nonfinite or empty effective samples. A nonzero spread
/// with an overflowing or subnormal variance is outside the supported range.
///
/// ```
/// use statcore_moments::{moments, Missing};
/// let x = moments(&[2.0, 4.0, 6.0], Missing::Raise).unwrap();
/// assert_eq!(x.mean, 4.0);
/// assert_eq!(x.sample_variance, Some(4.0));
/// ```
pub fn moments(data: &[f64], policy: Missing) -> Result<Moments, Error> {
    if data.len() > MAX_VALUES {
        return Err(Error::ResourceLimit);
    }
    let mut count = 0;
    let mut origin = 0.0_f64;
    for &x in data {
        if x.is_nan() && policy == Missing::Omit {
            continue;
        }
        if !x.is_finite() {
            return Err(Error::NonfiniteValue);
        }
        if count == 0 {
            origin = x;
        } else if (x - origin).abs() > origin.abs() / 2.0 {
            origin = 0.0;
        }
        count += 1;
    }
    if count == 0 {
        return Err(Error::InsufficientSample);
    }
    // Keep the offset separate until the final mean. An absolute mean may
    // round away a small fraction at a large common location.
    let shifted = || data.iter().filter(|x| !x.is_nan()).map(|x| x - origin);
    let offset = compensated(shifted()) / count as f64;
    let mean = origin + offset;
    if !mean.is_finite() {
        return Err(Error::InvalidInputOrRange);
    }
    let deviations = || shifted().map(|x| x - offset);
    let scale = deviations().map(f64::abs).fold(0.0, f64::max);
    let squares = if scale == 0.0 {
        0.0
    } else {
        compensated(deviations().map(|x| (x / scale).powi(2)))
    };
    let (sd, variance) = spread(scale, squares, count)?;
    let sample = if count > 1 {
        Some(spread(scale, squares, count - 1)?)
    } else {
        None
    };
    Ok(Moments {
        count,
        missing: data.len() - count,
        mean,
        variance,
        sd,
        sample_sd: sample.map(|s| s.0),
        sample_variance: sample.map(|s| s.1),
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn analytical_reference() {
        let m = moments(&[1., 2., 3., 4., 5.], Missing::Raise).unwrap();
        assert_eq!(m.mean, 3.);
        assert!((m.variance - 2.).abs() < 1e-14);
        assert!((m.sample_variance.unwrap() - 2.5).abs() < 1e-14);
    }

    #[test]
    fn singleton_and_constant() {
        let m = moments(&[f64::NAN, 5.], Missing::Omit).unwrap();
        assert_eq!((m.count, m.missing), (1, 1));
        assert_eq!((m.sample_variance, m.sample_sd), (None, None));
        let c = moments(&[f64::MAX; 3], Missing::Raise).unwrap();
        assert_eq!((c.mean, c.variance), (f64::MAX, 0.));
    }

    #[test]
    fn large_common_location() {
        let x = [0., 2., 4., 6., 10.];
        let y = x.map(|v| 1e16 + v);
        let a = moments(&x, Missing::Raise).unwrap();
        let b = moments(&y, Missing::Raise).unwrap();
        assert_eq!(a.variance, b.variance);
        assert_eq!(a.sample_sd, b.sample_sd);
    }

    #[test]
    fn cancellation() {
        let m = moments(&[1e15, 0.125, -1e15], Missing::Raise).unwrap();
        assert_eq!(m.mean, 0.125 / 3.0);
    }

    #[test]
    fn nonfinite_and_empty() {
        for bad in [f64::INFINITY, f64::NEG_INFINITY] {
            assert_eq!(moments(&[bad], Missing::Omit), Err(Error::NonfiniteValue));
        }
        assert_eq!(
            moments(&[f64::NAN], Missing::Raise),
            Err(Error::NonfiniteValue)
        );
        assert_eq!(
            moments(&[f64::NAN], Missing::Omit),
            Err(Error::InsufficientSample)
        );
        assert_eq!(moments(&[], Missing::Raise), Err(Error::InsufficientSample));
    }

    #[test]
    fn unrepresentable_variances() {
        for v in [1e-170, 1e-155, 1e155, f64::MAX] {
            assert_eq!(
                moments(&[0., v], Missing::Raise),
                Err(Error::InvalidInputOrRange)
            );
        }
    }

    #[test]
    fn limit_before_filtering() {
        let x = vec![f64::NAN; MAX_VALUES + 1];
        assert_eq!(moments(&x, Missing::Omit), Err(Error::ResourceLimit));
        let boundary = vec![1.; MAX_VALUES];
        assert_eq!(
            moments(&boundary, Missing::Raise).unwrap().count,
            MAX_VALUES
        );
    }
}
