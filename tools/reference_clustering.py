"""Replay the recorded cases with PYTHONPATH pointing at the archived src."""

import hashlib
import json
import platform
from pathlib import Path

import numpy as np
import pandas
import scipy
import sklearn
from sklearn.utils.parallel import _get_threadpool_controller

import vaelchi


def replay():
    """Verify recorded source and dependencies before comparing outputs."""
    cases = json.loads(
        (Path(__file__).parents[1] / "tests/native/cases.json").read_text()
    )
    root = Path(vaelchi.__file__).resolve().parents[2]
    versions = {
        "python": platform.python_version(),
        "numpy": np.__version__,
        "pandas": pandas.__version__,
        "scipy": scipy.__version__,
        "sklearn": sklearn.__version__,
        "platform": f"{platform.system()} {platform.machine()}",
    }
    for key, value in versions.items():
        np.testing.assert_equal(value, cases["environment"][key])
    for name, digest in cases["source_sha256"].items():
        np.testing.assert_equal(
            hashlib.sha256((root / name).read_bytes()).hexdigest(), digest
        )
    with _get_threadpool_controller().limit(
        limits=cases["environment"]["threads"]
    ):
        for case in cases["baseline"]:
            result = getattr(vaelchi, case["method"])(
                *case["args"], **case["kwargs"]
            )
            np.testing.assert_equal(
                result.to_dict(), case["observed"], err_msg=case["id"]
            )


if __name__ == "__main__":
    replay()
