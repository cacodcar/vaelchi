.. role:: question

.. _time-series-analysis-with-vaelchi:
.. _vaelchi:

Can two days :question:`stand in for a week?`
=============================================

A bridge needs a second attendant when more than 100 cyclists cross in three hours.

.. raw:: html

   <div class="bicycle-key">
     <span>Original</span><span>Reconstructed</span>
   </div>

.. include:: _includes/bicycle-2.inc

.. include:: _includes/bicycle-3.inc

.. rst-class:: lesson-links

Explore the example
-------------------

:doc:`Run the example <tutorials/getting_started/clustering>`
:ref:`How were the days chosen? <chosen-days>`

Installation
------------

.. code-block:: shell

   python -m pip install vaelchi

Quick start
-----------

Save :download:`bicycle_week.py <../examples/bicycle_week.py>` in your working
directory. The counter gives us eight readings per day.

.. code-block:: python
   :class: quick-example

   from vaelchi import Data
   from bicycle_week import counts

   days = Data(counts).reshape(8)
   fit = days.kmeans(2)
   week = fit.reconstruct()
   print(week.sum(), week.max())  # 1600.0 80.0

.. Old bookmarks still lead to the corresponding pages without JavaScript.

.. container:: former-section
   :name: features

   :doc:`Explore Vaelchi's features in the API reference <api>`

.. container:: former-section
   :name: clustering-in-0-4-0

   :doc:`Clustering methods <methods>`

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
   :hidden:

   tutorials/getting_started/index
   methods
   examples
   api
   license
