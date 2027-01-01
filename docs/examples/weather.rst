Weather · Keep the alert hour
=============================

Two stations report hourly temperatures from noon through 3 pm in °C.
Can a regional forecaster reuse one station's heat alert at the other?

.. code-block:: pycon

   >>> from vaelchi import dtw, dtw_matrix, dtw_path
   >>> west = [18, 26, 18, 18]
   >>> east = [18, 18, 26, 18]
   >>> dtw(west, east, window=0), dtw(west, east, window=1)
   (16.0, 0.0)
   >>> path = dtw_path(dtw_matrix(west, east, window=1))
   >>> [pair for pair in path.tolist() if pair[0] == 1]
   [[1, 2]]

A window of one permits a one-hour shift. :func:`~vaelchi.dtw` gives a
perfect match for the shapes, pairing 1 pm in the west with 2 pm in the
east. Check the actual clock before issuing an alert above 25 °C.

.. code-block:: pycon

   >>> def alert_hours(values):
   ...     return [12 + i for i, temp in enumerate(values) if temp > 25]
   >>> alert_hours(west), alert_hours(east)
   ([13], [14])

Copying the western alert would trigger an hour early and miss the
eastern peak. Keep the timestamps fixed for alerts. Allow a shift only
when comparing shapes, as in :doc:`../tutorials/alignment`.
