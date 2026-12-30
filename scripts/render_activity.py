#!/usr/bin/env python3
"""Render the public GitHub contribution calendar as two accessible SVG cards."""

import argparse
import datetime as dt
import html
import json
from pathlib import Path


MONTHS = ("Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Sep", "Oct", "Nov", "Dic")
PALETTES = {
    "dark": ("#0d1117", "#30363d", "#e6edf3", "#8b949e", ("#161b22", "#0e4429", "#006d32", "#26a641", "#39d353")),
    "light": ("#ffffff", "#d0d7de", "#1f2328", "#57606a", ("#ebedf0", "#9be9a8", "#40c463", "#30a14e", "#216e39")),
}


def text(x, y, value, size, color, weight=400, anchor="start"):
    return (
        f'<text x="{x}" y="{y}" fill="{color}" font-family="-apple-system,BlinkMacSystemFont,'
        f'Segoe UI,Arial,sans-serif" font-size="{size}" font-weight="{weight}" '
        f'text-anchor="{anchor}">{html.escape(str(value))}</text>'
    )


def render(calendar, theme, selected_year=None):
    background, border, foreground, muted, colors = PALETTES[theme]
    weeks = calendar["weeks"]
    days = [day for week in weeks for day in week["contributionDays"]]
    if not days or len(weeks) > 54:
        raise ValueError("GitHub returned an empty or unexpectedly long calendar")
    total = calendar["totalContributions"]
    if sum(day["contributionCount"] for day in days) != total:
        raise ValueError("Daily contributions do not match the calendar total")

    width = 872
    grid_x, grid_y, step, cell = 69, 96, 14, 10
    right = grid_x + (len(weeks) - 1) * step + cell
    year = selected_year or days[-1]["date"][:4]
    period = f"en {year}" if selected_year else "en los últimos 12 meses"
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="235" viewBox="0 0 {width} 235" role="img" aria-labelledby="title desc">',
        f'<title id="title">{total:,} contribuciones {period}</title>'.replace(",", "."),
        '<desc id="desc">Calendario de aportes públicos y privados anónimos de Cristóbal Henriquez. Cada cuadro representa un día.</desc>',
        f'<rect width="{width}" height="235" rx="12" fill="{background}"/>',
        text(20, 36, f"{total:,}".replace(",", "."), 22, foreground, 700),
        text(101, 35, f"contribuciones {period}", 15, foreground, 500),
        f'<rect x="{width - 81}" y="16" width="60" height="30" rx="7" fill="#234f9d"/>',
        text(width - 51, 36, year, 14, "#ffffff", 600, "middle"),
        f'<rect x="20" y="53" width="{width - 40}" height="167" rx="8" fill="none" stroke="{border}"/>',
    ]

    seen_months = set()
    for column, week in enumerate(weeks):
        for day in week["contributionDays"]:
            date = dt.date.fromisoformat(day["date"])
            if date.day <= 7 and date.month not in seen_months:
                seen_months.add(date.month)
                parts.append(text(grid_x + column * step, 83, MONTHS[date.month - 1], 11, muted))
            level = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2,
                     "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}[day["contributionLevel"]]
            # GitHub's calendar starts on Sunday.
            x, y = grid_x + column * step, grid_y + ((date.weekday() + 1) % 7) * step
            parts.append(
                f'<rect x="{x}" y="{y}" width="{cell}" height="{cell}" rx="2" '
                f'fill="{colors[level]}" stroke="{border}" stroke-width=".5">'
                f'<title>{day["date"]}: {day["contributionCount"]} contribuciones</title></rect>'
            )

    # A restrained arcade trail brings movement to the real calendar without
    # obscuring its data. The marker disappears for reduced-motion visitors.
    route = "M 94 115 H 206 V 143 H 346 V 129 H 486 V 171 H 626 V 143 H 766"
    motion = "M 0 0 H 112 V 28 H 252 V 14 H 392 V 56 H 532 V 28 H 672"
    parts.extend((
        '<style>@media (prefers-reduced-motion: reduce) {.arcade {display:none}}</style>',
        f'<path class="arcade" d="{route}" fill="none" stroke="{foreground}" '
        'stroke-width="1.25" stroke-opacity=".52" stroke-linejoin="round"/>',
        '<circle class="arcade" cx="94" cy="115" r="3.5" fill="#f7d046" stroke="#ffffff" stroke-width="1">'
        f'<animateMotion path="{motion}" dur="13s" repeatCount="indefinite"/></circle>',
    ))

    for weekday, label in ((1, "Lun"), (3, "Mié"), (5, "Vie")):
        parts.append(text(30, grid_y + weekday * step + 9, label, 10, muted))
    parts.append(text(35, 207, "Menos", 11, muted))
    for level, color in enumerate(colors):
        parts.append(f'<rect x="{right - 123 + level * 16}" y="198" width="10" height="10" rx="2" fill="{color}" stroke="{border}" stroke-width=".5"/>')
    parts.append(text(right - 33, 207, "Más", 11, muted))
    parts.append('</svg>')
    return "\n".join(parts) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("input", type=Path, help="JSON returned by GitHub GraphQL")
    parser.add_argument("--output-dir", type=Path, default=Path("assets"))
    parser.add_argument("--year", help="Calendar year for an expandable archive card")
    args = parser.parse_args()
    data = json.loads(args.input.read_text())
    calendar = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    args.output_dir.mkdir(parents=True, exist_ok=True)
    for theme in PALETTES:
        suffix = f"{args.year}-{theme}" if args.year else theme
        (args.output_dir / f"github-activity-{suffix}.svg").write_text(render(calendar, theme, args.year))
    print(f'Rendered {calendar["totalContributions"]} contributions')


if __name__ == "__main__":
    main()
