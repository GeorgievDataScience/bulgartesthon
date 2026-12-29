"""Analysis 015 draws a division heatmap for one country."""

import pandas as pd

from analyses.analysis_015.ui import DIVISIONS, heatmap_table, heatmap_years, years_for_country
from core.registry import discover_analyses, load_analysis
from shared.svg_charts import heatmap_svg


def test_analysis_015_is_available():
    found = [item for item in discover_analyses() if item.id == "015"]
    assert len(found) == 1
    assert found[0].title == "Топлинна карта на дивизиите"
    assert found[0].visible is True
    controls, results = load_analysis(found[0])
    assert callable(controls)
    assert callable(results)


def _frame():
    rows = []
    for code, name, year, value in (
        ("CP01", "Храни", 2023, 4.0),
        ("CP01", "Храни", 2024, 2.5),
        ("CP02", "Алкохол", 2024, None),
        ("CP13", "Лични грижи", 2024, -1.2),
        ("CP011", "Хляб", 2024, 9.0),
    ):
        rows.append({
            "country": "Bulgaria",
            "coicop18": code,
            "coicop_names_bg": name,
            "division code": code[:4],
            "group_icon": "🥘" if code == "CP011" else None,
            "year": year,
            "percentage_change_inx": value,
        })
    rows.append({
        "country": "Austria",
        "coicop18": "CP01",
        "coicop_names_bg": "Храни",
        "division code": "CP01",
        "group_icon": None,
        "year": 2024,
        "percentage_change_inx": 1.1,
    })
    return pd.DataFrame(rows)


def test_heatmap_keeps_thirteen_divisions_for_one_country():
    labels, years, matrix = heatmap_table(_frame(), "Bulgaria")
    assert years == [2023, 2024]
    assert heatmap_years(_frame()) == [2023, 2024]
    assert len(labels) == 13
    assert labels[0].startswith("🥘 CP01")
    assert "Храни" in labels[0]
    assert labels[-1].startswith("CP13")
    assert matrix[0] == [4.0, 2.5]
    assert matrix[1] == [None, None]
    assert matrix[12] == [None, -1.2]
    assert years_for_country(_frame(), "Austria") == [2024]
    austria_labels, austria_years, austria_matrix = heatmap_table(_frame(), "Austria")
    assert austria_years == [2023, 2024]
    assert austria_matrix[0] == [None, 1.1]
    assert austria_matrix != matrix
    assert austria_labels == labels
    assert DIVISIONS[0] == "CP01"
    assert DIVISIONS[-1] == "CP13"


def test_heatmap_keeps_white_cells_before_a_country_starts():
    labels, years, matrix = heatmap_table(_frame(), "Austria")
    assert years[0] == 2023
    assert matrix[0][0] is None
    svg = heatmap_svg(
        labels,
        years,
        matrix,
        theme="light",
        left=280,
        label_limit=80,
        font_size=7.0,
    )
    assert "2023" in svg
    assert "#F8FAFC" in svg


def test_division_heatmap_svg_uses_the_wider_labels():
    labels, years, matrix = heatmap_table(_frame(), "Bulgaria")
    svg = heatmap_svg(
        labels,
        years,
        matrix,
        theme="light",
        left=280,
        label_limit=80,
        font_size=7.0,
        alt="Топлинна карта на дивизиите по години",
    )
    assert svg.startswith("<svg")
    assert "CP01" in svg
    assert "Храни" in svg
    assert "2024" in svg
    assert "Легенда" in svg


def test_division_heatmap_svg_keeps_long_labels_on_one_line():
    long_label = "🍷 CP02 Алкохолни напитки, тютюневи изделия и наркотични вещества"
    svg = heatmap_svg(
        [long_label],
        [2024],
        [[1.0]],
        theme="light",
        left=280,
        label_limit=80,
        font_size=7.0,
        alt="Топлинна карта на дивизиите по години",
    )
    assert "Алкохолни напитки, тютюневи изделия и наркотични вещества" in svg
    assert "…" not in svg
    assert 'font-size="7.0"' in svg
    assert 'class="heat-text"' in svg
    assert 'class="heat-tile"' in svg
    assert ".heat-tile{fill:#FFFFFF" in svg
    assert ".heat-text{fill:#000000}" in svg
    assert "stroke:#000000" not in svg


def test_division_heatmap_cells_are_equal_squares():
    import re

    svg = heatmap_svg(
        [
            "👕 CP03 Облекло и обувки",
            "🍷 CP02 Алкохолни напитки, тютюневи изделия и наркотични вещества",
        ],
        [2023, 2024, 2025],
        [[1.0, 2.0, 3.0], [0.5, None, -1.0]],
        theme="light",
        left=280,
        label_limit=80,
        font_size=7.0,
    )
    cells = re.findall(
        r'<rect x="([\d.]+)" y="([\d.]+)" width="([\d.]+)" height="([\d.]+)"',
        svg,
    )
    squares = [(float(w), float(h)) for _x, _y, w, h in cells if w != "14" and float(w) < 700]
    assert squares
    assert all(width == height for width, height in squares)
    assert len(set(squares)) == 1
    assert "2023" in svg
    assert "2025" in svg
    assert 'viewBox="0 0 720 ' in svg


def test_division_heatmap_rows_stay_close_to_the_squares():
    from shared.svg_charts import _heatmap_layout

    labels = [
        "🛋️ CP05 Обзавеждане, домакинско оборудване и текуща поддръжка на дома",
        "👕 CP03 Облекло и обувки",
    ]
    years = list(range(1997, 2026))
    layout = _heatmap_layout(labels, years, 280, 80, 7.0)
    assert max(len(lines) for lines in layout["wrapped_labels"]) == 1
    assert layout["row_h"] - layout["cell_size"] <= 2.1
