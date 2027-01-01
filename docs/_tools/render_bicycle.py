"""Regenerate the Sphinx bicycle figures and tables, or verify with --check."""

import argparse
import sys
from pathlib import Path

DOCS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DOCS.parent / "examples"))
import bicycle_week as bike  # noqa: E402


def chart(week):
    """Plot bin centres, with fixed scales and a callout at Wednesday 15:00."""
    def trace(values):
        return " ".join(f"{44 + 10*i},{232 - 1.5*v:g}" for i, v in enumerate(values))

    peak = week[2, 5, 0]
    y = 232 - 1.5 * peak
    parts = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 608 270" '
        'class="bicycle-chart" role="img">',
        f'<title>Wednesday 3–6 pm: 120 crossings recorded, {peak:g} reconstructed</title>',
        '<rect x="199" y="35" width="80" height="197" fill="currentColor" opacity=".06"/>',
    ]
    for i, day in enumerate(bike.names):
        parts.append(f'<text x="{79 + 80*i}" y="258">{day}</text>')
    for value in (0, 50, 100):
        row = 232 - 1.5 * value
        style = 'stroke-dasharray="3 5"' if value == 100 else 'opacity=".25"'
        parts.extend([
            f'<path d="M39 {row}h560" stroke="currentColor" {style}/>',
            f'<text x="17" y="{row+6}">{value}</text>',
        ])
    parts.extend([
        '<g fill="none" stroke-linejoin="round">',
        f'<polyline points="{trace(bike.counts)}" stroke="currentColor" stroke-width="3"/>',
        f'<polyline points="{trace(week.flat)}" stroke="var(--fit)" stroke-width="4" stroke-dasharray="8 5"/>',
        f'<path d="M254 {y:g}l24 -24V24h12" stroke="var(--fit)" stroke-width="2"/>',
        '</g>',
        f'<circle cx="254" cy="{y:g}" r="6" fill="var(--fit)"/>',
        f'<text x="424" y="30" style="fill:var(--fit)">Wed 3–6 pm · {bike.counts[21]} → {peak:g}</text>',
        '</svg>',
    ])
    return "\n".join(parts) + "\n"


def section(fit):
    week = fit.reconstruct()
    n = len(fit.weights)
    total, peak, above = bike.summary(week)
    weights = ", ".join(f"{w:g}" for w in fit.weights)
    interpretation = (
        "Tuesday stands in for Wednesday. The total matches, but the only rush above 100 disappears."
        if n == 2 else
        "Wednesday represents itself. The rush returns, but the week loses 20 crossings."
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
     - {sum(bike.counts):,}
     - {total:,.0f}
   * - Peak
     - {max(bike.counts)}
     - {peak:g}
   * - Bins > 100
     - {sum(v > 100 for v in bike.counts)}
     - {above}

**Source days** {bike.sources(fit)} · **Weights** {weights}
"""


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    outputs = {}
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
