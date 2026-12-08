import asyncio
import time
from pathlib import Path

# FastAPI is a tool that turns Pythin functions into web addresses
from fastapi import FastAPI, HTTPException, Query, Response
from fastapi.responses import FileResponse
import httpx

# "from hunter import cache" loads my cache.py file, so I can call
# cache.get(...) and cache.put(...) below.
from hunter import cache
from hunter.archive import fetch_planets, fetch_plot_points
from hunter.plots import draw_period_radius_plot


# How many seconds I trust a saved answer before asking NASA again.
# 3600 seconds = 1 hour. The planet list barely changes, so that's fine.
CACHE_SECONDS = 3600

# Where my landing page file lives. __file__ is this main.py, .parent is the
# hunter folder it sits in, so this finds hunter/index.html no matter where
# I start the server from (my laptop, Docker, Render).
LANDING_PAGE = Path(__file__).parent / "index.html"

# This creates the app.

app = FastAPI(title="Exoplanet Hunter")

# This is a decorator. Basically when someone visits the site
# the address "/" runs the functions right below.


@app.get("/")
def show_landing_page():
    return FileResponse(LANDING_PAGE)


# This is the /planets page. "limit" comes from the address, like
# /planets?limit=5. Query(20, ge=1, le=100) means: default to 20, and it
# has to be between 1 and 100 (ge = greater or equal, le = less or equal).
# If someone goes outside that, FastAPI sends back a 422 error for me.
@app.get("/planets")
async def list_planets(limit: int = Query(20, ge=1, le=100)):
    # Start a stopwatch so I can tell how long this request takes.
    started = time.perf_counter()

    # The label for this exact question. Different limits get different
    # labels, otherwise asking for 5 and then 20 would wrongly give me
    # back the 5.
    key = f"planets:{limit}"

    # Step one: check the memory first.
    planets = cache.get(key)

    # True if I found a saved answer (a "hit"), False if not (a "miss").
    # I use "is not None" instead of just "if planets" because an empty
    # list is still a real answer and shouldn't count as a miss.
    from_cache = planets is not None

    # Step two: if it's a miss, ask NASA and save the answer for next time.
    # If NASA fails, I send back a 502 error (it means "the server behind me
    # broke") instead of letting my whole app crash.
    if not from_cache:
        try:
            planets = await fetch_planets(limit)
        except httpx.HTTPError:
            raise HTTPException(status_code=502, detail="Could not get data from NASA right now.")
        cache.put(key, planets, CACHE_SECONDS)

    # Stop the stopwatch. perf_counter gives seconds, so I multiply by 1000
    # to get milliseconds and round it to 1 decimal place.
    took_ms = round((time.perf_counter() - started) * 1000, 1)


    # Print HIT or MISS in the server terminal so I can see the cache working.
    print(f"planets limit={limit} -> {'HIT' if from_cache else 'MISS'} ({took_ms} ms)")


    # I send back whether it came from memory and how long it took, so I can
    # actually see the speedup. I'll use these numbers in the README later.
    return {
        "count": len(planets),
        "from_cache": from_cache,
        "took_ms": took_ms,
        "planets": planets,
    }


# This is the graph page. It works like /planets, except the answer is a
# picture (PNG bytes) and not a list of data.
@app.get("/plots/period-radius")
async def period_radius_plot():
    started = time.perf_counter()

    # There's only one version of this graph, so one label is enough.
    key = "plot:period-radius"

    # Check the memory for a finished picture first.
    png = cache.get(key)
    from_cache = png is not None

    if not from_cache:
        # Miss: get all the planet data from NASA...
        try:
            points = await fetch_plot_points()
        except httpx.HTTPError:
            raise HTTPException(status_code=502, detail="Could not get data from NASA right now.")

        # ...then draw the graph. to_thread runs the drawing on a separate
        # worker thread. Drawing takes a moment of pure computing, and if I
        # did it directly here it would freeze the whole server for everyone
        # else while it works.
        png = await asyncio.to_thread(draw_period_radius_plot, points)

        # Save the finished picture so the next visitor gets it instantly.
        cache.put(key, png, CACHE_SECONDS)

    took_ms = round((time.perf_counter() - started) * 1000, 1)
    print(f"plot period-radius -> {'HIT' if from_cache else 'MISS'} ({took_ms} ms)")

    # Response lets me send raw bytes. media_type="image/png" tells the
    # browser "this is a picture, draw it" instead of showing text.
    # The two X- headers are my own custom labels (the X- is the usual way to
    # mark a custom header). They carry hit/miss and timing info.
    return Response(
        content=png,
        media_type="image/png",
        headers={
            "X-Cache": "HIT" if from_cache else "MISS",
            "X-Took-Ms": str(took_ms),
        },
    )

