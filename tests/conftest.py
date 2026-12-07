# NOTES TO SELF: conftest.py is a special file pytest reads automatically.
# Stuff in here gets shared with every test file without me importing it.
import pytest

from hunter import cache


# A fixture is a bit of setup code that pytest runs for me. autouse=True
# means it runs before EVERY test without the tests asking for it.
# Why I need it: the cache is one dictionary that lives for the whole run.
# If one test saves something in it, the next test would find it and
# get confused. So I empty it before each test and again after.
@pytest.fixture(autouse=True)
def empty_the_cache():
    cache._saved_answers.clear()
    yield  # <- the test runs right here
    cache._saved_answers.clear()


