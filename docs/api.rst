API reference
=============

Use :class:`vaelchi.Data` for 0.4.0. For an existing script, see
:doc:`migration`. The :doc:`CLUSTERING` notes cover objectives, ties,
weighting and numerical limits.

.. currentmodule:: vaelchi

Preprocessing
-------------

:doc:`Prepare aligned features <tutorials/preparation>` and
:doc:`fill calendar gaps <tutorials/filling_missing_values>` before fitting.

.. autoclass:: Data
   :members: values, reshape, trim, pad, standardize, normalize

.. autofunction:: fill_missing_values

.. autofunction:: normalize

.. autofunction:: scaling

Clustering
----------

:doc:`Choose a grouping method <tutorials/grouping>`. Each method takes
``k`` representatives per group and returns a :class:`ClusterResult`.

.. automethod:: Data.kmeans

.. automethod:: Data.ahc

.. automethod:: Data.kmedoids

Distances
---------

.. automethod:: Data.pairwise

.. autofunction:: euclidean

Dynamic time warping
~~~~~~~~~~~~~~~~~~~~

:doc:`Inspect the path <tutorials/alignment>` to see which time steps match.

.. autofunction:: dtw

.. autofunction:: dtw_matrix

.. autofunction:: dtw_path

Representatives
---------------

:doc:`Compare observed days and means <tutorials/representation>`
without fitting new groups.

.. automethod:: Data.represent

.. autofunction:: nearest_centroid

.. autofunction:: medoid

.. autofunction:: centroid

Evaluation
----------

:doc:`Measure reconstruction errors <tutorials/evaluation>` in input units.

.. autofunction:: evaluate

.. autoclass:: Evaluation

Clustering results
------------------

.. autoclass:: ClusterResult
   :members:

Legacy functions
----------------

The retained functions use the earlier interface. The historical
object-returning DTW call is ``vaelchi.algorithms.dtw.dtw``.

.. autofunction:: ahc

.. autofunction:: kmeans

.. autoclass:: AHCResult

.. autoclass:: DTWResult
   :members:

Compatibility helpers
---------------------

These helpers retain their historical behavior. In particular,
``find_euclidean_distance`` returns a **squared** distance.
``remove_outliers`` was moved from Energia and retains sequential in-place
replacement. Its documented boundary and window limitations also remain.

.. automodule:: vaelchi.functions.legacy
   :members:

.. currentmodule:: vaelchi

NSRDB observations
------------------

Optional data access requires a network connection.
Install ``vaelchi[nsrdb]`` and configure h5pyd access to NREL's HSDS service.
The ordinary Vaelchi installation does not require h5pyd or remote access.

.. autofunction:: fetch_nsrdb_data

Indices and tables
------------------

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
