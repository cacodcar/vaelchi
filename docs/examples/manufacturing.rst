Manufacturing · Find the shutdown
=================================

A line produces eight parts per hour when running. Two four-hour shifts
each lose one hour. Can a planner use one shift to schedule maintenance?

.. code-block:: pycon

   >>> import numpy as np
   >>> from vaelchi import Data
   >>> shifts = Data([8, 0, 8, 8, 8, 8, 0, 8]).reshape(4)
   >>> output = shifts.values[:, :, 0]
   >>> output.sum(axis=1).tolist()
   [24.0, 24.0]
   >>> reduced = shifts.kmeans(1).reconstruct()[:, :, 0]
   >>> reduced.sum(axis=1).tolist()
   [24.0, 24.0]

With :meth:`~vaelchi.Data.kmeans`, both shifts are equally close to the
mean. The first supplies the observed profile. Count the idle hours,
then compare their positions
using zero-based shift and hour indices.

.. code-block:: pycon

   >>> np.argwhere(output == 0).tolist()
   [[0, 1], [1, 2]]
   >>> np.argwhere(reduced == 0).tolist()
   [[0, 1], [1, 1]]
   >>> int(np.count_nonzero((output == 0) != (reduced == 0)))
   2

The second shift now shows a false stop in hour two and misses the
actual stop in hour three. Using :func:`~vaelchi.centroid` can erase both stops.

.. code-block:: pycon

   >>> from vaelchi import centroid
   >>> mean = shifts.kmeans(1, representative=centroid)
   >>> mean.representatives.ravel().tolist()
   [8.0, 4.0, 4.0, 8.0]
   >>> np.array_equal(shifts.kmeans(2).reconstruct(), shifts.values)
   True

Keep both shifts if the maintenance window matters. This test assumes
zero production means a shutdown. For an idle but operational line, add a
machine-state signal. See :doc:`../tutorials/representation` for the
effect of changing the representative.
