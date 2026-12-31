use vaelchi_core::{distance, errors, fit, pam::Costs, select, Rows};

#[test]
fn weighted_reconstruction() {
    let x: Rows = vec![vec![0.], vec![3.], vec![4.]];
    let w = [1., 0., 3.];
    let f = fit::kmeans(&x, &w, &[vec![0.5]], 10, 0., false).unwrap();
    assert_eq!(f.objective, 12.);
    for (name, index, sse) in [("centroid", None, 12.), ("nearest", Some(2), 16.)] {
        let (y, i) = select(&x, &w, name).unwrap();
        assert_eq!(i, index);
        let stats = errors(&x, &[y], &f.labels, &w, 1).unwrap();
        assert_eq!(stats[0][0], sse);
    }
}
#[test]
fn ward_and_pam() {
    let x = vec![vec![0.], vec![3.], vec![7.]];
    let f = fit::ward(&x, &[10., 10., 1.], 2).unwrap();
    assert_eq!(f.labels, [0, 1, 1]);
    assert!((f.objective - 160. / 11.).abs() < 1e-12);
    let d = Costs {
        values: &[4., 10., 6.],
        rows: &[0, 1, 2],
        n: 3,
    };
    let f = d.fit(&[5., 1., 1.], 1, 10, false).unwrap();
    assert_eq!(f.medoids, [0]);
    assert_eq!(f.objective, 14.);
}
#[test]
fn bounded_alignment() {
    let d = distance::dtw::<&str>(2, 1, Some(1), true, |i, _| Ok(i as f64 * 10.)).unwrap();
    assert_eq!(d[2][1], 10.);
    assert_eq!(distance::path(&d).unwrap(), [[0, 0], [1, 0]]);
    assert!(distance::dtw::<&str>(2, 1, Some(0), false, |_, _| Ok(0.)).is_err());
}
