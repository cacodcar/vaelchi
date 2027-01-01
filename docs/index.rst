:html_theme.sidebar_secondary.remove:

Can two days stand in for a week?
=================================

Vaelchi groups similar periods in a time series and lets you reconstruct the
original sequence from representative profiles.

A bridge counter records bicycle crossings every three hours. If we keep two
days to represent the week, will we still spot every interval above 100 crossings?

.. raw:: html

   <div class="bicycle-key">
     <span>Original</span><span>Reconstructed</span>
   </div>

.. include:: _includes/bicycle-2.inc

.. include:: _includes/bicycle-3.inc

Try it yourself
---------------

:doc:`Run the example <tutorials/getting_started/clustering>` ·
:ref:`How were the days chosen? <chosen-days>`

.. toctree::
   :maxdepth: 2
   :caption: Tutorials & Guide
   :hidden:

   tutorials/getting_started/index
   tutorials/filling_missing_values
   tutorials/kmeans_and_dtw
   CLUSTERING

.. toctree::
   :maxdepth: 1
   :caption: Interactive Examples
   :hidden:

   examples/representative_days
   examples/multiyear_representative_days
   examples/script

.. toctree::
   :maxdepth: 1
   :caption: API Reference
   :hidden:

   api

.. toctree::
   :maxdepth: 1
   :caption: Information
   :hidden:

   changelog
   license
   QUALITY_GATES
   QUALITY
   RELEASING
