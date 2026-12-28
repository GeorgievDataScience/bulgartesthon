"""Analysis 005: rank countries by one category's yearly percentage change."""

import pandas as pd
import streamlit as st

from analyses.analysis_002.components.context import load_context
from analyses.analysis_005.chart import render_ranking_chart


def category_sentence_label(details) -> str:
    selected_icon = (
        details.class_icon
        if not pd.isna(details.class_icon)
        else details.group_icon
    )
    icon = "" if pd.isna(selected_icon) else f"{selected_icon} "
    return f"{icon}{details.coicop_names_bg}"


def _percent_text(value):
    return f"{value:.2f}%".replace(".", ",")


def years_for_category(df, coicop):
    years = df.loc[df["coicop18"] == coicop, "year"].dropna().unique()
    return sorted(int(year) for year in years)


def country_ranking(df, coicop, year, country_labels):
    """Countries with a percentage for this category and year, highest first."""
    rows = df[(df["coicop18"] == coicop) & (df["year"] == year)].copy()
    rows = rows.dropna(subset=["percentage_change_inx"])
    if rows.empty:
        return rows
    rows["Държава"] = rows["country"].map(country_labels)
    rows["Процент"] = rows["percentage_change_inx"].astype(float)
    rows = rows.sort_values(
        ["Процент", "Държава"],
        ascending=[False, True],
        kind="mergesort",
    )
    return rows[["country", "Държава", "Процент"]].reset_index(drop=True)


def render_controls():
    st.caption(
        "🛒 Изберете категория от ХИПЦ и 📅 година, след което "
        "натиснете 🔎 „Покажи“. Ще видите държавите, подредени по "
        "годишното процентно изменение на тази категория."
    )

    context = load_context()
    coicop_values = context.coicop_values
    coicop_labels = context.coicop_labels

    with st.container(key="wide_filters"):
        selected_coicop = st.selectbox(
            "Категория от ХИПЦ",
            options=coicop_values,
            format_func=coicop_labels.__getitem__,
            key="coicop_005",
        )
        years = years_for_category(context.df, selected_coicop)
        if st.session_state.get("year_005") not in years:
            st.session_state["year_005"] = years[-1]
        selected_year = st.selectbox(
            "Година",
            options=years,
            format_func=lambda year: f"{year} г.",
            key="year_005",
        )
        show_results = st.button(
            "🔎 Покажи",
            type="primary",
            key="show_results_005",
        )

    if show_results:
        st.session_state["results_visible_005"] = True
        st.session_state["shown_selection_005"] = {
            "coicop": selected_coicop,
            "year": int(selected_year),
        }
    return bool(show_results)


def render_results():
    shown = st.session_state.get("shown_selection_005")
    if not (
        st.session_state.get("results_visible_005")
        and isinstance(shown, dict)
    ):
        return

    context = load_context()
    selected_coicop = shown["coicop"]
    selected_year = int(shown["year"])
    details = context.coicop_details.loc[selected_coicop]
    category_label = category_sentence_label(details)
    country_names = (
        context.df.groupby("country", observed=True)["country_bg"]
        .first()
        .to_dict()
    )
    ranking = country_ranking(
        context.df,
        selected_coicop,
        selected_year,
        country_names,
    )
    known_countries = context.df["country"].nunique()
    if ranking.empty:
        st.info(
            f"Няма процентни стойности за {category_label} "
            f"през {selected_year} г."
        )
        return

    missing = known_countries - len(ranking)
    lead = (
        f"Държавите са подредени по годишното процентно изменение "
        f"на {category_label} за {selected_year} г., "
        "от най-високото към най-ниското."
    )
    if missing:
        word = "държава" if missing == 1 else "държави"
        lead += (
            f" Показани са {len(ranking)}. "
            f"За {missing} {word} няма стойност."
        )
    else:
        lead += f" Показани са всички {len(ranking)} държави."
    st.caption(lead)

    render_ranking_chart(
        [
            context.country_dropdown_labels[country]
            for country in ranking["country"]
        ],
        ranking["Процент"].tolist(),
    )

    top = ranking.iloc[0]
    bottom = ranking.iloc[-1]
    top_label = context.country_dropdown_labels[top["country"]]
    bottom_label = context.country_dropdown_labels[bottom["country"]]
    st.caption(
        f"Най-високо: {top_label} ({_percent_text(top['Процент'])}). "
        f"Най-ниско: {bottom_label} ({_percent_text(bottom['Процент'])})."
    )


def render():
    render_controls()
    render_results()
