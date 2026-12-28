"""Analysis 014: rank divisions by yearly percentage for one country and year."""

import pandas as pd
import streamlit as st

from analyses.analysis_002.components.context import load_context
from analyses.analysis_014.chart import render_division_chart

_DIVISIONS = [f"CP{index:02d}" for index in range(1, 14)]


def _percent_text(value):
    return f"{value:.2f}%".replace(".", ",")


def years_for_country(df, country):
    years = df.loc[
        (df["country"] == country) & (df["coicop18"].isin(_DIVISIONS)),
        "year",
    ].dropna().unique()
    return sorted(int(year) for year in years)


def division_icons(df):
    """First group emoji of each division, matching the category icons in the data."""
    catalog = df.drop_duplicates("coicop18")
    icons = {}
    for code in _DIVISIONS:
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


def _division_label(name, icon):
    name = str(name)
    icon = "" if icon is None or (isinstance(icon, float) and pd.isna(icon)) else str(icon).strip()
    return f"{icon} {name}".strip() if icon else name


def division_ranking(df, country, year):
    """Divisions with a percentage for this country and year, highest first."""
    rows = df[
        (df["country"] == country)
        & (df["year"] == year)
        & (df["coicop18"].isin(_DIVISIONS))
    ].copy()
    rows = rows.dropna(subset=["percentage_change_inx"])
    if rows.empty:
        return rows
    icons = division_icons(df)
    rows["Код"] = rows["coicop18"].astype(str)
    rows["Икона"] = rows["Код"].map(icons).fillna("")
    rows["Дивизия"] = [
        _division_label(name, icon)
        for name, icon in zip(rows["coicop_names_bg"], rows["Икона"])
    ]
    rows["Процент"] = rows["percentage_change_inx"].astype(float)
    rows = rows.sort_values(
        ["Процент", "Код"],
        ascending=[False, True],
        kind="mergesort",
    )
    return rows[["Код", "Икона", "Дивизия", "Процент"]].reset_index(drop=True)


def render_controls():
    st.caption(
        "🌍 Изберете държава и 📅 година, след което "
        "натиснете 🔎 „Покажи“. Ще видите всички дивизии, подредени по "
        "годишното процентно изменение."
    )

    context = load_context()
    with st.container(key="wide_filters"):
        selected_country = st.selectbox(
            "Държава",
            options=context.countries,
            format_func=context.country_dropdown_labels.__getitem__,
            key="country_014",
        )
        years = years_for_country(context.df, selected_country)
        if st.session_state.get("year_014") not in years:
            st.session_state["year_014"] = years[-1]
        selected_year = st.selectbox(
            "Година",
            options=years,
            format_func=lambda year: f"{year} г.",
            key="year_014",
        )
        show_results = st.button(
            "🔎 Покажи",
            type="primary",
            key="show_results_014",
        )

    if show_results:
        st.session_state["results_visible_014"] = True
        st.session_state["shown_selection_014"] = {
            "country": selected_country,
            "year": int(selected_year),
        }
    return bool(show_results)


def render_results():
    shown = st.session_state.get("shown_selection_014")
    if not (
        st.session_state.get("results_visible_014")
        and isinstance(shown, dict)
    ):
        return

    context = load_context()
    selected_country = shown["country"]
    selected_year = int(shown["year"])
    ranking = division_ranking(context.df, selected_country, selected_year)
    country_label = context.country_dropdown_labels[selected_country]
    if ranking.empty:
        st.info(
            f"Няма процентни стойности за дивизиите в {country_label} "
            f"през {selected_year} г."
        )
        return

    missing = len(_DIVISIONS) - len(ranking)
    lead = (
        f"Дивизиите в {country_label} са подредени по годишното процентно "
        f"изменение за {selected_year} г., от най-високото към най-ниското."
    )
    if missing:
        word = "дивизия" if missing == 1 else "дивизии"
        lead += (
            f" Показани са {len(ranking)}. "
            f"За {missing} {word} няма стойност."
        )
    else:
        lead += f" Показани са всички {len(ranking)} дивизии."
    st.caption(lead)

    render_division_chart(
        ranking["Дивизия"].tolist(),
        ranking["Процент"].tolist(),
        ranking["Код"].tolist(),
    )

    top = ranking.iloc[0]
    bottom = ranking.iloc[-1]
    st.caption(
        f"Най-високо: {top['Код']} {top['Дивизия']} ({_percent_text(top['Процент'])}). "
        f"Най-ниско: {bottom['Код']} {bottom['Дивизия']} ({_percent_text(bottom['Процент'])})."
    )


def render():
    render_controls()
    render_results()
