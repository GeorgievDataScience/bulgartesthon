"""Analysis 010: heatmap of yearly percentages by country and year."""

import math

import streamlit as st

from analyses.analysis_002.components.context import load_context
from shared.analysis_kit import (
    category_sentence_label,
    chart_theme,
    load_shown,
    save_show,
    show_chart,
    years_for_category,
)
from shared.svg_charts import heatmap_svg
from shared.svg_kit import (
    HEAT_COUNTS,
    default_heat_colors,
    default_heat_intervals,
    heat_interval_color,
    heat_interval_overlaps,
    normalize_heat_count,
    using_default_intervals,
)


def heatmap_table(df, coicop, countries, country_labels):
    years = years_for_category(df, coicop)
    rows = df[df["coicop18"] == coicop]
    lookup = {
        (row.country, int(row.year)): row.percentage_change_inx
        for row in rows.itertuples(index=False)
    }
    matrix = []
    labels = []
    for country in countries:
        labels.append(country_labels[country])
        line = []
        for year in years:
            value = lookup.get((country, year))
            if value is None or (isinstance(value, float) and math.isnan(value)):
                line.append(None)
            else:
                try:
                    number = float(value)
                except (TypeError, ValueError):
                    number = None
                line.append(None if number is None or not math.isfinite(number) else number)
        matrix.append(line)
    return labels, years, matrix


def render_controls():
    st.caption(
        "🛒 Изберете категория. След 🔎 „Покажи“ топлинната карта "
        "слага държавите по редове и годините по колони. "
        "Под диаграмата избираш 8, 4 или 2 интервала. "
        "Бялото и сивото остават постоянни."
    )
    context = load_context()
    with st.container(key="wide_filters"):
        selected_coicop = st.selectbox(
            "Категория от ХИПЦ",
            options=context.coicop_values,
            format_func=context.coicop_labels.__getitem__,
            key="coicop_010",
        )
        show_results = st.button("🔎 Покажи", type="primary", key="show_results_010")
    if show_results:
        save_show("010", {"coicop": selected_coicop})
    return bool(show_results)


def render_results():
    shown = load_shown("010")
    if shown is None:
        return
    context = load_context()
    labels, years, matrix = heatmap_table(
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
        f"Годишно процентно изменение на {category_sentence_label(details)} "
        f"от {years[0]} г. до {years[-1]} г. "
        "Цветовете следват избора под диаграмата. "
        "Сивите клетки са 0%. Светлите клетки нямат стойност. "
        "Черните клетки с бял кант са извън зададените интервали."
    )
    count, colors, intervals = current_heat_scale()
    outside = sum(
        value is not None and heat_interval_color(value, intervals, colors, count) is None
        for row in matrix
        for value in row
    )
    show_chart(
        heatmap_svg(
            labels,
            years,
            matrix,
            theme=chart_theme(),
            intervals=intervals,
            colors=colors,
            count=count,
        ),
        "Топлинна карта на процентите по държави и години",
    )
    render_scale_controls(count, colors, intervals, outside)


def _stored_bound(key, default):
    value = st.session_state.get(key, default)
    if value is None:
        return float(default)
    return float(value)


def current_heat_count():
    return normalize_heat_count(st.session_state.get("heat_count_010", 8))


def current_heat_scale():
    count = current_heat_count()
    colors = []
    intervals = []
    for index, ((low, high), color) in enumerate(
        zip(default_heat_intervals(count), default_heat_colors(count))
    ):
        colors.append(st.session_state.get(f"heat_color_010_{count}_{index}", color))
        if low is not None:
            low = _stored_bound(f"heat_low_010_{count}_{index}", low)
        if high is not None:
            high = _stored_bound(f"heat_high_010_{count}_{index}", high)
        intervals.append((low, high))
    return count, tuple(colors), tuple(intervals)


def _bound_input(label, key, default):
    options = {
        "key": key,
        "step": 0.1,
        "format": "%.1f",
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
        "key": "heat_count_010",
        "horizontal": True,
        "format_func": lambda value: f"{value} интервала",
        "persist_state": "session",
    }
    if "heat_count_010" not in st.session_state:
        radio_options["index"] = 0
    st.radio("Брой интервали", HEAT_COUNTS, **radio_options)

    st.caption(
        "Кликни цветната точка, за да смениш цвета. "
        "Интервалът е включително. Ако два цвята покриват една стойност, "
        "важи по-горният. Нулата остава сива."
    )
    defaults = default_heat_intervals(count)
    for index, ((low, high), color) in enumerate(zip(defaults, colors)):
        picker, low_column, high_column = st.columns(
            [0.55, 2, 2],
            vertical_alignment="center",
        )
        with picker:
            _color_input(
                "цвят",
                f"heat_color_010_{count}_{index}",
                default_heat_colors(count)[index],
            )
        with low_column:
            if low is None:
                st.caption("без долна граница")
            else:
                _bound_input(
                    "над" if high is None else "от",
                    f"heat_low_010_{count}_{index}",
                    low,
                )
        with high_column:
            if high is None:
                st.caption("без горна граница")
            else:
                _bound_input(
                    "под" if low is None else "до",
                    f"heat_high_010_{count}_{index}",
                    high,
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
