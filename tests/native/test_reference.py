"""Reference arithmetic and extension loading."""

import json
from importlib.machinery import EXTENSION_SUFFIXES
from pathlib import Path

import numpy as np

from vaelchi import _native

CASES = json.loads(Path(__file__).with_name("cases.json").read_text())
TARGETS = {case["id"]: case for case in CASES["targets"]}


def test_compiled_euclidean():
    np.testing.assert_equal(
        _native.__file__.endswith(tuple(EXTENSION_SUFFIXES)), True
    )
    np.testing.assert_equal(_native.euclidean([0.0, 0.0], [3.0, 4.0]), 5.0)
    np.testing.assert_equal(_native.euclidean([1e200], [0.0]), 1e200)


def test_reference():
    np.testing.assert_equal(CASES["spec_revision"], 30)
    np.testing.assert_equal(len(CASES["baseline"]), 8)
    np.testing.assert_equal(len(TARGETS), 14)
    for name in ("weighted-centroid", "weighted-nearest_centroid"):
        case = TARGETS[name]
        x = case["inputs"]["x"]
        w = case["inputs"]["sample_weight"]
        y = case["expected"]["representatives"][0]
        np.testing.assert_equal(
            sum(a * (b - y) ** 2 for a, b in zip(w, x)),
            case["expected"]["errors"]["sse"],
        )
