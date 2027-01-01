"""Build Vaelchi documentation with Sphinx Book Theme."""

import re
import sys
import tomllib
from pathlib import Path

# Read the release without importing scientific dependencies during setup.
ROOT = Path(__file__).resolve().parents[1]
with (ROOT / "pyproject.toml").open("rb") as stream:
    release = tomllib.load(stream)["project"]["version"]
version = release
project = "Vaelchi"
author = "Rahul Kakodkar"
copyright = "2023-2026, Rahul Kakodkar"

extensions = [
    "myst_nb",
    "sphinx.ext.autodoc",
    "sphinx.ext.autosummary",
    "sphinx.ext.napoleon",
    "sphinx.ext.viewcode",
    "sphinx_copybutton",
    "sphinx_design",
    "sphinx_togglebutton",
    "sphinx_tabs.tabs",
]
master_doc = "index"
source_suffix = {
    ".rst": "restructuredtext",
    ".md": "myst-nb",
    ".ipynb": "myst-nb",
}
exclude_patterns = [
    "_build",
    # Archived examples, migration notes and maintainer records stay in Git.
    "examples/representative_days.ipynb",
    "examples/multiyear_representative_days.ipynb",
    "examples/script.rst",
    # The original console examples remain executable as doctests in CI.
    "examples/transport.rst",
    "examples/energy.rst",
    "examples/manufacturing.rst",
    "examples/weather.rst",
    "migration.rst",
    "CLUSTERING.md",
    "QUALITY.md",
    "QUALITY_GATES.md",
    "RELEASING.md",
    "validation",
    "changelog.rst",
    "contributing.rst",
    "Thumbs.db",
    ".DS_Store",
    "**/.ipynb_checkpoints",
]
myst_enable_extensions = [
    "amsmath",
    "deflist",
    "dollarmath",
    "colon_fence",
    "substitution",
]
# Copy runnable input from the interactive examples, omitting prompts and output.
copybutton_prompt_text = r">>> |[.]{3} "
copybutton_prompt_is_regexp = True
autosummary_generate = True
add_module_names = False
autodoc_member_order = "bysource"

html_title = "Vaelchi"
html_logo = "_static/vaelchi-logo-light.png"
html_theme_options = {
    "logo": {
        "image_light": "_static/vaelchi-logo-light.png",
        "image_dark": "_static/vaelchi-logo-dark.png",
        "alt_text": "Vaelchi home",
    },
    "repository_url": "https://github.com/cacodcar/vaelchi",
    "secondary_sidebar_items": [],
}


# Import only local build configuration; package APIs come from the installation.
sys.path.insert(0, str(Path(__file__).resolve().parent / "_shared"))
from family_docs import configure

configure(globals(), ROOT / "docs")


html_sidebars = {"**": []}


# Follow the README links, but use the same label style across providers.
# Codecov may report "unknown" until it receives a report for the current ref.
def project_badges():
    """Read the package badges in display order and preserve their targets."""
    readme = (ROOT / "README.md").read_text(encoding="utf-8")
    badges = re.findall(
        r"\[!\[([^\]]+)\]\(([^)]+)\)\]\(([^)]+)\)",
        readme.split("# Vaelchi")[0],
    )
    shields = "https://img.shields.io/"
    for label, image, link in badges:
        source = image
        if label == "Coverage":
            source = shields + "badge/coverage-report-476752"
        elif label == "Codacy Badge":
            source = (
                shields
                + "codacy/grade/"
                + source.rsplit("/", 1)[1]
                + "?label=Codacy"
            )
        elif label == "Quality":
            source = (
                shields + "github/actions/workflow/status/cacodcar/vaelchi/"
                "quality.yml?branch=main&label=quality"
            )
        if source.startswith(shields):
            source += ("&" if "?" in source else "?") + "labelColor=11203b"
            if label in {"PyPI", "Documentation", "Quality", "Last Commit"}:
                source += "&color=1149bd"
            else:
                source += "&color=476752"
        yield label, source, link


def setup(app):
    """Style the two bicycle pages and activate controls on the homepage."""

    def lesson_assets(app, pagename, templatename, context, doctree):
        if pagename in {"index", "tutorials/getting_started/clustering"}:
            app.add_css_file("bicycle/lesson.css")
        if pagename == "index":
            context["badges"] = list(project_badges())
            app.add_js_file("bicycle/lesson.js", defer="defer")

    app.connect("html-page-context", lesson_assets)
