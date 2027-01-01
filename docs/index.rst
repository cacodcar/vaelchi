:html_theme.sidebar_secondary.remove:

.. _time-series-analysis-with-vaelchi:
.. _vaelchi:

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

.. _quick-start:

Try it yourself
---------------

:doc:`Run the example <tutorials/getting_started/clustering>` ·
:ref:`How were the days chosen? <chosen-days>`

.. Old README fragment URLs still work, including without JavaScript.

.. container:: former-section
   :name: installation

   :doc:`Install Vaelchi <tutorials/getting_started/installation>`

.. container:: former-section
   :name: features

   :doc:`Explore Vaelchi's features in the API reference <api>`

.. container:: former-section
   :name: clustering-in-0-4-0

   :doc:`Clustering in 0.4.0 <migration>`

.. container:: former-section
   :name: license-and-authorship

   :doc:`License and authorship <license>`

.. container:: former-section
   :name: api-reference

   :doc:`API reference <api>`

.. container:: former-section
   :name: indices-and-tables

   :ref:`Indices and tables <reference-indices>`

.. toctree::
   :maxdepth: 2
   :caption: Start here
   :hidden:

   tutorials/getting_started/index

.. toctree::
   :maxdepth: 1
   :caption: Working with data
   :hidden:

   tutorials/preparation
   tutorials/filling_missing_values

.. toctree::
   :maxdepth: 1
   :caption: Clustering
   :hidden:

   tutorials/grouping
   tutorials/kmeans_and_dtw
   tutorials/alignment

.. toctree::
   :maxdepth: 1
   :caption: Representation
   :hidden:

   tutorials/representation

.. toctree::
   :maxdepth: 1
   :caption: Evaluation
   :hidden:

   tutorials/evaluation

.. toctree::
   :maxdepth: 1
   :caption: Applications
   :hidden:

   examples/transport
   examples/energy
   examples/manufacturing
   examples/weather

.. toctree::
   :maxdepth: 1
   :caption: Legacy examples
   :hidden:

   Six days · Notebook <examples/representative_days>
   Multiple years · Notebook <examples/multiyear_representative_days>
   Six days · Script <examples/script>

.. toctree::
   :maxdepth: 1
   :caption: Reference
   :hidden:

   api
   migration
   CLUSTERING

.. toctree::
   :maxdepth: 1
   :caption: Project
   :hidden:

   contributing
   changelog
   license
   QUALITY_GATES
   QUALITY
   validation/ahc/README
   RELEASING
