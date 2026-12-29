"""Analysis 015: heatmap of the 13 divisions for one country."""

import math

import pandas as pd
import streamlit as st

from analyses.analysis_002.components.context import load_context
from shared.analysis_kit import (
    chart_theme,
    load_shown,
    save_show,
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

DIVISIONS = tuple(f"CP{index:02d}" for index in range(1, 14))
_LABEL_LEFT = 280
_LABEL_LIMIT = 80
_LABEL_FONT = 7.0


def division_icons(df):
    """First group emoji of each division, matching the category icons in the data."""
    catalog = df.drop_duplicates("coicop18")
    icons = {}
    for code in DIVISIONS:
        groups = catalog[
            (catalog["division code"] == code)
            & (catalog["coicop18"].astype(str).str.len() == 5)
        ].sort_values("coicop18")
        icon = ""
        if "group_icon" in groups.columns:
            for value in groups["group_icon"]:
                if pd.notna(value) and str(value).strip():
                    icon = str(value).strip()
                    break
        icons[code] = icon
    return icons


def _division_label(code, name, icon):
    name = str(name)
    icon = "" if icon is None or (isinstance(icon, float) and pd.isna(icon)) else str(icon).strip()
    prefix = f"{icon} {code}".strip() if icon else code
    return f"{prefix} {name}".strip()


def years_for_country(df, country):
    years = df.loc[
        (df["country"] == country) & (df["coicop18"].isin(DIVISIONS)),
        "year",
    ].dropna().unique()
    return sorted(int(year) for year in years)


def heatmap_years(df):
    years = pd.to_numeric(df["year"], errors="coerce").dropna()
    if years.empty:
        return []
    return list(range(int(years.min()), int(years.max()) + 1))


def heatmap_table(df, country):
    years = heatmap_years(df)
    rows = df[(df["country"] == country) & (df["coicop18"].isin(DIVISIONS))]
    lookup = {
        (str(row.coicop18), int(row.year)): row.percentage_change_inx
        for row in rows.itertuples(index=False)
    }
    names = (
        df.drop_duplicates("coicop18")
        .set_index("coicop18")["coicop_names_bg"]
        .to_dict()
    )
    icons = division_icons(df)
    labels = []
    matrix = []
    for code in DIVISIONS:
        labels.append(_division_label(code, names.get(code, code), icons.get(code, "")))
        line = []
        for year in years:
            value = lookup.get((code, year))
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


def _sync_country_from_slider():
    country = st.session_state.get("country_slider_015")
    if country is None:
        return
    st.session_state["country_015"] = country
    if load_shown("015") is not None:
        save_show("015", {"country": country})


def render_controls():
    st.caption(
        "🌍 Изберете държава. След 🔎 „Покажи“ топлинната карта "
        "слага 13-те дивизии по редове и годините по колони. "
        "Под диаграмата избираш 8, 4 или 2 интервала. "
        "Бялото и сивото остават постоянни."
    )
    context = load_context()
    with st.container(key="wide_filters"):
        selected_country = st.selectbox(
            "Държава",
            options=context.countries,
            format_func=context.country_dropdown_labels.__getitem__,
            key="country_015",
        )
        show_results = st.button("🔎 Покажи", type="primary", key="show_results_015")
    if show_results:
        save_show("015", {"country": selected_country})
        st.session_state["country_slider_015"] = selected_country
    return bool(show_results)


def render_results():
    shown = load_shown("015")
    if shown is None:
        return
    context = load_context()
    country = shown["country"]
    labels, years, matrix = heatmap_table(context.df, country)
    if not years:
        st.info("Няма години за тази държава.")
        return
    country_label = context.country_dropdown_labels[country]
    st.caption(
        f"Годишно процентно изменение на 13-те дивизии в {country_label} "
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
    render_heatmap(
        labels,
        years,
        matrix,
        theme=chart_theme(),
        intervals=intervals,
        colors=colors,
        count=count,
        left=_LABEL_LEFT,
        label_limit=_LABEL_LIMIT,
        font_size=_LABEL_FONT,
        alt="Топлинна карта на дивизиите по години",
    )
    if "country_slider_015" not in st.session_state:
        st.session_state["country_slider_015"] = country
    st.select_slider(
        "Държава",
        options=context.countries,
        format_func=context.country_dropdown_labels.__getitem__,
        key="country_slider_015",
        on_change=_sync_country_from_slider,
    )
    render_scale_controls(count, colors, intervals, outside)


def _stored_bound(key, default):
    value = st.session_state.get(key, default)
    if value is None:
        return float(default)
    return float(value)


def current_heat_count():
    return normalize_heat_count(st.session_state.get("heat_count_015", 8))


def current_heat_scale():
    count = current_heat_count()
    colors = []
    intervals = []
    for index, ((low, high), color) in enumerate(
        zip(default_heat_intervals(count), default_heat_colors(count))
    ):
        colors.append(st.session_state.get(f"heat_color_015_{count}_{index}", color))
        if low is not None:
            low = _stored_bound(f"heat_low_015_{count}_{index}", low)
        if high is not None:
            high = _stored_bound(f"heat_high_015_{count}_{index}", high)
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
        "key": "heat_count_015",
        "horizontal": True,
        "format_func": lambda value: f"{value} интервала",
        "persist_state": "session",
    }
    if "heat_count_015" not in st.session_state:
        radio_options["index"] = 0
    st.radio("Брой интервали", HEAT_COUNTS, **radio_options)

    st.caption(
        "Кликни цветната точка, за да смениш цвета. "
        "Интервалът е включително. Ако два цвята покриват една стойност, "
        "важи по-горният. Нулата остава сива."
    )
    defaults = default_heat_intervals(count)
    for index, ((low, high), color) in enumerate(zip(defaults, colors)):
        _color_input(
            "цвят",
            f"heat_color_015_{count}_{index}",
            default_heat_colors(count)[index],
        )
        low_column, high_column = st.columns(
            2,
            vertical_alignment="center",
            wrap=False,
        )
        with low_column:
            if low is None:
                st.caption("без долна граница")
            else:
                _bound_input(
                    "над" if high is None else "от",
                    f"heat_low_015_{count}_{index}",
                    low,
                )
        with high_column:
            if high is None:
                st.caption("без горна граница")
            else:
                _bound_input(
                    "под" if low is None else "до",
                    f"heat_high_015_{count}_{index}",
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
