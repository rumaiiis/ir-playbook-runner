"""Inline SVG chart generators for playbook run reports."""

from __future__ import annotations

import html as _html
import math


def _esc(text: str) -> str:
    return _html.escape(str(text))


def gantt_timeline_svg(
    steps: list[tuple[str, str, int, str]],
    width: int = 650,
    bar_height: int = 22,
    gap: int = 4,
) -> str:
    """Gantt-style horizontal bars showing step durations.

    steps: list of (step_name, action, duration_ms, status)
    """
    if not steps:
        return ""

    status_colors = {
        "completed": "#3fb950",
        "success": "#3fb950",
        "failed": "#f85149",
        "skipped": "#d29922",
        "dry_run": "#58a6ff",
    }

    max_dur = max(d for _, _, d, _ in steps) or 1
    label_w = 160
    chart_w = width - label_w - 80
    total_h = len(steps) * (bar_height + gap) + gap + 20

    lines = [
        f'<svg width="{width}" height="{total_h}" xmlns="http://www.w3.org/2000/svg">',
        f'<rect width="{width}" height="{total_h}" fill="#0d1117" rx="6" />',
    ]

    y = gap + 16
    for name, action, dur, status in steps:
        bar_w = max((dur / max_dur) * chart_w, 4)
        color = status_colors.get(status.lower(), "#888")
        display_name = _esc(name[:22] + ".." if len(name) > 22 else name)

        lines.append(
            f'<text x="{label_w - 8}" y="{y + bar_height / 2 + 4}" '
            f'text-anchor="end" fill="#c8e6c9" font-size="11">{display_name}</text>'
        )
        lines.append(
            f'<rect x="{label_w}" y="{y}" width="{bar_w:.1f}" height="{bar_height}" '
            f'rx="3" fill="{color}" opacity="0.8">'
            f"<title>{_esc(name)} ({_esc(action)}): {dur}ms - {_esc(status)}</title></rect>"
        )
        lines.append(
            f'<text x="{label_w + bar_w + 6}" y="{y + bar_height / 2 + 4}" '
            f'fill="#888" font-size="10">{dur}ms</text>'
        )
        y += bar_height + gap

    # time axis label
    lines.append(
        f'<text x="{label_w + chart_w / 2}" y="{total_h - 2}" text-anchor="middle" '
        f'fill="#555" font-size="10">duration (ms)</text>'
    )

    lines.append("</svg>")
    return "\n".join(lines)


def step_status_grid_svg(
    statuses: list[tuple[str, str]],
    cell_size: int = 20,
    cols: int = 10,
) -> str:
    """Grid of colored blocks representing step outcomes.

    statuses: list of (step_name, status)
    """
    if not statuses:
        return ""

    status_colors = {
        "completed": "#3fb950",
        "success": "#3fb950",
        "failed": "#f85149",
        "skipped": "#d29922",
        "dry_run": "#58a6ff",
    }

    rows = math.ceil(len(statuses) / cols)
    gap = 3
    w = cols * (cell_size + gap) + gap
    h = rows * (cell_size + gap) + gap + 24

    rects = []
    for i, (name, status) in enumerate(statuses):
        col = i % cols
        row = i // cols
        x = gap + col * (cell_size + gap)
        y = gap + row * (cell_size + gap)
        color = status_colors.get(status.lower(), "#555")
        rects.append(
            f'<rect x="{x}" y="{y}" width="{cell_size}" height="{cell_size}" '
            f'rx="3" fill="{color}" opacity="0.85">'
            f"<title>#{i + 1} {_esc(name)}: {_esc(status)}</title></rect>"
        )

    # legend
    legend = []
    lx = gap
    for label, color in [("pass", "#3fb950"), ("fail", "#f85149"), ("skip", "#d29922"), ("dry", "#58a6ff")]:
        ly = rows * (cell_size + gap) + gap + 6
        legend.append(
            f'<rect x="{lx}" y="{ly}" width="10" height="10" rx="2" fill="{color}" />'
            f'<text x="{lx + 14}" y="{ly + 9}" fill="#888" font-size="9">{label}</text>'
        )
        lx += 48

    return (
        f'<svg width="{w}" height="{h}" xmlns="http://www.w3.org/2000/svg">'
        + "".join(rects)
        + "".join(legend)
        + "</svg>"
    )


def action_type_pie_svg(
    actions: list[tuple[str, int]],
    size: int = 150,
) -> str:
    """Pie chart of action type distribution."""
    type_colors = {
        "shell": "#3fb950",
        "http": "#58a6ff",
        "notify": "#d29922",
        "ioc": "#f85149",
        "enrich": "#a371f7",
        "collect": "#79c0ff",
    }

    total = sum(v for _, v in actions)
    if total == 0:
        return ""

    cx = cy = size / 2
    r = size / 2 - 8

    lines = [f'<svg width="{size}" height="{size}" xmlns="http://www.w3.org/2000/svg">']

    start_angle = -math.pi / 2
    for action, value in actions:
        if value == 0:
            continue
        pct = value / total
        end_angle = start_angle + 2 * math.pi * pct
        large_arc = 1 if pct > 0.5 else 0
        base = action.split(".")[0] if "." in action else action
        color = type_colors.get(base, "#888")

        x1 = cx + r * math.cos(start_angle)
        y1 = cy + r * math.sin(start_angle)
        x2 = cx + r * math.cos(end_angle)
        y2 = cy + r * math.sin(end_angle)

        lines.append(
            f'<path d="M {cx} {cy} L {x1:.2f} {y1:.2f} '
            f'A {r} {r} 0 {large_arc} 1 {x2:.2f} {y2:.2f} Z" '
            f'fill="{color}" opacity="0.85">'
            f"<title>{action}: {value} ({pct:.0%})</title></path>"
        )
        start_angle = end_angle

    lines.append("</svg>")
    return "\n".join(lines)
