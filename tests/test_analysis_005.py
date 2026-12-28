"""Analysis 005 ranks countries for one category and year."""

import pandas as pd

from analyses.analysis_005.chart import ranking_svg
from analyses.analysis_005.ui import country_ranking, years_for_category
from core.registry import discover_analyses, load_analysis


def test_analysis_005_is_available():
    found = [item for item in discover_analyses() if item.id == "005"]
    assert len(found) == 1
    assert found[0].title == "Подредба на държавите"
    assert found[0].visible is True
    controls, results = load_analysis(found[0])
    assert callable(controls)
    assert callable(results)


def _frame():
    return pd.DataFrame({
        "country": ["Austria", "Bulgaria", "Austria", "Albania", "Austria"],
        "coicop18": ["CP01", "CP01", "CP01", "CP01", "CP02"],
        "year": [2024, 2024, 2023, 2024, 2024],
        "percentage_change_inx": [2.7, 4.1, 9.0, None, 1.2],
    })


def test_years_follow_the_selected_category():
    assert years_for_category(_frame(), "CP01") == [2023, 2024]
    assert years_for_category(_frame(), "CP02") == [2024]


def test_ranking_keeps_one_year_and_sorts_highest_first():
    labels = {
        "Austria": "Австрия",
        "Bulgaria": "България",
        "Albania": "Албания",
    }
    ranking = country_ranking(_frame(), "CP01", 2024, labels)
    assert list(ranking["Държава"]) == ["България", "Австрия"]
    assert list(ranking["Процент"]) == [4.1, 2.7]


def test_ranking_chart_is_horizontal_svg_with_the_highest_country_first():
    svg = ranking_svg(
        ["🇹🇷 Турция", "🇨🇭 Швейцария"],
        [33.1, -0.8],
        theme="light",
    )
    assert svg.startswith("<svg")
    assert "33,10%" in svg
    assert "-0,80%" in svg
    assert 'class="rank" x="4"' in svg
    assert svg.count('class="name" x="40"') == 2
    assert "Турция" in svg
    assert "Швейцария" in svg
    first = svg.index("Турция")
    second = svg.index("Швейцария")
    assert first < second
    bars = []
    for chunk in svg.split("<rect ")[1:]:
        width = float(chunk.split('width="', 1)[1].split('"', 1)[0])
        y = float(chunk.split('y="', 1)[1].split('"', 1)[0])
        bars.append((y, width))
    assert bars[0][0] < bars[1][0]
    assert bars[0][1] > bars[1][1]

