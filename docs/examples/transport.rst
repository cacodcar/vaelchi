Transport · Schedule the bridge crew
====================================

The :doc:`bicycle lesson <../tutorials/getting_started/clustering>`
flags intervals above 100 crossings. Suppose roadworks
lower that threshold to 75. Does keeping Wednesday still solve the
scheduling problem?

Save :download:`bicycle_week.py <../../examples/bicycle_week.py>` in your
working directory. Compare the days that need a crew in the 3 to 6 pm
interval. Exactly 75 crossings is within capacity.

.. code-block:: pycon

   >>> from bicycle_week import days, names, two, three
   >>> def roster(week, limit):
   ...     return [day for day, count in zip(names, week[:, 5, 0])
   ...             if count > limit]
   >>> roster(days.values, 75)
   ['Mon', 'Tue', 'Wed']
   >>> roster(two.reconstruct(), 75)
   ['Mon', 'Tue', 'Wed', 'Thu', 'Fri']
   >>> roster(three.reconstruct(), 75)
   ['Mon', 'Tue', 'Wed', 'Thu', 'Fri']

Both :meth:`~vaelchi.Data.kmeans` fits add two unnecessary shifts. In the
three-day fit Monday's 76 substitutes for Thursday's 75 and Friday's 73.
Recovering the largest
rush was sufficient for the earlier rule but leaves smaller peaks near
the new threshold unresolved. Check the
:doc:`reconstruction <../tutorials/evaluation>` at the operating threshold
before assigning a crew.
