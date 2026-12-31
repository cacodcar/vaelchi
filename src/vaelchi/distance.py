"""Scalar distances and explicit alignment diagnostics."""

import numpy as np

from . import _native
from ._validation import MATRIX, array, flat, integer, require, scalar


def euclidean(x, y):
    """Return the Euclidean norm over all steps and features."""
    a, b = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    require(a.shape == b.shape, "incompatible observation shapes")
    return _native.euclidean(a.ravel(), b.ravel())


def _cost(fn, x, y):
    value = scalar(fn(x, y))
    require(value >= 0, "distance must be nonnegative")
    return value


def _alignment(x, y, distance, window, matrix):
    require(callable(distance), "distance must be callable")
    require(x.ndim == y.ndim == MATRIX, "expected one sequence per input")
    bound = None if window is None else integer(window)
    callback = (
        None
        if distance is euclidean
        else lambda i, j: _cost(distance, x[i], y[j])
    )
    return _native.dtw(x, y, bound, matrix, callback)


def dtw(
    x, y, *, distance=euclidean, independent=False, aggregate=sum, window=None
):
    """Return closed-end DTW cost with shared or per-feature paths."""
    a, b = array(x), array(y)
    if not independent:
        return _alignment(a, b, distance, window, False)[0][0]
    require(
        a.shape[1:] == b.shape[1:] and a.ndim == MATRIX,
        "expected matching features",
    )
    costs = [
        _alignment(u[:, None], v[:, None], distance, window, False)[0][0]
        for u, v in zip(a.T, b.T)
    ]
    result = scalar(aggregate(costs))
    require(result >= 0, "negative aggregated distance")
    return result


def dtw_matrix(x, y, *, distance=euclidean, window=None):
    """Return accumulated costs with infinite padding and a zero origin."""
    return np.asarray(_alignment(array(x), array(y), distance, window, True))


def dtw_path(matrix):
    """Return chronological zero-based pairs, preferring diagonal ties."""
    a = np.asarray(matrix, dtype=float)
    require(a.ndim == MATRIX, "expected padded matrix")
    return np.asarray(_native.path(a), dtype=np.int64)


def pairwise(x, distance, condensed):
    """Store upper-triangle pairs in SciPy order or all directed costs."""
    require(callable(distance), "distance must be callable")
    require(
        condensed is None or isinstance(condensed, bool),
        "invalid condensed flag",
    )
    compact = (
        (distance is euclidean or distance is dtw)
        if condensed is None
        else condensed
    )
    n = len(x)
    if distance is euclidean:
        costs = np.asarray(_native.pairwise(flat(x), compact))
    else:
        costs = np.fromiter(
            (
                _cost(distance, r, x[j])
                for i, r in enumerate(x)
                for j in range(i + 1 if compact else 0, n)
            ),
            dtype=float,
        )
    return costs if compact else costs.reshape(n, n)
