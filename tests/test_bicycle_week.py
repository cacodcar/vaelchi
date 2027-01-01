"""Independent checks for the bicycle lesson and downloadable example."""

import numpy as np
import pytest

from examples import bicycle_week as bike


@pytest.mark.parametrize(
    ("fit", "indices", "weights", "expected"),
    [
        (bike.two, (1, 5), [5, 2], (1600, 80, 0)),
        (bike.three, (0, 2, 5), [4, 1, 2], (1580, 120, 1)),
        (bike.adjacent, (1, 3, 5), [3, 2, 2], (1588, 80, 0)),
        (bike.means, (None,) * 3, [4, 1, 2], (1600, 120, 1)),
        (bike.two_means, (None,) * 2, [5, 2], (1600, 84.8, 0)),
    ],
)
def test_reconstructed_week(fit, indices, weights, expected):
    week = fit.reconstruct()
    np.testing.assert_equal(week.shape, (7, 8, 1))
    np.testing.assert_equal(fit.representative_indices, indices)
    np.testing.assert_array_equal(fit.weights, weights)
    np.testing.assert_equal(fit.weights.sum(), 7)
    np.testing.assert_array_equal(week, fit.representatives[fit.labels])
    totals = fit.representatives.sum(axis=(1, 2))
    np.testing.assert_allclose(fit.weights @ totals, week.sum())
    np.testing.assert_allclose(bike.summary(week), expected)


def test_wednesday_rush():
    original = np.asarray(bike.counts).reshape(7, 8, 1)
    np.testing.assert_equal(bike.summary(original), (1600, 120, 1))
    np.testing.assert_array_equal(bike.two.labels, [0, 0, 0, 0, 0, 1, 1])
    np.testing.assert_array_equal(bike.three.labels, [0, 0, 1, 0, 0, 2, 2])
    np.testing.assert_array_equal(bike.means.labels, bike.three.labels)
    np.testing.assert_array_equal(bike.two_means.labels, bike.two.labels)
    np.testing.assert_equal(bike.three.reconstruct()[2, 5, 0], 120)
    np.testing.assert_equal(bike.means.reconstruct()[2, 5, 0], 120)
    error = bike.two.reconstruct() - original
    np.testing.assert_equal(error[2, 5, 0], -40)
    np.testing.assert_equal(error[2].sum(), -20)
    np.testing.assert_equal(error[[0, 1, 3, 4]].sum(), 20)
