How far may a peak move?
========================

Three sensors record four hourly temperatures in °C. The first two
peaks have the same height but occur an hour apart. The third peaks
at the first sensor's hour and is eight degrees hotter.

.. code-block:: pycon

   >>> from functools import partial
   >>> from vaelchi import Data, dtw, dtw_matrix, dtw_path
   >>> early = [18, 26, 18, 18]
   >>> late = [18, 18, 26, 18]
   >>> hot = [18, 34, 18, 18]
   >>> dtw(early, late, window=0), dtw(early, late, window=1)
   (16.0, 0.0)
   >>> dtw_path(dtw_matrix(early, late, window=1)).tolist()
   [[0, 0], [0, 1], [1, 2], [2, 3], [3, 3]]

With :func:`~vaelchi.dtw` restricted to the diagonal, the two mismatches
cost 8 + 8. A one-step window lets index 1 match index 2. Repeating
baseline readings at both ends costs zero. The path explains why the
distance is zero even though the readings differ.

Fit the same three profiles twice
---------------------------------

.. code-block:: pycon

   >>> sensors = Data(early + late + hot).reshape(4)
   >>> def groups(window):
   ...     cost = partial(dtw, window=window)
   ...     return sensors.kmedoids(2, distance=cost).labels.tolist()
   >>> groups(0), groups(1)
   ([0, 1, 0], [0, 0, 1])

Only :meth:`~vaelchi.Data.kmedoids` assigns labels here. The one-hour
allowance groups the equal peaks and leaves the hotter sensor alone.
Use :doc:`the weather example <../examples/weather>` to check what an
hourly alert would lose.
