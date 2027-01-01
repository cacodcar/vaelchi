What did the reduction change?
==============================

Save :download:`bicycle_week.py <../../examples/bicycle_week.py>` in
your working directory. Suppose the bridge needs a second attendant
whenever a three-hour count exceeds 100. Compare the two reconstructions
with the original week before looking at the fitting score.

.. code-block:: pycon

   >>> from bicycle_week import days, two, three, two_means, summary
   >>> from vaelchi import evaluate
   >>> original = days.values
   >>> for week in (original, two.reconstruct(), three.reconstruct()):
   ...     total, peak, above = summary(week)
   ...     print(int(total), int(peak), int(above))
   1600 120 1
   1600 80 0
   1580 120 1

Only the three-day fit calls for a second attendant. To check the timing,
compare the positions of the exceedances as well as their count.

.. code-block:: pycon

   >>> import numpy as np
   >>> np.argwhere(three.reconstruct() > 100).tolist()
   [[2, 5, 0]]
   >>> score = evaluate(original, two.reconstruct())
   >>> score.errors["bias"], score.errors["max_abs"]
   (0.0, 40.0)
   >>> score.feature_errors["mae"].round(2).tolist()
   [1.93]

:func:`~vaelchi.evaluate` subtracts actual counts from reconstructed counts.
Positive and negative errors cancel in the bias. The mean absolute error
is 1.93 crossings per interval, yet one interval misses by 40. Does
keeping Wednesday improve both measures?

.. code-block:: pycon

   >>> other = evaluate(original, three.reconstruct())
   >>> round(other.errors["bias"], 2), other.feature_errors["mae"].round(2).tolist()
   (-0.36, [0.79])

The mean absolute error falls to 0.79. The weekly shortfall of 20 across
56 intervals gives a bias of about −0.36 crossings per interval.

For several features, read each column in its own units. A demand error
of 2 MW and a solar fraction error of 0.1 need separate tolerances.

.. code-block:: pycon

   >>> actual = [[4, 0.5], [6, 0.7]]
   >>> reduced = [[6, 0.6], [4, 0.6]]
   >>> evaluate(actual, reduced).feature_errors["mae"].round(2).tolist()
   [2.0, 0.1]

Why are there two squared errors?
---------------------------------

K-means minimizes the sum of squared deviations from each group's mean.
The two observed profiles replace those means with Tuesday and Saturday.
Measure both choices on the same labels and scale.

.. code-block:: pycon

   >>> round(two.objective, 1), round(two_means.errors["sse"], 1)
   (1737.8, 1737.8)
   >>> two.errors["sse"]
   1906.0
   >>> float(np.square(original - two.reconstruct()).sum())
   1906.0

Choosing observed days adds 168.2 squared crossings. Neither two-day
choice preserves the rush. If you standardized before fitting, reconstruct
in original units with :meth:`~vaelchi.Data.represent` before applying the
100-crossing rule. Pass the original sample weights to
:func:`~vaelchi.evaluate` for a weighted comparison.
