"""Fog and tidal races: the sea's hazards you read rather than feel coming (data/weather.toml, [fog] and [races]).

Fog lies in banks over the weather's zones (weather.zone_of). Each zone decides for each watch of [fog] `hours`
whether a bank lies on it, from chances of its own seeded by the zone and the watch, so the voyage's own chances
are never drawn on and nothing need be saved: the same bank lies in the same place whenever you come back to it.
Where zones meet, their fog is shared out as their wind is, so a bank has a soft edge. It is thickest at dawn,
burns off in the afternoon, and lifts as the wind rises.

A tidal race runs where the tide is squeezed past a headland: the half-day tide's stream (stronger at springs,
weaker at neaps) runs hardest twice a day, and around those hours, near springs, the race runs. Inside it the
water swirls round, flings her along the stream's way, and spins her head.
"""
from dataclasses import dataclass
from math import cos, pi, sin
from random import Random

from pygame import Vector2

import almanac
from weather import WEATHER, ZONES, corners

FOG = WEATHER["fog"]
RACES = WEATHER["races"]
TIDES = WEATHER["tides"]
# The fog's thickness through the day, as (hour, share) points eased between: thickest from the small hours to
# mid-morning, burnt off by the afternoon sun, gathering again after dusk.
DAILY = ((0, 0.85), (FOG["morning"][0], 1.0), (FOG["morning"][1], 1.0), (FOG["burn"][0], 0.55),
         (FOG["burn"][1], FOG["noon"]), (21, 0.7), (24, 0.85))


@dataclass(frozen=True)
class Race:
    name: str
    sea: str
    lon: float
    lat: float
    radius: float  # tiles
    bearing: float  # the way the flood runs, as a compass bearing
    swirl: float  # tiles an hour round it at its height
    fling: float  # tiles an hour along the stream
    phase: float  # hours its tide runs behind the first's

    @property
    def flood(self):
        """The way the flood runs, as a unit vector on the chart (y down, as the chart is drawn)."""
        return Vector2(sin(self.bearing * pi / 180), -cos(self.bearing * pi / 180))


PLACES = tuple(Race(**place) for place in RACES["places"])
SEA_SEEDS = {sea: index + 1 for index, sea in enumerate(sorted(FOG["chance"]))}  # a number for each foggy sea


# --- fog
def daily(hour):
    """The share of a bank's thickness that stands at this hour of the day."""
    hour %= 24
    for (start, low), (end, high) in zip(DAILY, DAILY[1:]):
        if start <= hour <= end:
            return low + (high - low) * (hour - start) / max(1e-9, end - start)
    return DAILY[-1][1]


def chance(sea, day):
    """The share of watches that bring a bank of fog to a zone of this sea on this day; 0 where none forms."""
    seasons = FOG["chance"].get(sea)
    return almanac.eased(seasons, day) if seasons else 0.0


def foggy(sea, watch, day):
    """Whether a watch brings fog weather to a sea: still, moist air over the water, when banks form."""
    return Random(hash((SEA_SEEDS.get(sea, 0), watch, 104729))).random() < chance(sea, day)


def bank(key, watch, sea, day):
    """How thick a bank lies on a zone in a watch: 0 for none, else 0.55 to 1. In fog weather most zones carry a
    bank ([fog] `spread`). Its own chances, from the zone and the watch (whole numbers only, so it is the same
    in every run of the game)."""
    if not foggy(sea, watch, day):
        return 0.0
    roll = Random(hash((key[0], key[1], watch, 7919)))
    lies, thickness = roll.random(), roll.random()
    return 0.55 + 0.45 * thickness if lies < FOG["spread"] else 0.0


def fog_at(sea, lon, lat, hours, strength):
    """The fog where a point lies at an hour of the voyage, in a wind of this strength: 0 clear to 1 thick."""
    day = int(hours // 24)
    if not FOG["chance"].get(sea) or strength >= FOG["calm"]:
        return 0.0
    watch, into = divmod(hours / FOG["hours"], 1)
    watch = int(watch)
    shift = max(0.0, (into - 0.8) / 0.2)  # over the watch's last fifth one bank gives way to the next
    shift = shift * shift * (3 - 2 * shift)
    lying = 0.0
    for key, share in corners(lon, lat):
        now = bank(key, watch, sea, day)
        later = bank(key, watch + 1, sea, day) if shift else now
        lying += share * (now + (later - now) * shift)
    wind = 1 - max(0.0, (strength - FOG["still"]) / (FOG["calm"] - FOG["still"]))
    return max(0.0, min(1.0, lying * daily(hours % 24) * wind))


def sight(fog):
    """How many tiles out you can see through fog this thick."""
    thinnest, thickest = FOG["sight"][1], FOG["sight"][0]
    if fog <= 0:
        return float("inf")
    return thinnest + (thickest - thinnest) * min(1.0, fog)


def named(fog):
    """What the sky is called under fog this thick, or None if it is too thin to name."""
    return "Fog" if fog >= FOG["fog"] else "Mist" if fog >= FOG["thick"] else None


# --- tidal races
def stream(hours, phase=0.0):
    """The tide's stream at an hour of the voyage, -1 to 1: positive while it floods, negative while it ebbs,
    strongest at springs, weakest (RACES `neap`) at neaps."""
    springs = 0.5 + 0.5 * cos(2 * pi * hours / (24 * RACES["springs"]))
    reach = RACES["neap"] + (1 - RACES["neap"]) * springs
    return sin(2 * pi * (hours - phase) / RACES["period"]) * reach


def running(race, hours):
    """How hard a race runs, 0 (slack, or not past `runs`) to 1 (the springs' strongest stream)."""
    flow = abs(stream(hours, race.phase))
    return max(0.0, (flow - RACES["runs"]) / (1 - RACES["runs"]))


def brewing(race, hours):
    """Whether a race is near running: its stream past `brewing`."""
    return abs(stream(hours, race.phase)) >= RACES["brewing"]


def push(race, centre, position, hours):
    """The water's push on a ship at position (tiles) by a race whose centre is at centre, in tiles an hour, and
    the share of its reach she is in (0 outside or slack, up to 1 at its heart)."""
    power = running(race, hours)
    if not power:
        return Vector2(), 0.0
    offset = position - centre
    depth = max(0.0, 1 - offset.length_squared() / race.radius ** 2)
    if not depth:
        return Vector2(), 0.0
    flow = race.flood * (1 if stream(hours, race.phase) > 0 else -1)
    round_it = Vector2(-offset.y, offset.x).normalize() if offset.length_squared() > 1e-6 else Vector2(flow)
    strength = (0.4 + 0.6 * power) * depth
    return (round_it * race.swirl + flow * race.fling) * strength, strength


# --- the tide's stream in open water ([tides])
def tidal(sea):
    return sea in TIDES


def tide(sea, hours):
    """The tide's stream in a tidal sea, in tiles an hour (y down), or a still Vector2 in a sea without tides."""
    entry = TIDES.get(sea)
    if not entry:
        return Vector2()
    bearing = entry["bearing"] * pi / 180
    return Vector2(sin(bearing), -cos(bearing)) * entry["speed"] * stream(hours, entry["phase"])


def turns_in(sea, hours):
    """Hours until the stream next goes slack and turns."""
    half = RACES["period"] / 2
    return half - (hours - TIDES[sea]["phase"]) % half


def height(sea, hours):
    """How high the tide stands, -1 at low water to 1 at high; 1 in a sea without tides (nothing ebbs away)."""
    if sea not in TIDES:
        return 1.0
    return -cos(2 * pi * (hours - TIDES[sea]["phase"]) / RACES["period"])
