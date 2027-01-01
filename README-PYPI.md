![Vaelchi](https://raw.githubusercontent.com/cacodcar/vaelchi/main/docs/_static/vaelchi-logo-light.png)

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
