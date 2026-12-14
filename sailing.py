import re
import zlib
from collections import deque
from dataclasses import dataclass, field
from itertools import combinations
from math import atan2, ceil, copysign, cos, degrees, exp, floor, radians
from pathlib import Path
from random import Random
from zlib import crc32

import numpy
from pygame import Vector2

from bank import DEPOSIT_RATE, LOAN_RATE, Account, Venture
from gamedata import ECONOMY, load

SKILLS = ECONOMY["skills"]
STORES = ECONOMY["stores"]  # the chandler's ship's stores, by key
DAY_SECONDS = (6, 96)  # the shortest and longest a game day may last, in real seconds ([time] in economy.toml)
# Game hours that pass in a real second: a day of HOURS_PER_DAY hours lasts day_seconds.
GAME_SPEED = 24 / max(DAY_SECONDS[0], min(DAY_SECONDS[1], float(ECONOMY["time"]["day_seconds"])))
STEP_HOURS = 0.05  # the longest a single step of the game runs, so a ship can't skip through a shoal
RATIONS = ECONOMY["rations"]
MORALE = ECONOMY["morale"]
ORDERS = ECONOMY["officers"]["orders"]  # the officers' active skills
AWNING = ECONOMY["shipyard"]["awning"]
from market import (DRIFT, GOODS, RARITY, SPECIALS, SUPPLIES, WARES, Hold, Product, best_ware, new_markets,
                    rare_listing, with_customs)
from nations import NATIONS, RULES as NATION_RULES, UPKEEP, Crown, percent, standing
import officers as people
from officers import EFFECTS, EXPERIENCE, FIGHTING, JOBS, SKILL_INFO, TOP, Person
import contracts
import fortunes
import ledger
import trades
import wars
import almanac
import waters
import seaway
from wars import garrisons as ordinary_garrisons
from seas import NATION_OF, RED_SEA, SEAS, Sea, neighbour
import weather
from weather import (CLIMATES, climate_for, STRONG, ZONES, Zone, blend, cohere, corners, neighbours, zone_centre, zone_of, GALE, HARBOUR, SAIL, STORM, WORN, compass, ease, gust, keel_grip, name_for, new_spell,
                     WARMTH, Sky, air, exposure, overpressed_drive, press, severity, sky, strength_band, windage,
                     windward)
from vessels import (CANNONBALL_PRICE, JALBA, LUMBER_PRICE, MESS, RAFT, SAIL_HANDLING, SAIL_SETTINGS, SAIL_SPREAD, SAILOR_WAGE,
                     GOING_RATE, PAY_RANGE, PAYDAY, SIGNING_DAY, WEEKDAYS, VesselClass, crew_factor, polar, trade_in)


# Chart tiles. Sailing only cares about land and water; terrain.py paints each kind.
WATER_TILES = frozenset("~%")  # open sea, and shallows: coral reef in warm seas, sand and mud flats in cold
# Sand, salt flat, scrub, fertile, hills, mountains, forest, steppe, snow; and the northern field, bocage,
# heath and moor, fen and marsh, downs and pinewood.
LAND_TILES = frozenset('.:,"^ATS*FBHfDP')
RAFT_RADIUS = 0.58
DOCK_RANGE = 2.8
MAX_HULL = 100
LEAK_HULL = 40
MAX_HEALTH = 100
MAX_FATIGUE = 100
# Each supply has a consumption interval and a health loss per second when absent (data/goods.toml).
SUPPLY_RULES = {good: (good.lasts, good.without) for good in SUPPLIES}
TURN_RATE = 125.0  # degrees a real second a ship turns at full helm with way on (a raft always)
PADDLE_ACCELERATION = 6.4
# On the compressed chart, a tile represents 0.75 nautical miles; speeds are per game hour.
KNOTS_PER_TILE_PER_SECOND = 0.75
READ_WATER_SECONDS = 6.0
READ_WATER_FATIGUE = 8  # reading the water again before you've recovered from the last time
# The next spell of weather is settled this many hours before it comes, whoever is aboard: the best navigator
# aboard reads it in the sky EFFECTS["foresight"] hours ahead for each level of navigation.
FORESIGHT_HOURS = EFFECTS["foresight"] * TOP
LEADERSHIP = people.RULES["leadership"]
SKILL_RECOVERY_SECONDS = 12.0
CALM_CURRENT_SPEED = 0.07
HOURS_PER_DAY = 24
AMENITY_NAMES = {"market": "market", "chandler": "chandler", "shipwright": "shipyard", "inn": "inn", "bank": "counting house",
                 "chancery": "chancery", "guildhall": "guildhall", "charthouse": "chart house"}
JOBS_RULES = contracts.RULES
GOSSIP_PRICE = ECONOMY["crew"]["round_of_drinks"]
PORT_TIME = ECONOMY["port_time"]
# What reaches you of the world beyond your own ship, kept apart from the ship's log, each line tagged: the
# news of towns and trades, your ventures' fortunes, rumours heard at the inn, and merchants' trade secrets.
NEWS_TAGS = {"news": "News", "ventures": "Ventures", "rumour": "Rumour", "secret": "Trade secret"}
MOST_NEWS = 400
MOST_UNHEARD = 24  # what has befallen the towns, kept until someone tells you of it
COURSE_REACHED = 0.8  # tiles from a mark at which the helm lets it go
MOST_MARKS = 12  # marks a route holds, the one steered for and those after it
MOST_SAID = 40  # notices kept for the ship's log between its readings
# What the log says as the crew's heart falls past each mark, from the lowest.
MORALE_MARKS = (
    (10, "Mutiny is muttered below decks: morale is down to {}%. Pay them and feed them, or lose the ship."),
    (MORALE["steal"], "The crew is sullen, morale {}%: hands who desert at the next landfall will help "
                      "themselves to the cargo."),
    (MORALE["desert"], "The crew grumbles: morale is down to {}%. Some may desert at the next landfall."),
)
MOST_LETTERS = 40  # the house's letters on your ventures, waiting for you at a counting house
HEARSAY_DAYS = 10  # how many days old such word may be and still be told
HAIL_RANGE = 3.0  # tiles within which you can hail a merchant ship
SIGHT_MILES = 15  # a port comes within sight, and so onto your charts, this near (Roger: about 15 miles)
SIGHT = SIGHT_MILES / KNOTS_PER_TILE_PER_SECOND  # the same, in tiles
PORT_WORDS = re.compile(r"\b(" + "|".join(sorted({re.escape(port.name) for sea in SEAS for port in sea.ports},
                                                   key=len, reverse=True)) + r")\b")
HAIL_HOURS = 12.0  # and a master tells you nothing new more often than this
TRADE_RULES = trades.RULES
INDUSTRY_RULES = ECONOMY["industry"]
GARRISON_RULES = ECONOMY["garrisons"]
SEASON_WORDS = {"winter": "Winter comes to {sea}: bitter cold, and gales far more often. Stock drink against the cold.",
                "spring": "Spring comes to {sea}: the weather eases toward the sailing season.",
                "summer": "Summer comes to {sea}: the warmest months, and the fewest gales.",
                "autumn": "Autumn comes to {sea}: the gales return as the year turns."}
# The winter's temper, in words, by its band (almanac.band), as the north and the south feel it: the season's
# notice, word from other seas, and the inn's weather-wise talk all speak from these. Never a number.
WINTER_TEMPER = {
    "north": {"hard": "a hard, still winter, the wind in the east and the cold bitter",
              "cold": "a cold winter, with east winds now and then",
              "ordinary": "",
              "mild": "a mild, wet winter, the westerly gales coming one on another",
              "wild": "a mild winter but a wild one, gale on gale out of the west"},
    "south": {"hard": "a wet, wild winter, the Atlantic's storms driven south",
              "cold": "a wetter, stormier winter than most",
              "ordinary": "",
              "mild": "a dry, quiet winter",
              "wild": "a dry, still winter, the storms all gone north"}}
NORTH = {"narrow_seas", "baltic", "north_sea", "ireland", "gulf"}
SOUTH = {"biscay", "iberia", "western_med"}
# The signs old sailors read in the autumn, by what they foretell: a hard winter or a soft one.
SIGNS = {"hard": ("the geese went south early this year", "the rowan hangs heavy with berries",
                  "the herring ran deep and early", "the Icelanders' ships came home with frost in their rigging"),
         "soft": ("the swallows stayed late", "the beech mast is thin this year",
                  "the gulls still sit out on the water", "the Biscay men say the Azores wind has failed them")}
BOOK = almanac.NAO["book"]
SEA_OF_PORT = {port.name: sea.key for sea in SEAS for port in sea.ports}
# The chart house, where books and charts are sold, by what its town calls it.
CHART_HOUSE_NAMES = {"north": "chart house", "south": "casa de cartas", "levant": "warrāq"}
STYLE_OF = {port.name: port.look or sea.style for sea in SEAS for port in sea.ports}  # how each port is drawn
CHART_HOUSE_OF = {port.name: CHART_HOUSE_NAMES[STYLE_OF[port.name]] for sea in SEAS for port in sea.ports
                  if "charthouse" in port.amenities}
WAREHOUSE = ECONOMY["warehouse"]  # the house's warehouses: rent and room
LORE = load("lore")  # what the inn's sailors and seadogs tell (Voyage.sea_talk)
SEADOGS = ("seadog", "seadog-2")  # the two old seadogs of the back room (assets/scenes/backroom-north-<one>.png)
TABLE = LORE["table"]  # who comes to the back room's table, and when (Voyage.at_table)


def teller(title):
    """Which old seadog tells this tale: always the same man."""
    return SEADOGS[crc32(title.encode()) % len(SEADOGS)]
SHOALS = load("shoals")  # sandbanks and reefs a ship sailing blind may ground on, and the rules of grounding
GROUND = SHOALS["grounding"]
LAND_SIGNS = ("Muddy water and drifting reeds", "Gulls working in toward the land",
              "Weed torn from the shore and a fisherman's float", "Brown river water spreading over the sea",
              "Driftwood and a lost oar")  # what tells of a harbour beyond sight
BINDINGS = load("bindings")
RUTTER = load("rutter")  # the pilot's rutter: its price and where it is sold, and its pages
SNOW_BELOW = weather.SKY["snow_below"]  # °C: in air this cold, what falls is snow
KEEL_GRIP = 4.0  # how quickly a keel kills sideways drift
RAFT_WINDAGE = 0.45  # how hard the wind shoves the raft bodily
# A ship steers by the water flowing past her rudder: with little way on she barely answers the helm.
STEERAGE_FLOOR = 0.3
EDGE = 1.0  # how near a chart's edge, in tiles, a ship heading out passes onto the next chart


@dataclass(frozen=True)
class Port:
    name: str
    x: float
    y: float

    @property
    def position(self):
        return Vector2(self.x, self.y)


@dataclass(frozen=True)
class Chart:
    rows: tuple[str, ...]
    ports: tuple[Port, ...]
    spawn: tuple[float, float]
    sea: Sea = RED_SEA

    @property
    def size(self):
        return len(self.rows[0]), len(self.rows)

    def is_land(self, x, y, edge=True):
        """Whether a tile is land. Beyond the chart's edge counts as land too, unless edge is False."""
        width, height = self.size
        if not (0 <= x < width and 0 <= y < height):
            return edge
        return self.rows[y][x] in LAND_TILES

    def is_navigable(self, position, edge=True):
        """Whether the raft's whole footprint is clear of the coast; edge=False lets the chart's edge be open."""
        for y in range(floor(position.y - RAFT_RADIUS), floor(position.y + RAFT_RADIUS) + 1):
            for x in range(floor(position.x - RAFT_RADIUS), floor(position.x + RAFT_RADIUS) + 1):
                if self.is_land(x, y, edge):
                    closest_x = min(max(position.x, x), x + 1)
                    closest_y = min(max(position.y, y), y + 1)
                    if (position.x - closest_x) ** 2 + (position.y - closest_y) ** 2 < RAFT_RADIUS ** 2:
                        return False
        return True

    def can_sail_between(self, start, end):
        steps = max(1, ceil(start.distance_to(end) * 4))
        if steps < 8:
            return all(self.is_navigable(start.lerp(end, step / steps)) for step in range(1, steps + 1))
        # A long line: every point at once in numpy, with lerp's arithmetic (a * (1 - t) + b * t), so the very
        # points it would try. One on land (or off the chart) can't be sailed; one with no land in the tiles
        # round it can; only those between are worked out as is_navigable would.
        share = numpy.arange(1, steps + 1) / steps
        xs, ys = start.x * (1 - share) + end.x * share, start.y * (1 - share) + end.y * share
        land, clear = self.land(), self.clear()
        height, width = land.shape
        cx, cy = numpy.floor(xs).astype(int), numpy.floor(ys).astype(int)
        inside = (cx >= 0) & (cx < width) & (cy >= 0) & (cy < height)
        if not inside.all():
            return False
        if land[cy, cx].any():
            return False
        near = ~clear[cy, cx]
        return not near.any() or bool(self.navigable_points(xs[near], ys[near]).all())

    def navigable_points(self, xs, ys):
        """is_navigable (edge=True) for each point of numpy columns of x and y, with its arithmetic step for
        step. A footprint's tiles run from floor(p - RAFT_RADIUS) to floor(p + RAFT_RADIUS): at most three a
        side."""
        land = self.land()
        height, width = land.shape
        open_ = numpy.ones(len(xs), dtype=bool)
        x0, x1 = numpy.floor(xs - RAFT_RADIUS).astype(int), numpy.floor(xs + RAFT_RADIUS).astype(int)
        y0, y1 = numpy.floor(ys - RAFT_RADIUS).astype(int), numpy.floor(ys + RAFT_RADIUS).astype(int)
        for dy in range(3):
            y = y0 + dy
            for dx in range(3):
                x = x0 + dx
                inside = (x >= 0) & (x < width) & (y >= 0) & (y < height)
                solid = ~inside | land[numpy.clip(y, 0, height - 1), numpy.clip(x, 0, width - 1)]
                solid &= (x <= x1) & (y <= y1)
                closest_x = numpy.minimum(numpy.maximum(xs, x), x + 1)
                closest_y = numpy.minimum(numpy.maximum(ys, y), y + 1)
                open_ &= ~(solid & ((xs - closest_x) ** 2 + (ys - closest_y) ** 2 < RAFT_RADIUS ** 2))
        return open_

    def land(self):
        """Per tile, whether it is land, as a numpy array of rows. Worked out the first time, and kept."""
        kept = self.__dict__.get("_land")
        if kept is None:
            kept = numpy.array([[tile in LAND_TILES for tile in row] for row in self.rows], dtype=bool)
            object.__setattr__(self, "_land", kept)
        return kept

    def clear(self):
        """Per tile, whether no land (nor the chart's edge) lies in the tiles round it, as a numpy array of rows:
        a ship fits anywhere in such a tile, since her footprint reaches no further. Worked out the first time
        it is asked for, and kept."""
        kept = self.__dict__.get("_clear")
        if kept is None:
            width, height = self.size
            land = numpy.ones((height + 2, width + 2), dtype=bool)  # beyond the edge counts as land
            land[1:-1, 1:-1] = self.land()
            near = numpy.zeros((height, width), dtype=bool)
            for dy in range(3):
                for dx in range(3):
                    near |= land[dy:dy + height, dx:dx + width]
            kept = ~near
            object.__setattr__(self, "_clear", kept)
        return kept

    def open_cell(self, cell):
        """Whether a ship fits at the middle of a tile (is_navigable), with clear()'s open water answered at once."""
        x, y = cell
        clear = self.clear()
        if 0 <= y < clear.shape[0] and 0 <= x < clear.shape[1] and clear[y, x]:
            return True
        return self.is_navigable(Vector2(cell) + (0.5, 0.5))


def game_steps(real_seconds, speed=GAME_SPEED):
    """The game hours a frame's real seconds make at the game speed, as steps none longer than STEP_HOURS."""
    hours = real_seconds * speed
    if hours <= 0:
        return []
    count = max(1, ceil(hours / STEP_HOURS - 1e-9))
    return [hours / count] * count


def load_chart(sea=RED_SEA):
    port_names = sea.port_names
    rows = tuple(Path(sea.chart_file).read_text(encoding="utf-8").splitlines())
    if not rows or not rows[0] or any(len(row) != len(rows[0]) for row in rows):
        raise ValueError("The chart must be a non-empty rectangle.")

    markers = {}
    for y, row in enumerate(rows):
        for x, tile in enumerate(row):
            if tile in LAND_TILES or tile in WATER_TILES:
                continue
            if tile not in ("@", *port_names) or tile in markers:
                raise ValueError(f"Invalid or repeated chart marker {tile!r} at ({x}, {y}).")
            markers[tile] = (x + 0.5, y + 0.5)

    if markers.keys() != {"@", *port_names}:
        raise ValueError(f"The chart needs a launch point (@) and every port ({', '.join(port_names)}).")
    ports = tuple(Port(name, *markers[marker]) for marker, name in port_names.items())
    chart = Chart(rows, ports, markers["@"], sea)
    if not all(chart.is_navigable(Vector2(point)) for point in markers.values()):
        raise ValueError("The launch and docks must have enough water around them for the raft.")
    return chart


CHARTS = {}


def chart_for(sea):
    """Each sea's chart, loaded once."""
    if sea.key not in CHARTS:
        CHARTS[sea.key] = load_chart(sea)
    return CHARTS[sea.key]


def current_at(position, currents=RED_SEA.currents):
    current = Vector2()
    for center, direction, length, width, strength in currents:
        delta = position - center
        along = delta.dot(direction) / length
        across = delta.cross(direction) / width
        weight = max(0, 1 - along ** 2 - across ** 2)
        current += direction * (strength * weight ** 2)
    return current


@dataclass
class Voyage:
    chart: Chart
    random: Random = field(default_factory=Random)
    position: Vector2 = field(init=False)
    velocity: Vector2 = field(default_factory=Vector2, init=False)
    heading: float = 0.0
    # The weather (weather.py, data/weather.toml). wind is what blows now, gusts and all; wind_mean the
    # wind without its gusts, easing toward wind_goal, the present spell's; wind_time the hours it holds.
    wind: Vector2 = field(default_factory=lambda: Vector2(0.9, -0.5))
    wind_time: float = 0.0
    wind_goal: Vector2 = None
    wind_mean: Vector2 = None
    # The spell after this one, as (wind, hours), settled FORESIGHT_HOURS before it comes: a navigator aboard
    # reads it some hours ahead, more the better he knows the sky.
    wind_next: tuple | None = None
    foretold: bool = False  # whether the coming spell has been read in the sky and told
    gust: float = 0.0
    # The zones of the sea (weather.Zone, by weather.zone_of): wind_zone is the one she is in, whose weather is
    # the wind_ fields above, with wind_own its wind as it eases; zones holds the others near her, and skies
    # draws their spells, apart from the voyage's own chances.
    wind_zone: tuple | None = None
    wind_own: Vector2 = None
    zones: dict = field(default_factory=dict)
    skies: Random | None = None
    # The North Atlantic Oscillation: each Atlantic year's index (almanac.py), drawn on its 1 October from
    # atlantic, a chance of its own begun from the voyage's without drawing on it. Never shown as a number.
    nao: dict[int, float] = field(default_factory=dict)
    atlantic: Random | None = None
    # Meteorology ([nao.book]): whether the book is aboard, who has read it (by name), and the hours its reader
    # has studied it so far.
    bindings: dict[str, str] = field(default_factory=dict)
    bought_bindings: set[str] = field(default_factory=set)
    book: bool = False
    meteorologist: str | None = None
    studied: float = 0.0
    steady: bool = False  # hold the wind as set_wind left it: no spells, no gusts
    # In port the clock stands still but for what you do there ([port_time]): the hours your business owes the
    # world, which the game runs as it can, and whether they are a night's sleep at the inn.
    port_hours: float = 0.0
    sleeping: bool = False
    strain: float = 0.0  # how near the rig is to giving way, out of 100
    dismasted: bool = False  # the mast went by the board: a scrap of sail on the stump until a new one is stepped
    mending: str = ""  # the repair at sea under way: "hull" or "mast", else ""
    mend_left: float = 0.0  # game hours of work it still needs
    mend_hours: float = 0.0  # and all it needed, for the hull's rise as it goes
    mend_from: int = 0  # the hull when the work began
    press_warned: float = -99.0  # when the log last warned that she carries too much sail, in voyage hours
    anchored: bool = True
    hull: int = MAX_HULL
    health: float = MAX_HEALTH
    fatigue: float = 0.0
    worn: float = 0.0  # long-term fatigue, built by driving the crew at the end of their strength; fatigue rests no lower
    cannonballs: int = 0
    lumber: int = 2
    docked: Port | None = None
    visited: set[Port] = field(default_factory=set)
    # Port fog (Roger): the ports on your charts, by name: every port of the sea you began in, and those you've
    # come within sight of since. A port only named to you (at the inn, by a passing master) is heard of.
    charted: set[str] | None = None
    heard: set[str] = field(default_factory=set)
    signs: dict = field(default_factory=dict)  # harbours read in the water, not yet charted: name -> rough [lon, lat]
    aground: float = 0.0  # hours she lies aground on a shoal before the tide (or time) lifts her off
    afloat: bool = False  # just floated off: she won't ground again until she is out of the shoal water
    # What the voyage last said (the notice property, below), and everything it has said since the ship's log
    # last read it: two things said in one step, a desertion at dawn and a warning, both reach the log.
    _notice: str = field(default="", repr=False)
    said: list = field(default_factory=list, repr=False, compare=False)
    speed: float = 0.0
    collision_cooldown: float = 0.0
    hold: Hold = field(default_factory=Hold)
    markets: dict = None
    begun: bool = False
    supply_time: dict[Product, float] = field(default_factory=lambda: dict.fromkeys(SUPPLY_RULES, 0.0))
    water_read_time: float = 0.0
    tales: list = field(default_factory=list)  # the seadogs' tales heard (data/lore.toml), by title
    seadog: tuple | None = None  # a tale just told, (title, words), for the back room; not saved
    tale_told: tuple | None = None  # (port, day, seadog) of the last tale told: he has left for the day
    rutter: bool = False  # the pilot's rutter is aboard (data/rutter.toml): it marks the races on the chart
    race: str = ""  # the tidal race she is caught in, by name, or "" (not saved: a reload sets it again)
    race_harm: float = 0.0  # the overfalls' strain on her hull short of a whole point
    sea_harm: float = 0.0  # a sea far too big for her working her seams, short of a whole point
    sea_warned: float = -99.0  # the hour she was last told the sea is working her seams
    rowing: int = 0  # held order this step, 0 idle, 1 steady, 2 sprint
    oars_spent: bool = False
    bowline_time: float = 0.0  # game hours the bowlines (W) stay taut
    course: Vector2 | None = None  # a mark on the chart the helm steers for, set with the mouse
    route: list = field(default_factory=list)  # the marks after it, in order (shift-click adds one)
    bound_for: str | None = None  # a port the route's last mark was laid on: she docks there on arriving
    # The officers' orders ([officers.orders]): plotting the beat for the mark (B), a tack under way and
    # whether it's put about smartly (K), the hours all hands stay on deck (Q).
    beating: bool = False
    beat_tacked: float = -99.0  # when the navigator last tacked her off the coast, in voyage hours
    tack_to: float | None = None
    tack_crisp: bool = False
    tack_time: float = 0.0
    hands_time: float = 0.0
    skill_recovery: float = 0.0
    # Voyage clock in game hours (GAME_SPEED of them pass in a real second). The voyage starts at dawn.
    hours: float = 6.0
    vessel: VesselClass = RAFT
    crew: int = 0  # sailors besides yourself
    # The crew's heart, out of 100 ([morale]): unpaid wages and long short rations wear it down, and at nothing
    # they mutiny. short_hours is how long they've gone short, short_day whether they did since dawn.
    morale: float = MORALE["start"]
    short_hours: float = 0.0
    short_day: bool = False
    # Wages the purse couldn't pay, in coins: while any are owed, no dawn brings heart back. Making amends pays them,
    # with interest ([morale] amends_interest).
    owed: int = 0
    # What you pay each sailor a day, from the rations menu: the week's pay is seven times it.
    pay: int = GOING_RATE
    sail: int = len(SAIL_SETTINGS) - 1  # the setting ordered, an index into SAIL_SETTINGS
    spread: float = 1.0  # the sail actually set, as a share of full sail; the crew brings it to the order
    account: Account = field(default_factory=Account)
    inns: dict[str, int] = None
    sold: dict[str, int] = field(default_factory=dict)  # units of wares you've sold in each port
    # The house's warehouses (Voyage.store, take): by port, the wares you've left there, by good's key, and what
    # they cost you; and the rent run up in each since you last paid it.
    stored: dict = field(default_factory=dict)
    stored_paid: dict = field(default_factory=dict)
    rent: dict = field(default_factory=dict)
    opened: set[str] = field(default_factory=set)  # ports whose merchants have shown you their special good
    rare: dict[str, dict] = field(default_factory=dict)  # by port, what you've sold of wares its market doesn't list
    # You, with your skills (officers.py), and the officers aboard; whoever knows a skill best does that work.
    captain: Person = field(default_factory=lambda: Person("Captain"))
    officers: list[Person] = field(default_factory=list)
    # What draws each inn's officers seeking a berth (officers.recruits), and those you've signed on from them,
    # as "port:period:index", so they don't wait there for you again.
    recruit_seed: int = field(default_factory=lambda: Random().getrandbits(32))
    engaged: list[str] = field(default_factory=list)
    # The chandler's stores aboard (STORES), by key: casks of ale, crocks of vinegar, chests of remedies.
    stores: dict[str, int] = field(default_factory=dict)
    store_time: dict[str, float] = field(default_factory=dict)  # hours into the unit of each now being issued
    tots: dict[str, float] = field(default_factory=dict)  # the share of a unit of each drink the dawn tots drew
    rations: dict[str, float] = field(default_factory=dict)  # share of a full ration of each, from the menu (P)
    awning: bool = False  # an awning rigged over her deck against the heat
    # Every port's price level in each trade (trades.py), by port name, for every town in the world.
    trades: dict[str, dict[str, float]] = None
    # How well each port is doing. It sets how many industries stand round the town; trade and the industries
    # you fund raise it.
    prosperity: dict[str, int] = None
    ventures: list[Venture] = field(default_factory=list)  # the merchant ships' ventures, shared with traffic
    # The nations (nations.py): each one's crown, by nation key, for every sea the voyage has reached; and
    # the flag you fly, a nation's key, or None while your ship is registered nowhere.
    crowns: dict[str, Crown] = None
    flag: str | None = None
    home: str | None = None  # the port your ship is registered in: your trade's profits are its, too
    # Each town's voyages' profit that hasn't yet added up to a point of prosperity (fortunes.py).
    ledgers: dict[str, float] = field(default_factory=dict)
    report: dict | None = None  # the chancery's last report on every nation, as you bought it
    # The captain's ledger (ledger.py): your net worth each dawn as (day, coins), the marks of what moved it,
    # and the market your cargo is priced at, the last you docked at.
    worth_days: list = field(default_factory=list)
    ledger_marks: list = field(default_factory=list)
    last_market: str | None = None
    population: dict[str, float] = None  # every port's people, by name (fortunes.py)
    news: list = field(default_factory=list)  # (hours, tag, words), newest first: see NEWS_TAGS
    unheard: list = field(default_factory=list)  # (day, words, port), newest first: news nobody has told you yet
    quay: list = field(default_factory=list)  # what you saw on putting in: the port's own news
    post: list = field(default_factory=list)  # the house's letters collected here, read at the counting house
    letters: list = field(default_factory=list)  # (day, words, port), oldest first: the factors' letters, uncollected
    hailed: dict = field(default_factory=dict)  # each merchant ship's name: the hour you last hailed her
    # Jobs taken at the guildhalls (contracts.py), those you've taken as "port:period:index" so they aren't
    # posted to you again, your name with each realm by its key, and the jobs you've kept and broken for each,
    # as [kept, broken].
    jobs: list = field(default_factory=list)
    jobs_taken: list = field(default_factory=list)
    names: dict = field(default_factory=dict)
    job_record: dict = field(default_factory=dict)
    jobs_done: list = field(default_factory=list)  # jobs just finished, for their card; not saved
    # The realms' wars, as [realm, realm, days left], and their crises, {realm: [crisis, days left]} (wars.py).
    wars: list = field(default_factory=list)
    crises: dict = field(default_factory=dict)
    # The industries being raised in the towns (funding industry, below), by port: [industry key, its good's key,
    # coins raised, coins of them yours, the day it stands ready (None while still being funded)]. Every one is
    # its realm's, not yours.
    projects: dict = field(default_factory=dict)
    # Every port's garrison, {port: men}, kept by the realm that holds it; a realm's power is their sum (wars.py).
    garrisons: dict = field(default_factory=ordinary_garrisons)

    @property
    def notice(self):
        return self._notice

    @notice.setter
    def notice(self, words):
        self._notice = words
        if words:
            self.said.append(words)
            del self.said[:-MOST_SAID]

    def __post_init__(self):
        self.position = Vector2(self.chart.spawn)
        if self.charted is None:
            self.charted = {port.name for port in self.chart.sea.ports}
        self.day = int(self.hours // HOURS_PER_DAY)
        sea = self.chart.sea
        self.notice = self.notice or sea.opening
        if self.markets is None:
            self.markets = {}  # opened by meet(), below, once the trades stand
        if self.inns is None:
            self.inns = {port.name: port.sailors for port in sea.ports}
        if self.prosperity is None:
            self.prosperity = {}
        if self.population is None:
            self.population = {}
        for name, place in fortunes.PLACES.items():  # every town in the world, reached or not
            self.prosperity.setdefault(name, place.sailors)
            self.population.setdefault(name, float(place.population))
        if self.crowns is None:
            # Every realm in the world keeps its books from the first day, reached or not.
            self.crowns = {key: Crown.of(nation) for key, nation in NATIONS.items()}
        if self.trades is None:
            # Each port's trades begin where they rest: a realm's customs are old, and its towns' fortunes too.
            self.trades = {}
            for name in fortunes.PLACES:
                crown = self.crown(name)
                self.trades[name] = {trade: trades.resting(trade, self.level(name), crown.squeeze if crown else 0.0)
                                     for trade in trades.TRADES}
        self.meet(sea)
        if self.wind_goal is None:
            self.wind_goal, self.wind_time = new_spell(self.random, climate_for(sea.key, self.day, self.nao_index()))
            self.wind = Vector2(self.wind_goal)
        if self.wind_mean is None:
            self.wind_mean = Vector2(self.wind)
        if self.wind_own is None:
            self.wind_own = Vector2(self.wind_mean)
        if self.wind_zone is None and not self.steady:
            self.settle_zones()

    def meet(self, sea):
        """Open the books on a sea's ports the first time the voyage reaches it."""
        for name, listings in new_markets(sea).items():
            if not self.markets.get(name):  # unopened, or left empty by a game whose harbour had no wares
                # A sea's markets open where its trades stand now, not where they stood when the voyage began.
                for product, listing in listings.items():
                    listing.level = trades.good_resting(self.trades[name][product.category])
                self.markets[name] = listings
        for port in sea.ports:
            self.inns.setdefault(port.name, port.sailors)
            self.prosperity.setdefault(port.name, port.sailors)
            self.crowns.setdefault(port.nation, Crown.of(NATIONS[port.nation]))

    def cross_edge(self, motion):
        """At a chart's edge and heading out of it, pass onto the next chart of the same world, where
        there is water to come out on. Returns True when the voyage moved to another chart."""
        width, height = self.chart.size
        outward = Vector2((motion.x > 0 and self.position.x > width - EDGE) - (motion.x < 0 and self.position.x < EDGE),
                          (motion.y > 0 and self.position.y > height - EDGE) - (motion.y < 0 and self.position.y < EDGE))
        if not outward:
            return False
        lon, lat = self.sea.lonlat(self.position + outward * EDGE, self.chart.size)
        sea = neighbour(self.sea, lon, lat)
        if sea is None:
            return False
        chart = chart_for(sea)
        # Come out just inside the new chart's edge, at the same longitude and latitude along it.
        arrival = sea.tile(*self.sea.lonlat(self.position, self.chart.size), chart.size)
        cols, rows = chart.size
        arrival.x = min(max(arrival.x, EDGE + 0.3), cols - EDGE - 0.3)
        arrival.y = min(max(arrival.y, EDGE + 0.3), rows - EDGE - 0.3)
        if not chart.is_navigable(arrival):
            return False
        old_sea, old_size = self.sea, self.chart.size
        carry = lambda point: sea.tile(*old_sea.lonlat(point, old_size), chart.size)
        if self.course is not None:  # a route laid on across the seam goes on, its marks on the new chart
            self.course = carry(self.course)
            self.route = [carry(mark) for mark in self.route]
        self.chart, self.position = chart, arrival
        self.meet(sea)
        self.notice = f"You sail on into {sea.called}."
        return True

    @property
    def sea(self):
        return self.chart.sea

    @property
    def speed_knots(self):
        return self.speed * KNOTS_PER_TILE_PER_SECOND

    @property
    def failed(self):
        return self.hull <= 0 or self.health <= 0

    @property
    def leaking(self):
        return 0 < self.hull <= LEAK_HULL

    def nearby_port(self):
        port = min(self.chart.ports, key=lambda port: self.position.distance_squared_to(port.position))
        if self.position.distance_squared_to(port.position) > DOCK_RANGE ** 2:
            return None
        if self.chart.can_sail_between(self.position, port.position):
            return port
        return None

    def seaward(self, reach=30.0):
        """The heading she casts off on: turned about from the way she came in (Roger), so she leaves the
        way she entered, bow out, warped or towed round alongside the quay, and nobody has to claw a ship
        about in a narrow harbour. If her way in doesn't lead back out to open water (she came in at an
        angle, or along a channel), the heading nearest it that runs clear to sea."""
        def run(heading):
            forward, length = Vector2(1, 0).rotate(heading), 0.0
            while length < reach and self.chart.is_navigable(self.position + forward * (length + 0.5)):
                length += 0.5
            return length
        runs = [run(heading) for heading in range(0, 360, 10)]

        about = (self.heading + 180) % 360
        if run(about) >= min(4.0, max(runs)):
            return about

        def score(index):
            fan = sum(runs[(index + off) % 36] for off in (-2, -1, 1, 2))
            turn = abs((index * 10 - about + 180) % 360 - 180)
            return runs[index] >= min(4.0, max(runs)), runs[index] + 0.5 * fan, -turn
        return max(range(36), key=score) * 10

    def toggle_dock(self):
        if self.failed:
            return
        self.clear_course(None)
        if self.docked:
            self.notice = f"Cast off from {self.docked.name}."
            self.docked = None
            self.heading = self.seaward()  # warped round alongside, her bow to the harbour mouth
            self.quay, self.post = [], []
            self.begun = True
            return

        port = self.nearby_port()
        if port is None:
            self.notice = "Get closer to a pier to dock."
            return
        self.position = port.position
        self.stop()
        self.anchored = False
        self.docked = port
        self.bowline_time = self.hands_time = 0.0  # cast off alongside the quay, and the watch below stood down
        self.tack_to = None
        if port not in self.visited:
            self.practise("navigation", EXPERIENCE["landfall"])
        self.visited.add(port)
        self.charted.add(port.name)
        self.see_ashore(port.name)
        if "market" in self.sea.port(port.name).amenities:
            self.last_market = port.name
        if all(other in self.visited for other in self.chart.ports):
            self.notice = f"Docked at {port.name}. All {len(self.chart.ports)} ports of {self.sea.name} visited."
        else:
            self.notice = f"Docked at {port.name}."
        self.desertions(port.name)
        self.offer_special(port.name)
        self.deliver_jobs(port.name)

    def toggle_anchor(self):
        if self.docked or self.failed:
            return
        if self.aground:
            self.kedge()
            return
        self.anchored = not self.anchored
        self.begun = self.begun or not self.anchored
        self.stop()
        self.notice = "Anchor down." if self.anchored else "Anchor raised."

    def repair(self):
        """Set the crew to mending her (R): the hull, which takes a few hours and can go on under way, or a new
        mast, which takes most of a day and only at anchor. The lumber goes in when the work begins."""
        if self.failed:
            return
        if self.mending:
            what = "stepping the new mast" if self.mending == "mast" else "mending the hull"
            waiting = " Drop anchor (Space) to go on with it." if self.mending == "mast" and not self.anchored else ""
            self.notice = f"The crew is {what}: about {ceil(self.mend_left)} h of work left.{waiting}"
            return
        need = self.repair_lumber
        if self.hull == MAX_HULL and self.dismasted:
            need = self.mast_lumber
            if not self.anchored:
                self.notice = "A new mast can only be stepped at anchor. Drop anchor (Space), then R."
            elif self.lumber >= need:
                self.lumber -= need
                self.start_mending("mast", ORDERS["mast_hours"])
                self.notice = (f"The crew sets about stepping a new mast, about {ceil(self.mend_left)} h at anchor. "
                               f"Used {need} lumber.")
            else:
                self.notice = f"A new mast takes {need} lumber; you have {self.lumber}."
        elif self.hull == MAX_HULL:
            self.notice = f"The {self.ship_name} is already sound."
        elif self.lumber >= need:
            self.lumber -= need
            self.start_mending("hull", ORDERS["repair_hours"] + ORDERS["repair_hours_point"] * (MAX_HULL - self.hull))
            self.notice = (f"The carpenter sets about the hull, about {ceil(self.mend_left)} h of work. "
                           f"Used {'one lumber' if need == 1 else f'{need} lumber'}.")
        elif self.lumber:
            self.notice = f"The {self.ship_name} needs {need} lumber to repair; you have {self.lumber}."
        else:
            self.notice = "No lumber left for repairs."

    def start_mending(self, what, hours):
        hours *= self.lessened("repair_time", "carpentry")
        self.mending, self.mend_left, self.mend_hours, self.mend_from = what, hours, hours, self.hull

    def mend(self, hours):
        """An hour's work on the repair under way: the hull rises as it goes; the mast is stepped at the end,
        and only while she rides at anchor."""
        if self.mending == "mast" and not self.anchored:
            return
        work = min(hours, self.mend_left)
        self.mend_left -= work
        self.fatigue = min(MAX_FATIGUE, self.fatigue + ORDERS["repair_fatigue"] * work)
        if self.mending == "hull":
            done = 1 - self.mend_left / self.mend_hours if self.mend_hours else 1
            self.hull = max(self.hull, int(self.mend_from + (MAX_HULL - self.mend_from) * done))
        if self.mend_left > 1e-6:
            return
        if self.mending == "hull":
            self.practise("carpentry", EXPERIENCE["carpentry"] * (MAX_HULL - self.mend_from))
            self.hull = MAX_HULL
            self.notice = "The hull is mended."
            if self.dismasted:
                self.notice += f" Anchor and press R to step a new mast ({self.mast_lumber} lumber)."
        else:
            self.dismasted, self.strain = False, 0.0
            self.practise("carpentry", EXPERIENCE["mast"])
            self.notice = "The new mast is stepped and rigged."
        self.mending, self.mend_left, self.mend_hours = "", 0.0, 0.0

    @property
    def repair_lumber(self):
        """The lumber a repair at sea takes: less with a good carpenter aboard, but at least one."""
        return max(1, int(self.vessel.repair_lumber * self.lessened("repair_lumber", "carpentry") + 0.5))

    @property
    def ship_name(self):
        return "raft" if self.vessel is RAFT else self.vessel.name.lower()

    @property
    def mouths(self):
        """How many rations' worth the ship eats: yourself, plus one for every mess of sailors and passengers."""
        return 1 + (self.crew + self.passengers) / MESS

    @property
    def passengers(self):
        """People aboard for a job: envoys, and the people taken off a wreck."""
        return sum(1 if job.kind == "envoy" else job.heads for job in self.jobs
                   if job.kind == "envoy" or (job.kind == "rescue" and job.aboard))

    @property
    def wages(self):
        """The sailors' wages for a week, paid on payday."""
        return self.crew * self.weekly_pay

    @property
    def weekly_pay(self):
        """What each sailor is paid on payday: seven days at the pay you set."""
        return 7 * self.pay

    def set_pay(self, step):
        """Raise or lower the sailors' daily pay a coin, within PAY_RANGE."""
        self.pay = max(PAY_RANGE[0], min(PAY_RANGE[1], self.pay + step))

    @property
    def pay_above(self):
        """Coins a day above the going rate you pay (negative below it)."""
        return self.pay - GOING_RATE

    @property
    def weekday(self):
        """Today's day of the week: 0 Monday ... 6 Sunday. The voyage begins on a Monday."""
        return int(self.hours // HOURS_PER_DAY) % 7

    @property
    def weekday_name(self):
        return WEEKDAYS[self.weekday]

    @property
    def days_to_payday(self):
        """Days until the next payday's dawn: on payday itself, its pay is already out, so a week."""
        return (PAYDAY - self.weekday - 1) % 7 + 1

    @property
    def signing_fee(self):
        """What a sailor costs to sign on today: a week's wage, and more for each day until payday."""
        return SAILOR_WAGE + SIGNING_DAY * self.days_to_payday

    @property
    def wages_to_payday(self):
        """What pay comes to from now through payday: the officers' days and the sailors' week."""
        return self.wages + self.days_to_payday * sum(officer.wage for officer in self.officers)

    @property
    def dawn_wages(self):
        """What the next dawn's pay comes to: every officer's wage, and the sailors' week if it is payday."""
        sailors = self.wages if self.days_to_payday == 1 else 0
        return sailors + sum(officer.wage for officer in self.officers)

    def ration_hours(self, product):
        """How long a unit lasts the ship's company at the ration set: less in heat for water, and in cold
        for food."""
        heat, cold = self.bite()
        thirst = 1 + (WARMTH["heat_water"] * heat if product.key == "water" else 0.0)
        hunger = 1 + (WARMTH["cold_food"] * cold if product.key == "food" else 0.0)
        return SUPPLY_RULES[product][0] / self.mouths / thirst / hunger / self.ration(product.key)

    def ration(self, key):
        """The share of a full ration the crew gets of a provision or a store."""
        return self.rations.get(key, 1.0)

    def set_ration(self, key, step):
        """Move a ration a step up (1) or down (-1) the menu's steps."""
        steps = RATIONS["provisions"] if key in ("food", "water") else RATIONS["extras"]
        now = self.ration(key)
        index = min(range(len(steps)), key=lambda at: abs(steps[at] - now))
        self.rations[key] = steps[max(0, min(len(steps) - 1, index + step))]

    def store_hours(self, key):
        """How long one unit of a store lasts the ship's company at its ration while it's issued."""
        ration = self.ration(key)
        return STORES[key]["lasts"] / self.mouths / ration if ration else float("inf")

    def issuing(self, against):
        """The stores issued against "heat" or "cold" at their rations, when the air calls for them: those with
        a ration set and some aboard."""
        return [key for key, store in STORES.items() if store["against"] == against
                and self.stores.get(key, 0) > 0 and self.ration(key) > 0]

    def eased(self, against):
        """The share of the heat's or the cold's bite the crew is spared: by the awning against the heat, and
        by whatever is issued against either, each sparing its own share of what's left."""
        left = 1 - AWNING["eases"] if against == "heat" and self.awning else 1.0
        for key in self.issuing(against):
            left *= 1 - min(0.9, STORES[key]["eases"] * self.ration(key))
        return 1 - left

    def bite(self):
        """How hard the heat and the cold bite the crew now, (heat, cold), after what eases them."""
        heat, cold = self.exposure()
        return severity(heat) * (1 - self.eased("heat")), severity(cold) * (1 - self.eased("cold"))

    def rations_rest(self):
        """Fatigue eased an hour at sea by generous rations of food and water, while there is any."""
        return RATIONS["generous_rest"] * sum(max(0.0, self.ration(product.key) - 1) for product in SUPPLIES
                                              if self.hold.supplies[product])

    def trim(self, step):
        """Shake out a reef (step 1) or take one in (step -1). The crew needs a moment to do it."""
        if self.failed or not self.vessel.sails:
            return
        sail = max(0, min(len(SAIL_SETTINGS) - 1, self.sail + step))
        if self.alone() and sail > 0:
            self.notice = "Alone, you can handle her only close-reefed. Sign on hands at an inn."
        elif self.dismasted and sail > 0:
            self.notice = (f"Dismasted: only a scrap of sail on the stump. At anchor, R steps a new mast with "
                           f"{self.mast_lumber} lumber, or any shipwright fits one.")
        elif sail != self.sail:
            self.sail = sail
            self.notice = f"{SAIL_SETTINGS[sail]}."
        elif step < 0:
            self.notice = "She's close-reefed. Drop anchor to stop."

    def alone(self):
        """Whether you're working a ship that wants a crew with none: you can handle her only close-reefed."""
        return bool(self.vessel.crew_min) and not self.crew

    def handle_sail(self, seconds):
        """The crew reefs or shakes out toward the order, quicker with a full crew. With no crew, you take
        her in to a close reef yourself, slowly."""
        if self.alone() and self.sail:
            self.sail = 0
            self.notice = "With no crew, you take her in to a close reef alone. She'll creep, but she'll answer."
        goal = SAIL_SPREAD[self.sail]
        step = SAIL_HANDLING * self.handling() * seconds
        spread = goal if abs(goal - self.spread) <= step else self.spread + step * (1 if goal > self.spread else -1)
        # Going aloft to reef or shake out is hard work, harder the more it blows.
        if self.vessel.sails:
            work = (SAIL["reef_fatigue"] * abs(spread - self.spread) * self.wind.length()
                    * self.lessened("reef_fatigue", "seamanship"))
            self.fatigue = min(MAX_FATIGUE, self.fatigue + work)
        self.spread = spread

    def handling(self):
        """How well the crew works her: short-handed or weary, worse, and worse again worn down by long-term
        fatigue (Roger: they work slower and less well); a full crew a little better."""
        hands = 1 + self.hands_boost() if self.hands_time > 0 and self.crew else 1.0
        return (crew_factor(self.vessel, self.crew) * (1 - SAIL["weary"] * self.fatigue / MAX_FATIGUE)
                * (1 - WORN["slow"] * self.worn / MAX_FATIGUE)
                * self.bettered("handling", "seamanship") * self.bettered("command", "command") * hands)

    @property
    def mast_lumber(self):
        return SAIL["mast_lumber"] * self.vessel.repair_lumber

    # --- the weather
    def set_wind(self, wind, hours=999):
        """Hold the wind steady as given, with no spells or gusts: for tests and set pieces."""
        self.wind, self.wind_mean, self.wind_goal = Vector2(wind), Vector2(wind), Vector2(wind)
        self.wind_own = Vector2(wind)
        self.wind_time, self.gust, self.steady = hours, 0.0, True

    # --- time in port ([port_time] in economy.toml)
    def spend(self, hours):
        """Business in port takes time: the world runs on by these hours, as the game finds the moments."""
        if self.docked and hours > 0:
            self.port_hours += hours

    def lodging(self):
        """What the inn of the town you lie at offers for a night, by its prosperity ([port_time.lodging])."""
        return PORT_TIME["lodging"][self.level(self.docked.name) if self.docked else "steady"]

    def bed_price(self):
        """A night at the inn: your room and your hands' hammocks, dearer in a richer town."""
        return max(1, round((PORT_TIME["bed"] + PORT_TIME["hammock"] * self.crew) * self.lodging()["price"]))

    def until_dawn(self):
        """Hours from now to the next morning's waking hour."""
        return (PORT_TIME["dawn"] - self.hours) % HOURS_PER_DAY or HOURS_PER_DAY

    def sleep_at_inn(self):
        """Take rooms at the inn: you all sleep to the next morning, and wake rested."""
        if not self.docked or self.port_hours > 0:
            return
        price = self.bed_price()
        if self.hold.coins < price:
            self.notice = f"A night at the inn costs {price} coins."
            return
        self.hold.coins -= price
        self.sleeping = True
        self.spend(self.until_dawn())
        lodging = self.lodging()
        self.notice = f"{lodging['room']} and {lodging['cheer']}: you sleep till morning."

    def pass_port_time(self, most):
        """Run up to `most` hours of the time your business owes; returns the hours run, for the world to keep
        pace. A night's sleep ends with everyone rested."""
        hours = min(self.port_hours, most)
        self.port_hours -= hours
        if self.port_hours <= 1e-9:
            self.port_hours = 0.0
            if self.sleeping:
                self.sleeping = False
                lodging = self.lodging()
                self.worn *= 1 - lodging["rest"] * WORN["inn"]
                self.fatigue = max(self.worn, self.fatigue * (1 - lodging["rest"]))
                self.hearten(lodging["morale"])
                rested = "rested" if lodging["rest"] >= 1 else "stiff and half rested"
                cheered = f", and the crew in good heart" if lodging["morale"] >= 8 else ""
                self.notice = f"Day {int(self.hours // HOURS_PER_DAY) + 1}: you wake {rested} at the inn{cheered}."
        return hours

    def nao_index(self, day=None):
        """The North Atlantic Oscillation's index for the Atlantic year a day falls in (by default today's),
        drawing any year not yet drawn, in order."""
        year = almanac.nao_year(self.day if day is None else day)
        if year not in self.nao:
            if self.atlantic is None:  # its own chances, begun from the voyage's without drawing on them
                self.atlantic = Random(hash(self.random.getstate()[1][8:16]))
            start = max(self.nao) + 1 if self.nao and max(self.nao) < year else year
            for drawn in range(start, year + 1):
                self.nao[drawn] = almanac.draw_nao(self.atlantic, drawn, self.nao.get(drawn - 1, 0.0))
        return self.nao[year]

    def winter_band(self, day=None):
        """The coming or present winter's temper, in a word ("hard" ... "wild"), for the cues that speak of it."""
        return almanac.band(self.nao_index(day))

    def here(self):
        """Where she is, in degrees of longitude and latitude."""
        return self.sea.lonlat(self.position, self.chart.size)

    def climate_at(self, lon, lat):
        """The climate of the sea a point lies in: this sea's, or a neighbouring one of its world's."""
        for sea in (self.sea, *SEAS):
            if (sea is self.sea or (sea.world and sea.world == self.sea.world)) and sea.contains(lon, lat):
                return climate_for(sea.key, self.day, self.nao_index())
        return climate_for(self.sea.key, self.day, self.nao_index())

    def zone(self, key):
        """A zone's weather, drawn the first time she comes near it."""
        if key == self.wind_zone:
            return Zone(self.wind_goal, self.wind_own, self.wind_time, self.wind_next)
        if key not in self.zones:
            if self.skies is None:  # the zones' own chances, begun from the voyage's without drawing on them
                self.skies = Random(hash(self.random.getstate()[1][:8]))
            goal, hours = self.zone_spell(key)
            self.zones[key] = Zone(goal, Vector2(goal), hours * self.skies.uniform(0.3, 1.0))
        return self.zones[key]

    def zone_spell(self, key):
        """A new spell for a zone near her, leaning toward its neighbours' winds."""
        goal, hours = weather.new_spell(self.skies, self.climate_at(*zone_centre(key)))
        near = [self.wind_own if other == self.wind_zone else self.zones[other].mean
                for other in neighbours(key) if other == self.wind_zone or other in self.zones]
        return cohere(goal, near), hours

    def enter_zone(self, key):
        """Sailing into another zone, its weather becomes hers, and hers waits with the zone she left."""
        if self.wind_zone is None:
            self.wind_zone = key
            return
        if key == self.wind_zone:
            return
        self.zones[self.wind_zone] = Zone(self.wind_goal, self.wind_own, self.wind_time, self.wind_next)
        entered = self.zone(key)
        del self.zones[key]
        self.wind_zone = key
        self.wind_goal, self.wind_own, self.wind_time, self.wind_next = (entered.goal, entered.mean, entered.time,
                                                                         entered.next)
        self.foretold = False

    def settle_zones(self):
        """At the voyage's start, the zones round her get their weather, and she feels it where they meet."""
        lon, lat = self.here()
        self.enter_zone(zone_of(lon, lat))
        self.watch_zones(0.0)
        self.wind_mean = self.blended(lon, lat)
        self.wind = Vector2(self.wind_mean)

    def blended(self, lon, lat):
        """The wind where she is, from the zones whose centres surround her."""
        return blend([(self.wind_own if key == self.wind_zone else self.zone(key).mean, share)
                      for key, share in corners(lon, lat)])

    def watch_zones(self, hours):
        """The weather of the zones round hers goes on: their spells come and go as hers do."""
        for key in neighbours(self.wind_zone, ZONES["watched"]):
            zone = self.zone(key)
            zone.time -= hours
            if zone.next is None and zone.time <= FORESIGHT_HOURS:
                zone.next = self.zone_spell(key)
            if zone.time <= 0:
                zone.goal, zone.time = zone.next or self.zone_spell(key)
                zone.next = None
            zone.mean = ease(zone.mean, zone.goal, hours)

    def races(self):
        """The tidal races of the sea she is in, each with its centre on this chart in tiles."""
        return [(race, self.sea.tile(race.lon, race.lat, self.chart.size)) for race in waters.PLACES
                if race.sea == self.sea.key]

    def rutter_dangers(self, sea_key):
        """The dangers in this sea covered by the book aboard. Race radii are local tiles, shoals degrees of longitude."""
        if not self.rutter or sea_key not in RUTTER["book"]["seas"]:
            return []
        return ([("race", r.name, r.lon, r.lat, r.radius) for r in waters.PLACES if r.sea == sea_key]
                + [("shoal", s["name"], s["lon"], s["lat"], s["radius"]) for s in RUTTER["shoals"]
                   if s["sea"] == sea_key])

    def race_signs(self):
        """What the chart shows of the sea's tidal races, as (centre in tiles, radius in tiles, power, turning,
        churn, marked, name): the churn of one running or brewing shows to a captain reading the water within
        [races] `seen` tiles, and to anyone at its edge; a rutter aboard marks every race it describes."""
        signs = []
        for race, centre in self.races():
            distance = self.position.distance_to(centre)
            read = self.water_read_time > 0 and distance <= waters.RACES["seen"]
            churn = (read or distance <= race.radius + 1.5) and waters.brewing(race, self.hours)
            marked = self.rutter
            if not churn and not marked:
                continue
            turning = 1 if waters.stream(self.hours, race.phase) > 0 else -1
            power = waters.running(race, self.hours) if churn else 0.0
            signs.append((Vector2(centre), race.radius, power, turning, churn, marked, race.name))
        return signs

    def in_the_race(self, hours):
        """The water's push on her in a running race (waters.push), in tiles an hour. A race spins her head round
        and, in any wind, the overfalls strain her hull; a notice says so as she is seized and as she gets free."""
        for race, centre in self.races():
            push, depth = waters.push(race, Vector2(centre), self.position, self.hours)
            if not depth:
                continue
            if self.race != race.name:
                self.race = race.name
                self.tell("news", f"Caught in {race.name}! The tide's overfalls seize her and spin her round.")
            sign = 1 if waters.stream(self.hours, race.phase) > 0 else -1
            self.heading = (self.heading + sign * waters.RACES["spin"] * depth * hours) % 360
            if self.wind.length() >= waters.RACES["harm_wind"]:
                self.race_harm += waters.RACES["harm"] * depth * hours * 100 / self.vessel.strength
                whole = int(self.race_harm)
                if whole:
                    self.race_harm -= whole
                    self.hull = max(0, self.hull - whole)
                    if self.failed:
                        self.finish(f"The {self.ship_name} foundered in {race.name}.")
            return push
        if self.race:
            self.notice = f"She is through {self.race}, into quieter water."
            self.race = ""
        return Vector2()

    def predicted_wind(self):
        """The wind a navigator aboard reads ahead of her: the wind where she'll be after sailing on her heading
        into the zones before her, further the better he knows the sky. None without one."""
        level = self.known("navigation")
        if level < 1 or self.wind_zone is None or self.steady or self.docked:
            return None
        if self.fog() >= waters.FOG["blind"]:  # in thick fog there is no sky to read
            return None
        reach = min(ZONES["sight_most"], ZONES["sight"] + ZONES["sight_per_level"] * (level - 1))
        lon, lat = self.here()
        west, south, east, north = self.sea.bounds
        width, height = self.chart.size
        ahead = Vector2(1, 0).rotate(self.heading) * reach * ZONES["lon"]  # in degrees, east and south
        lon, lat = lon + ahead.x, lat - ahead.y * (north - south) / height / ((east - west) / width)
        return blend([(self.wind_own if key == self.wind_zone else self.zone(key).mean, share)
                      for key, share in corners(lon, lat)])

    def update_weather(self, hours):
        if self.steady:
            return
        lon, lat = self.here()
        self.enter_zone(zone_of(lon, lat))
        climate = self.climate_at(*zone_centre(self.wind_zone))
        self.wind_time -= hours
        if self.wind_next is None and self.wind_time <= FORESIGHT_HOURS:
            self.wind_next = new_spell(self.random, climate)
        if self.wind_next is not None and not self.foretold and self.foreseen() is not None:
            self.foretold = True
            self.foresee_weather()
        if self.wind_time <= 0:
            before = self.wind_goal
            self.wind_goal, self.wind_time = self.wind_next or new_spell(self.random, climate)
            self.wind_next, self.foretold = None, False
            self.announce_weather(before)
        self.wind_own = ease(self.wind_own, self.wind_goal, hours)
        self.watch_zones(hours)
        self.wind_mean = self.blended(lon, lat)
        self.gust = gust(self.random, self.gust, climate, hours)
        self.wind = self.wind_mean * max(0.0, 1 + self.gust)

    def sky(self):
        """The sky overhead now (weather.Sky): it follows the wind, without its gusts. In light airs a bank of
        fog may lie over her (waters.fog_at): Mist, or Fog when it is thick."""
        hour, strength = self.hours % HOURS_PER_DAY, self.wind_mean.length()
        freezing = air(climate_for(self.sea.key, self.day, self.nao_index()), hour, strength) <= SNOW_BELOW
        overhead = sky(strength, self.sea.warm, hour, freezing)
        fog = self.fog()
        if fog and not overhead.rain and not overhead.dust:
            name = waters.named(fog)
            overhead = Sky(name or overhead.name, "fog" if name else overhead.icon, 0.0, overhead.gloom, fog=fog)
        return overhead

    def fog(self):
        """How thick the fog lies where she is: 0 clear to 1 (waters.fog_at). None lies in a harbour you're
        docked in, nor in steady weather."""
        if self.steady or self.docked:
            return 0.0
        lon, lat = self.here()
        return waters.fog_at(self.sea.key, lon, lat, self.hours, self.wind_mean.length())

    def sight(self):
        """How many tiles out she can see: no limit in clear air, a mile or two in thick fog."""
        return waters.sight(self.fog())

    def air(self):
        """The air, in °C."""
        return air(climate_for(self.sea.key, self.day, self.nao_index()), self.hours % HOURS_PER_DAY, self.wind_mean.length(), self.sky().rain)

    def temperature(self):
        """The air, in whole °C, as the title bar shows it."""
        return round(self.air())

    def exposure(self):
        """Degrees of heat and of cold beyond the comfortable range (weather.WARMTH)."""
        return exposure(self.air())

    def exposure_fatigue(self):
        """How much faster heat or cold tires the crew at sea, an hour."""
        return WARMTH["exposure_fatigue"] * sum(self.bite())

    def foresight(self):
        """How many hours before the weather turns the best navigator aboard reads it in the sky."""
        return min(FORESIGHT_HOURS, EFFECTS["foresight"] * self.best("navigation"))

    def foreseen(self):
        """The coming spell's wind, once the best navigator aboard has read it in the sky, else None."""
        if self.wind_next is None or self.wind_time > self.foresight():
            return None
        return self.wind_next[0]

    def foresee_weather(self):
        """The best navigator aboard reads the next spell in the sky hours before it comes, when it brings a
        markedly different wind."""
        coming = self.foreseen()
        if coming is None or self.docked or self.failed:
            return
        old, new = strength_band(self.wind_goal.length()), strength_band(coming.length())
        if old == new:
            return
        where = compass(-coming)
        reader = self.doer("navigation")
        reads = "You read the sky" if reader.captain else f"{reader.name}, your {reader.job}, reads the sky"
        if coming.length() >= STORM:
            self.notice = (f"{reads}: a storm is coming from the {where} within hours. "
                           "Find an anchorage, or make ready to run before it close-reefed.")
        elif coming.length() >= GALE:
            self.notice = (f"{reads}: a gale will make up from the {where} within hours. "
                           "Close-reef in good time, or find an anchorage.")
        elif new > old:
            self.notice = (f"{reads}: the wind will freshen to a "
                           f"{name_for(coming.length()).lower()} from the {where} within hours.")
        else:
            self.notice = f"{reads}: the wind will ease within hours, and shift to the {where}."

    def announce_weather(self, before):
        """The log notes a spell that brings a markedly different wind, while there's time to act on it."""
        old, new = strength_band(before.length()), strength_band(self.wind_goal.length())
        if old == new or self.docked or self.failed:
            return
        where, name = compass(-self.wind_goal), name_for(self.wind_goal.length()).lower()
        if self.wind_goal.length() >= STORM:
            self.notice = (f"The sky blackens to the {where}: a storm is coming. No ship can sail against it. "
                           "Anchor and ride it out, or run before it close-reefed.")
        elif self.wind_goal.length() >= GALE:
            self.notice = f"A gale is making up from the {where}. Close-reef, or find an anchorage."
        elif new > old:
            self.notice = f"The wind is freshening to a {name} from the {where}. Watch your sail."
        elif old >= 3:
            self.notice = f"The {'storm' if before.length() >= STORM else 'gale'} is blowing itself out."
        else:
            self.notice = f"The wind is easing to a {name}."

    def steerage(self):
        """How well she answers the helm: a raft always turns, a ship needs way on."""
        if not self.vessel.sails:
            return 1.0
        answers = min(1.0, STEERAGE_FLOOR + (1 - STEERAGE_FLOOR) * self.speed / (self.vessel.full_way * 0.45))
        if self.tack_to is not None and self.tack_crisp:  # put about smartly, she answers with little way on
            answers = max(answers, ORDERS["tack_steerage"])
        return answers

    # --- the port's services; each needs the ship docked at a port that offers it
    def ashore(self, amenity=None):
        if self.failed or self.docked is None:
            return None
        port = self.docked.name
        if amenity and amenity not in self.sea.port(port).amenities:
            self.notice = f"{port} has no {AMENITY_NAMES.get(amenity, amenity)}."
            return None
        return port

    def shipwright(self, port=None):
        """The vessels built where you are docked, or at the named port."""
        name = port or (self.docked.name if self.docked else None)
        return self.sea.port(name).shipwright if name else ()

    def collateral(self):
        return trade_in(self.vessel, self.hull)

    # --- nations
    def people(self, key):
        """A nation's people today, in every port it holds."""
        return sum(self.population.get(name, place.population) for name, place in fortunes.PLACES.items()
                   if place.nation == key)

    def level(self, port):
        """A town's prosperity level: "ruined" to "rich"."""
        return fortunes.level(port, self.prosperity.get(port, fortunes.PLACES[port].sailors))

    def thriving(self, key):
        """How a nation's towns are doing, as a share of their ordinary trade: their prosperity against
        the ordinary, weighted by their people. Towns of seas not yet reached count as ordinary."""
        weight = share = 0.0
        for sea in SEAS:
            for port in sea.ports:
                if port.nation == key and port.population:
                    weight += port.population
                    share += port.population * self.prosperity.get(port.name, port.sailors) / max(1, port.sailors)
        return share / weight if weight else 1.0

    def buy_report(self):
        """Buy the chancery's report on every nation's standing."""
        port = self.ashore("chancery")
        if port is None:
            return
        price = NATION_RULES["report_price"]
        if self.hold.coins < price:
            self.notice = f"The clerks want {price} coins for their report. You're short."
            return
        self.hold.coins -= price
        self.crown(port).collect(price)
        self.report = {"day": self.day, "port": port, "nations": [
            [key, round(crown.treasury), round(crown.trend()), crown.customs, round(crown.squeeze, 2),
             standing(crown, key), crown.news, self.strife_words(key), round(self.power(key), 1),
             self.soldiers(key)]
            for key, crown in sorted(self.crowns.items(), key=lambda item: -item[1].treasury)],
            "ports": {name: [men, round(self.population.get(name, fortunes.PLACES[name].population))]
                      for name, men in self.garrisons.items()}}
        self.notice = f"The chancery of {port} sells you its report on every realm, for {price} coins."

    def crown(self, port):
        """The crown of the nation that holds a port."""
        return self.crowns.get(NATION_OF.get(port))

    def rates(self):
        """What the counting house pays on a deposit and charges on a loan a day: the rates of the nation whose
        flag you fly, or the house's own when you fly none."""
        crown = self.crowns.get(self.flag)
        return (crown.deposit, crown.loan) if crown else (DEPOSIT_RATE, LOAN_RATE)

    def customs(self, port):
        """The share of each sale and purchase a port's customs take from you."""
        crown = self.crown(port)
        return crown.rate_for(self.flag == NATION_OF[port]) if crown else 0.0

    def prices(self, port, product, listing):
        """What you pay for a unit in a port's market and are paid for one, customs and all, less what the port
        takes off for an industry you helped build there."""
        buy, sell = with_customs(listing.prices(product), self.customs(port))
        return ceil(buy * (1 - self.discount(port, product))), sell

    def registry_fee(self):
        return ceil(self.vessel.price * NATION_RULES["register"])

    def register(self):
        """Register your ship in the port where you lie, to fly the flag of the nation that holds it."""
        port = self.ashore("shipwright")
        if port is None:
            return
        nation = NATIONS[NATION_OF[port]]
        fee = self.registry_fee()
        if self.vessel is RAFT:
            self.notice = "No registry will enter a raft. Buy a ship first."
        elif self.flag == nation.key:
            self.notice = f"Your {self.ship_name} already flies the {nation.adjective} flag."
        elif self.hold.coins < fee:
            self.notice = f"Registering your {self.ship_name} costs {fee:,} coins. You're short."
        else:
            self.hold.coins -= fee
            self.crowns[nation.key].collect(fee)
            self.flag, self.home = nation.key, port
            rate = self.crowns[nation.key].customs
            self.notice = (f"Registered in {port} for {fee:,} coins: your {self.ship_name} flies the "
                           f"{nation.adjective} flag. {nation.adjective} ports take {rate:.0%} of your trade; "
                           f"elsewhere you pay as a foreigner.")

    def credit_limit(self):
        return self.account.credit_limit(self.collateral(), self.ventures)

    def yard_repair_cost(self):
        yard = ECONOMY["shipyard"]
        hull = (MAX_HULL - self.hull) * (yard["repair_per_point"] + self.vessel.price / yard["repair_price_step"])
        return ceil(hull + (self.vessel.price * SAIL["mast_price"] if self.dismasted else 0))

    def buy_vessel(self, vessel):
        port = self.ashore("shipwright")
        if port is None:
            return
        allowance = trade_in(self.vessel, self.hull)
        cost = vessel.price - allowance
        if vessel is self.vessel:
            self.notice = f"You already sail {vessel.with_article}."
        elif vessel not in self.shipwright(port):
            self.notice = f"No one in {port} builds {vessel.with_article}."
        elif self.hold.cargo > vessel.cargo:
            self.notice = f"Your {self.hold.cargo} bales won't fit in {vessel.with_article}'s hold."
        elif self.hold.coins < cost:
            self.notice = f"The {vessel.name.lower()} costs {cost:,} coins after your trade-in. You're short."
        else:
            self.hold.coins -= cost
            self.vessel, self.hull, self.sail, self.spread = vessel, MAX_HULL, len(SAIL_SETTINGS) - 1, 1.0
            self.dismasted, self.strain = False, 0.0
            self.mending, self.mend_left, self.mend_hours = "", 0.0, 0.0
            self.awning = False  # it went with the old ship
            self.hold.cargo_limit, self.hold.supply_limit = vessel.cargo, vessel.stores
            self.stores = {key: min(units, vessel.stores) for key, units in self.stores.items()}
            ashore = max(0, self.crew - vessel.crew_max)
            self.crew -= ashore
            berthless = self.officers[vessel.officers:]
            del self.officers[vessel.officers:]
            self.inns[port] = self.inns.get(port, 0) + ashore
            for product in SUPPLIES:
                self.hold.supplies[product] = min(self.hold.supplies[product], vessel.stores)
            short = f" She needs {vessel.crew_min} sailors; hire them at the inn." if self.crew < vessel.crew_min else ""
            deal = f"for {cost:,} coins" if cost >= 0 else f"and took {-cost:,} coins in change"
            left = (f" Your {' and '.join(officer.job for officer in berthless)} stayed ashore: she has no berth "
                    "for an officer." if berthless else "")
            self.notice = f"Bought {vessel.with_article} {deal}, with your old ship traded in.{short}{left}"
            paid = f"{cost:,} coins after your trade-in" if cost >= 0 else f"{-cost:,} coins in change"
            ledger.mark(self, "ship", f"Bought {vessel.with_article}", f"{paid}, at {port}",
                        f"A yard would allow {trade_in(vessel, MAX_HULL):,} for her")

    def buy_lumber(self, quantity=1):
        self.buy_yard_stock("lumber", LUMBER_PRICE, quantity)

    def buy_cannonballs(self, quantity=1):
        self.buy_yard_stock("cannonballs", CANNONBALL_PRICE, quantity)

    def buy_yard_stock(self, stock, price, quantity):
        if self.ashore("shipwright") is None:
            return
        affordable = self.hold.coins // price
        count = affordable if quantity is None else min(quantity, affordable)
        if count <= 0:
            self.notice = "You don't have enough coins."
            return
        self.hold.coins -= count * price
        setattr(self, stock, getattr(self, stock) + count)
        label = "cannonball" if count == 1 and stock == "cannonballs" else stock
        self.notice = f"Bought {count} {label} for {count * price} coins."

    def yard_repair(self):
        if self.ashore("shipwright") is None:
            return
        cost = self.yard_repair_cost()
        if not cost:
            self.notice = f"The {self.ship_name} is already sound."
        elif self.hold.coins < cost:
            self.notice = f"The shipwrights want {cost:,} coins to make her good."
        else:
            self.hold.coins -= cost
            mast = " and stepped a new mast" if self.dismasted else ""
            self.hull, self.dismasted, self.strain = MAX_HULL, False, 0.0
            self.mending, self.mend_left, self.mend_hours = "", 0.0, 0.0  # the yard finished the work
            self.notice = f"The shipwrights made good the hull{mast} for {cost:,} coins."

    def hire(self, quantity=1):
        port = self.ashore("inn")
        if port is None:
            return
        room = self.vessel.crew_max - self.crew
        available = self.inns.get(port, 0)
        fee = self.signing_fee
        count = min(room, available, self.hold.coins // fee)
        if quantity is not None:
            count = min(count, quantity)
        if not room:
            self.notice = "There's no room aboard a raft." if self.vessel is RAFT else "Your crew is full."
        elif not available:
            self.notice = f"No sailors are looking for a berth in {port} today."
        elif not count:
            self.notice = "You don't have enough coins."
        else:
            self.join(count)
            self.crew += count
            self.inns[port] -= count
            self.hold.coins -= count * fee
            hands = "one sailor" if count == 1 else f"{count} sailors"
            self.notice = f"Signed on {hands} for {count * fee} coins."

    def dismiss(self, quantity=1):
        port = self.ashore("inn")
        if port is None:
            return
        count = self.crew if quantity is None else min(self.crew, quantity)
        if not count:
            self.notice = "You have no sailors to pay off."
            return
        self.crew -= count
        self.inns[port] = self.inns.get(port, 0) + count
        self.notice = f"Paid off {'one sailor' if count == 1 else f'{count} sailors'}."

    # --- morale
    @property
    def company(self):
        """The hands whose heart counts: the sailors and the officers."""
        return self.crew + len(self.officers)

    def join(self, count):
        """New hands sign on at a fresh crew's heart, which mixes with the crew's own."""
        here = self.company
        self.morale = (self.morale * here + MORALE["start"] * count) / (here + count)

    def hearten(self, amount):
        if amount > 0 and self.company:
            self.morale = min(100.0, self.morale + amount)

    def dishearten(self, amount, notices=None):
        """The crew loses heart, slower under a good commander. The log says so as it falls past a mark
        (MORALE_MARKS), and at nothing the crew mutinies. What is said goes into notices, if given."""
        if amount <= 0 or not self.company:
            return
        before = self.morale
        if self.crew and not self.owed:  # paid, a well-paid crew holds its heart better, an ill-paid one worse
            amount *= max(0.1, 1 - MORALE["pay_steadies"] * self.pay_above)
        self.morale = max(0.0, self.morale - amount * self.lessened("morale", "command"))
        if self.morale <= 0:
            self.mutiny(notices)
            return
        for mark, words in MORALE_MARKS:
            if self.morale <= mark < before:
                said = words.format(round(self.morale))
                if notices is None:
                    self.notice = said
                else:
                    notices.append(said)
                break

    def pay_wages(self, notices):
        """At dawn, the officers' wages, and on payday the sailors' week, as far as the purse goes. Whatever is
        left unpaid costs heart; a day of full pay and full rations brings some back, and a tot of drink more."""
        payday = self.weekday == PAYDAY
        due = sum(officer.wage for officer in self.officers) + (self.wages if payday else 0)
        unpaid = 0
        for officer in self.officers:
            if self.hold.coins >= officer.wage:
                self.hold.coins -= officer.wage
            else:
                unpaid += officer.wage
        if payday:
            paid = min(self.crew, self.hold.coins // self.weekly_pay)
            self.hold.coins -= paid * self.weekly_pay
            unpaid += (self.crew - paid) * self.weekly_pay
        self.owed += unpaid
        if unpaid:
            when = "on payday" if payday else "at dawn"
            notices.append(f"Your purse couldn't pay {unpaid:,} coins of the crew's wages {when}: they lose heart.")
            self.dishearten(MORALE["unpaid"] * unpaid / due, notices)
        elif self.company and not self.short_day and not self.owed:
            self.hearten(MORALE["content"])
        self.short_day = False
        self.tot()

    def amends_price(self, generous=False):
        """What making amends costs: the wages owed, and interest on them, more if generous."""
        return ceil(self.owed * (1 + MORALE["amends_generous" if generous else "amends_interest"]))

    def make_amends(self, generous=False):
        """Pay the crew the wages they were owed, with interest: their heart can come back again. Generous
        amends win some back at once."""
        if not self.owed:
            self.notice = "The crew is owed nothing."
            return
        price = self.amends_price(generous)
        if self.hold.coins < price:
            self.notice = f"Making amends costs {price:,} coins: the {self.owed:,} owed and interest."
            return
        self.hold.coins -= price
        self.owed = 0
        if generous:
            self.hearten(MORALE["amends"])
            self.notice = f"You pay the crew what they were owed and half again, {price:,} coins. They take heart."
        else:
            self.notice = f"You pay the crew what they were owed, {price:,} coins with interest. The grumbling stops."

    def tot(self):
        """A tot of the best drink aboard, at its ration, to cheer the crew at dawn."""
        drinks = [key for key, store in STORES.items()
                  if store.get("cheer") and self.stores.get(key, 0) > 0 and self.ration(key) > 0]
        if not drinks or not self.company or self.vessel is RAFT:
            return
        key = max(drinks, key=lambda drink: STORES[drink]["cheer"])
        drawn = self.tots.get(key, 0.0) + MORALE["tot_hours"] / self.store_hours(key)
        used = min(self.stores[key], int(drawn))
        self.stores[key] -= used
        self.tots[key] = drawn - used if self.stores[key] else 0.0
        self.hearten(STORES[key]["cheer"] * self.ration(key))

    def shortfall(self):
        """How far short of a full ration of food or water the crew goes: out of either is a whole ration."""
        return max(1.0 if not self.hold.supplies[product] else max(0.0, 1 - self.ration(product.key))
                   for product in SUPPLIES)

    def mood(self, hours):
        """At sea: short rations wear down the crew's heart once they've gone short a while; generous ones
        lift it."""
        if not self.company:
            self.short_hours = 0.0
            return
        short = self.shortfall()
        if short > 0:
            self.short_hours += hours
            self.short_day = True
            over = min(hours, self.short_hours - MORALE["short_grace"])
            if over > 0:
                self.dishearten(MORALE["short"] * short / 0.5 * over)
        else:
            self.short_hours = 0.0
            self.hearten(MORALE["generous"] * hours
                         * sum(max(0.0, self.ration(product.key) - 1) for product in SUPPLIES))

    def desertions(self, port):
        """At a landfall a discontented crew may lose some hands to the town, more the lower their heart;
        at a quarter or below, they go with what they can carry. A master at arms keeps more of them."""
        if not self.crew or self.morale > MORALE["desert"]:
            return
        fall = (MORALE["desert"] - self.morale) / MORALE["desert"]  # 0 at the mark, 1 at nothing
        chance = (MORALE["desert_chance"] + (1 - MORALE["desert_chance"]) * fall) * self.lessened("desertion", "arms")
        chance *= max(0.0, 1 - MORALE["pay_loyalty"] * self.pay_above)  # the better paid, the more loyal
        if self.random.random() >= chance:
            return
        gone = self.random.randint(1, max(1, round(self.crew * fall / 2)))
        self.crew -= gone
        self.inns[port] = self.inns.get(port, 0) + gone
        hands = "a sailor" if gone == 1 else f"{gone} sailors"
        robbing = self.pay <= MORALE["robbed_at"] or (self.morale <= MORALE["steal"] and self.pay < MORALE["honest_from"])
        if not robbing:
            self.notice = f"At {port}, {hands} deserted, sick of the ship."
            return
        bales = self.carry_off(gone * MORALE["steal_bales"])
        coins = min(self.hold.coins, gone * MORALE["steal_coins"])
        self.hold.coins -= coins
        took = [f"{bales} bale{'s' * (bales != 1)} of cargo" if bales else "", f"{coins:,} coins" if coins else ""]
        took = " and ".join(word for word in took if word)
        self.notice = f"At {port}, {hands} deserted" + (f", taking {took} with them." if took else ".")
        if took:
            ledger.mark(self, "ledger", "Deserters robbed you", f"{hands.capitalize()}, at {port}", took)

    def carry_off(self, bales):
        """Deserters take up to this many bales of cargo, at random from what's aboard. Returns how many."""
        taken = 0
        while taken < bales and any(self.hold.wares.values()):
            product = self.random.choices(list(self.hold.wares), weights=list(self.hold.wares.values()))[0]
            self.hold.paid[product] = self.hold.paid.get(product, 0.0) - self.hold.average_cost(product)
            self.hold.wares[product] -= 1
            if not self.hold.wares[product]:
                self.hold.paid[product] = 0.0
            taken += 1
        return taken

    def mutiny(self, notices=None):
        """The crew's heart gone, they take the ship, cargo, stores and all, and leave you the raft with a few
        days' food and water. Your purse stays with you."""
        lost, where = self.ship_name, self.docked.name if self.docked else None
        self.lose_jobs(f"lost with your {lost}", notices)
        self.vessel, self.hull, self.sail, self.spread = RAFT, MAX_HULL, len(SAIL_SETTINGS) - 1, 1.0
        self.dismasted, self.strain, self.awning = False, 0.0, False
        self.flag = self.home = None
        self.bowline_time = self.hands_time = 0.0
        self.tack_to = None
        self.crew = 0
        self.officers.clear()
        self.hold.wares = dict.fromkeys(WARES, 0)
        self.hold.paid = dict.fromkeys(WARES, 0.0)
        self.hold.cargo_limit, self.hold.supply_limit = RAFT.cargo, RAFT.stores
        for product in SUPPLIES:
            self.hold.supplies[product] = min(self.hold.supplies[product],
                                              ECONOMY["start"]["supplies"].get(product.key, 0))
        self.stores, self.store_time, self.tots = {}, {}, {}
        self.lumber = min(self.lumber, 2)
        self.morale, self.short_hours, self.short_day, self.owed = MORALE["start"], 0.0, False, 0
        if where is None:
            self.stop()
        said = (f"Mutiny! The crew took your {lost} and sailed off, leaving you the raft on the quay at {where}."
                if where else f"Mutiny! The crew took your {lost} and set you adrift on a raft.")
        if notices is None:
            self.notice = said
        else:
            notices.append(said)
        ledger.mark(self, "wreck", f"Lost the {lost} to mutiny", f"At {where}" if where else "At sea",
                    "Cargo and stores went with her")

    def gossip(self):
        """Buy a round in the inn's back room for whoever sits at the table (at_table), and hear only from them: a
        merchant tells what another port is paying (and now and then of a book for sale), a sailor the
        weather, the sea's news and its lore, an old seadog one of his tales.
        Return (ledger entry, spoken words) pairs in telling order.
        A forecast read by your own navigator stays in the narrator's voice."""
        port = self.ashore("inn")
        if port is None:
            return
        if self.hold.coins < GOSSIP_PRICE:
            self.notice = "You can't stand a round."
            return
        guest = self.at_table(port)
        if guest is None:
            self.notice = "The back room's table stands empty. Nobody to stand a round for; come back in a while."
            return
        self.hold.coins -= GOSSIP_PRICE
        lines = []
        if guest == "merchant":
            here = self.on_offer(port)
            elsewhere = [name for name in self.markets if name != port]
            other = self.random.choice(elsewhere)
            product, gap = best_ware(here, self.on_offer(other))
            if product is not None and gap > 0:
                _, sell = self.markets[other][product].prices(product)
                self.tell("rumour", f"A merchant from {other} says {product.name.lower()} sells there for {sell}, "
                                    f"{gap} more than it costs in {port}.")
                words = (f"Take {product.name.lower()} to {other}. They pay {sell} there, "
                         f"{gap} more than you pay here in {port}.")
            else:
                words = f"I came from {other}. Nothing you can buy in {port} pays there this week."
                self.tell("rumour", f"A merchant from {other} grumbles that nothing from {port} pays there this week.")
            lines.append((self.news[0], words))
            where = self.book_port()
            if where and where != port and self.atlantic.random() < BOOK["rumour"]:
                clerk = (f"The merchant adds that the {CHART_HOUSE_OF.get(where, 'chart house')} at "
                         f"{where} has a copy of {BOOK['title']} to sell: the learning of the weather, for a "
                         f"navigator who can read it.")
                self.tell("rumour", clerk, show=False)
                lines.append((self.news[0], f"Ask at the {CHART_HOUSE_OF.get(where, 'chart house')} at {where}. "
                              f"They have a copy of {BOOK['title']} for sale. A navigator can read the weather in it."))
                self.notice = f"{self.notice} {clerk}"
        else:
            self.notice = ""
        if guest == "sailor":  # only the one in the chair talks: a sailor's weather and the sea's news
            weather = self.weather_wise()
            if weather:
                self.tell("rumour", weather, show=False)
                lines.append((self.news[0], None))
                self.notice = f"{self.notice} {weather}"
            heard = self.hearsay("A sailor at the inn")
            if heard:
                self.notice = f"{self.notice} {heard}"
                lines.append((self.news[0], heard.removeprefix("A sailor at the inn brings word: ")))
        lore = self.sea_talk(port, guest)
        if lore:
            lines.append(lore)
        self.notice = self.notice.strip()
        return lines

    def table_day(self, hours=None):
        """The back room's day and the hour in it: a day runs from 2 in the morning to 2 the next, so a late
        evening's company stays past midnight."""
        hours = self.hours if hours is None else hours
        day = int((hours - 2) // 24)
        return day, hours - 24 * day

    def table_visits(self, port, day):
        """Who comes to the back room's table on a day, as (from, to, who) in hours of that day (data/lore.toml
        [table]): one of the old seadogs for an hour or two of the evening, and between the opening and the
        closing hour merchants and sailors by turns, each for an hour or more, with the table now and then
        empty between them. Drawn from the day's own chances, so it costs the voyage's chances nothing."""
        chances = Random(day * 7919 + crc32(port.encode()))
        start = chances.randint(*TABLE["seadog_from"])
        visits = [(start, start + chances.randint(*TABLE["seadog_stay"]), chances.choice(SEADOGS))]
        hour = TABLE["opens"]
        while hour < TABLE["closes"]:
            if chances.random() < TABLE["empty"]:
                hour += chances.randint(1, TABLE["empty_most"])
                continue
            stay = chances.randint(*TABLE["stay"])
            visits.append((hour, min(hour + stay, TABLE["closes"]), chances.choice(("merchant", "sailor"))))
            hour += stay
        return visits

    def at_table(self, port, hours=None):
        """Who sits at the back room's table now: "merchant", "sailor", one of SEADOGS, or None. A seadog's visit
        comes before anyone else's, and once he has told his tale he is gone for the day."""
        day, hour = self.table_day(hours)
        gone = self.tale_told[2] if self.tale_told and self.tale_told[:2] == (port, day) else None
        here = [who for start, end, who in self.table_visits(port, day) if start <= hour < end and who != gone]
        seadogs = [who for who in here if who in SEADOGS]
        return (seadogs or here or [None])[0]

    def wait_at_inn(self):
        """Sit an hour in the back room and see who comes in."""
        if self.ashore("inn") is None or self.port_hours > 0:
            return
        self.spend(1.0)
        self.notice = "You sit an hour over a cup and watch the door."

    def sea_talk(self, port, guest):
        """What the guest at the table tells with your round, besides the merchant's prices: a sailor's word on
        the sea round here (data/lore.toml), or an old seadog's tale, each once a voyage, told at the
        near table. A tale takes him two or three hours to tell, and then he leaves for the day."""
        chances = Random(int(self.hours * 3600) + 7919 * len(port))
        sea = self.sea.key
        if guest == "sailor":
            lines = [line["words"] for line in LORE["sailors"] if sea in line.get("seas", (sea,))]
            if lines:
                words = chances.choice(lines)
                self.tell("rumour", words, show=False)
                self.notice = f"{self.notice} {words}"
                _, _, spoken = words.partition(" says ")
                return self.news[0], spoken[:1].upper() + spoken[1:] or None
            return
        if guest not in SEADOGS:
            return
        untold = [tale for tale in LORE["tales"] if sea in tale.get("seas", (sea,)) and tale["title"] not in self.tales]
        if not untold:
            self.notice = f"{self.notice} The old seadog nods to you over his cup; he has told you every tale he knows of these waters."
            return
        tale = chances.choice(untold)
        self.tales.append(tale["title"])
        self.tale_told = (port, self.table_day()[0], guest)
        self.spend(chances.uniform(*TABLE["tale_hours"]))  # a tale takes its time, and then he takes his leave
        self.seadog = (tale["title"], " ".join(tale["words"].split()), guest)
        self.tell("rumour", f"An old seadog's tale, {tale['title']}: {self.seadog[1]}", show=False)
        return self.news[0], self.seadog[1]

    def deposit(self, quantity):
        if self.ashore("bank") is None:
            return
        amount = self.hold.coins if quantity is None else min(quantity, self.hold.coins)
        if amount <= 0:
            self.notice = "Your purse is empty."
            return
        self.hold.coins -= amount
        self.account.deposit += amount
        self.notice = f"Deposited {amount:,} coins with the house."

    # --- the house's warehouse ([warehouse] in economy.toml)
    def kept(self, port=None):
        """What lies in the house's warehouse at a port (the docked one by default), as {product: units}."""
        port = port or (self.docked.name if self.docked else None)
        return {GOODS[key]: units for key, units in self.stored.get(port, {}).items() if units and key in GOODS}

    def warehouse_room(self, port=None):
        """Bales of room left in the warehouse at a port."""
        return WAREHOUSE["room"] - sum(self.kept(port).values())

    def rent_due(self, port=None):
        """Whole coins of rent owed on the warehouse at a port."""
        return ceil(self.rent.get(port or (self.docked.name if self.docked else None), 0.0) - 1e-9)

    def store(self, product, quantity=None):
        """Put wares from the hold into the house's warehouse here: up to quantity, None for all you may.
        A guild's promised bales stay aboard. What they cost you goes with them, for when they come back."""
        port = self.ashore("bank")
        if port is None or product not in WARES:
            return
        free = self.hold.wares.get(product, 0) - self.hold.reserved.get(product, 0)
        units = min(free, self.warehouse_room(port), free if quantity is None else quantity)
        if units <= 0:
            self.notice = ("The warehouse is full." if free > 0 else
                           f"You have no {product.called} aboard to store." if not self.hold.wares.get(product)
                           else f"The {product.called} aboard is promised to a guild.")
            return
        cost = self.hold.paid.get(product, 0.0) * units / self.hold.wares[product]
        self.hold.wares[product] -= units
        self.hold.paid[product] = self.hold.paid.get(product, 0.0) - cost
        kept = self.stored.setdefault(port, {})
        kept[product.key] = kept.get(product.key, 0) + units
        paid = self.stored_paid.setdefault(port, {})
        paid[product.key] = paid.get(product.key, 0.0) + cost
        self.notice = (f"Stored {units} bale{'s' * (units != 1)} of {product.called} in the house's warehouse; "
                       f"rent {WAREHOUSE['rent'] * 7 * units:g} coins a week.")

    def take(self, product, quantity=None):
        """Take wares from the house's warehouse here back into the hold, once the rent here is paid."""
        port = self.ashore("bank")
        if port is None:
            return
        kept = self.stored.get(port, {}).get(product.key, 0)
        due = self.rent_due(port)
        if due and self.hold.coins < due:
            self.notice = f"The house wants its rent, {due} coins, before anything leaves the warehouse."
            return
        room = self.hold.cargo_limit - self.hold.cargo
        units = min(kept, room, kept if quantity is None else quantity)
        if units <= 0:
            self.notice = "Your cargo hold is full." if kept else f"You have no {product.called} stored here."
            return
        if due:
            self.hold.coins -= due
        self.rent.pop(port, None)
        cost = self.stored_paid.get(port, {}).get(product.key, 0.0) * units / kept
        self.stored[port][product.key] = kept - units
        self.stored_paid[port][product.key] -= cost
        if not self.stored[port][product.key]:
            del self.stored[port][product.key], self.stored_paid[port][product.key]
        self.hold.wares[product] = self.hold.wares.get(product, 0) + units
        self.hold.paid[product] = self.hold.paid.get(product, 0.0) + cost
        paid = f", after {due} coins of rent" if due else ""
        self.notice = f"Took {units} bale{'s' * (units != 1)} of {product.called} from the warehouse{paid}."

    def withdraw(self, quantity):
        if self.ashore("bank") is None:
            return
        held = floor(self.account.deposit)
        amount = held if quantity is None else min(quantity, held)
        if amount <= 0:
            self.notice = "You have nothing on deposit."
            return
        self.account.deposit -= amount
        self.hold.coins += amount
        self.notice = f"Withdrew {amount:,} coins."

    def borrow(self, quantity):
        if self.ashore("bank") is None:
            return
        room = max(0, self.credit_limit() - ceil(self.account.debt))
        amount = room if quantity is None else min(quantity, room)
        if amount <= 0:
            self.notice = "The house will lend you no more."
            return
        self.account.debt += amount
        self.hold.coins += amount
        self.notice = f"Borrowed {amount:,} coins at {percent(self.rates()[1])} a day."

    def repay(self, quantity):
        if self.ashore("bank") is None:
            return
        owed = ceil(self.account.debt)
        amount = min(owed, self.hold.coins) if quantity is None else min(quantity, owed, self.hold.coins)
        if not owed:
            self.notice = "You owe the house nothing."
        elif amount <= 0:
            self.notice = "Your purse is empty."
        else:
            self.hold.coins -= amount
            self.account.debt = max(0.0, self.account.debt - amount)
            self.notice = "Debt cleared." if not self.account.debt else f"Repaid {amount:,} coins."

    def buy_shares(self, venture, quantity=1):
        if self.ashore("bank") is None:
            return
        price, _ = venture.prices()
        free = venture.shares - self.account.held(venture)
        count = min(free, self.hold.coins // price)
        if quantity is not None:
            count = min(count, quantity)
        if not free:
            self.notice = f"You already own every share in the {venture.name}."
        elif not count:
            self.notice = "You don't have enough coins."
        else:
            self.hold.coins -= count * price
            self.account.shares[venture.name] = self.account.held(venture) + count
            self.notice = f"Bought {count} share{'s' * (count > 1)} in the {venture.name} for {count * price:,} coins."

    def sell_shares(self, venture, quantity=1):
        if self.ashore("bank") is None:
            return
        _, price = venture.prices()
        held = self.account.held(venture)
        count = held if quantity is None else min(held, quantity)
        if not count:
            self.notice = f"You own no shares in the {venture.name}."
            return
        self.hold.coins += count * price
        self.account.shares[venture.name] = held - count
        self.notice = f"Sold {count} share{'s' * (count > 1)} in the {venture.name} for {count * price:,} coins."

    def new_day(self):
        """Wages, interest, the markets' drift and fresh faces at the inns. A nation whose taxes have weighed
        on trade a long while has slow markets: what is bought out comes back late."""
        self.strife()
        for key, crown in self.crowns.items():
            crown.new_day(key, self.random, self.thriving(key), self.people(key), wars.cost(self.wars, key))
        wars.muster(self.garrisons, self.wars, self.crises,
                    {key for key, crown in self.crowns.items() if crown.short(key)})
        # The towns' day after the crowns', so a plague is the news its realm is left with.
        # What befalls your ship is the dawn's notice. What befalls the towns waits, unheard, until someone tells
        # you: a sailor at the inn, a ship you hail, or your own eyes when you put in at the town.
        notices = []
        self.turn_of_year(notices)
        here = set(self.sea.port_names.values())
        for port, news, _, disaster in fortunes.new_day(self.prosperity, self.population, self.day, self.random,
                                                        self.raised()):
            self.crown(port).news = news
            for trade, change in disaster.get("trades", {}).items():
                trades.move_trade(self.trades[port], self.listings(port), trade, change)
            self.happened(port, news)
        for port, levels in self.trades.items():
            listings = self.listings(port)
            moved = trades.boom(levels, listings, self.random)
            if moved and port in here:
                self.happened(port, trades.news(*moved, port))
            crown = self.crown(port)
            trades.settle(levels, listings, self.level(port), crown.squeeze if crown else 0.0,
                          wars.lift(self.wars, self.crises, NATION_OF.get(port)), self.winter_prices(port))
        for port, listings in (*self.markets.items(), *self.rare.items()):
            crown = self.crown(port)
            for listing in listings.values():
                listing.drift(DRIFT * (crown.drift if crown else 1.0))
        for port in self.sea.ports:
            usual = port.sailors
            back, jitter = ECONOMY["crew"]["inn_return"], ECONOMY["crew"]["inn_jitter"]
            self.inns[port.name] = max(0, round(self.inns.get(port.name, 0) * (1 - back) + usual * back
                                                + self.random.randint(-jitter, jitter)))
        self.account.accrue(self.rates())
        for port, kept in self.stored.items():  # the house's rent on what lies in its warehouses
            bales = sum(kept.values())
            if bales:
                self.rent[port] = self.rent.get(port, 0.0) + WAREHOUSE["rent"] * bales
        self.work_projects()
        self.pay_wages(notices)
        self.overdue_jobs(notices)
        seized = self.account.seize(self.credit_limit(), self.ventures)
        if seized:
            notices.append(seized)
        if notices:
            self.notice = " ".join(notices)
        ledger.record_day(self)

    # --- wars and crises (wars.py)
    def temper(self, sea):
        """The winter's temper in a sea, in words, or "" for an ordinary winter or a sea the Atlantic spares."""
        side = "north" if sea in NORTH else "south" if sea in SOUTH else None
        return WINTER_TEMPER[side][self.winter_band()] if side else ""

    def word_of_winter(self):
        """As winter comes, word of how it goes in the other Atlantic seas, and what it does to their prices,
        filed in the News: the world's conditions, heard of rather than seen."""
        band = self.winter_band()
        if band == "ordinary":
            return
        for sea in SEAS:
            temper = self.temper(sea.key)
            if sea is self.sea or not temper:
                continue
            dear = "dear" if (band in ("hard", "cold")) == (sea.key in NORTH) else "cheap"
            goods = "grain, furs, firewood and drink" if sea.key in NORTH else "grain and wine"
            self.tell("news", f"Word from {sea.name}: {temper}. {goods.capitalize()} are {dear} there.", show=False)

    def weather_wise(self):
        """The inn's talk of the coming winter, from the autumn's turn (1 October) to the winter's height:
        old sailors' signs, right about three times in four; a navigator who knows the sky reads them truly.
        Returns a line, or None out of season or when nobody speaks of it."""
        when = almanac.of_year(self.day)
        draw, height = almanac.NAO["draw_day"], almanac.HEIGHTS[0][1]
        if not (when >= draw or when <= height):
            return None
        band = self.winter_band()  # drawn by now, and with it the Atlantic's own chances
        chance = self.atlantic
        if chance.random() >= 0.5:
            return None
        hard = band in ("hard", "cold") if band != "ordinary" else chance.random() < 0.5
        reader = self.forecaster()
        if reader is not None:
            you = reader.captain
            who, hear, reckon = ("You", "hear", "reckon") if you else \
                (f"Your {reader.job}, {reader.name},", "hears", "reckons")
            if band == "ordinary":
                return f"{who} {'read' if you else 'reads'} the signs and {reckon} on an ordinary winter."
            sign = chance.choice(SIGNS["hard" if hard else "soft"])
            winter = ("a hard winter in the north, and storms in the south" if hard else
                      "a mild, stormy winter in the north, and a quiet one in the south")
            return f"{who} {hear} that {sign}, and {reckon} on {winter}."
        if chance.random() >= almanac.NAO["truth"]:
            hard = not hard
        sign = chance.choice(SIGNS["hard" if hard else "soft"])
        return (f"An old sailor swears {sign}: "
                f"{'a hard winter is coming, mark him' if hard else 'a soft winter this year, he says'}.")

    def binding(self, volume):
        editions = BINDINGS[volume]
        key = self.bindings.get(volume)
        return key if key in editions and key in self.bought_bindings else next(iter(editions))

    def bind_book(self, volume, key):
        """Keep the text and all study progress when changing the boards."""
        shop = "chandler" if volume == "ledger" else "charthouse"
        if key not in BINDINGS.get(volume, {}) or not self.ashore(shop):
            return
        if volume != "ledger" and not getattr(self, volume):
            return
        edition = BINDINGS[volume][key]
        price = 0 if key in self.bought_bindings else edition["price"]
        if self.hold.coins < price:
            self.notice = f"You need {price:,} coins for this binding."
            return
        self.hold.coins -= price
        if price:
            self.bought_bindings.add(key)
        self.bindings[volume] = key
        title = {"ledger": "ledger", "book": "Meteorologica", "rutter": "rutter"}[volume]
        self.notice = f"{edition['name']} now binds your {title}."

    def book_port(self):
        """Where this Atlantic year's copy of the Meteorologica is for sale, or None once it is yours."""
        if self.book:
            return None
        self.nao_index()  # the year drawn, and the Atlantic's own chances with it
        ports = BOOK["ports"]
        return ports[hash((almanac.nao_year(self.day), len(ports))) % len(ports)]

    def buy_book(self):
        """Buy the Meteorologica at the chart house that has it this year."""
        port = self.ashore("charthouse")
        if port is None or self.book_port() != port:
            return
        if self.hold.coins < BOOK["price"]:
            self.notice = f"The {CHART_HOUSE_OF[port]}'s copy of {BOOK['title']} costs {BOOK['price']:,} coins. You're short."
            return
        self.hold.coins -= BOOK["price"]
        self.book = True
        reader = self.student()
        self.notice = (f"You buy the {CHART_HOUSE_OF[port]}'s copy of {BOOK['title']}. " +
                       (f"{'You begin' if reader.captain else reader.name + ' begins'} to study it." if reader else
                        f"Only a navigator of level {BOOK['study_level']} can make sense of it.") +
                       " Read it in your ledger (L), on the Books page.")

    def sells_rutter(self, port):
        """Whether a port's chart house sells the pilot's rutter: those of the north and of Iberia do."""
        return port in CHART_HOUSE_OF and STYLE_OF[port] in RUTTER["book"]["styles"]

    def buy_rutter(self):
        """Buy the pilot's rutter at a chart house that sells it."""
        port = self.ashore("charthouse")
        if port is None or self.rutter or not self.sells_rutter(port):
            return
        price = RUTTER["book"]["price"]
        if self.hold.coins < price:
            self.notice = f"{RUTTER['title']} costs {price:,} coins. You're short."
            return
        self.hold.coins -= price
        self.rutter = True
        self.notice = (f"You buy {RUTTER['title']}. Its races are marked on the deck chart. "
                       "Find its races and shoals on the chart table, and read it on the Books page of your ledger (L).")

    def student(self):
        """Who aboard can study the book: the best navigator, if they know navigation well enough."""
        reader = self.doer("navigation")
        return reader if reader.level("navigation") >= BOOK["study_level"] else None

    def forecaster(self):
        """Whoever aboard has read the Meteorologica, or None."""
        return next((person for person in self.aboard() if person.name == self.meteorologist), None)

    def study(self, hours):
        """The book's reader studies it as the hours pass, at sea or in port, until they have mastered it."""
        if not self.book or self.forecaster() is not None:
            return
        reader = self.student()
        if reader is None:
            return
        self.studied += hours
        if self.studied >= BOOK["study_days"] * HOURS_PER_DAY:
            self.meteorologist, self.studied = reader.name, 0.0
            who = "You have" if reader.captain else f"{reader.name}, your {reader.job}, has"
            self.tell("news", f"{who} mastered {BOOK['title']}: the coming winter can be read from the signs.")

    def winter_prices(self, port):
        """How a hard or mild winter moves prices in a port's sea: a good's key to a share more (or less)."""
        hard = almanac.hardness(SEA_OF_PORT.get(port), self.nao_index(), self.day)
        return {key: share * hard for key, share in almanac.NAO["goods"].items()} if hard else None

    def turn_of_year(self, notices):
        """The dawn's word of a new season in this sea: the day's notice, and filed in the News."""
        if self.day <= 0:
            return
        now = almanac.season(self.day)
        if now != almanac.season(self.day - 1):
            words = SEASON_WORDS[now].format(sea=self.sea.name)
            temper = self.temper(self.sea.key)
            if temper and (now == "winter" or almanac.band(self.nao_index()) in ("hard", "wild")):
                words = f"{words} They say it will be {temper} this year." if now != "winter" else \
                    f"{words[:-1]}: {temper} this year."
            self.tell("news", words, show=False)
            notices.append(words)
            if now == "winter":
                self.word_of_winter()

    def strife(self):
        """The dawn's wars and crises: those that end, and those that break out, with their news; then each
        crown's levy for them. A war or crisis touching your flag or this sea is the dawn's news at once;
        word of the rest waits to be told, like any news of a town."""
        here = {NATION_OF[port.name] for port in self.sea.ports}
        for kind, realms, index in wars.new_day(self.wars, self.crises, self.random, list(self.crowns)):
            names = [NATIONS[key].name for key in realms]
            if kind == "war":
                words = f"War: {names[0]} and {names[1]} are at war."
            elif kind == "peace":
                words = self.make_peace(*realms)
            elif kind == "crisis":
                words = f"{NATIONS[realms[0]].called}: {wars.CRISES[index]['what']}."
                crown = self.crowns[realms[0]]
                crown.treasury -= round(UPKEEP[realms[0]] * wars.outlay(index, self.random))
            else:
                words = f"{NATIONS[realms[0]].called} is past its troubles: {wars.CRISES[index]['what']} no longer."
            if kind in ("war", "crisis"):
                jump = wars.outbreak(kind, index)
                for port, nation in NATION_OF.items():
                    if nation in realms and port in self.trades:
                        for trade, change in jump.items():
                            trades.move_trade(self.trades[port], self.listings(port), trade, change)
            for key in realms:
                self.crowns[key].news = words
            if self.flag in realms or here & set(realms):
                self.tell("news", words, show=False)
            else:
                port = next((port for port, nation in NATION_OF.items() if nation == realms[0]), None)
                if port:
                    self.happened(port, words)
        self.set_levies()

    def make_peace(self, a, b):
        """A war ends: the weaker realm by power pays the stronger an indemnity. Returns the news."""
        stronger, weaker = wars.terms(self.garrisons, a, b)
        paid = max(0, min(round(UPKEEP[weaker] * GARRISON_RULES["indemnity"]),
                          round(self.crowns[weaker].treasury)))
        self.crowns[weaker].treasury -= paid
        self.crowns[stronger].treasury += paid
        words = f"Peace between {NATIONS[a].name} and {NATIONS[b].name}."
        if paid:
            words += f" {NATIONS[weaker].called} pays {NATIONS[stronger].called} {paid:,} to end it."
        return words

    def port_report(self, port):
        """A port's garrison and people from the chancery's report, as (men, people, the report's day), when
        a report no older than report_fresh days has them; else None."""
        report = self.report
        if not report or self.day - report["day"] > NATION_RULES["report_fresh"]:
            return None
        found = report.get("ports", {}).get(port)
        return (*found, report["day"]) if found else None

    def power(self, key):
        """A realm's power in points: a point for every hundred soldiers (warships will count later)."""
        return wars.power(self.garrisons, key)

    def soldiers(self, key):
        """The men of all a realm's garrisons."""
        return wars.soldiers(self.garrisons, key)

    def set_levies(self):
        """Each crown's levy on its customs for its wars and crisis, as they stand."""
        for key, crown in self.crowns.items():
            crown.levy = wars.levy(self.wars, self.crises, key)

    def banned(self, port):
        """Why a port's market and guildhall won't deal with you, or '': your flag is its realm's enemy."""
        realm = NATION_OF.get(port)
        if self.flag and realm and wars.at_war(self.wars, self.flag, realm):
            return (f"{NATIONS[realm].called} is at war with {NATIONS[self.flag].name}: no one here will deal "
                    f"with a ship under the {NATIONS[self.flag].adjective} flag.")
        return ""

    def strife_words(self, key):
        """A realm's wars and crisis, in a few words: "at war with England; its lords in revolt", or ''."""
        parts = []
        foes = wars.enemies(self.wars, key)
        if foes:
            parts.append("at war with " + " and ".join(NATIONS[foe].name for foe in foes))
        if key in self.crises:
            parts.append(wars.crisis_words(self.crises, key))
        return "; ".join(parts)

    def stop(self):
        self.velocity.update(0, 0)
        self.speed = 0

    def happened(self, port, words):
        """News of a town, kept unheard until someone tells you."""
        self.unheard.insert(0, (self.day, words, port))
        del self.unheard[MOST_UNHEARD:]

    def hearsay(self, teller):
        """The freshest news you haven't heard, from any sea, told by teller ("A sailor at the inn") and filed
        as news; returns the words told, or ''. Word older than HEARSAY_DAYS is stale, and nobody tells it."""
        for entry in self.unheard:
            if self.day - entry[0] <= HEARSAY_DAYS:
                self.unheard.remove(entry)
                told = f"{teller} brings word: {entry[1]}"
                self.tell("news", told, show=False)
                return told
        return ""

    def see_ashore(self, port):
        """Put in at a town, and see for yourself what has befallen it: its unheard news. Where it has a
        counting house, collect the house's letters on your ventures. Both are filed; the news is kept in quay
        for every place in the port to show, the letters in post for the counting house alone."""
        self.quay, self.post = [], []
        for entry in [entry for entry in self.unheard if len(entry) > 2 and entry[2] == port]:
            self.unheard.remove(entry)
            seen = f"On the quay at {port}: {entry[1]}"
            self.tell("news", seen, show=False)
            self.quay.append(seen)
        if "bank" in self.sea.port(port).amenities:
            for _, words, written in self.letters:
                letter = f"A letter from the house's factor at {written}: {words}"
                self.tell("ventures", letter, show=False)
                self.post.append(letter)
            self.letters = []

    def write_letter(self, port, words):
        """The house's factor at port writes to you of a venture: the letter waits at a counting house."""
        self.letters.append((self.day, words, port))
        del self.letters[:-MOST_LETTERS]

    def hail(self, ship):
        """Speak a passing merchant ship: her master tells what she carries and what it fetches where she's
        bound (a rumour), and his crew any word from abroad (news)."""
        if self.docked or ship.position.distance_to(self.position) > HAIL_RANGE:
            self.notice = f"The {ship.name} is too far off to hail."
            return
        if self.hours - self.hailed.get(ship.name, -99.0) < HAIL_HOURS:
            self.notice = f"The {ship.name}'s master has told you all he knows."
            return
        self.hailed[ship.name] = self.hours
        if ship.destination is None:
            words = f"The {ship.name}'s master calls across that she lies waiting to load at {ship.port.name}."
        elif ship.cargo and self.markets.get(ship.destination.name, {}).get(ship.cargo[0]):
            product, _, _ = ship.cargo
            _, sell = self.markets[ship.destination.name][product].prices(product)
            words = (f"The {ship.name}'s master calls across: {product.name.lower()} from {ship.port.name}, "
                     f"bound for {ship.destination.name}, where he reckons it fetches {sell}.")
        else:
            words = (f"The {ship.name}'s master calls across: in ballast for {ship.destination.name}, for nothing "
                     f"in {ship.port.name} pays there this week.")
        self.tell("rumour", words)
        heard = self.hearsay(f"The {ship.name}'s crew")
        if heard:
            self.notice = f"{words} {heard}"

    def on_charts(self, name):
        """Whether a port is on your charts: in the sea you began in, sighted, or shown you."""
        return name in self.charted

    def discover(self):
        """Ports come onto your charts as she comes within sight of them. Returns the names sighted now."""
        sighted = [port.name for port in self.chart.ports
                   if port.name not in self.charted and self.position.distance_to(port.position) <= SIGHT]
        for name in sighted:
            self.charted.add(name)
            self.heard.discard(name)
            self.signs.pop(name, None)
            self.tell("news", f"{name} in sight. It's on your charts now.")
        return sighted

    def hear_of(self, words):
        """Any port named in words that isn't on your charts is heard of: you know the name, not where it lies."""
        for name in PORT_WORDS.findall(words):
            if name not in self.charted:
                self.heard.add(name)

    def tell(self, tag, words, show=True):
        """File a line of news under a tag of NEWS_TAGS; with show, it is also the notice of the moment."""
        self.hear_of(words)
        self.news.insert(0, (self.hours, tag, words))
        del self.news[MOST_NEWS:]
        if show:
            self.notice = words

    def finish(self, notice):
        self.notice = notice
        self.water_read_time = self.bowline_time = self.hands_time = 0.0
        self.tack_to = None
        self.stop()

    def skill_fatigue(self, amount, skill):
        """The fatigue a skill's work costs: less the better the best hand aboard at it knows the work, down to
        a quarter of it."""
        return amount * max(0.25, 1 - ORDERS["fatigue_skill"] * self.best(skill))

    def tire(self, amount, skill):
        """Tire the ship's company by a skill's work; returns the words saying how much, for a notice."""
        cost = self.skill_fatigue(amount, skill)
        self.fatigue = min(MAX_FATIGUE, self.fatigue + cost)
        return f" Fatigue +{cost:.0f}." if cost >= 2 else f" Fatigue +{cost:.1f}."

    def read_water(self):
        if self.failed:
            return
        # The best seaman aboard reads it longer, and spares you the strain.
        self.tire(ORDERS["read_fatigue"], "seamanship")
        if self.skill_recovery > 0:
            self.fatigue = min(MAX_FATIGUE, self.fatigue + self.read_strain())
            self.notice = "Repeatedly reading the water adds fatigue."
        self.water_read_time = self.read_hours()
        self.skill_recovery = SKILL_RECOVERY_SECONDS
        if self.docked:
            return
        told = [self.tide_words(), self.shoal_words(), self.land_signs()]
        told = [words for words in told if words]
        if told:
            self.notice = " ".join(told)

    # --- what the water tells: the tide, the shoals and signs of land (Roger: reading should pay)
    def tide_words(self):
        """The tide's stream where she is, fair or foul for her heading, and when it turns; None without tides."""
        key = self.sea.key
        if not waters.tidal(key):
            return None
        flow = waters.tide(key, self.hours)
        turns = waters.turns_in(key, self.hours)
        when = f"it turns in {turns:.0f} h" if turns >= 1 else "it is near the turn"
        if flow.length() < 0.15:
            return f"Slack water; {when}."
        which = "flood" if waters.stream(self.hours, waters.TIDES[key]["phase"]) > 0 else "ebb"
        forward = Vector2(1, 0).rotate(self.heading)
        fair = flow.dot(forward) > 0
        how = "fair for her, and the helmsman rides it" if fair else "foul, so the helmsman keeps out of the worst"
        return f"The {which} sets {compass(flow)} at {flow.length() * 1.5:.1f} kn, {how}; {when}."

    def work_the_tide(self):
        """While the water is read, the helmsman rides a fair stream (its push along her heading); a foul one
        he keeps out of, so it costs nothing. Without reading, the open sea's tide doesn't move her."""
        if self.water_read_time <= 0 or self.anchored or self.docked or self.aground:
            return Vector2()
        forward = Vector2(1, 0).rotate(self.heading)
        along = waters.tide(self.sea.key, self.hours).dot(forward)
        return forward * along if along > 0 else Vector2()

    def degrees_to_tiles(self, degrees_of_longitude):
        west, _south, east, _north = self.sea.bounds
        return degrees_of_longitude * self.chart.size[0] / (east - west)

    def shoals(self):
        """The shoals of the sea she is in, as (name, centre in tiles, radius in tiles): data/shoals.toml and the
        rutter's (whether or not the book is aboard: the sand is there either way)."""
        return [(entry["name"], self.sea.tile(entry["lon"], entry["lat"], self.chart.size),
                 self.degrees_to_tiles(entry["radius"]))
                for entry in (*SHOALS["shoals"], *RUTTER["shoals"]) if entry["sea"] == self.sea.key]

    def shoal_here(self):
        """The shoal she is over, by name ("the reef", "the flats" for a tile of "%"), or None; a port's pilots
        bring her in clear of any shoal within GROUND `harbour` of it."""
        harbour = self.degrees_to_tiles(GROUND["harbour"])
        if any(self.position.distance_to(port.position) <= harbour for port in self.chart.ports):
            return None
        for name, centre, radius in self.shoals():
            if self.position.distance_to(centre) <= radius:
                return name
        x, y = int(self.position.x), int(self.position.y)
        width, height = self.chart.size
        if 0 <= x < width and 0 <= y < height and self.chart.rows[y][x] == "%":
            return "the reef" if self.sea.key == "red_sea" else "the flats"
        return None

    def shoal_signs(self):
        """The shoals the chart shows while the water is read, within sight of the signs: (name, centre, radius)."""
        if self.water_read_time <= 0:
            return []
        reach = GROUND["signs"] * SIGHT
        return [(name, centre, radius) for name, centre, radius in self.shoals()
                if self.position.distance_to(centre) <= reach + radius]

    def shoal_words(self):
        near = sorted(self.shoal_signs(), key=lambda shoal: self.position.distance_to(shoal[1]))
        if not near:
            return None
        name, centre, _ = near[0]
        miles = self.position.distance_to(centre) * KNOTS_PER_TILE_PER_SECOND
        where = "under her" if miles < 1 else f"{compass(centre - self.position)}, {miles:.0f} mi off"
        return f"Shoal water: {name}, {where}. The helmsman keeps her clear while you read."

    def land_signs(self):
        """Signs in the water of a harbour not on your charts within GROUND `signs` times sight: the nearest is
        marked on the chart (a rough place, in degrees) until she sights it."""
        reach = GROUND["signs"] * SIGHT
        unseen = [port for port in self.chart.ports if not self.on_charts(port.name)
                  and self.position.distance_to(port.position) <= reach]
        if not unseen:
            return None
        port = min(unseen, key=lambda port: self.position.distance_to(port.position))
        seed = zlib.crc32(port.name.encode())
        if port.name not in self.signs:  # the water tells only roughly where: off by up to a fifth of the way
            off = Vector2(1, 0).rotate(seed % 360) * self.position.distance_to(port.position) * 0.2
            self.signs[port.name] = list(self.sea.lonlat(port.position + off, self.chart.size))
        leagues = self.position.distance_to(port.position) * KNOTS_PER_TILE_PER_SECOND / 3
        clue = LAND_SIGNS[seed % len(LAND_SIGNS)]
        return (f"{clue}: a harbour lies to the {compass(port.position - self.position)}, some {leagues:.0f} "
                "leagues off. It's marked on your chart with a query.")

    def sign_marks(self):
        """Harbours read in the water and not yet sighted, as (centre in tiles, radius in tiles) on this chart."""
        names = {port.name for port in self.chart.ports}
        return [(self.sea.tile(lon, lat, self.chart.size), SIGHT * 0.3) for name, (lon, lat) in self.signs.items()
                if name in names and not self.on_charts(name)]

    def float_hours(self):
        """How long she lies aground: in a tidal sea until the tide rises past GROUND `low`, otherwise a while."""
        key = self.sea.key
        if not waters.tidal(key):
            return GROUND["float_hours"]
        for tenth in range(1, 140):
            if waters.height(key, self.hours + tenth / 10) > GROUND["low"]:
                return max(0.5, tenth / 10)
        return GROUND["float_hours"]

    def take_ground(self, seconds):
        """Sailing blind over a shoal, she may take the ground (Roger: no harm to her hull): likelier at low water.
        Reading the water, the helmsman keeps her clear. A raft draws too little to ground."""
        if self.water_read_time > 0 or not self.vessel.sails or self.speed < 0.3:
            return
        shoal = self.shoal_here()
        if shoal is None:
            self.afloat = False
            return
        if self.afloat:
            return
        key = self.sea.key
        low = (1 - waters.height(key, self.hours)) / 2 if waters.tidal(key) else 1.0
        if self.random.random() >= GROUND["chance"] * low * seconds:
            return
        self.aground = self.float_hours()
        self.velocity = Vector2()
        self.speed = 0.0
        self.clear_course()
        lifts = "the rising tide should lift her off" if waters.tidal(key) else "she should work free"
        self.tell("news", f"She takes the ground on {shoal}! No harm to her hull: {lifts} in about "
                          f"{ceil(self.aground)} h, or kedge her off (Space). Reading the water (C) keeps her clear.")

    def kedge(self):
        """Kedge off a shoal (Space while aground): the crew carries the anchor out in the boat and heaves her off."""
        if self.aground <= GROUND["kedge_hours"]:
            self.notice = "She's nearly afloat; the crew is already heaving her off."
            return
        tired = self.tire(GROUND["kedge_fatigue"] * (2 if self.alone() else 1), "seamanship")
        self.aground = GROUND["kedge_hours"]
        self.notice = f"The crew carries the kedge out in the boat and heaves her off the shoal.{tired}"

    def haul_bowlines(self):
        """Haul the bowlines taut (W): for some hours she points higher and makes less leeway, at the cost of
        the work. The best seaman aboard points her higher and keeps them taut longer."""
        if self.failed:
            return
        if not self.vessel.sails:
            self.notice = "A raft has no bowlines to haul."
            return
        if self.docked:
            self.notice = "Cast off before you haul the bowlines."
            return
        if self.dismasted:
            self.notice = "There's no sail on the stump to haul taut."
            return
        tired = self.tire(SAIL["bowline_haul"] * (2 if self.alone() else 1), "seamanship")
        self.bowline_time = self.bowline_hours()
        who = "You haul" if self.alone() else "The crew hauls"
        self.notice = (f"{who} the bowlines taut: she points {round(self.bowline_degrees())}° higher for "
                       f"{self.bowline_time:.0f} hours.{tired}")

    def bowline_degrees(self):
        """How much nearer the wind she draws with the bowlines taut: more the better the seaman aboard,
        half as much with you alone."""
        degrees = SAIL["bowline_degrees"] + EFFECTS["bowline_degrees"] * self.best("seamanship")
        return degrees * (SAIL["alone_trim"] if self.alone() else 1.0)

    def bowline_hours(self):
        return SAIL["bowline_hours"] + EFFECTS["bowline_hours"] * self.best("seamanship")

    def drawing_point(self, point=None):
        """The angle off the wind her sails draw at: her heading's, or nearer the wind's drive with the
        bowlines taut, eased in from bowline_from degrees off the wind to all of it twenty nearer."""
        point = self.point_of_sail() if point is None else point
        if self.bowline_time <= 0:
            return point
        weight = max(0.0, min(1.0, (point - SAIL["bowline_from"]) / 20))
        return point - self.bowline_degrees() * weight

    def drawing(self):
        """Share of full drive her rig gives at the angle she draws at (vessels.polar)."""
        return polar(self.vessel.rig, self.drawing_point())

    def trade(self, product, buying, quantity=1):
        """Trade up to quantity units at the docked port's market; None trades as many as possible."""
        if self.failed or self.docked is None or self.docked.name not in self.markets:
            return
        if self.ashore("market") is None:
            return
        port = self.docked.name
        if self.banned(port):
            self.notice = self.banned(port)
            return
        listing = self.on_offer(port).get(product) if buying else self.buyer(port, product)
        if listing is None:
            self.notice = f"No one in {port} deals in {product.called}."
            return
        if not buying and not listing.worth:
            self.notice = f"No one in {port} will touch your {product.called}."
            return
        aboard = self.hold.owned(product)
        basis, coins = self.hold.average_cost(product) * aboard, self.hold.coins
        self.notice = self.hold.trade(product, listing, quantity, buying, self.price_walk(product),
                                      self.customs(port), self.crown(port), self.discount(port, product))
        # A run on a good moves its price level beyond the shelf, and its trade's a little.
        moved = self.hold.owned(product) - aboard
        trades.move_good(self.trades[port], product, listing, TRADE_RULES["per_unit"] * moved)
        self.practise("trade", EXPERIENCE["trade"] * abs(self.hold.coins - coins))
        if not buying and product in WARES:
            units = aboard - self.hold.owned(product)
            self.sold[port] = self.sold.get(port, 0) + units
            if units and self.home:
                fortunes.voyage_made(self, self.home, self.hold.coins - coins - basis * units / aboard)
            if units:
                ledger.mark_sale(self, port, product, units, self.hold.coins - coins - basis * units / aboard)
            self.offer_special(port)

    def buyer(self, port, product):
        """The listing that takes a ware off your hands in a port: its market's own, or, for a ware the market
        doesn't list, a rare buyer's. Provisions are never sold."""
        if product not in WARES:
            return self.markets[port].get(product)
        listing = self.markets[port].get(product)
        if listing is not None:
            return listing
        if product not in self.rare.setdefault(port, {}):
            listing = rare_listing(product, self.sea.port(port).faith, port)
            listing.level = trades.good_resting(self.trades[port][product.category])
            self.rare[port][product] = listing
        return self.rare[port][product]

    def listings(self, port):
        """Every listing a port keeps, its market's and its rare buyers', as (product, listing) pairs."""
        return [*self.markets.get(port, {}).items(), *self.rare.get(port, {}).items()]

    def reading(self, port, product, listing):
        """What a skilled merchant reads in a market's books for a good: its base price here, its rarity and
        that multiplier, what you'd pay and be paid as shares of the standard (base times rarity), customs
        and all, and its trade's level here. None when you lack the skill; sell is None for provisions."""
        if not self.reads_rates(product):
            return None
        standard = listing.standard(product)
        buy, sell = self.prices(port, product, listing)
        return {"base": listing.base or product.base_price, "rarity": listing.rarity,
                "multiplier": RARITY[listing.rarity], "buy": buy / standard,
                "sell": sell / standard if product in WARES else None, "level": listing.level,
                "trade": product.category, "trade_level": self.trades[port].get(product.category, 1.0)}

    def is_rare(self, port, product):
        """Whether a port's market doesn't deal in this ware, so it only buys it as a rarity."""
        return product in WARES and product not in self.markets[port]

    # --- skills: yours and your officers' (officers.py)
    def aboard(self):
        """You and your officers."""
        return [self.captain, *self.officers]

    def doer(self, skill):
        """Whoever aboard knows a skill best, and so does that work: you, when no officer knows it better."""
        return max(self.aboard(), key=lambda person: (person.level(skill), person.captain))

    def known(self, skill):
        """The best level aboard in a skill, as it stands: what a skill must reach to do a thing at all."""
        return self.doer(skill).level(skill)

    def leadership(self):
        """How much better every station aboard works for the captain's leadership, as a share: once you have
        LEADERSHIP["lead"] levels in one skill and LEADERSHIP["total"] in all, LEADERSHIP["per_level"] for each
        level of your skills; until then nothing."""
        captain = self.captain
        levels = captain.skill_levels
        if levels < LEADERSHIP["total"] or max(captain.level(skill) for skill in people.SKILLS) < LEADERSHIP["lead"]:
            return 0.0
        return LEADERSHIP["per_level"] * levels

    def best(self, skill):
        """How well the best hand aboard at a skill does its work: his level, lifted by your leadership."""
        return self.known(skill) * (1 + self.leadership())

    def skill(self, category=None):
        """Your level in trade, or your bookkeeper's when he knows it better. One skill serves every trade."""
        return self.best("trade")

    def bettered(self, effect, skill):
        """How much better the best hand aboard at a skill does a thing: 1 plus EFFECTS[effect] a level."""
        return 1 + EFFECTS[effect] * self.best(skill)

    def lessened(self, effect, skill):
        """How much less of a harm the best hand aboard at a skill lets through: EFFECTS[effect] off a level."""
        return max(0.0, 1 - EFFECTS[effect] * self.best(skill))

    def read_hours(self):
        """How long reading the water lasts, longer the better a seaman is aboard."""
        return READ_WATER_SECONDS + EFFECTS["read_hours"] * self.best("seamanship")

    def read_strain(self):
        """The fatigue of reading the water again too soon, less the better a seaman is aboard."""
        return max(0.0, READ_WATER_FATIGUE - EFFECTS["read_strain"] * self.best("seamanship"))

    def heal(self, points):
        """Health returns to the crew, faster with a good surgeon aboard, who learns from it."""
        before = self.health
        self.health = min(MAX_HEALTH, self.health + points * self.bettered("healing", "medicine"))
        self.practise("medicine", EXPERIENCE["medicine"] * (self.health - before))

    def practise(self, skill, amount):
        """Experience in a skill: whoever does the work learns it all; you learn a share of what an officer does
        in your sight, and a cadet learns from all of it. A skill that reaches a new level is told."""
        if amount <= 0:
            return
        doer = self.doer(skill)
        learners = [(doer, amount)]
        if not doer.captain:
            learners.append((self.captain, amount * people.RULES["watching"]))
        learners += [(officer, amount * people.RULES["learner"]) for officer in self.officers
                     if officer.job == "cadet" and officer is not doer]
        led = self.leadership()
        for person, share in learners:
            level = person.learn(skill, share)
            if level is not None:
                name = SKILL_INFO[skill]["name"].lower()
                if person.captain:
                    self.notice = f"Your {name} grows: you are level {level} in it now."
                    if self.leadership() > led:
                        self.notice = (("You lead by example" if not led else "Your leadership grows")
                                       + f": every station aboard works {round(self.leadership() * 100)}% better.")
                else:
                    self.notice = (f"{person.name}, your {person.job}, grows in {name}: level {level} now. "
                                   f"He'll ask {person.wage} a day from dawn.")

    def drill(self, hours):
        """An hour's work at sea teaches what it calls for: sail handling, the way, the crew, and arms drill."""
        under_sail = self.vessel.sails and self.spread > 0 and not self.anchored
        if under_sail:
            hard = 2.0 if self.wind.length() >= GALE else 1.0
            self.practise("seamanship", EXPERIENCE["seamanship"] * hard * hours)
            if self.bowline_time > 0 and windward(self.point_of_sail(), self.drawing()):
                self.practise("seamanship", EXPERIENCE["bowlines"] * hours)
        if not self.anchored and self.speed > 0.05:
            self.practise("navigation", EXPERIENCE["navigation"] * hours)
        if self.crew:
            self.practise("command", EXPERIENCE["command"] * hours)
            for skill in FIGHTING:
                self.practise(skill, EXPERIENCE[skill] * hours)

    # --- officers, signed on at the inn
    def recruit_period(self):
        return self.day // people.RULES["recruit_days"]

    def recruits(self, port=None):
        """The officers seeking a berth at a port's inn, as (index, person): the inn where you lie, unless
        named. Those you've signed on are gone from it."""
        name = port or (self.docked.name if self.docked else None)
        if name is None or "inn" not in self.sea.port(name).amenities:
            return []
        period = self.recruit_period()
        drawn = people.recruits(self.recruit_seed, name, NATION_OF.get(name, "england"), period)
        return [(index, person) for index, person in enumerate(drawn)
                if f"{name}:{period}:{index}" not in self.engaged]

    def hire_officer(self, choice):
        """Sign on an officer at the inn: one of its recruits, by his place in recruits() or as the person; or,
        by his job's name, an officer of that job at its usual level (officers.standard). He takes an officer's
        berth, and his fee is paid at once."""
        port = self.ashore("inn")
        if port is None:
            return
        tag = None
        if isinstance(choice, str):
            person = people.standard(choice)
        else:
            waiting = self.recruits()
            found = next(((index, person) for index, person in waiting
                          if person is choice or person == choice or index == choice), None)
            if found is None:
                self.notice = "No such officer waits at this inn."
                return
            index, person = found
            tag = f"{port}:{self.recruit_period()}:{index}"
        job = person.job
        if any(officer.job == job for officer in self.officers) and job != "cadet":
            self.notice = f"You already keep a {job}."
        elif len(self.officers) >= self.vessel.officers:
            self.notice = (f"A {job} wants an officer's berth, and a raft has none. Buy a ship first."
                           if self.vessel is RAFT else f"Your {self.ship_name} has no officer's berth free.")
        elif self.hold.coins < person.fee:
            self.notice = f"{person.name} wants {person.fee} coins to sign on as {job}. You're short."
        else:
            self.hold.coins -= person.fee
            self.join(1)
            self.officers.append(person)
            if tag:
                self.engaged.append(tag)
            best = ", ".join(f"{SKILL_INFO[skill]['name'].lower()} {level}" for skill, level in person.strongest())
            self.notice = (f"{person.name} signs on as your {job} for {person.fee} coins and {person.wage} a day"
                           + (f": {best}." if best else ", to learn the work."))
            ledger.mark(self, "ledger", f"Hired a {job}", f"{person.name}, at the inn in {port}",
                        f"{person.fee} coins, then {person.wage} a day")

    def officer(self, job):
        """Your officer of a job, or None."""
        return next((officer for officer in self.officers if officer.job == job), None)

    def dismiss_officer(self, choice):
        """Pay off an officer at the inn: the person, or the first officer of a job by its name."""
        port = self.ashore("inn")
        if port is None:
            return
        officer = self.officer(choice) if isinstance(choice, str) else choice
        if officer not in self.officers:
            self.notice = f"You keep no {choice}." if isinstance(choice, str) else "He isn't one of your officers."
            return
        self.officers.remove(officer)
        self.notice = f"You pay off {officer.name}, your {officer.job}, and he goes ashore."
        ledger.mark(self, "ledger", f"Paid off your {officer.job}", f"{officer.name}, at the inn in {port}")

    def hire_bookkeeper(self):
        """Sign on a bookkeeper at the inn, at his usual level: he reads every market's books."""
        self.hire_officer("bookkeeper")

    def dismiss_bookkeeper(self):
        self.dismiss_officer("bookkeeper")

    def reads_rates(self, product):
        """Whether you know a good's trade well enough to read its market rate, not just the market's mood."""
        return self.known("trade") >= SKILLS["see_rates_at"]

    def price_walk(self, product):
        """How far a big order walks the price, as a share of the plain market's walk."""
        return max(0.0, 1 - SKILLS["bulk_per_level"] * self.skill(product.category))

    # --- jobs at the guildhall (contracts.py)
    def guildhall(self):
        """The port whose guildhall you stand in: every port with a market has one. None at sea."""
        port = self.ashore()
        if port is None or "market" not in self.sea.port(port).amenities:
            return None
        return port

    def job_period(self):
        return self.day // JOBS_RULES["period"]

    def name_with(self, realm):
        """Your name with a realm, in points: 0 while it doesn't know you."""
        return self.names.get(realm, 0.0)

    def make_name(self, realm, points):
        self.names[realm] = max(JOBS_RULES["lowest"], min(JOBS_RULES["highest"], self.name_with(realm) + points))

    def novice(self):
        """How much more a captain new to the guildhalls is paid: novice_pay for the first job, falling away
        with each job kept, anywhere, until novice_jobs of them."""
        kept = sum(tally[0] for tally in self.job_record.values())
        return JOBS_RULES["novice_pay"] * max(0.0, 1 - kept / JOBS_RULES["novice_jobs"])

    def job_factor(self, realm):
        """What your trade, your name with a realm, and how new you are to the work do to every fee its
        guildhalls post."""
        return ((1 + JOBS_RULES["trade_pay"] * self.best("trade"))
                * max(0.5, 1 + JOBS_RULES["name_pay"] * self.name_with(realm)) * (1 + self.novice()))

    def jobs_shown(self, realm):
        """How many of a port's jobs you are shown: more as your name with its realm grows, one more from a
        level in trade, none once it shuns you."""
        name = self.name_with(realm)
        if name <= JOBS_RULES["shunned"]:
            return 0
        shown = JOBS_RULES["shown"] + int(name / 2) + (self.known("trade") >= JOBS_RULES["reveal_at"])
        return max(1, min(JOBS_RULES["drawn"], shown))

    def job_offers(self, port=None):
        """The jobs a port's guildhall shows you, priced for you: the port you lie in, unless named. Those you've
        taken are gone from it."""
        name = port or self.guildhall()
        if name is None:
            return []
        realm = NATION_OF.get(name, "")
        drawn = contracts.offers(self.recruit_seed, self.sea, name, self.job_period(), self.hold.cargo_limit)
        if self.vessel is RAFT:  # the clerk shows a raft's captain the work a raft can do first
            drawn.sort(key=contracts.needs_ship)
        factor = self.job_factor(realm)
        return [contracts.priced(job, factor) for job in drawn[:self.jobs_shown(realm)]
                if job.tag not in self.jobs_taken]

    def sync_hold(self):
        """Set the hold's freight and promised bales from the jobs in hand."""
        self.hold.freight = sum(job.bales for job in self.jobs if job.kind == "freight")
        reserved = {}
        for job in self.jobs:
            if job.kind == "supply":
                reserved[job.product] = reserved.get(job.product, 0) + job.bales
        self.hold.reserved = reserved

    def job_blocker(self, job):
        """Why you can't take a job now, or ''."""
        if self.docked is not None and self.banned(self.docked.name):
            return "The guildhall won't deal with a ship under an enemy's flag."
        if len(self.jobs) >= JOBS_RULES["most_in_hand"]:
            return f"You already have {len(self.jobs)} jobs in hand."
        if contracts.needs_ship(job) and self.vessel is RAFT:
            return "That wants a ship, not a raft."
        if job.kind == "freight" and self.hold.cargo + job.bales > self.hold.cargo_limit:
            return f"There's no room in your hold for {job.bales} more bales."
        return ""

    def take_job(self, choice):
        """Take one of the guildhall's jobs, by its place among job_offers() or as the job: its advance is paid
        at once, freight is loaded, and an envoy comes aboard."""
        port = self.guildhall()
        if port is None:
            return
        offered = self.job_offers()
        job = next((job for index, job in enumerate(offered) if job is choice or job == choice or index == choice),
                   None)
        if job is None:
            self.notice = "No such job is posted here."
            return
        blocker = self.job_blocker(job)
        if blocker:
            self.notice = blocker
            return
        job.due = self.day + job.days - 1
        if job.destination in SEA_OF_PORT:  # whoever hires you shows you where it lies
            self.charted.add(job.destination)
            self.heard.discard(job.destination)
        self.jobs.append(job)
        self.jobs_taken.append(job.tag)
        self.hold.coins += job.advance
        self.sync_hold()
        within = f"within {job.days} day{'s' * (job.days != 1)}"
        if job.kind == "freight":
            said = f"You load {job.what()}, {within}."
        elif job.kind == "supply":
            said = f"You undertake to bring {job.what()} {within}."
        elif job.kind == "envoy":
            said = f"{job.who} comes aboard, bound for {job.destination} {within}."
        else:
            said = f"You set out to take {job.heads} people off {job.who} {within}. The wreck is marked on the chart."
        self.notice = f"{said} {contracts.upper_first(job.issuer)} pays {job.advance} coins now, {job.fee - job.advance} more when it's done."

    def deliver_jobs(self, port):
        """Putting in at a port, land the envoys and survivors bound here. Freight and a guild's bales are handed
        over at the market (hand_over_at_market), so the docking notice says what waits for it there."""
        for job in [job for job in self.jobs if job.destination == port and job.kind in ("envoy", "rescue")]:
            self.deliver(job)
        waiting = [job for job in self.jobs if job.destination == port and job.kind in ("freight", "supply")]
        if waiting:
            self.notice = f"{self.notice} {len(waiting)} job{'s' * (len(waiting) > 1)} to hand over at the market."

    def hand_over_at_market(self, port):
        """At the market of a port, hand over the freight bound here and a guild's bales, once you hold them all."""
        for job in [job for job in self.jobs if job.destination == port and job.kind in ("freight", "supply")]:
            if job.kind == "supply" and self.hold.wares.get(job.product, 0) < job.bales:
                continue
            self.deliver(job)

    def deliver(self, job):
        """Finish a job in the port you lie in, if it can be. Returns True when it was done."""
        port = self.docked.name if self.docked else None
        if port != job.destination or job not in self.jobs:
            return False
        if job.kind == "rescue" and not job.aboard:
            return False
        if job.kind == "supply":
            product = job.product
            have = self.hold.wares.get(product, 0)
            if have < job.bales:
                self.notice = f"{contracts.upper_first(job.issuer)} still wait{'s' * (not job.issuer.endswith('merchants'))} for {job.bales - have} more bales of {product.called}."
                return False
            self.hold.paid[product] = self.hold.paid.get(product, 0.0) - self.hold.average_cost(product) * job.bales
            self.hold.wares[product] -= job.bales
            if not self.hold.wares[product]:
                self.hold.paid[product] = 0.0
        late = job.late(self.day)
        pay = job.pay(self.day)
        self.jobs.remove(job)
        self.sync_hold()
        self.hold.coins += pay
        self.make_name(job.realm, JOBS_RULES["late"] if late else JOBS_RULES["kept"])
        self.job_record.setdefault(job.realm, [0, 0])[0] += 1
        done = {"freight": f"You land {job.what().split(' for ')[0]} for {job.issuer}",
                "supply": f"You hand {job.what().split(' to ')[0]} to {job.issuer}",
                "envoy": f"{job.who} goes ashore at {port}",
                "rescue": f"You land the {job.heads} you saved from {job.who}"}[job.kind]
        when = f", {late} day{'s' * (late != 1)} late" if late else ""
        self.notice = f"{done}{when}: paid {pay:,} coins."
        realm = NATIONS.get(job.realm)
        self.jobs_done.append({"name": job.name, "kind": job.kind, "what": job.what(), "done": f"{done}{when}.", "pay": pay,
                               "speaker": contracts.receiver(job), "said": contracts.thanks(job, late, pay),
                               "total": pay + job.advance, "late": late, "port": port,
                               "realm": realm.name if realm else ""})
        ledger.mark(self, "coins", f"{job.name} done at {port}", job.what(),
                    f"+{pay + job.advance:,} in all" + (f", {late} days late" if late else ""))
        return True

    def give_up_job(self, job):
        """Give up a job in port: it is broken, and you pay its forfeit."""
        if self.ashore() is None or job not in self.jobs:
            return
        self.notice = self.break_job(job, "given up")

    def break_job(self, job, why, goods_lost=False):
        """A job broken: owe the advance back and its forfeit, paid from the purse and then, short, put on your
        account at the counting house. Freight still aboard is yours now, at what it was worth. Your name with
        the realm suffers. Returns the words saying so."""
        self.jobs.remove(job)
        owed = job.advance + job.forfeit
        paid = min(self.hold.coins, owed)
        self.hold.coins -= paid
        self.account.debt += owed - paid
        if job.kind == "freight" and not goods_lost:
            product = job.product
            self.hold.wares[product] = self.hold.wares.get(product, 0) + job.bales
            self.hold.paid[product] = self.hold.paid.get(product, 0.0) + job.value
        self.sync_hold()
        self.make_name(job.realm, JOBS_RULES["broken"])
        self.job_record.setdefault(job.realm, [0, 0])[1] += 1
        owing = f" (the house lends you {owed - paid:,})" if owed > paid else ""
        kept = " The bales are yours now." if job.kind == "freight" and not goods_lost else ""
        ledger.mark(self, "wreck", f"{job.name} broken", job.what(), f"-{owed:,} forfeit, {why}")
        return f"{job.name}, {job.what()}, {why}: you owe {job.issuer} {owed:,} coins{owing}.{kept}"

    def overdue_jobs(self, notices):
        """Dawn: every name eases back toward nothing, and the jobs past saving are broken."""
        for realm, points in self.names.items():
            self.names[realm] = (max(0.0, points - JOBS_RULES["ease"]) if points > 0
                                 else min(0.0, points + JOBS_RULES["ease"]))
        for job in [job for job in self.jobs if job.broken_by(self.day)]:
            why = "and no one is left on the wreck" if job.kind == "rescue" and not job.aboard else "too late"
            notices.append(self.break_job(job, why))

    def lose_jobs(self, why, notices=None):
        """The ship lost: every job with something aboard her is broken, the goods gone with her."""
        for job in [job for job in self.jobs if job.kind in ("freight", "envoy") or (job.kind == "rescue" and job.aboard)]:
            said = self.break_job(job, why, goods_lost=True)
            if notices is None:
                self.notice = said
            else:
                notices.append(said)

    def wrecks(self):
        """The wrecks you've taken a rescue for and not yet reached, in this sea, as points in tiles."""
        return [Vector2(job.spot) for job in self.jobs
                if job.kind == "rescue" and not job.aboard and job.sea == self.sea.key]

    @staticmethod
    def rescue_hours(job):
        """How long the boats take to bring a wreck's people off: longer the more there are."""
        return JOBS_RULES["rescue_hours"] + JOBS_RULES["rescue_hour_per_head"] * job.heads

    def take_off_survivors(self, hours=0.0):
        """By a wreck you've taken the job for, anchor and her people are brought off by the boats over some
        hours; sailing past, you only see them waving. In a gale or worse no boat can go over."""
        for job in self.jobs:
            if (job.kind != "rescue" or job.aboard or job.sea != self.sea.key
                    or self.position.distance_to(job.spot) > JOBS_RULES["rescue_reach"]):
                continue
            stage = "rough" if self.anchored and self.wind.length() >= GALE else "boats" if self.anchored else "anchor"
            if stage == "boats":
                job.worked += hours
            left = self.rescue_hours(job) - job.worked
            if stage == "boats" and left <= 0:
                job.aboard, job.stage = True, ""
                self.notice = (f"The boats bring the last of {job.who}'s {job.heads} people aboard. Land them at "
                               f"{job.destination} within {max(0, job.days_left(self.day))} days.")
                continue
            if stage != job.stage:
                job.stage = stage
                self.notice = {
                    "anchor": f"{job.who[:1].upper() + job.who[1:]} lies here, her people waving from the wreck. "
                              f"Anchor (Space) to send the boats over.",
                    "boats": f"The boats go over to {job.who}: some {max(1, round(left))} hours to bring all "
                             f"{job.heads} off. Stay at anchor.",
                    "rough": f"It blows too hard to put a boat over to {job.who}. Ride it out at anchor."}[stage]

    def discovered(self):
        """The wares you have come across: in the markets of the ports you have visited, in your hold and in
        your warehouses."""
        seen = {product for place in self.visited if place.name in self.markets
                for product in self.on_offer(place.name) if product in WARES}
        if self.docked is not None and self.docked.name in self.markets:
            seen |= {product for product in self.on_offer(self.docked.name) if product in WARES}
        seen |= {product for product, units in self.hold.wares.items() if units and product in WARES}
        seen |= {GOODS[key] for kept in self.stored.values() for key, units in kept.items()
                 if units and key in GOODS and GOODS[key] in WARES}
        return seen

    def rate_listing(self, port, product):
        """A listing to read a ware's rate by in a port: its market's own, or for one it doesn't trade, its rare
        buyer's, as the hold would sell to it (looked at, not set up)."""
        listing = self.markets[port].get(product) or self.rare.get(port, {}).get(product)
        if listing is None:
            listing = rare_listing(product, self.sea.port(port).faith, port)
            listing.level = trades.good_resting(self.trades[port][product.category])
        return listing

    # --- each port's special good
    def on_offer(self, port):
        """The listings a port's market shows you: all it trades, less a special good it hasn't shown you yet."""
        listings = self.markets[port]
        special = SPECIALS.get(port)
        if special is None or not self.unmet(port):
            return listings
        return {product: listing for product, listing in listings.items() if product is not special[0]}

    def unmet(self, port):
        """What still keeps a port's special good off the market, as (condition, wanted, have) triples."""
        if port not in SPECIALS:
            return []
        if SPECIALS[port][0].tier != "unique" and (port in self.opened or self.flourishing(port)):
            return []  # a special good, once shown, stays; a unique one only while its circumstances hold
        missing = []
        for condition, wanted in SPECIALS[port][1].items():
            if condition == "sold" and self.sold.get(port, 0) < wanted:
                missing.append((condition, wanted, self.sold.get(port, 0)))
            elif condition == "prosperity" and self.prosperity.get(port, 0) < wanted:
                missing.append((condition, wanted, self.prosperity.get(port, 0)))
            elif condition == "industry" and wanted not in self.industries(port):
                missing.append((condition, wanted, None))
            elif condition == "level" and (fortunes.LEVEL_NAMES.index(self.level(port))
                                           < fortunes.LEVEL_NAMES.index(wanted)):
                missing.append((condition, wanted, self.level(port)))
            elif condition == "season" and almanac.season(self.day) not in ([wanted] if isinstance(wanted, str)
                                                                            else wanted):
                missing.append((condition, wanted, almanac.season(self.day)))
        return missing

    def industries(self, port):
        """The industries standing round a port of this chart's sea, as the close view lays them out."""
        import town
        where = next((place for place in self.chart.ports if place.name == port), None)
        if where is None:
            return set()
        laid = town.lay_out(self.chart, self.sea, where, prosperity=self.prosperity.get(port),
                            invested=self.funded(port))
        return {building.kind for building in laid.buildings if building.kind in town.INDUSTRY}

    # --- funding industry, at the counting house ([industry] in data/economy.toml)
    # An industry starts as a project in its town: you or the port's merchants put money toward it, a little at a
    # time, until its price is raised; then it takes some weeks to build. It is the realm's, not yours: it stands
    # round the town, adds to the market's stock of its good, and raises the town's ordinary prosperity for good.
    # Your share of what it cost wins you the realm's favour as you pay it in, and once it stands, the port's
    # market sells you its good for less: up to `discount` off, by your share of its price.
    def standing(self, entry):
        """Whether a project is built and standing."""
        return entry[4] is not None and self.day >= entry[4]

    def funded(self, port):
        """The industry keys standing in a port from its projects, in the order they were begun."""
        return [entry[0] for entry in self.projects.get(port, []) if self.standing(entry)]

    def funded_towns(self):
        """The industry keys standing from projects, by port."""
        return {port: self.funded(port) for port in self.projects}

    def investable(self, port):
        """The industries a new project could raise in a port of this chart's sea, as (industry, product): those
        its ground can take, on a site still free of what stands or is being raised, making a good its market
        deals in, while fewer than the most projects are there."""
        import town
        where = next((place for place in self.chart.ports if place.name == port), None)
        begun = [entry[0] for entry in self.projects.get(port, [])]
        if where is None or port not in self.markets or len(begun) >= INDUSTRY_RULES["most"]:
            return []
        laid = town.lay_out(self.chart, self.sea, where, prosperity=self.prosperity.get(port), invested=begun)
        standing = sum(building.kind in town.INDUSTRY for building in laid.buildings)
        listed = {product.key: product for product in self.markets[port]}
        style = self.sea.look(port)
        offered = []
        for industry in town.INDUSTRIES:
            product = next((listed[key] for key in industry.goods if key in listed), None)
            if product is None or industry.key not in INDUSTRY_RULES["prices"]:
                continue
            if style not in industry.styles or (industry.seas and self.sea.key not in industry.seas):
                continue
            trial = town.lay_out(self.chart, self.sea, where, prosperity=self.prosperity.get(port),
                                 invested=begun + [industry.key])
            if sum(building.kind in town.INDUSTRY for building in trial.buildings) > standing:
                offered.append((industry, product))
        return offered

    @staticmethod
    def industry_price(industry):
        """What an industry costs to raise."""
        return INDUSTRY_RULES["prices"][industry.key]

    @staticmethod
    def build_days(industry):
        """How long an industry takes to build once its price is raised."""
        return round(INDUSTRY_RULES["build"] + INDUSTRY_RULES["build_per_1000"] * INDUSTRY_RULES["prices"][industry.key] / 1000)

    def discount(self, port, product):
        """What the port's market takes off its price to you for a good made by an industry standing there that
        you helped pay for: `discount` times your share of each one's price, at most `discount` in all."""
        import town
        share = sum(entry[3] / self.industry_price(town.INDUSTRY[entry[0]])
                    for entry in self.projects.get(port, []) if entry[1] == product.key and self.standing(entry))
        return INDUSTRY_RULES["discount"] * min(1.0, share)

    def raised(self):
        """How far the industries standing from projects raise each town's ordinary prosperity, by port."""
        return {port: INDUSTRY_RULES["prosperity"] * len(self.funded(port)) for port in self.projects}

    def realm_industries(self, realm):
        """How many industries stand round a realm's towns in all: those their prosperity supports, and those
        raised by projects."""
        import town
        return sum(town.industry_count(self.prosperity.get(name, place.sailors)) + len(self.funded(name))
                   for name, place in fortunes.PLACES.items() if NATION_OF.get(name) == realm)

    def put_toward(self, entry, port, coins):
        """Put your coins toward a project: up to what it still wants. Returns the coins put in."""
        import town
        coins = min(coins, self.hold.coins, ceil(self.industry_price(town.INDUSTRY[entry[0]]) - entry[2]))
        if coins <= 0:
            return 0
        self.hold.coins -= coins
        entry[2] += coins
        entry[3] += coins
        self.make_name(NATION_OF[port], INDUSTRY_RULES["favour"] * coins / 1000)
        self.raise_up(port, entry)
        return coins

    def raise_up(self, port, entry):
        """Once a project's price is raised, the building starts: it stands ready after its build days."""
        import town
        industry = town.INDUSTRY[entry[0]]
        if entry[4] is None and entry[2] >= self.industry_price(industry) - 0.5:
            entry[2] = self.industry_price(industry)
            entry[4] = self.day + self.build_days(industry)
            self.happened(port, f"{port}'s {industry.name.lower()} is paid for, and building begins.")

    def invest(self, industry, coins=None):
        """Begin a project in the port where you lie, with coins toward it (by default, a hundred)."""
        port = self.ashore("bank")
        if port is None:
            return
        offered = dict((choice.key, product) for choice, product in self.investable(port))
        if industry.key not in offered:
            self.notice = f"There's no ground for a {industry.name.lower()} at {port} to build on."
            return
        coins = 100 if coins is None else coins
        if self.hold.coins <= 0:
            self.notice = "Your purse is empty."
            return
        entry = [industry.key, offered[industry.key].key, 0.0, 0, None]
        self.projects.setdefault(port, []).append(entry)
        put = self.put_toward(entry, port, coins)
        realm = NATIONS[NATION_OF[port]]
        self.notice = (f"You put {put:,} coins toward a {industry.name.lower()} for {realm.name}, and the "
                       f"merchants of {port} will put in theirs. It wants {self.industry_price(industry):,}.")
        ledger.mark(self, "coins", f"Began a {industry.name.lower()}", f"At {port}, for {realm.name}", f"-{put:,}")

    def add_to_industry(self, index, coins=None):
        """Put more toward a project in this port, while it is still being funded. None puts up all it wants."""
        import town
        port = self.ashore("bank")
        entries = self.projects.get(port, []) if port else []
        if not 0 <= index < len(entries):
            return
        entry = entries[index]
        industry = town.INDUSTRY[entry[0]]
        if entry[4] is not None:
            self.notice = f"The {industry.name.lower()} is paid for already."
            return
        put = self.put_toward(entry, port, ceil(self.industry_price(industry)) if coins is None else coins)
        if not put:
            self.notice = "Your purse is empty."
            return
        left = self.industry_price(industry) - entry[2]
        self.notice = (f"You put {put:,} more toward the {industry.name.lower()}. " +
                       (f"It wants {ceil(left):,} more." if left > 0 else
                        f"It is paid for: building begins, {self.build_days(industry)} days."))

    def work_projects(self):
        """A dawn of the towns' projects: their merchants put a little toward each still being funded, and those
        whose building is done stand, with the stock and the prosperity they bring."""
        import town
        for port, entries in self.projects.items():
            usual = fortunes.PLACES[port].sailors if port in fortunes.PLACES else 1
            pace = INDUSTRY_RULES["merchants"] * self.prosperity.get(port, usual) / max(1, usual)
            for entry in entries:
                industry = town.INDUSTRY[entry[0]]
                if entry[4] is None:
                    entry[2] += self.industry_price(industry) * pace * self.random.uniform(0.5, 1.5)
                    self.raise_up(port, entry)
                elif entry[4] == self.day:
                    self.finish_project(port, entry, industry)

    def finish_project(self, port, entry, industry):
        """A project's industry stands: its good's stock grows, the town prospers, and the news goes round."""
        from market import GOODS
        product = GOODS[entry[1]]
        listing = self.markets.get(port, {}).get(product)
        if listing is not None:
            more = max(1, round(listing.usual * INDUSTRY_RULES["stock"]))
            listing.usual += more
            listing.stock += more
        fortunes.prosper(self.prosperity, port, INDUSTRY_RULES["prosperity"])
        realm = NATIONS[NATION_OF[port]]
        words = f"A new {industry.name.lower()} stands at {port}, built for {realm.name}."
        if entry[3]:
            words += f" Its {product.called} is {self.discount(port, product):.0%} cheaper to you there."
            self.tell("news", words, show=False)
        else:
            self.happened(port, words)

    def flourishing(self, port):
        """Whether a town is prosperous enough that its merchants bring out their special good for anyone."""
        return fortunes.flourishing(port, self.prosperity.get(port, fortunes.PLACES[port].sailors))

    def offer_special(self, port):
        """Bring a port's special good to market once its conditions are met, and say so."""
        if port not in SPECIALS:
            return
        if self.unmet(port):
            if SPECIALS[port][0].tier == "unique":
                self.opened.discard(port)  # its season past: told again when it comes back
            return
        if port in self.opened:
            return
        self.opened.add(port)
        good = SPECIALS[port][0]
        secret = f"The merchants of {port} now offer you their {good.called}."
        self.tell("secret", secret, show=False)
        self.notice = f"{self.notice} {secret}".strip()

    def consume_supplies(self, seconds):
        if not self.begun:
            return
        health_loss = 0.0
        for product, (_, health_rate) in SUPPLY_RULES.items():
            interval = self.ration_hours(product)
            units = self.hold.supplies[product]
            elapsed = self.supply_time[product]
            usable_time = units * interval - elapsed
            health_loss += max(0.0, seconds - usable_time) * health_rate
            # Short rations stretch the stores at a cost that grows with the shortfall's square.
            shortfall = max(0.0, 1 - self.ration(product.key))
            health_loss += (min(seconds, usable_time) * RATIONS["short_health"] * shortfall ** 2 * health_rate
                            * self.lessened("short_rations", "medicine"))
            used, leftover = divmod(min(units * interval, elapsed + seconds), interval)
            self.hold.supplies[product] -= int(used)
            self.supply_time[product] = leftover if self.hold.supplies[product] else 0.0
        self.health = max(0.0, self.health - health_loss)
        self.issue_stores(seconds)
        self.mood(seconds)

    def issue_stores(self, seconds):
        """At sea, the stores the air calls for are issued at their rations, and a remedy dresses the crew's
        hurts when their health runs low."""
        heat, cold = self.exposure()
        for against, felt in (("heat", heat), ("cold", cold)):
            if not felt:  # a spell of it over: the next one is announced afresh
                for key, store in STORES.items():
                    if store["against"] == against:
                        self.store_time.pop(key, None)
                continue
            for key in self.issuing(against):
                if key not in self.store_time:
                    self.notice = (f"Against the {against}, the crew is given {STORES[key]['name'].lower()} at "
                                   f"{round(self.ration(key) * 100)}% rations.")
                elapsed = self.store_time.get(key, 0.0) + seconds
                interval = self.store_hours(key)
                used = min(self.stores[key], int(elapsed // interval))
                self.stores[key] -= used
                self.store_time[key] = elapsed - used * interval
                if not self.stores[key]:
                    self.notice = f"The last of the {STORES[key]['name'].lower()} is gone."
                    self.store_time.pop(key, None)
        for key, store in STORES.items():
            if store["against"] == "hurt" and self.stores.get(key) and self.health < store["below"]:
                self.stores[key] -= 1
                self.heal(store["heals"])
                self.notice = f"The crew's hurts are dressed with {store['name'].lower()}."

    def sells_store(self, key, port=None):
        """Whether the chandler where you lie, or in the named port, sells this store."""
        name = port or (self.docked.name if self.docked else None)
        if name is None or "chandler" not in self.sea.port(name).amenities:
            return False
        faiths = STORES[key].get("faiths")
        return not faiths or self.sea.port(name).faith in faiths

    def buy_store(self, key, quantity=1):
        """Buy ship's stores at the chandler: up to the ship's stores limit of each."""
        port = self.ashore("chandler")
        if port is None:
            return
        store = STORES[key]
        if not self.sells_store(key):
            self.notice = f"No chandler in {port} will sell you {store['name'].lower()}."
            return
        room = self.hold.supply_limit - self.stores.get(key, 0)
        count = min(room, self.hold.coins // store["price"])
        if quantity is not None:
            count = min(count, quantity)
        if room <= 0:
            self.notice = f"Your {store['name'].lower()} stores are full."
        elif count <= 0:
            self.notice = "You don't have enough coins."
        else:
            self.hold.coins -= count * store["price"]
            self.stores[key] = self.stores.get(key, 0) + count
            self.notice = f"Bought {count} {store['name'].lower()} for {count * store['price']:,} coins."

    def awning_price(self):
        return ceil(AWNING["base"] + AWNING["share"] * self.vessel.price)

    def buy_awning(self):
        """Rig an awning over her deck at the shipyard, against the heat."""
        if self.ashore("shipwright") is None:
            return
        price = self.awning_price()
        if self.vessel is RAFT:
            self.notice = "A raft has no deck to rig an awning over."
        elif self.awning:
            self.notice = f"Your {self.ship_name} already has her awning."
        elif self.hold.coins < price:
            self.notice = f"An awning for your {self.ship_name} costs {price:,} coins. You're short."
        else:
            self.hold.coins -= price
            self.awning = True
            self.notice = f"The yard rigs an awning over her deck for {price:,} coins: shade against the heat."

    def wear_down(self, hours):
        """Long-term fatigue (Roger): while the crew are driven at the end of their strength it builds, and the
        day's fatigue rests no lower than it. It eases only slowly: hardly at sea, a little faster at anchor,
        faster in port, and most of all with a night at the inn (pass_port_time)."""
        if self.fatigue >= MAX_FATIGUE - 0.5:
            self.worn = min(WORN["most"], self.worn + WORN["build"] * hours)
        else:
            ease = WORN["port"] if self.docked else WORN["anchor"] if self.anchored else WORN["sea"]
            self.worn = max(0.0, self.worn - ease * hours)
        self.fatigue = max(self.fatigue, self.worn)

    def update_fatigue(self, seconds, headwind=0.0, recovery=0.0, short_handed=0.0):
        effort = ((max(0.0, headwind - 0.9) * 7 + short_handed * 6 + (4 if self.leaking else 0))
                  * self.lessened("effort", "command"))
        rate = (effort if effort else -recovery) + self.exposure_fatigue() - self.rations_rest()
        self.fatigue = max(0.0, min(MAX_FATIGUE, self.fatigue + rate * seconds))

    # --- steering for a mark (the mouse)
    def set_course(self, point, add=False):
        """Steer for a point on the chart: the helm takes her there, as near the wind as she'll sail. With add
        (shift-click), the point is the route's next mark after the last one laid, and the helm sails them
        in turn; without, it starts a new route."""
        if self.failed or self.docked:
            return
        point = Vector2(point)
        self.bound_for = None  # a mark laid after a port's: the port is no longer the end of the route
        if add and self.course is not None:
            if 1 + len(self.route) >= MOST_MARKS:
                self.notice = f"A route holds {MOST_MARKS} marks; that's as far ahead as you can plot."
                return
            last = self.route[-1] if self.route else self.course
            self.route.append(point)
            miles = last.distance_to(point) * KNOTS_PER_TILE_PER_SECOND
            self.notice = f"Mark {len(self.route) + 1} laid, {miles:.0f} mile{'s' * (round(miles) != 1)} beyond the last."
            return
        self.course, self.route = point, []
        miles = self.position.distance_to(self.course) * KNOTS_PER_TILE_PER_SECOND  # a tile is 0.75 nautical miles
        self.notice = (f"Steering for your mark, {miles:.0f} mile{'s' * (round(miles) != 1)} off. "
                       "Shift-click to lay more beyond it.")

    def clear_course(self, words="You take the helm."):
        self.beating = False
        self.route = []
        self.bound_for = None
        if self.course is not None:
            self.course = None
            if words:
                self.notice = words

    def next_mark(self):
        """A mark reached: on to the route's next, the navigator still plotting, or the route is done."""
        if not self.route:
            bound, port = self.bound_for, self.nearby_port()
            if bound and port is not None and port.name == bound:
                self.clear_course(None)
                self.toggle_dock()
                if self.docked is port:
                    self.notice = f"Made {port.name} as laid at the chart table, and docked."
                return
            self.clear_course("You've reached your mark." if not bound else
                              f"You've reached your mark, but {bound}'s pier is out of reach: dock by hand.")
            return
        self.course = self.route.pop(0)
        left = len(self.route)
        self.notice = ("Mark reached. Steering for the next" + (f", {left} more after it." if left else ", the last."))

    def best_point(self):
        """The nearest she sails to the wind to make ground toward it: the angle off it (on the point-of-sail
        scale, 180 dead into it) where her rig, as it draws now, makes the most ground to windward."""
        if not self.vessel.sails:
            return 180.0
        return max(range(90, 181, 2),
                   key=lambda point: polar(self.vessel.rig, self.drawing_point(point)) * -cos(radians(point)))

    def wind_eye(self):
        """The heading straight into the wind."""
        return (degrees(atan2(self.wind.y, self.wind.x)) + 180) % 360

    def overstand(self):
        """Degrees past the layline she holds on before tacking for the mark: the helmsman's guess, or the
        navigator's reckoning while he plots the beat, nearer the mark the better he knows his work."""
        if not self.beating:
            return ORDERS["beat_plain"]
        return ORDERS["beat_overstand"] * max(0.0, TOP - self.best("navigation")) / TOP

    def course_heading(self):
        """The heading the helm wants for the mark: straight for it, or close-hauled on the tack she's on while
        it lies up into the wind, until it lies far enough past the other tack's heading to tack for it."""
        to_mark = self.course - self.position
        bearing = degrees(atan2(to_mark.y, to_mark.x)) % 360
        if not self.vessel.sails:
            return bearing
        reach = 180 - self.best_point()  # the nearest she sails to the wind's eye, in degrees off it
        into = self.wind_eye()
        offset = (bearing - into + 180) % 360 - 180  # the mark off the wind's eye
        side = (self.heading - into + 180) % 360 - 180 or 1.0  # the tack she's on
        if abs(offset) >= reach and (offset * side > 0 or abs(offset) >= reach + self.overstand()):
            return bearing
        return (into + copysign(reach, side)) % 360

    def beating_up(self):
        """Whether she's close-hauled for the mark, working up to it tack by tack."""
        if self.course is None or not self.vessel.sails:
            return False
        to_mark = self.course - self.position
        bearing = degrees(atan2(to_mark.y, to_mark.x)) % 360
        return abs((self.course_heading() - bearing + 180) % 360 - 180) > 1

    def coast_ahead(self, distance, heading=None):
        """Whether land lies within this many tiles ahead on her heading, or on another heading."""
        forward = Vector2(1, 0).rotate(self.heading if heading is None else heading)
        steps = max(1, int(distance / 0.5))
        return any(not self.chart.is_navigable(self.position + forward * (distance * step / steps))
                   for step in range(1, steps + 1))

    def navigate_beat(self):
        """The navigator plotting the beat: he tacks her off the coast before she runs onto it, and calls for
        a smart tack when one's due, if someone aboard knows how to put her about."""
        if not self.beating_up():
            return
        into = self.wind_eye()
        side = (self.heading - into + 180) % 360 - 180 or 1.0
        lookout = ORDERS["beat_lookout"] + ORDERS["beat_lookout_level"] * self.best("navigation")
        if self.hours - self.beat_tacked >= ORDERS["beat_settle"] and self.coast_ahead(lookout):
            self.beat_tacked = self.hours
            navigator = self.doer("navigation")
            who = "You" if navigator.captain else f"{navigator.name}, your {navigator.job},"
            reach = 180 - self.best_point()
            other = (into - copysign(reach, side)) % 360
            if self.speed >= ORDERS["tack_way"] * self.vessel.full_way and not self.coast_ahead(lookout, other):
                self.start_tack(other, self.knows("seamanship"))
                self.notice = f"{who} tack{'s' * (not navigator.captain)} her off the coast."
                return
            # Too little way to come through the wind, or the coast on the other tack too: bear away onto a
            # reach, where she gathers way and sea room, and work up again from there.
            for off in (40, 70, 100, 130):
                for sign in (side, -side):
                    heading = (into + copysign(reach + off, sign)) % 360
                    if not self.coast_ahead(lookout, heading):
                        self.start_tack(heading, False)
                        self.notice = f"{who} bear{'s' * (not navigator.captain)} away from the coast to gather way."
                        return
            return
        target = self.course_heading()
        through = (target - into + 180) % 360 - 180
        if (through * side < 0 and abs(through) < 90 and self.knows("seamanship")  # the mark's tack is due,
                and not self.coast_ahead(lookout, target)):  # unless it would put her straight onto the coast
            self.start_tack(target, True)

    # --- the officers' orders
    def knows(self, skill):
        """Whether anyone aboard has a level in a skill: an order needs someone who knows the work."""
        return self.known(skill) >= 1

    def plot_beat(self):
        """Plot the beat (B): the navigator works her up to the mark, tack by tack, or stops."""
        if self.failed or not self.vessel.sails:
            return
        if self.beating:
            self.beating = False
            self.notice = "You take the beat back from your navigator."
        elif not self.knows("navigation"):
            self.notice = "No one aboard knows navigation well enough to plot a beat."
        elif self.course is None:
            self.notice = "Set a mark first: click the sea where you want to go."
        else:
            self.beating = True
            navigator = self.doer("navigation")
            who = "You plot" if navigator.captain else f"{navigator.name}, your {navigator.job}, plots"
            tired = self.tire(ORDERS["beat_call"], "navigation")
            self.notice = f"{who} the beat for your mark, tacking at the laylines and off the coast.{tired}"

    def start_tack(self, heading, crisp):
        """Go about onto a heading; a smart tack tires the crew a little. Returns the words saying how much."""
        self.tack_to, self.tack_crisp, self.tack_time = heading % 360, crisp, 0.0
        if not crisp:
            return ""
        self.practise("seamanship", EXPERIENCE["tack"])
        return self.tire(ORDERS["tack_fatigue"], "seamanship")

    def ready_about(self):
        """Ready about (K): she's put about onto the other tack smartly, the same angle off the wind."""
        if self.failed or not self.vessel.sails:
            return
        if self.docked or self.anchored:
            self.notice = "She has to be under way to go about."
        elif not self.knows("seamanship"):
            self.notice = "No one aboard knows seamanship well enough to put her about smartly."
        else:
            into = self.wind_eye()
            tired = self.start_tack(into - ((self.heading - into + 180) % 360 - 180), True)
            self.notice = f"Ready about! Helm's a-lee: she comes through the wind smartly.{tired}"

    def tack_quickness(self):
        """How many times as fast the helm turns in a smart tack."""
        if self.tack_to is None or not self.tack_crisp:
            return 1.0
        return ORDERS["tack_turn"] + ORDERS["tack_turn_level"] * self.best("seamanship")

    def call_all_hands(self):
        """All hands (Q): the watch below is called up, and for some hours she's worked harder, at the cost of
        their rest and a little of their heart."""
        if self.failed or not self.vessel.sails:
            return
        if not self.crew:
            self.notice = "There are no hands to call."
        elif not self.knows("command"):
            self.notice = "No one aboard has the command to call all hands."
        else:
            self.hands_time = ORDERS["hands_hours"] + ORDERS["hands_hours_level"] * self.best("command")
            self.dishearten(ORDERS["hands_morale"])
            self.practise("command", EXPERIENCE["all_hands"])
            tired = self.tire(ORDERS["hands_call"], "command")
            self.notice = (f"All hands on deck! For {self.hands_time:.0f} hours she's worked "
                           f"{round(self.hands_boost() * 100)}% harder.{tired}")

    def hands_boost(self):
        """How much better she's handled with all hands on deck."""
        return ORDERS["hands_boost"] + ORDERS["hands_boost_level"] * self.best("command")

    def course_turn(self):
        """The helm to put over for the mark, from -1 to 1, easing off as she comes onto her heading."""
        error = (self.course_heading() - self.heading + 180) % 360 - 180
        return max(-1.0, min(1.0, error / 20))

    def update(self, seconds, turn, paddling, braking, *, row=False, sprint=False):
        """Advance the voyage. The galley's oars are independent of sail trim."""
        self.rowing = 0
        if self.failed:
            return
        if turn and (self.course is not None or self.tack_to is not None):
            self.tack_to = None
            self.clear_course()
        if not self.docked:
            self.discover()
        if self.course is not None and not self.docked:
            if self.position.distance_to(self.course) < COURSE_REACHED:
                self.next_mark()
            if self.course is not None and self.beating and self.tack_to is None:
                self.navigate_beat()
        if self.tack_to is not None:  # going about: the helm hard over until she's on her new heading
            self.tack_time += seconds
            error = (self.tack_to - self.heading + 180) % 360 - 180
            if abs(error) < 4 or self.tack_time > ORDERS["tack_hours"] or self.docked:
                self.tack_to = None
            else:
                turn = max(-1.0, min(1.0, error / 10))
        if self.tack_to is None and self.course is not None and not self.docked:
            turn = self.course_turn()
            paddling = paddling or not self.vessel.sails  # the raft paddles for it
        self.hours += seconds
        self.study(seconds)
        self.wear_down(seconds)
        if self.jobs and not self.docked:
            self.take_off_survivors(seconds)
        day = int(self.hours // HOURS_PER_DAY)
        while self.day < day:
            self.day += 1
            self.new_day()
        self.water_read_time = max(0, self.water_read_time - seconds)
        if self.bowline_time > 0:
            self.bowline_time = max(0.0, self.bowline_time - seconds)
            if not self.bowline_time:
                self.notice = "The bowlines have slackened. Press W to haul them taut again."
        if self.mending:
            self.mend(seconds)
        if self.hands_time > 0:
            self.hands_time = max(0.0, self.hands_time - seconds)
            if not self.hands_time:
                self.notice = "All hands stand down: the watch below goes back to its rest."
        if self.beating and self.course is not None and self.beating_up():
            self.practise("navigation", EXPERIENCE["beat"] * seconds)
        self.skill_recovery = max(0, self.skill_recovery - seconds)
        self.update_weather(seconds)
        self.collision_cooldown = max(0, self.collision_cooldown - seconds)
        if self.docked:
            self.fatigue = max(0.0, self.fatigue - 7 * seconds)
            self.short_hours = 0.0
            self.hearten(MORALE["shore"] * seconds)
            if all(self.hold.supplies.values()):
                self.heal(2.5 * seconds)
            return
        self.consume_supplies(seconds)
        if self.failed:
            self.finish("You collapsed after running out of supplies.")
            return
        self.handle_sail(seconds)
        self.drill(seconds)
        # The helm answers in real time, whatever the game speed: seconds are game hours, so divide them back.
        helm = turn * TURN_RATE * self.vessel.turn * self.steerage() * self.tack_quickness() * seconds / GAME_SPEED
        if self.tack_to is not None:  # coming onto her new heading, the helm meets her there, not past it
            error = (self.tack_to - self.heading + 180) % 360 - 180
            helm = max(-abs(error), min(abs(error), helm))
        self.heading = (self.heading + helm) % 360
        if self.tack_to is not None and self.tack_crisp:  # put about smartly, she carries her way round with her
            self.velocity.rotate_ip(helm * ORDERS["tack_carry"])
        elif self.vessel.sails and self.point_of_sail() < SAIL["turn_carry_to"]:
            # Turning with her sails full, the water along her keel swings most of her way round with her; up in
            # the wind's eye, as a tack by hand takes her, she loses it.
            self.velocity.rotate_ip(helm * SAIL["turn_carry"])
        if self.aground:  # on the shoal: she lies there until the tide lifts her or the crew heaves her off
            self.aground = max(0.0, self.aground - seconds)
            self.velocity = Vector2()
            self.speed = 0.0
            self.update_fatigue(seconds, recovery=SAIL["anchor_recovery"])
            if not self.aground:
                self.afloat = True
                self.notice = "She floats off the shoal. Read the water (C) to keep clear of it."
            return
        if self.anchored:
            # The anchor holds whatever blows; riding out a gale gives the crew no rest, though.
            self.update_fatigue(seconds, recovery=SAIL["anchor_recovery"] if self.wind.length() < GALE else 0)
            self.strain = max(0.0, self.strain - SAIL["strain_ease"] * seconds)
            return

        forward = Vector2(1, 0).rotate(self.heading)
        if self.vessel.sails:
            if self.vessel.key == "galley":
                if self.fatigue >= MAX_FATIGUE:
                    self.oars_spent = True
                elif self.fatigue <= 90:
                    self.oars_spent = False
                if row and self.crew and not self.oars_spent:
                    self.rowing = 2 if sprint and self.crew >= self.vessel.crew_min and self.fatigue < 75 else 1
            force, drag = self.sail_force(forward, seconds), 1.55
        else:
            wind_along_heading = self.wind.dot(forward)
            force = self.wind * (RAFT_WINDAGE * windage(self.wind.length(), 1.0) / SAIL["windage"]
                                 * (1 - HARBOUR["shove"] * self.shelter()))
            paddling = paddling and not braking
            self.update_fatigue(seconds, -wind_along_heading if paddling else 0, recovery=0 if paddling else 3)
            if paddling:
                effort = 1 - 0.25 * self.fatigue / MAX_FATIGUE
                force += forward * (PADDLE_ACCELERATION * effort + wind_along_heading * 1.1)
            drag = 5.2 if braking else 1.55
        if self.vessel.sails and not self.rowing and self.velocity.dot(forward) > force.dot(forward) / drag:
            drag *= SAIL["carry"]  # faster than the wind now drives her, she carries her way and slows gently
        self.velocity = (self.velocity + force * seconds) * exp(-drag * seconds)
        motion = (self.velocity + current_at(self.position, self.sea.currents) + self.in_the_race(seconds)
                  + self.work_the_tide())
        previous = self.position.copy()
        impact = self.move(motion * seconds, motion)
        if self.cross_edge(motion):
            previous = self.position - motion * seconds
        self.speed = previous.distance_to(self.position) / seconds
        self.take_ground(seconds)
        if impact > 2.4 and self.collision_cooldown == 0:
            harm = ((impact - 2.4) * 7 + 4) * 100 / self.vessel.strength * self.lessened("hull_harm", "carpentry")
            self.hull = max(0, self.hull - max(1, round(harm)))
            self.collision_cooldown = 1.0
            if self.failed:
                self.finish(f"The {self.ship_name} broke apart on the coast.")
            else:
                self.notice = "Hull leaking. Press R to repair." if self.leaking else "Shore strike. Hull damaged."

    def point_of_sail(self, forward=None):
        """Degrees between the heading and the way the wind blows: 0 running before it, 180 dead into it."""
        if forward is None:
            forward = Vector2(1, 0).rotate(self.heading)
        if not self.wind.length_squared():
            return 0.0
        return abs((forward.angle_to(self.wind) + 180) % 360 - 180)

    def sea_state(self):
        """How big the waves run where she is (seaway.py): 0 calm, 1 slight, 2 moderate, 3 rough, 4 very rough.
        The fetch upwind is worked out once for each tile and each five degrees of the wind's bearing."""
        wind = self.wind_mean if self.wind_mean is not None else self.wind
        strength = wind.length()
        if strength < 0.05:
            return 0
        toward = -wind.normalize()
        reach = self.degrees_to_tiles(seaway.SEA["fetch"])
        key = (self.chart.sea.key, self.chart.size, int(self.position.x // 1), int(self.position.y // 1),
               round(degrees(atan2(toward.y, toward.x)) / 5))
        cache = self.__dict__.setdefault("_fetches", {})
        if key not in cache:
            if len(cache) > 512:
                cache.clear()
            cache[key] = seaway.fetch(self.chart, self.position, toward, reach)
        fetched, ocean = cache[key]
        return seaway.state(seaway.height(strength, fetched, reach, ocean))

    def shelter(self):
        """How much of the wind the nearest harbour takes off her: 1 at the pier, falling to 0 at range."""
        nearest = min(self.position.distance_to(port.position) for port in self.chart.ports)
        return max(0.0, 1 - nearest / HARBOUR["range"])

    def felt_wind(self):
        """The wind that presses her rig: what blows, lighter in a harbour's lee, where gusts are broken."""
        return self.wind.length() * (1 - HARBOUR["lull"] * self.shelter())

    def pressure(self):
        """How hard the wind leans on her rig against what she can carry: above 1 she's overpressed."""
        vessel = self.vessel
        if not vessel.sails or self.docked or self.anchored:
            return 0.0
        point = self.point_of_sail()
        return press(self.felt_wind(), vessel.carries, self.spread, point, self.drawing(), self.handling())

    def trimmed(self):
        """How well her canvas is trimmed to draw: as well as she is handled, but a captain alone trims a close
        reef SAIL["alone_trim"] as well as a crew, enough to work slowly to windward, not only to run."""
        if self.alone():
            return self.handling() * SAIL["alone_trim"] / crew_factor(self.vessel, 0)
        return self.handling()

    def sail_drive(self):
        """Share of full drive the sails give on this heading, with this crew, sail setting and press."""
        vessel = self.vessel
        drawing = self.drawing() * self.spread * self.trimmed()
        return drawing * overpressed_drive(self.pressure())

    def sail_force(self, forward, seconds):
        vessel, strength, shelter = self.vessel, self.wind.length(), self.shelter()
        pressure = self.pressure()
        drive = vessel.drive * self.sail_drive() * strength * self.fair_gain()
        if self.rowing:
            # Sails and oars share the same hull. A following wind leaves less
            # speed to gain from the sweeps than a dead calm does.
            hands = min(1.0, self.crew / vessel.crew_min)
            pull = (9.5 if self.rowing == 2 else 5.0) * hands * (1 - .25 * self.fatigue / MAX_FATIGUE)
            drive += pull * max(0.0, 1 - drive / (vessel.drive * 1.5))
        drive *= seaway.drive_factor(self.sea_state(), vessel)  # slower in a sea too big for her
        if strength > STRONG and self.point_of_sail() > 90:  # in a gale the seas knock her head off the wind
            drive *= max(0.0, 1 - SAIL["storm_luff"] * (strength - STRONG))
        # The keel resists being pushed sideways; what's left of the wind's shove is leeway.
        side = Vector2(-forward.y, forward.x)
        grip = keel_grip(strength, KEEL_GRIP) * (1 + SAIL["bowline_grip"] if self.bowline_time > 0 else 1)
        self.velocity -= side * self.velocity.dot(side) * (1 - exp(-grip * seconds))
        self.work_the_ship(seconds, pressure, strength)
        self.work_her_seams(seconds)
        if not self.failed:
            self.strain_rig(seconds, pressure, strength)
        shove = windage(strength, self.spread) * (1 - HARBOUR["shove"] * shelter)
        return forward * drive + self.wind * shove

    def fair_gain(self):
        """How much more a fair wind drives her: SAIL["fair_gain"] more running before it, falling to nothing
        by SAIL["fair_to"] degrees off it."""
        return 1 + SAIL["fair_gain"] * max(0.0, 1 - self.point_of_sail() / SAIL["fair_to"])

    def work_the_ship(self, seconds, pressure, strength):
        """Fatigue under sail: short hands, a leak, beating to windward, fighting too much sail, a gale.
        Short hands tire only working canvas above the close reef, which few hands, or you alone, can tend."""
        vessel = self.vessel
        point = self.point_of_sail()
        above = max(0.0, self.spread - SAIL_SPREAD[0]) / (1 - SAIL_SPREAD[0])
        effort = max(0.0, 1 - self.crew / vessel.crew_min) * 6 * above + (4 if self.leaking else 0)
        hard_on = windward(point, self.drawing())
        if self.rowing:
            effort += 30 if self.rowing == 2 else 4  # fatigue points per game hour
        effort += SAIL["windward_fatigue"] * hard_on * strength
        if self.bowline_time > 0:
            effort += self.skill_fatigue(SAIL["bowline_fatigue"] * hard_on, "seamanship")
        effort += SAIL["overpressed_fatigue"] * max(0.0, pressure - 1)
        if self.hands_time > 0 and self.crew:
            effort += self.skill_fatigue(ORDERS["hands_fatigue"], "command")
        if self.beating and self.course is not None and self.beating_up():
            effort += self.skill_fatigue(ORDERS["beat_fatigue"], "navigation")
        effort += SAIL["storm_fatigue"] if strength >= GALE else 0
        effort += seaway.SEA["fatigue"] * seaway.excess(self.sea_state(), vessel)  # a sea too big for her
        rate = (effort if effort else -SAIL["recovery"]) + self.exposure_fatigue() - self.rations_rest()
        self.fatigue = max(0.0, min(MAX_FATIGUE, self.fatigue + rate * seconds))

    def work_her_seams(self, hours):
        """A sea two or more states above what she rides easily works her seams (Roger chose it): her hull wears
        [sea_state] `hull_wear` points an hour for each state past the first, but the waves alone never wear it
        below a leak's edge (LEAK_HULL), so they slow and weary a small ship and send her for the land, and never
        sink her by themselves."""
        over = seaway.excess(self.sea_state(), self.vessel) - 1
        if over <= 0 or self.hull <= LEAK_HULL:
            return
        self.sea_harm += seaway.SEA["hull_wear"] * over * hours
        whole = int(self.sea_harm)
        if whole:
            self.sea_harm -= whole
            self.hull = max(LEAK_HULL, self.hull - whole)
        if self.hours - self.sea_warned > SAIL["warn_hours"]:
            self.sea_warned = self.hours
            self.notice = "The seas are working her seams, too big for her. Make for the shelter of the land."

    def strain_rig(self, seconds, pressure, strength):
        """Too much sail strains the rig, and when the strain fills, a sail splits or the mast goes."""
        if pressure > 1.1 and self.hours - self.press_warned > SAIL["warn_hours"]:
            self.press_warned = self.hours
            self.notice = "She's overpressed, heeling hard and sagging to leeward. Take in a reef (Down)."
        straining = self.strain
        if pressure > SAIL["strain_from"]:
            self.strain += SAIL["strain_rate"] * (pressure - SAIL["strain_from"]) * seconds
        else:
            self.strain = max(0.0, self.strain - SAIL["strain_ease"] * seconds)
        if straining < 30 <= self.strain:
            self.notice = "The rig groans and the yard bends. Shorten sail, or something will give!"
        if self.strain < 100:
            return
        # Below a gale the sail is the weak link, and gives before the mast does, however hard she's pressed.
        self.strain = 0.0
        self.sail, self.spread = 0, min(self.spread, SAIL_SPREAD[0])  # what's left aloft, or the spare, close-reefed
        if strength >= GALE:
            self.dismasted = True
            self.hull = max(0, self.hull - SAIL["mast_hull"])
            if self.failed:
                self.finish(f"The {self.ship_name}'s mast went by the board and tore her open.")
                return
            self.notice = (f"The mast goes by the board! You rig a scrap of sail on the stump. Anchor and press R to step "
                           f"a new mast ({self.mast_lumber} lumber), or any shipwright fits one.")
        else:
            self.fatigue = min(MAX_FATIGUE, self.fatigue + SAIL["split_fatigue"])
            self.notice = "A sail splits with a crack like a gun! The crew bends on a spare, close-reefed."

    def move(self, displacement, motion):
        # Resolve axes separately so a glancing strike can slide along the coast. The world's outer edge,
        # where no chart lies beyond, stops her like a wall of fog, not a shore: no strike, no harm.
        impact = 0.0
        for axis in (0, 1):
            proposed = self.position.copy()
            proposed[axis] += displacement[axis]
            if self.chart.is_navigable(proposed):
                self.position = proposed
            else:
                if not self.chart.is_navigable(proposed, edge=False):
                    impact = max(impact, abs(motion[axis]))
                self.velocity[axis] = 0
        return impact


def port_route(chart, origin, destination, searches=None):
    """The way a merchant sails between two ports: straight if she can, else the shortest way tile by tile
    with the corners cut. searches: a dict to keep each origin's search in, so the next route from the same
    port takes it up where it stopped (the same search, so the same routes)."""
    start, end = origin.position, destination.position
    if chart.can_sail_between(start, end):
        return (start, end)

    origin_cell = floor(start.x), floor(start.y)
    destination_cell = floor(end.x), floor(end.y)
    searches = {} if searches is None else searches
    if origin_cell not in searches:
        searches[origin_cell] = deque([origin_cell]), {origin_cell: None}
    frontier, previous = searches[origin_cell]
    while frontier and destination_cell not in previous:
        x, y = frontier.popleft()
        for neighbor in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if neighbor not in previous and chart.open_cell(neighbor):
                previous[neighbor] = (x, y)
                frontier.append(neighbor)
    if destination_cell not in previous:
        raise ValueError(f"No open water route from {origin.name} to {destination.name}.")

    points = []
    cell = destination_cell
    while cell is not None:
        points.append(Vector2(cell) + (0.5, 0.5))
        cell = previous[cell]
    points.reverse()

    # Cut the grid corners wherever open water gives a straight passage.
    route = [start]
    while points:
        latest = next(index for index in range(len(points) - 1, -1, -1)
                      if chart.can_sail_between(route[-1], points[index]))
        route.append(points[latest])
        points = points[latest + 1:]
    return tuple(route)


# Pilgrims and other people's freight pay a venture's running costs and a little over; its own cargo
# is the gamble. Both as shares of the venture's capital per passage.
# All three are in data/economy.toml.
FREIGHT = tuple(ECONOMY["ventures"]["freight"])
RUNNING_COSTS = ECONOMY["ventures"]["running_costs"]
HAZARDS = tuple((hazard["chance"], hazard["what"], hazard["loss"])  # chance per passage, what, share of cargo lost
                for hazard in ECONOMY["ventures"]["hazards"])


@dataclass
class MerchantShip:
    port: Port
    speed: float
    wait: float
    venture: Venture | None = None
    vessel: VesselClass = JALBA
    capacity: int = 12
    position: Vector2 = field(init=False)
    heading: float = 0.0
    destination: Port | None = None
    waypoints: deque = field(default_factory=deque)
    cargo: tuple | None = None  # (product, bales, cost)
    flag: str = ""  # the nation she sails under: her home port's
    home: str = ""  # her home port, whose prosperity rises and falls with her voyages

    def __post_init__(self):
        self.position = self.port.position
        self.flag = self.flag or NATION_OF.get(self.port.name, "")
        self.home = self.home or self.port.name

    @property
    def name(self):
        return self.venture.name if self.venture else "merchant"


# Every sea route the traffic has worked out, by (sea key, origin, destination), as points in tiles: the
# guildhall prices its jobs by these, rather than search the chart again (on a 4x chart that took a second).
ROUTES = {}


class PortTraffic:
    """The merchant ships plying between the ports, each one a venture you can buy into."""

    def __init__(self, chart, random=None):
        self.random = random if random is not None else Random()
        self.ports = chart.ports
        self.routes = {}
        searches = {}  # each port's search for the others, taken up again for the next
        for origin, destination in combinations(self.ports, 2):
            route = port_route(chart, origin, destination, searches)
            self.routes[origin, destination] = route[1:]
            self.routes[destination, origin] = route[-2::-1]
            ROUTES[chart.sea.key, origin.name, destination.name] = tuple(route)
            ROUTES[chart.sea.key, destination.name, origin.name] = tuple(route[::-1])
        self.ships = [  # each sets out from the next port in turn, the sea's first port again after its last
            MerchantShip(self.ports[index % len(self.ports)], speed, index * 2.5 + self.random.uniform(0.5, 2.4),
                         Venture(name, owner), vessel, capacity)
            for index, (name, owner, vessel, speed, capacity) in enumerate(chart.sea.merchants)
        ]

    @property
    def ventures(self):
        return [ship.venture for ship in self.ships]

    @staticmethod
    def levy(crowns, port, flag):
        """The customs a ship pays in a port, and the crown that takes them: (rate, crown or None)."""
        crown = crowns.get(NATION_OF.get(port.name)) if crowns else None
        return (crown.rate_for(flag == NATION_OF.get(port.name)), crown) if crown else (0.0, None)

    def depart(self, ship, markets, crowns=None):
        ship.destination = self.random.choice([port for port in self.ports if port != ship.port])
        ship.waypoints.extend(self.routes[ship.port, ship.destination])
        ship.venture.last = f"Bound for {ship.destination.name}"
        if markets is None:
            return
        # Buy the ware that pays best at the destination, customs paid at both ends, while each bale still
        # shows a margin. Heavy customs leave her sailing light, and the goods stay where they are.
        origin, destination = markets[ship.port.name], markets[ship.destination.name]
        (tax, crown), (tax_there, _) = self.levy(crowns, ship.port, ship.flag), self.levy(crowns, ship.destination,
                                                                                         ship.flag)
        product, gap = best_ware(origin, destination, (tax, tax_there))
        bales = cost = 0
        listing = origin.get(product)
        while gap > 0 and bales < ship.capacity and listing.stock > 0:
            plain = listing.prices(product)
            price = with_customs(plain, tax)[0]
            if crown is not None:
                crown.collect(price - plain[0])
            listing.stock -= 1
            bales += 1
            cost += price
            gap = (with_customs(destination[product].prices(product), tax_there)[1]
                   - with_customs(listing.prices(product), tax)[0])
        ship.cargo = (product, bales, cost) if bales else None
        if bales:
            ship.venture.last = f"Bound for {ship.destination.name} with {product.name.lower()}"

    def arrive(self, ship, markets, account, crowns=None, towns=None):
        """Sell the cargo, book the venture's profit, and pay any dividend. Returns a notice or ''."""
        venture = ship.venture
        proceeds, cost, mishap = 0, 0, ""
        if ship.cargo and markets is not None:
            product, bales, cost = ship.cargo
            for chance, what, loss in HAZARDS:
                if self.random.random() < chance:
                    mishap, bales = what, bales - round(bales * loss)
                    break
            listing = markets[ship.port.name][product]
            tax, crown = self.levy(crowns, ship.port, ship.flag)
            for _ in range(bales):
                plain = listing.prices(product)[1]
                paid = with_customs((0, plain), tax)[1]
                if crown is not None:
                    crown.collect(plain - paid)
                proceeds += paid
                listing.stock += 1
        ship.cargo = None
        freight = venture.capital * (self.random.uniform(*FREIGHT) - RUNNING_COSTS)
        profit = round(proceeds - cost + freight)
        share_before = venture.prices()[1]
        dividend = venture.settle(profit)
        if towns is not None:
            fortunes.voyage_made(towns, ship.home, profit, bool(mishap))
        venture.last = (f"{mishap.capitalize()} off {ship.port.name}" if mishap else
                        f"In {ship.port.name}, {'+' if profit >= 0 else '-'}{abs(profit):,} coins")
        # News of her travels as news did: you see it if you lie in the port she comes into. Otherwise the
        # house's factor there writes to you, and the letter waits at a counting house; and bad news runs ahead
        # of the letter, as talk on the waterfront, for a sailor at the inn or a passing ship to tell.
        watching = towns is not None and towns.docked is not None and towns.docked.name == ship.port.name
        if mishap and towns is not None and not watching:
            towns.happened(ship.port.name, f"The {venture.name} {mishap} off {ship.port.name}.")
        held = account.held(venture) if account is not None else 0
        if not held:
            return ""
        if dividend:
            paid = round(dividend * held)
            account.deposit += paid
            if watching:
                return f"You watch the {venture.name} come in and unload: {paid:,} coins paid into your account."
            words = f"the {venture.name} came in, and {paid:,} coins are paid into your account."
        elif mishap:
            if towns is not None:
                change = round((venture.prices()[1] - share_before) * held)
                ledger.mark(towns, "wreck", "A venture miscarried", f"The {venture.name} {mishap}",
                            f"Off {ship.port.name}  ·  your {held} shares: {change:+,}")
            if watching:
                return f"You watch the {venture.name} limp in: she {mishap}. Her shares fell."
            words = f"the {venture.name} {mishap} off the port. Her shares fell."
        else:
            if watching:
                return f"You watch the {venture.name} come in with nothing to show. No dividend."
            words = f"the {venture.name} came in with nothing to show. No dividend."
        if towns is None:
            return f"From {ship.port.name}: {words}"
        towns.write_letter(ship.port.name, words)
        return ""

    def update(self, seconds, markets=None, account=None, crowns=None, towns=None):
        """Move the ships. Returns notices for the player about ventures they hold shares in. crowns: the
        voyage's, to take customs; without them the ships trade untaxed. towns: the voyage, whose towns'
        prosperity each ship's voyages raise or sink at home."""
        notices = []
        for ship in self.ships:
            if ship.destination is None:
                ship.wait -= seconds
                if ship.wait > 0:
                    continue
                self.depart(ship, markets, crowns)

            target = ship.waypoints[0]
            direction = target - ship.position
            ship.heading = degrees(atan2(direction.y, direction.x))
            ship.position = ship.position.move_towards(target, ship.speed * seconds)
            if ship.position == target:
                ship.waypoints.popleft()
                if not ship.waypoints:
                    ship.port = ship.destination
                    ship.destination = None
                    ship.wait = self.random.uniform(3.0, 8.0)
                    notice = self.arrive(ship, markets, account, crowns, towns)
                    if notice:
                        notices.append(notice)
        return notices
