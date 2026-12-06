# NOTES TO SELF: this file draws the graph. It takes the planet data and
# gives back a PNG picture as raw bytes, ready to send to the browser.
import io

# Figure is matplotlib's blank canvas. I'm using this instead of pyplot
# because pyplot keeps hidden global state and tries to open windows, which
# is a bad idea on a server that has lots of visitors at once.
from matplotlib.figure import Figure


def draw_period_radius_plot(points):
    # Each planet is a dictionary. I pull the period and radius out of every
    # one into two separate lists, because that's what scatter() wants.
    periods = [planet["pl_orbper"] for planet in points]
    radii = [planet["pl_rade"] for planet in points]

    # Make the blank canvas. figsize is the shape (width, height in inches)
    # and dpi is how sharp the picture is.
    fig = Figure(figsize=(9, 6), dpi=120)

    # "ax" is the actual graph area where the dots go.
    ax = fig.subplots()

    # One dot per planet. s=6 makes the dots small and alpha=0.35 makes them
    # see-through, so places where lots of planets overlap look darker.
    ax.scatter(periods, radii, s=6, alpha=0.35, label="Confirmed planets")

    # Two reference points so I can see where our own solar system fits.
    # Earth: 365.25 day orbit, radius 1 (the units are Earth radii).
    # Jupiter: about 4333 day orbit, radius about 11.2 Earth radii.
    # zorder=3 draws them on top of the planet dots.
    ax.scatter([365.25], [1.0], s=90, marker="*", color="green", label="Earth", zorder=3)
    ax.scatter([4332.6], [11.2], s=90, marker="*", color="orange", label="Jupiter", zorder=3)

    # Log scale on both axes, because the numbers cover a HUGE range.
    # On normal axes everything would be squished into one corner.
    ax.set_xscale("log")
    ax.set_yscale("log")

    ax.set_xlabel("Orbital period (days)")
    ax.set_ylabel("Planet radius (Earth radii)")

    # Putting the number of planets in the title also lets me check that
    # I got all the data and not just a piece of it.
    ax.set_title(f"Confirmed exoplanets: radius vs. orbital period ({len(points)} planets)")

    # Faint grid lines make it easier to read values off the log axes.
    ax.grid(True, which="both", alpha=0.2)
    ax.legend()

    # Save the picture into memory (a BytesIO is like a fake file that lives
    # in RAM) instead of onto the disk, then hand back the raw bytes.
    buffer = io.BytesIO()
    fig.savefig(buffer, format="png", bbox_inches="tight")
    return buffer.getvalue()

    