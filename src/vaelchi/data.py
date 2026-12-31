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
from .distance import euclidean, pairwise, resolve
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


def _builtin_selector(selector):
    for fn, name in (
        (centroid, "centroid"),
        (nearest_centroid, "nearest"),
        (medoid, "medoid"),
    ):
        if selector is fn:
            return name
    return None


def _profiles(x, labels, selector, w, *, weighted, k):
    name = _builtin_selector(selector)
    if name is not None:
        selected = _native.represent(flat(x), w, labels, k, name)
        values = np.asarray([row for row, _ in selected])
        return values.reshape(k, *x.shape[1:]), tuple(i for _, i in selected)
    profiles = [
        _profile(
            x,
            np.flatnonzero((labels == j) & (w > 0)),
            selector,
            w if weighted else None,
        )
        for j in range(k)
    ]
    return np.asarray([p[0] for p in profiles]), tuple(p[1] for p in profiles)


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
    empty = np.flatnonzero(totals <= 0)
    if len(empty):
        message = f"cluster {ids[empty[0]]!r} has no positive weight"
        raise ValueError(message)
    weighted = sample_weight is not None
    if sources is None:
        reps, sources = _profiles(
            x, labels, selector, w, weighted=weighted, k=len(ids)
        )
    else:
        reps = x[list(sources)]
    evaluation = score(x, reps, labels, w if weighted else None, errors)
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


def _fit_groups(x, w, groups, k, *, method, run, limit):
    g, group_ids = identifiers(
        np.zeros(len(x), dtype=int) if groups is None else groups, len(x)
    )
    labels = np.empty(len(x), dtype=int)
    objective = 0.0
    diagnostics = []
    chosen: list[int] = []
    for j, key in enumerate(group_ids):
        rows = np.flatnonzero(g == j)
        context = f"{method} group {key!r} k={k}"
        if limit is not None:
            context += f" max_iter={limit}"
        local_w = w[rows]
        require(
            np.count_nonzero(local_w) >= k,
            f"{context}: fewer than k positive observations",
        )
        try:
            local, cost, indices, it, done, starts, successes = run(
                x, rows, local_w
            )
        except _native.FitError as exc:
            message = f"{context}: {exc}"
            raise ValueError(message) from exc
        require(
            np.isfinite(objective + cost), f"{context}: objective overflow"
        )
        labels[rows] = np.asarray(local) + j * k
        chosen.extend(int(rows[i]) for i in indices)
        objective += cost
        diagnostics.append(
            _diagnostic(key, cost, it, done, (starts, successes))
        )
    return labels, chosen, objective, tuple(diagnostics)


def _fit(
    data,
    k,
    groups,
    sample_weight,
    *,
    representative,
    errors,
    method,
    run,
    limit=None,
):
    x = data.values
    w = weights(sample_weight, len(x))
    labels, chosen, objective, diagnostics = _fit_groups(
        x, w, groups, k, method=method, run=run, limit=limit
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
        sample_weight=w if sample_weight is not None else None,
        errors=errors,
        objective=objective,
        diagnostics=diagnostics,
        sources=sources,
    )
    if result.converged is False:
        warnings.warn(
            f"{method} did not converge within max_iter={limit}",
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
        """Return a writable snapshot without exposing borrowed storage."""
        return self._x.copy()

    @property
    def shape(self):
        return self._x.shape

    def __array__(self, dtype=None, copy=None):
        """Honor NumPy 2 copy requests and the NumPy 1.x protocol."""
        if copy is False:
            require(
                self._owned and (dtype is None or dtype == self._x.dtype),
                "cannot export borrowed or converted data without a copy",
            )
            return self._x.view()
        return np.array(self._x, dtype=dtype, copy=True)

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
        # Built-ins read the data synchronously. Snapshot the observations
        # before a custom selector can re-enter Python and change the source.
        x = (
            self.values
            if _builtin_selector(representative) is None
            else self._x
        )
        return _result(
            x,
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

        def run(x, rows, w):
            draws = np.random.default_rng(random_state).random((starts, k))
            return _native.kmeans(
                flat(x[rows]), w, draws, limit, tol, allow_unconverged
            )

        return _fit(
            self,
            k,
            groups,
            sample_weight,
            representative=representative,
            errors=errors,
            method="kmeans",
            limit=limit,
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

        def run(x, rows, w):
            return _native.ward(flat(x[rows]), w, k)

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
            costs = np.require(
                precomputed, dtype=float, requirements=["C", "A"]
            )
            require(
                costs.shape in ((n, n), (n * (n - 1) // 2,)),
                "incompatible precomputed distances",
            )
            d = costs.ravel()

        def run(x, rows, w):
            if d is not None:
                return _native.pam(d, rows, n, w, k, limit, allow_unconverged)
            local = x[rows]
            config, callback = resolve(local, distance)
            return _native.pam_direct(
                flat(local), w, k, limit, allow_unconverged, config, callback
            )

        return _fit(
            self,
            k,
            groups,
            sample_weight,
            representative=representative,
            errors=errors,
            method="kmedoids",
            limit=limit,
            run=run,
        )
