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


def chart(week):
    """Plot bin centres on fixed axes and mark Wednesday from 3 to 6 pm."""

    def trace(values):
        return " ".join(
            f"{44 + 10 * i},{232 - 1.5 * v:g}" for i, v in enumerate(values.flat)
        )

    recorded = ORIGINAL[WEDNESDAY, AFTERNOON, 0]
    fitted = week[WEDNESDAY, AFTERNOON, 0]
    x = 44 + 10 * (WEDNESDAY * STEPS + AFTERNOON)
    y = 232 - 1.5 * fitted
    change = f"{recorded:g} → {fitted:g}"
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="-16 0 624 270" '
        'class="bicycle-chart" role="img">',
        f'<title>Wednesday 3–6 pm: {recorded:g} crossings recorded, '
        f'{fitted:g} reconstructed</title>',
        '<rect x="199" y="35" width="80" height="197" fill="currentColor" opacity=".06"/>',
    ]
    for i, day in enumerate(bike.names):
        parts.append(f'<text x="{79 + 80 * i}" y="258">{day}</text>')
    for value in (0, 50, 100):
        row = 232 - 1.5 * value
        style = 'stroke-dasharray="3 5"' if value == 100 else 'opacity=".25"'
        parts.extend([
            f'<path d="M39 {row:g}h560" stroke="currentColor" {style}/>',
            f'<text x="10" y="{row + 6:g}">{value}</text>',
        ])
    parts.extend([
        '<g fill="none" stroke-linejoin="round">',
        f'<polyline points="{trace(ORIGINAL)}" stroke="currentColor" stroke-width="3"/>',
        f'<polyline points="{trace(week)}" stroke="var(--fit)" stroke-width="4" stroke-dasharray="8 5"/>',
        f'<path d="M{x} {y:g}l24 -24V24h12" stroke="var(--fit)" stroke-width="2"/>',
        '</g>',
        f'<circle cx="{x}" cy="{y:g}" r="6" fill="var(--fit)"/>',
        '<text x="435" y="30" style="fill:var(--fit)">'
        f'Wed<tspan> 3–6 pm</tspan> · {change}</text>',
        '</svg>',
    ])
    return "\n".join(parts) + "\n"


def weights(fit):
    return ", ".join(f"{w:g}" for w in fit.weights)


def section(fit):
    original, high, count = bike.summary(ORIGINAL)
    total, peak, above = bike.summary(fit.reconstruct())
    n = len(fit.weights)
    if n == 2:
        interpretation = (
            "Tuesday stands in for Wednesday. The total matches, "
            "but the only rush above 100 disappears."
        )
    else:
        interpretation = (
            "Wednesday represents itself. The rush returns, "
            f"but the week loses {original - total:g} crossings."
        )
    return f""".. rst-class:: bicycle-state

{n} days
------

.. raw:: html
   :file: ../_static/bicycle/{n}.svg

{interpretation}

.. list-table::
   :header-rows: 1
   :class: bicycle-results

   * - Crossings
     - Original
     - {n} days
   * - Week
     - {original:,.0f}
     - {total:,.0f}
   * - Peak
     - {high:g}
     - {peak:g}
   * - Bins > 100
     - {count}
     - {above}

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
        outputs[DOCS / f"_static/bicycle/{n}.svg"] = chart(fit.reconstruct())
        outputs[DOCS / f"_includes/bicycle-{n}.inc"] = section(fit)
    for path, content in outputs.items():
        if args.check:
            if not path.exists() or path.read_text(encoding="utf8") != content:
                sys.exit(f"Stale {path}. Run python docs/_tools/render_bicycle.py")
        else:
            path.write_text(content, encoding="utf8")


if __name__ == "__main__":
    main()
