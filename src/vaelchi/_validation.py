"""Shared input checks for structured observations and callbacks."""

from numbers import Integral, Real

import numpy as np

OMITTED = object()
MATRIX = 2
PERIODS = 3


def require(condition, message):
    if not condition:
        raise ValueError(message)


def integer(value, minimum=0):
    require(
        isinstance(value, Integral)
        and not isinstance(value, bool)
        and value >= minimum,
        f"expected integer >= {minimum}",
    )
    return int(value)


def array(value):
    a = np.asarray(value, dtype=float)
    require(
        0 < a.ndim <= PERIODS and a.size and np.isfinite(a).all(),
        "expected finite nonempty observations",
    )
    return a[:, None] if a.ndim == 1 else a


def flat(x):
    return np.require(
        x.reshape(len(x), -1), dtype=float, requirements=["C", "A"]
    )


def weights(w, n):
    a = np.ones(n) if w is None else np.array(w, dtype=float, copy=True)
    require(
        a.shape == (n,) and (a >= 0).all() and 0 < a.sum() < np.inf,
        "expected finite nonnegative sample_weight with positive sum",
    )
    return a


def scalar(value):
    if not isinstance(value, Real) or isinstance(value, bool):
        message = "callback must return a numeric scalar"
        raise TypeError(message)
    require(np.isfinite(float(value)), "callback returned a nonfinite value")
    return float(value)


def identifiers(values, n):
    ids: dict[str | int, int] = {}
    labels = []
    for v in values:
        require(
            isinstance(v, (Integral, str)) and not isinstance(v, bool),
            "expected integer or string identifiers",
        )
        key = str(v) if isinstance(v, str) else int(v)
        labels.append(ids.setdefault(key, len(ids)))
    require(len(labels) == n, "expected one identifier per observation")
    return np.asarray(labels), tuple(ids)
