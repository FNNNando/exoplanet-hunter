# NOTES TO SELF: these test cache.py by itself. No server, no NASA.
from hunter import cache


def test_get_returns_none_when_nothing_saved():
    # I never saved "planets:5", so it should say "nothing here" (None).
    assert cache.get("planets:5") is None


def test_get_returns_what_was_put():
    # Save something for 60 seconds, then ask for it back.
    cache.put("planets:5", ["fake planet"], 60)
    assert cache.get("planets:5") == ["fake planet"]


def test_different_keys_dont_mix():
    # Two labels, two answers. They shouldn't overwrite each other.
    cache.put("planets:5", "five", 60)
    cache.put("planets:6", "six", 60)
    assert cache.get("planets:5") == "five"
    assert cache.get("planets:6") == "six"


def test_expired_answer_counts_as_a_miss():
    # A lifetime of -1 seconds means it expired a second ago, so I don't
    # have to sit and wait for a real expiry in the test.
    cache.put("planets:5", ["old"], -1)
    assert cache.get("planets:5") is None


def test_empty_list_is_still_a_saved_answer():
    # This is the "is not None" thing from main.py. An empty list is a
    # real answer, so the cache should give it back (and not None).
    cache.put("planets:5", [], 60)
    assert cache.get("planets:5") == []