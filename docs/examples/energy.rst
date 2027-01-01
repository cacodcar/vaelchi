Energy · Keep years independent
===============================

A planner has two sample days from each of two years. Demand is average
power in MW and solar availability is a fraction of installed capacity.
Each step lasts 12 hours. Keep both columns on the same clock so each
selected day contains a demand profile and its corresponding solar profile.

.. code-block:: pycon

   >>> from vaelchi import Data
   >>> demand = [2, 4, 2, 4, 5, 7, 5, 7]
   >>> solar = [0, 0.8, 0, 0.8, 0, 0.6, 0, 0.6]
   >>> years = [2025, 2025, 2026, 2026]
   >>> days = Data(demand, solar).reshape(2)
   >>> fit = days.kmeans(1, groups=years)
   >>> fit.representative_indices, fit.weights.tolist()
   ((0, 2), [2.0, 2.0])
   >>> fit.labels.tolist()
   [0, 0, 1, 1]
   >>> source_years = [years[i] for i in fit.representative_indices]
   >>> [source_years[row] for row in fit.labels] == years
   True

:meth:`~vaelchi.Data.kmeans` takes one group ID per day. Asking for one
representative per year produces two rows. Each year contributes its
first sample day. Every reconstructed day uses a profile from its own
year. Indexing both columns by the same labels keeps them aligned when
you restore the chronology.

.. code-block:: pycon

   >>> import numpy as np
   >>> reconstructed = fit.reconstruct()
   >>> np.array_equal(reconstructed, fit.representatives[fit.labels])
   True
   >>> energy = fit.representatives[:, :, 0].sum(axis=1) * 12
   >>> (energy * fit.weights).tolist()
   [144.0, 288.0]
   >>> reconstructed[:, 1, 1].tolist()
   [0.8, 0.8, 0.6, 0.6]

The sampled days account for 144 and 288 MWh respectively. Multiplying
by 12 converts average MW to MWh. The solar fraction needs a capacity in
MW before the same conversion. Each source day happens to match its
partner exactly. For varied days, :doc:`check the energy error
<../tutorials/evaluation>` before using the reduced set. A single
representative per year can hide a seasonal peak.

From six days to three years
-----------------------------

The two original notebooks use the retained :func:`~vaelchi.ahc` function.
Their saved results use its flattened reconstruction. See
:doc:`../migration` when adapting these examples.

#. Start with :doc:`representative_days` to follow six days of demand and
   temperature through the exported labels and profiles.
#. Continue with :doc:`multiyear_representative_days` for aligned hourly
   demand and solar availability. Each of three years contributes 20
   representative days with weights summing to 365. This notebook uses
   Matplotlib for plots. For leap years, derive the group IDs from the
   dates and check each year's own day count.
