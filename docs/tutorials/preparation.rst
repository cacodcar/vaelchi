What counts as one observation?
===============================

A site records demand in MW and solar availability as a fraction every
12 hours. The final morning has no afternoon reading. Keep both features
on the same clock and decide what to do with that morning before fitting.

.. code-block:: pycon

   >>> from vaelchi import Data, nearest_centroid
   >>> demand = [2, 4, 5, 7, 3]
   >>> solar = [0, 0.8, 0, 0.6, 0]
   >>> Data(demand).shape
   (5, 1)
   >>> readings = Data(demand, solar)
   >>> readings.shape
   (5, 2)

:class:`vaelchi.Data` takes one vector per feature. A single matrix uses rows
for observations and columns for features. Neither form checks timestamps.
If a reading is missing in the middle, :doc:`repair the calendar
<filling_missing_values>` first. Otherwise every later day can start at
the wrong hour.

Keep whole days
---------------

:meth:`vaelchi.Data.reshape` requires complete periods. Remove one trailing
reading with :meth:`~vaelchi.Data.trim`, or supply one with
:meth:`~vaelchi.Data.pad`. Both operations act on whole rows.

.. code-block:: pycon

   >>> days = readings.trim(1, inplace=False).reshape(2)
   >>> padded = readings.pad(1, value=0, inplace=False).reshape(2)
   >>> days.shape, padded.shape
   ((2, 2, 2), (3, 2, 2))
   >>> padded.values[-1].tolist()
   [[3.0, 0.0], [0.0, 0.0]]

Padding assigns zero to both features and the fit uses those zeros.
Without evidence of a shutdown, keep the two complete days here.

Fit on a copy and report in MW
------------------------------

A difference of one MW and a change of one in solar fraction have very
different meanings. :meth:`~vaelchi.Data.standardize` gives each varying
feature unit population deviation across days and intervals. Keep the
unscaled data for :meth:`~vaelchi.Data.represent`.

.. code-block:: pycon

   >>> scaled = days.standardize(inplace=False)
   >>> labels = scaled.kmeans(1).labels
   >>> observed = days.represent(labels, representative=nearest_centroid)
   >>> observed.reconstruct()[1].tolist()
   [[2.0, 0.0], [4.0, 0.8]]

The two days tie for distance to the mean, so the earlier one represents
both. The second afternoon now reads 4 MW and 0.8 solar availability.
Selecting on the original scale can change which member wins. To keep a
specific observed member from a scaled fit, use its source index on the
original days.
