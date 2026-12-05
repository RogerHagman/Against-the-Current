"""The weather: each sea's climate, spells of wind, gusts, and what the wind asks of a ship's rig.

The numbers are data, in data/weather.toml, which explains them.
"""
from dataclasses import dataclass
from math import atan2, degrees, exp, radians, sin, sqrt

from pygame import Vector2

from gamedata import load

WEATHER = load("weather")
SCALE = tuple((float(limit), name) for limit, name in WEATHER["scale"])
SPELLS = WEATHER["spells"]
SAIL = WEATHER["sail"]
HARBOUR = WEATHER["harbour"]
GALE = SPELLS["gale"][0]  # from this strength the wind is a gale
STORM = SPELLS["storm"][0]  # and from this, a storm
STRONG = SPELLS["strongest"]  # the strongest ordinary wind


@dataclass(frozen=True)
class Climate:
    bearing: float  # compass bearing the prevailing wind blows from
    spread: float
    strength: float
    variability: float
    gusts: float
    gales: float
    storms: float


CLIMATES = {key: Climate(float(sea["from"]), float(sea["spread"]), float(sea["strength"]), float(sea["variability"]),
                         float(sea["gusts"]), float(sea["gales"]), float(sea["storms"]))
            for key, sea in WEATHER["seas"].items()}


CARDINALS = ("E", "SE", "S", "SW", "W", "NW", "N", "NE")


def compass(vector):
    """The point of the compass a chart vector points to (the chart is north-up, y down)."""
    return CARDINALS[round(degrees(atan2(vector.y, vector.x)) / 45) % len(CARDINALS)]


def name_for(strength):
    return next(name for limit, name in SCALE if strength < limit)


def blowing_from(bearing, strength):
    """The wind vector, pointing the way it blows, for a wind from this compass bearing.
    The chart is north-up with y down, so bearing b blows toward game angle b + 90."""
    return Vector2(1, 0).rotate(bearing + 90) * strength


def new_spell(random, climate):
    """The wind a new spell brings, and how many hours it holds."""
    roll = random.random()
    if roll < climate.storms:
        strength, hours = random.uniform(*SPELLS["storm"]), random.uniform(*SPELLS["storm_hours"])
    elif roll < climate.storms + climate.gales:
        strength, hours = random.uniform(*SPELLS["gale"]), random.uniform(*SPELLS["gale_hours"])
    else:
        strength = climate.strength * exp(random.gauss(0, climate.variability))
        strength = min(STRONG, max(SPELLS["lightest"], strength))
        hours = random.uniform(*SPELLS["hours"])
    bearing = climate.bearing + random.gauss(0, climate.spread)
    return blowing_from(bearing, strength), hours


def ease(wind, goal, hours):
    """The wind after veering or backing and freshening or easing toward the spell's for some hours."""
    share = 1 - (1 - SPELLS["ease"]) ** hours
    strength = wind.length() + (goal.length() - wind.length()) * share
    if not wind.length_squared():
        return goal.normalize() * strength if goal.length_squared() else Vector2()
    if not goal.length_squared():
        return wind.normalize() * strength
    turn = wind.angle_to(goal)
    turn = (turn + 180) % 360 - 180
    step = max(-SPELLS["turn"] * hours, min(SPELLS["turn"] * hours, turn * share))
    return wind.normalize().rotate(step) * strength


def gust(random, gust, climate, hours):
    """The gust, a share of the wind's strength, wandering round nothing (an Ornstein-Uhlenbeck walk)."""
    pace = SPELLS["gust_hours"]
    decay = exp(-hours / pace)
    return gust * decay + random.gauss(0, climate.gusts * sqrt(1 - decay * decay))


def heel(point):
    """How hard the wind heels her on this point of sail: 1 abeam, 0.5 running."""
    return 0.5 + 0.5 * sin(radians(min(180.0, point)))


def press(wind, carries, spread, point, drawing, handling):
    """How hard the wind leans on her rig, against what she can carry (see data/weather.toml)."""
    if not carries or not spread:
        return 0.0
    luff = 0.3 + 0.7 * min(1.0, drawing / 0.2)
    return (wind / carries) ** 2 * spread * heel(point) * luff / max(0.05, handling)


def overpressed_drive(pressure):
    """Share of her drive an overpressed ship keeps."""
    return 1.0 if pressure <= 1 else pressure ** -SAIL["overpressed_drive"]


def windage(wind, spread):
    """The wind's bodily shove on hull and rigging, per unit of wind vector."""
    share = SAIL["windage_bare"] + (1 - SAIL["windage_bare"]) * spread
    beyond = max(0.0, wind - STRONG)
    return SAIL["windage"] * share * (1 + SAIL["storm_windage"] * beyond)


def keel_grip(wind, grip):
    """How hard her keel holds against leeway: storm seas knock her off it."""
    return grip / (1 + SAIL["storm_leeway"] * max(0.0, wind - STRONG))


def windward(point, drawing):
    """How hard working to windward is, from 0 off the wind to 1 hard on it (only while her sails draw)."""
    if drawing <= 0:
        return 0.0
    return max(0.0, min(1.0, (point - SAIL["windward_from"]) / 20))


def strength_band(strength):
    """Which of the bands the log speaks of the wind is in: 0 easy, 1 fresh, 2 strong, 3 gale, 4 storm."""
    return sum(strength >= limit for limit in BANDS)


# Where the log's bands begin: past a moderate breeze, past a fresh one, a gale, a storm.
BANDS = (dict((name, limit) for limit, name in SCALE)["Moderate breeze"],
         dict((name, limit) for limit, name in SCALE)["Fresh breeze"], GALE, STORM)
