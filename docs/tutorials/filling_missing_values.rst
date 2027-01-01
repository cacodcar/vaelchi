Filling missing calendar values
===============================

:func:`vaelchi.fill_missing_values` completes a timestamp-indexed pandas Series or
DataFrame. It inserts missing calendar rows and fills missing cells using the
chosen policy. The result preserves column names and physical units for
further analysis.

Weekends and holidays
---------------------

Use a daily calendar to insert weekends and holidays. The default carries the
last available observation forward. Here the calendar runs from May 24 to
May 28 inclusive.

.. code-block:: pycon

   >>> import pandas as pd
   >>> from vaelchi import fill_missing_values
   >>> prices = pd.Series(
   ...     [10.0, 12.0],
   ...     index=pd.to_datetime(["2024-05-24", "2024-05-28"]),
   ...     name="price",
   ... )
   >>> daily = fill_missing_values(prices, freq="D")
   >>> daily.tolist()
   [10.0, 10.0, 10.0, 10.0, 12.0]

This fills every missing daily value. No holiday database is needed, and the
function does not distinguish a scheduled closure from a measurement outage.
Choose a policy appropriate to the physical meaning of your observations.

Policies and boundaries
-----------------------

* ``method="ffill"`` carries the previous value forward, leaving leading gaps.
* ``method="bfill"`` uses the next value, leaving trailing gaps.
* ``method="time"`` interpolates numeric values by elapsed time, only between
  observations. It leaves leading and trailing gaps.
* ``limit=2`` fills at most two consecutive missing rows per column. For time
  interpolation the limit is applied in the forward direction.

Backward fill and interpolation use future observations. Columns are processed
independently; a column without observations remains missing.

``start`` and ``end`` set inclusive bounds; otherwise the earliest and latest
input timestamps are used. Only observations inside the requested window supply
values. Timezones and leap days are preserved, and ``freq="h"`` creates an hourly
calendar. Observations must fall on the requested grid: this function does not
aggregate or resample off-grid observations. Duplicate timestamps are rejected.

Check the clock before grouping
-------------------------------

A meter reports 2 MW at midnight and 6 MW at noon. A missing 6 am row
would put noon in the second slot of the day. Compare two assumptions
about the gap on a six-hour grid.

.. code-block:: pycon

   >>> import pandas as pd
   >>> from vaelchi import fill_missing_values
   >>> times = pd.to_datetime(["2026-06-01 00:00", "2026-06-01 12:00"])
   >>> meter = pd.Series([2.0, 6.0], index=times)
   >>> fill_missing_values(meter, freq="6h").tolist()
   [2.0, 2.0, 6.0]
   >>> filled = fill_missing_values(meter, freq="6h", method="time")
   >>> filled.tolist()
   [2.0, 4.0, 6.0]

A steady ramp gives 4 MW at 6 am. Carrying the earlier reading forward
gives 2 MW. Neither method supplies the missing 6 pm endpoint by default.
Check the requested time range and any remaining gaps before
:doc:`forming complete periods <preparation>`.
