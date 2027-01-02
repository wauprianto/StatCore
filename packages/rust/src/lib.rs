//! Experimental StatCore numerical kernels. These typed APIs are a small
//! native prototype, not the complete StatCore JSON or inferential SDK.
#![forbid(unsafe_code)]

use std::{error::Error, fmt};

/// Maximum accepted observations in each input slice.
pub const MAX_OBSERVATIONS: usize = 1_000_000;

/// Stable error vocabulary aligned with the relevant StatCore method guards.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum StatError {
    InsufficientSample,
    NonfiniteValue,
    ResourceLimit,
    LengthMismatch,
    DegenerateVariance,
    NearConstant,
    InvalidInputOrRange,
}

impl StatError {
    pub const fn code(self) -> &'static str {
        match self {
            Self::InsufficientSample => "INSUFFICIENT_SAMPLE",
            Self::NonfiniteValue => "NONFINITE_VALUE",
            Self::ResourceLimit => "RESOURCE_LIMIT",
            Self::LengthMismatch => "LENGTH_MISMATCH",
            Self::DegenerateVariance => "DEGENERATE_VARIANCE",
            Self::NearConstant => "NEAR_CONSTANT",
            Self::InvalidInputOrRange => "INVALID_INPUT_OR_RANGE",
        }
    }
}
impl fmt::Display for StatError {
    fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
        f.write_str(self.code())
    }
}
impl Error for StatError {}

/// Descriptive moment subset of StatCore's `describe` method.
/// Sample statistics are unavailable for one observation.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Moments {
    pub count: usize,
    pub mean: f64,
    pub min: f64,
    pub max: f64,
    pub variance: f64,
    pub sd: f64,
    pub sample_variance: Option<f64>,
    pub sample_sd: Option<f64>,
}

/// Welch statistic components only: no p-value, confidence interval,
/// hypothesis decision or effect size is calculated by this prototype.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct WelchComponents {
    pub mean_difference: f64,
    pub standard_error: f64,
    pub statistic: f64,
    pub df: f64,
}

#[derive(Default)]
struct Sum {
    value: f64,
    correction: f64,
}
impl Sum {
    fn add(&mut self, x: f64) {
        // Neumaier compensated summation. No allocation, and the
        // correction preserves small terms following cancellation.
        let next = self.value + x;
        self.correction += if self.value.abs() >= x.abs() {
            (self.value - next) + x
        } else {
            (x - next) + self.value
        };
        self.value = next;
    }
    fn total(&self) -> f64 {
        self.value + self.correction
    }
}
fn finite(x: f64) -> Result<f64, StatError> {
    if x.is_finite() {
        Ok(x)
    } else {
        Err(StatError::InvalidInputOrRange)
    }
}

struct Centered {
    min: f64,
    max: f64,
    origin: f64,
    scale: f64,
    center: f64,
    offset: f64,
}

fn prepare(values: &[f64], minimum: usize) -> Result<Centered, StatError> {
    if values.len() > MAX_OBSERVATIONS {
        return Err(StatError::ResourceLimit);
    }
    if values.len() < minimum {
        return Err(StatError::InsufficientSample);
    }
    let first = values[0];
    let (mut min, mut max) = (first, first);
    for &x in values {
        if !x.is_finite() {
            return Err(StatError::NonfiniteValue);
        }
        min = min.min(x);
        max = max.max(x);
    }

    // Translate tight clusters before scaling so adjacent binary64
    // observations around a large common level stay distinguishable.
    let origin = if (min - first).abs().max((max - first).abs()) <= first.abs() / 2.0 {
        first
    } else {
        0.0
    };
    let scale = (min - origin).abs().max((max - origin).abs());
    let mut sum = Sum::default();
    if scale > 0.0 {
        for &x in values {
            let shifted = x - origin;
            let unit = shifted / scale;
            if shifted != 0.0 && unit.abs() < f64::MIN_POSITIVE {
                return Err(StatError::InvalidInputOrRange);
            }
            // Sum unscaled differences first. Dividing large inputs by a
            // common scale before summing could lose a small exact residual.
            sum.add(shifted);
        }
    }
    let sum = finite(sum.total())?;
    let offset = finite(sum / values.len() as f64)?;
    let center = if scale > 0.0 {
        finite(offset / scale)?
    } else {
        0.0
    };
    if (sum != 0.0 && offset == 0.0) || (offset != 0.0 && center.abs() < f64::MIN_POSITIVE) {
        return Err(StatError::InvalidInputOrRange);
    }
    Ok(Centered {
        min,
        max,
        origin,
        scale,
        center,
        offset,
    })
}

impl Centered {
    fn dev(&self, x: f64) -> f64 {
        if self.scale == 0.0 {
            0.0
        } else {
            (x - self.origin) / self.scale - self.center
        }
    }
    fn sum_squares(&self, values: &[f64]) -> Result<f64, StatError> {
        let mut sum = Sum::default();
        for &x in values {
            let d = self.dev(x);
            sum.add(d * d);
        }
        let squares = finite(sum.total())?;
        // A nonconstant vector must never be reported as constant.
        if squares == 0.0 && self.min != self.max {
            return Err(StatError::InvalidInputOrRange);
        }
        Ok(squares)
    }
    fn sd(&self, squares: f64, divisor: usize) -> Result<f64, StatError> {
        let value = finite(self.scale * (squares / divisor as f64).sqrt())?;
        if value == 0.0 && squares != 0.0 {
            return Err(StatError::InvalidInputOrRange);
        }
        Ok(value)
    }
    fn mean(&self) -> Result<f64, StatError> {
        finite(self.origin + self.offset)
    }
}

fn checked_variance(sd: f64) -> Result<f64, StatError> {
    let variance = finite(sd * sd)?;
    // Consistent with the stable SDKs: do not emit a fabricated zero
    // or unreliable subnormal variance after squaring a nonzero SD.
    if sd != 0.0 && variance < f64::MIN_POSITIVE {
        return Err(StatError::InvalidInputOrRange);
    }
    Ok(variance)
}

/// Compute validated finite descriptive moments without sorting or
/// allocating a copy of the input. No missing-value omission is provided.
///
/// # Errors
/// Rejects empty, oversized, nonfinite or unresolved numerical inputs.
pub fn moments(values: &[f64]) -> Result<Moments, StatError> {
    let c = prepare(values, 1)?;
    let ss = c.sum_squares(values)?;
    let mean = c.mean()?;
    let sd = c.sd(ss, values.len())?;
    let variance = checked_variance(sd)?;
    let (sample_sd, sample_variance) = if values.len() > 1 {
        let sd = c.sd(ss, values.len() - 1)?;
        (Some(sd), Some(checked_variance(sd)?))
    } else {
        (None, None)
    };
    Ok(Moments {
        count: values.len(),
        mean,
        min: c.min,
        max: c.max,
        variance,
        sd,
        sample_variance,
        sample_sd,
    })
}

/// Compute the Pearson sample correlation coefficient only. Requires
/// at least three paired complete finite observations and nonconstant
/// series, consistent with the existing StatCore method's sample guard.
/// No independence, normality or causal inference is implied.
///
/// # Errors
/// Rejects mismatched lengths, degenerate and near-constant series,
/// resource-limit violations and unresolved arithmetic.
pub fn pearson_r(x: &[f64], y: &[f64]) -> Result<f64, StatError> {
    if x.len() != y.len() {
        return Err(StatError::LengthMismatch);
    }
    let a = prepare(x, 3)?;
    let b = prepare(y, 3)?;
    let (ss_x, ss_y) = (a.sum_squares(x)?, b.sum_squares(y)?);
    if ss_x == 0.0 || ss_y == 0.0 {
        return Err(StatError::DegenerateVariance);
    }
    let (norm_x, norm_y) = (ss_x.sqrt(), ss_y.sqrt());
    if norm_x < 1e-12 * (a.origin / a.scale + a.center).abs()
        || norm_y < 1e-12 * (b.origin / b.scale + b.center).abs()
    {
        return Err(StatError::NearConstant);
    }
    let mut cross = Sum::default();
    for (&vx, &vy) in x.iter().zip(y) {
        cross.add((a.dev(vx) / norm_x) * (b.dev(vy) / norm_y));
    }
    let r = finite(cross.total())?;
    // Cauchy-Schwarz bounds the exact coefficient. Tolerate only
    // binary64 roundoff at endpoints, never clamp a material violation.
    if r.abs() > 1.0 + 8.0 * f64::EPSILON {
        return Err(StatError::InvalidInputOrRange);
    }
    Ok(r.clamp(-1.0, 1.0))
}

/// Compute Welch's independent two-sample t statistic and Satterthwaite
/// degrees of freedom. These are descriptive test components, not a full
/// hypothesis test. Statistical assumptions must be checked separately.
///
/// # Errors
/// Requires two finite samples of size at least two. Both groups
/// constant, unrepresentable contrast and unresolved range return errors.
pub fn welch_components(a: &[f64], b: &[f64]) -> Result<WelchComponents, StatError> {
    let ca = prepare(a, 2)?;
    let cb = prepare(b, 2)?;
    let sa = ca.sd(ca.sum_squares(a)?, a.len() - 1)?;
    let sb = cb.sd(cb.sum_squares(b)?, b.len() - 1)?;
    if sa == 0.0 && sb == 0.0 {
        return Err(StatError::DegenerateVariance);
    }
    if (sa > 0.0 && sa < f64::MIN_POSITIVE) || (sb > 0.0 && sb < f64::MIN_POSITIVE) {
        return Err(StatError::InvalidInputOrRange);
    }
    let (u, v) = (sa / (a.len() as f64).sqrt(), sb / (b.len() as f64).sqrt());
    if (sa != 0.0 && u < f64::MIN_POSITIVE) || (sb != 0.0 && v < f64::MIN_POSITIVE) {
        return Err(StatError::InvalidInputOrRange);
    }
    let se = finite(u.hypot(v))?;
    if se < f64::MIN_POSITIVE {
        return Err(StatError::InvalidInputOrRange);
    }
    let mut contrast = Sum::default();
    // Keep each split mean intact until the contrast is formed.
    for term in [ca.origin, -cb.origin, ca.offset, -cb.offset] {
        contrast.add(term);
    }
    let mean_difference = finite(contrast.total())?;
    let statistic = finite(mean_difference / se)?;
    if mean_difference != 0.0 && statistic.abs() < f64::MIN_POSITIVE {
        return Err(StatError::InvalidInputOrRange);
    }
    let df = finite(
        1.0 / ((u / se).powi(4) / (a.len() - 1) as f64 + (v / se).powi(4) / (b.len() - 1) as f64),
    )?;
    if df <= 0.0 {
        return Err(StatError::InvalidInputOrRange);
    }
    Ok(WelchComponents {
        mean_difference,
        standard_error: se,
        statistic,
        df,
    })
}
