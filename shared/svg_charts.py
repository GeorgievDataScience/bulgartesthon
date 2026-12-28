"""SVG drawings for analyses 010 and 013."""

from html import escape
import math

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
    svg_open,
)


def _heat_stroke(fill, theme):
    if fill == heat_missing_color(theme):
        return f' stroke="{HEAT_MISSING_STROKE}" stroke-width="1"'
    if fill == HEAT_OUTSIDE:
        return f' stroke="{HEAT_OUTSIDE_STROKE}" stroke-width="1.2"'
    return ""


def _heatmap_legend(parts, top, theme, intervals=None, colors=None, count=8):
    parts.append(
        f'<text class="ink" x="8" y="{top + 14}" font-size="12" font-weight="700">Легенда</text>'
    )
    items = [("няма данни", heat_missing_color(theme))]
    items.extend(heat_legend_pairs(intervals, colors, count))
    items.append(("извън интервалите", HEAT_OUTSIDE))
    columns = 4
    col_w = WIDTH / columns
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
            f'<text class="ink" x="{x + 20:.1f}" y="{y + 12:.1f}" font-size="11">'
            f"{escape(label)}</text>"
        )
    rows = (len(items) + columns - 1) // columns
    return top + 28 + rows * 22 + 8


def heatmap_svg(
    row_labels,
    col_labels,
    matrix,
    *,
    theme=None,
    intervals=None,
    colors=None,
    count=8,
) -> str:
    if not row_labels or not col_labels:
        raise ValueError("heatmap needs rows and columns")
    row_h = 22
    top = 36
    left = 168
    map_bottom = top + len(row_labels) * row_h + 16
    plot_w = WIDTH - left - 12
    cell_w = plot_w / len(col_labels)
    alt = f"Топлинна карта с {len(row_labels)} държави и {len(col_labels)} години"
    parts = []
    step = 1 if len(col_labels) <= 12 else 5
    for index, year in enumerate(col_labels):
        if index % step == 0 or index == len(col_labels) - 1:
            x = left + index * cell_w + cell_w / 2
            parts.append(
                f'<text class="muted" x="{x:.1f}" y="22" text-anchor="middle" font-size="11">{int(year)}</text>'
            )
    for row_index, label in enumerate(row_labels):
        y = top + row_index * row_h
        parts.append(
            f'<text class="ink" x="8" y="{y + 15}" font-size="12">{escape(clip_label(label, 22))}</text>'
        )
        for col_index, value in enumerate(matrix[row_index]):
            x = left + col_index * cell_w
            if value is None or not math.isfinite(float(value)):
                fill = heat_missing_color(theme)
            else:
                fill = heat_interval_color(value, intervals, colors, count)
                if fill is None:
                    fill = HEAT_OUTSIDE
            stroke = _heat_stroke(fill, theme)
            parts.append(
                f'<rect x="{x:.1f}" y="{y + 2:.1f}" width="{max(cell_w - 1.2, 1):.1f}" '
                f'height="{row_h - 4}" fill="{fill}" rx="2"{stroke}/>'
            )
    height = _heatmap_legend(parts, map_bottom, theme, intervals, colors, count)
    return svg_open(height, theme, alt) + "".join(parts) + "</svg>"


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
