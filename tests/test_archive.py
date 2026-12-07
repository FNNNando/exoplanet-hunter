# NOTES TO SELF: these test archive.py the file that talks to NASA.
# I don't want to really call NASA, so I swap out httpx's "get" with a
# fake one that just remembers what it was asked and gives back fake data.
import asyncio

import httpx

from hunter import archive


# A pretend response. archive.py only calls two things on the response,
# raise_for_status() and json(), so the fake only needs those two.
class FakeNasaResponse:
    def raise_for_status(self):
        pass  # "no error", like NASA said everything was fine

    def json(self):
        return [{"pl_name": "Fake b"}]


# Replaces httpx's real get with a fake and returns a dictionary where
# I can look at what the code tried to send. monkeypatch is a pytest tool
# that swaps something temporarily and puts it back after the test.
def pretend_to_be_nasa(monkeypatch):
    what_was_sent = {}

    async def fake_get(self, url, params=None):
        what_was_sent["url"] = url
        what_was_sent["params"] = params
        return FakeNasaResponse()

    monkeypatch.setattr(httpx.AsyncClient, "get", fake_get)
    return what_was_sent


def test_fetch_planets_asks_nasa_the_right_question(monkeypatch):
    what_was_sent = pretend_to_be_nasa(monkeypatch)

    # fetch_planets is async, so I use asyncio.run() to run it from a
    # normal test function.
    planets = asyncio.run(archive.fetch_planets(5))

    assert planets == [{"pl_name": "Fake b"}]
    assert what_was_sent["url"] == archive.NASA_URL
    assert "top 5" in what_was_sent["params"]["query"]
    assert "pscomppars" in what_was_sent["params"]["query"]
    assert what_was_sent["params"]["format"] == "json"


def test_fetch_plot_points_only_asks_for_positive_values(monkeypatch):
    what_was_sent = pretend_to_be_nasa(monkeypatch)

    asyncio.run(archive.fetch_plot_points())

    # The log axes can't show zero or negative numbers, so the question
    # to NASA has to filter those out.
    query = what_was_sent["params"]["query"]
    assert "pl_rade > 0" in query
    assert "pl_orbper > 0" in query