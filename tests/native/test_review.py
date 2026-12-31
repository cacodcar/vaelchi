"""Regressions from the stage 1 and 2 contract review."""

from functools import partial

import numpy as np
import pytest

from vaelchi import Data, _native, centroid, dtw, evaluate, nearest_centroid


@pytest.mark.parametrize(
    "distance",
    [
        dtw,
        partial(dtw, window=0),
        partial(dtw, distance=lambda a, b: np.linalg.norm(a - b)),
    ],
)
def test_flat_dtw_preserves_features(distance):
    data = Data([[0, 0], [0, 4], [2, 1]])
    days = data.reshape(1, inplace=False)
    expected = np.array([4.0, np.sqrt(5.0), np.sqrt(13.0)])
    for d in (data, days):
        costs = d.pairwise(distance, condensed=True)
        np.testing.assert_allclose(costs, expected)
        for matrix in (None, costs):
            r = d.kmedoids(1, distance=distance, precomputed=matrix)
            np.testing.assert_equal(r.representative_indices, (2,))
            np.testing.assert_allclose(r.objective, expected[1:].sum())


def test_exports_cannot_change_borrowed_storage():
    x = np.arange(6.0)[::-1]
    d = Data(x).reshape(2)
    d.values[0, 1, 0] = 70
    np.asarray(d)[1, 0, 0] = 90
    np.testing.assert_array_equal(x, np.arange(6.0)[::-1])
    x[0] = 15
    np.testing.assert_equal(d.values[0, 0, 0], 15)
    np.testing.assert_equal(
        d.ahc(1).evaluate(d).errors["sse"], d.ahc(1).reconstruction_error
    )


def test_local_distance_arguments_are_isolated():
    def distance(a, b):
        cost = np.linalg.norm(a - b)
        a[...] = b[...] = 9.0
        return cost

    x = np.arange(3.0)
    np.testing.assert_array_equal(
        Data(x).pairwise(distance, condensed=True), [1, 2, 1]
    )
    np.testing.assert_equal(dtw(x, x, distance=distance), 0)
    np.testing.assert_array_equal(x, np.arange(3.0))


def test_selector_sees_one_snapshot():
    x = np.array([0.0, 2.0, 10.0, 12.0])
    w = np.ones(4)

    def select(members, *, sample_weight):
        w[1] = 100
        x[:] = 500
        sample_weight[:] = 0
        members[:] = 0
        return 0

    r = Data(x).ahc(2, sample_weight=w, representative=select)
    np.testing.assert_array_equal(r.weights, [2, 2])
    np.testing.assert_array_equal(r.representatives, [[0], [10]])
    np.testing.assert_equal(r.reconstruction_error, 8)
    np.testing.assert_equal(r.objective, 4)


def test_metrics_do_not_share_callback_inputs():
    w = np.ones(2)

    def mutate(a, b, *, sample_weight):
        total = (a - b).sum() + sample_weight.sum()
        a[:] = b[:] = sample_weight[:] = w[:] = 0
        return total

    e = evaluate(
        [1, 3],
        [0, 0],
        sample_weight=w,
        errors={"first": mutate, "second": mutate},
    )
    for name in ("first", "second"):
        np.testing.assert_equal(e.errors[name], 6)
        np.testing.assert_array_equal(e.feature_errors[name], [6])


def test_pam_propagates_callback_exception():
    class Unavailable(ValueError):
        pass

    failure = Unavailable("source unavailable")

    def distance(_a, _b):
        raise failure

    with pytest.raises(Unavailable) as caught:
        Data([1, 2]).kmedoids(1, distance=distance)
    np.testing.assert_equal(caught.value is failure, True)


def test_pam_zero_cost_membership():
    costs = [
        [0, 0, 1, 1, 4, 4],
        [0, 0, 4, 4, 1, 1],
        [1, 4, 0, 4, 4, 4],
        [1, 4, 4, 0, 4, 4],
        [4, 1, 4, 4, 0, 4],
        [4, 1, 4, 4, 4, 0],
    ]
    r = Data(range(6)).kmedoids(2, precomputed=costs)
    np.testing.assert_equal(r.representative_indices, (0, 1))
    np.testing.assert_array_equal(r.labels, [0, 1, 0, 0, 1, 1])
    np.testing.assert_equal(r.objective, 4)
    with pytest.raises(ValueError):
        Data([1, 1, 8, 8]).kmedoids(3, allow_unconverged=True)


def test_finite_means_and_scaling():
    x = np.full((2, 1), 1e308)
    np.testing.assert_array_equal(centroid(x), [1e308])
    np.testing.assert_array_equal(centroid([[1e16], [1], [-1e16]]), [1 / 3])
    for fit in (Data(x).ahc, Data(x).kmeans):
        np.testing.assert_array_equal(
            fit(1, representative=centroid).representatives, x[:1]
        )
    for scale in (1e-180, 1e308):
        np.testing.assert_allclose(
            Data([0, scale]).standardize().values[:, 0], [-1, 1]
        )


def test_diagnostic_context():
    with pytest.raises(ValueError, match="k=3"):
        Data([1, 1, 8, 8]).kmeans(3)
    with pytest.raises(ValueError, match="max_iter=1"):
        Data([0, 3, 4]).kmeans(2, max_iter=1)
    with pytest.raises(ValueError, match="B"):
        Data([0, 3, 4]).represent(
            ["A", "A", "B"],
            sample_weight=[1, 1, 0],
            representative=nearest_centroid,
        )
    with pytest.raises(ValueError, match=r"minimum.*2"):
        dtw([1] * 3, [1] * 5, window=1)


def test_extreme_distances_keep_their_order():
    for scale in (1e-180, 1e180):
        r = Data([0, scale]).kmeans(2)
        np.testing.assert_array_equal(r.labels, [0, 1])
        np.testing.assert_equal(r.objective, 0)
    r = Data([0, 10e-180, 11e-180]).ahc(2)
    np.testing.assert_array_equal(r.labels, [0, 1, 1])
    e = evaluate([0, 0, 0], [1e16, 1, -1e16])
    np.testing.assert_equal(e.errors["bias"], 1 / 3)


def test_reject_bad_self_cost_even_for_zero_weight():
    data = Data([0, 1, 2])

    def distance(a, b):
        return a[0] if a[0] == b[0] == 1 else abs(a[0] - b[0])

    for matrix in (None, data.pairwise(distance)):
        with pytest.raises(ValueError, match="diagonal"):
            data.kmedoids(
                1,
                distance=distance,
                precomputed=matrix,
                sample_weight=[1, 0, 1],
            )


def test_builtin_dispatch_and_precomputed_input(monkeypatch):
    native_pairs = _native.pairwise
    native_reps = _native.represent
    counts = []

    def pairs(*args):
        counts.append("pairs")
        result = native_pairs(*args)
        np.testing.assert_equal(isinstance(result, np.ndarray), True)
        return result

    def reps(*args):
        counts.append("represent")
        return native_reps(*args)

    monkeypatch.setattr(_native, "pairwise", pairs)
    monkeypatch.setattr(_native, "represent", reps)
    d = Data(np.arange(32.0).reshape(8, 2, 2))
    metric = partial(dtw, window=0, independent=True)
    costs = d.pairwise(metric)
    costs.flags.writeable = False
    options = {
        "groups": ["A", "B"] * 4,
        "sample_weight": [3, 1, 2, 0, 0, 2, 4, 3],
        "distance": metric,
        "representative": centroid,
    }
    a = d.kmedoids(2, **options)
    b = d.kmedoids(2, precomputed=costs, **options)
    np.testing.assert_equal(a.to_dict(), b.to_dict())
    np.testing.assert_equal(counts, ["pairs", "represent", "represent"])
    np.testing.assert_array_equal(costs[:7], 16 * np.arange(1, 8))


@pytest.mark.parametrize("method", ["ahc", "kmeans", "kmedoids"])
def test_interleaved_weighted_sources(method):
    values = np.array([0, 2, 2, 12, 12, 15, 8, 5])
    w = np.array([3, 1, 2, 0, 0, 2, 4, 3])
    groups = np.arange(len(w)) % 2
    fit = getattr(Data(values), method)
    result = fit(2, groups=groups, sample_weight=w)
    total = 0.0
    for j in (0, 1):
        ix = np.flatnonzero(groups == j)
        local = getattr(Data(values[ix]), method)(k=2, sample_weight=w[ix])
        np.testing.assert_array_equal(
            result.reconstruct()[ix], local.reconstruct()
        )
        total += local.objective
    np.testing.assert_allclose(result.objective, total)
    for j, i in enumerate(result.representative_indices):
        np.testing.assert_equal(result.labels[i], j)
        np.testing.assert_equal(w[i] > 0, True)
    residual = result.reconstruct()[:, 0] - values
    np.testing.assert_allclose(result.reconstruction_error, w @ residual**2)


def test_restart_selection_uses_eligible_run():
    d = Data([0, 1, 4, 7, 8, 13])
    # Seed 1333 draws [4, 13] then [0, 1] under weighted K-means++.
    options = {"random_state": 1333, "n_init": 2, "max_iter": 2, "tol": 0}
    settled = d.kmeans(2, **options)
    with pytest.warns(RuntimeWarning, match="max_iter=2"):
        other = d.kmeans(2, allow_unconverged=True, **options)
    for r, objective, converged in ((settled, 50, True), (other, 42.5, False)):
        np.testing.assert_equal(r.converged, converged)
        np.testing.assert_equal(r.starts_attempted, 2)
        np.testing.assert_equal(r.starts_converged, 1)
        np.testing.assert_equal(r.objective, objective)
        means = d.represent(r.labels, representative=centroid)
        np.testing.assert_equal(means.reconstruction_error, objective)


def test_weighted_error_totals_and_feature_order():
    x = np.arange(24.0).reshape(4, 3, 2)
    x[1] += 1e6
    x[:, :, 1] *= 3
    w = np.array([1, 0, 3, 4])
    y = np.stack([x[0], x[0], x[3], x[3]])
    e = evaluate(x, y, sample_weight=w)
    reverse = evaluate(x[..., ::-1], y[..., ::-1], sample_weight=w)
    delta = y - x
    sse = (w[:, None, None] * delta**2).sum((0, 1))
    count = w.sum() * x.shape[1]
    expected = {
        "sse": sse,
        "mse": sse / count,
        "rmse": (sse / count) ** 0.5,
        "mae": (w[:, None, None] * abs(delta)).sum((0, 1)) / count,
        "bias": (w[:, None, None] * delta).sum((0, 1)) / count,
        "max_abs": abs(delta[w > 0]).max((0, 1)),
    }
    for key, value in expected.items():
        np.testing.assert_allclose(e.feature_errors[key], value)
        np.testing.assert_allclose(reverse.feature_errors[key], value[::-1])
        np.testing.assert_allclose(e.errors[key], reverse.errors[key])
