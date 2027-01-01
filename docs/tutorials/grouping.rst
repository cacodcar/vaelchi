Can Monday and Friday belong together?
======================================

Save :download:`bicycle_week.py <../../examples/bicycle_week.py>` in your
working directory. Compare three groups on the same seven days, with
the same unscaled counts and equal weights.

.. code-block:: pycon

   >>> from bicycle_week import days, sources
   >>> free = days.kmeans(3)
   >>> adjacent = days.ahc(3)
   >>> free.labels.tolist(), sources(free)
   ([0, 0, 1, 0, 0, 2, 2], 'Mon, Wed, Sat')
   >>> adjacent.labels.tolist(), sources(adjacent)
   ([0, 0, 0, 1, 1, 2, 2], 'Tue, Thu, Sat')

:meth:`~vaelchi.Data.kmeans` can put Monday and Friday together while
Wednesday stands alone. :meth:`~vaelchi.Data.ahc` merges neighbouring
blocks by the smallest increase in within-group squared error. A block
containing both Monday and Friday must include Wednesday. Choose Ward
when a group must describe a continuous stretch of time.

.. code-block:: pycon

   >>> [float(f.reconstruct()[2, 5, 0]) for f in (free, adjacent)]
   [120.0, 80.0]

When the distance matters
-------------------------

If a rush can shift by one interval, you may want an alignment cost.
:meth:`~vaelchi.Data.kmedoids` uses PAM to choose observed members and
minimize the sum of distances to them. Start with Euclidean distance.

.. code-block:: pycon

   >>> pam = days.kmedoids(3)
   >>> pam.labels.tolist()
   [0, 0, 1, 0, 0, 2, 2]

Here PAM agrees with K-means on membership. The objective has different
units, so compare the reconstructed counts. Next, :doc:`inspect an alignment
<kmeans_and_dtw>` and :doc:`change the distance in PAM <alignment>`.
