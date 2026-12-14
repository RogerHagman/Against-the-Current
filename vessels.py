"""Vessel classes: what each ship carries, needs and costs, and how its rig takes the wind.

The ships themselves and their rigs are data, in data/ships.toml; the yard's and the crew's costs are
in data/economy.toml. Each class shares its key with a shipyard type, which draws it.
"""
from dataclasses import dataclass

from gamedata import ECONOMY, load

# A ship is never stopped by her sails, only slowed: shorten sail by reefing, and anchor to stop.
SAIL_SETTINGS = ("Close-reefed", "Two reefs", "One reef", "Full sail")
SAIL_SPREAD = (0.25, 0.5, 0.75, 1.0)  # share of the full sail area each setting shows to the wind
SAIL_HANDLING = 0.45  # share of the full sail area a full crew can reef or shake out in a game hour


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
    carries: float  # the wind she bears at full sail on a beam reach before she's overpressed
    turn: float  # share of the raft's turning rate
    strength: int  # how hard a shore strike must be to do the same harm as to the raft (100)
    repair_lumber: int  # lumber to make good a damaged hull
    full_way: float  # speed, in tiles a game hour, at which her wake is fullest
    officers: int = 0  # berths for officers, such as a bookkeeper
    seas: int = 4  # the roughest sea state she rides easily (data/weather.toml, [sea_state])

    @property
    def with_article(self):
        name = self.name.lower() if self.sails else "raft"
        return ("an " if name[0] in "aeiou" else "a ") + name

    @property
    def sails(self):
        return self.rig != "paddle"


def read_ships():
    data = load("ships")
    rigs = {rig: tuple((angle, float(drive)) for angle, drive in points) for rig, points in data.pop("rigs").items()}
    vessels = {}
    for key, ship in data.items():
        crew_min, crew_max = ship["crew"]
        vessels[key] = VesselClass(key, ship["name"], ship["blurb"], ship["price"], ship["cargo"], ship["stores"],
                                   crew_min, crew_max, ship["rig"], float(ship["drive"]), float(ship["carries"]),
                                   float(ship["turn"]),
                                   ship["strength"], ship["repair_lumber"], float(ship["full_way"]),
                                   int(ship.get("officers", 0)), int(ship.get("seas", 4)))
    return rigs, vessels


# How much of the wind's push a rig turns into drive, by the angle off the wind (see data/ships.toml).
POLARS, VESSELS = read_ships()
# The ships the code names; data/ships.toml may add more, and ports.toml says who builds them.
RAFT, SUNBUQ, JALBA, MARKAB = VESSELS["raft"], VESSELS["sunbuq"], VESSELS["jalba"], VESSELS["markab"]
FAERING, PESCAREZA = VESSELS["faering"], VESSELS["pescareza"]
BALINGER, COG, HULK = VESSELS["balinger"], VESSELS["cog"], VESSELS["hulk"]
CARAVEL, NEF = VESSELS["caravel"], VESSELS["nef"]

YARD, CREW = ECONOMY["shipyard"], ECONOMY["crew"]
CANNONBALL_PRICE = YARD["cannonball_price"]
LUMBER_PRICE = YARD["lumber_price"]
TRADE_IN = YARD["trade_in"]  # share of a ship's price the yard allows for her when you buy another
WRECK_TRADE_IN = YARD["wreck_trade_in"]  # share of that allowance a ship with no hull left still earns
SAILOR_WAGE = CREW["wage"]  # coins per sailor per week, paid on payday
SIGNING_DAY = CREW["signing_day"]  # signing a sailor costs a week's wage and this for each day left to payday
PAYDAY = CREW["payday"]
PAY_RANGE = tuple(CREW["pay"])  # the daily pay you may set for your sailors
GOING_RATE = SAILOR_WAGE // 7  # the going rate a day  # the weekday wages are paid on: 0 Monday ... 6 Sunday
WEEKDAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
MESS = CREW["mess"]  # sailors fed by one ration: supplies run out 1 + crew / MESS times as fast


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
    return round(vessel.price * TRADE_IN * (WRECK_TRADE_IN + (1 - WRECK_TRADE_IN) * hull / 100))
