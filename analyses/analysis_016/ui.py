"""Analysis 016: heatmap of yearly percentages relative to Bulgaria."""

import math

import streamlit as st

from analyses.analysis_002.components.context import load_context
from shared.analysis_kit import (
    category_sentence_label,
    chart_theme,
    load_shown,
    save_show,
    years_for_category,
)
from shared.svg_charts import render_heatmap
from shared.svg_kit import (
    HEAT_COUNTS,
    default_heat_colors,
    default_heat_intervals,
    heat_interval_color,
    heat_interval_overlaps,
    normalize_heat_count,
    using_default_intervals,
)

ANCHOR_COUNTRY = "Bulgaria"
ZERO_LABEL = "като България"


def _finite_number(value):
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _percent_text(value):
    return f"{float(value):.2f}%".replace(".", ",")


def _offset_text(value):
    return f"{abs(float(value)):.2f}".rstrip("0").rstrip(".").replace(".", ",")


def heatmap_table(df, coicop, countries, country_labels):
    years = years_for_category(df, coicop)
    rows = df[df["coicop18"] == coicop]
    lookup = {
        (row.country, int(row.year)): row.percentage_change_inx
        for row in rows.itertuples(index=False)
    }
    bulgaria = [
        _finite_number(lookup.get((ANCHOR_COUNTRY, year)))
        for year in years
    ]
    matrix = []
    labels = []
    for country in countries:
        labels.append(country_labels[country])
        line = []
        for year, anchor in zip(years, bulgaria):
            value = _finite_number(lookup.get((country, year)))
            if value is None or anchor is None:
                line.append(None)
            else:
                line.append(value - anchor)
        matrix.append(line)
    return labels, years, matrix, bulgaria


def bulgaria_values_text(years, bulgaria):
    parts = []
    for year, value in zip(years, bulgaria):
        if value is None:
            parts.append(f"{year} г.: няма данни")
        else:
            parts.append(f"{year} г.: {_percent_text(value)}")
    return " · ".join(parts)


def _is_below_interval(index, count):
    return index < count // 2


def relative_interval_label(low, high, below):
    side = "под България" if below else "над България"
    if low is None and high is not None:
        return f"под България с над {_offset_text(high)}"
    if high is None and low is not None:
        return f"над България с над {_offset_text(low)}"
    if low is None or high is None:
        return "без граница"
    start = abs(float(high if below else low))
    end = abs(float(low if below else high))
    if start > end:
        start, end = end, start
    if start == end:
        return f"{_offset_text(start)} {side}"
    return f"от {_offset_text(start)} до {_offset_text(end)} {side}"


def relative_legend_labels(intervals, count):
    return tuple(
        relative_interval_label(low, high, _is_below_interval(index, count))
        for index, (low, high) in enumerate(intervals)
    )


def render_controls():
    st.caption(
        "🛒 Изберете категория. След 🔎 „Покажи“ се изписват стойностите "
        "за България по години. Топлинната карта слага държавите по редове "
        "и годините по колони. Интервалите са под и над стойността на България "
        "за съответната година. Бялото и сивото остават постоянни."
    )
    context = load_context()
    with st.container(key="wide_filters"):
        selected_coicop = st.selectbox(
            "Категория от ХИПЦ",
            options=context.coicop_values,
            format_func=context.coicop_labels.__getitem__,
            key="coicop_016",
        )
        show_results = st.button("🔎 Покажи", type="primary", key="show_results_016")
    if show_results:
        save_show("016", {"coicop": selected_coicop})
    return bool(show_results)


def render_results():
    shown = load_shown("016")
    if shown is None:
        return
    context = load_context()
    labels, years, matrix, bulgaria = heatmap_table(
        context.df,
        shown["coicop"],
        context.countries,
        context.country_dropdown_labels,
    )
    if not years:
        st.info("Няма години за тази категория.")
        return
    details = context.coicop_details.loc[shown["coicop"]]
    st.caption(
        f"България за {category_sentence_label(details)} "
        f"от {years[0]} г. до {years[-1]} г.:"
    )
    st.write(bulgaria_values_text(years, bulgaria))
    st.caption(
        "Цветовете показват колко държавата е под или над стойността "
        "на България за същата година. Например от 0 до 1 над България. "
        "Сивите клетки са като България. Светлите клетки нямат стойност "
        "или България няма данни за тази година. "
        "Черните клетки с бял кант са извън зададените интервали."
    )
    count, colors, intervals = current_heat_scale()
    outside = sum(
        value is not None and heat_interval_color(value, intervals, colors, count) is None
        for row in matrix
        for value in row
    )
    render_heatmap(
        labels,
        years,
        matrix,
        theme=chart_theme(),
        intervals=intervals,
        colors=colors,
        count=count,
        left=196,
        label_limit=28,
        font_size=12.0,
        alt="Топлинна карта спрямо България по държави и години",
        zero_label=ZERO_LABEL,
        legend_labels=relative_legend_labels(intervals, count),
    )
    render_scale_controls(count, colors, intervals, outside)


def _stored_bound(key, default):
    value = st.session_state.get(key, default)
    if value is None:
        return float(default)
    return float(value)


def current_heat_count():
    return normalize_heat_count(st.session_state.get("heat_count_016", 8))


def _offset_defaults(low, high, below):
    if below:
        near = 0.0 if high is None else abs(float(high))
        far = None if low is None else abs(float(low))
        return near, far
    near = 0.0 if low is None else abs(float(low))
    far = None if high is None else abs(float(high))
    return near, far


def _signed_from_offsets(near, far, below):
    if below:
        return (None if far is None else -abs(float(far)), -abs(float(near)))
    return (abs(float(near)), None if far is None else abs(float(far)))


def current_heat_scale():
    count = current_heat_count()
    colors = []
    intervals = []
    for index, ((low, high), color) in enumerate(
        zip(default_heat_intervals(count), default_heat_colors(count))
    ):
        colors.append(st.session_state.get(f"heat_color_016_{count}_{index}", color))
        below = _is_below_interval(index, count)
        near_default, far_default = _offset_defaults(low, high, below)
        near = near_default
        far = far_default
        near_key = f"heat_near_016_{count}_{index}"
        far_key = f"heat_far_016_{count}_{index}"
        if below and far_default is None:
            if far_key in st.session_state:
                near = _stored_bound(far_key, near_default)
        else:
            if near_key in st.session_state:
                near = _stored_bound(near_key, near_default)
            if far_default is not None and far_key in st.session_state:
                far = _stored_bound(far_key, far_default)
        intervals.append(_signed_from_offsets(near, far, below))
    return count, tuple(colors), tuple(intervals)


def _bound_input(label, key, default):
    options = {
        "key": key,
        "step": 0.1,
        "format": "%.1f",
        "min_value": 0.0,
        "persist_state": "session",
    }
    if key not in st.session_state:
        options["value"] = float(default)
    st.number_input(label, **options)


def _color_input(label, key, default):
    options = {
        "key": key,
        "persist_state": "session",
        "label_visibility": "collapsed",
    }
    if key not in st.session_state:
        options["value"] = default
    st.color_picker(label, **options)


def render_scale_controls(count, colors, intervals, outside):
    radio_options = {
        "key": "heat_count_016",
        "horizontal": True,
        "format_func": lambda value: f"{value} интервала",
        "persist_state": "session",
    }
    if "heat_count_016" not in st.session_state:
        radio_options["index"] = 0
    st.radio("Брой интервали", HEAT_COUNTS, **radio_options)

    st.caption(
        "Кликни цветната точка, за да смениш цвета. "
        "Интервалът е включително и се мери от стойността на България "
        "за съответната година. Например от 0 до 1 над България. "
        "Ако два цвята покриват една стойност, важи по-горният. "
        "Клетката като България остава сива."
    )
    defaults = default_heat_intervals(count)
    for index, ((low, high), color) in enumerate(zip(defaults, colors)):
        below = _is_below_interval(index, count)
        near_default, far_default = _offset_defaults(low, high, below)
        _color_input(
            "цвят",
            f"heat_color_016_{count}_{index}",
            default_heat_colors(count)[index],
        )
        st.caption("под България" if below else "над България")
        low_column, high_column = st.columns(
            2,
            vertical_alignment="center",
            wrap=False,
        )
        with low_column:
            if below and far_default is None:
                st.caption("без долна граница")
            elif (not below) and far_default is None:
                _bound_input(
                    "над",
                    f"heat_near_016_{count}_{index}",
                    near_default,
                )
            else:
                _bound_input(
                    "от",
                    f"heat_near_016_{count}_{index}",
                    near_default,
                )
        with high_column:
            if (not below) and far_default is None:
                st.caption("без горна граница")
            elif below and far_default is None:
                _bound_input(
                    "под",
                    f"heat_far_016_{count}_{index}",
                    near_default,
                )
            else:
                _bound_input(
                    "до",
                    f"heat_far_016_{count}_{index}",
                    far_default,
                )
        st.divider()
    if outside:
        st.caption("Има стойности извън зададените интервали. Те са черни с бял кант.")
    if not using_default_intervals(intervals, count):
        overlaps = heat_interval_overlaps(intervals)
        if overlaps:
            pairs = ", ".join(f"{left} и {right}" for left, right in overlaps[:3])
            st.caption(f"Припокриване: {pairs}. Важи по-горният цвят.")


def render():
    render_controls()
    render_results()
