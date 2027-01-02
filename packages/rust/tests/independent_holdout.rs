use statcore_engine::{moments, pearson_r, welch_components};
fn parse(s: &str) -> Vec<f64> {
    s.split(',').map(|s| s.parse().unwrap()).collect()
}
fn close(a: f64, b: f64, i: usize, j: usize) {
    let tol = if b == 0.0 { 1e-13 } else { b.abs() * 3e-10 };
    assert!((a - b).abs() <= tol, "row {i}, field {j}: {a:e} != {b:e}");
}
#[test]
fn independently_generated_holdout() {
    let mut rows = 0;
    for (i, line) in include_str!("independent_holdout.txt").lines().enumerate() {
        let p: Vec<_> = line.split('|').collect();
        let a = parse(p[0]);
        let b = parse(p[1]);
        let expected = parse(p[2]);
        assert_eq!(expected.len(), 8);
        let m = moments(&a).unwrap();
        let w = welch_components(&a, &b).unwrap();
        let r = pearson_r(&a, &b).unwrap();
        let actual = [
            m.mean,
            m.variance,
            m.sample_variance.unwrap(),
            r,
            w.mean_difference,
            w.standard_error,
            w.statistic,
            w.df,
        ];
        for (j, (&x, &y)) in actual.iter().zip(&expected).enumerate() {
            close(x, y, i, j);
        }
        rows += 1;
    }
    assert_eq!(rows, 120);
}
