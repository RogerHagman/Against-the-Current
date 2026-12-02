from collections import deque
from dataclasses import dataclass, field
from itertools import combinations
from math import atan2, ceil, degrees, exp, floor
from pathlib import Path
from random import Random

from pygame import Vector2

from bank import LOAN_RATE, Account, Venture
from market import FOOD, SUPPLIES, WARES, WATER, Hold, Product, best_ware, new_markets
from seas import RED_SEA, Sea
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
# Each supply has a consumption interval and a health loss per second when absent.
SUPPLY_RULES = {FOOD: (15, 0.85), WATER: (10, 1.65)}
TURN_RATE = 125.0
PADDLE_ACCELERATION = 6.4
# On the compressed chart, a tile represents 0.75 nautical miles and a real second one game hour.
KNOTS_PER_TILE_PER_SECOND = 0.75
READ_WATER_SECONDS = 6.0
SKILL_RECOVERY_SECONDS = 12.0
CALM_CURRENT_SPEED = 0.07
HOURS_PER_DAY = 24
AMENITY_NAMES = {"market": "market", "shipwright": "shipyard", "inn": "inn", "bank": "counting house"}
GOSSIP_PRICE = 8
WINDAGE = 0.2  # how much a sailing ship is pushed bodily downwind
KEEL_GRIP = 4.0  # how quickly a keel kills sideways drift
# A ship steers by the water flowing past her rudder: with little way on she barely answers the helm.
STEERAGE_FLOOR = 0.3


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
    wind: Vector2 = field(default_factory=lambda: Vector2(0.9, -0.5))
    wind_time: float = 12.0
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
    # Voyage clock in game hours; a real second is one hour. The voyage starts at dawn.
    hours: float = 6.0
    vessel: VesselClass = RAFT
    crew: int = 0  # sailors besides yourself
    sail: int = len(SAIL_SETTINGS) - 1  # the setting ordered, an index into SAIL_SETTINGS
    spread: float = 1.0  # the sail actually set, as a share of full sail; the crew brings it to the order
    account: Account = field(default_factory=Account)
    inns: dict[str, int] = None
    # How well each port is doing. It sets how many industries stand round the town; trade and investment
    # are to raise it.
    prosperity: dict[str, int] = None
    ventures: list[Venture] = field(default_factory=list)  # the merchant ships' ventures, shared with traffic

    def __post_init__(self):
        self.position = Vector2(self.chart.spawn)
        self.day = int(self.hours // HOURS_PER_DAY)
        sea = self.chart.sea
        self.notice = self.notice or sea.opening
        if self.markets is None:
            self.markets = new_markets(sea)
        if self.inns is None:
            self.inns = {port.name: port.sailors for port in sea.ports}
        if self.prosperity is None:
            self.prosperity = {port.name: port.sailors for port in sea.ports}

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
        self.visited.add(port)
        if len(self.visited) == len(self.chart.ports):
            self.notice = f"Docked at {port.name}. All {len(self.visited)} ports visited."
        else:
            self.notice = f"Docked at {port.name}."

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
        need = self.vessel.repair_lumber
        if self.hull == MAX_HULL:
            self.notice = f"The {self.ship_name} is already sound."
        elif self.lumber >= need:
            self.lumber -= need
            self.hull = MAX_HULL
            self.notice = f"Hull repaired. Used {'one lumber' if need == 1 else f'{need} lumber'}."
        elif self.lumber:
            self.notice = f"The {self.ship_name} needs {need} lumber to repair; you have {self.lumber}."
        else:
            self.notice = "No lumber left for repairs."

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
        return SUPPLY_RULES[product][0] / self.mouths

    def trim(self, step):
        """Shake out a reef (step 1) or take one in (step -1). The crew needs a moment to do it."""
        if self.failed or not self.vessel.sails:
            return
        sail = max(0, min(len(SAIL_SETTINGS) - 1, self.sail + step))
        if sail != self.sail:
            self.sail = sail
            self.notice = f"{SAIL_SETTINGS[sail]}."
        elif step < 0:
            self.notice = "She's close-reefed. Drop anchor to stop."

    def handle_sail(self, seconds):
        """The crew reefs or shakes out toward the order, quicker with a full crew."""
        goal = SAIL_SPREAD[self.sail]
        rate = SAIL_HANDLING * crew_factor(self.vessel, self.crew) if self.vessel.crew_min else SAIL_HANDLING
        step = rate * seconds
        self.spread = goal if abs(goal - self.spread) <= step else self.spread + step * (1 if goal > self.spread else -1)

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

    def credit_limit(self):
        return self.account.credit_limit(self.collateral(), self.ventures)

    def yard_repair_cost(self):
        return ceil((MAX_HULL - self.hull) * (2 + self.vessel.price / 2000))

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
            self.hold.cargo_limit, self.hold.supply_limit = vessel.cargo, vessel.stores
            ashore = max(0, self.crew - vessel.crew_max)
            self.crew -= ashore
            self.inns[port] = self.inns.get(port, 0) + ashore
            for product in SUPPLIES:
                self.hold.supplies[product] = min(self.hold.supplies[product], vessel.stores)
            short = f" She needs {vessel.crew_min} sailors; hire them at the inn." if self.crew < vessel.crew_min else ""
            deal = f"for {cost:,} coins" if cost >= 0 else f"and took {-cost:,} coins in change"
            self.notice = f"Bought a {vessel.name.lower()} {deal}, with your old ship traded in.{short}"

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
            self.hull = MAX_HULL
            self.notice = f"The shipwrights made good the hull for {cost:,} coins."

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
        here = self.markets[port]
        elsewhere = [name for name in self.markets if name != port]
        other = self.random.choice(elsewhere)
        product, gap = best_ware(here, self.markets[other])
        _, sell = self.markets[other][product].prices(product)
        if gap > 0:
            self.notice = (f"A sailor from {other} says {product.name.lower()} sells there for {sell}, "
                           f"{gap} more than it costs here.")
        else:
            self.notice = f"A sailor from {other} grumbles that nothing from {port} pays there this week."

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
        self.notice = f"Borrowed {amount:,} coins at {LOAN_RATE * 100:g}% a day."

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
        """Wages, interest, the markets' drift and fresh faces at the inns."""
        for listings in self.markets.values():
            for listing in listings.values():
                listing.drift()
        for port in self.sea.ports:
            usual = port.sailors
            self.inns[port.name] = max(0, round(self.inns.get(port.name, 0) * 0.6 + usual * 0.4
                                                + self.random.randint(-3, 3)))
        self.account.accrue()
        notices = []
        if self.crew:
            paid = min(self.crew, self.hold.coins // SAILOR_WAGE)
            self.hold.coins -= paid * SAILOR_WAGE
            if paid < self.crew:
                gone = self.crew - paid
                self.crew = paid
                notices.append(f"{gone} unpaid sailor{'s' * (gone > 1)} deserted.")
        seized = self.account.seize(self.credit_limit(), self.ventures)
        if seized:
            notices.append(seized)
        if notices:
            self.notice = " ".join(notices)

    def stop(self):
        self.velocity.update(0, 0)
        self.speed = 0

    def finish(self, notice):
        self.notice = notice
        self.water_read_time = 0.0
        self.stop()

    def read_water(self):
        if self.failed:
            return
        if self.skill_recovery > 0:
            self.fatigue = min(MAX_FATIGUE, self.fatigue + 8)
            self.notice = "Repeatedly reading the water adds fatigue."
        self.water_read_time = READ_WATER_SECONDS
        self.skill_recovery = SKILL_RECOVERY_SECONDS

    def trade(self, product, buying, quantity=1):
        """Trade up to quantity units at the docked port's market; None trades as many as possible."""
        if self.failed or self.docked is None or self.docked.name not in self.markets:
            return
        if self.ashore("market") is None:
            return
        listing = self.markets[self.docked.name][product]
        self.notice = self.hold.trade(product, listing, quantity, buying)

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
            used, leftover = divmod(min(units * interval, elapsed + seconds), interval)
            self.hold.supplies[product] -= int(used)
            self.supply_time[product] = leftover if self.hold.supplies[product] else 0.0
        self.health = max(0.0, self.health - health_loss)

    def update_fatigue(self, seconds, headwind=0.0, recovery=0.0, short_handed=0.0):
        effort = max(0.0, headwind - 0.9) * 7 + short_handed * 6 + (4 if self.leaking else 0)
        rate = effort if effort else -recovery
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
        self.wind_time -= seconds
        if self.wind_time <= 0:
            # Keep the direction changes gradual enough to plan around.
            self.wind = self.wind.normalize().rotate(self.random.uniform(-95, 95))
            self.wind *= self.random.uniform(0.65, 1.65)
            self.wind_time = self.random.uniform(14, 23)
        self.collision_cooldown = max(0, self.collision_cooldown - seconds)
        if self.docked:
            self.fatigue = max(0.0, self.fatigue - 7 * seconds)
            if all(self.hold.supplies.values()):
                self.health = min(MAX_HEALTH, self.health + 2.5 * seconds)
            return
        self.consume_supplies(seconds)
        if self.failed:
            self.finish("You collapsed after running out of supplies.")
            return
        self.handle_sail(seconds)
        self.heading = (self.heading + turn * TURN_RATE * self.vessel.turn * self.steerage() * seconds) % 360
        if self.anchored:
            self.update_fatigue(seconds, recovery=6)
            return

        forward = Vector2(1, 0).rotate(self.heading)
        if self.vessel.sails:
            force, drag = self.sail_force(forward, seconds), 1.55
        else:
            wind_along_heading = self.wind.dot(forward)
            force = self.wind * 0.45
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
        self.speed = previous.distance_to(self.position) / seconds
        if impact > 2.4 and self.collision_cooldown == 0:
            harm = ((impact - 2.4) * 7 + 4) * 100 / self.vessel.strength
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

    def sail_drive(self):
        """Share of full drive the sails give on this heading, with this crew and sail setting."""
        vessel = self.vessel
        return polar(vessel.rig, self.point_of_sail()) * self.spread * crew_factor(vessel, self.crew)

    def sail_force(self, forward, seconds):
        vessel = self.vessel
        drive = vessel.drive * self.sail_drive() * self.wind.length()
        # The keel resists being pushed sideways; what's left of the wind's shove is leeway.
        side = Vector2(-forward.y, forward.x)
        self.velocity -= side * self.velocity.dot(side) * (1 - exp(-KEEL_GRIP * seconds))
        short = max(0.0, 1 - self.crew / vessel.crew_min)
        self.update_fatigue(seconds, short_handed=short, recovery=0 if short else 3)
        return forward * drive + self.wind * WINDAGE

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
FREIGHT = (0.01, 0.05)
RUNNING_COSTS = 0.02
HAZARDS = (  # chance per passage, what happens, and the share of the cargo lost
    (0.03, "lost her cargo on a reef", 1.0),
    (0.03, "was boarded by pirates", 0.7),
    (0.08, "shipped water and spoiled bales", 0.3),
)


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

    def __post_init__(self):
        self.position = self.port.position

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
        self.ships = [
            MerchantShip(port, speed, index * 2.5 + self.random.uniform(0.5, 2.4), Venture(name, owner), vessel,
                         capacity)
            for index, (port, (name, owner, vessel, speed, capacity))
            in enumerate(zip(self.ports, chart.sea.merchants))
        ]

    @property
    def ventures(self):
        return [ship.venture for ship in self.ships]

    def depart(self, ship, markets):
        ship.destination = self.random.choice([port for port in self.ports if port != ship.port])
        ship.waypoints.extend(self.routes[ship.port, ship.destination])
        ship.venture.last = f"Bound for {ship.destination.name}"
        if markets is None:
            return
        # Buy the ware that pays best at the destination, while each bale still shows a margin.
        origin, destination = markets[ship.port.name], markets[ship.destination.name]
        product, gap = best_ware(origin, destination)
        bales = cost = 0
        listing = origin[product]
        while gap > 0 and bales < ship.capacity and listing.stock > 0:
            price, _ = listing.prices(product)
            listing.stock -= 1
            bales += 1
            cost += price
            gap = destination[product].prices(product)[1] - listing.prices(product)[0]
        ship.cargo = (product, bales, cost) if bales else None
        if bales:
            ship.venture.last = f"Bound for {ship.destination.name} with {product.name.lower()}"

    def arrive(self, ship, markets, account):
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
            for _ in range(bales):
                proceeds += listing.prices(product)[1]
                listing.stock += 1
        ship.cargo = None
        freight = venture.capital * (self.random.uniform(*FREIGHT) - RUNNING_COSTS)
        profit = round(proceeds - cost + freight)
        dividend = venture.settle(profit)
        venture.last = (f"{mishap.capitalize()} off {ship.port.name}" if mishap else
                        f"In {ship.port.name}, {'+' if profit >= 0 else '-'}{abs(profit):,} coins")
        held = account.held(venture) if account is not None else 0
        if not held:
            return ""
        if dividend:
            paid = round(dividend * held)
            account.deposit += paid
            return f"The {venture.name} reached {ship.port.name}: {paid:,} coins paid into your account."
        if mishap:
            return f"Bad news from {ship.port.name}: the {venture.name} {mishap}. Her shares fell."
        return f"The {venture.name} reached {ship.port.name} with nothing to show. No dividend."

    def update(self, seconds, markets=None, account=None):
        """Move the ships. Returns notices for the player about ventures they hold shares in."""
        notices = []
        for ship in self.ships:
            if ship.destination is None:
                ship.wait -= seconds
                if ship.wait > 0:
                    continue
                self.depart(ship, markets)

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
                    notice = self.arrive(ship, markets, account)
                    if notice:
                        notices.append(notice)
        return notices
