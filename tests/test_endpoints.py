# NOTES TO SELF: these test the real web addresses (/planets, /plots/...)
# end to end, but with a fake NASA behind them.
# TestClient from FastAPI pretends to be a browser and talks to my app
# directly, so I don't need the server running for these.
import httpx
from fastapi.testclient import TestClient

from hunter.main import app

client = TestClient(app)

PNG_START = b"\x89PNG\r\n\x1a\n"

FAKE_PLANETS = [{"pl_name": "Fake b", "pl_rade": 1.0, "pl_orbper": 10.0}]
FAKE_POINTS = [
    {"pl_name": "Fake b", "pl_orbper": 3.5, "pl_rade": 12.0},
    {"pl_name": "Fake c", "pl_orbper": 40.0, "pl_rade": 2.1},
]


# Makes a fake fetch_planets that writes down every time it's called.
# "calls" is the list it writes into, so a test can check how many
# times NASA would have been bothered.
def make_fake_nasa(planets):
    calls = []

    async def fake_fetch_planets(limit):
        calls.append(limit)
        return planets

    return fake_fetch_planets, calls


def test_home_serves_the_landing_page():
    # "/" used to return a little JSON hello. Now it should be a real web
    # page, so I check the content type says HTML and the title is on it.
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers["content-type"]
    assert "Exoplanet Hunter" in response.text


def test_landing_page_has_no_leftover_placeholder():
    # Fails if I forgot to replace the placeholder with NASA's real sentence.
    response = client.get("/")
    assert "PASTE-NASA-SENTENCE" not in response.text

def test_second_planets_request_comes_from_cache(monkeypatch):
    fake, calls = make_fake_nasa(FAKE_PLANETS)
    # main.py did "from hunter.archive import fetch_planets", so the name
    # I have to swap out lives in hunter.main, not in hunter.archive.
    monkeypatch.setattr("hunter.main.fetch_planets", fake)

    first = client.get("/planets?limit=3").json()
    second = client.get("/planets?limit=3").json()

    assert first["from_cache"] is False
    assert second["from_cache"] is True
    # The important one: NASA was only asked once, even though I asked twice.
    assert calls == [3]


def test_different_limits_are_cached_separately(monkeypatch):
    fake, calls = make_fake_nasa(FAKE_PLANETS)
    monkeypatch.setattr("hunter.main.fetch_planets", fake)

    client.get("/planets?limit=3")
    client.get("/planets?limit=4")

    # Two different questions, so NASA should have been asked twice.
    assert calls == [3, 4]


def test_planets_returns_502_when_nasa_is_down(monkeypatch):
    async def broken_fetch(limit):
        raise httpx.HTTPError("NASA is down")

    monkeypatch.setattr("hunter.main.fetch_planets", broken_fetch)

    response = client.get("/planets?limit=3")
    assert response.status_code == 502


def test_limit_above_100_is_rejected():
    assert client.get("/planets?limit=500").status_code == 422


def test_limit_of_zero_is_rejected():
    assert client.get("/planets?limit=0").status_code == 422


def test_plot_endpoint_returns_png_then_uses_cache(monkeypatch):
    async def fake_points():
        return FAKE_POINTS

    monkeypatch.setattr("hunter.main.fetch_plot_points", fake_points)

    first = client.get("/plots/period-radius")
    second = client.get("/plots/period-radius")

    assert first.status_code == 200
    assert first.headers["content-type"] == "image/png"
    assert first.content.startswith(PNG_START)
    assert first.headers["x-cache"] == "MISS"
    assert second.headers["x-cache"] == "HIT"