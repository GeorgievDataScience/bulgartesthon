"""Shared controls for analyses 010 and 013."""

import pandas as pd
import streamlit as st

from shared.svg_kit import current_theme, render_svg


def category_sentence_label(details) -> str:
    selected_icon = (
        details.class_icon
        if not pd.isna(details.class_icon)
        else details.group_icon
    )
    icon = "" if pd.isna(selected_icon) else f"{selected_icon} "
    return f"{icon}{details.coicop_names_bg}"


def save_show(analysis_id, payload) -> None:
    st.session_state[f"results_visible_{analysis_id}"] = True
    st.session_state[f"shown_selection_{analysis_id}"] = payload


def load_shown(analysis_id):
    shown = st.session_state.get(f"shown_selection_{analysis_id}")
    if st.session_state.get(f"results_visible_{analysis_id}") and isinstance(shown, dict):
        return shown
    return None


def show_chart(svg, alt, *, scroll=False) -> None:
    render_svg(svg, alt, scroll=scroll)


def chart_theme():
    return current_theme()


def years_for_category(df, coicop):
    years = df.loc[df["coicop18"] == coicop, "year"].dropna().unique()
    return sorted(int(year) for year in years)
