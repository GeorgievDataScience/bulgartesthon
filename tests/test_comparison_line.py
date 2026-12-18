"""Line charts for one scenario across the years."""

import base64
import re

from shared.comparison_line import build_comparison_line_html

COLORS = (("#4C8BF5", "#7AA7FF"), ("#F5A524", "#FFC14D"))
YEARS = list(range(1, 31))


def _svg(html):
    encoded = re.search(r"base64,([^\"]+)", html).group(1)
    return base64.b64decode(encoded).decode()


def _points(svg, series):
    match = re.search(rf'class="line s{series}" points="([^"]+)"', svg)
    return [tuple(float(part) for part in pair.split(",")) for pair in match.group(1).split()]


def test_growing_line_ends_higher_than_it_starts():
    html = build_comparison_line_html(
        YEARS,
        [[1000 + year * 20 for year in YEARS], [1100 + year * 40 for year in YEARS]],
        ["Австрия", "Албания"],
        COLORS,
        "Типично",
    )
    svg = _svg(html)
    austria = _points(svg, 0)
    albania = _points(svg, 1)
    assert austria[-1][1] < austria[0][1]
    assert albania[-1][1] < albania[0][1]
    assert albania[-1][1] < austria[-1][1]
    assert "Типично" in html
    assert "Австрия" in html and "Албания" in html
    assert ">30<" in svg


def test_falling_amount_ends_lower_on_the_chart():
    html = build_comparison_line_html(
        YEARS,
        [[1000 - year * 5 for year in YEARS], [900 - year for year in YEARS]],
        ["Австрия", "Албания"],
        COLORS,
        "Минимум",
    )
    svg = _svg(html)
    austria = _points(svg, 0)
    assert austria[-1][1] > austria[0][1]


def test_missing_country_draws_the_country_that_has_data():
    html = build_comparison_line_html(
        YEARS,
        [None, [500 + year for year in YEARS]],
        ["Австрия", "Албания"],
        COLORS,
        "Средно",
    )
    svg = _svg(html)
    assert 'class="line s0"' not in svg
    assert 'class="line s1"' in svg
    assert "Австрия няма" in html
