"""OpenAI Codex: representative periods and independent sequence alignment."""

import json

from vaelchi import Data, dtw, dtw_matrix, dtw_path


def main():
    """Print portable clustering and alignment results for two small cases."""
    clustered = Data([0, 1, 10, 11, 0, 1, 10, 11]).reshape(2).kmeans(2)
    x, y = [0, 10], [10]
    aligned = {
        "distance": dtw(x, y),
        "path": dtw_path(dtw_matrix(x, y)).tolist(),
    }
    print(
        json.dumps(
            {
                "clustering": clustered.to_dict(),
                "alignment": aligned,
            },
            indent=2,
            allow_nan=False,
        )
    )


if __name__ == "__main__":
    main()
