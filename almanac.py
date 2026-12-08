"""The calendar and the seasons: what day of the year it is, and how each sea's weather turns with them.

A voyage's days count from its first; the calendar sets that first day in the year. Each sea's climate
(weather.py) eases through the year from one season's height to the next: warmer in summer, colder and
stormier in winter. Each year the North Atlantic Oscillation bends the Atlantic seas' seasons one way or
the other, mostly in winter. The numbers are under [calendar], [seasons] and [nao] in data/weather.toml.
"""
from math import cos, pi, sin

from weather import WEATHER

CALENDAR = WEATHER["calendar"]
SEASONS = WEATHER["seasons"]
MONTHS = tuple((name, int(days)) for name, days in CALENDAR["months"])
YEAR = sum(days for _, days in MONTHS)
HEIGHTS = tuple((name, int(day)) for name, day in CALENDAR["seasons"])
NAO = WEATHER["nao"]
BANDS = ("hard", "cold", "ordinary", "mild", "wild")


def of_year(day):
    """The day of the year (0 is 1 January) of a voyage's day."""
    return (CALENDAR["start"] + day) % YEAR


def date(day, short=False):
    """A voyage's day as a date: "14 April", or short, "14 Apr"."""
    left = of_year(day)
    for name, days in MONTHS:
        if left < days:
            return f"{left + 1} {name[:3] if short else name}"
        left -= days
    raise AssertionError("the months don't fill the year")


def season(day):
    """The season a voyage's day falls in: the one whose height is nearest."""
    when = of_year(day)
    return min(HEIGHTS, key=lambda height: min(abs(when - height[1]), YEAR - abs(when - height[1])))[0]


def blend(day):
    """How the year stands between two seasons' heights: (index of the season before, index of the one
    after, how far toward the second, 0 to 1, eased)."""
    when = of_year(day)
    for index, (_, height) in enumerate(HEIGHTS):
        following = HEIGHTS[(index + 1) % len(HEIGHTS)][1]
        span = (following - height) % YEAR
        into = (when - height) % YEAR
        if into < span:
            share = into / span
            return index, (index + 1) % len(HEIGHTS), (1 - cos(share * pi)) / 2
    raise AssertionError("the seasons don't fill the year")


def seasonal(sea, day, what):
    """One of a sea's seasonal numbers ([seasons.<sea>] what) on a voyage's day, eased between heights."""
    values = SEASONS.get(sea, {}).get(what)
    if values is None:
        return 0.0 if what == "warmth" else 1.0
    before, after, share = blend(day)
    return values[before] + (values[after] - values[before]) * share


def eased(values, day):
    """A list of four numbers by season, [winter, spring, summer, autumn], on a day, eased between heights."""
    before, after, share = blend(day)
    return values[before] + (values[after] - values[before]) * share


def nao_year(day):
    """Which Atlantic year a voyage's day falls in: each begins on the draw day (1 October). The voyage's
    first months, before its first October, are year -1."""
    return (CALENDAR["start"] + day - NAO["draw_day"]) // YEAR


def nao_felt(index, day):
    """How strongly the year's index is felt on a day: all of it in winter, a fifth of it in summer."""
    return index * eased(NAO["seasons"], day)


def draw_nao(random, year, last):
    """The index of a new Atlantic year: leaning toward the last, on the decades' slow wave and the age's lean."""
    value = (NAO["carry"] * last + random.gauss(0, NAO["spread"])
             + NAO["wave"] * sin(2 * pi * year / NAO["wave_years"]) + NAO["lean"])
    return max(-NAO["limit"], min(NAO["limit"], value))


def band(index):
    """The winter an index makes: "hard", "cold", "ordinary", "mild" or "wild"."""
    return BANDS[sum(index >= bound for bound in NAO["bands"])]


def hardness(sea, index, day):
    """How hard a winter its markets feel in a sea today: positive when hard, negative when mild."""
    return -nao_felt(index, day) * NAO["seas"].get(sea, {}).get("market", 0.0)
