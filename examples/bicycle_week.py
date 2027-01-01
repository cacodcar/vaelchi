"""Compare representative days for one synthetic week of bicycle counts."""

from vaelchi import Data, centroid

counts = [
    2, 4, 62, 23, 26, 76, 32, 5,   # Mon
    2, 4, 64, 24, 27, 80, 34, 5,   # Tue
    2, 4, 54, 20, 21, 120, 33, 6,  # Wed
    2, 4, 66, 24, 28, 75, 31, 4,   # Thu
    2, 4, 63, 25, 29, 73, 34, 6,   # Fri
    4, 2, 15, 55, 65, 40, 16, 3,   # Sat
    4, 2, 13, 53, 63, 43, 19, 3,   # Sun
]

days = Data(counts).reshape(8)
two = days.kmeans(2)
three = days.kmeans(3)
adjacent = days.ahc(3)
means = days.represent(three.labels, representative=centroid)
two_means = days.represent(two.labels, representative=centroid)

names = "Mon Tue Wed Thu Fri Sat Sun".split()


def sources(fit):
    """List observed days in representative row order."""
    indices = fit.representative_indices
    observed = [names[i] for i in indices if i is not None]
    return ", ".join(observed) or "Synthetic"


def summary(week):
    """Return the total, peak and count of intervals above 100."""
    return float(week.sum()), float(week.max()), int((week > 100).sum())


fits = {
    "K-means (2 observed)": two,
    "K-means (3 observed)": three,
    "Adjacent Ward (3 observed)": adjacent,
    "K-means (3 means)": means,
    "K-means (2 means)": two_means,
}


if __name__ == "__main__":
    total, peak, above = summary(days.values)
    print(f"Original week: total {total:g}, peak {peak:g}, above 100 {above}")
    for method, fit in fits.items():
        week = fit.reconstruct()
        total, peak, above = summary(week)
        print(method, sources(fit))
        print("labels", fit.labels, "weights", fit.weights)
        print(f"total {total:g}, peak {peak:g}, above 100 {above}")
