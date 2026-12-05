from collections import deque
from dataclasses import dataclass, field
from itertools import combinations
from math import atan2, ceil, degrees, exp, floor
from pathlib import Path
from random import Random

from pygame import Vector2

from bank import DEPOSIT_RATE, LOAN_RATE, Account, Venture
from gamedata import ECONOMY

SKILLS = ECONOMY["skills"]
STORES = ECONOMY["stores"]  # the chandler's ship's stores, by key
DAY_SECONDS = (6, 96)  # the shortest and longest a game day may last, in real seconds ([time] in economy.toml)
# Game hours that pass in a real second: a day of HOURS_PER_DAY hours lasts day_seconds.
GAME_SPEED = 24 / max(DAY_SECONDS[0], min(DAY_SECONDS[1], float(ECONOMY["time"]["day_seconds"])))
STEP_HOURS = 0.05  # the longest a single step of the game runs, so a ship can't skip through a shoal
RATIONS = ECONOMY["rations"]
AWNING = ECONOMY["shipyard"]["awning"]
from market import (DRIFT, RARITY, SPECIALS, SUPPLIES, WARES, Hold, Product, best_ware, new_markets,
                    rare_listing, with_customs)
from nations import NATIONS, RULES as NATION_RULES, Crown, percent, standing
import officers as people
from officers import EFFECTS, EXPERIENCE, FIGHTING, JOBS, SKILL_INFO, TOP, Person
import fortunes
import ledger
import trades
from seas import NATION_OF, RED_SEA, SEAS, Sea, neighbour
from weather import (CLIMATES, GALE, HARBOUR, SAIL, STORM, compass, ease, gust, keel_grip, name_for, new_spell,
                     WARMTH, air, exposure, overpressed_drive, press, severity, sky, strength_band, windage,
                     windward)
from vessels import (JALBA, LUMBER_PRICE, MESS, RAFT, SAIL_HANDLING, SAIL_SETTINGS, SAIL_SPREAD, SAILOR_WAGE,
                     SIGNING_FEE, VesselClass, crew_factor, polar, trade_in)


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
TURN_RATE = 125.0
PADDLE_ACCELERATION = 6.4
# On the compressed chart, a tile represents 0.75 nautical miles; speeds are per game hour.
KNOTS_PER_TILE_PER_SECOND = 0.75
READ_WATER_SECONDS = 6.0
READ_WATER_FATIGUE = 8  # reading the water again before you've recovered from the last time
# The next spell of weather is settled this many hours before it comes, whoever is aboard: the best navigator
# aboard reads it in the sky EFFECTS["foresight"] hours ahead for each level of navigation.
FORESIGHT_HOURS = EFFECTS["foresight"] * TOP
SKILL_RECOVERY_SECONDS = 12.0
CALM_CURRENT_SPEED = 0.07
HOURS_PER_DAY = 24
AMENITY_NAMES = {"market": "market", "chandler": "chandler", "shipwright": "shipyard", "inn": "inn", "bank": "counting house",
                 "chancery": "chancery"}
GOSSIP_PRICE = ECONOMY["crew"]["round_of_drinks"]
# What reaches you of the world beyond your own ship, kept apart from the ship's log, each line tagged: the
# news of towns and trades, your ventures' fortunes, rumours heard at the inn, and merchants' trade secrets.
NEWS_TAGS = {"news": "News", "ventures": "Ventures", "rumour": "Rumour", "secret": "Trade secret"}
MOST_NEWS = 400
MOST_UNHEARD = 24  # what has befallen the towns, kept until someone tells you of it
MOST_LETTERS = 40  # the house's letters on your ventures, waiting for you at a counting house
HEARSAY_DAYS = 10  # how many days old such word may be and still be told
HAIL_RANGE = 3.0  # tiles within which you can hail a merchant ship
HAIL_HOURS = 12.0  # and a master tells you nothing new more often than this
TRADE_RULES = trades.RULES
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

    def is_land(self, x, y):
        width, height = self.size
        return not (0 <= x < width and 0 <= y < height) or self.rows[y][x] in LAND_TILES

    def is_navigable(self, position):
        # Check the raft's whole footprint against nearby coast tiles.
        for y in range(floor(position.y - RAFT_RADIUS), floor(position.y + RAFT_RADIUS) + 1):
            for x in range(floor(position.x - RAFT_RADIUS), floor(position.x + RAFT_RADIUS) + 1):
                if self.is_land(x, y):
                    closest_x = min(max(position.x, x), x + 1)
                    closest_y = min(max(position.y, y), y + 1)
                    if (position.x - closest_x) ** 2 + (position.y - closest_y) ** 2 < RAFT_RADIUS ** 2:
                        return False
        return True

    def can_sail_between(self, start, end):
        steps = max(1, ceil(start.distance_to(end) * 4))
        return all(self.is_navigable(start.lerp(end, step / steps)) for step in range(1, steps + 1))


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
    steady: bool = False  # hold the wind as set_wind left it: no spells, no gusts
    strain: float = 0.0  # how near the rig is to giving way, out of 100
    dismasted: bool = False  # the mast went by the board: a scrap of sail on the stump until a new one is stepped
    press_warned: float = -99.0  # when the log last warned that she carries too much sail, in voyage hours
    anchored: bool = True
    hull: int = MAX_HULL
    health: float = MAX_HEALTH
    fatigue: float = 0.0
    lumber: int = 2
    docked: Port | None = None
    visited: set[Port] = field(default_factory=set)
    notice: str = ""
    speed: float = 0.0
    collision_cooldown: float = 0.0
    hold: Hold = field(default_factory=Hold)
    markets: dict = None
    begun: bool = False
    supply_time: dict[Product, float] = field(default_factory=lambda: dict.fromkeys(SUPPLY_RULES, 0.0))
    water_read_time: float = 0.0
    skill_recovery: float = 0.0
    # Voyage clock in game hours (GAME_SPEED of them pass in a real second). The voyage starts at dawn.
    hours: float = 6.0
    vessel: VesselClass = RAFT
    crew: int = 0  # sailors besides yourself
    sail: int = len(SAIL_SETTINGS) - 1  # the setting ordered, an index into SAIL_SETTINGS
    spread: float = 1.0  # the sail actually set, as a share of full sail; the crew brings it to the order
    account: Account = field(default_factory=Account)
    inns: dict[str, int] = None
    sold: dict[str, int] = field(default_factory=dict)  # units of wares you've sold in each port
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
    rations: dict[str, float] = field(default_factory=dict)  # share of a full ration of each, from the menu (P)
    awning: bool = False  # an awning rigged over her deck against the heat
    # Every port's price level in each trade (trades.py), by port name, for every town in the world.
    trades: dict[str, dict[str, float]] = None
    # How well each port is doing. It sets how many industries stand round the town; trade and investment
    # are to raise it.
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

    def __post_init__(self):
        self.position = Vector2(self.chart.spawn)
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
            self.wind_goal, self.wind_time = new_spell(self.random, CLIMATES[sea.key])
            self.wind = Vector2(self.wind_goal)
        if self.wind_mean is None:
            self.wind_mean = Vector2(self.wind)

    def meet(self, sea):
        """Open the books on a sea's ports the first time the voyage reaches it."""
        for name, listings in new_markets(sea).items():
            if name not in self.markets:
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

    def toggle_dock(self):
        if self.failed:
            return
        if self.docked:
            self.notice = f"Cast off from {self.docked.name}."
            self.docked = None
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
        if port not in self.visited:
            self.practise("navigation", EXPERIENCE["landfall"])
        self.visited.add(port)
        self.see_ashore(port.name)
        if "market" in self.sea.port(port.name).amenities:
            self.last_market = port.name
        if all(other in self.visited for other in self.chart.ports):
            self.notice = f"Docked at {port.name}. All {len(self.chart.ports)} ports of {self.sea.name} visited."
        else:
            self.notice = f"Docked at {port.name}."
        self.offer_special(port.name)

    def toggle_anchor(self):
        if self.docked or self.failed:
            return
        self.anchored = not self.anchored
        self.begun = self.begun or not self.anchored
        self.stop()
        self.notice = "Anchor down." if self.anchored else "Anchor raised."

    def repair(self):
        if self.failed:
            return
        need = self.repair_lumber
        if self.hull == MAX_HULL and self.dismasted:
            need = self.mast_lumber
            if self.lumber >= need:
                self.lumber -= need
                self.dismasted, self.strain = False, 0.0
                self.notice = f"The crew steps a new mast. Used {need} lumber."
                self.practise("carpentry", EXPERIENCE["mast"])
            else:
                self.notice = f"A new mast takes {need} lumber; you have {self.lumber}."
        elif self.hull == MAX_HULL:
            self.notice = f"The {self.ship_name} is already sound."
        elif self.lumber >= need:
            self.lumber -= need
            mended, self.hull = MAX_HULL - self.hull, MAX_HULL
            self.notice = f"Hull repaired. Used {'one lumber' if need == 1 else f'{need} lumber'}."
            self.practise("carpentry", EXPERIENCE["carpentry"] * mended)
            if self.dismasted:
                self.notice += f" Press R again to step a new mast ({self.mast_lumber} lumber)."
        elif self.lumber:
            self.notice = f"The {self.ship_name} needs {need} lumber to repair; you have {self.lumber}."
        else:
            self.notice = "No lumber left for repairs."

    @property
    def repair_lumber(self):
        """The lumber a repair at sea takes: less with a good carpenter aboard, but at least one."""
        return max(1, int(self.vessel.repair_lumber * self.lessened("repair_lumber", "carpentry") + 0.5))

    @property
    def ship_name(self):
        return "raft" if self.vessel is RAFT else self.vessel.name.lower()

    @property
    def mouths(self):
        """How many rations' worth the ship eats: yourself, plus one for every mess of sailors."""
        return 1 + self.crew / MESS

    @property
    def wages(self):
        return self.crew * SAILOR_WAGE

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
            self.notice = (f"Dismasted: only a scrap of sail on the stump. R steps a new mast with {self.mast_lumber} "
                           "lumber, or any shipwright fits one.")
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
        """How well the crew works her: short-handed or weary, worse; a full crew a little better."""
        return (crew_factor(self.vessel, self.crew) * (1 - SAIL["weary"] * self.fatigue / MAX_FATIGUE)
                * self.bettered("handling", "seamanship") * self.bettered("command", "command"))

    @property
    def mast_lumber(self):
        return SAIL["mast_lumber"] * self.vessel.repair_lumber

    # --- the weather
    def set_wind(self, wind, hours=999):
        """Hold the wind steady as given, with no spells or gusts: for tests and set pieces."""
        self.wind, self.wind_mean, self.wind_goal = Vector2(wind), Vector2(wind), Vector2(wind)
        self.wind_time, self.gust, self.steady = hours, 0.0, True

    def update_weather(self, hours):
        if self.steady:
            return
        climate = CLIMATES[self.sea.key]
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
        self.wind_mean = ease(self.wind_mean, self.wind_goal, hours)
        self.gust = gust(self.random, self.gust, climate, hours)
        self.wind = self.wind_mean * max(0.0, 1 + self.gust)

    def sky(self):
        """The sky overhead now (weather.Sky): it follows the wind, without its gusts."""
        return sky(self.wind_mean.length(), self.sea.warm, self.hours % HOURS_PER_DAY)

    def air(self):
        """The air, in °C."""
        return air(CLIMATES[self.sea.key], self.hours % HOURS_PER_DAY, self.wind_mean.length(), self.sky().rain)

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
        return EFFECTS["foresight"] * self.best("navigation")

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
        return min(1.0, STEERAGE_FLOOR + (1 - STEERAGE_FLOOR) * self.speed / (self.vessel.full_way * 0.45))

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
            [key, round(crown.treasury), round(crown.trend()), crown.rate, round(crown.squeeze, 2),
             standing(crown, key), crown.news]
            for key, crown in sorted(self.crowns.items(), key=lambda item: -item[1].treasury)]}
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
        """What you pay for a unit in a port's market and are paid for one, customs and all."""
        return with_customs(listing.prices(product), self.customs(port))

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
            rate = self.crowns[nation.key].rate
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
            self.notice = f"You already sail a {vessel.name.lower()}."
        elif vessel not in self.shipwright(port):
            self.notice = f"No one in {port} builds a {vessel.name.lower()}."
        elif self.hold.cargo > vessel.cargo:
            self.notice = f"Your {self.hold.cargo} bales won't fit in a {vessel.name.lower()}'s hold."
        elif self.hold.coins < cost:
            self.notice = f"The {vessel.name.lower()} costs {cost:,} coins after your trade-in. You're short."
        else:
            self.hold.coins -= cost
            self.vessel, self.hull, self.sail, self.spread = vessel, MAX_HULL, len(SAIL_SETTINGS) - 1, 1.0
            self.dismasted, self.strain = False, 0.0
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
            self.notice = f"Bought a {vessel.name.lower()} {deal}, with your old ship traded in.{short}{left}"
            paid = f"{cost:,} coins after your trade-in" if cost >= 0 else f"{-cost:,} coins in change"
            ledger.mark(self, "ship", f"Bought a {vessel.name.lower()}", f"{paid}, at {port}",
                        f"A yard would allow {trade_in(vessel, MAX_HULL):,} for her")

    def buy_lumber(self, quantity=1):
        if self.ashore("shipwright") is None:
            return
        affordable = self.hold.coins // LUMBER_PRICE
        count = affordable if quantity is None else min(quantity, affordable)
        if not count:
            self.notice = "You don't have enough coins."
            return
        self.hold.coins -= count * LUMBER_PRICE
        self.lumber += count
        self.notice = f"Bought {count} lumber for {count * LUMBER_PRICE} coins."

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
            self.notice = f"The shipwrights made good the hull{mast} for {cost:,} coins."

    def hire(self, quantity=1):
        port = self.ashore("inn")
        if port is None:
            return
        room = self.vessel.crew_max - self.crew
        available = self.inns.get(port, 0)
        count = min(room, available, self.hold.coins // SIGNING_FEE)
        if quantity is not None:
            count = min(count, quantity)
        if not room:
            self.notice = "There's no room aboard a raft." if self.vessel is RAFT else "Your crew is full."
        elif not available:
            self.notice = f"No sailors are looking for a berth in {port} today."
        elif not count:
            self.notice = "You don't have enough coins."
        else:
            self.crew += count
            self.inns[port] -= count
            self.hold.coins -= count * SIGNING_FEE
            hands = "one sailor" if count == 1 else f"{count} sailors"
            self.notice = f"Signed on {hands} for {count * SIGNING_FEE} coins."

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

    def gossip(self):
        """Buy a round at the inn and hear what another port is paying."""
        port = self.ashore("inn")
        if port is None:
            return
        if self.hold.coins < GOSSIP_PRICE:
            self.notice = "You can't stand a round."
            return
        self.hold.coins -= GOSSIP_PRICE
        here = self.on_offer(port)
        elsewhere = [name for name in self.markets if name != port]
        other = self.random.choice(elsewhere)
        product, gap = best_ware(here, self.on_offer(other))
        if product is not None and gap > 0:
            _, sell = self.markets[other][product].prices(product)
            self.tell("rumour", f"A sailor from {other} says {product.name.lower()} sells there for {sell}, "
                                f"{gap} more than it costs in {port}.")
        else:
            self.tell("rumour", f"A sailor from {other} grumbles that nothing from {port} pays there this week.")
        heard = self.hearsay("A sailor at the inn")
        if heard:
            self.notice = f"{self.notice} {heard}"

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
        for key, crown in self.crowns.items():
            crown.new_day(key, self.random, self.thriving(key), self.people(key))
        # The towns' day after the crowns', so a plague is the news its realm is left with.
        # What befalls your ship is the dawn's notice. What befalls the towns waits, unheard, until someone tells
        # you: a sailor at the inn, a ship you hail, or your own eyes when you put in at the town.
        notices = []
        here = set(self.sea.port_names.values())
        for port, news, _, disaster in fortunes.new_day(self.prosperity, self.population, self.day, self.random):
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
            trades.settle(levels, listings, self.level(port), crown.squeeze if crown else 0.0)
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
        for officer in list(self.officers):
            if self.hold.coins >= officer.wage:
                self.hold.coins -= officer.wage
            else:
                self.officers.remove(officer)
                notices.append(f"{officer.name}, your {officer.job}, went ashore unpaid.")
                ledger.mark(self, "ledger", f"Your {officer.job} went ashore", f"{officer.name}, unpaid at dawn")
        if self.crew:
            paid = min(self.crew, self.hold.coins // SAILOR_WAGE)
            self.hold.coins -= paid * SAILOR_WAGE
            if paid < self.crew:
                # A master at arms keeps some of the unpaid aboard, for a while.
                gone = max(1, round((self.crew - paid) * self.lessened("desertion", "arms")))
                self.crew -= gone
                notices.append(f"{gone} unpaid sailor{'s' * (gone > 1)} deserted.")
        seized = self.account.seize(self.credit_limit(), self.ventures)
        if seized:
            notices.append(seized)
        if notices:
            self.notice = " ".join(notices)
        ledger.record_day(self)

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

    def tell(self, tag, words, show=True):
        """File a line of news under a tag of NEWS_TAGS; with show, it is also the notice of the moment."""
        self.news.insert(0, (self.hours, tag, words))
        del self.news[MOST_NEWS:]
        if show:
            self.notice = words

    def finish(self, notice):
        self.notice = notice
        self.water_read_time = 0.0
        self.stop()

    def read_water(self):
        if self.failed:
            return
        # The best seaman aboard reads it longer, and spares you the strain.
        if self.skill_recovery > 0:
            self.fatigue = min(MAX_FATIGUE, self.fatigue + self.read_strain())
            self.notice = "Repeatedly reading the water adds fatigue."
        self.water_read_time = self.read_hours()
        self.skill_recovery = SKILL_RECOVERY_SECONDS

    def trade(self, product, buying, quantity=1):
        """Trade up to quantity units at the docked port's market; None trades as many as possible."""
        if self.failed or self.docked is None or self.docked.name not in self.markets:
            return
        if self.ashore("market") is None:
            return
        port = self.docked.name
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
                                      self.customs(port), self.crown(port))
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

    def best(self, skill):
        """The best level aboard in a skill."""
        return self.doer(skill).level(skill)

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
        for person, share in learners:
            level = person.learn(skill, share)
            if level is not None:
                name = SKILL_INFO[skill]["name"].lower()
                if person.captain:
                    self.notice = f"Your {name} grows: you are level {level} in it now."
                else:
                    self.notice = (f"{person.name}, your {person.job}, grows in {name}: level {level} now. "
                                   f"He'll ask {person.wage} a day from dawn.")

    def drill(self, hours):
        """An hour's work at sea teaches what it calls for: sail handling, the way, the crew, and arms drill."""
        under_sail = self.vessel.sails and self.spread > 0 and not self.anchored
        if under_sail:
            hard = 2.0 if self.wind.length() >= GALE else 1.0
            self.practise("seamanship", EXPERIENCE["seamanship"] * hard * hours)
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
        return self.skill(product.category) >= SKILLS["see_rates_at"]

    def price_walk(self, product):
        """How far a big order walks the price, as a share of the plain market's walk."""
        return max(0.0, 1 - SKILLS["bulk_per_level"] * self.skill(product.category))

    # --- each port's special good
    def on_offer(self, port):
        """The listings a port's market shows you: all it trades, less a special good it hasn't shown you yet."""
        listings = self.markets[port]
        special = SPECIALS.get(port)
        if special is None or port in self.opened or self.flourishing(port):
            return listings
        return {product: listing for product, listing in listings.items() if product is not special[0]}

    def unmet(self, port):
        """What still keeps a port's special good off the market, as (condition, wanted, have) triples."""
        if port not in SPECIALS or port in self.opened or self.flourishing(port):
            return []
        missing = []
        for condition, wanted in SPECIALS[port][1].items():
            if condition == "sold" and self.sold.get(port, 0) < wanted:
                missing.append((condition, wanted, self.sold.get(port, 0)))
            elif condition == "prosperity" and self.prosperity.get(port, 0) < wanted:
                missing.append((condition, wanted, self.prosperity.get(port, 0)))
            elif condition == "industry" and wanted not in self.industries(port):
                missing.append((condition, wanted, None))
        return missing

    def industries(self, port):
        """The industries standing round a port of this chart's sea, as the close view lays them out."""
        import town
        where = next((place for place in self.chart.ports if place.name == port), None)
        if where is None:
            return set()
        laid = town.lay_out(self.chart, self.sea, where, prosperity=self.prosperity.get(port))
        return {building.kind for building in laid.buildings if building.kind in town.INDUSTRY}

    def flourishing(self, port):
        """Whether a town is prosperous enough that its merchants bring out their special good for anyone."""
        return fortunes.flourishing(port, self.prosperity.get(port, fortunes.PLACES[port].sailors))

    def offer_special(self, port):
        """Bring a port's special good to market once its conditions are met, and say so."""
        if port not in SPECIALS or port in self.opened or self.unmet(port):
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

    def update_fatigue(self, seconds, headwind=0.0, recovery=0.0, short_handed=0.0):
        effort = ((max(0.0, headwind - 0.9) * 7 + short_handed * 6 + (4 if self.leaking else 0))
                  * self.lessened("effort", "command"))
        rate = (effort if effort else -recovery) + self.exposure_fatigue() - self.rations_rest()
        self.fatigue = max(0.0, min(MAX_FATIGUE, self.fatigue + rate * seconds))

    def update(self, seconds, turn, paddling, braking):
        """Advance the voyage. paddling and braking are the raft's held keys; ships use trim()."""
        if self.failed:
            return
        self.hours += seconds
        day = int(self.hours // HOURS_PER_DAY)
        while self.day < day:
            self.day += 1
            self.new_day()
        self.water_read_time = max(0, self.water_read_time - seconds)
        self.skill_recovery = max(0, self.skill_recovery - seconds)
        self.update_weather(seconds)
        self.collision_cooldown = max(0, self.collision_cooldown - seconds)
        if self.docked:
            self.fatigue = max(0.0, self.fatigue - 7 * seconds)
            if all(self.hold.supplies.values()):
                self.heal(2.5 * seconds)
            return
        self.consume_supplies(seconds)
        if self.failed:
            self.finish("You collapsed after running out of supplies.")
            return
        self.handle_sail(seconds)
        self.drill(seconds)
        self.heading = (self.heading + turn * TURN_RATE * self.vessel.turn * self.steerage() * seconds) % 360
        if self.anchored:
            # The anchor holds whatever blows; riding out a gale gives the crew no rest, though.
            self.update_fatigue(seconds, recovery=SAIL["anchor_recovery"] if self.wind.length() < GALE else 0)
            self.strain = max(0.0, self.strain - SAIL["strain_ease"] * seconds)
            return

        forward = Vector2(1, 0).rotate(self.heading)
        if self.vessel.sails:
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
        self.velocity = (self.velocity + force * seconds) * exp(-drag * seconds)
        motion = self.velocity + current_at(self.position, self.sea.currents)
        previous = self.position.copy()
        impact = self.move(motion * seconds, motion)
        if self.cross_edge(motion):
            previous = self.position - motion * seconds
        self.speed = previous.distance_to(self.position) / seconds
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
        return press(self.felt_wind(), vessel.carries, self.spread, point, polar(vessel.rig, point), self.handling())

    def sail_drive(self):
        """Share of full drive the sails give on this heading, with this crew, sail setting and press."""
        vessel = self.vessel
        drawing = polar(vessel.rig, self.point_of_sail()) * self.spread * self.handling()
        return drawing * overpressed_drive(self.pressure())

    def sail_force(self, forward, seconds):
        vessel, strength, shelter = self.vessel, self.wind.length(), self.shelter()
        pressure = self.pressure()
        drive = vessel.drive * self.sail_drive() * strength
        # The keel resists being pushed sideways; what's left of the wind's shove is leeway.
        side = Vector2(-forward.y, forward.x)
        self.velocity -= side * self.velocity.dot(side) * (1 - exp(-keel_grip(strength, KEEL_GRIP) * seconds))
        self.work_the_ship(seconds, pressure, strength)
        if not self.failed:
            self.strain_rig(seconds, pressure, strength)
        shove = windage(strength, self.spread) * (1 - HARBOUR["shove"] * shelter)
        return forward * drive + self.wind * shove

    def work_the_ship(self, seconds, pressure, strength):
        """Fatigue under sail: short hands, a leak, beating to windward, fighting too much sail, a gale.
        Short hands tire only working canvas above the close reef, which few hands, or you alone, can tend."""
        vessel = self.vessel
        point = self.point_of_sail()
        above = max(0.0, self.spread - SAIL_SPREAD[0]) / (1 - SAIL_SPREAD[0])
        effort = max(0.0, 1 - self.crew / vessel.crew_min) * 6 * above + (4 if self.leaking else 0)
        effort += SAIL["windward_fatigue"] * windward(point, polar(vessel.rig, point)) * strength
        effort += SAIL["overpressed_fatigue"] * max(0.0, pressure - 1)
        effort += SAIL["storm_fatigue"] if strength >= GALE else 0
        rate = (effort if effort else -SAIL["recovery"]) + self.exposure_fatigue() - self.rations_rest()
        self.fatigue = max(0.0, min(MAX_FATIGUE, self.fatigue + rate * seconds))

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
            self.notice = (f"The mast goes by the board! You rig a scrap of sail on the stump. R steps a new mast "
                           f"({self.mast_lumber} lumber), or any shipwright fits one.")
        else:
            self.fatigue = min(MAX_FATIGUE, self.fatigue + SAIL["split_fatigue"])
            self.notice = "A sail splits with a crack like a gun! The crew bends on a spare, close-reefed."

    def move(self, displacement, motion):
        # Resolve axes separately so a glancing strike can slide along the coast.
        impact = 0.0
        for axis in (0, 1):
            proposed = self.position.copy()
            proposed[axis] += displacement[axis]
            if self.chart.is_navigable(proposed):
                self.position = proposed
            else:
                impact = max(impact, abs(motion[axis]))
                self.velocity[axis] = 0
        return impact


def port_route(chart, origin, destination):
    start, end = origin.position, destination.position
    if chart.can_sail_between(start, end):
        return (start, end)

    origin_cell = floor(start.x), floor(start.y)
    destination_cell = floor(end.x), floor(end.y)
    frontier = deque([origin_cell])
    previous = {origin_cell: None}
    while frontier and destination_cell not in previous:
        x, y = frontier.popleft()
        for neighbor in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if neighbor not in previous and chart.is_navigable(Vector2(neighbor) + (0.5, 0.5)):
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


class PortTraffic:
    """The merchant ships plying between the ports, each one a venture you can buy into."""

    def __init__(self, chart, random=None):
        self.random = random if random is not None else Random()
        self.ports = chart.ports
        self.routes = {}
        for origin, destination in combinations(self.ports, 2):
            route = port_route(chart, origin, destination)
            self.routes[origin, destination] = route[1:]
            self.routes[destination, origin] = route[-2::-1]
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
