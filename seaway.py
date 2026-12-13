"""The sea state: how big the waves run where she is (data/weather.toml, [sea_state]).

The waves are raised by the wind over the open water upwind of her, its fetch. Under a weather shore the fetch
is short and the sea stays slight even in a fresh breeze; out in open water it builds to its full height; and
where the open water runs on past an ocean edge of the chart, the ocean's swell rolls in on top of it. A chart
edge that joins a neighbouring sea counts as more open water, without the swell.

Each ship rides easily up to a state of her own (her `seas` in data/ships.toml). In a rougher sea she is slower
and her crew tire faster; two states above her own the waves work her seams too, though they never wear her hull
past a leak's edge by themselves. A small ship in calm or slight water is in her element and a little quicker
than her size would say.
"""
from math import sqrt

from weather import WEATHER

SEA = WEATHER["sea_state"]
NAMES = tuple(SEA["names"])
EDGES = {"north": (0, -1), "south": (0, 1), "east": (1, 0), "west": (-1, 0)}


def fetch(chart, position, toward, reach):
    """The open water upwind of position, in tiles, up to reach: a march from her toward the way the wind comes
    from (toward, a unit vector) until it meets land. Returns (tiles, ocean): ocean is True when the open water
    runs past an ocean edge of the chart, where the swell comes in."""
    width, height = chart.size
    oceans = SEA["ocean"].get(chart.sea.key, ())
    x, y = position.x, position.y
    for step in range(1, int(reach) + 1):
        x, y = x + toward.x, y + toward.y
        ix, iy = int(x // 1), int(y // 1)
        if not (0 <= ix < width and 0 <= iy < height):
            side = ("west" if ix < 0 else "east") if not 0 <= ix < width else ("north" if iy < 0 else "south")
            return reach, side in oceans
        if chart.is_land(ix, iy):
            return step - 1, False
    return reach, False


def height(strength, fetched, reach, ocean):
    """How high the sea runs, in the units of [sea_state] `states`: the wind's strength, raised to its full height
    over a full fetch, and the ocean's swell on top where it comes in."""
    share = sqrt(min(1.0, fetched / reach)) if reach > 0 else 1.0
    return strength * (SEA["inshore"] + (1 - SEA["inshore"]) * share) + (SEA["swell"] if ocean else 0.0)


def state(rise):
    """The sea state for a height: 0 calm, 1 slight, 2 moderate, 3 rough, 4 very rough."""
    return sum(1 for limit in SEA["states"] if rise >= limit)


def excess(sea, vessel):
    """How many states the sea runs above what she rides easily."""
    return max(0, sea - vessel.seas)


def drive_factor(sea, vessel):
    """What the sea leaves of her drive: less in each state above her own, a little more for a small ship in
    calm or slight water."""
    over = excess(sea, vessel)
    if over:
        return max(0.3, 1 - SEA["drag"] * over)
    if vessel.seas <= SEA["small"] and sea <= 1:
        return 1 + SEA["inshore_gain"]
    return 1.0


def words(sea, vessel):
    """The sea in words, and how she takes it: ("Sea moderate", "easy for her") or ("Sea rough", "heavy for her")."""
    return f"Sea {NAMES[sea]}", ("heavy for her" if excess(sea, vessel) else
                                 "her element" if drive_factor(sea, vessel) > 1 else "easy for her")


def heavy_advice(vessel):
    """What the tooltip tells a captain whose ship is out in a sea too big for her."""
    return (f"She rides up to a {NAMES[vessel.seas]} sea easily; in this one she is slower and her crew tire "
            "faster, and two states above it the waves work her seams. Keep under the land, where the fetch is "
            "short, or sail a bigger ship for open water.")


def easy_words(vessel):
    """What the tooltip says when the sea is no trouble to her."""
    if vessel.seas <= SEA["small"]:
        return (f"She rides up to a {NAMES[vessel.seas]} sea easily, and in calm or slight water, close under the "
                "land, she is in her element and a little quicker.")
    return f"She rides up to a {NAMES[vessel.seas]} sea easily."
