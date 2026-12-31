"""Check scale, objectives, group ordering, convergence and PAM reuse."""

import weakref

import numpy as np
import pytest
from scipy.spatial.distance import pdist

from vaelchi import Data, centroid, dtw, euclidean

from .test_reference import TARGETS


@pytest.mark.parametrize("method", ["ahc", "kmeans"])
def test_scale(method):
    case = TARGETS["input-scale"]
    d = Data(case["inputs"]["x"])
    r = getattr(d, method)(k=2)
    np.testing.assert_array_equal(r.labels, [0, 0, 1, 1])
    np.testing.assert_equal(r.representative_indices, (0, 2))
    np.testing.assert_equal(r.objective, 2.5)
    np.testing.assert_equal(dict(r.errors), case["expected"]["errors"])
    s = getattr(d.standardize(inplace=False), method)(2)
    np.testing.assert_allclose(s.objective, 2.5 / d.values.var())
    np.testing.assert_array_equal(s.labels, r.labels)


@pytest.mark.parametrize("method", ["ahc", "kmeans", "kmedoids"])
def test_interleaved_groups(method):
    d = Data([0, 10, 2, 14])
    fit = getattr(d, method)
    groups = ["A", "B", "A", "B"]
    r = fit(1, groups=groups, representative=centroid)
    np.testing.assert_array_equal(r.labels, [0, 1, 0, 1])
    np.testing.assert_array_equal(r.counts, [2, 2])
    np.testing.assert_array_equal(r.reconstruct()[:, 0], [1, 12, 1, 12])
    np.testing.assert_equal(r.objective, 6 if method == "kmedoids" else 10)
    s = fit(1, groups=groups, sample_weight=[1, 2, 3, 1])
    np.testing.assert_equal(s.representative_indices, (2, 1))
    np.testing.assert_array_equal(s.weights, [4, 3])
    with pytest.raises(ValueError, match="group 'B'"):
        fit(2, groups=groups, sample_weight=[1, 1, 1, 0])


def test_ward():
    for name in ("ward-separated", "ward-weighted"):
        case = TARGETS[name]
        p = case["inputs"]
        r = Data(p["x"]).ahc(p["k"], sample_weight=p["sample_weight"])
        np.testing.assert_array_equal(r.labels, case["expected"]["labels"])
        np.testing.assert_allclose(r.objective, case["expected"]["objective"])
        np.testing.assert_equal(r.converged, None)
    for v in (999, -1):
        r = Data([0, v, 10]).ahc(2, sample_weight=[1, 0, 1])
        np.testing.assert_array_equal(r.labels, [0, 0, 1])
        np.testing.assert_equal(r.representative_indices, (0, 2))
        np.testing.assert_equal(r.objective, 0)


def test_budget_and_counts():
    with pytest.raises(ValueError, match="distinct"):
        Data([1, 1, 1, 8, 8]).kmeans(3)
    for fit in (Data([0, 3, 4]).kmeans, Data([0, 1, 2, 4, 5, 6]).kmedoids):
        with pytest.raises(ValueError, match="converge"):
            fit(2, max_iter=1)
        with pytest.warns(RuntimeWarning):
            r = fit(2, max_iter=1, allow_unconverged=True)
        np.testing.assert_equal(r.stop_reason, "max_iter")
        np.testing.assert_equal(r.iterations, 1)
        np.testing.assert_equal(r.starts_converged, 0)
    r = Data([2, 2]).kmeans(1, max_iter=1, tol=0)
    np.testing.assert_equal(r.converged, True)
    np.testing.assert_equal(r.starts_attempted, 10)


def test_compose_partitions():
    d = Data(np.arange(365.0))
    a = d.kmeans(100)
    b = Data(a.representatives).kmeans(12, sample_weight=a.weights)
    np.testing.assert_equal(b.counts.sum(), 100)
    np.testing.assert_array_equal(np.bincount(b.labels[a.labels]), b.weights)
    np.testing.assert_equal(b.weights.sum(), 365)


def test_pam_swap_and_weight():
    d = Data([0, 1, 2, 4, 5, 6])
    expected = TARGETS["pam-swap"]["expected"]
    np.testing.assert_array_equal(d.pairwise(), expected["condensed"])
    for distance in (dtw, euclidean):
        for compact in (True, False):
            matrix = d.pairwise(distance, condensed=compact)
            r = d.kmedoids(2, precomputed=matrix)
            np.testing.assert_array_equal(r.labels, expected["labels"])
            np.testing.assert_equal(r.representative_indices, (1, 4))
            np.testing.assert_equal(r.objective, 4)
            np.testing.assert_equal(
                r.to_dict(), d.kmedoids(2, distance=distance).to_dict()
            )
    weighted = Data([0, 4, 10]).kmedoids(1, sample_weight=[5, 1, 1])
    np.testing.assert_equal(weighted.objective, 14)
    np.testing.assert_equal(weighted.representative_indices, (0,))
    r = Data([0, 4, 10]).kmedoids(
        1, precomputed=[[0, 1, 1], [6, 0, 2], [6, 1, 0]]
    )
    np.testing.assert_equal(r.representative_indices, (1,))


@pytest.mark.parametrize("n", [1, 2, 7])
def test_condensed(n):
    x = np.arange(n * 3.0).reshape(n, 3)
    np.testing.assert_allclose(Data(x).pairwise(), pdist(x))


def test_pairwise_reuse():
    calls = []

    def cost(a, b):
        calls.append(None)
        return np.linalg.norm(a - b)

    d = Data([0, 1, 5, 7])
    dense = d.pairwise(cost)
    np.testing.assert_equal(len(calls), 16)
    calls.clear()
    compact = d.pairwise(cost, condensed=True)
    np.testing.assert_equal(len(calls), 6)
    before = compact.copy()
    ref = weakref.ref(compact)
    for k in (1, 2):
        direct = d.kmedoids(k, distance=cost)
        calls.clear()
        for matrix in (compact, dense):
            s = d.kmedoids(k, distance=cost, precomputed=matrix)
            np.testing.assert_equal(s.to_dict(), direct.to_dict())
        np.testing.assert_equal(len(calls), 0)
    np.testing.assert_array_equal(compact, before)
    del compact
    np.testing.assert_equal(ref(), None)
    directed = d.pairwise(lambda a, b: 1 + a[0] + 2 * b[0])
    np.testing.assert_array_equal(directed[0], [1, 3, 11, 15])
    for invalid in (directed, [1, 2], -before):
        with pytest.raises(ValueError):
            d.kmedoids(1, precomputed=invalid)
    with pytest.raises(ValueError):
        d.kmedoids(1, distance="dtw")
