.. list-table::
   :header-rows: 1
   :class: bicycle-comparison

   * - Fit
     - Source days
     - Weights
     - Week
     - Peak
     - Bins > 100
   * - Original
     - All seven
     - 1 each
     - 1,600
     - 120
     - 1
   * - K-means (2 observed)
     - Tue, Sat
     - 5, 2
     - 1,600
     - 80
     - 0
   * - K-means (3 observed)
     - Mon, Wed, Sat
     - 4, 1, 2
     - 1,580
     - 120
     - 1
   * - Adjacent Ward (3 observed)
     - Tue, Thu, Sat
     - 3, 2, 2
     - 1,588
     - 80
     - 0
   * - K-means (3 means)
     - Synthetic
     - 4, 1, 2
     - 1,600
     - 120
     - 1
   * - K-means (2 means)
     - Synthetic
     - 5, 2
     - 1,600
     - 84.8
     - 0
