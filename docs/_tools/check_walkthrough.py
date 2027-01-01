"""Run the rendered Python blocks in reading order, like a new notebook."""

import subprocess
import sys
from pathlib import Path

from bs4 import BeautifulSoup


def main():
    page = Path(sys.argv[1]) / "tutorials/getting_started/clustering.html"
    soup = BeautifulSoup(page.read_bytes(), "html.parser")
    blocks = soup.select("article .highlight-python pre")
    if not blocks:
        sys.exit(f"No Python blocks found in {page}")

    # Include the actual Sphinx literalinclude, without importing the download.
    source = "\n\n".join(block.get_text() for block in blocks)
    subprocess.run([sys.executable, "-I", "-"], input=source, text=True, check=True)


if __name__ == "__main__":
    main()
