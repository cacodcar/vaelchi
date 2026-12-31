"""Check the archived outputs on matching per-parent scales."""

import numpy as np
import pytest

from vaelchi import Data, dtw, dtw_matrix, dtw_path, nearest_centroid

from .test_reference import CASES


@pytest.mark.parametrize(
    "case", CASES["baseline"], ids=lambda case: case["id"]
)
def test_migration(case):
    observed = case["observed"]
    if case["method"] == "dtw":
        np.testing.assert_equal(dtw(*case["args"]), observed["distance"])
        path = dtw_path(dtw_matrix(*case["args"]))
        np.testing.assert_array_equal(path, observed["path"])
        return
    options = case["kwargs"]
    d = Data(*case["args"]).reshape(options.get("period_length", 1))
    parent = options.get("parent_length", d.shape[0])
    blocks = np.split(d.values, d.shape[0] // parent)
    scaled = Data(
        np.concatenate([Data(b).standardize(axis=0).values for b in blocks])
    )
    groups = np.arange(d.shape[0]) // parent
    fit = getattr(scaled, case["method"])(options["periods"], groups=groups)
    np.testing.assert_array_equal(fit.labels, observed["labels"])
    np.testing.assert_array_equal(fit.weights, observed["weights"])
    np.testing.assert_allclose(fit.objective, observed["inertia"], atol=1e-12)
    np.testing.assert_allclose(
        fit.reconstruction_error, observed["reconstruction_error"], atol=1e-12
    )
    result = d.represent(fit.labels, representative=nearest_centroid)
    np.testing.assert_array_equal(
        result.representatives, observed["representatives"]
    )
    np.testing.assert_array_equal(
        result.representative_indices, observed["representative_indices"]
    )
