"""Horizontal SVG bars that rank divisions by one yearly percentage."""

from base64 import b64encode
from html import escape

_WIDTH = 720
_ROW = 36
_TOP = 10
_RANK_LEFT = 4
_NAME_LEFT = 52
_NAME_WIDTH = 284
_PLOT_LEFT = 348
_PLOT_RIGHT = 648
_BAR = 16
_LIGHT_BAR = "#1E3A8A"
_DARK_BAR = "#93C5FD"
_LIGHT_TEXT = "#31333F"
_DARK_TEXT = "#FAFAFA"
_LIGHT_ZERO = "#9CA3AF"
_DARK_ZERO = "#6B7280"
_FONT = 13
_FONT_STACK = "Segoe UI Emoji,Segoe UI,Source Sans Pro,sans-serif"


def _percent_text(value):
    return f"{value:.2f}%".replace(".", ",")


def _scale(values):
    low = min(0.0, min(values))
    high = max(0.0, max(values))
    if low == high:
        high = low + 1.0
    return low, high


def _x(value, low, high):
    return _PLOT_LEFT + (value - low) / (high - low) * (_PLOT_RIGHT - _PLOT_LEFT)


def _text_width(text, size=_FONT):
    width = 0.0
    for char in str(text):
        if ord(char) > 0x1F000:
            width += size * 1.15
        elif ord(char) > 127:
            width += size * 0.62
        else:
            width += size * 0.52
    return width


def _wrap(text, width, size=_FONT):
    words = str(text).split()
    if not words:
        return [""]
    lines = []
    current = words[0]
    for word in words[1:]:
        trial = f"{current} {word}"
        if _text_width(trial, size) <= width:
            current = trial
        else:
            lines.append(current)
            current = word
    lines.append(current)
    return lines


def division_svg(labels, values, codes, theme=None) -> str:
    """One horizontal bar per division. The first row is the top of the ranking."""
    if (
        len(labels) != len(values)
        or len(labels) != len(codes)
        or not labels
    ):
        raise ValueError("labels, values and codes must be the same non-empty length")
    numbers = [float(value) for value in values]
    wrapped = [_wrap(label, _NAME_WIDTH) for label in labels]
    row_heights = [
        max(_ROW, 10 + len(lines) * 14)
        for lines in wrapped
    ]
    low, high = _scale(numbers)
    zero = _x(0.0, low, high)
    height = _TOP + sum(row_heights) + 8
    theme_class = (
        "theme-dark" if theme == "dark"
        else "theme-light" if theme == "light"
        else ""
    )
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {_WIDTH} {height}" '
        f'width="{_WIDTH}" height="{height}" class="{theme_class}" role="img">',
        "<style>",
        f".bar{{fill:{_LIGHT_BAR}}}",
        f".name,.rank,.pct{{fill:{_LIGHT_TEXT};font-family:{_FONT_STACK}}}",
        ".name,.rank{font-size:13px}",
        ".rank{font-weight:700}",
        ".pct{font-size:13px;font-weight:700}",
        f".zero{{stroke:{_LIGHT_ZERO};stroke-width:1}}",
        "@media (prefers-color-scheme:dark){"
        f".bar{{fill:{_DARK_BAR}}}"
        f".name,.rank,.pct{{fill:{_DARK_TEXT}}}"
        f".zero{{stroke:{_DARK_ZERO}}}"
        "}",
        f"svg.theme-light .bar{{fill:{_LIGHT_BAR}}}",
        f"svg.theme-light .name,svg.theme-light .rank,svg.theme-light .pct{{fill:{_LIGHT_TEXT}}}",
        f"svg.theme-light .zero{{stroke:{_LIGHT_ZERO}}}",
        f"svg.theme-dark .bar{{fill:{_DARK_BAR}}}",
        f"svg.theme-dark .name,svg.theme-dark .rank,svg.theme-dark .pct{{fill:{_DARK_TEXT}}}",
        f"svg.theme-dark .zero{{stroke:{_DARK_ZERO}}}",
        "</style>",
        f'<line class="zero" x1="{zero:.1f}" y1="{_TOP}" '
        f'x2="{zero:.1f}" y2="{height - 6}"/>',
    ]
    y = _TOP
    for code, value, lines, row_height in zip(codes, numbers, wrapped, row_heights):
        bar_y = y + (row_height - _BAR) / 2
        end = _x(value, low, high)
        left = min(zero, end)
        width = abs(end - zero)
        text_y = y + (16 if len(lines) == 1 else 14)
        rank_y = y + row_height / 2 + 5
        parts.append(
            f'<text class="rank" x="{_RANK_LEFT}" y="{rank_y:.1f}">'
            f"{escape(str(code))}</text>"
        )
        for line_index, line in enumerate(lines):
            parts.append(
                f'<text class="name" x="{_NAME_LEFT}" y="{text_y + line_index * 14:.1f}">'
                f"{escape(line)}</text>"
            )
        if width > 0:
            parts.append(
                f'<rect class="bar" x="{left:.1f}" y="{bar_y:.1f}" '
                f'width="{width:.1f}" height="{_BAR}" rx="2"/>'
            )
        shown = _percent_text(value)
        label_x = zero + 6 if value < 0 else end + 6
        parts.append(
            f'<text class="pct" x="{label_x:.1f}" y="{rank_y:.1f}">'
            f"{escape(shown)}</text>"
        )
        y += row_height
    parts.append("</svg>")
    return "".join(parts)


def division_chart_html(labels, values, codes, theme=None) -> str:
    svg = division_svg(labels, values, codes, theme=theme)
    encoded = b64encode(svg.encode("utf-8")).decode("ascii")
    alt = "; ".join(
        f"{code} {label} {_percent_text(float(value))}"
        for code, label, value in zip(codes, labels, values)
    )
    return (
        '<div style="width:100%;margin:0.35rem 0 0.2rem">'
        f'<img alt="{escape(alt, quote=True)}" '
        f'src="data:image/svg+xml;base64,{encoded}" '
        'style="width:100%;height:auto;display:block" />'
        "</div>"
    )


def render_division_chart(labels, values, codes) -> None:
    """Draw the division ranking as an SVG image."""
    import streamlit as st

    theme = None
    try:
        theme = st.context.theme.type
    except Exception:
        theme = None
    st.html(division_chart_html(labels, values, codes, theme=theme))
