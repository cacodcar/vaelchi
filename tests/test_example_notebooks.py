"""Compare the notebooks with the original console examples."""

import doctest
import json
import runpy
from pathlib import Path

import numpy as np
import pytest

from examples import bicycle_week

EXAMPLES = Path(__file__).resolve().parents[1] / "docs" / "examples"


@pytest.mark.parametrize(
    "name", ["transport", "energy", "manufacturing", "weather"]
)
def test_example_notebook(name, tmp_path, monkeypatch, capsys):
    """Run each cell in order without any companion files."""
    source = EXAMPLES / f"{name}.ipynb"
    notebook = json.loads(source.read_text(encoding="utf-8"))
    cells = [c for c in notebook["cells"] if c["cell_type"] == "code"]
    transcript = source.with_suffix(".rst").read_text(encoding="utf-8")
    examples = doctest.DocTestParser().get_examples(transcript)
    expected = "".join(example.want for example in examples)
    saved = "".join(
        "".join(out["text"]) for cell in cells for out in cell["outputs"]
    )
    np.testing.assert_equal(saved, expected)

    monkeypatch.chdir(tmp_path)
    namespace = {}
    for cell in cells:
        script = tmp_path / "cell.py"
        script.write_text("".join(cell["source"]), encoding="utf-8")
        namespace = runpy.run_path(str(script), init_globals=namespace)
        output = "".join("".join(out["text"]) for out in cell["outputs"])
        np.testing.assert_equal(capsys.readouterr().out, output)

    if name == "transport":
        np.testing.assert_equal(namespace["counts"], bicycle_week.counts)
