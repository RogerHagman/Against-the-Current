"""Nations: the realms that hold the ports, their flags, their customs and their treasuries.

The nations are data, in data/nations.toml; which nation holds each port, and its people, is in
data/ports.toml; the rules of their budgets are under [nations] in data/economy.toml.

A Nation is fixed. A Crown is a nation's state on one voyage, and every nation in the world has one
from the start, whether or not the voyage has reached its sea. Each dawn a crown takes in the head tax
on its people and customs on its towns' own trade, pays its ports' upkeep (garrisons, harbours and
officials), and now and then meets an outlay or a windfall. Every so often it reviews its customs:
a treasury running low raises them, a full one lowers them. Raised customs bring in more for a while,
but a heavy burden slows trade and with it what the customs take. Customs from the player and the
merchant ships come on top, as they trade.
"""
from dataclasses import dataclass, field

import pygame

from gamedata import ECONOMY, load
from seas import PORTS

RULES = ECONOMY["nations"]
ALIEN = RULES["alien"]
FLAG_SIZE = (10, 6)


@dataclass(frozen=True)
class Nation:
    key: str
    name: str  # "the Kingdom of England"
    adjective: str  # "English"
    tax: float
    treasury: int
    flag: tuple  # rows of colour letters, top first
    colours: tuple  # (letter, (r, g, b)) pairs

    @property
    def called(self):
        """The realm's name at the start of a sentence."""
        return self.name[0].upper() + self.name[1:]

    def pixels(self):
        """The flag as rows of colours."""
        colours = dict(self.colours)
        return [[colours[letter] for letter in row] for row in self.flag]


def read_nations():
    return {key: Nation(key, nation["name"], nation["adjective"], float(nation["tax"]), int(nation["treasury"]),
                        tuple(nation["flag"]), tuple((letter, tuple(rgb)) for letter, rgb in nation["colours"].items()))
            for key, nation in load("nations").items()}


NATIONS = read_nations()
# Each nation's people: the population of every port it holds, in every sea.
PEOPLE = {key: sum(port.population for ports in PORTS.values() for port in ports if port.nation == key)
          for key in NATIONS}


def trade_left(burden):
    """The share of its ordinary trade a nation keeps under a tax burden: 1 while bearable, slowest when ruinous."""
    squeeze = max(0.0, min(1.0, (burden - RULES["bearable"]) / (RULES["ruinous"] - RULES["bearable"])))
    return 1 - (1 - RULES["slowest"]) * squeeze


def income(key, rate, burden, thriving=1.0, people=None):
    """What a nation takes in a day from its own people: the head tax, and customs on its towns' trade.
    thriving: how its towns are doing against the ordinary (their prosperity), which grows or shrinks
    their trade. people: its people today, when plague or growth has moved them from the ordinary."""
    people = PEOPLE[key] if people is None else people
    return people * (RULES["head_tax"] + RULES["commerce"] * thriving * rate * trade_left(burden))


# Each nation's ports cost it this much a day: their share of what an ordinary day brings in at the
# nation's own customs, so a realm pays its way in good years and runs short in bad ones.
UPKEEP = {key: RULES["spending"] * income(key, nation.tax, nation.tax) for key, nation in NATIONS.items()}


def port_upkeep(port):
    """What one port costs its nation a day: its share of the nation's upkeep, by its people."""
    return UPKEEP[port.nation] * port.population / PEOPLE[port.nation] if PEOPLE[port.nation] else 0.0


@dataclass
class Crown:
    """A nation's state on a voyage."""
    rate: float  # the customs it sets now
    treasury: float
    burden: float  # how hard its customs have weighed on trade lately, as a tax rate
    history: list = field(default_factory=list)  # the treasury at each of the last dawns, oldest first
    news: str = ""  # the last thing its treasury met: an outlay, a windfall, a change of customs
    days: int = 0  # dawns since it last reviewed its customs

    @classmethod
    def of(cls, nation):
        # A realm's customs are old: its trade has long borne them.
        return cls(nation.tax, float(nation.treasury), nation.tax)

    def rate_for(self, own):
        """What a ship pays: the tax under its own flag, more as a foreigner."""
        return self.rate if own else self.rate * ALIEN

    def collect(self, coins):
        self.treasury += coins

    @property
    def squeeze(self):
        """How far the burden slows trade: 0 while bearable, 1 when ruinous."""
        return max(0.0, min(1.0, (self.burden - RULES["bearable"]) / (RULES["ruinous"] - RULES["bearable"])))

    @property
    def drift(self):
        """The share of their usual drift back to stock its markets keep."""
        return trade_left(self.burden)

    def reserve(self, key):
        """The treasury, in days of the nation's upkeep."""
        return self.treasury / UPKEEP[key] if UPKEEP[key] else 0.0

    def trend(self):
        """How the treasury has gone over the days remembered: its change, in coins."""
        return self.treasury - self.history[0] if self.history else 0.0

    def new_day(self, key, random, thriving=1.0, people=None):
        """A day of the realm's budget. Returns its news when something happened, else ''."""
        self.burden += (self.rate - self.burden) / RULES["memory"]
        upkeep = UPKEEP[key]
        self.treasury += income(key, self.rate, self.burden, thriving, people) - upkeep
        news = ""
        roll = random.random()
        if roll < RULES["outlay_chance"]:
            what, low, high = OUTLAYS[random.randrange(len(OUTLAYS))]
            cost = round(upkeep * random.uniform(low, high))
            self.treasury -= cost
            news = f"{what[0].upper()}{what[1:]}, at a cost of {cost:,}."
        elif roll < RULES["outlay_chance"] + RULES["windfall_chance"]:
            what, low, high = WINDFALLS[random.randrange(len(WINDFALLS))]
            gain = round(upkeep * random.uniform(low, high))
            self.treasury += gain
            news = f"{what[0].upper()}{what[1:]}, bringing in {gain:,}."
        self.days += 1
        if self.days >= RULES["review"]:
            self.days = 0
            news = self.review(key) or news
        self.history = (self.history + [round(self.treasury)])[-RULES["remember"]:]
        if news:
            self.news = news
        return news

    def review(self, key):
        """Set the customs by the treasury: up a step when it runs low and isn't recovering, down a step when
        it overflows and isn't already shrinking. Minding the trend keeps a crown from cutting into a fall."""
        reserve = self.reserve(key)
        step = RULES["step"]
        trend = self.trend()
        if reserve < RULES["low"] and trend <= 0 and self.rate < RULES["highest"]:
            self.rate = min(RULES["highest"], round(self.rate + step, 4))
            return f"Raised its customs to {self.rate:.0%}: the treasury runs low."
        if reserve > RULES["high"] and trend >= 0 and self.rate > RULES["lowest"]:
            self.rate = max(RULES["lowest"], round(self.rate - step, 4))
            return f"Lowered its customs to {self.rate:.0%}: the treasury is full."
        return ""


OUTLAYS = tuple((event["what"], *event["days"]) for event in RULES["outlays"])
WINDFALLS = tuple((event["what"], *event["days"]) for event in RULES["windfalls"])


def standing(crown, key):
    """A word for how a realm's purse stands, by its treasury in days of upkeep."""
    reserve = crown.reserve(key)
    if crown.treasury < 0:
        return "in debt"
    if reserve < RULES["low"]:
        return "straitened"
    if reserve > RULES["high"]:
        return "flush"
    return "sound"


def pennant(nation):
    """The pennant's three shades, dark to light, in the flag's strongest colour: the commonest one that
    isn't white, so England and the Order fly red and black streamers rather than bare linen."""
    counts = {}
    for row in nation.pixels():
        for colour in row:
            counts[colour] = counts.get(colour, 0) + 1
    coloured = [colour for colour in counts if min(colour) < 200] or list(counts)
    r, g, b = max(coloured, key=lambda colour: counts[colour])
    return ((r * 6 // 10, g * 6 // 10, b * 6 // 10), (r, g, b),
            (min(255, r * 5 // 4 + 16), min(255, g * 5 // 4 + 16), min(255, b * 5 // 4 + 16)))


def flag_image(nation, scale):
    """The flag as a surface, scale screen pixels to a flag pixel."""
    width, height = FLAG_SIZE
    image = pygame.Surface((width * scale, height * scale))
    for y, row in enumerate(nation.pixels()):
        for x, colour in enumerate(row):
            image.fill(colour, (x * scale, y * scale, scale, scale))
    return image
