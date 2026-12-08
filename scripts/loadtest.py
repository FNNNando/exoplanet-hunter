# This script pokes at my running server to measure how fast
# it is. It runs two experiments:
#   1. cold vs cached: ask for the same planets twice and compare the times
#   2. load test: lots of "visitors" hitting one cached page at the same time
# I run it against my LOCAL container, never the live Render link. That's
# shared free hosting, and my internet connection would muddy the numbers.
#
# How to run (the container has to already be running on port 8001):
#   python scripts/loadtest.py http://127.0.0.1:8001
import asyncio
import statistics
import sys
import time

import httpx

# How many "visitors" at once in each round, and how long each round lasts.
WORKER_LEVELS = [1, 10, 50]
SECONDS_PER_LEVEL = 10

# The two pages I hammer. limit=50 on purpose: the cold-vs-cached part uses
# limits 1 to 30, so limit=50 is still untouched when the load test starts.
LOAD_PATHS = ["/planets?limit=50", "/plots/period-radius"]


# Sends ONE request. Gives back how long it took (in milliseconds) and the
# response, or None if it failed. perf_counter is a stopwatch clock.
async def timed_get(client, url):
    start = time.perf_counter()
    try:
        response = await client.get(url)
    except httpx.HTTPError:
        response = None
    took_ms = (time.perf_counter() - start) * 1000
    return took_ms, response


# "p95" = 95% of requests were faster than this. I sort the times from
# fastest to slowest and pick the one that's 95% of the way along the list.
def percentile(sorted_times, p):
    index = min(len(sorted_times) - 1, int(len(sorted_times) * p / 100))
    return sorted_times[index]


# Experiment 1: how much does the cache actually help?
async def cold_vs_cached(base):
    cold_times = []
    cached_times = []
    async with httpx.AsyncClient(timeout=60) as client:
        # Every limit is a different cache label, so each one starts out
        # cold (never asked before). I ask twice: the first should be a
        # miss (goes to NASA) and the second a hit (from memory).
        for limit in range(1, 31):
            url = f"{base}/planets?limit={limit}"
            first_ms, first = await timed_get(client, url)
            second_ms, second = await timed_get(client, url)

            # Skip the pair if anything failed.
            if first is None or second is None:
                continue
            if first.status_code != 200 or second.status_code != 200:
                continue

            # Only count the pair if the server itself says the first was a
            # miss and the second was a hit (the from_cache value in the
            # reply). Otherwise I'd be comparing the wrong things.
            if first.json()["from_cache"] is False and second.json()["from_cache"] is True:
                cold_times.append(first_ms)
                cached_times.append(second_ms)

    print(f"Cold vs cached on /planets ({len(cold_times)} clean pairs out of 30)")
    if not cold_times:
        print("  No clean pairs. Restart the container and run again.")
        return
    print(f"  cold    median {statistics.median(cold_times):8.1f} ms  "
          f"(fastest {min(cold_times):.1f}, slowest {max(cold_times):.1f})")
    print(f"  cached  median {statistics.median(cached_times):8.1f} ms  "
          f"(fastest {min(cached_times):.1f}, slowest {max(cached_times):.1f})")
    ratio = statistics.median(cold_times) / statistics.median(cached_times)
    print(f"  cached was about {ratio:.0f}x faster at the median")


# One pretend visitor: keeps asking for the page over and over until time
# is up, and writes down how long each request took and if it worked.
async def visitor(client, url, stop_at, results):
    while time.perf_counter() < stop_at:
        took_ms, response = await timed_get(client, url)
        ok = response is not None and response.status_code == 200
        results.append((took_ms, ok))


# Experiment 2: many visitors at once on one page.
async def load_test(base, path):
    url = base + path

    # The first request fills the cache, so the rounds below measure the
    # CACHED speed. If the server was just started, this one is the cold one.
    async with httpx.AsyncClient(timeout=60) as client:
        first_ms, _ = await timed_get(client, url)
    print(f"\nLoad test on {path}")
    print(f"  first request: {first_ms:.0f} ms (cold if the server was just started)")
    print("  visitors | requests | errors | req/sec | p50 ms | p95 ms | p99 ms")

    for workers in WORKER_LEVELS:
        results = []
        # Let each visitor have its own connection to the server.
        limits = httpx.Limits(max_connections=workers, max_keepalive_connections=workers)
        async with httpx.AsyncClient(timeout=60, limits=limits) as client:
            started = time.perf_counter()
            stop_at = started + SECONDS_PER_LEVEL
            # gather starts all the visitors at the same time and waits for
            # every one of them to finish.
            await asyncio.gather(
                *(visitor(client, url, stop_at, results) for _ in range(workers))
            )
            elapsed = time.perf_counter() - started

        # Only the successful requests count for speed. Failures are counted
        # separately as errors.
        good_times = sorted(t for t, ok in results if ok)
        errors = sum(1 for t, ok in results if not ok)
        if not good_times:
            print(f"  {workers:>8} | every request failed")
            continue
        print(f"  {workers:>8} | {len(results):>8} | {errors:>6} | "
              f"{len(good_times) / elapsed:>7.0f} | {percentile(good_times, 50):>6.1f} | "
              f"{percentile(good_times, 95):>6.1f} | {percentile(good_times, 99):>6.1f}")


async def main():
    if len(sys.argv) < 2:
        print("Usage: python scripts/loadtest.py http://127.0.0.1:8001")
        return
    base = sys.argv[1].rstrip("/")
    await cold_vs_cached(base)
    for path in LOAD_PATHS:
        await load_test(base, path)


if __name__ == "__main__":
    asyncio.run(main())