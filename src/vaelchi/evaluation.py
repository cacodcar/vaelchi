"""Immutable feature summaries and fitted partitions."""

from collections.abc import Mapping
from dataclasses import dataclass
from types import MappingProxyType

import numpy as np

from . import _native
from ._validation import OMITTED, array, flat, require, scalar, weights

_KEYS = ("sse", "mse", "mae", "rmse", "bias", "max_abs")


@dataclass(frozen=True, slots=True)
class _Buffer:
    content: bytes
    shape: tuple
    dtype: np.dtype

    @classmethod
    def freeze(cls, x):
        return cls(x.tobytes(), x.shape, x.dtype)

    def view(self):
        return np.frombuffer(self.content, self.dtype).reshape(self.shape)


@dataclass(frozen=True, slots=True)
class _Features(Mapping):
    _data: Mapping

    def __getitem__(self, key):
        return self._data[key].view()

    def __iter__(self):
        return iter(self._data)

    def __len__(self):
        return len(self._data)


@dataclass(frozen=True, slots=True)
class Evaluation:
    """Overall errors and immutable values in input feature order."""

    errors: Mapping
    feature_errors: Mapping


def _custom(fn, x, y, w):
    def measure(a, b):
        kwargs = {} if w is None else {"sample_weight": w.copy()}
        return scalar(fn(a.copy(), b.copy(), **kwargs))

    overall = measure(x, y)
    features = [measure(x[..., j], y[..., j]) for j in range(x.shape[-1])]
    return overall, np.asarray(features)


def score(x, y, labels, sample_weight, errors):
    """Stream built-in metrics, expanding positive rows for callbacks only."""
    require(
        len(labels) == len(x) and x.shape[1:] == y.shape[1:],
        "incompatible reconstruction shape",
    )
    w = weights(sample_weight, len(x))
    values = np.asarray(
        _native.errors(flat(x), flat(y), labels, w, x.shape[-1])
    )
    overall = dict(zip(_KEYS, values[-1].tolist()))
    features = dict(zip(_KEYS, values[:-1].T))
    if errors:
        mask = w > 0
        a, b = x[mask], y[labels[mask]]
        for key, fn in errors.items():
            require(
                isinstance(key, str) and key not in overall,
                "expected a new error name",
            )
            overall[key], features[key] = _custom(
                fn, a, b, None if sample_weight is None else w[mask]
            )
    buffers = {name: _Buffer.freeze(v) for name, v in features.items()}
    return Evaluation(
        MappingProxyType(overall), _Features(MappingProxyType(buffers))
    )


def evaluate(actual, reconstructed, *, sample_weight=None, errors=None):
    """Compare aligned arrays using reconstructed minus actual residuals."""
    x, y = array(actual), array(reconstructed)
    require(x.shape == y.shape, "incompatible reconstruction shape")
    return score(x, y, np.arange(len(x)), sample_weight, errors)


@dataclass(frozen=True, slots=True)
class ClusterResult:
    """A partition on the fitted scale with optional source indices."""

    _labels: _Buffer
    _representatives: _Buffer
    _counts: _Buffer
    _weights: _Buffer
    cluster_ids: tuple
    representative_indices: tuple
    objective: float | None
    weighted: bool
    evaluation: Evaluation
    diagnostics: tuple

    @property
    def labels(self):
        return self._labels.view()

    @property
    def representatives(self):
        return self._representatives.view()

    @property
    def counts(self):
        return self._counts.view()

    @property
    def weights(self):
        return self._weights.view()

    @property
    def errors(self):
        return self.evaluation.errors

    @property
    def feature_errors(self):
        return self.evaluation.feature_errors

    @property
    def reconstruction_error(self):
        return self.errors["sse"]

    @property
    def converged(self):
        if self.diagnostics and self.diagnostics[0]["converged"] is not None:
            return all(d["converged"] for d in self.diagnostics)
        return None

    @property
    def iterations(self):
        return max((d["iterations"] for d in self.diagnostics), default=None)

    @property
    def stop_reason(self):
        if self.converged is None:
            return None
        return "converged" if self.converged else "max_iter"

    @property
    def starts_attempted(self):
        return sum(d["starts_attempted"] for d in self.diagnostics)

    @property
    def starts_converged(self):
        return sum(d["starts_converged"] for d in self.diagnostics)

    def reconstruct(self):
        """Expand profiles in original observation order."""
        return self.representatives[self.labels]

    def evaluate(self, data, *, sample_weight=OMITTED, errors=None):
        """Rescore without retaining sample weights or changing this fit."""
        if sample_weight is OMITTED:
            require(not self.weighted, "supply sample_weight or explicit None")
            sample_weight = None
        return score(
            array(data),
            self.representatives,
            self.labels,
            sample_weight,
            errors,
        )

    def to_dict(self):
        """Export a detached JSON-compatible record."""
        return {
            "labels": self.labels.tolist(),
            "representatives": self.representatives.tolist(),
            "weights": self.weights.tolist(),
            "counts": self.counts.tolist(),
            "cluster_ids": list(self.cluster_ids),
            "representative_indices": list(self.representative_indices),
            "objective": self.objective,
            "weighted": self.weighted,
            "errors": dict(self.errors),
            "feature_errors": {
                k: v.tolist() for k, v in self.feature_errors.items()
            },
            "diagnostics": [dict(d) for d in self.diagnostics],
            "converged": self.converged,
            "iterations": self.iterations,
            "stop_reason": self.stop_reason,
        }
