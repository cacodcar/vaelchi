Must a representative have occurred?
====================================

Save :download:`bicycle_week.py <../../examples/bicycle_week.py>` beside
your Python session. Keep the five weekdays and two weekend days in the
same groups while changing the profile that represents each group.

.. code-block:: pycon

   >>> from bicycle_week import days, two, sources
   >>> from vaelchi import Data, centroid, medoid, nearest_centroid
   >>> for rule in (nearest_centroid, medoid, centroid):
   ...     result = days.represent(two.labels, representative=rule)
   ...     print(sources(result), float(result.reconstruct()[2, 5, 0]))
   Tue, Sat 80.0
   Mon, Sat 76.0
   Synthetic 84.8

:meth:`~vaelchi.Data.represent` reuses the labels. Read the last column
as Wednesday's reconstructed count from 3 to 6 pm.

* :func:`~vaelchi.nearest_centroid` picks the member nearest the average
  profile. Tuesday wins across all eight bins.
* :func:`~vaelchi.medoid` picks the member with the smallest sum of
  Euclidean distances to group members. Monday wins under this rule.
* :func:`~vaelchi.centroid` averages each bin. The weekday value is
  (76 + 80 + 120 + 75 + 73) / 5 = 84.8. A fraction can describe an
  average even though a counter records whole crossings.

.. code-block:: pycon

   >>> two.representative_indices, result.representative_indices
   ((1, 5), (None, None))

Source indices count from zero in the full input. Choose an observed
member if you need to recover the source date.

How much does each observation count?
-------------------------------------

Suppose three readings of 0, 2 and 10 MW cover one, one and two hours.
Give each reading one label and weight it by duration.

.. code-block:: pycon

   >>> power = Data([0, 2, 10])
   >>> weighted = power.represent([0, 0, 0], representative=centroid,
   ...                            sample_weight=[1, 1, 2])
   >>> weighted.counts.tolist(), weighted.weights.tolist()
   ([3], [4.0])
   >>> float(weighted.representatives.item())
   5.5

Three readings cover four hours. The weighted mean is 22 MWh / 4 h =
5.5 MW. Repeating a profile according to its labels still gives three
rows. Use the durations again when :doc:`evaluating errors <evaluation>`.
