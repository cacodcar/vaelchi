"""Scalar distances, alignment diagnostics and structured observations."""

from functools import partial

import numpy as np

from . import _native
from ._validation import MATRIX, array, flat, integer, require, scalar


def euclidean(x, y):
    """Return the Euclidean norm over all steps and features."""
    a, b = np.asarray(x, dtype=float), np.asarray(y, dtype=float)
    require(a.shape == b.shape, "incompatible observation shapes")
    return _native.euclidean(a.ravel(), b.ravel())


def _cost(fn, x, y):
    # Give the callable private copies, even for overlapping input views.
    value = scalar(fn(x.copy(), y.copy()))
    require(value >= 0, "distance must be nonnegative")
    return value


def _inputs(x, y, distance, window):
    require(callable(distance), "distance must be callable")
    a, b = array(x), array(y)
    require(a.ndim == b.ndim == MATRIX, "expected one sequence per input")
    require(a.shape[1] == b.shape[1], "expected matching features")
    if window is not None:
        window = integer(window)
        minimum = abs(len(a) - len(b))
        require(
            window >= minimum,
            f"window={window}, minimum feasible width is {minimum}",
        )
    if distance is not euclidean:
        return a.copy(), b.copy(), window
    return a, b, window


def _alignment(x, y, distance, window, *, matrix):
    callback = (
        None
        if distance is euclidean
        else lambda i, j: _cost(distance, x[i], y[j])
    )
    return _native.dtw(x, y, window, matrix, callback)


def dtw(
    x, y, *, distance=euclidean, independent=False, aggregate=sum, window=None
):
    """Return closed-end DTW cost with shared or per-feature paths."""
    a, b, bound = _inputs(x, y, distance, window)
    if distance is euclidean and (not independent or aggregate is sum):
        config = (a.shape[1], bool(independent), bound)
        return _native.alignment_cost(a.ravel(), b.ravel(), config)
    if not independent:
        return _alignment(a, b, distance, bound, matrix=False)[0][0]
    costs = [
        _alignment(u[:, None], v[:, None], distance, bound, matrix=False)[0][0]
        for u, v in zip(a.T, b.T)
    ]
    result = scalar(aggregate(costs))
    require(result >= 0, "negative aggregated distance")
    return result


def dtw_matrix(x, y, *, distance=euclidean, window=None):
    """Return accumulated costs with infinite padding and a zero origin."""
    a, b, bound = _inputs(x, y, distance, window)
    return np.asarray(_alignment(a, b, distance, bound, matrix=True))


def dtw_path(matrix):
    """Return chronological zero-based pairs, preferring diagonal ties."""
    a = np.asarray(matrix, dtype=float)
    require(a.ndim == MATRIX, "expected padded matrix")
    return np.asarray(_native.path(a), dtype=np.int64)


def _native_dtw(options):
    """Recognize configurations whose complete cost is known in Rust."""
    return (
        options.keys() <= {"distance", "independent", "aggregate", "window"}
        and options.get("distance", euclidean) is euclidean
        and options.get("aggregate", sum) is sum
    )


def resolve(x, distance):
    """Resolve a metric once. A flat feature vector is one DTW step."""
    require(callable(distance), "distance must be callable")
    direct = (0, False, None)
    if distance is euclidean:
        return direct, None
    configured = (
        isinstance(distance, partial)
        and distance.func is dtw
        and not distance.args
    )
    if distance is dtw or configured:
        options = distance.keywords if configured else {}
        if _native_dtw(options):
            window = options.get("window")
            bound = None if window is None else integer(window)
            return (
                x.shape[-1],
                bool(options.get("independent", False)),
                bound,
            ), None
        if x.ndim == MATRIX:
            x = x[:, None, :]

    def callback(i, j):
        return _cost(distance, x[i], x[j])

    return direct, callback


def pairwise(x, distance, condensed):
    """Store upper-triangle pairs in SciPy order or all directed costs."""
    require(
        condensed is None or isinstance(condensed, bool),
        "invalid condensed flag",
    )
    config, callback = resolve(x, distance)
    compact = callback is None if condensed is None else condensed
    n = len(x)
    if callback is None:
        costs = _native.pairwise(flat(x), compact, config)
    else:
        count = n * (n - 1) // 2 if compact else n * n
        costs = np.fromiter(
            (
                callback(i, j)
                for i in range(n)
                for j in range(i + 1 if compact else 0, n)
            ),
            dtype=float,
            count=count,
        )
    return costs if compact else costs.reshape(n, n)
