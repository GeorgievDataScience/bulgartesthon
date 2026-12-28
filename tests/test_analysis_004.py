"""Analysis 004 compares two categories in one country."""

import pandas as pd

from analyses.analysis_002.scenarios import scenario_statistics
from analyses.analysis_004.ui import (
    _PERCENT_PAIRS,
    _aligned_categories,
    _available_years_text,
    _percent_caption,
    _period_span_text,
    _years_ahead_text,
    _percent_text,
    _percent_values,
    _shared_period,
)
from core.registry import discover_analyses, load_analysis


def test_analysis_004_is_available():
    found = [item for item in discover_analyses() if item.id == "004"]
    assert len(found) == 1
    assert found[0].title == "Сравнение на категории"
    assert found[0].visible is True
    controls, results = load_analysis(found[0])
    assert callable(controls)
    assert callable(results)


def test_percent_view_lists_all_eight_from_minimum_to_maximum():
    levels = [level for _scenario, level in _PERCENT_PAIRS]
    assert levels == [
        "Минимум",
        "Много ниско",
        "Ниско",
        "Типично",
        "Средно",
        "Високо",
        "Много високо",
        "Максимум",
    ]
    stats = {
        scenario_statistics[pair]: index
        for index, pair in enumerate(_PERCENT_PAIRS)
    }
    assert _percent_values(stats) == list(range(8))
    assert _percent_values(None) == [None] * 8
    assert _percent_text(-0.9) == "-0,90%"
    assert _percent_text(1.7) == "1,70%"


def test_percent_caption_counts_years_for_each_category():
    frame = pd.DataFrame({
        "year": [2018, 2019, 2020, 2021],
        "percentage_change_inx": [1.0, None, 3.0, 4.0],
    })
    first = {
        "label": "Храни",
        "filtered": frame,
        "percentages": frame["percentage_change_inx"].dropna(),
    }
    empty = frame.iloc[0:0]
    second = {
        "label": "Облекло",
        "filtered": empty,
        "percentages": empty["percentage_change_inx"],
    }
    text = _available_years_text("Австрия", first, second)
    assert text == (
        "За Храни в Австрия са налични 3 години (от 2018 г. до 2021 г.).\n\n"
        "За Облекло в Австрия няма налични години."
    )


def _category_item(label, years, values):
    frame = pd.DataFrame({
        "year": years,
        "percentage_change_inx": values,
    })
    return {
        "label": label,
        "filtered": frame,
        "percentages": frame["percentage_change_inx"].dropna(),
        "stats": None,
    }


def test_shared_period_starts_at_the_later_category():
    early = _category_item("Храни", [2005, 2014, 2025], [1.0, 2.0, 3.0])
    late = _category_item("Облекло", [2014, 2020, 2025], [4.0, 5.0, 6.0])
    assert _shared_period(early, late) == (2014, 2025)
    aligned = _aligned_categories(early, late)
    assert [int(year) for year in aligned[0]["filtered"].loc[
        aligned[0]["percentages"].index, "year"
    ]] == [2014, 2025]
    assert aligned[0]["stats"]["Минимум"] == 2.0
    assert aligned[1]["stats"]["Максимум"] == 6.0


def test_percent_caption_suggests_alignment_only_when_periods_differ():
    early = _category_item("Храни", [1997, 2017, 2025], [1.0, 2.0, 3.0])
    late = _category_item("Облекло", [2017, 2020, 2025], [4.0, 5.0, 6.0])
    same = _category_item("Облекло", [1997, 2010, 2025], [4.0, 5.0, 6.0])
    text = _percent_caption("Австрия", early, late, suggest_alignment=True)
    assert text.startswith(
        "Стълбовидните диаграми представят сравнителен анализ "
        "на Храни и Облекло в Австрия въз основа на осем "
        "статистически показателя, изчислени от "
        "годишните процентни изменения на индекса."
    )
    flagged = _category_item("🥘 Храни", [2017, 2025], [1.0, 2.0])
    named = _percent_caption(
        "🇧🇬 България", flagged, late, suggest_alignment=False,
    )
    assert named.startswith(
        "Стълбовидните диаграми представят сравнителен анализ "
        "на 🥘 Храни и Облекло в 🇧🇬 България"
    )
    assert (
        "За Храни в Австрия са налични 3 години (от 1997 г. до 2025 г.).\n\n"
        "За Облекло в Австрия са налични 3 години (от 2017 г. до 2025 г.)."
    ) in text
    assert "29" not in text
    assert "от 1997 г. до 2025 г." in text
    assert "от 2017 г. до 2025 г." in text
    assert "натиснете тикчето „Еднакъв период“." in text
    aligned = _percent_caption("Австрия", early, same, suggest_alignment=True)
    assert "Еднакъв период" not in aligned
    hidden = _percent_caption("Австрия", early, late, suggest_alignment=False)
    assert "Еднакъв период" not in hidden
    checked = _percent_caption(
        "Австрия", early, late, suggest_alignment=False, periods_aligned=True,
    )
    assert (
        "В момента периодите са еднакви. За да изберете всички "
        "налични периоди, премахнете отметката „Еднакъв период“."
    ) in checked
    assert "периодите са различни" not in checked


def test_heading_year_follows_the_slider():
    assert _years_ahead_text(1) == "след 1 година"
    assert _years_ahead_text(2) == "след 2 години"
    assert _years_ahead_text(21) == "след 21 години"
    assert _period_span_text(1) == "за 1 година"
    assert _period_span_text(7) == "за 7 години"
    assert _period_span_text(30) == "за 30 години"


def test_separate_periods_are_not_aligned():
    early = _category_item("Храни", [2005, 2014], [1.0, 2.0])
    late = _category_item("Облекло", [2020, 2025], [4.0, 5.0])
    assert _shared_period(early, late) is None
    assert _aligned_categories(early, late) is None
