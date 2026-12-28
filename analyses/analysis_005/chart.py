"""Horizontal SVG bars that rank countries by one yearly percentage."""

from base64 import b64encode
from functools import lru_cache
from html import escape
from pathlib import Path

_WIDTH = 720
_ROW = 28
_TOP = 10
_RANK_LEFT = 4
_NAME_LEFT = 40
_PLOT_LEFT = 298
_PLOT_RIGHT = 648
_BAR = 16
_LIGHT_BAR = "#1E3A8A"
_DARK_BAR = "#93C5FD"
_LIGHT_TEXT = "#31333F"
_DARK_TEXT = "#FAFAFA"
_LIGHT_ZERO = "#9CA3AF"
_DARK_ZERO = "#6B7280"


def _percent_text(value):
    return f"{value:.2f}%".replace(".", ",")


@lru_cache(maxsize=1)
def _flag_font_css():
    font_path = Path(__file__).resolve().parents[2] / "static" / "TwemojiCountryFlags.woff2"
    encoded = b64encode(font_path.read_bytes()).decode("ascii")
    return (
        "@font-face{font-family:'Twemoji Country Flags';"
        f"src:url('data:font/woff2;base64,{encoded}') format('woff2');"
        "unicode-range:U+1F1E6-1F1FF}"
    )


def _scale(values):
    low = min(0.0, min(values))
    high = max(0.0, max(values))
    if low == high:
        high = low + 1.0
    return low, high


def _x(value, low, high):
    return _PLOT_LEFT + (value - low) / (high - low) * (_PLOT_RIGHT - _PLOT_LEFT)


def ranking_svg(labels, values, theme=None) -> str:
    """One horizontal bar per country. The first row is the top of the ranking."""
    if len(labels) != len(values) or not labels:
        raise ValueError("labels and values must be the same non-empty length")
    numbers = [float(value) for value in values]
    low, high = _scale(numbers)
    zero = _x(0.0, low, high)
    height = _TOP + len(numbers) * _ROW + 8
    theme_class = (
        "theme-dark" if theme == "dark"
        else "theme-light" if theme == "light"
        else ""
    )
    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {_WIDTH} {height}" '
        f'width="{_WIDTH}" height="{height}" class="{theme_class}" role="img">',
        "<style>",
        _flag_font_css(),
        f".bar{{fill:{_LIGHT_BAR}}}",
        f".name,.rank,.pct{{fill:{_LIGHT_TEXT};font-family:'Twemoji Country Flags','Segoe UI',sans-serif}}",
        ".name,.rank{font-size:14px}",
        ".pct{font-size:13px;font-weight:700;font-family:Segoe UI,Source Sans Pro,sans-serif}",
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
    for index, (label, value) in enumerate(zip(labels, numbers)):
        y = _TOP + index * _ROW
        bar_y = y + (_ROW - _BAR) / 2
        end = _x(value, low, high)
        left = min(zero, end)
        width = abs(end - zero)
        text_y = y + 19
        parts.append(
            f'<text class="rank" x="{_RANK_LEFT}" y="{text_y:.1f}">'
            f"{index + 1}.</text>"
            f'<text class="name" x="{_NAME_LEFT}" y="{text_y:.1f}">'
            f"{escape(str(label))}</text>"
        )
        if width > 0:
            parts.append(
                f'<rect class="bar" x="{left:.1f}" y="{bar_y:.1f}" '
                f'width="{width:.1f}" height="{_BAR}" rx="2"/>'
            )
        shown = _percent_text(value)
        label_x = zero + 6 if value < 0 else end + 6
        parts.append(
            f'<text class="pct" x="{label_x:.1f}" y="{text_y:.1f}">'
            f"{escape(shown)}</text>"
        )
    parts.append("</svg>")
    return "".join(parts)


def ranking_chart_html(labels, values, theme=None) -> str:
    svg = ranking_svg(labels, values, theme=theme)
    encoded = b64encode(svg.encode("utf-8")).decode("ascii")
    alt = "; ".join(
        f"{label} {_percent_text(float(value))}"
        for label, value in zip(labels, values)
    )
    return (
        '<div style="width:100%;margin:0.35rem 0 0.2rem">'
        f'<img alt="{escape(alt, quote=True)}" '
        f'src="data:image/svg+xml;base64,{encoded}" '
        'style="width:100%;height:auto;display:block" />'
        "</div>"
    )


def render_ranking_chart(labels, values) -> None:
    """Draw the country ranking as an SVG image."""
    import streamlit as st

    theme = None
    try:
        theme = st.context.theme.type
    except Exception:
        theme = None
    st.html(ranking_chart_html(labels, values, theme=theme))
