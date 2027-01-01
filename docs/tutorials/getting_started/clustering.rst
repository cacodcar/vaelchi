.. _clustering-and-consuming-results:

Reconstruct a bicycle week
==========================

Can you trust a weekly total to tell you whether a bridge gets crowded?
:doc:`Install Vaelchi <installation>`, then
:download:`download bicycle_week.py <../../../examples/bicycle_week.py>`.
From the download directory, run the script and keep Python open to inspect
the results.

.. code-block:: console

   python -i bicycle_week.py

The counter starts at midnight on Monday. Each number already counts three
hours of crossings, so add the numbers directly. Eight readings make one day.
If you prefer a notebook, copy the next block into the first cell.
It defines the data, fits and helpers used below.

.. literalinclude:: ../../../examples/bicycle_week.py
   :language: python
   :end-before: fits =

Keep the 56 counts in one flat list. A nested seven-by-eight list would give
seven observations with eight features. :meth:`vaelchi.Data.reshape` groups
the flat series into seven days, each with eight intervals and one feature.
We use unscaled counts, equal weights and the default seed and number of starts.

.. _chosen-days:

How were the days chosen?
-------------------------

:meth:`vaelchi.Data.kmeans` groups days by the shape and size of their eight
counts. By default, the observed day closest to each group's average profile
represents the group. Read the labels from Monday to Sunday.

.. code-block:: python

   print(two.labels.tolist())                 # [0, 0, 0, 0, 0, 1, 1]
   print(two.representative_indices)          # (1, 5)
   print(two.weights.tolist())                # [5.0, 2.0]
   row = two.labels[2]                        # Wednesday uses row 0
   print(names[two.representative_indices[row]])  # Tue

Label 0 selects the first representative. Its source index is 1, Tuesday,
because Monday is index 0. Tuesday stands in for five weekdays and Saturday
for both weekend days. Indexing the profiles with the labels puts the days
back in order.

.. code-block:: python

   week = two.reconstruct()
   print(week.shape)                          # (7, 8, 1)
   print((week == two.representatives[two.labels]).all())  # True
   print(week[2, 5, 0])                       # 80.0
   print(week.sum(), week.max(), (week > 100).sum())  # 1600.0 80.0 0

Where did the rush go?
-----------------------

Wednesday from 3 to 6 pm is the sixth interval of the third day.
Replacing 120 with 80 loses **40 crossings in that interval**. Across the
whole day, Tuesday has 240 and Wednesday has 260. The other intervals
offset half the loss, leaving **20 fewer crossings that day**.

.. code-block:: python

   print([sum(counts[i:i+8]) for i in range(0, 56, 8)])
   # [230, 240, 260, 234, 236, 200, 200]
   print(two.weights @ two.representatives.sum(axis=(1, 2)))  # 1600.0

Replacing Monday, Thursday and Friday adds 10, 6 and 4 crossings respectively.
That cancels Wednesday's loss. Five Tuesdays and two Saturdays give
5 × 240 + 2 × 200 = 1,600. The matching total is a coincidence.

Give Wednesday its own group
-----------------------------

.. code-block:: python

   print(three.labels.tolist())               # [0, 0, 1, 0, 0, 2, 2]
   print(sources(three))                      # Mon, Wed, Sat
   print(summary(three.reconstruct()))        # (1580.0, 120.0, 1)

Wednesday now uses row 1, its own profile. Four Mondays replace the other
weekdays. Those days originally totalled 940 crossings, while four Mondays
give 920.

Change one choice at a time
---------------------------

Keep three groups and switch to :meth:`vaelchi.Data.ahc`. Adjacent Ward
merges neighbouring groups, so Monday and Friday cannot share a group
without including the days between them. Wednesday joins Monday and Tuesday.

.. code-block:: python

   print(sources(adjacent))                   # Tue, Thu, Sat
   print(summary(adjacent.reconstruct()))     # (1588.0, 80.0, 0)

Now hold the K-means labels fixed. :meth:`vaelchi.Data.represent` with
:func:`vaelchi.centroid` uses the average at each interval. A group mean
has no source index, even when its only member is Wednesday.

.. code-block:: python

   print(means.representative_indices)        # (None, None, None)
   print(summary(means.reconstruct()))        # (1600.0, 120.0, 1)
   print(summary(two_means.reconstruct()))    # (1600.0, 84.8, 0)

With equal weights, repeating each mean once per member preserves the
total. Only the group of one protects Wednesday's peak here. Averaging
all five weekdays reduces it to 84.8.

Compare all five fits
---------------------

The source days and weights below follow representative row order. A
weight of five means that the profile appears five times in the week.
Each peak is a count in one three-hour bin.

.. include:: ../../_includes/bicycle-comparison.inc

Compare the two three-group K-means rows. Keeping the labels and changing
only the representative recovers 20 crossings without changing the peak.
With two groups, even the mean misses the rush.

.. _output-contract:

Using exported results
----------------------

The :class:`~vaelchi.ClusterResult` stores one label per day. To use the
profiles outside Python, export a copy and keep the timestamps and units
alongside it. You can check the mapping after a JSON round trip.

.. code-block:: python

   import json
   import numpy as np

   payload = json.loads(json.dumps(three.to_dict()))
   profiles = np.asarray(payload["representatives"])
   rebuilt = profiles[payload["labels"]]
   print(np.array_equal(rebuilt, three.reconstruct()))  # True
   print(rebuilt.reshape(-1, profiles.shape[-1]).shape)  # (56, 1)

If you previously used :func:`~vaelchi.ahc`, its reconstruction
already combines days and intervals. See :doc:`../../migration` for the
axis changes and :doc:`../../examples/representative_days` for a legacy
two-feature export.

Try your own week
-----------------

Replace ``counts`` in the download with 56 consecutive three-hour counts
starting Monday at midnight. Run it again and compare
``sum(counts)``, ``max(counts)`` and ``sum(x > 100 for x in counts)`` with
the printed results. Which fit keeps the intervals that matter on your bridge?
