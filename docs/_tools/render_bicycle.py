"""Regenerate the Sphinx bicycle figures and tables, or verify with --check."""

import argparse
import sys
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DOCS.parent / "examples"))
import bicycle_week as bike  # noqa: E402

ORIGINAL = bike.days.values
WEDNESDAY = 2
AFTERNOON = 5
STEPS = ORIGINAL.shape[1]


def chart(fit):
    """Keep raw counts in the plot so inspection and drawing use the same points."""
    week = fit.reconstruct()
    index = WEDNESDAY * STEPS + AFTERNOON
    recorded = ORIGINAL.flat[index]
    fitted = week.flat[index]
    x = 100 * (index + 0.5) / week.size
    peak = ORIGINAL.max()

    def y(value):
        # The plot runs from 16% to 88% of the canvas, leaving room for labels.
        return 88 - 72 * value / peak

    def trace(values, label):
        points = " ".join(
            f"{i + 0.5},{v:g}" for i, v in enumerate(values.flat)
        )
        return f'<polyline class="{label}" points="{points}"/>'

    change = (
        f"{recorded:g} → {fitted:g}"
        if fitted != recorded
        else f"{fitted:g} retained"
    )
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" class="bicycle-chart" role="img" '
        f'data-days="{len(fit.weights)}" data-start="{index}">',
        f"<title>Wednesday 3&#8211;6 pm: {recorded:g} crossings recorded, "
        f"{fitted:g} reconstructed</title>",
        '<line class="axis" x1="0" x2="0" y1="16%" y2="88%"/>',
    ]
    for i, day in enumerate(bike.names):
        center = 100 * (i + 0.5) / len(bike.names)
        parts.append(
            f'<text class="weekday" x="{center:g}%" y="88%" dy="1.5em">{day}</text>'
        )
    for value in (0, 50, 100, peak):
        row = y(value)
        if value != peak:
            style = {0: "axis", 50: "grid", 100: "threshold"}[value]
            parts.append(
                f'<line class="{style}" x1="0" x2="100%" y1="{row:g}%" y2="{row:g}%"/>'
            )
        parts.append(
            f'<text class="tick" x="-7" y="{row:g}%" dy=".3em">{value:g}</text>'
        )

    # Scale only the data. Text, markers and strokes stay crisp at every width.
    parts.extend(
        [
            f'<svg y="16%" width="100%" height="72%" viewBox="0 0 {week.size} {peak:g}" '
            'preserveAspectRatio="none" overflow="visible">',
            f'<g transform="translate(0 {peak:g}) scale(1 -1)">',
            trace(ORIGINAL, "observed"),
            trace(week, "fitted"),
            "</g></svg>",
            f'<line class="guide" x1="{x:g}%" x2="{x:g}%" y1="12%" y2="88%"/>',
            f'<circle class="observed" cx="{x:g}%" cy="{y(recorded):g}%" r="5"/>',
            f'<circle class="fitted" cx="{x:g}%" cy="{y(fitted):g}%" r="{3 if fitted == recorded else 5}"/>',
            f'<text class="annotation" x="{x:g}%" dx="9" y="8%">Wed'
            f"<tspan> 3&#8211;6 pm</tspan> · {change}</text>",
            "</svg>",
        ]
    )
    return "\n".join(parts) + "\n"


def weights(fit):
    return ", ".join(f"{w:g}" for w in fit.weights)


def section(fit):
    original, high, count = bike.summary(ORIGINAL)
    total, peak, above = bike.summary(fit.reconstruct())
    n = len(fit.weights)
    if fit is bike.two:
        interpretation = (
            "Five Tuesdays and two Saturdays give the correct total "
            "but miss Wednesday's rush."
        )
    else:
        interpretation = (
            "Wednesday represents itself. The rush returns, "
            f"but the week loses {original - total:g} crossings."
        )
    return f""".. rst-class:: bicycle-state

{n} days
------

.. rst-class:: axis-title

Crossings per three hours

.. container:: bicycle-plot

   .. raw:: html
      :file: ../_static/bicycle/{n}.svg

.. list-table::
   :header-rows: 1
   :class: bicycle-results

   * - Crossings
     - Original
     - {n} days
   * - Weekly crossings
     - {original:,.0f}
     - {total:,.0f}
   * - Peak
     - {high:g}
     - {peak:g}
   * - Intervals above 100
     - {count}
     - {above}

{interpretation}

.. rst-class:: bicycle-sources

**Source days** {bike.sources(fit)} · **Weights** {weights(fit)}
"""


def comparison():
    """Compare all fits, including the two fixed-label centroid choices."""
    rows = [("Original", "All seven", "1 each", ORIGINAL)]
    for name, fit in bike.fits.items():
        rows.append((name, bike.sources(fit), weights(fit), fit.reconstruct()))
    table = """.. list-table::
   :header-rows: 1
   :class: bicycle-comparison

   * - Fit
     - Source days
     - Weights
     - Week
     - Peak
     - Bins > 100
"""
    for name, source, weight, week in rows:
        total, peak, above = bike.summary(week)
        table += f"""   * - {name}
     - {source}
     - {weight}
     - {total:,.0f}
     - {peak:g}
     - {above}
"""
    return table


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    outputs = {DOCS / "_includes/bicycle-comparison.inc": comparison()}
    for fit in (bike.two, bike.three):
        n = len(fit.weights)
        outputs[DOCS / f"_static/bicycle/{n}.svg"] = chart(fit)
        outputs[DOCS / f"_includes/bicycle-{n}.inc"] = section(fit)
    for path, content in outputs.items():
        if args.check:
            if not path.exists() or path.read_text(encoding="utf8") != content:
                sys.exit(
                    f"Stale {path}. Run python docs/_tools/render_bicycle.py"
                )
        else:
            path.write_text(content, encoding="utf8")


if __name__ == "__main__":
    main()
