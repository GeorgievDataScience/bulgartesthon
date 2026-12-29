"""Analyses 010 and 013 and their SVG drawings."""

import pandas as pd

from analyses.analysis_010.ui import heatmap_table
from analyses.analysis_013.ui import treemap_items
from core.registry import discover_analyses, load_analysis
from shared.svg_charts import heatmap_svg, treemap_svg
from shared.svg_kit import (
    default_heat_intervals,
    heat_interval_color,
    heat_missing_color,
    wrap_label,
)

_TITLES = {
    "010": "Топлинна карта",
    "013": "Дървовидна карта",
}


def test_kept_analyses_are_registered_after_005():
    found = {item.id: item for item in discover_analyses()}
    assert list(found) == ["001", "002", "003", "004", "005", "010", "013", "014", "015", "016"]
    for analysis_id, title in _TITLES.items():
        assert found[analysis_id].title == title
        assert found[analysis_id].visible is True
        controls, results = load_analysis(found[analysis_id])
        assert callable(controls)
        assert callable(results)


def test_heatmap_and_treemap_are_svg():
    heat = heatmap_svg(
        ["🇧🇬 България", "🇦🇹 Австрия"],
        [2023, 2024],
        [[2.0, 3.0], [1.0, None]],
        theme="light",
    )
    assert heat.startswith("<svg")
    assert "България" in heat
    assert "Легенда" in heat
    wrapped = heatmap_svg(
        ["🇬🇧 Обединеното кралство"],
        [2024],
        [[1.0]],
        theme="light",
    )
    assert wrap_label("🇬🇧 Обединеното кралство", 22) == ["🇬🇧 Обединеното", "кралство"]
    assert "Обединеното" in wrapped
    assert "кралство" in wrapped
    assert "…" not in wrapped
    assert 'class="heat-text"' in wrapped
    assert 'class="heat-tile"' in wrapped
    assert ".heat-tile{fill:#FFFFFF" in wrapped
    assert ".heat-text{fill:#000000}" in wrapped
    country = heatmap_svg(
        ["🇬🇧 Обединеното кралство", "🇧🇬 България"],
        [2024, 2025],
        [[1.0, 2.0], [0.5, 1.5]],
        theme="light",
        left=196,
        label_limit=28,
        font_size=12.0,
    )
    assert "Обединеното кралство" in country
    assert 'font-size="12.0"' in country
    assert "…" not in country
    assert "няма данни" in heat
    assert heat_interval_color(-10) == "#0D9488"
    assert heat_interval_color(-5) == "#1D4ED8"
    assert heat_interval_color(-2) == "#3B82F6"
    assert heat_interval_color(-1.9) == "#BFDBFE"
    assert heat_interval_color(0) == "#9CA3AF"
    assert heat_interval_color(0) != heat_missing_color("light")
    assert heat_interval_color(0) != heat_missing_color("dark")
    assert heat_interval_color(1.9) == "#FDE68A"
    assert heat_interval_color(2) == "#F97316"
    assert heat_interval_color(5) == "#DC2626"
    assert heat_interval_color(10) == "#C026D3"
    assert heat_missing_color("light") in heat
    assert "#FDE68A" in heat
    assert "#F97316" in heat
    assert "#C026D3" in heat
    assert "под −10%" in heat
    assert "над +10%" in heat
    custom = list(default_heat_intervals(8))
    custom[4] = (0.0, 10.0)
    assert heat_interval_color(7, custom) == "#FDE68A"
    assert heat_interval_color(10, custom) == "#FDE68A"
    assert heat_interval_color(0, custom) == "#9CA3AF"
    assert heat_interval_color(12, custom) == "#C026D3"
    custom_heat = heatmap_svg(
        ["🇧🇬 България"],
        [2024],
        [[7.0]],
        theme="light",
        intervals=custom,
    )
    assert "0% до +10%" in custom_heat
    assert "#FDE68A" in custom_heat
    assert heat_interval_color(-6, count=4) == "#1D4ED8"
    assert heat_interval_color(-1, count=4) == "#BFDBFE"
    assert heat_interval_color(3, count=4) == "#F97316"
    assert heat_interval_color(8, count=4) == "#DC2626"
    assert heat_interval_color(-1, count=2) == "#3B82F6"
    assert heat_interval_color(1, count=2) == "#DC2626"
    assert heat_interval_color(0, count=2) == "#9CA3AF"
    four = heatmap_svg(["🇧🇬 България"], [2024], [[-6.0]], theme="light", count=4)
    assert "под −5%" in four
    assert "0%" in four
    assert "#1D4ED8" in four
    gapped = list(default_heat_intervals(8))
    gapped[0] = (-15.0, -10.0)
    assert heat_interval_color(-16, gapped) is None
    outside = heatmap_svg(
        ["🇧🇬 България"],
        [2024],
        [[-16.0]],
        theme="light",
        intervals=gapped,
    )
    assert "извън интервалите" in outside
    assert 'fill="#000000"' in outside
    assert 'stroke="#FFFFFF"' in outside
    assert heat_missing_color("light") in outside
    tree = treemap_svg(["Храни", "Транспорт"], [10, 4], [3.2, -0.4], theme="light")
    assert tree.startswith("<svg")
    assert "Храни" in tree


def _sample_frame():
    return pd.DataFrame({
        "country": ["Bulgaria", "Bulgaria", "Austria", "Bulgaria", "Bulgaria"],
        "coicop18": ["CP01", "CP01", "CP01", "CP011", "CP01"],
        "coicop_names_bg": ["Храни", "Храни", "Храни", "Храни продукти", "Храни"],
        "division code": ["CP01", "CP01", "CP01", "CP01", "CP01"],
        "year": [2023, 2024, 2024, 2024, 2022],
        "percentage_change_inx": [4.0, 2.5, 1.1, 3.0, None],
        "idx_value": [110.0, 113.0, 108.0, 120.0, 105.0],
        "group_icon": [None, None, None, "🥘", None],
        "class_icon": [None, None, None, "🌾", None],
    })


def test_helpers_keep_country_year_and_division_shapes():
    frame = _sample_frame()
    labels, years, matrix = heatmap_table(
        frame,
        "CP01",
        ["Austria", "Bulgaria"],
        {"Austria": "Австрия", "Bulgaria": "България"},
    )
    assert labels == ["Австрия", "България"]
    assert years == [2022, 2023, 2024]
    assert matrix[1][1] == 4.0
    tree_labels, sizes, _values = treemap_items(frame, "Bulgaria", 2024)
    assert "Храни" in tree_labels
    assert sizes[0] >= 1
