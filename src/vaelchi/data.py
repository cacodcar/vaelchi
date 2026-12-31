"""Mutable observations and independent group fits."""

import warnings
from numbers import Integral
from types import MappingProxyType

import numpy as np

from . import _native
from ._validation import (
    OMITTED,
    array,
    flat,
    identifiers,
    integer,
    require,
    weights,
)
from .distance import euclidean, pairwise
from .evaluation import ClusterResult, _Buffer, score


def _select(members, sample_weight, method):
    x = np.asarray(members, dtype=float)
    w = weights(sample_weight, len(x))
    profile, index = _native.select(flat(x), w, method)
    return np.asarray(profile).reshape(x.shape[1:]) if index is None else index


def centroid(members, *, sample_weight=None):
    """Return a synthetic weighted mean profile."""
    return _select(members, sample_weight, "centroid")


def nearest_centroid(members, *, sample_weight=None):
    """Return the earliest eligible member closest to the weighted mean."""
    return _select(members, sample_weight, "nearest")


def medoid(members, *, sample_weight=None):
    """Minimize the sum of weighted Euclidean distances to a member."""
    return _select(members, sample_weight, "medoid")


def _profile(x, indices, selector, w):
    require(len(indices), "cluster has no positive weight")
    kwargs = {} if w is None else {"sample_weight": w[indices]}
    value = selector(x[indices], **kwargs)
    if isinstance(value, Integral):
        pos = integer(value)
        require(
            pos < len(indices), "representative index outside eligible members"
        )
        index = int(indices[pos])
        return x[index], index
    require(
        isinstance(value, np.ndarray) and value.shape == x.shape[1:],
        "expected member index or observation-shaped array",
    )
    return np.asarray(value, dtype=float).copy(), None


def _result(
    x,
    ids,
    labels,
    selector,
    *,
    sample_weight,
    errors,
    objective=None,
    diagnostics=(),
    sources=None,
):
    w = weights(sample_weight, len(x))
    counts = np.bincount(labels)
    totals = np.bincount(labels, weights=w)
    require((totals > 0).all(), "cluster has no positive weight")
    if sources is None:
        profiles = [
            _profile(
                x,
                np.flatnonzero((labels == j) & (w > 0)),
                selector,
                None if sample_weight is None else w,
            )
            for j in range(len(ids))
        ]
        reps = np.asarray([p[0] for p in profiles])
        sources = tuple(p[1] for p in profiles)
    else:
        reps = x[list(sources)]
    evaluation = score(x, reps, labels, sample_weight, errors)
    return ClusterResult(
        _Buffer.freeze(labels),
        _Buffer.freeze(reps),
        _Buffer.freeze(counts),
        _Buffer.freeze(totals),
        ids,
        sources,
        objective,
        sample_weight is not None,
        evaluation,
        diagnostics,
    )


def _diagnostic(group, cost, iterations, converged, starts):
    reason = None
    if converged is not None:
        reason = "converged" if converged else "max_iter"
    return MappingProxyType(
        {
            "group": group,
            "objective": cost,
            "iterations": iterations,
            "converged": converged,
            "stop_reason": reason,
            "starts_attempted": starts[0],
            "starts_converged": starts[1],
        }
    )


def _fit(
    data, k, groups, sample_weight, *, representative, errors, method, run
):
    x = data.values
    w = weights(sample_weight, len(x))
    g, group_ids = identifiers(
        np.zeros(len(x), dtype=int) if groups is None else groups, len(x)
    )
    labels = np.empty(len(x), dtype=int)
    objective = 0.0
    diagnostics = []
    chosen: list[int] = []
    for j, key in enumerate(group_ids):
        rows = np.flatnonzero(g == j)
        try:
            require(
                np.count_nonzero(w[rows]) >= k,
                "fewer than k positive observations",
            )
            local, cost, indices, it, done, starts, successes = run(
                rows, w[rows]
            )
            require(np.isfinite(objective + cost), "objective overflow")
        except ValueError as exc:
            message = f"{method} group {key!r}: {exc}"
            raise ValueError(message) from exc
        labels[rows] = np.asarray(local) + j * k
        chosen.extend(int(rows[i]) for i in indices)
        objective += cost
        diagnostics.append(
            _diagnostic(key, cost, it, done, (starts, successes))
        )
    labels, order = identifiers(labels, len(x))
    sources = (
        tuple(chosen[i] for i in order)
        if chosen and representative is None
        else None
    )
    selector = nearest_centroid if representative is None else representative
    result = _result(
        x,
        tuple(range(len(order))),
        labels,
        selector,
        sample_weight=sample_weight,
        errors=errors,
        objective=objective,
        diagnostics=tuple(diagnostics),
        sources=sources,
    )
    if result.converged is False:
        warnings.warn(
            f"{method} did not converge within max_iter",
            RuntimeWarning,
            stacklevel=3,
        )
    return result


class Data:
    """Aligned features with observations first and features last.

    A single matrix has one row per observation. Multiple vectors become
    columns. Compatible NumPy arrays are borrowed until a write or resize.
    """

    def __init__(self, *features, copy=False):
        require(len(features), "supply at least one feature")
        values = array(
            features[0] if len(features) == 1 else np.stack(features, axis=-1)
        )
        self._x = values.copy() if copy else values
        self._owned = copy or len(features) > 1

    @property
    def values(self):
        """Current observation values before or after detachment."""
        return self._x.view()

    @property
    def shape(self):
        return self._x.shape

    def __array__(self, dtype=None, copy=None):
        return np.asarray(self.values, dtype=dtype, copy=copy)

    def _replace(self, x, inplace):
        if not inplace:
            return Data(x, copy=True)
        if self._owned and x.shape == self.shape:
            self._x[...] = x
        else:
            self._x = x.copy()
        self._owned = True
        return self

    def reshape(self, period_length, *, inplace=True):
        """Group consecutive steps without dropping an incomplete period."""
        p = integer(period_length, 1)
        n = self._x.size // self.shape[-1]
        require(
            n % p == 0, f"length {n}, period_length {p}, remainder {n % p}"
        )
        view = self._x.reshape(-1, p, self.shape[-1])
        if not inplace:
            return Data(view, copy=True)
        self._x = view
        return self

    def trim(self, n, *, inplace=True):
        """Remove n trailing observations."""
        end = len(self._x) - integer(n)
        require(end > 0, "trim would remove all observations")
        return self._replace(self._x[:end], inplace)

    def pad(self, n, *, value, inplace=True):
        """Append n observations filled with a finite value."""
        extra = np.full((integer(n), *self.shape[1:]), value, dtype=float)
        require(np.isfinite(extra).all(), "invalid padding")
        return self._replace(np.concatenate((self._x, extra)), inplace)

    def _transform(self, axis, inplace, standard):
        axes = tuple(range(self._x.ndim))
        if axis is OMITTED:
            axis = axes[:-1]
        elif axis is None:
            axis = axes
        selected = np.moveaxis(self._x, axis, axis)
        raw = axis if isinstance(axis, tuple) else (axis,)
        reduce = tuple(i % selected.ndim for i in raw)
        order = tuple(i for i in axes if i not in reduce) + reduce
        moved = selected.transpose(order)
        size = int(np.prod([self.shape[i] for i in reduce]))
        transformed = np.asarray(
            _native.scale(moved.reshape(-1, size), standard)
        )
        return self._replace(
            transformed.reshape(moved.shape).transpose(np.argsort(order)),
            inplace,
        )

    def standardize(self, axis=OMITTED, *, inplace=True):
        """Center and divide by population deviation along the chosen axes."""
        return self._transform(axis, inplace, True)

    def normalize(self, axis=OMITTED, *, inplace=True):
        """Divide by maxima, using magnitude when a maximum is zero."""
        return self._transform(axis, inplace, False)

    def represent(
        self, labels, *, representative, sample_weight=None, errors=None
    ):
        """Select profiles from a supplied partition without refitting."""
        codes, ids = identifiers(labels, len(self._x))
        return _result(
            self._x,
            ids,
            codes,
            representative,
            sample_weight=sample_weight,
            errors=errors,
        )

    def pairwise(self, distance=euclidean, *, condensed=None):
        """With condensed=True the caller guarantees symmetric hollow costs."""
        return pairwise(self.values, distance, condensed)

    def kmeans(
        self,
        k,
        *,
        groups=None,
        sample_weight=None,
        representative=None,
        errors=None,
        random_state=0,
        n_init=10,
        max_iter=300,
        tol=1e-4,
        allow_unconverged=False,
    ):
        """Fit weighted Lloyd K-means with seeded K-means++ starts."""
        k = integer(k, 1)
        starts = integer(n_init, 1)
        limit = integer(max_iter, 1)

        def run(rows, w):
            draws = np.random.default_rng(random_state).random((starts, k))
            return _native.kmeans(
                flat(self._x[rows]), w, draws, limit, tol, allow_unconverged
            )

        return _fit(
            self,
            k,
            groups,
            sample_weight,
            representative=representative,
            errors=errors,
            method="kmeans",
            run=run,
        )

    def ahc(
        self,
        k,
        *,
        groups=None,
        sample_weight=None,
        representative=None,
        errors=None,
    ):
        """Merge adjacent blocks by minimum weighted Ward increase."""
        k = integer(k, 1)

        def run(rows, w):
            return _native.ward(flat(self._x[rows]), w, k)

        return _fit(
            self,
            k,
            groups,
            sample_weight,
            representative=representative,
            errors=errors,
            method="ahc",
            run=run,
        )

    def kmedoids(
        self,
        k,
        *,
        distance=euclidean,
        precomputed=None,
        groups=None,
        sample_weight=None,
        representative=None,
        errors=None,
        max_iter=300,
        allow_unconverged=False,
    ):
        """Fit PAM using observation-to-medoid costs in original row order."""
        k = integer(k, 1)
        limit = integer(max_iter, 1)
        n = len(self._x)
        require(callable(distance), "distance must be callable")
        d = None
        if precomputed is not None:
            d = np.asarray(precomputed, dtype=float)
            require(
                d.shape in ((n, n), (n * (n - 1) // 2,)),
                "incompatible precomputed distances",
            )

        def run(rows, w):
            if d is None:
                local = pairwise(self._x[rows], distance, None)
                return _native.pam(
                    local.ravel(),
                    np.arange(len(rows)),
                    len(rows),
                    w,
                    k,
                    limit,
                    allow_unconverged,
                )
            return _native.pam(
                d.ravel(), rows, n, w, k, limit, allow_unconverged
            )

        return _fit(
            self,
            k,
            groups,
            sample_weight,
            representative=representative,
            errors=errors,
            method="kmedoids",
            run=run,
        )
