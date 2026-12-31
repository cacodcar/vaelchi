"""Compare scalar and explicit paths to independent small alignment cases."""

import numpy as np
import pytest

from vaelchi import dtw, dtw_matrix, dtw_path

from .test_reference import TARGETS


def test_dtw_endpoints():
    np.testing.assert_equal(dtw([0, 10], [10]), 10)
    np.testing.assert_array_equal(
        dtw_path(dtw_matrix([0, 10], [10])), [[0, 0], [1, 0]]
    )
    case = TARGETS["shared-vs-independent"]["inputs"]
    np.testing.assert_equal(dtw(**case), 2)
    np.testing.assert_equal(dtw(**case, independent=True), 0)
    np.testing.assert_equal(dtw([[0, 0]], [[3, 4]]), 5)
    np.testing.assert_equal(
        dtw([[0, 0]], [[3, 4]], distance=lambda x, y: sum(abs(x - y))), 7
    )


def test_independent_cost():
    x, y = [[0, 0, 0]], [[3, 4, 12]]
    for fn, answer in [
        (sum, 19),
        (np.linalg.norm, 13),
        (lambda a: np.dot(a, [0.2, 0.3, 0.5]), 7.8),
    ]:
        np.testing.assert_allclose(
            dtw(x, y, independent=True, aggregate=fn), answer
        )
    with pytest.raises(TypeError, match="scalar"):
        dtw(x, y, independent=True, aggregate=tuple)
    with pytest.raises(TypeError, match="scalar"):
        dtw(x, y, distance=lambda a, b: a - b)


def test_window():
    inputs = TARGETS["window"]["inputs"]
    x, y = inputs["x"], inputs["y"]
    for bound, answer in zip(inputs["windows"], [2, 0, 0]):
        matrix = dtw_matrix(x, y, window=bound)
        np.testing.assert_equal(matrix[-1, -1], answer)
        np.testing.assert_equal(dtw(x, y, window=bound), answer)
        path = dtw_path(matrix)
        if bound is not None:
            np.testing.assert_equal(
                (abs(path[:, 0] - path[:, 1]) <= bound).all(), True
            )
    with pytest.raises(ValueError):
        dtw([1] * 3, [1] * 5, window=1)
    np.testing.assert_equal(dtw([1] * 3, [1] * 5, window=2), 0)
    matrix[1, 2] = np.inf
    with pytest.raises(ValueError):
        dtw_path(matrix)
    with pytest.raises(ValueError):
        dtw([1e308], [-1e308])


def _enumerate(a, b, i, j, window):
    if abs(i - j) > window:
        return np.inf
    if i == j == 0:
        return abs(a[i] - b[j])
    return abs(a[i] - b[j]) + min(
        _enumerate(a, b, i - u, j - v, window)
        for u, v in ((1, 0), (0, 1), (1, 1))
        if i >= u and j >= v
    )


def test_short_paths():
    rng = np.random.default_rng(5)
    for n in range(1, 5):
        for m in range(1, 5):
            x, y = rng.integers(-4, 5, n), rng.integers(-4, 5, m)
            for bound in range(abs(n - m), max(n, m) + 1):
                expected = _enumerate(x, y, n - 1, m - 1, bound)
                cost = dtw(x, y, window=bound)
                np.testing.assert_equal(cost, expected)
                path = dtw_path(dtw_matrix(x, y, window=bound))
                np.testing.assert_equal(
                    sum(abs(x[i] - y[j]) for i, j in path), cost
                )
