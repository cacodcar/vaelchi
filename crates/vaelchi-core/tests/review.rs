//! Independent checks for numerical ranges, index mapping and distance access.
use vaelchi_core::{
    distance::Metric,
    fit,
    pam::{Costs, Dissimilarity},
    represent, scale, select,
};

#[test]
fn structured_costs() {
    let x = [vec![0., 0.], vec![3., 4.]];
    for (independent, expected) in [(false, 5.), (true, 7.)] {
        let metric = Metric::Dtw {
            features: 2,
            independent,
            window: Some(0),
        };
        assert_eq!(metric.pairwise(&x, true).unwrap(), [expected]);
        assert_eq!(
            metric.pairwise(&x, false).unwrap(),
            [0., expected, expected, 0.]
        );
        assert!(metric.cost(&x[0], &[3., 4., 5.]).is_err());
    }
}

#[test]
fn weighted_members_in_original_order() {
    let x = [[0.], [7.], [3.], [4.], [12.]];
    let weights = [1., 2., 0., 3., 3.];
    let labels = [0, 1, 0, 0, 1];
    let summary = |method| represent(&x, &weights, &labels, 2, method).unwrap();
    assert_eq!(summary("centroid"), [(vec![3.], None), (vec![10.], None)]);
    for selector in ["nearest", "medoid"] {
        assert_eq!(
            summary(selector),
            [(vec![4.], Some(3)), (vec![12.], Some(4))]
        );
    }
    assert!(represent(&x, &weights, &labels, 3, "nearest").is_err());
}

#[test]
fn weighted_directed_access() {
    let dense = [0., 1., 1., 6., 0., 2., 6., 1., 0.];
    let supplied = Costs {
        values: &dense,
        rows: &[0, 1, 2],
        n: 3,
    };
    let on_demand = |i: usize, j: usize| Ok::<_, &'static str>(dense[3 * i + j]);
    let weights = [1., 1., 2.];
    for fit in [
        supplied.fit(&weights, 1, 10, false).unwrap(),
        on_demand.solve(&weights, 1, 10, false).unwrap(),
    ] {
        assert_eq!(fit.medoids, [1]);
        assert_eq!(fit.objective, 3.);
    }
}

#[test]
fn stable_reductions() {
    let mut x = [[0., 1e-180].to_vec(), [-1e308, 1e308].to_vec()];
    scale(&mut x, true).unwrap();
    assert_eq!(x, [vec![-1., 1.], vec![-1., 1.]]);
    let (center, _) = select(&[[1e308], [1e308]], &[3., 7.], "centroid").unwrap();
    assert_eq!(center, [1e308]);
    let f = fit::ward(&[vec![0.], vec![10e-180], vec![11e-180]], &[1.; 3], 2).unwrap();
    assert_eq!(f.labels, [0, 1, 1]);
}
