"""Analysis 003: same projection as Analysis 002, for two countries."""

from html import escape
from math import isfinite

import pandas as pd
import streamlit as st

from analyses.analysis_002.calculations import (
    projected_series,
    projected_values_for,
    total_period_amounts,
)
from analyses.analysis_002.components.context import load_context
from analyses.analysis_002.components.description import render_description
from analyses.analysis_002.components.history import render_history
from analyses.analysis_002.scenarios import (
    scenario_labels,
    scenario_levels,
    scenario_statistics,
)
from analyses.analysis_002.tables import build_statistics_table
from shared.mini_bar_chart import render_grouped_mini_bar_chart
from shared.scenario_overview import (
    SCENARIO_BAR_COLORS as _SCENARIO_BAR_COLORS,
    render_scenario_comparison,
)

# Percent chart: dark blue and a very light gray, so one bar is dark and the other is light.
_COUNTRY_COLORS = (
    ("#1E3A8A", "#93C5FD"),
    ("#E5E7EB", "#4B5563"),
)
# Money charts: black and yellow. The second shade is the dark-theme bar.
_MONEY_COLORS = (
    ("#111827", "#F3F4F6"),
    ("#EAB308", "#FACC15"),
)


def category_sentence_label(details) -> str:
    selected_icon = (
        details.class_icon
        if not pd.isna(details.class_icon)
        else details.group_icon
    )
    icon = "" if pd.isna(selected_icon) else f"{selected_icon} "
    return f"{icon}{details.coicop_names_bg}"


_PROJECTION_YEAR_KEY = "analysis_003_projection_year"


def _selected_projection_year():
    year = st.session_state.get(_PROJECTION_YEAR_KEY, 1)
    try:
        year = int(year)
    except (TypeError, ValueError):
        year = 1
    return min(30, max(1, year))


def _show_projection_year_slider():
    st.slider(
        "Година",
        min_value=1,
        max_value=30,
        value=1,
        step=1,
        format="%d г.",
        key=_PROJECTION_YEAR_KEY,
    )


def _years_ahead_text(year):
    word = "година" if year == 1 else "години"
    return f"след {year} {word}"


def _period_span_text(year):
    word = "година" if year == 1 else "години"
    return f"за {year} {word}"


def show_expense_heading(
    lead, category_label, first_country, second_country, tail=None,
):
    sentence = (
        f"<strong>{escape(lead)}</strong> "
        f"за {escape(category_label)} "
        f"в {escape(first_country)} и {escape(second_country)}"
    )
    if tail:
        sentence += f" {escape(tail)}"
    st.markdown(
        f"<div class='expense-context'>{sentence}</div>",
        unsafe_allow_html=True,
    )


def _scenario_pairs():
    return [
        (scenario, level)
        for scenario, levels in scenario_levels.items()
        for level in levels
    ]


def _group_labels():
    return [level for _scenario, level in _scenario_pairs()]


# The eight rates in size order: the recorded minimum, then the low-to-high
# ladder, then the recorded maximum. The mean stays with the typical pair.
_PERCENT_PAIRS = (
    ("Екстреми", "Минимум"),
    ("Оптимистичен", "Много ниско"),
    ("Оптимистичен", "Ниско"),
    ("Типичен", "Типично"),
    ("Типичен", "Средно"),
    ("Песимистичен", "Високо"),
    ("Песимистичен", "Много високо"),
    ("Екстреми", "Максимум"),
)


def _percent_text(value):
    return f"{value:.2f}%".replace(".", ",")


def _percent_values(stats):
    if stats is None:
        return [None] * len(_PERCENT_PAIRS)
    return [stats[scenario_statistics[pair]] for pair in _PERCENT_PAIRS]


def _paired_overview_rows(first_stats, second_stats):
    left = _overview_rows(first_stats) if first_stats is not None else None
    right = _overview_rows(second_stats) if second_stats is not None else None
    source = left or right
    paired = []
    for index, row in enumerate(source):
        change, statistic, scenario, level, color = row
        other = "—"
        if left is not None and right is not None:
            other = right[index][0]
        elif left is None:
            other = change
            change = "—"
        paired.append((change, other, statistic, scenario, level, color))
    return paired


def _overview_rows(statistic_values):
    rows = []
    for (scenario, level), (light, _dark) in zip(
        _scenario_pairs(),
        _SCENARIO_BAR_COLORS,
    ):
        statistic = scenario_statistics[(scenario, level)]
        change = statistic_values[statistic]
        change_text = f"{change:.2f}%".replace(".", ",")
        rows.append((
            change_text,
            statistic,
            scenario_labels[scenario],
            level,
            light,
        ))
    return rows


def _statistics(percentage_values):
    statistic_rows, _table = build_statistics_table(percentage_values)
    return {
        statistic: value
        for value, statistic, _level, _scenario in statistic_rows
    }


def _expense_paths(monthly_value, statistic_values, yearly):
    pairs = _scenario_pairs()
    if statistic_values is None:
        return [None] * len(pairs)
    return [
        projected_series(
            monthly_value,
            statistic_values[scenario_statistics[pair]],
            yearly,
        )
        for pair in pairs
    ]


def _total_paths(monthly_value, statistic_values):
    pairs = _scenario_pairs()
    if statistic_values is None:
        return [None] * len(pairs)
    return [
        projected_values_for(
            monthly_value,
            statistic_values[scenario_statistics[pair]],
        )
        for pair in pairs
    ]


def _at(paths, index):
    return [None if path is None else path[index] for path in paths]


def _period_totals(paths, period, annual_value):
    totals = []
    for path in paths:
        if path is None:
            totals.append(None)
        else:
            totals.append(total_period_amounts(period, path, annual_value)[0])
    return totals


def render_controls():
    st.caption(
        "🌍 Изберете две държави и 🛒 категория от ХИПЦ, "
        "след което въведете 💶 месечна стойност. След 🔎 „Покажи“ "
        "ще видите как този разход може да се промени през "
        "следващите 30 години според историческите ценови "
        "изменения във всяка държава. Резултатът е илюстративен, "
        "а не прогноза."
    )

    context = load_context()
    countries = context.countries
    country_dropdown_labels = context.country_dropdown_labels
    coicop_values = context.coicop_values
    coicop_labels = context.coicop_labels
    second_index = 1 if len(countries) > 1 else 0

    with st.container(key="wide_filters"):
        selected_country = st.selectbox(
            "Държава",
            options=countries,
            format_func=country_dropdown_labels.__getitem__,
            key="country_003_a",
        )
        selected_country_b = st.selectbox(
            "Държава",
            options=countries,
            format_func=country_dropdown_labels.__getitem__,
            index=second_index,
            key="country_003_b",
        )
        selected_coicop = st.selectbox(
            "Категория от ХИПЦ",
            options=coicop_values,
            format_func=coicop_labels.__getitem__,
            key="coicop_003",
        )

        entered_value = st.text_input(
            "Въведете месечен разход 💵",
            placeholder="напр. 1200",
            key="monthly_expense_003",
        )
        if entered_value.strip():
            try:
                preview_entered = float(
                    entered_value.replace(" ", "").replace(",", ".")
                )
            except ValueError:
                preview_entered = None
            if (
                preview_entered is not None
                and isfinite(preview_entered)
                and preview_entered > 1_000_000_000
            ):
                st.error("Стойността не може да е над 1 милиард.")

        show_results = st.button(
            "🔎 Покажи",
            type="primary",
            key="show_results_003",
        )

    if show_results:
        st.session_state["results_visible_003"] = True
        st.session_state["shown_selection_003"] = {
            "country": selected_country,
            "country_b": selected_country_b,
            "coicop": selected_coicop,
            "entered_value": entered_value,
        }
    return bool(show_results)


def _prepare_country(df, country, coicop, country_label, category_label):
    filtered = df[(df["country"] == country) & (df["coicop18"] == coicop)]
    percentages = filtered["percentage_change_inx"].dropna()
    stats = None
    if filtered.empty:
        st.info(f"Няма данни за {category_label} в {country_label}.")
    elif percentages.empty:
        st.info(
            "Няма процентни стойности за статистическо "
            f"обобщение на {category_label} в {country_label}."
        )
    else:
        stats = _statistics(percentages)
    return {
        "country": country,
        "label": country_label,
        "filtered": filtered,
        "percentages": percentages,
        "stats": stats,
    }


def _render_comparison(monthly_value, first, second, yearly, horizons):
    paths_a = _expense_paths(monthly_value, first["stats"], yearly)
    paths_b = _expense_paths(monthly_value, second["stats"], yearly)
    pairs = _scenario_pairs()
    labels = [level for _scenario, level in pairs]
    names = [first["label"], second["label"]]
    with st.container(key="wide_comparison_charts"):
        for horizon in horizons:
            render_grouped_mini_bar_chart(
                series=[_at(paths_a, horizon), _at(paths_b, horizon)],
                labels=labels,
                series_names=names,
                series_colors=_MONEY_COLORS,
                value_size=26,
                height=520,
                joined=True,
                focus_spread=True,
                show_legend=False,
                show_flags=True,
                sublabels=[scenario_statistics[pair] for pair in pairs],
            )


def _observed_years(item):
    percentages = item["percentages"]
    if percentages.empty:
        return []
    years = item["filtered"].loc[percentages.index, "year"].dropna()
    return sorted({int(year) for year in years})


def _shared_period(first, second):
    """Calendar window both countries can share, or None when they do not meet."""
    left = _observed_years(first)
    right = _observed_years(second)
    if not left or not right:
        return None
    start = max(left[0], right[0])
    end = min(left[-1], right[-1])
    if start > end:
        return None
    return start, end


def _limit_to_period(item, start, end):
    filtered = item["filtered"]
    selected = filtered["year"].between(start, end)
    percentages = filtered.loc[selected, "percentage_change_inx"].dropna()
    stats = _statistics(percentages) if not percentages.empty else None
    return {
        **item,
        "percentages": percentages,
        "stats": stats,
    }


def _aligned_countries(first, second):
    window = _shared_period(first, second)
    if window is None:
        return None
    start, end = window
    limited = (
        _limit_to_period(first, start, end),
        _limit_to_period(second, start, end),
    )
    if limited[0]["stats"] is None or limited[1]["stats"] is None:
        return None
    return limited


def _available_years_text(category_label, first, second):
    sentences = []
    for item in (first, second):
        years = _observed_years(item)
        if not years:
            sentences.append(
                f"За {category_label} в {item['label']} няма налични години."
            )
            continue
        count = len(years)
        word = "година" if count == 1 else "години"
        if years[0] == years[-1]:
            span = f"{years[0]} г."
        else:
            span = f"от {years[0]} г. до {years[-1]} г."
        sentences.append(
            f"За {category_label} в {item['label']} "
            f"са налични {count} {word} ({span})."
        )
    return "\n\n".join(sentences)


def _periods_can_be_aligned(first, second):
    window = _shared_period(first, second)
    if window is None:
        return False
    start, end = window
    for item in (first, second):
        years = _observed_years(item)
        if years[0] != start or years[-1] != end:
            return True
    return False


def _percent_caption(
    category_label, first, second, suggest_alignment, periods_aligned=False,
):
    parts = [
        "Стълбовидните диаграми представят сравнителен анализ на "
        f"{first['label']} и {second['label']} "
        f"за {category_label} "
        "въз основа на осем статистически показателя, изчислени от "
        "годишните процентни изменения на индекса.",
        _available_years_text(category_label, first, second),
    ]
    if periods_aligned:
        parts.append(
            "В момента периодите са еднакви. За да изберете всички "
            "налични периоди, премахнете отметката „Еднакъв период“."
        )
    elif suggest_alignment and _periods_can_be_aligned(first, second):
        parts.append(
            "В момента периодите са различни. За да ги изравните, "
            "натиснете тикчето „Еднакъв период“."
        )
    return "\n\n".join(parts)


def _render_percentages(first, second):
    with st.container(key="wide_percent_charts"):
        render_grouped_mini_bar_chart(
            series=[
                _percent_values(first["stats"]),
                _percent_values(second["stats"]),
            ],
            labels=[level for _scenario, level in _PERCENT_PAIRS],
            series_names=[first["label"], second["label"]],
            series_colors=_COUNTRY_COLORS,
            value_size=26,
            height=520,
            joined=True,
            scale="linear",
            format_value=_percent_text,
            show_flags=True,
            show_legend=False,
            sublabels=[
                scenario_statistics[pair] for pair in _PERCENT_PAIRS
            ],
        )


def _render_totals(monthly_value, annual_value, first, second, periods):
    paths_a = _total_paths(monthly_value, first["stats"])
    paths_b = _total_paths(monthly_value, second["stats"])
    pairs = _scenario_pairs()
    labels = [level for _scenario, level in pairs]
    names = [first["label"], second["label"]]
    with st.container(key="wide_comparison_charts"):
        for period in periods:
            render_grouped_mini_bar_chart(
                series=[
                    _period_totals(paths_a, period, annual_value),
                    _period_totals(paths_b, period, annual_value),
                ],
                labels=labels,
                series_names=names,
                series_colors=_MONEY_COLORS,
                value_size=26,
                height=520,
                joined=True,
                focus_spread=True,
                show_legend=False,
                show_flags=True,
                sublabels=[scenario_statistics[pair] for pair in pairs],
            )


def render_results():
    context = load_context()
    df = context.df
    description_df = context.description_df
    coicop_details = context.coicop_details
    country_dropdown_labels = context.country_dropdown_labels
    coicop_labels = context.coicop_labels

    shown = st.session_state.get("shown_selection_003")
    if not (
        st.session_state.get("results_visible_003")
        and isinstance(shown, dict)
    ):
        return

    selected_country = shown["country"]
    selected_country_b = shown["country_b"]
    selected_coicop = shown["coicop"]
    entered_value = shown["entered_value"]
    details = coicop_details.loc[selected_coicop]
    category_label = category_sentence_label(details)
    first_country = country_dropdown_labels[selected_country]
    second_country = country_dropdown_labels[selected_country_b]
    first = _prepare_country(
        df, selected_country, selected_coicop, first_country, category_label,
    )
    second = _prepare_country(
        df, selected_country_b, selected_coicop, second_country, category_label,
    )
    if first["stats"] is not None or second["stats"] is not None:
        align_periods = bool(
            st.session_state.get("analysis_003_align_periods", False)
        )
        aligned = _aligned_countries(first, second) if align_periods else None
        compared_first, compared_second = aligned or (first, second)
        caption = _percent_caption(
            category_label,
            compared_first,
            compared_second,
            suggest_alignment=not align_periods,
            periods_aligned=aligned is not None,
        )
        lead = "Стълбовидните диаграми представят"
        st.caption(caption.replace(lead, f"**{lead}**", 1))
        st.checkbox(
            "Еднакъв период",
            key="analysis_003_align_periods",
        )
        if align_periods and aligned is None:
            st.caption(
                "Периодите не се застъпват. "
                "Всяка държава остава със собствените си години."
            )
        _render_percentages(compared_first, compared_second)
        show_scenarios = st.checkbox(
            "Таблица със сценариите",
            key="analysis_003_show_scenario_table",
        )
        if show_scenarios:
            render_scenario_comparison(
                _paired_overview_rows(
                    compared_first["stats"], compared_second["stats"],
                ),
                first_country,
                second_country,
            )

        input_text = entered_value.strip()
        if not input_text:
            st.info(
                "Въведете месечна стойност, за да видите "
                "30-годишната сценарна проекция."
            )
        else:
            normalized_input = input_text.replace(" ", "").replace(",", ".")
            try:
                monthly_value = float(normalized_input)
            except ValueError:
                monthly_value = None

            if (
                monthly_value is None
                or not isfinite(monthly_value)
                or monthly_value <= 0
            ):
                st.error("Въведете валидно положително число.")
            elif monthly_value > 1_000_000_000:
                st.error("Стойността не може да е над 1 милиард.")
            else:
                annual_value = monthly_value * 12
                if (
                    st.session_state.get("projection_section_view_003")
                    == "📊 Годишна промяна"
                ):
                    st.session_state["projection_section_view_003"] = (
                        "📈 Месечен / годишен разход"
                    )
                st.caption(
                    "**Сравнение на разход на пари по години** въз основа на осем "
                    "статистически показателя, изчислени от годишните процентни "
                    "изменения на индекса. Всяка следваща година умножава "
                    "точната сума от предишната по осемте статистически "
                    "показателя, изчислени от годишните процентни изменения "
                    "на индекса.\n\n"
                    "Въведена сума x процент x процент…..x процент\n\n"
                    "1 200 × 1,05 × 1,05 × … × 1,05."
                )
                projection_section = st.radio(
                    "Разходи във времето",
                    options=[
                        "📈 Месечен / годишен разход",
                        "💰 Общ разход по периоди",
                    ],
                    horizontal=True,
                    key="projection_section_view_003",
                    label_visibility="collapsed",
                )
                if projection_section == "📈 Месечен / годишен разход":
                    st.caption(
                        "„📈 Месечен / годишен разход“ показва колко би бил "
                        "разходът в една избрана бъдеща година, не сборът за "
                        "всички години дотогава. По подразбиране стълбовете "
                        "са месечни.\n\n"
                        "Въведената сума се умножава всяка година по "
                        "коефициента на съответното ниво.\n\n"
                        "Тикчето „Годишен разход“ сменя същите стълбове на "
                        "годишна сума: месечната, умножена по 12, със същото "
                        "натрупване."
                    )
                elif projection_section == "💰 Общ разход по периоди":
                    st.caption(
                        "„💰 Общ разход по периоди“ показва колко бихте "
                        "платили общо за избрания брой години. Стълбът е "
                        "сбор от годишните суми.\n\n"
                        "Първата година е въведената месечна сума, умножена "
                        "по 12, още без поскъпване. Всяка следваща година в "
                        "сбора е точната сума от предишната, умножена по "
                        "коефициента на нивото."
                    )
                if projection_section == "📈 Месечен / годишен разход":
                    show_yearly = bool(
                        st.session_state.get("projection_show_yearly_003", False)
                    )
                    expense_lead = (
                        "Колко ще плащате на година"
                        if show_yearly
                        else "Колко ще плащате на месец"
                    )
                    show_expense_heading(
                        expense_lead,
                        category_label,
                        first_country,
                        second_country,
                        _years_ahead_text(_selected_projection_year()),
                    )
                    st.checkbox(
                        "Годишен разход",
                        key="projection_show_yearly_003",
                    )
                    _render_comparison(
                        monthly_value,
                        compared_first,
                        compared_second,
                        show_yearly,
                        (_selected_projection_year(),),
                    )
                    _show_projection_year_slider()
                elif projection_section == "💰 Общ разход по периоди":
                    show_expense_heading(
                        "Колко ще сте платили общо",
                        category_label,
                        first_country,
                        second_country,
                        _period_span_text(_selected_projection_year()),
                    )
                    _render_totals(
                        monthly_value,
                        annual_value,
                        compared_first,
                        compared_second,
                        (_selected_projection_year(),),
                    )
                    _show_projection_year_slider()

    sourced = [
        (suffix, item)
        for suffix, item in (("_003_a", first), ("_003_b", second))
        if not item["filtered"].empty
    ]
    if sourced:
        st.divider()
        show_sources = st.checkbox(
            "💡 Източници и методика",
            key="show_sources_method_003",
        )
        if show_sources:
            for suffix, item in sourced:
                render_history(
                    item["filtered"],
                    item["percentages"],
                    coicop_labels,
                    selected_coicop,
                    country_dropdown_labels,
                    item["country"],
                    key_suffix=suffix,
                    series_label=item["label"],
                )
            render_description(
                description_df,
                selected_coicop,
                details,
                key_suffix="_003",
                series_label=category_label,
            )


def render():
    render_controls()
    render_results()
