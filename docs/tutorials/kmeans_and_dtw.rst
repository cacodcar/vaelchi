K-means and dynamic time warping
===================================

K-means selects representative periods. DTW aligns two sequences that can
progress at different rates. They are independent operations in Vaelchi.

Representative periods with k-means
--------------------------------------

These four days alternate between low and high demand. Each day has two
timesteps. K-means groups similar days even when they are not adjacent:

.. code-block:: python

   from vaelchi import Data

   daily = Data([0, 1, 10, 11, 0, 1, 10, 11]).reshape(2)
   result = daily.kmeans(2)
   print(result.labels.tolist())         # [0, 1, 0, 1]
   print(result.representative_indices)  # (0, 1)
   print(result.reconstruct().shape)     # (4, 2, 1)

Use one group identifier per day to fit years independently. Each group
receives the same number of clusters. Standardize explicitly if the features
need rescaling. See :doc:`../migration`.

Aligning sequences with DTW
----------------------------

.. code-block:: python

   from vaelchi import dtw, dtw_matrix, dtw_path

   print(dtw([0, 10], [10]))   # 10.0
   matrix = dtw_matrix([0, 10], [10])
   print(dtw_path(matrix).tolist())  # [[0, 0], [1, 0]]

Both endpoints participate. An index can repeat while the other advances.
The scalar call uses rolling rows. Request a full matrix only when inspecting
an alignment. A window limits displacement in steps. Multivariate sequences
use Euclidean step costs along one shared path by default. Set
``independent=True`` to add separate feature costs, or supply a scalar
aggregation function with ``aggregate=``.

Runnable example
--------------------

.. literalinclude:: ../../examples/kmeans_and_dtw.py
   :language: python

From a distance to a group
--------------------------

:func:`vaelchi.dtw` returns a cost for one pair. Use
:func:`~vaelchi.dtw_matrix` and :func:`~vaelchi.dtw_path` to inspect the
matched steps. :meth:`~vaelchi.Data.kmeans` always fits in Euclidean
coordinates. To group profiles by alignment cost, pass a distance to
:meth:`~vaelchi.Data.kmedoids`. In :doc:`alignment`, allowing one step
of movement changes which two peaks belong together.
