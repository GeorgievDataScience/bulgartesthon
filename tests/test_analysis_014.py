"""Analysis 014 ranks divisions for one country and year."""

import pandas as pd

from analyses.analysis_014.chart import division_svg
from analyses.analysis_014.ui import division_ranking, years_for_country
from core.registry import discover_analyses, load_analysis


def test_analysis_014_is_available():
    found = [item for item in discover_analyses() if item.id == "014"]
    assert len(found) == 1
    assert found[0].title == "Дивизии по държава"
    assert found[0].visible is True
    controls, results = load_analysis(found[0])
    assert callable(controls)
    assert callable(results)


def _frame():
    return pd.DataFrame({
        "country": ["Austria", "Austria", "Austria", "Bulgaria", "Austria", "Austria"],
        "coicop18": ["CP01", "CP02", "CP03", "CP01", "CP01", "CP011"],
        "coicop_names_bg": [
            "Храни",
            "Алкохол",
            "Облекло",
            "Храни",
            "Храни",
            "Храни продукти",
        ],
        "division code": ["CP01", "CP02", "CP03", "CP01", "CP01", "CP01"],
        "group_icon": [None, None, None, None, None, "🥘"],
        "year": [2024, 2024, 2024, 2024, 2023, 2024],
        "percentage_change_inx": [2.7, 4.1, None, 9.0, 1.2, 3.0],
    })


def test_years_follow_the_selected_country():
    assert years_for_country(_frame(), "Austria") == [2023, 2024]
    assert years_for_country(_frame(), "Bulgaria") == [2024]


def test_ranking_keeps_one_country_year_and_sorts_highest_first():
    ranking = division_ranking(_frame(), "Austria", 2024)
    assert list(ranking["Код"]) == ["CP02", "CP01"]
    assert list(ranking["Дивизия"]) == ["Алкохол", "🥘 Храни"]
    assert list(ranking["Процент"]) == [4.1, 2.7]


def test_division_chart_is_horizontal_svg_with_the_highest_division_first():
    svg = division_svg(
        ["🚗 Транспорт", "💊 Здравеопазване"],
        [8.4, -4.3],
        ["CP07", "CP06"],
        theme="light",
    )
    assert svg.startswith("<svg")
    assert "8,40%" in svg
    assert "-4,30%" in svg
    assert 'class="rank" x="4"' in svg
    assert "CP07" in svg
    assert "CP06" in svg
    assert ">1.</text>" not in svg
    assert "🚗 Транспорт" in svg
    assert "💊 Здравеопазване" in svg
    first = svg.index("CP07")
    second = svg.index("CP06")
    assert first < second
    bars = []
    for chunk in svg.split("<rect ")[1:]:
        width = float(chunk.split('width="', 1)[1].split('"', 1)[0])
        y = float(chunk.split('y="', 1)[1].split('"', 1)[0])
        bars.append((y, width))
    assert bars[0][0] < bars[1][0]
    assert bars[0][1] > bars[1][1]
