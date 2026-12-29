"""SVG drawings for analyses 010 and 013."""

from html import escape
import math

import streamlit as st

from shared.svg_kit import (
    WIDTH,
    clip_label,
    heat_bounds,
    heat_color,
    HEAT_MISSING_STROKE,
    HEAT_OUTSIDE,
    HEAT_OUTSIDE_STROKE,
    heat_interval_color,
    heat_legend_pairs,
    heat_missing_color,
    ink_on,
    percent_text,
    svg_html,
    svg_open,
    wrap_label,
)


_HEAT_TEXT_STYLE = (
    ".heat-tile{fill:#FFFFFF;stroke:#E5E7EB;stroke-width:1}"
    ".heat-text{fill:#000000}"
)


def _heat_stroke(fill, theme):
    if fill == heat_missing_color(theme):
        return f' stroke="{HEAT_MISSING_STROKE}" stroke-width="1"'
    if fill == HEAT_OUTSIDE:
        return f' stroke="{HEAT_OUTSIDE_STROKE}" stroke-width="1.2"'
    return ""


def _heatmap_legend(
    parts,
    top,
    theme,
    intervals=None,
    colors=None,
    count=8,
    width=WIDTH,
    zero_label="0%",
    legend_labels=None,
):
    parts.append(
        f'<text class="heat-text" x="8" y="{top + 14}" font-size="12" font-weight="700">Легенда</text>'
    )
    items = [("няма данни", heat_missing_color(theme))]
    items.extend(
        heat_legend_pairs(
            intervals,
            colors,
            count,
            zero_label=zero_label,
            legend_labels=legend_labels,
        )
    )
    items.append(("извън интервалите", HEAT_OUTSIDE))
    columns = 4
    col_w = width / columns
    for index, (label, fill) in enumerate(items):
        col = index % columns
        row = index // columns
        x = 8 + col * col_w
        y = top + 28 + row * 22
        stroke = _heat_stroke(fill, theme)
        parts.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="14" height="14" fill="{fill}" rx="2"{stroke}/>'
        )
        parts.append(
            f'<text class="heat-text" x="{x + 20:.1f}" y="{y + 12:.1f}" font-size="11">'
            f"{escape(label)}</text>"
        )
    rows = (len(items) + columns - 1) // columns
    return top + 28 + rows * 22 + 8


def _heatmap_layout(row_labels, col_labels, left, label_limit, font_size=9.0):
    wrapped_labels = [wrap_label(label, label_limit) for label in row_labels]
    max_lines = max(len(lines) for lines in wrapped_labels)
    gap = 0.6
    chart_w = WIDTH
    plot_w = chart_w - left - 12
    pitch = plot_w / len(col_labels)
    cell_size = max(pitch - gap, 1.0)
    cell_pad = 1
    line_h = font_size + 1.5
    text_h = font_size + 7.0 if max_lines <= 1 else 4 + max_lines * line_h
    row_h = max(cell_size + cell_pad * 2, text_h)
    top = 36
    map_bottom = top + len(row_labels) * row_h + 16
    return {
        "line_h": line_h,
        "font_size": font_size,
        "wrapped_labels": wrapped_labels,
        "row_h": row_h,
        "cell_pad": cell_pad,
        "cell_size": cell_size,
        "pitch": pitch,
        "top": top,
        "map_bottom": map_bottom,
        "grid_w": plot_w + 12,
        "chart_w": chart_w,
    }


def _heatmap_label_parts(layout, left_offset=8):
    parts = []
    y = layout["top"]
    row_h = layout["row_h"]
    line_h = layout["line_h"]
    font_size = layout["font_size"]
    for lines in layout["wrapped_labels"]:
        if len(lines) == 1:
            parts.append(
                f'<text class="heat-text" x="{left_offset}" y="{y + row_h / 2 + font_size / 3:.1f}" '
                f'font-size="{font_size:.1f}">{escape(lines[0])}</text>'
            )
        else:
            block = len(lines) * line_h
            first_y = y + (row_h - block) / 2 + font_size
            for line_index, line in enumerate(lines):
                parts.append(
                    f'<text class="heat-text" x="{left_offset}" y="{first_y + line_index * line_h:.1f}" '
                    f'font-size="{font_size:.1f}">{escape(line)}</text>'
                )
        y += row_h
    return parts


def _heatmap_grid_parts(
    layout,
    col_labels,
    matrix,
    *,
    theme,
    intervals,
    colors,
    count,
    origin_x,
):
    parts = []
    cell_size = layout["cell_size"]
    pitch = layout["pitch"]
    step = 1 if len(col_labels) <= 12 else 5
    for index, year in enumerate(col_labels):
        if index % step == 0 or index == len(col_labels) - 1:
            x = origin_x + index * pitch + cell_size / 2
            parts.append(
                f'<text class="heat-text" x="{x:.1f}" y="22" text-anchor="middle" '
                f'font-size="{max(11.0, layout["font_size"]):.1f}">{int(year)}</text>'
            )
    y = layout["top"]
    for row_index, _lines in enumerate(layout["wrapped_labels"]):
        for col_index, value in enumerate(matrix[row_index]):
            x = origin_x + col_index * pitch
            cell_y = y + (layout["row_h"] - cell_size) / 2
            if value is None or not math.isfinite(float(value)):
                fill = heat_missing_color(theme)
            else:
                fill = heat_interval_color(value, intervals, colors, count)
                if fill is None:
                    fill = HEAT_OUTSIDE
            stroke = _heat_stroke(fill, theme)
            parts.append(
                f'<rect x="{x:.1f}" y="{cell_y:.1f}" width="{cell_size:.1f}" '
                f'height="{cell_size:.1f}" fill="{fill}" rx="2"{stroke}/>'
            )
        y += layout["row_h"]
    return parts


def heatmap_svg(
    row_labels,
    col_labels,
    matrix,
    *,
    theme=None,
    intervals=None,
    colors=None,
    count=8,
    left=168,
    label_limit=22,
    font_size=9.0,
    alt=None,
    zero_label="0%",
    legend_labels=None,
) -> str:
    if not row_labels or not col_labels:
        raise ValueError("heatmap needs rows and columns")
    layout = _heatmap_layout(row_labels, col_labels, left, label_limit, font_size)
    if alt is None:
        alt = f"Топлинна карта с {len(row_labels)} държави и {len(col_labels)} години"
    parts = _heatmap_label_parts(layout)
    parts.extend(
        _heatmap_grid_parts(
            layout,
            col_labels,
            matrix,
            theme=theme,
            intervals=intervals,
            colors=colors,
            count=count,
            origin_x=left,
        )
    )
    height = _heatmap_legend(
        parts,
        layout["map_bottom"],
        theme,
        intervals,
        colors,
        count,
        width=layout["chart_w"],
        zero_label=zero_label,
        legend_labels=legend_labels,
    )
    tile = (
        f'<rect class="heat-tile" x="0.5" y="0.5" width="{layout["chart_w"] - 1:.1f}" '
        f'height="{height - 1:.1f}" rx="8"/>'
    )
    return (
        svg_open(height, theme, alt, width=layout["chart_w"], extra_style=_HEAT_TEXT_STYLE)
        + tile
        + "".join(parts)
        + "</svg>"
    )


def heatmap_html(
    row_labels,
    col_labels,
    matrix,
    *,
    theme=None,
    intervals=None,
    colors=None,
    count=8,
    left=168,
    label_limit=22,
    font_size=9.0,
    alt=None,
    zero_label="0%",
    legend_labels=None,
) -> str:
    from base64 import b64encode

    if alt is None:
        alt = f"Топлинна карта с {len(row_labels)} държави и {len(col_labels)} години"
    layout = _heatmap_layout(row_labels, col_labels, left, label_limit, font_size)
    labels_svg = (
        svg_open(layout["map_bottom"], theme, alt, width=left)
        + "".join(_heatmap_label_parts(layout))
        + "</svg>"
    )
    grid_svg = (
        svg_open(layout["map_bottom"], theme, alt, width=layout["grid_w"])
        + "".join(
            _heatmap_grid_parts(
                layout,
                col_labels,
                matrix,
                theme=theme,
                intervals=intervals,
                colors=colors,
                count=count,
                origin_x=0,
            )
        )
        + "</svg>"
    )
    legend_parts = []
    legend_h = _heatmap_legend(
        legend_parts,
        0,
        theme,
        intervals,
        colors,
        count,
        width=WIDTH,
        zero_label=zero_label,
        legend_labels=legend_labels,
    )
    legend_svg = svg_open(legend_h, theme, "Легенда", width=WIDTH) + "".join(legend_parts) + "</svg>"

    def _img(svg, name, width, extra=""):
        encoded = b64encode(svg.encode("utf-8")).decode("ascii")
        return (
            f'<img alt="{escape(name, quote=True)}" src="data:image/svg+xml;base64,{encoded}" '
            f'style="width:{width}px;max-width:none;height:auto;display:block{extra}" />'
        )

    return (
        '<div style="width:100%;margin:0.35rem 0 0.2rem">'
        '<div style="display:flex;align-items:flex-start;width:100%">'
        f'<div style="flex:0 0 {left}px;width:{left}px">{_img(labels_svg, alt, left)}</div>'
        f'<div style="flex:1 1 auto;overflow-x:auto">{_img(grid_svg, alt, layout["grid_w"])}</div>'
        "</div>"
        f'{_img(legend_svg, "Легенда", WIDTH, ";max-width:100%;width:100%")}'
        "</div>"
    )


def render_heatmap(
    row_labels,
    col_labels,
    matrix,
    *,
    theme=None,
    intervals=None,
    colors=None,
    count=8,
    left=168,
    label_limit=22,
    font_size=9.0,
    alt=None,
    zero_label="0%",
    legend_labels=None,
) -> None:
    if alt is None:
        alt = f"Топлинна карта с {len(row_labels)} държави и {len(col_labels)} години"
    st.html(
        svg_html(
            heatmap_svg(
                row_labels,
                col_labels,
                matrix,
                theme=theme,
                intervals=intervals,
                colors=colors,
                count=count,
                left=left,
                label_limit=label_limit,
                font_size=font_size,
                alt=alt,
                zero_label=zero_label,
                legend_labels=legend_labels,
            ),
            alt,
        )
    )


def _worst_ratio(row, length):
    if not row or length <= 0:
        return float("inf")
    total = sum(row)
    if total <= 0:
        return float("inf")
    return max((length ** 2) * max(row) / (total ** 2), (total ** 2) / ((length ** 2) * min(row)))


def squarify(sizes, x, y, width, height):
    values = [max(float(size), 0.0) for size in sizes]
    total = sum(values)
    if total <= 0 or width <= 0 or height <= 0:
        return [(x, y, 0, 0) for _ in values]
    scaled = [value * width * height / total for value in values]
    rects = [None] * len(scaled)
    remaining = list(enumerate(scaled))
    x0, y0, w0, h0 = x, y, width, height

    def layout(row, horizontal):
        nonlocal x0, y0, w0, h0
        row_sum = sum(size for _index, size in row)
        if horizontal:
            row_h = row_sum / w0 if w0 else 0
            cursor = x0
            for index, size in row:
                rect_w = size / row_h if row_h else 0
                rects[index] = (cursor, y0, rect_w, row_h)
                cursor += rect_w
            y0 += row_h
            h0 -= row_h
        else:
            row_w = row_sum / h0 if h0 else 0
            cursor = y0
            for index, size in row:
                rect_h = size / row_w if row_w else 0
                rects[index] = (x0, cursor, row_w, rect_h)
                cursor += rect_h
            x0 += row_w
            w0 -= row_w

    row = []
    while remaining:
        horizontal = w0 >= h0
        length = w0 if horizontal else h0
        candidate = remaining[0]
        current = [size for _index, size in row]
        if not row or _worst_ratio(current + [candidate[1]], length) <= _worst_ratio(current, length):
            row.append(candidate)
            remaining.pop(0)
        else:
            layout(row, horizontal)
            row = []
    if row:
        layout(row, w0 >= h0)
    return rects


def treemap_svg(labels, sizes, colors_values, *, theme=None) -> str:
    if not labels:
        raise ValueError("treemap needs at least one rectangle")
    height = 420
    pad = 8
    rects = squarify(sizes, pad, pad, WIDTH - pad * 2, height - pad * 2)
    finite = [float(v) for v in colors_values if v is not None and math.isfinite(float(v))]
    low, high = heat_bounds(finite)
    alt = "Дървовидна карта на дивизиите"
    parts = [svg_open(height, theme, alt)]
    for label, rect, value in zip(labels, rects, colors_values):
        x, y, w, h = rect
        if w <= 0 or h <= 0:
            continue
        if value is None or not math.isfinite(float(value)):
            fill = "#E5E7EB"
            ink = "#31333F"
        else:
            fill = heat_color(value, low, high)
            ink = ink_on(fill)
        parts.append(
            f'<rect x="{x:.1f}" y="{y:.1f}" width="{w:.1f}" height="{h:.1f}" '
            f'fill="{fill}" stroke="#ffffff" stroke-width="2"/>'
        )
        if w > 70 and h > 28:
            shown = clip_label(label, max(8, int(w / 8)))
            extra = "" if value is None else f" {percent_text(value)}"
            parts.append(
                f'<text x="{x + 8:.1f}" y="{y + 20:.1f}" fill="{ink}" font-size="12" font-weight="700">'
                f"{escape(shown)}</text>"
            )
            if extra and h > 42:
                parts.append(
                    f'<text x="{x + 8:.1f}" y="{y + 38:.1f}" fill="{ink}" font-size="12">'
                    f"{escape(extra.strip())}</text>"
                )
    parts.append("</svg>")
    return "".join(parts)
