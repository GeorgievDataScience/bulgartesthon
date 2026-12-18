"""Two-country line for one scenario across the years."""

from base64 import b64encode
from html import escape
import math
import re

from shared.data_loader import format_amount
from shared.mini_bar_chart import _format_value

_WIDTH = 720
_HEIGHT = 300
_LEFT = 72
_RIGHT = 108
_TOP = 16
_BOTTOM = 36
_COLOR = re.compile(r"^#[0-9A-Fa-f]{6}$")


def render_comparison_line(years, series, series_names, series_colors, title):
    """Draw one scenario for both countries. Later years sit higher when the sum grows."""
    import streamlit as st

    theme = None
    try:
        theme = st.context.theme.type
    except Exception:
        theme = None
    st.html(
        build_comparison_line_html(
            years,
            series,
            series_names,
            series_colors,
            title,
            theme=theme,
        )
    )


def build_comparison_line_html(years, series, series_names, series_colors, title, theme=None):
    """HTML for one scenario line chart. Both countries share the same scale."""
    if len(series) != 2 or len(series_names) != 2 or len(series_colors) != 2:
        raise ValueError("comparison line needs two series")
    year_numbers = [int(year) for year in years]
    if len(year_numbers) < 2:
        raise ValueError("comparison line needs at least two years")
    prepared = [_series_points(year_numbers, values) for values in series]
    if not any(prepared):
        return ""
    colors = _color_pairs(series_colors)
    low, high = _bounds(prepared)
    plot_left = _LEFT
    plot_right = _WIDTH - _RIGHT
    plot_top = _TOP
    plot_bottom = _HEIGHT - _BOTTOM
    year_min = min(year_numbers)
    year_max = max(year_numbers)
    placed = [
        [
            (
                _along(year, year_min, year_max, plot_left, plot_right),
                _along(value, low, high, plot_bottom, plot_top),
                value,
            )
            for year, value in points
        ]
        for points in prepared
    ]
    dark = theme == "dark"
    theme_class = "theme-dark" if dark else "theme-light" if theme == "light" else ""
    stroke = [pair[1] if dark else pair[0] for pair in colors]
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {_WIDTH} {_HEIGHT}" '
        f'role="img" aria-label="{escape(_alt(title, series_names, prepared), quote=True)}" '
        f'class="{theme_class}">',
        _style(stroke),
    ]
    for tick in _ticks(low, high):
        y = _along(tick, low, high, plot_bottom, plot_top)
        parts.append(
            f'<line class="grid" x1="{plot_left}" y1="{y:.1f}" '
            f'x2="{plot_right}" y2="{y:.1f}" />'
        )
        parts.append(
            f'<text class="tick" x="{plot_left - 8}" y="{y + 4:.1f}" text-anchor="end">'
            f"{escape(format_amount(int(round(tick))))}</text>"
        )
    for index, points in enumerate(placed):
        if len(points) >= 2:
            path = " ".join(f"{x:.1f},{y:.1f}" for x, y, _value in points)
            parts.append(f'<polyline class="line s{index}" points="{path}" />')
        for x, y, _value in points:
            parts.append(f'<circle class="dot s{index}" cx="{x:.1f}" cy="{y:.1f}" r="2.6" />')
    for index, (x, y) in enumerate(_end_labels(placed)):
        if x is None:
            continue
        shown = _format_value(placed[index][-1][2])
        parts.append(
            f'<text class="end s{index}" x="{x + 8:.1f}" y="{y + 4:.1f}">'
            f"{escape(shown)}</text>"
        )
    for year in _year_ticks(year_min, year_max):
        x = _along(year, year_min, year_max, plot_left, plot_right)
        parts.append(
            f'<text class="tick" x="{x:.1f}" y="{plot_bottom + 20:.1f}" text-anchor="middle">'
            f"{year}</text>"
        )
    parts.append("</svg>")
    svg = "".join(parts)
    encoded = b64encode(svg.encode("utf-8")).decode("ascii")
    alt = _alt(title, series_names, prepared)
    return (
        '<div style="width:100%;margin:0.35rem 0 1.1rem">'
        + _heading(title, series_names, colors, theme)
        + f'<img alt="{escape(alt, quote=True)}" '
        f'src="data:image/svg+xml;base64,{encoded}" '
        'style="width:100%;height:auto;display:block" />'
        "</div>"
    )


def _series_points(years, values):
    if values is None:
        return []
    points = []
    for year, value in zip(years, values):
        number = _number(value)
        if number is None:
            continue
        points.append((int(year), number))
    return points


def _bounds(series):
    present = [value for points in series for _year, value in points]
    low = min(present)
    high = max(present)
    span = high - low
    pad = span * 0.1 if span else max(abs(high) * 0.05, 1)
    return low - pad, high + pad


def _ticks(low, high):
    if high == low:
        return [low]
    return [low + (high - low) * step / 4 for step in range(5)]


def _year_ticks(year_min, year_max):
    anchors = [year_min, 5, 10, 15, 20, 25, year_max]
    ticks = []
    for year in anchors:
        if year_min <= year <= year_max and year not in ticks:
            ticks.append(year)
    return ticks


def _end_labels(placed):
    ends = []
    for points in placed:
        if not points:
            ends.append((None, None))
        else:
            x, y, _value = points[-1]
            ends.append((x, y))
    usable = [(index, y) for index, (x, y) in enumerate(ends) if x is not None]
    if len(usable) == 2 and abs(usable[0][1] - usable[1][1]) < 16:
        upper, lower = sorted(usable, key=lambda item: item[1])
        ends[upper[0]] = (ends[upper[0]][0], upper[1] - 9)
        ends[lower[0]] = (ends[lower[0]][0], lower[1] + 9)
    return ends


def _along(value, start, end, start_px, end_px):
    if end == start:
        return (start_px + end_px) / 2
    return start_px + (value - start) / (end - start) * (end_px - start_px)


def _heading(title, names, colors, theme):
    dark = theme == "dark"
    items = []
    for name, pair in zip(names, colors):
        color = pair[1] if dark else pair[0]
        items.append(
            '<span style="display:inline-flex;align-items:center;gap:0.4rem">'
            f'<span style="width:0.85rem;height:0.22rem;border-radius:999px;'
            f'background:{color};display:inline-block;flex:none"></span>'
            f"<span>{escape(str(name))}</span></span>"
        )
    legend = (
        '<div style="display:flex;gap:1rem;flex-wrap:wrap;justify-content:flex-end;'
        "align-items:center;font-size:0.95rem;"
        "font-family:'Twemoji Country Flags','Segoe UI Emoji',sans-serif\">"
        + "".join(items)
        + "</div>"
    )
    return (
        '<div style="display:flex;justify-content:space-between;align-items:flex-start;'
        'gap:1rem;flex-wrap:wrap;margin:0 0 0.2rem">'
        f'<div style="font-weight:700;font-size:1.35rem;margin:0">{escape(str(title))}</div>'
        f"{legend}</div>"
    )


def _style(stroke):
    return (
        "<style>"
        "text{font-family:Segoe UI,Source Sans Pro,sans-serif;fill:#31333F}"
        ".tick{font-size:13px}"
        ".end{font-size:14px;font-weight:700}"
        ".grid{stroke:#E5E7EB;stroke-width:1}"
        ".line{fill:none;stroke-width:2.6;stroke-linejoin:round;stroke-linecap:round}"
        f".s0{{stroke:{stroke[0]};fill:{stroke[0]}}}"
        f".line.s0{{fill:none;stroke:{stroke[0]}}}"
        f".s1{{stroke:{stroke[1]};fill:{stroke[1]}}}"
        f".line.s1{{fill:none;stroke:{stroke[1]}}}"
        "svg.theme-dark text{fill:#FAFAFA}"
        "svg.theme-dark .grid{stroke:#3F3F46}"
        "</style>"
    )


def _color_pairs(colors):
    paired = []
    for item in colors:
        if isinstance(item, str):
            light = dark = item
        else:
            light, dark = item
        if not (_COLOR.match(light) and _COLOR.match(dark)):
            raise ValueError("series_colors must be hex colors")
        paired.append((light, dark))
    return paired


def _alt(title, names, series):
    parts = [str(title)]
    for name, points in zip(names, series):
        if not points:
            parts.append(f"{name} няма")
            continue
        start_year, start_value = points[0]
        end_year, end_value = points[-1]
        parts.append(
            f"{name} {start_year} {_format_value(start_value)} "
            f"{end_year} {_format_value(end_value)}"
        )
    return ", ".join(parts)


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number):
        return None
    return number
