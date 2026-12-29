"""Analysis 016 colors the country heatmap relative to Bulgaria."""

import pandas as pd

from analyses.analysis_016.ui import (
    ANCHOR_COUNTRY,
    ZERO_LABEL,
    bulgaria_values_text,
    heatmap_table,
    relative_legend_labels,
)
from core.registry import discover_analyses, load_analysis
from shared.svg_charts import heatmap_svg
from shared.svg_kit import default_heat_intervals, heat_interval_color


def test_analysis_016_is_available():
    found = [item for item in discover_analyses() if item.id == "016"]
    assert len(found) == 1
    assert found[0].title == "Топлинна карта спрямо България"
    assert found[0].visible is True
    controls, results = load_analysis(found[0])
    assert callable(controls)
    assert callable(results)


def _frame():
    return pd.DataFrame({
        "country": ["Austria", "Bulgaria", "Austria", "Bulgaria", "Germany"],
        "coicop18": ["CP01", "CP01", "CP01", "CP01", "CP01"],
        "year": [2023, 2023, 2024, 2024, 2024],
        "percentage_change_inx": [4.0, 2.5, 1.0, 3.0, None],
    })


def test_heatmap_uses_bulgaria_as_the_zero_point():
    labels, years, matrix, bulgaria = heatmap_table(
        _frame(),
        "CP01",
        ["Austria", "Bulgaria", "Germany"],
        {"Austria": "Австрия", "Bulgaria": "България", "Germany": "Германия"},
    )
    assert ANCHOR_COUNTRY == "Bulgaria"
    assert labels == ["Австрия", "България", "Германия"]
    assert years == [2023, 2024]
    assert bulgaria == [2.5, 3.0]
    assert "2023 г.: 2,50%" in bulgaria_values_text(years, bulgaria)
    assert "2024 г.: 3,00%" in bulgaria_values_text(years, bulgaria)
    assert matrix[0] == [1.5, -2.0]
    assert matrix[1] == [0.0, 0.0]
    assert matrix[2] == [None, None]
    assert heat_interval_color(matrix[1][0]) == "#9CA3AF"
    assert heat_interval_color(matrix[0][0]) == "#FDE68A"
    assert heat_interval_color(matrix[0][1]) == "#3B82F6"


def test_heatmap_stays_empty_when_bulgaria_has_no_value():
    frame = _frame()
    frame.loc[frame["country"] == "Bulgaria", "percentage_change_inx"] = None
    _labels, years, matrix, bulgaria = heatmap_table(
        frame,
        "CP01",
        ["Austria", "Bulgaria"],
        {"Austria": "Австрия", "Bulgaria": "България"},
    )
    assert years == [2023, 2024]
    assert bulgaria == [None, None]
    assert "няма данни" in bulgaria_values_text(years, bulgaria)
    assert matrix[0] == [None, None]
    assert matrix[1] == [None, None]


def test_relative_intervals_are_offsets_from_bulgaria():
    labels = relative_legend_labels(default_heat_intervals(8), 8)
    assert labels[0] == "под България с над 10"
    assert labels[3] == "от 0 до 2 под България"
    assert labels[4] == "от 0 до 2 над България"
    assert labels[7] == "над България с над 10"
    custom = ((None, -1.0), (-1.0, 0.0), (0.0, 1.0), (1.0, None))
    custom_labels = relative_legend_labels(custom, 4)
    assert custom_labels[2] == "от 0 до 1 над България"


def test_relative_heatmap_legend_marks_bulgaria_as_gray():
    labels, years, matrix, _bulgaria = heatmap_table(
        _frame(),
        "CP01",
        ["Austria", "Bulgaria"],
        {"Austria": "Австрия", "Bulgaria": "България"},
    )
    svg = heatmap_svg(
        labels,
        years,
        matrix,
        theme="light",
        left=196,
        label_limit=28,
        font_size=12.0,
        zero_label=ZERO_LABEL,
        legend_labels=relative_legend_labels(default_heat_intervals(8), 8),
        alt="Топлинна карта спрямо България по държави и години",
    )
    assert svg.startswith("<svg")
    assert "България" in svg
    assert "като България" in svg
    assert "от 0 до 2 над България" in svg
    assert "Легенда" in svg
    assert ">0%</text>" not in svg
