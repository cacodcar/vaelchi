<p align="center">
  <img class="only-dark" src="https://raw.githubusercontent.com/cacodcar/vaelchi/main/docs/_static/vaelchi-logo-dark.png#gh-dark-mode-only" alt="Vaelchi logo" width="75%">
  <img class="only-light" src="https://raw.githubusercontent.com/cacodcar/vaelchi/main/docs/_static/vaelchi-logo-light.png#gh-light-mode-only" alt="Vaelchi logo" width="75%">
</p>

<!-- Version and documentation -->
[![PyPI](https://img.shields.io/pypi/v/vaelchi)](https://pypi.org/project/vaelchi/)
[![Version](https://img.shields.io/badge/version-0.4.0--pre--alpha-orange)](https://github.com/cacodcar/vaelchi/blob/main/CHANGELOG.md)
[![Python Versions](https://img.shields.io/badge/python-3.12%2B-blue)](https://github.com/cacodcar/vaelchi/blob/main/pyproject.toml)
[![Documentation](https://img.shields.io/readthedocs/vaelchi/latest)](https://vaelchi.readthedocs.io/en/latest/index.html)

<!-- Quality and development -->
[![Quality](https://github.com/cacodcar/vaelchi/actions/workflows/quality.yml/badge.svg)](https://github.com/cacodcar/vaelchi/actions/workflows/quality.yml)
[![Codacy Badge](https://app.codacy.com/project/badge/Grade/908094a913d94522a0aec929f213f0cb)](https://app.codacy.com/gh/cacodcar/vaelchi/dashboard?utm_source=gh&utm_medium=referral&utm_content=&utm_campaign=Badge_grade)
[![Coverage](https://codecov.io/gh/cacodcar/vaelchi/graph/badge.svg)](https://codecov.io/gh/cacodcar/vaelchi)
[![License](https://img.shields.io/github/license/cacodcar/vaelchi)](https://github.com/cacodcar/vaelchi/blob/main/LICENSE)
[![Last Commit](https://img.shields.io/github/last-commit/cacodcar/vaelchi)](https://github.com/cacodcar/vaelchi/commits/main)

# Vaelchi

Vaelchi groups similar periods in a time series and reconstructs the
original sequence from representative profiles. The package is in pre-alpha.

## Installation

Use Python 3.12 or newer in a virtual environment. Building from source
requires stable Rust and Cargo.

```sh
python -m pip install vaelchi==0.4.0
python -c "import vaelchi; print(vaelchi.__version__)"
```

## Quick start

A bridge counter records crossings every three hours, starting at midnight
on Monday. Can two days stand in for a week?

```python
from vaelchi import Data

counts = [
    2, 4, 62, 23, 26, 76, 32, 5,   # Mon
    2, 4, 64, 24, 27, 80, 34, 5,   # Tue
    2, 4, 54, 20, 21, 120, 33, 6,  # Wed
    2, 4, 66, 24, 28, 75, 31, 4,   # Thu
    2, 4, 63, 25, 29, 73, 34, 6,   # Fri
    4, 2, 15, 55, 65, 40, 16, 3,   # Sat
    4, 2, 13, 53, 63, 43, 19, 3,   # Sun
]
days = Data(counts).reshape(8)
for k in (2, 3):
    fit = days.kmeans(k)
    week = fit.reconstruct()
    print(k, int(week.sum()), int(week.max()), int((week > 100).sum()))
```

| Days kept | Weekly crossings | Peak | Intervals above 100 |
| --- | ---: | ---: | ---: |
| All seven | 1,600 | 120 | 1 |
| Two | 1,600 | 80 | 0 |
| Three | 1,580 | 120 | 1 |

Tuesday represents Wednesday in the two-day fit. The weekly total matches
even though the afternoon rush disappears. With three days, Wednesday
represents itself. [Run the bicycle lesson](https://vaelchi.readthedocs.io/en/latest/tutorials/getting_started/clustering.html)
to trace the labels and try your own counts.

## Features

- Fill gaps on a timestamped calendar and group aligned features into periods.
- Fit weighted K-means, adjacent Ward or PAM with the Rust-backed `Data` API.
- Choose observed members or group averages and evaluate reconstruction errors.
- Compare sequences using dynamic time warping (DTW) with shared or independent paths.
- Export profiles, weights and chronological mappings as JSON-compatible data.

## Clustering in 0.4.0

Methods use the supplied scale. Use `standardize(inplace=False)` to fit
on a scaled copy. The [preparation guide](https://vaelchi.readthedocs.io/en/latest/tutorials/preparation.html)
explains how to align features before fitting.

See the [API reference](https://vaelchi.readthedocs.io/en/latest/api.html),
[contributor guide](https://github.com/cacodcar/vaelchi/blob/main/docs/contributing.rst)
and [source repository](https://github.com/cacodcar/vaelchi).
Report problems through [GitHub Issues](https://github.com/cacodcar/vaelchi/issues).

## License and authorship

MIT license, copyright Rahul Kakodkar. Original author credits and numerical
validation records are retained.
