"""Jobs: the commissions a port's guildhall posts (the wakala in the Red Sea), and your name with each realm.

Four kinds of job are posted, each with somewhere it ends, the days it allows from the day you take it, and a
fee:
- freight: a merchant loads bales of a ware his port sells into your hold, to be landed at another port.
  They take room but aren't yours to sell (market.Hold.freight).
- supply: a guild wants bales of a ware its town doesn't make brought to it; you buy them where you can, and
  once you hold them they are kept back from sale (market.Hold.reserved).
- envoy: an envoy of the realm, carried to another port. He eats like one of the crew.
- rescue: a ship wrecked at sea, whose people you take off within reach of the wreck (it is marked on the
  chart) and land back at the port that posted the job.

Each port draws its jobs afresh every few days (offers()), the same for everyone in that period, as the inns
draw their officers. The voyage shows you some of them, more as your name with the port's realm grows, and
one more from a level in trade; it sets their fees by your trade and your name (sailing.Voyage.job_offers).
Taking a job pays its advance. Done in time, it pays the rest of the fee; late, a share of the fee goes for
each day; past a few days late, or lost with the ship, it is broken, and you owe the advance back and a
forfeit (for freight, the goods' value besides; whatever is left of the goods is yours).

The rules are under [contracts] in data/economy.toml.
"""
from dataclasses import dataclass, field
from functools import cache
from math import ceil
from random import Random

from gamedata import ECONOMY
from market import GOODS, RARITY, WARES, WHERE_SOLD, base_price, rarity
from nations import NATIONS
from officers import name_for
from seas import NATION_OF, SEAS

RULES = ECONOMY["contracts"]
KINDS = tuple(RULES["kinds"])
NAMES = {"freight": "Freight", "supply": "Guild order", "envoy": "Envoy", "rescue": "Rescue"}
ICONS = {"envoy": "ledger", "rescue": "health"}  # the drawn icon each wareless job falls back on without its painting
# (assets/jobs/<kind>.png); freight and supply show their ware's icon
SEA = {sea.key: sea for sea in SEAS}


@dataclass
class Job:
    kind: str  # a key of KINDS
    issuer: str  # who posts it, mid-sentence: "a merchant of Lübeck", "the drapers' guild"
    origin: str  # the port that posted it
    destination: str  # where it is done: freight's and the envoy's port, the guild's own, the rescue's home
    sea: str  # the key of the sea both lie in
    days: int  # days it allows, from the day you take it
    fee: int  # what it pays when done in time, the advance among it
    advance: int  # paid when you take it
    forfeit: int  # owed besides the advance back if it is broken
    good: str | None = None  # freight and supply: the ware's key
    bales: int = 0
    who: str = ""  # the envoy, or the wrecked ship
    heads: int = 0  # rescue: the people to take off
    spot: tuple | None = None  # rescue: the wreck, in tiles on the sea's chart
    value: int = 0  # freight: what the goods are worth, owed too if the job is broken
    tiles: float = 0.0  # the distance it covers, which sets the least it pays
    goods: int = 0  # supply: the wares' standard price at the guild's port, paid in the fee as it stands
    due: int = -1  # once taken: the last day it may be done in time
    aboard: bool = False  # rescue: whether her people are aboard yet
    worked: float = 0.0  # rescue: the hours the boats have worked at the wreck so far
    stage: str = ""  # rescue: what you were last told at the wreck ("anchor", "boats", "rough"), so it is said once
    tag: str = ""  # "port:period:index", so a job you take isn't posted to you again

    @property
    def product(self):
        return GOODS.get(self.good) if self.good else None

    @property
    def realm(self):
        """The realm whose name you make or lose with this job: the posting port's."""
        return NATION_OF.get(self.origin, "")

    @property
    def name(self):
        return NAMES[self.kind]

    @property
    def icon(self):
        product = self.product
        return product.icon if product else self.kind

    def late(self, day):
        """Days past its due day, from 0."""
        return max(0, day - self.due) if self.due >= 0 else 0

    def days_left(self, day):
        """Days left to do it in time, counting today: 1 on its due day, 0 or less once late."""
        return self.due - day + 1

    def pay(self, day):
        """What it pays if done today, the advance already paid set aside: the fee, less late_cut of it for
        each day late, never below the advance."""
        earned = round(self.fee * max(0.0, 1 - RULES["late_cut"] * self.late(day)))
        return max(0, earned - self.advance)

    def broken_by(self, day):
        """Whether it is past saving: too many days late, or a rescue whose people are gone from the wreck."""
        if self.kind == "rescue" and not self.aboard:
            return self.late(day) > 0
        return self.late(day) > RULES["give_up"]

    def what(self):
        """What the job is, in a few words: "12 bales of wool for Brugge"."""
        if self.kind == "freight":
            return f"{self.bales} bale{'s' * (self.bales != 1)} of {self.product.called} for {self.destination}"
        if self.kind == "supply":
            return f"{self.bales} bale{'s' * (self.bales != 1)} of {self.product.called} to {self.destination}"
        if self.kind == "envoy":
            return f"{self.who} to {self.destination}"
        if self.aboard:
            return f"{self.heads} saved from {self.who}, to {self.destination}"
        return f"{self.heads} on {self.who}, wrecked"

    def brief(self, taken=False):
        """The job in fewest words, for the guildhall's row: "12 wool for Brugge", or once taken, "12 wool
        aboard, for Brugge"."""
        if self.kind == "freight":
            return f"{self.bales} {self.product.called}{' aboard,' if taken else ''} for {self.destination}"
        if self.kind == "supply":
            return f"{self.bales} {self.product.called} to {self.destination}"
        if self.kind == "envoy":
            return f"{self.who.split()[0]} to {self.destination}"
        if self.aboard:
            return f"{self.heads} saved, to {self.destination}"
        return f"{self.heads} off {self.who.split(' out of ')[0]}"

    def terms(self, taken=False):
        """The job told in full, for the line under the guildhall's table; taken, as it stands in hand."""
        product = self.product
        if self.kind == "freight" and taken:
            said = (f"In your hold: {self.bales} bales of {product.called} loaded by {self.issuer}, for "
                    f"{self.destination}, worth {self.value:,}. Put in there to land them.")
        elif self.kind == "freight":
            said = (f"{upper_first(self.issuer)} will load {self.bales} bales of {product.called} for {self.destination}, "
                    f"worth {self.value:,}.")
        elif self.kind == "supply":
            said = f"{upper_first(self.issuer)} want{'s' * (not self.issuer.endswith('merchants'))} {self.bales} bales of {product.called} brought here."
        elif self.kind == "envoy":
            said = f"{upper_first(self.issuer)} would send {self.who} to {self.destination}."
        else:
            said = (f"{upper_first(self.issuer)} asks you to take {self.heads} people off {self.who}, wrecked at sea "
                    f"(marked on the chart), and land them here.")
        return said

    # --- saving
    def saved(self):
        data = {name: getattr(self, name) for name in self.__dataclass_fields__}
        data["spot"] = list(self.spot) if self.spot is not None else None
        return data

    @classmethod
    def restored(cls, data):
        known = {name: value for name, value in data.items() if name in cls.__dataclass_fields__}
        if known.get("spot") is not None:
            known["spot"] = tuple(known["spot"])
        return cls(**known)


# ---------------------------------------------------------------- distances on a sea's chart

@cache
def route(sea_key, origin, destination):
    """The sea route between two ports of a sea, as points in tiles (sailing.port_route)."""
    from sailing import ROUTES, chart_for, port_route
    if (sea_key, origin, destination) in ROUTES:  # the merchants already sail it
        return ROUTES[sea_key, origin, destination]
    chart = chart_for(SEA[sea_key])
    ports = {port.name: port for port in chart.ports}
    return port_route(chart, ports[origin], ports[destination])


def length(points):
    return sum(start.distance_to(end) for start, end in zip(points, points[1:]))


@cache
def distance(sea_key, origin, destination):
    """Tiles along the sea route from one port to another."""
    return length(route(sea_key, origin, destination))


def along(points, share):
    """The point a share of the way along a route."""
    goal, gone = length(points) * share, 0.0
    for start, end in zip(points, points[1:]):
        step = start.distance_to(end)
        if gone + step >= goal and step:
            return start.lerp(end, (goal - gone) / step)
        gone += step
    return points[-1]


# ---------------------------------------------------------------- drawing a port's jobs

def allowed(random, tiles):
    """The days a job over `tiles` allows, and whether it is tight (and pays tight_pay for it)."""
    tight = random.random() < RULES["tight"]
    low, high = RULES["tight_slack" if tight else "slack"]
    return max(1, ceil(tiles / RULES["pace"] / 24 + random.uniform(low, high))), tight


def standard(product, port):
    """A ware's standard price in a port: its base price there times its rarity there."""
    return base_price(product, port) * RARITY[rarity(product, port, port in WHERE_SOLD[product.key])]


def freight(random, sea, port, others, hold):
    sold = [product for product in WARES if port in WHERE_SOLD[product.key]]
    if not sold or not others:
        return None
    product, destination = random.choice(sold), random.choice(others)
    tiles = distance(sea.key, port, destination)
    bales = max(2, round(hold * random.uniform(*RULES["freight_hold"])))
    days, tight = allowed(random, tiles)
    value = round(bales * standard(product, port))
    fee = value * (RULES["freight_base"] + RULES["freight_per_tile"] * tiles) * (RULES["tight_pay"] if tight else 1)
    return Job("freight", f"a merchant of {port}", port, destination, sea.key, days, round(fee), 0, 0,
               product.key, bales, value=value, tiles=tiles)


def supply(random, sea, port, others, hold, faith):
    """A guild's order for a ware its town doesn't make, which some other port of the sea sells."""
    wanted = [product for product in WARES if rarity(product, port, port in WHERE_SOLD[product.key]) != "plentiful"
              and product.worth_in(faith) and any(other in WHERE_SOLD[product.key] for other in others)]
    if not wanted:
        return None
    product = random.choice(wanted)
    sources = [other for other in others if other in WHERE_SOLD[product.key]]
    tiles = min(distance(sea.key, source, port) for source in sources)
    bales = max(2, round(hold * random.uniform(*RULES["supply_hold"])))
    days, tight = allowed(random, tiles * 2)  # there to buy, and back
    goods = round(standard(product, port) * bales)
    margin = goods * (RULES["supply_premium"] + RULES["supply_per_tile"] * tiles) * (RULES["tight_pay"] if tight else 1)
    guild = RULES["guilds"]["islam" if faith == "islam" else product.category]
    return Job("supply", guild, port, port, sea.key, days, round(goods + margin), 0, 0, product.key, bales,
               tiles=tiles * 2, goods=goods)


def envoy(random, sea, port, others, realm):
    if not others:
        return None
    destination = random.choice(others)
    tiles = distance(sea.key, port, destination)
    days, tight = allowed(random, tiles)
    nation = NATIONS.get(realm)
    fee = (RULES["envoy_base"] + RULES["envoy_per_tile"] * tiles) * (RULES["tight_pay"] if tight else 1)
    who = f"{name_for(random, realm)}"
    issuer = f"the {nation.adjective} crown" if nation else "the crown"
    return Job("envoy", issuer, port, destination, sea.key, days, round(fee), 0, 0, who=who, tiles=tiles)


def rescue(random, sea, port, others):
    """A ship wrecked somewhere along the route to another port, her people clinging to what's left."""
    if not others:
        return None
    toward = random.choice(others)
    points = route(sea.key, port, toward)
    spot = along(points, random.uniform(0.25, 0.65))
    tiles = length(route(sea.key, port, toward)) * 0.45 * 2  # about there, and back
    days, tight = allowed(random, tiles)
    heads = random.randint(*RULES["rescue_heads"])
    vessels = [vessel.name.lower() for vessel in sea.fleet if vessel.sails] or ["ship"]
    who = f"a {random.choice(vessels)} out of {toward}"
    fee = heads * (RULES["rescue_head"] + RULES["rescue_per_tile"] * tiles) * (RULES["tight_pay"] if tight else 1)
    return Job("rescue", f"the harbour master of {port}", port, port, sea.key, days, round(fee), 0, 0,
               who=who, heads=heads, spot=(round(spot.x, 2), round(spot.y, 2)), tiles=tiles)


def offers(seed, sea, port, period, hold):
    """The jobs a port's guildhall posts in one period of RULES["period"] days, before your name and trade
    set their fees: the same seed, port and period always give the same jobs. hold: your hold's size, which
    sets how many bales a merchant or guild asks you to carry."""
    random = Random(f"{seed}:{port}:{period}:jobs")
    info = sea.port(port)
    others = [place.name for place in sea.ports if place.name != port]
    weights = [RULES["kinds"][kind] for kind in KINDS]
    jobs = []
    for index in range(RULES["drawn"]):
        kind = random.choices(KINDS, weights)[0]
        if kind == "freight":
            job = freight(random, sea, port, others, hold)
        elif kind == "supply":
            job = supply(random, sea, port, others, hold, info.faith)
        elif kind == "envoy":
            job = envoy(random, sea, port, others, info.nation)
        else:
            job = rescue(random, sea, port, others)
        if job is not None:
            job.tiles = round(job.tiles, 1)
            job.tag = f"{port}:{period}:{index}"
            jobs.append(job)
    return jobs


def priced(job, factor):
    """A drawn job with its fee raised to the least a job of its distance pays, then moved by factor (your
    trade, your name, and whether you are new to the work), its advance and forfeit set."""
    least = RULES["least_fee"] + RULES["least_per_tile"] * job.tiles
    job.fee = job.goods + max(1, round(max(job.fee - job.goods, least) * factor))  # a guild's wares at their price
    job.advance = round(job.fee * RULES["advance"])
    job.forfeit = round((job.fee - job.goods) * RULES["forfeit"]) + job.value
    return job


def receiver(job):
    """Who takes the job off your hands at its end, as a card names them."""
    if job.kind == "freight":
        return f"The factor of {job.issuer}"
    if job.kind == "supply":
        return upper_first(job.issuer)
    if job.kind == "envoy":
        return job.who
    return f"One of the survivors of {job.who}"


def thanks(job, late, pay):
    """What the one receiving says as a job is done: on time or late, and what it pays."""
    days = f"{late} day{'s' * (late != 1)}"
    if job.kind == "freight":
        goods = f"{job.bales} bale{'s' * (job.bales != 1)} of {job.product.called}"
        if late:
            return (f"{days} late! The buyer nearly gave up on them. Well, here are the {goods}. You'll have your "
                    f"fee, less for the wait: {pay:,} coins.")
        return (f"The {goods}, every one of them sound, and in good time. My master will be glad of you. "
                f"Here is the rest of your fee: {pay:,} coins.")
    if job.kind == "supply":
        if late:
            return (f"You kept us waiting {days}, captain, and the looms stood idle. The guild docks you for it, "
                    f"but the guild pays: {pay:,} coins.")
        return (f"Just what the guild asked for, and when it asked. The guild keeps its word: {pay:,} coins, "
                f"and our thanks.")
    if job.kind == "envoy":
        if late:
            return (f"{days} late. I shall have some explaining to do. Take your fee, what is left of it: "
                    f"{pay:,} coins.")
        return f"Safe ashore, and on the day. I'll speak well of you where it counts. Your fee: {pay:,} coins."
    if late:
        return (f"It was a long way home, but home we are. The town pays you {pay:,} coins for bringing us, "
                f"and we'll not forget it.")
    return (f"We thought we would die out there. God keep you, captain. The town pays you {pay:,} coins for "
            f"bringing us home.")


def upper_first(words):
    """Words begun with a capital, the rest left as they are ("the Mamluk crown" to "The Mamluk crown")."""
    return words[:1].upper() + words[1:]


def needs_ship(job):
    """Whether a job wants a ship with a deck, not a raft: people to carry."""
    return job.kind in ("envoy", "rescue")


def standing_word(points):
    """A word for your name with a realm."""
    return next(word for upper, word in RULES["names"] if points <= upper)
