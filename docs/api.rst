API reference
=============

Use :class:`vaelchi.Data` for 0.4.0. For an existing script, see
:doc:`migration`. The :doc:`CLUSTERING` notes cover objectives, ties,
weighting and numerical limits.

**Prepare periods**
   :func:`~vaelchi.fill_missing_values`, :class:`~vaelchi.Data`,
   :meth:`~vaelchi.Data.reshape`, :meth:`~vaelchi.Data.standardize`

**Fit groups**
   :meth:`~vaelchi.Data.kmeans`, :meth:`~vaelchi.Data.ahc`,
   :meth:`~vaelchi.Data.kmedoids`

**Compare sequences**
   :meth:`~vaelchi.Data.pairwise`, :func:`~vaelchi.dtw`,
   :func:`~vaelchi.dtw_matrix`, :func:`~vaelchi.dtw_path`

**Select profiles**
   :meth:`~vaelchi.Data.represent`, :func:`~vaelchi.nearest_centroid`,
   :func:`~vaelchi.medoid`, :func:`~vaelchi.centroid`

**Measure errors**
   :func:`~vaelchi.evaluate`, :class:`~vaelchi.Evaluation`

**Read results**
   :class:`~vaelchi.ClusterResult`, :meth:`~vaelchi.ClusterResult.reconstruct`,
   :meth:`~vaelchi.ClusterResult.to_dict`

**Legacy interfaces**
   :func:`vaelchi.ahc`, :func:`vaelchi.kmeans`, :class:`~vaelchi.AHCResult`,
   :class:`~vaelchi.DTWResult`

**Optional observations**
   :func:`~vaelchi.fetch_nsrdb_data`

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

.. _reference-indices:

Indices and tables
------------------

* :ref:`genindex`
* :ref:`modindex`
* :ref:`search`
