"""Cluster six synthetic days and print framework-independent JSON.

Each day contains four six-hour samples of demand and temperature. Keeping the
features separate preserves their order and units in the output. Run this file
from an installed Vaelchi environment.
"""

import json

import numpy as np

from vaelchi import ClusterResult, Data


def representative_days() -> ClusterResult:
    """Reduce two groups of three identical days to two observed profiles."""
    demand = np.concatenate(
        [np.tile([10, 12, 14, 10], 3), np.tile([20, 24, 28, 20], 3)],
    )
    temperature = np.concatenate(
        [np.tile([15, 18, 22, 16], 3), np.tile([25, 28, 32, 26], 3)],
    )
    return Data(demand, temperature).reshape(4).ahc(2)


if __name__ == "__main__":
    print(json.dumps(representative_days().to_dict(), indent=2))
