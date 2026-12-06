# This file is the project's "memory".
# The idea: when I get an answer from NASA I save it here, so the next time
# someone asks the same thing I don't have to bother NASA again.
import time

# This is the memory itself. It's just a dictionary (labels -> stuff).
#   key = a label for the question that was asked, like "planets:5"
#   value = a pair of things: (when the answer expires, the answer itself)
# The underscore at the start is a Python habit meaning "private, only
# meant to be used inside this file". So I shouldn't touch it from other files.
_saved_answers = {}


def get(key):
    # Try to find the label in the memory. I use .get() because it gives
    # back None if the label isn't there, while _saved_answers[key] would
    # crash with an error.
    entry = _saved_answers.get(key)

    # None means I never saved anything under this label, so there's
    # nothing to give back.
    if entry is None:
        return None

    # The entry is a pair, so I split it into its two parts:
    # when it expires, and the actual answer.
    expires_at, answer = entry

    # Is the answer too old? time.monotonic() is a clock that only ever goes
    # forward (it ignores someone changing the computer's clock), so it's
    # safe for measuring how much time has passed. If we're past the expiry
    # time I delete the answer and act like I never had it, which means the
    # server will ask NASA again.
    if time.monotonic() > expires_at:
        del _saved_answers[key]
        return None

    # Still fresh, so hand back the saved answer.
    return answer


def put(key, answer, ttl_seconds):
    # Save an answer under a label. The expiry time is "right now + ttl_seconds".
    # (ttl = time to live = how long I'm willing to trust the answer.)
    _saved_answers[key] = (time.monotonic() + ttl_seconds, answer)