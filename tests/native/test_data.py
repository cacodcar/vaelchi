"""Check borrowed storage, reductions, callbacks and result lifetimes."""

import gc
import json
import weakref
from dataclasses import FrozenInstanceError

import numpy as np
import pytest

from vaelchi import (
    ClusterResult,
    Data,
    Evaluation,
    centroid,
    evaluate,
    medoid,
    nearest_centroid,
)

from .test_reference import TARGETS


@pytest.mark.parametrize("step", [1, -1, 2])
def test_borrow_then_write(step):
    x = np.arange(12.0)[::step]
    d = Data(x)
    isolated = Data(x, copy=True)
    before = x.copy()
    x[0] = 50
    np.testing.assert_equal(d.values[0, 0], 50)
    np.testing.assert_array_equal(isolated.values[:, 0], before)
    x.flags.writeable = False
    np.testing.assert_equal(d.normalize() is d, True)
    np.testing.assert_array_equal(d.values[:, 0], x / 50)
    np.testing.assert_equal(x[0], 50)
    d.normalize()
    del x
    np.testing.assert_equal(d.values[0, 0], 1)


def test_reshape_is_atomic():
    x = np.arange(8760.0)
    d = Data(x)
    with pytest.raises(ValueError, match=r"8760.*168.*24"):
        d.reshape(168)
    np.testing.assert_array_equal(d.values[:, 0], x)
    np.testing.assert_equal(
        d.trim(24, inplace=False).reshape(168).shape, (52, 168, 1)
    )
    np.testing.assert_equal(
        d.pad(144, value=0, inplace=False).reshape(168).shape, (53, 168, 1)
    )
    for n in (-1, True, 8760, 1.5):
        with pytest.raises(ValueError):
            d.trim(n)
    np.testing.assert_equal(d.reshape(24, inplace=False).shape, (365, 24, 1))


def test_axis_omission():
    case = TARGETS["axis-omission"]
    d = Data(*case["inputs"]["features"]).reshape(2)
    np.testing.assert_allclose(
        d.standardize(inplace=False).values, case["expected"]["omitted"]
    )
    np.testing.assert_allclose(
        d.standardize(None, inplace=False).values,
        case["expected"]["axis_none"],
    )
    x = d.values
    for axes in (0, -1, (0, 2)):
        expected = (x - x.mean(axis=axes, keepdims=True)) / x.std(
            axis=axes, keepdims=True
        )
        np.testing.assert_allclose(
            d.standardize(axes, inplace=False).values, expected
        )
    np.testing.assert_array_equal(
        Data([2, 2]).standardize().values, [[0], [0]]
    )
    np.testing.assert_array_equal(
        Data([-1, 0], [0, 0]).normalize().values, [[-1, 0], [0, 0]]
    )


def test_local_index_maps_to_source():
    labels = ["a"] * 18
    for i in (4, 11, 17):
        labels[i] = "b"
    w = np.ones(18)
    w[[11, 17]] = [0, 3]
    eligible = (4, 17)

    def choose(x, *, sample_weight):
        if x[0, 0] == eligible[0]:
            np.testing.assert_array_equal(x, [[4], [17]])
            np.testing.assert_array_equal(sample_weight, [1, 3])
        return 1

    d = Data(np.arange(18))
    r = d.represent(labels, representative=choose, sample_weight=w)
    np.testing.assert_equal(r.representative_indices, (1, 17))
    np.testing.assert_equal(r.cluster_ids, ("a", "b"))
    s = d.represent(labels, representative=lambda a: a[-1])
    np.testing.assert_equal(s.representative_indices, (None, None))
    np.testing.assert_equal(s.objective, None)


def test_immutable_outputs():
    x = np.arange(6.0)
    ref = weakref.ref(x)
    r = Data(x).represent(
        [0, 0, -1, -1, 1, 1], representative=nearest_centroid
    )
    del x
    gc.collect()
    np.testing.assert_equal(ref(), None)
    np.testing.assert_equal(r.cluster_ids, (0, -1, 1))
    np.testing.assert_array_equal(r.labels, [0, 0, 1, 1, 2, 2])
    for a in (
        r.labels,
        r.counts,
        r.weights,
        r.representatives,
        r.feature_errors["sse"],
    ):
        with pytest.raises(ValueError):
            a.flags.writeable = True
        with pytest.raises(ValueError):
            a.base.flags.writeable = True
        if np.lib.NumpyVersion(np.__version__) >= "2.5.0":
            with pytest.warns(DeprecationWarning):
                a.shape = (-1, 1)
        else:
            a.shape = (-1, 1)
    with pytest.raises(FrozenInstanceError):
        r.objective = 0
    with pytest.raises(TypeError):
        r.errors["sse"] = 0
    copy = json.loads(json.dumps(r.to_dict()))
    copy["labels"][0] = 2
    np.testing.assert_array_equal(r.reconstruct()[:, 0], [0, 0, 2, 2, 4, 4])
    np.testing.assert_equal(r.feature_errors["sse"].shape, (1,))
    np.testing.assert_equal(r.errors is r.evaluation.errors, True)
    np.testing.assert_equal(
        r.feature_errors is r.evaluation.feature_errors, True
    )


def test_weighted_errors():
    d = Data([0, 3, 4])
    w = [1, 0, 3]
    for selector in (nearest_centroid, centroid):
        target = TARGETS["weighted-" + selector.__name__]["expected"]
        r = d.kmeans(1, sample_weight=w, representative=selector)
        np.testing.assert_equal(isinstance(r, ClusterResult), True)
        np.testing.assert_equal(dict(r.errors), target["errors"])
        np.testing.assert_equal(r.objective, 12)
        s = d.represent(r.labels, representative=selector, sample_weight=w)
        np.testing.assert_equal(
            s.representative_indices, tuple(target["representative_indices"])
        )
        np.testing.assert_equal(s.reconstruction_error, r.reconstruction_error)
        np.testing.assert_equal(s.objective, None)


def test_rescore():
    d = Data([0, 3, 4])
    r = d.kmeans(1, sample_weight=[1, 0, 3])
    with pytest.raises(ValueError, match="sample_weight"):
        r.evaluate(d)
    for w, sse in zip(([1, 0, 3], None, [3, 0, 1]), (16, 17, 48)):
        np.testing.assert_equal(
            r.evaluate(d, sample_weight=w).errors["sse"], sse
        )
        np.testing.assert_equal(
            evaluate(d, r.reconstruct(), sample_weight=w).errors["sse"], sse
        )
    np.testing.assert_equal(r.reconstruction_error, 16)


def test_peak_by_feature():
    def peak(x, y):
        return abs(x.max() - y.max())

    d = Data([[10, 2], [8, 7]])
    r = d.ahc(1)
    e = r.evaluate(d, errors={"peak": peak})
    np.testing.assert_equal(isinstance(e, Evaluation), True)
    np.testing.assert_equal(e.errors["peak"], 0)
    np.testing.assert_array_equal(e.feature_errors["peak"], [0, 5])
    np.testing.assert_equal("peak" in r.errors, False)
    calls = []

    def weighted(x, y, *, sample_weight):
        calls.append(len(x))
        np.testing.assert_array_equal(sample_weight, [2])
        return peak(x, y)

    r.evaluate(d, sample_weight=[2, 0], errors={"metric": weighted})
    np.testing.assert_equal(calls, [1, 1, 1])


def test_validation_and_callbacks():
    d = Data([0, 1, 2, 7, 20])
    for fn, index in [(centroid, None), (nearest_centroid, 3), (medoid, 2)]:
        np.testing.assert_equal(
            d.kmeans(1, representative=fn).representative_indices, (index,)
        )
    for labels in ([None] * 5, [np.nan] * 5, [1, 2]):
        with pytest.raises(ValueError):
            d.represent(labels, representative=medoid)
    for w in ([0] * 5, [1, -1, 1, 1, 1], [np.inf] * 5, [1]):
        with pytest.raises(ValueError):
            d.ahc(1, sample_weight=w)
    with pytest.raises(ValueError):
        d.represent(
            [0, 1, 1, 1, 1],
            representative=medoid,
            sample_weight=[0, 1, 1, 1, 1],
        )
    for invalid in (-1, 5, np.ones(2), None):
        with pytest.raises(ValueError):
            d.ahc(1, representative=lambda _x, v=invalid: v)
    calls = []

    def broken(x, *, sample_weight):
        calls.append(len(x))
        message = "inside callback"
        raise TypeError(message)

    with pytest.raises(TypeError, match="inside callback"):
        d.ahc(1, sample_weight=np.ones(5), representative=broken)
    np.testing.assert_equal(calls, [5])


def test_constant_and_multistep():
    np.testing.assert_array_equal(
        Data([0.1] * 3).standardize().values, np.zeros((3, 1))
    )
    x = np.arange(24.0).reshape(4, 3, 2)
    w = np.array([1.0, 2.0, 0.0, 4.0])
    r = Data(x).ahc(1, sample_weight=w, representative=centroid)
    expected = np.average(x, axis=0, weights=w)
    np.testing.assert_allclose(r.representatives[0], expected)
    mse = np.average(((x - expected) ** 2).mean(axis=1), weights=w, axis=0)
    np.testing.assert_allclose(r.feature_errors["mse"], mse)
    np.testing.assert_allclose(r.errors["rmse"], np.sqrt(mse.mean()))
