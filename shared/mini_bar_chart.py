"""Reusable minimal SVG bar chart, drawn from values the caller already has."""

from base64 import b64encode
from functools import lru_cache
from html import escape
from pathlib import Path
import math
import re

_SCALES = {"auto", "linear", "log", "hybrid"}
_COLOR = re.compile(r"^#(?:[0-9A-Fa-f]{3}|[0-9A-Fa-f]{6}|[0-9A-Fa-f]{8})$")
_LIGHT_BAR = "#15803d"
_DARK_BAR = "#4ade80"
_LIGHT_GREENS = ("#86efac", "#4ade80", "#22c55e", "#16a34a", "#15803d", "#166534")
_DARK_GREENS = ("#dcfce7", "#86efac", "#4ade80", "#22c55e", "#16a34a", "#15803d")
_LIGHT_BLUES = ("#bfdbfe", "#93c5fd", "#60a5fa", "#3b82f6", "#2563eb", "#1d4ed8")
_DARK_BLUES = ("#dbeafe", "#bfdbfe", "#93c5fd", "#60a5fa", "#3b82f6", "#2563eb")
_LIGHT_BLUE = "#2563eb"
_DARK_BLUE = "#60a5fa"
_LIGHT_TEXT = "#31333F"
_DARK_TEXT = "#FAFAFA"
_LIGHT_ZERO = "#E5E7EB"
_DARK_ZERO = "#3F3F46"


def hybrid_scale(value, threshold):
    """Continuous hybrid scale for a non-negative magnitude."""
    if value <= threshold:
        return value
    return threshold * (1 + math.log(value / threshold))


def chart_fractions(values, scale="auto", hybrid_threshold=100, auto_ratio=100):
    """Signed bar shares of the plot area, plus the scale actually used.

    A share of 1 fills the whole plot. Mixed signs split that area, so the
    positive and negative extremes add up to 1. Missing values stay None.
    """
    numbers = [_number(value) for value in values]
    mode = _resolve_scale(numbers, scale, auto_ratio)
    transformed = [
        None if number is None else _transform(number, mode, hybrid_threshold)
        for number in numbers
    ]
    positive = max((item for item in transformed if item is not None and item > 0), default=0.0)
    negative = max((-item for item in transformed if item is not None and item < 0), default=0.0)
    span = positive + negative
    fractions = []
    for item in transformed:
        if item is None:
            fractions.append(None)
        elif span == 0:
            fractions.append(0.0)
        else:
            fractions.append(item / span)
    return fractions, mode


def render_mini_bar_chart(
    values,
    labels,
    title=None,
    scale="auto",
    color=None,
    height=180,
    hybrid_threshold=100,
    auto_ratio=100,
    value_size=15,
    title_size=None,
    colors=None,
):
    """Draw one row of vertical bars through ``st.html``.

    Negative values hang below a zero line; the number above each bar is the
    original value. Zero has no height. Invalid values leave an empty slot
    labeled „—“. ``auto`` uses a linear scale, or the hybrid scale when the
    largest positive value is at least ``auto_ratio`` times the smallest.
    """
    import streamlit as st

    theme = None
    try:
        theme = st.context.theme.type
    except Exception:
        theme = None
    st.html(
        build_mini_bar_chart_html(
            values,
            labels,
            title=title,
            scale=scale,
            color=color,
            height=height,
            hybrid_threshold=hybrid_threshold,
            auto_ratio=auto_ratio,
            theme=theme,
            value_size=value_size,
            title_size=title_size,
            colors=colors,
        )
    )


def build_mini_bar_chart_html(
    values,
    labels,
    title=None,
    scale="auto",
    color=None,
    height=180,
    hybrid_threshold=100,
    auto_ratio=100,
    theme=None,
    value_size=15,
    title_size=None,
    colors=None,
):
    if len(values) != len(labels):
        raise ValueError("values and labels must have the same length")
    if not values:
        raise ValueError("values must not be empty")
    if scale not in _SCALES:
        raise ValueError(f"scale must be one of {', '.join(sorted(_SCALES))}")
    if hybrid_threshold <= 0 or auto_ratio <= 0:
        raise ValueError("hybrid_threshold and auto_ratio must be positive")
    if height < 80:
        raise ValueError("height must be at least 80")
    if value_size < 8:
        raise ValueError("value_size must be at least 8")

    numbers = [_number(value) for value in values]
    fractions, mode = chart_fractions(
        numbers,
        scale=scale,
        hybrid_threshold=hybrid_threshold,
        auto_ratio=auto_ratio,
    )
    bar_color = color if isinstance(color, str) and _COLOR.match(color) else None
    paired = _paired_colors(colors, len(numbers))
    svg = _svg(numbers, labels, fractions, height, theme, bar_color, value_size, paired)
    encoded = b64encode(svg.encode("utf-8")).decode("ascii")
    alt = _alt_text(numbers, labels)
    parts = ['<div style="width:100%;margin:0.45rem 0 0.1rem">']
    if title:
        title_style = "text-align:center;font-weight:700;margin:0 0 0.35rem"
        if title_size:
            title_style += f";font-size:{title_size}"
        parts.append(
            f'<div style="{title_style}">'
            f"{escape(str(title))}</div>"
        )
    parts.append(
        f'<img alt="{escape(alt, quote=True)}" '
        f'src="data:image/svg+xml;base64,{encoded}" '
        'style="width:100%;height:auto;display:block" />'
    )
    if mode == "log":
        parts.append(_scale_note("Логаритмична скала"))
    parts.append("</div>")
    return "".join(parts)


def render_grouped_mini_bar_chart(
    series,
    labels,
    series_names,
    series_colors,
    title=None,
    scale="auto",
    height=230,
    hybrid_threshold=100,
    auto_ratio=100,
    value_size=16,
    title_size=None,
    joined=False,
    focus_spread=False,
    format_value=None,
    show_flags=False,
    sublabels=None,
    show_legend=True,
):
    """Draw grouped bars: one pair side by side for every label.

    ``series`` is one value list per category. Every list has the same length
    as ``labels``. The first series is the left bar of each pair. ``joined``
    draws each pair touching, with a gap before the next label. ``focus_spread``
    starts the scale near the lowest amount so small differences become visible.
    ``format_value`` replaces the money label when the bars are not amounts.
    ``show_flags`` draws each series flag between its bar and the group label.
    ``sublabels`` is one short name under each group label.
    ``show_legend`` draws the color key above the bars.
    """
    import streamlit as st

    theme = None
    try:
        theme = st.context.theme.type
    except Exception:
        theme = None
    st.html(
        build_grouped_mini_bar_chart_html(
            series,
            labels,
            series_names,
            series_colors,
            title=title,
            scale=scale,
            height=height,
            hybrid_threshold=hybrid_threshold,
            auto_ratio=auto_ratio,
            theme=theme,
            value_size=value_size,
            title_size=title_size,
            joined=joined,
            focus_spread=focus_spread,
            format_value=format_value,
            show_flags=show_flags,
            sublabels=sublabels,
            show_legend=show_legend,
        )
    )


def build_grouped_mini_bar_chart_html(
    series,
    labels,
    series_names,
    series_colors,
    title=None,
    scale="auto",
    height=230,
    hybrid_threshold=100,
    auto_ratio=100,
    theme=None,
    value_size=16,
    title_size=None,
    joined=False,
    focus_spread=False,
    format_value=None,
    show_flags=False,
    sublabels=None,
    show_legend=True,
):
    """Grouped bar chart HTML. Values share one scale across both series."""
    groups = _grouped_inputs(series, labels, series_names, series_colors)
    if scale not in _SCALES:
        raise ValueError(f"scale must be one of {', '.join(sorted(_SCALES))}")
    if hybrid_threshold <= 0 or auto_ratio <= 0:
        raise ValueError("hybrid_threshold and auto_ratio must be positive")
    if height < 80:
        raise ValueError("height must be at least 80")
    if value_size < 8:
        raise ValueError("value_size must be at least 8")

    numbers = [
        groups["numbers"][series_index][group]
        for group in range(len(labels))
        for series_index in range(len(series))
    ]
    if focus_spread:
        fractions, floor = _spread_fractions(numbers)
        mode = "spread"
    else:
        fractions, mode = chart_fractions(
            numbers,
            scale=scale,
            hybrid_threshold=hybrid_threshold,
            auto_ratio=auto_ratio,
        )
        floor = None
    paired = _series_color_pairs(series_colors)
    flat_colors = [paired[series_index] for _group in labels for series_index in range(len(series))]
    show_value = format_value or _format_value
    svg = _grouped_svg(
        numbers,
        labels,
        fractions,
        len(series),
        height,
        theme,
        value_size,
        flat_colors,
        joined=joined,
        broken_axis=floor not in (None, 0) and floor != 0.0,
        format_value=show_value,
        flags=_series_flags(series_names) if show_flags else None,
        sublabels=_sublabels(sublabels, len(labels)),
    )
    encoded = b64encode(svg.encode("utf-8")).decode("ascii")
    alt = _grouped_alt(numbers, labels, series_names, len(series), show_value)
    parts = ['<div style="width:100%;margin:0.45rem 0 0.1rem">']
    parts.append(
        _grouped_heading(
            title, series_names, paired, theme, title_size, show_legend,
        )
    )
    parts.append(
        f'<img alt="{escape(alt, quote=True)}" '
        f'src="data:image/svg+xml;base64,{encoded}" '
        'style="width:100%;height:auto;display:block" />'
    )
    if mode == "log":
        parts.append(_scale_note("Логаритмична скала"))
    parts.append("</div>")
    return "".join(parts)


def _spread_fractions(numbers, pad_ratio=0.18):
    """Bar shares of the gap between the lowest and highest amount.

    The shortest bar keeps a small visible piece. The rest of the height is
    the difference, so a few units no longer disappear against a zero baseline.
    """
    present = [number for number in numbers if number is not None]
    if not present:
        return [None] * len(numbers), None
    low = min(present)
    high = max(present)
    if high == low:
        return [None if number is None else 1.0 for number in numbers], low
    floor = low - (high - low) * pad_ratio
    span = high - floor
    return [
        None if number is None else (number - floor) / span
        for number in numbers
    ], floor


def _grouped_inputs(series, labels, series_names, series_colors):
    if not series:
        raise ValueError("series must not be empty")
    if not labels:
        raise ValueError("labels must not be empty")
    if len(series_names) != len(series) or len(series_colors) != len(series):
        raise ValueError("series_names and series_colors must match series")
    numbers = []
    for values in series:
        if len(values) != len(labels):
            raise ValueError("each series must have one value per label")
        numbers.append([_number(value) for value in values])
    return {"numbers": numbers}


def _series_color_pairs(colors):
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


def _grouped_heading(title, names, colors, theme, title_size, show_legend=True):
    legend = ""
    if show_legend:
        dark = theme == "dark"
        items = []
        for name, (light, deep) in zip(names, colors):
            color = deep if dark else light
            items.append(
                '<span style="display:inline-flex;align-items:center;gap:0.4rem">'
                f'<span style="width:0.72rem;height:0.72rem;border-radius:50%;'
                f"background:{color};display:inline-block;flex:none\"></span>"
                f"<span>{escape(str(name))}</span>"
                "</span>"
            )
        legend = (
            '<div style="display:flex;gap:1rem;flex-wrap:wrap;justify-content:flex-end;'
            "align-items:center;font-size:0.95rem;"
            "font-family:'Twemoji Country Flags','Segoe UI Emoji',sans-serif\">"
            + "".join(items)
            + "</div>"
        )
    if not title:
        return legend
    title_style = "font-weight:700;margin:0"
    if title_size:
        title_style += f";font-size:{title_size}"
    return (
        '<div style="display:flex;justify-content:space-between;align-items:flex-start;'
        'gap:1rem;flex-wrap:wrap;margin:0 0 0.35rem">'
        f'<div style="{title_style}">{escape(str(title))}</div>'
        f"{legend}</div>"
    )


def _grouped_svg(
    numbers,
    labels,
    fractions,
    series_count,
    height,
    theme,
    value_size,
    colors,
    joined=False,
    broken_axis=False,
    format_value=None,
    flags=None,
    sublabels=None,
):
    group_count = len(labels)
    show_value = format_value or _format_value
    slot = _group_slot(
        labels, numbers, series_count, value_size, joined=joined, format_value=show_value,
    )
    view_w = group_count * slot
    view_h = float(height)
    label_size = max(18, int(round(float(value_size) * 0.85))) if joined else 13
    bar_top = max(40.0, float(value_size) + 26) if joined else max(32.0, float(value_size) + 20)
    sub_size = max(13, int(round(label_size * 0.72)))
    if sublabels:
        sub_y = view_h - 6.0
        label_y = sub_y - sub_size - 6
    else:
        sub_y = 0.0
        label_y = view_h - 8.0
    if flags:
        flag_size = max(40, int(round(float(value_size) * 1.75)))
        flag_y = label_y - label_size - 8
        bar_bottom = flag_y - flag_size - 8
    else:
        flag_size = 0
        flag_y = 0.0
        bar_bottom = view_h - (label_size + 20 if joined else 36.0)
    value_gap = max(20.0, float(value_size) * 0.7) if joined else 16.0
    area = bar_bottom - bar_top
    positive = max((item for item in fractions if item is not None and item > 0), default=0.0)
    negative = max((-item for item in fractions if item is not None and item < 0), default=0.0)
    span = positive + negative
    baseline = bar_bottom if span == 0 else bar_top + (positive / span) * area
    group_pad = slot * (0.06 if joined else 0.10)
    inner = slot - 2 * group_pad
    pair_gap = 0.0 if joined else max(4.0, inner * 0.08)
    bar_w = (inner - pair_gap * (series_count - 1)) / series_count
    center_gap = bar_w + pair_gap
    theme_class = "theme-dark" if theme == "dark" else "theme-light" if theme == "light" else ""
    chunks = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {view_w:.0f} {view_h:.0f}" '
        f'width="{view_w:.0f}" height="{view_h:.0f}" '
        f'preserveAspectRatio="xMidYMid meet" class="{theme_class}">',
        _style(None, len(numbers), colors, flag_font=bool(flags)),
    ]
    if negative > 0:
        chunks.append(
            f'<line class="zero" x1="0" y1="{baseline:.2f}" '
            f'x2="{view_w:.0f}" y2="{baseline:.2f}" />'
        )
    elif broken_axis:
        chunks.append(_axis_break(view_w, bar_bottom))
    drawn = []
    for group in range(group_count):
        group_bars = []
        for series_index in range(series_count):
            index = group * series_count + series_index
            number = numbers[index]
            fraction = fractions[index]
            x = slot * group + group_pad + series_index * center_gap
            if joined and series_index:
                x -= 0.8
            center = x + bar_w / 2
            shown = "—" if number is None else show_value(number)
            pixel = 0.0 if fraction in (None, 0.0) else abs(fraction) * area
            if pixel > 0 and fraction > 0:
                text_y = baseline - pixel - value_gap
                top = baseline - pixel
            else:
                text_y = baseline - value_gap
                top = baseline
            number_size = _value_size(shown, center_gap, value_size)
            text_w = sum(2 if char == "💵" else 1 for char in shown) * number_size * 0.58
            group_bars.append({
                "index": index,
                "x": x,
                "center": center,
                "shown": shown,
                "pixel": pixel,
                "fraction": fraction,
                "text_y": text_y,
                "top": top,
                "number_size": number_size,
                "text_w": text_w,
                "flag": flags[series_index] if flags else "",
            })
        for bar in group_bars:
            for other in group_bars:
                if other is bar or other["pixel"] <= 0 or (bar["fraction"] or 0) < 0:
                    continue
                if abs(bar["center"] - other["center"]) < bar["text_w"] / 2 + bar_w / 2:
                    ceiling = other["top"] - value_gap
                    if bar["text_y"] > ceiling:
                        bar["text_y"] = ceiling
            bar["text_y"] = max(bar["text_y"], float(value_size) + 2)
        drawn.extend(group_bars)
        chunks.append(
            f'<text class="lbl" x="{slot * group + slot / 2:.2f}" y="{label_y:.2f}" '
            f'text-anchor="middle" font-size="{label_size}">{escape(_shorten(labels[group]))}</text>'
        )
        if sublabels and sublabels[group]:
            chunks.append(
                f'<text class="sub" x="{slot * group + slot / 2:.2f}" y="{sub_y:.2f}" '
                f'text-anchor="middle" font-size="{sub_size}">'
                f"{escape(sublabels[group])}</text>"
            )
    for bar in drawn:
        if bar["pixel"] > 0:
            top_end = bar["fraction"] > 0
            path_y = baseline - bar["pixel"] if top_end else baseline
            if joined and top_end:
                path = _joined_top(
                    bar["x"],
                    path_y,
                    bar_w,
                    bar["pixel"],
                    6,
                    left=bar["index"] % series_count == 0,
                    right=bar["index"] % series_count == series_count - 1,
                )
            else:
                path = _rounded_end(bar["x"], path_y, bar_w, bar["pixel"], 6, top=top_end)
            if path:
                chunks.append(f'<path class="bar s{bar["index"]}" d="{path}" />')
        chunks.append(
            f'<text class="num" x="{bar["center"]:.2f}" y="{bar["text_y"]:.2f}" '
            f'text-anchor="middle" font-size="{bar["number_size"]}">'
            f"{_money_label(bar['shown'], bar['number_size'])}</text>"
        )
        if bar["flag"]:
            chunks.append(
                f'<text class="flag" x="{bar["center"]:.2f}" y="{flag_y:.2f}" '
                f'text-anchor="middle" font-size="{flag_size}">'
                f"{escape(bar['flag'])}</text>"
            )
    chunks.append("</svg>")
    return "".join(chunks)


def _axis_break(view_w, y):
    """A zigzag so the baseline is visibly not zero."""
    mid = view_w / 2
    return (
        f'<polyline class="zero" fill="none" points="'
        f'0,{y:.2f} {mid - 16:.2f},{y:.2f} '
        f'{mid - 10:.2f},{y - 5:.2f} {mid - 4:.2f},{y + 5:.2f} '
        f'{mid + 2:.2f},{y - 5:.2f} {mid + 8:.2f},{y:.2f} '
        f'{view_w:.0f},{y:.2f}" />'
    )


def _joined_top(x, y, width, height, radius, left, right):
    """Top-rounded bar. A joined pair keeps the shared edge square."""
    if height <= 0 or width <= 0:
        return ""
    radius = min(radius, width / 2, height) if left or right else 0
    bottom = y + height
    edge = x + width
    parts = [f"M {x:.2f} {bottom:.2f}"]
    if left and radius:
        parts.append(f"L {x:.2f} {y + radius:.2f}")
        parts.append(
            f"A {radius:.2f} {radius:.2f} 0 0 1 {x + radius:.2f} {y:.2f}"
        )
    else:
        parts.append(f"L {x:.2f} {y:.2f}")
    if right and radius:
        parts.append(f"L {edge - radius:.2f} {y:.2f}")
        parts.append(
            f"A {radius:.2f} {radius:.2f} 0 0 1 {edge:.2f} {y + radius:.2f}"
        )
    else:
        parts.append(f"L {edge:.2f} {y:.2f}")
    parts.append(f"L {edge:.2f} {bottom:.2f} Z")
    return " ".join(parts)


def _group_slot(labels, numbers, series_count, value_size, joined=False, format_value=None):
    """Width of one group, wide enough for the shared label and both amounts."""
    show_value = format_value or _format_value
    widest = 1
    for number in numbers:
        shown = "—" if number is None else show_value(number)
        width = sum(2 if char == "💵" else 1 for char in shown)
        widest = max(widest, width)
    text_w = widest * float(value_size) * 0.62
    # Joined pairs keep just enough room for the two amounts, so the bars
    # and the figures stay large once the chart is fitted to the page.
    multiplier = 1.02 if joined else 1.35
    extra = 8.0 if joined else 36.0
    return max(_label_slot(labels), series_count * text_w * multiplier + extra, 120.0)


def _grouped_alt(numbers, labels, series_names, series_count, format_value=None):
    show_value = format_value or _format_value
    parts = []
    for group, label in enumerate(labels):
        for series_index, name in enumerate(series_names):
            number = numbers[group * series_count + series_index]
            shown = "няма" if number is None else show_value(number)
            parts.append(f"{_shorten(label)} {_shorten(name, 40)} {shown}")
    return ", ".join(parts)


def _scale_note(text):
    return (
        '<div style="text-align:center;font-size:0.75rem;line-height:1.2;'
        'opacity:0.6;margin:0.05rem 0 0">'
        f"{escape(text)}</div>"
    )


def _svg(numbers, labels, fractions, height, theme, bar_color, value_size=15, colors=None):
    count = len(numbers)
    view_w = count * _label_slot(labels)
    view_h = float(height)
    bar_top = max(32.0, float(value_size) + 20)
    bar_bottom = view_h - 36.0
    label_y = view_h - 10.0
    value_gap = 16.0
    area = bar_bottom - bar_top
    positive = max((item for item in fractions if item is not None and item > 0), default=0.0)
    negative = max((-item for item in fractions if item is not None and item < 0), default=0.0)
    span = positive + negative
    baseline = bar_bottom if span == 0 else bar_top + (positive / span) * area
    slot = view_w / count
    bar_w = slot * 0.42
    theme_class = "theme-dark" if theme == "dark" else "theme-light" if theme == "light" else ""
    chunks = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {view_w:.0f} {view_h:.0f}" '
        f'width="{view_w:.0f}" height="{view_h:.0f}" '
        f'preserveAspectRatio="xMidYMid meet" class="{theme_class}">',
        _style(bar_color, count, colors),
    ]
    if negative > 0:
        chunks.append(
            f'<line class="zero" x1="0" y1="{baseline:.2f}" '
            f'x2="{view_w:.0f}" y2="{baseline:.2f}" />'
        )
    for index, (number, label, fraction) in enumerate(zip(numbers, labels, fractions)):
        center = slot * index + slot / 2
        x = center - bar_w / 2
        shown = "—" if number is None else _format_value(number)
        pixel = 0.0 if fraction in (None, 0.0) else abs(fraction) * area
        if pixel > 0:
            if fraction > 0:
                path = _rounded_end(x, baseline - pixel, bar_w, pixel, 6, top=True)
                text_y = baseline - pixel - value_gap
            else:
                path = _rounded_end(x, baseline, bar_w, pixel, 6, top=False)
                text_y = baseline - value_gap
            if path:
                chunks.append(f'<path class="bar s{index}" d="{path}" />')
        else:
            text_y = baseline - value_gap
        number_size = _value_size(shown, slot, value_size)
        chunks.append(
            f'<text class="num" x="{center:.2f}" y="{text_y:.2f}" text-anchor="middle" '
            f'font-size="{number_size}">{_money_label(shown, number_size)}</text>'
        )
        chunks.append(
            f'<text class="lbl" x="{center:.2f}" y="{label_y:.2f}" text-anchor="middle" '
            f'font-size="13">{escape(_shorten(label))}</text>'
        )
    chunks.append("</svg>")
    return "".join(chunks)


def green_shades(count, dark=False):
    """Green fills from a light first bar to a dark last bar."""
    if dark:
        return _shades(_DARK_GREENS, count, _DARK_BAR)
    return _shades(_LIGHT_GREENS, count, _LIGHT_BAR)


def blue_shades(count, dark=False):
    """Blue fills from a light first bar to a dark last bar."""
    if dark:
        return _shades(_DARK_BLUES, count, _DARK_BLUE)
    return _shades(_LIGHT_BLUES, count, _LIGHT_BLUE)


def _shades(ramp, count, single):
    if count <= 1:
        return [single]
    shades = []
    for index in range(count):
        position = index * (len(ramp) - 1) / (count - 1)
        left = math.floor(position)
        right = min(left + 1, len(ramp) - 1)
        shades.append(_mix(ramp[left], ramp[right], position - left))
    return shades


def _mix(left, right, blend):
    start = _hex_rgb(left)
    end = _hex_rgb(right)
    parts = [
        round(start[channel] + (end[channel] - start[channel]) * blend)
        for channel in range(3)
    ]
    return "#" + "".join(f"{part:02x}" for part in parts)


def _hex_rgb(color):
    value = color.lstrip("#")
    return tuple(int(value[index:index + 2], 16) for index in (0, 2, 4))


def _paired_colors(colors, count):
    if colors is None:
        return None
    if len(colors) != count:
        raise ValueError("colors must match the number of bars")
    paired = []
    for item in colors:
        if isinstance(item, str):
            light = dark = item
        else:
            light, dark = item
        if not (_COLOR.match(light) and _COLOR.match(dark)):
            raise ValueError("colors must be hex colors")
        paired.append((light, dark))
    return paired


def _sublabels(sublabels, count):
    if sublabels is None:
        return None
    names = ["" if item is None else str(item) for item in sublabels]
    if len(names) != count:
        raise ValueError("sublabels must have one name per label")
    return names


def _series_flags(names):
    """The leading country flag of each series name, when the name has one."""
    flags = []
    for name in names:
        text = str(name)
        if (
            len(text) >= 2
            and _is_regional_indicator(text[0])
            and _is_regional_indicator(text[1])
        ):
            flags.append(text[:2])
        else:
            flags.append("")
    return flags


def _is_regional_indicator(char):
    return 0x1F1E6 <= ord(char) <= 0x1F1FF


@lru_cache(maxsize=1)
def _flag_font_css():
    font_path = Path(__file__).resolve().parents[1] / "static" / "TwemojiCountryFlags.woff2"
    encoded = b64encode(font_path.read_bytes()).decode("ascii")
    return (
        "@font-face{font-family:'Twemoji Country Flags';"
        f"src:url('data:font/woff2;base64,{encoded}') format('woff2');"
        "unicode-range:U+1F1E6-1F1FF}"
        ".flag{font-family:'Twemoji Country Flags','Segoe UI Emoji',sans-serif}"
    )


def _style(bar_color, count, colors=None, flag_font=False):
    if colors:
        light_colors = [light for light, _dark in colors]
        dark_colors = [dark for _light, dark in colors]
    elif bar_color:
        light_colors = [bar_color] * count
        dark_colors = [bar_color] * count
    else:
        light_colors = green_shades(count, dark=False)
        dark_colors = green_shades(count, dark=True)
    light_fills = "".join(
        f".s{index}{{fill:{color}}}" for index, color in enumerate(light_colors)
    )
    dark_fills = "".join(
        f".s{index}{{fill:{color}}}" for index, color in enumerate(dark_colors)
    )
    light_theme = "".join(
        f"svg.theme-light .s{index}{{fill:{color}}}"
        for index, color in enumerate(light_colors)
    )
    dark_theme = "".join(
        f"svg.theme-dark .s{index}{{fill:{color}}}"
        for index, color in enumerate(dark_colors)
    )
    flag_css = _flag_font_css() if flag_font else ""
    return (
        "<style>"
        f"{flag_css}"
        f"{light_fills}"
        f".num{{fill:{_LIGHT_TEXT};font-weight:700;"
        "font-family:Segoe UI,Source Sans Pro,sans-serif}}"
        ".bill{font-family:\"Segoe UI Emoji\",\"Segoe UI Symbol\",sans-serif}"
        f".lbl{{fill:{_LIGHT_TEXT};font-weight:400;"
        "font-family:Segoe UI,Source Sans Pro,sans-serif}}"
        ".sub{fill:#64748B;font-weight:650;"
        "font-family:Segoe UI,Source Sans Pro,sans-serif}"
        f".zero{{stroke:{_LIGHT_ZERO};stroke-width:1}}"
        "@media (prefers-color-scheme:dark){"
        f"{dark_fills}"
        f".num,.lbl,.sub{{fill:{_DARK_TEXT}}}"
        f".zero{{stroke:{_DARK_ZERO}}}"
        "}"
        f"{light_theme}"
        f"svg.theme-light .num,svg.theme-light .lbl{{fill:{_LIGHT_TEXT}}}"
        "svg.theme-light .sub{fill:#64748B}"
        f"svg.theme-light .zero{{stroke:{_LIGHT_ZERO}}}"
        f"{dark_theme}"
        f"svg.theme-dark .num,svg.theme-dark .lbl,svg.theme-dark .sub{{fill:{_DARK_TEXT}}}"
        f"svg.theme-dark .zero{{stroke:{_DARK_ZERO}}}"
        "</style>"
    )


def _rounded_end(x, y, width, height, radius, top):
    if height <= 0 or width <= 0:
        return ""
    radius = min(radius, width / 2, height)
    bottom = y + height
    right = x + width
    if top:
        return (
            f"M {x:.2f} {bottom:.2f} "
            f"L {x:.2f} {y + radius:.2f} "
            f"A {radius:.2f} {radius:.2f} 0 0 1 {x + radius:.2f} {y:.2f} "
            f"L {right - radius:.2f} {y:.2f} "
            f"A {radius:.2f} {radius:.2f} 0 0 1 {right:.2f} {y + radius:.2f} "
            f"L {right:.2f} {bottom:.2f} Z"
        )
    return (
        f"M {x:.2f} {y:.2f} "
        f"L {x:.2f} {bottom - radius:.2f} "
        f"A {radius:.2f} {radius:.2f} 0 0 0 {x + radius:.2f} {bottom:.2f} "
        f"L {right - radius:.2f} {bottom:.2f} "
        f"A {radius:.2f} {radius:.2f} 0 0 0 {right:.2f} {bottom - radius:.2f} "
        f"L {right:.2f} {y:.2f} Z"
    )


def _resolve_scale(numbers, scale, auto_ratio):
    if scale != "auto":
        return scale
    positives = [number for number in numbers if number is not None and number > 0]
    if len(positives) < 2:
        return "linear"
    if max(positives) / min(positives) >= auto_ratio:
        return "hybrid"
    return "linear"


def _transform(value, mode, hybrid_threshold):
    magnitude = abs(value)
    if mode == "linear":
        scaled = magnitude
    elif mode == "log":
        scaled = math.log1p(magnitude)
    else:
        scaled = hybrid_scale(magnitude, hybrid_threshold)
    if value < 0:
        return -scaled
    return scaled


def _number(value):
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        return None
    number = float(value)
    if not math.isfinite(number):
        return None
    return number


def _money_label(shown, size):
    if not shown.startswith("-💵") and not shown.startswith("💵"):
        return escape(shown)
    sign = "-" if shown.startswith("-") else ""
    amount = shown.split("💵", 1)[1]
    bill_size = max(size - 1, 8)
    return (
        f"{escape(sign)}"
        f'<tspan class="bill" font-size="{bill_size}" dy="3">💵</tspan>'
        f'<tspan dy="-3">{escape(amount)}</tspan>'
    )


def _format_value(value):
    if value.is_integer() and abs(value) < 10**15:
        amount = f"{int(abs(value)):,}".replace(",", " ")
    else:
        amount = f"{abs(value):,.2f}".replace(",", " ").replace(".", ",")
    if value < 0:
        return f"-💵{amount}"
    return f"💵{amount}"


def _value_size(text, slot, preferred=15):
    width = sum(2 if char == "💵" else 1 for char in text)
    size = preferred
    while size > 8 and width * size * 0.58 > slot * 0.94:
        size -= 1
    return size


def _label_slot(labels):
    longest = max((len(str(label).strip()) for label in labels), default=0)
    visible = min(longest, 12)
    return max(70.0, visible * 13 * 0.62 + 12)


def _shorten(label, limit=12):
    text = str(label).strip()
    if len(text) <= limit:
        return text
    return text[: limit - 1].rstrip() + "…"


def _alt_text(numbers, labels):
    parts = []
    for number, label in zip(numbers, labels):
        shown = "няма" if number is None else _format_value(number)
        parts.append(f"{_shorten(label)} {shown}")
    return ", ".join(parts)
