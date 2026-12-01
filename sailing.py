from collections import deque
from dataclasses import dataclass, field
from itertools import combinations
from math import atan2, ceil, degrees, exp, floor
from pathlib import Path
from random import Random

from pygame import Vector2

from market import FOOD, WATER, Hold, Product, new_markets


PORT_NAMES = {"1": "Jeddah", "2": "Suakin", "3": "Massawa"}
# Chart tiles. Sailing only cares about land and water; terrain.py paints each kind.
WATER_TILES = frozenset("~%")  # open sea, reef shallows
LAND_TILES = frozenset('.:,"^ATS*')  # sand, salt flat, scrub, fertile, hills, mountains, forest, steppe, snow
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
# Center, direction, length, width, and peak speed of each local flow.
CURRENT_REGIONS = (
    (Vector2(36, 11.5), Vector2(-1.04, -1).normalize(), 12.5, 6.8, 0.52),
    (Vector2(48, 26), Vector2(1, -0.24).normalize(), 11, 5, 0.43),
    (Vector2(63, 42.5), Vector2(1.13, 1).normalize(), 13, 5.5, 0.51),
)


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


def load_chart(path=None):
    if path is None:
        path = Path(__file__).with_name("map.txt")
    rows = tuple(Path(path).read_text(encoding="utf-8").splitlines())
    if not rows or not rows[0] or any(len(row) != len(rows[0]) for row in rows):
        raise ValueError("The chart must be a non-empty rectangle.")

    markers = {}
    for y, row in enumerate(rows):
        for x, tile in enumerate(row):
            if tile in LAND_TILES or tile in WATER_TILES:
                continue
            if tile not in ("@", *PORT_NAMES) or tile in markers:
                raise ValueError(f"Invalid or repeated chart marker {tile!r} at ({x}, {y}).")
            markers[tile] = (x + 0.5, y + 0.5)

    if markers.keys() != {"@", *PORT_NAMES}:
        raise ValueError("The chart needs a launch point (@) and all three ports (1, 2, 3).")
    ports = tuple(Port(name, *markers[marker]) for marker, name in PORT_NAMES.items())
    chart = Chart(rows, ports, markers["@"])
    if not all(chart.is_navigable(Vector2(point)) for point in markers.values()):
        raise ValueError("The launch and docks must have enough water around them for the raft.")
    return chart


def current_at(position):
    current = Vector2()
    for center, direction, length, width, strength in CURRENT_REGIONS:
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
    notice: str = "Raise anchor with Space. Jeddah is to the east."
    speed: float = 0.0
    collision_cooldown: float = 0.0
    hold: Hold = field(default_factory=Hold)
    markets: dict = field(default_factory=new_markets)
    begun: bool = False
    supply_time: dict[Product, float] = field(default_factory=lambda: dict.fromkeys(SUPPLY_RULES, 0.0))
    water_read_time: float = 0.0
    skill_recovery: float = 0.0
    # Voyage clock in game hours; a real second is one hour. The voyage starts at dawn.
    hours: float = 6.0

    def __post_init__(self):
        self.position = Vector2(self.chart.spawn)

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
            self.notice = f"Docked at {port.name}. All three ports visited."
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
        if self.hull == MAX_HULL:
            self.notice = "The raft is already sound."
        elif self.lumber:
            self.lumber -= 1
            self.hull = MAX_HULL
            self.notice = "Hull repaired. Used one lumber."
        else:
            self.notice = "No lumber left for repairs."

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
        listing = self.markets[self.docked.name][product]
        self.notice = self.hold.trade(product, listing, quantity, buying)

    def consume_supplies(self, seconds):
        if not self.begun:
            return
        health_loss = 0.0
        for product, (interval, health_rate) in SUPPLY_RULES.items():
            units = self.hold.supplies[product]
            elapsed = self.supply_time[product]
            usable_time = units * interval - elapsed
            health_loss += max(0.0, seconds - usable_time) * health_rate
            used, leftover = divmod(min(units * interval, elapsed + seconds), interval)
            self.hold.supplies[product] -= int(used)
            self.supply_time[product] = leftover if self.hold.supplies[product] else 0.0
        self.health = max(0.0, self.health - health_loss)

    def update_fatigue(self, seconds, headwind=0.0, recovery=0.0):
        effort = max(0.0, headwind - 0.9) * 7 + (4 if self.leaking else 0)
        rate = effort if effort else -recovery
        self.fatigue = max(0.0, min(MAX_FATIGUE, self.fatigue + rate * seconds))

    def update(self, seconds, turn, paddling, braking):
        if self.failed:
            return
        self.hours += seconds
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
        self.heading = (self.heading + turn * TURN_RATE * seconds) % 360
        if self.anchored:
            self.update_fatigue(seconds, recovery=6)
            return

        forward = Vector2(1, 0).rotate(self.heading)
        wind_along_heading = self.wind.dot(forward)
        force = self.wind * 0.45
        paddling = paddling and not braking
        self.update_fatigue(seconds, -wind_along_heading if paddling else 0, recovery=0 if paddling else 3)
        if paddling:
            effort = 1 - 0.25 * self.fatigue / MAX_FATIGUE
            force += forward * (PADDLE_ACCELERATION * effort + wind_along_heading * 1.1)
        drag = 5.2 if braking else 1.55
        self.velocity = (self.velocity + force * seconds) * exp(-drag * seconds)
        motion = self.velocity + current_at(self.position)
        previous = self.position.copy()
        impact = self.move(motion * seconds, motion)
        self.speed = previous.distance_to(self.position) / seconds
        if impact > 2.4 and self.collision_cooldown == 0:
            self.hull = max(0, self.hull - round((impact - 2.4) * 7 + 4))
            self.collision_cooldown = 1.0
            if self.failed:
                self.finish("The raft broke apart on the coast.")
            else:
                self.notice = "Hull leaking. Press R to repair." if self.leaking else "Shore strike. Hull damaged."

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


@dataclass
class MerchantShip:
    port: Port
    speed: float
    wait: float
    position: Vector2 = field(init=False)
    heading: float = 0.0
    destination: Port | None = None
    waypoints: deque = field(default_factory=deque)

    def __post_init__(self):
        self.position = self.port.position


class PortTraffic:
    def __init__(self, chart, random=None):
        self.random = random if random is not None else Random()
        self.ports = chart.ports
        self.routes = {}
        for origin, destination in combinations(self.ports, 2):
            route = port_route(chart, origin, destination)
            self.routes[origin, destination] = route[1:]
            self.routes[destination, origin] = route[-2::-1]
        self.ships = [
            MerchantShip(port, self.random.uniform(2.2, 3.2), index * 2.5 + self.random.uniform(0.5, 2.4))
            for index, port in enumerate(self.ports)
        ]

    def update(self, seconds):
        for ship in self.ships:
            if ship.destination is None:
                ship.wait -= seconds
                if ship.wait > 0:
                    continue
                ship.destination = self.random.choice([port for port in self.ports if port != ship.port])
                ship.waypoints.extend(self.routes[ship.port, ship.destination])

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
