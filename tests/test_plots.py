# NOTES TO SELF: these check that plots.py makes a real PNG picture.
from hunter.plots import draw_period_radius_plot

# Every PNG file starts with these exact 8 bytes. It's like a signature
# that says "I'm a PNG". If the output starts with it, it's a real PNG.
PNG_START = b"\x89PNG\r\n\x1a\n"

# Three made-up planets with the same keys NASA's data has.
FAKE_POINTS = [
    {"pl_name": "Fake b", "pl_orbper": 3.5, "pl_rade": 12.0},
    {"pl_name": "Fake c", "pl_orbper": 40.0, "pl_rade": 2.1},
    {"pl_name": "Fake d", "pl_orbper": 400.0, "pl_rade": 1.0},
]


def test_plot_returns_a_png():
    png = draw_period_radius_plot(FAKE_POINTS)
    assert isinstance(png, bytes)
    assert png.startswith(PNG_START)


def test_plot_works_with_just_one_planet():
    png = draw_period_radius_plot(FAKE_POINTS[:1])
    assert png.startswith(PNG_START)