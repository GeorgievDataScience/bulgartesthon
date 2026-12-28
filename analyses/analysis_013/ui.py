"""Analysis 013: treemap of divisions sized by category count."""

import math

import streamlit as st

from analyses.analysis_002.components.context import load_context
from shared.analysis_kit import (
    chart_theme,
    load_shown,
    save_show,
    show_chart,
)
from shared.svg_charts import treemap_svg

_DIVISIONS = [f"CP{index:02d}" for index in range(1, 14)]


def treemap_items(df, country, year):
    catalog = df.drop_duplicates("coicop18")
    labels, sizes, values = [], [], []
    year_rows = df[(df["country"] == country) & (df["year"] == year)]
    percents = {
        row.coicop18: row.percentage_change_inx
        for row in year_rows.itertuples(index=False)
    }
    names = (
        catalog.groupby("coicop18", observed=True)["coicop_names_bg"]
        .first()
        .to_dict()
    )
    for code in _DIVISIONS:
        size = int((catalog["division code"] == code).sum())
        if size <= 0:
            continue
        raw = percents.get(code)
        try:
            number = float(raw)
        except (TypeError, ValueError):
            number = None
        if number is not None and not math.isfinite(number):
            number = None
        labels.append(str(names.get(code, code)))
        sizes.append(size)
        values.append(number)
    return labels, sizes, values


def render_controls():
    st.caption(
        "🌍 Изберете държава и 📅 година. След 🔎 „Покажи“ всяка дивизия "
        "е правоъгълник. Площта е броят категории в дивизията, "
        "а цветът е годишният процент. В данните няма тегла на кошницата."
    )
    context = load_context()
    with st.container(key="wide_filters"):
        selected_country = st.selectbox(
            "Държава",
            options=context.countries,
            format_func=context.country_dropdown_labels.__getitem__,
            key="country_013",
        )
        years = sorted(int(year) for year in context.df["year"].dropna().unique())
        if st.session_state.get("year_013") not in years:
            st.session_state["year_013"] = years[-1]
        selected_year = st.selectbox(
            "Година",
            options=years,
            format_func=lambda year: f"{year} г.",
            key="year_013",
        )
        show_results = st.button("🔎 Покажи", type="primary", key="show_results_013")
    if show_results:
        save_show("013", {"country": selected_country, "year": int(selected_year)})
    return bool(show_results)


def render_results():
    shown = load_shown("013")
    if shown is None:
        return
    context = load_context()
    labels, sizes, values = treemap_items(context.df, shown["country"], shown["year"])
    if not labels:
        st.info("Няма дивизии за тази карта.")
        return
    st.caption(
        f"Дивизии в {context.country_dropdown_labels[shown['country']]} "
        f"през {shown['year']} г. По-големият правоъгълник има повече "
        "категории в класификацията."
    )
    show_chart(
        treemap_svg(labels, sizes, values, theme=chart_theme()),
        "Дървовидна карта на дивизиите по брой категории",
    )


def render():
    render_controls()
    render_results()
