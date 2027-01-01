Move from 0.3.0 to 0.4.0
=========================

Check the version in the environment that runs your analysis.

.. code-block:: pycon

   >>> import vaelchi
   >>> vaelchi.__version__
   '0.4.0'

New analyses can start with :class:`vaelchi.Data`. Existing scripts can
still call :func:`vaelchi.ahc` or :func:`vaelchi.kmeans`. Compare the
interfaces on four days, each with two readings of the same feature.

.. code-block:: pycon

   >>> from vaelchi import Data, ahc, nearest_centroid
   >>> readings = [10, 12, 10, 12, 20, 24, 20, 24]
   >>> old = ahc(readings, periods=2, period_length=2)
   >>> days = Data(readings).reshape(2)
   >>> new = days.ahc(k=2)
   >>> old.reconstruct().shape, new.reconstruct().shape
   ((8, 1), (4, 2, 1))
   >>> import numpy as np
   >>> np.array_equal(old.reconstruct(), new.reconstruct().reshape(-1, 1))
   True

.. list-table::
   :header-rows: 1

   * - Choice
     - Function interface
     - Data methods
   * - Day length
     - ``period_length=2``
     - ``.reshape(2)``
   * - Representatives per group
     - ``periods=2``
     - ``k=2``
   * - Independent years
     - Fixed ``parent_length`` in days
     - ``groups=`` with one year ID per day
   * - Scale
     - Standardized per parent and time slot
     - Values supplied to the method
   * - Reconstruction
     - Time step, feature
     - Day, step within day, feature

Keep the original timestamps and feature names alongside the numeric
result. Flatten only the first two axes for a downstream hourly table.
The example has identical pairs, so agreement here does not establish
equivalence on other data.

Choose the fitting scale explicitly
-----------------------------------

To reproduce the old scaling within one parent, standardize across days
for each time slot and feature. Keep the selected indices if you want
the observed profiles chosen on that scale.

.. code-block:: pycon

   >>> scaled = days.standardize(axis=0, inplace=False)
   >>> fit = scaled.ahc(k=2)
   >>> profiles = days.values[list(fit.representative_indices)]
   >>> profiles[fit.labels].shape
   (4, 2, 1)

For multiple years, repeat scaling within each year. Passing group IDs
separates the fits but does not undo scaling across years. The default
``standardize()`` pools time slots within each feature. If you want to
choose representatives in the original units, reuse the labels instead.

.. code-block:: pycon

   >>> chosen = days.represent(fit.labels, representative=nearest_centroid)
   >>> chosen.representative_indices
   (0, 2)

Changing scales can change which day is nearest. Initialization and ties
can also differ. See :doc:`CLUSTERING` for the algorithm and compatibility
details, including the historical ``selection="legacy"`` policy.

Edit a copy of the result
-------------------------

:class:`vaelchi.ClusterResult` is immutable. Use ``to_dict()`` for a
detached export. The historical result class remains available from
``vaelchi.result`` for older consumers.

.. code-block:: pycon

   >>> payload = new.to_dict()
   >>> payload["labels"][0] = 9
   >>> new.labels.tolist()
   [0, 0, 1, 1]

Request the alignment separately
---------------------------------

The old object exposed ``.distance`` and ``.path``. In 0.4.0,
:func:`vaelchi.dtw` returns a scalar. Build the full cost matrix only
when you need the path.

.. code-block:: pycon

   >>> from vaelchi.algorithms.dtw import dtw as old_dtw
   >>> from vaelchi import dtw, dtw_matrix, dtw_path
   >>> x, y = [0, 10], [10]
   >>> old_dtw(x, y).distance, dtw(x, y)
   (10.0, 10.0)
   >>> dtw_path(dtw_matrix(x, y)).tolist()
   [[0, 0], [1, 0]]
