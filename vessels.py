"""Vessel classes: what each ship carries, needs and costs, and how its rig takes the wind.

Each class shares its key with a shipyard type, which draws it. Sizes are game sizes: a bale
is a trading lot and a sailor stands for a handful of hands, so a markab's forty is a full crew.
"""
from dataclasses import dataclass

# How much of the wind's push a rig turns into drive, by the angle between the heading and the
# direction the wind blows toward: 0 is running dead before it, 180 is heading straight into it.
# Square sails love a following wind and cannot point high; the lateen's raked yard points
# highest; the battened lug sits in between.
POLARS = {
    "square": ((0, 1.0), (45, 0.98), (90, 0.72), (112, 0.34), (125, 0.0), (180, 0.0)),
    "lateen": ((0, 0.76), (45, 0.94), (90, 1.0), (120, 0.78), (140, 0.4), (155, 0.0), (180, 0.0)),
    "lug": ((0, 0.9), (45, 0.96), (90, 0.9), (120, 0.56), (140, 0.16), (150, 0.0), (180, 0.0)),
}
# A ship is never stopped by her sails, only slowed: shorten sail by reefing, and anchor to stop.
SAIL_SETTINGS = ("Close-reefed", "Two reefs", "One reef", "Full sail")
SAIL_SPREAD = (0.25, 0.5, 0.75, 1.0)  # share of the full sail area each setting shows to the wind
SAIL_HANDLING = 0.45  # share of the full sail area a full crew can reef or shake out in a second


@dataclass(frozen=True)
class VesselClass:
    key: str
    name: str
    blurb: str
    price: int
    cargo: int  # bales of trade goods
    stores: int  # units of each provision
    crew_min: int  # sailors needed to work her fully
    crew_max: int
    rig: str  # "paddle" for the raft, else a key of POLARS
    drive: float  # sail force per unit of wind at full sail on her best point
    turn: float  # share of the raft's turning rate
    strength: int  # how hard a shore strike must be to do the same harm as to the raft (100)
    repair_lumber: int  # lumber to make good a damaged hull
    full_way: float  # speed, in tiles per second, at which her wake is fullest

    @property
    def sails(self):
        return self.rig != "paddle"


RAFT = VesselClass("raft", "Castaway's raft", "Lashed logs, a mat sail and a paddle.", 0, 16, 18, 0, 0,
                   "paddle", 0.0, 1.0, 100, 1, 4.5)
SUNBUQ = VesselClass("sunbuq", "Sunbuq", "A small sewn boat with one lateen. Points high, carries little.",
                     3000, 32, 30, 3, 8, "lateen", 7.6, 0.85, 150, 1, 5.0)
JALBA = VesselClass("jalba", "Jalba", "The sewn pilgrim and cargo ship. Two mat squaresails; fast off the wind.",
                    9000, 60, 48, 8, 20, "square", 8.4, 0.7, 220, 2, 5.2)
MARKAB = VesselClass("markab", "Markab", "The Karimi merchants' great ship. A deep hold and a big crew to feed.",
                     20000, 120, 80, 18, 40, "square", 8.0, 0.55, 340, 3, 5.0)
BALINGER = VesselClass("balinger", "Balinger", "A light clinker coaster with one square sail and sweeps. Handy, "
                       "quick to answer the helm, carries little.", 3000, 32, 30, 3, 8, "square", 7.8, 0.9, 150, 1, 5.0)
COG = VesselClass("cog", "Cog", "The Hanse's high-sided carrier. One great square sail on a stout clinker hull.",
                  9000, 64, 48, 8, 20, "square", 8.2, 0.65, 260, 2, 5.0)
HULK = VesselClass("hulk", "Hulk", "The deep, round-hulled giant of the later Hanse. A vast hold; slow to turn.",
                   20000, 130, 80, 18, 40, "square", 7.8, 0.5, 360, 3, 4.8)
VESSELS = {vessel.key: vessel for vessel in (RAFT, SUNBUQ, JALBA, MARKAB, BALINGER, COG, HULK)}
# What each port's shipwrights build is part of its sea (see seas.py).
LUMBER_PRICE = 30
TRADE_IN = 0.5  # share of a ship's price the yard allows for her when you buy another
SAILOR_WAGE = 6  # coins per sailor per day
SIGNING_FEE = 12  # coins to sign each sailor at the inn
MESS = 4  # sailors fed by one ration: supplies run out 1 + crew / MESS times as fast


def polar(rig, angle):
    """Share of full drive at this angle off the wind, interpolated from the rig's table."""
    points = POLARS[rig]
    angle = min(180.0, abs(angle))
    for (a0, v0), (a1, v1) in zip(points, points[1:]):
        if angle <= a1:
            return v0 + (v1 - v0) * (angle - a0) / (a1 - a0)
    return points[-1][1]


def crew_factor(vessel, crew):
    """How well the crew can work the ship: short-handed ships are slow, a full crew a little quicker."""
    if not vessel.crew_min:
        return 1.0
    if crew < vessel.crew_min:
        return 0.3 + 0.7 * crew / vessel.crew_min
    return 1.0 + 0.12 * (crew - vessel.crew_min) / max(1, vessel.crew_max - vessel.crew_min)


def trade_in(vessel, hull):
    """What a shipwright allows for your ship, given the state of her hull (percent)."""
    return round(vessel.price * TRADE_IN * (0.4 + 0.6 * hull / 100))
