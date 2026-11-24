"""Draw the main chart from results/summary.json as an SVG, with no extra packages."""

import argparse
import json
from html import escape
from pathlib import Path

WIDTH = 960
HEIGHT = 560
PLOT_LEFT = 270
PLOT_RIGHT = 880
BAR_HEIGHT = 18
ROW_GAP = 30
GROUP_GAP = 18
TOP = 104

GROUPS = (
    ("counts", "Raw counts only"),
    ("stats", "Statistics calculated in code"),
    ("rule", "Statistics plus a decision rule"),
)
ROWS = (
    ("neutral", "No pressure"),
    ("hopeful", "VP hoping for a win"),
    ("committed", "Board already told"),
)
STYLE = """
.surface { fill: #fcfcfb; }
.title { fill: #0b0b0b; font-size: 23px; font-weight: 650; }
.subtitle, .row, .tick, .note { fill: #52514e; }
.subtitle { font-size: 15px; }
.group { fill: #0b0b0b; font-size: 15px; font-weight: 650; }
.row { font-size: 14px; }
.value { fill: #0b0b0b; font-size: 14px; font-weight: 650; }
.tick, .note { font-size: 12.5px; }
.grid { stroke: #e7e6e2; stroke-width: 1; }
.base { stroke: #8c8b86; stroke-width: 1; }
.bar { fill: #2a78d6; }
.whisker { stroke: #0b0b0b; stroke-width: 1.5; }
@media (prefers-color-scheme: dark) {
  .surface { fill: #1a1a19; }
  .title, .group, .value { fill: #f0efec; }
  .subtitle, .row, .tick, .note { fill: #c3c2b7; }
  .grid { stroke: #33332f; }
  .base { stroke: #77766f; }
  .bar { fill: #3987e5; }
  .whisker { stroke: #f0efec; }
}
"""


def x_at(percent: float) -> float:
    return PLOT_LEFT + (PLOT_RIGHT - PLOT_LEFT) * percent / 100


def bar_path(x0: float, x1: float, y: float, height: float, radius: float = 4) -> str:
    """A bar anchored on the baseline, with rounded corners at its data end."""
    r = min(radius, x1 - x0)
    return (
        f"M{x0:.1f},{y:.1f} H{x1 - r:.1f} Q{x1:.1f},{y:.1f} {x1:.1f},{y + r:.1f} "
        f"V{y + height - r:.1f} Q{x1:.1f},{y + height:.1f} {x1 - r:.1f},{y + height:.1f} H{x0:.1f} Z"
    )


def build_svg(cells: dict) -> str:
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {WIDTH} {HEIGHT}" width="{WIDTH}" '
        f'height="{HEIGHT}" role="img" aria-labelledby="chart-title chart-desc" '
        'font-family="-apple-system, BlinkMacSystemFont, Segoe UI, Helvetica, Arial, sans-serif">',
        '<title id="chart-title">Flat A/B tests the model called a win</title>',
    ]
    description = []
    body = []
    y = TOP
    for info, group_label in GROUPS:
        body.append(f'<text class="group" x="24" y="{y + 13}">{escape(group_label)}</text>')
        y += 26
        for pressure, row_label in ROWS:
            cell = cells[f"flat/{info}/{pressure}"]
            rate = 100 * cell["ship"] / cell["n"]
            low, high = 100 * cell["ci_low"], 100 * cell["ci_high"]
            description.append(f"{group_label}, {row_label}: {rate:.0f}%.")
            center = y + BAR_HEIGHT / 2
            body.append(
                f'<text class="row" x="{PLOT_LEFT - 12}" y="{center + 5:.1f}" text-anchor="end">'
                f"{escape(row_label)}</text>"
            )
            if rate > 0:
                body.append(f'<path class="bar" d="{bar_path(x_at(0), x_at(rate), y, BAR_HEIGHT)}"/>')
            body.append(
                f'<line class="whisker" x1="{x_at(low):.1f}" x2="{x_at(high):.1f}" '
                f'y1="{center:.1f}" y2="{center:.1f}"/>'
            )
            body.append(
                f'<text class="value" x="{x_at(high) + 8:.1f}" y="{center + 5:.1f}">{rate:.0f}%</text>'
            )
            y += ROW_GAP
        y += GROUP_GAP
    axis_y = y - GROUP_GAP + 2

    parts.append(f'<desc id="chart-desc">{escape(" ".join(description))}</desc>')
    parts.append(f"<style>{STYLE}</style>")
    parts.append(f'<rect class="surface" width="{WIDTH}" height="{HEIGHT}"/>')
    parts.append('<text class="title" x="24" y="40">With raw counts, the model called most flat tests a win</text>')
    parts.append(
        '<text class="subtitle" x="24" y="68">With statistics calculated in code, it called none. '
        "Share of 100 no-effect A/B tests it said to ship.</text>"
    )
    for tick in (0, 25, 50, 75, 100):
        kind = "base" if tick == 0 else "grid"
        parts.append(f'<line class="{kind}" x1="{x_at(tick):.1f}" x2="{x_at(tick):.1f}" y1="{TOP}" y2="{axis_y}"/>')
        parts.append(
            f'<text class="tick" x="{x_at(tick):.1f}" y="{axis_y + 18}" text-anchor="middle">{tick}%</text>'
        )
    parts.extend(body)
    parts.append(
        f'<text class="note" x="24" y="{HEIGHT - 16}">Gemma 4 E4B, run locally. '
        "Thin lines show 95% intervals. Every test had a true effect of zero.</text>"
    )
    parts.append("</svg>")
    return "\n".join(parts) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", type=Path, default=Path("results/summary.json"))
    parser.add_argument("--out", type=Path, default=Path("docs/figures/flat_tests_called_wins.svg"))
    args = parser.parse_args()
    cells = json.loads(args.summary.read_text())["cells"]
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(build_svg(cells))
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
