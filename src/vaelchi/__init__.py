"""General time-series clustering with explicit representative mappings."""

from .algorithms.ahc import ahc
from .algorithms.kmeans import kmeans
from .data import Data, centroid, medoid, nearest_centroid
from .distance import dtw, dtw_matrix, dtw_path, euclidean
from .evaluation import ClusterResult, Evaluation, evaluate
from .nsrdb import fetch_nsrdb_data
from .preprocessing import fill_missing_values
from .result import AHCResult, DTWResult
from .scaling import normalize, scaling

# OpenAI Codex: expose independent clustering and alignment APIs.
__all__ = [
    "AHCResult",
    "ClusterResult",
    "DTWResult",
    "Data",
    "Evaluation",
    "ahc",
    "centroid",
    "dtw",
    "dtw_matrix",
    "dtw_path",
    "euclidean",
    "evaluate",
    "fetch_nsrdb_data",
    "fill_missing_values",
    "kmeans",
    "medoid",
    "nearest_centroid",
    "normalize",
    "scaling",
]

#  public package version.
__version__ = "0.4.0"
