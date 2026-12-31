use vaelchi_core::distance::Metric;

#[test]
fn euclidean_preserves_the_norm_across_scales() {
    for scale in [1e-200, 1e-155, 1., 1e155, 1e200] {
        let d = Metric::Euclidean
            .cost(&[3. * scale, 4. * scale], &[0., 0.])
            .unwrap();
        assert!((d / scale - 5.).abs() < 1e-12);
        let scalar = Metric::Euclidean.cost(&[-scale], &[0.]).unwrap();
        assert_eq!(scalar, scale);
    }
    assert_eq!(Metric::Euclidean.cost(&[0., 1.], &[0., 1.]).unwrap(), 0.);
    assert!(Metric::Euclidean.cost(&[-1e308], &[1e308]).is_err());
}
