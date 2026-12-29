"""Shared SVG helpers for analyses 010 and 013."""

from base64 import b64encode
from functools import lru_cache
from html import escape
from pathlib import Path
import re

WIDTH = 720
LIGHT_TEXT = "#31333F"
DARK_TEXT = "#FAFAFA"
LIGHT_MUTED = "#6B7280"
DARK_MUTED = "#9CA3AF"
LIGHT_GRID = "#E5E7EB"
DARK_GRID = "#3F3F46"
LIGHT_CARD = "#F8FAFC"
DARK_CARD = "#1F2937"
LIGHT_LINE = "#1E3A8A"
DARK_LINE = "#93C5FD"
LIGHT_FILL = "#BFDBFE"
DARK_FILL = "#1E3A8A"
LIGHT_POS = "#15803D"
DARK_POS = "#4ADE80"
LIGHT_NEG = "#BE123C"
DARK_NEG = "#FB7185"
LIGHT_MARK = "#B45309"
DARK_MARK = "#FBBF24"


def theme_class(theme) -> str:
    if theme == "dark":
        return "theme-dark"
    if theme == "light":
        return "theme-light"
    return ""


def current_theme():
    try:
        import streamlit as st

        return st.context.theme.type
    except Exception:
        return None


def percent_text(value) -> str:
    return f"{float(value):.2f}%".replace(".", ",")


@lru_cache(maxsize=1)
def flag_font_css() -> str:
    font_path = Path(__file__).resolve().parents[1] / "static" / "TwemojiCountryFlags.woff2"
    encoded = b64encode(font_path.read_bytes()).decode("ascii")
    return (
        "@font-face{font-family:'Twemoji Country Flags';"
        f"src:url('data:font/woff2;base64,{encoded}') format('woff2');"
        "unicode-range:U+1F1E6-1F1FF}"
    )


def svg_open(height, theme, alt, *, width=WIDTH, extra_style="") -> str:
    klass = theme_class(theme)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" '
        f'width="{width}" height="{height}" class="{klass}" role="img" '
        f'aria-label="{escape(alt, quote=True)}">'
        "<style>"
        f"{flag_font_css()}"
        "text{font-family:'Twemoji Country Flags','Segoe UI',sans-serif}"
        f".ink{{fill:{LIGHT_TEXT}}}"
        f".muted{{fill:{LIGHT_MUTED}}}"
        f".grid{{stroke:{LIGHT_GRID};stroke-width:1}}"
        f".card{{fill:{LIGHT_CARD}}}"
        f".line{{fill:none;stroke:{LIGHT_LINE};stroke-width:2.4;"
        "stroke-linejoin:round;stroke-linecap:round}"
        f".fill{{fill:{LIGHT_FILL}}}"
        f".pos{{fill:{LIGHT_POS}}}"
        f".neg{{fill:{LIGHT_NEG}}}"
        f".mark{{fill:{LIGHT_MARK}}}"
        f".dot{{fill:{LIGHT_LINE}}}"
        "@media (prefers-color-scheme:dark){"
        f".ink{{fill:{DARK_TEXT}}}"
        f".muted{{fill:{DARK_MUTED}}}"
        f".grid{{stroke:{DARK_GRID}}}"
        f".card{{fill:{DARK_CARD}}}"
        f".line{{stroke:{DARK_LINE}}}"
        f".fill{{fill:{DARK_FILL}}}"
        f".pos{{fill:{DARK_POS}}}"
        f".neg{{fill:{DARK_NEG}}}"
        f".mark{{fill:{DARK_MARK}}}"
        f".dot{{fill:{DARK_LINE}}}"
        "}"
        f"svg.theme-light .ink{{fill:{LIGHT_TEXT}}}"
        f"svg.theme-light .muted{{fill:{LIGHT_MUTED}}}"
        f"svg.theme-light .grid{{stroke:{LIGHT_GRID}}}"
        f"svg.theme-light .card{{fill:{LIGHT_CARD}}}"
        f"svg.theme-light .line{{stroke:{LIGHT_LINE}}}"
        f"svg.theme-light .fill{{fill:{LIGHT_FILL}}}"
        f"svg.theme-light .pos{{fill:{LIGHT_POS}}}"
        f"svg.theme-light .neg{{fill:{LIGHT_NEG}}}"
        f"svg.theme-light .mark{{fill:{LIGHT_MARK}}}"
        f"svg.theme-light .dot{{fill:{LIGHT_LINE}}}"
        f"svg.theme-dark .ink{{fill:{DARK_TEXT}}}"
        f"svg.theme-dark .muted{{fill:{DARK_MUTED}}}"
        f"svg.theme-dark .grid{{stroke:{DARK_GRID}}}"
        f"svg.theme-dark .card{{fill:{DARK_CARD}}}"
        f"svg.theme-dark .line{{stroke:{DARK_LINE}}}"
        f"svg.theme-dark .fill{{fill:{DARK_FILL}}}"
        f"svg.theme-dark .pos{{fill:{DARK_POS}}}"
        f"svg.theme-dark .neg{{fill:{DARK_NEG}}}"
        f"svg.theme-dark .mark{{fill:{DARK_MARK}}}"
        f"svg.theme-dark .dot{{fill:{DARK_LINE}}}"
        f"{extra_style}"
        "</style>"
    )


def svg_html(svg: str, alt: str, *, scroll=False) -> str:
    encoded = b64encode(svg.encode("utf-8")).decode("ascii")
    if scroll:
        match = re.search(r'\bwidth="([\d.]+)"', svg)
        pixel = match.group(1) if match else str(WIDTH)
        return (
            '<div style="width:100%;overflow-x:auto;margin:0.35rem 0 0.2rem">'
            f'<img alt="{escape(alt, quote=True)}" '
            f'src="data:image/svg+xml;base64,{encoded}" '
            f'style="width:{pixel}px;max-width:none;height:auto;display:block" />'
            "</div>"
        )
    return (
        '<div style="width:100%;margin:0.35rem 0 0.2rem">'
        f'<img alt="{escape(alt, quote=True)}" '
        f'src="data:image/svg+xml;base64,{encoded}" '
        'style="width:100%;height:auto;display:block" />'
        "</div>"
    )


def render_svg(svg: str, alt: str, *, scroll=False) -> None:
    import streamlit as st

    st.html(svg_html(svg, alt, scroll=scroll))


def clip_label(text, limit=28) -> str:
    value = str(text)
    if len(value) <= limit:
        return value
    return value[: limit - 1] + "…"


def wrap_label(text, limit=28) -> list[str]:
    value = " ".join(str(text).split())
    if not value:
        return [""]
    if limit < 2 or len(value) <= limit:
        return [value]
    lines = []
    current = ""
    for word in value.split(" "):
        while len(word) > limit:
            if current:
                lines.append(current)
                current = ""
            lines.append(word[:limit])
            word = word[limit:]
        candidate = word if not current else f"{current} {word}"
        if len(candidate) <= limit:
            current = candidate
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines or [""]


def ink_on(fill: str) -> str:
    value = fill.lstrip("#")
    red, green, blue = (int(value[index:index + 2], 16) for index in (0, 2, 4))
    luminance = (0.2126 * red + 0.7152 * green + 0.0722 * blue) / 255
    return "#111827" if luminance >= 0.55 else "#F9FAFB"


HEAT_MISSING_LIGHT = "#F8FAFC"
HEAT_MISSING_DARK = "#F8FAFC"
HEAT_MISSING_STROKE = "#94A3B8"
HEAT_OUTSIDE = "#000000"
HEAT_OUTSIDE_STROKE = "#FFFFFF"
HEAT_ZERO = "#9CA3AF"
HEAT_COUNTS = (8, 4, 2)
DEFAULT_HEAT_COLORS = {
    8: (
        "#0D9488",
        "#1D4ED8",
        "#3B82F6",
        "#BFDBFE",
        "#FDE68A",
        "#F97316",
        "#DC2626",
        "#C026D3",
    ),
    4: (
        "#1D4ED8",
        "#BFDBFE",
        "#F97316",
        "#DC2626",
    ),
    2: (
        "#3B82F6",
        "#DC2626",
    ),
}
DEFAULT_HEAT_INTERVALS = {
    8: (
        (None, -10.0),
        (-10.0, -5.0),
        (-5.0, -2.0),
        (-2.0, 0.0),
        (0.0, 2.0),
        (2.0, 5.0),
        (5.0, 10.0),
        (10.0, None),
    ),
    4: (
        (None, -5.0),
        (-5.0, 0.0),
        (0.0, 5.0),
        (5.0, None),
    ),
    2: (
        (None, 0.0),
        (0.0, None),
    ),
}
DEFAULT_HEAT_LABELS = {
    8: (
        "под −10%",
        "−10% до −5%",
        "−5% до −2%",
        "−2% до 0%",
        "0% до +2%",
        "+2% до +5%",
        "+5% до +10%",
        "над +10%",
    ),
    4: (
        "под −5%",
        "−5% до 0%",
        "0% до +5%",
        "над +5%",
    ),
    2: (
        "под 0%",
        "над 0%",
    ),
}
HEAT_COLORS = DEFAULT_HEAT_COLORS[8]
HEAT_BANDS = tuple(zip(DEFAULT_HEAT_LABELS[8], HEAT_COLORS))


def heat_missing_color(theme=None) -> str:
    return HEAT_MISSING_DARK if theme == "dark" else HEAT_MISSING_LIGHT


def normalize_heat_count(count) -> int:
    try:
        value = int(count)
    except (TypeError, ValueError):
        return 8
    return value if value in HEAT_COUNTS else 8


def default_heat_colors(count=8):
    return DEFAULT_HEAT_COLORS[normalize_heat_count(count)]


def default_heat_intervals(count=8):
    return DEFAULT_HEAT_INTERVALS[normalize_heat_count(count)]


def using_default_intervals(intervals, count=8) -> bool:
    if intervals is None:
        return True
    return tuple(intervals) == default_heat_intervals(count)


def interval_bound_text(number) -> str:
    value = float(number)
    text = f"{abs(value):.2f}".rstrip("0").rstrip(".").replace(".", ",")
    if value < 0:
        return f"−{text}%"
    if value > 0:
        return f"+{text}%"
    return "0%"


def interval_label(low, high) -> str:
    if low is None and high is not None:
        return f"под {interval_bound_text(high)}"
    if high is None and low is not None:
        return f"над {interval_bound_text(low)}"
    if low is None or high is None:
        return "без граница"
    if float(low) == float(high):
        return interval_bound_text(low)
    return f"{interval_bound_text(low)} до {interval_bound_text(high)}"


def heat_legend_pairs(
    intervals=None,
    colors=None,
    count=8,
    zero_label="0%",
    legend_labels=None,
):
    count = normalize_heat_count(count)
    chosen_intervals = default_heat_intervals(count) if intervals is None else tuple(intervals)
    chosen_colors = default_heat_colors(count) if colors is None else tuple(colors)
    if legend_labels is not None:
        labels = tuple(legend_labels)
    else:
        labels = (
            DEFAULT_HEAT_LABELS[count]
            if chosen_intervals == default_heat_intervals(count)
            else tuple(interval_label(low, high) for low, high in chosen_intervals)
        )
    half = count // 2
    pairs = list(zip(labels[:half], chosen_colors[:half]))
    pairs.append((zero_label, HEAT_ZERO))
    pairs.extend(zip(labels[half:], chosen_colors[half:]))
    return tuple(pairs)


def _closed_span(low, high):
    start = float("-inf") if low is None else float(low)
    end = float("inf") if high is None else float(high)
    if start > end:
        start, end = end, start
    return start, end


def heat_interval_overlaps(intervals):
    spans = [_closed_span(low, high) for low, high in intervals]
    found = []
    for left in range(len(spans)):
        for right in range(left + 1, len(spans)):
            shared_low = max(spans[left][0], spans[right][0])
            shared_high = min(spans[left][1], spans[right][1])
            if shared_low < shared_high:
                found.append((f"цвят {left + 1}", f"цвят {right + 1}"))
    return found


def _default_heat_color(number, count, colors):
    if count == 8:
        if number <= -10:
            return colors[0]
        if number <= -5:
            return colors[1]
        if number <= -2:
            return colors[2]
        if number < 0:
            return colors[3]
        if number < 2:
            return colors[4]
        if number < 5:
            return colors[5]
        if number < 10:
            return colors[6]
        return colors[7]
    if count == 4:
        if number <= -5:
            return colors[0]
        if number < 0:
            return colors[1]
        if number <= 5:
            return colors[2]
        return colors[3]
    if number < 0:
        return colors[0]
    return colors[1]


def heat_interval_color(value, intervals=None, colors=None, count=8) -> str | None:
    """Color a percentage. Zero stays gray. Default boundaries take the outer band.

    Custom intervals are inclusive. The first overlapping color in legend order wins.
    """
    number = float(value)
    if number == 0:
        return HEAT_ZERO
    count = normalize_heat_count(count)
    chosen_colors = default_heat_colors(count) if colors is None else tuple(colors)
    chosen_intervals = default_heat_intervals(count) if intervals is None else tuple(intervals)
    if using_default_intervals(chosen_intervals, count):
        return _default_heat_color(number, count, chosen_colors)
    for index, (low, high) in enumerate(chosen_intervals):
        start, end = _closed_span(low, high)
        if start <= number <= end:
            return chosen_colors[index]
    return None


def heat_bounds(values):
    numbers = sorted(float(value) for value in values)
    if not numbers:
        return 0.0, 1.0
    if len(numbers) < 8:
        return numbers[0], numbers[-1]
    low = numbers[int(0.05 * (len(numbers) - 1))]
    high = numbers[int(0.95 * (len(numbers) - 1))]
    if low == high:
        return numbers[0], numbers[-1]
    return low, high


def heat_color(value, low, high) -> str:
    """Blue for the low end, rose for the high end, gray near the middle."""
    if high == low:
        share = 0.5
    else:
        share = (float(value) - low) / (high - low)
    share = min(1.0, max(0.0, share))
    if share < 0.5:
        t = share / 0.5
        red = int(30 + (243 - 30) * t)
        green = int(58 + (244 - 58) * t)
        blue = int(138 + (246 - 138) * t)
    else:
        t = (share - 0.5) / 0.5
        red = int(243 + (190 - 243) * t)
        green = int(244 + (18 - 244) * t)
        blue = int(246 + (60 - 246) * t)
    return f"#{red:02X}{green:02X}{blue:02X}"
