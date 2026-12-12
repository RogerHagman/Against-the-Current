"""Goods, markets and the hold. The goods and where they are sold are data, in data/goods.toml; how
prices move is in data/economy.toml.

A unit's price in a port compounds its base price there, its rarity there (a multiplier), its price
level (a share of the ordinary, moved by its trade: trades.py), what the port's faith makes of it,
and how scarce or glutted the shelf is; then the merchant's markup or cut, and customs (nations.py).
"""
import os
from dataclasses import dataclass, field, replace
from functools import cache
from math import ceil, copysign, floor

from pygame import Vector2

from gamedata import ECONOMY, load
from vessels import RAFT

MARKET = ECONOMY["market"]
# The raft's limits; bigger ships carry more (see data/ships.toml).
CARGO_LIMIT = RAFT.cargo
SUPPLY_LIMIT = RAFT.stores
# Market depth: how many units a port's buyers and sellers turn over per lot. Deeper markets move less per unit.
DEPTH = MARKET["depth"]
# Share of the gap to its usual level a market closes each day, as caravans and other ships come and go.
DRIFT = MARKET["drift"]
WANTED, GLUTTED = MARKET["wanted_below"], MARKET["glutted_above"]
# Rarity levels, commonest first, and the multiplier each puts on a good's base price (economy.toml).
RARITY_RULES = ECONOMY["rarity"]
RARITY = {name: float(multiplier) for name, multiplier in RARITY_RULES["levels"]}


def rare_listing(product, faith, port):
    """How a market that doesn't deal in a ware takes one off your hands: a thin demand, soon met, valued by
    the ware's rarity in the port, what its people make of it abroad, and what the port's faith allows."""
    return Listing(MARKET["rare_stock"] * DEPTH, MARKET["rare_demand"] * DEPTH,
                   worth=product.abroad * product.worth_in(faith), base=base_price(product, port),
                   rarity=rarity(product, port, listed=False))


@dataclass(frozen=True)
class Product:
    key: str
    name: str
    base_price: int
    kind: str = "ware"  # "provision" or "ware"
    category: str = ""  # its trade: "foodstuffs", "textiles", "raw materials", "luxuries"
    called: str = ""  # its name mid-sentence
    icon: str = ""
    requires: tuple = ()  # the town industries that make it
    lasts: float = 0.0  # provisions: game hours a unit lasts one person
    without: float = 0.0  # provisions: health lost per game hour with none
    abroad: float = 1.0  # what a port that doesn't list it makes of it, as a share of its price there
    by_faith: tuple = ()  # (faith, share of the price its ports pay) pairs
    tier: str = ""  # "precious" for the rarest luxuries, "unique" for a good only one port makes; else ""

    def worth_in(self, faith):
        """What ports of this faith pay for it, as a share of the price: 0 when they won't buy it at all."""
        return dict(self.by_faith).get(faith, 1.0)

    @property
    def provision(self):
        return self.kind == "provision"


SPECIAL_CONDITIONS = ("sold", "prosperity", "industry", "season", "level")
MOST_WARES = 10  # wares a market can list, its special good among them; food and water come besides


def read_goods():
    """The goods, where each is sold, each port's special good (good key, the conditions that open it), and
    what ports say of a good's price and rarity there."""
    goods, markets, specials, terms = {}, {}, {}, {}
    for key, good in load("goods").items():
        goods[key] = Product(key, good["name"], good["price"], good["kind"], good.get("category", ""),
                             good.get("called", good["name"].lower()),
                             good.get("icon", key), tuple(good.get("requires", ())), float(good.get("lasts", 0)),
                             float(good.get("without", 0)), float(good.get("abroad", 1.0)),
                             tuple(good.get("by_faith", {}).items()), good.get("tier", ""))
        if goods[key].tier not in ("", "precious", "unique"):
            raise ValueError(f"data/goods.toml: {key}: unknown tier {goods[key].tier}")
        markets[key] = {}
        for port, place in good.get("markets", {}).items():
            markets[key][port] = (place["stock"], place["demand"])
            said = {term: place[term] for term in ("price", "rarity") if term in place}
            if said.get("rarity", "common") not in RARITY:
                raise ValueError(f"data/goods.toml: {key} at {port}: unknown rarity {said['rarity']}")
            if said:
                terms[key, port] = said
            if "special" in place:
                if port in specials:
                    raise ValueError(f"data/goods.toml: {port} has two special goods, {specials[port][0]} and {key}")
                unknown = set(place["special"]) - set(SPECIAL_CONDITIONS)
                if unknown:
                    raise ValueError(f"data/goods.toml: {key} at {port}: unknown condition {', '.join(unknown)}")
                specials[port] = (key, dict(place["special"]))
    # The 4x test's extra ports (ports.toml, red_sea_4x) trade as a like port does, until they have rows here.
    if os.environ.get("AGAINST_THE_CURRENT_TEST_4X"):
        for port in load("ports").get("red_sea_4x", ()):
            like = port.get("market_like")
            for key in markets:
                if like in markets[key] and port["name"] not in markets[key]:
                    markets[key][port["name"]] = markets[key][like]
    return goods, markets, specials, terms


GOODS, WHERE_SOLD, SPECIAL_KEYS, TERMS = read_goods()
# The goods the code names; data/goods.toml may add more.
FOOD, WATER, SALT, CLOTH, SPICES = (GOODS[key] for key in ("food", "water", "salt", "cloth", "spices"))
SUPPLIES = tuple(good for good in GOODS.values() if good.provision)
WARES = tuple(good for good in GOODS.values() if not good.provision)
PRODUCTS = (*SUPPLIES, *WARES)
# Each port's special good and the conditions that bring it to market: see data/goods.toml.
SPECIALS = {port: (GOODS[key], conditions) for port, (key, conditions) in SPECIAL_KEYS.items()}


def base_price(product, port):
    """A good's base price in a port: the port's own, if goods.toml gives one, else the good's."""
    return TERMS.get((product.key, port), {}).get("price", product.base_price)


@cache
def sea_ports(port):
    """The names of the ports in a port's sea, itself among them."""
    from seas import PORTS
    return next((tuple(place.name for place in places) for places in PORTS.values()
                 if any(place.name == port for place in places)), (port,))


@cache
def rarity(product, port, listed=True):
    """How rare a good is in a port (a key of RARITY): goods.toml's word for it, or worked out from where it
    is sold. Where the port makes it, plentiful; where few ports of its sea list it, scarce; else common. A
    port that doesn't list it buys it as rare, or exotic when no port of its sea lists it either (precious, for
    the rarest luxuries); a unique good, made in one port of the world, is unique everywhere else."""
    said = TERMS.get((product.key, port), {}).get("rarity")
    if said:
        return said
    where = WHERE_SOLD[product.key]
    sea = sea_ports(port)
    listing = sum(name in where for name in sea)
    if not listed or port not in where:
        if product.tier == "unique":  # only one port in the world makes it
            return "unique"
        if listing:
            return "rare"
        return "precious" if product.tier == "precious" else "exotic"
    stock, demand = where[port]
    special = SPECIAL_KEYS.get(port, (None,))[0] == product.key
    if special or stock >= demand * RARITY_RULES["plentiful_at"]:
        return "plentiful"
    if listing < len(sea) * RARITY_RULES["scarce_below"]:
        return "scarce"
    return "common"


@dataclass
class Listing:
    stock: int
    demand: int
    usual: int | None = None  # the stock the market drifts back toward
    worth: float = 1.0  # what this market makes of the good, as a share of its price: 0 won't touch it
    base: float = 0.0  # the good's base price in this port; 0 takes the good's own
    rarity: str = "common"  # how rare it is here: a key of RARITY, which multiplies the base price
    level: float = 1.0  # its price level here, a share of the ordinary (trades.py)

    def __post_init__(self):
        if self.usual is None:
            self.usual = self.stock

    def drift(self, fraction=DRIFT):
        gap = self.usual - self.stock
        if gap:
            self.stock += int(copysign(ceil(abs(gap) * fraction), gap))

    def prices(self, product, stock=None):
        """What you pay for the next unit and are paid for one, at this stock (by default, today's)."""
        stock = self.stock if stock is None else stock
        buy_price = self.price_for_stock(product, stock)
        sell_price = self.price_for_stock(product, stock + 1)
        return ceil(buy_price * MARKET["buy_markup"]), floor(sell_price * MARKET["sell_markdown"])

    def rate(self, product):
        """The market rate: what a unit is worth at today's stock, before the merchant's markup or cut."""
        return round(self.price_for_stock(product, self.stock))

    def standard(self, product):
        """The good's standard price here: its base price times its rarity. Price levels are shares of it."""
        return (self.base or product.base_price) * RARITY[self.rarity]

    def price_for_stock(self, product, stock):
        scarcity = (self.demand - stock) / self.demand
        swing = max(MARKET["cheapest"], min(MARKET["dearest"], 1 + scarcity * MARKET["swing"]))
        return self.standard(product) * self.level * self.worth * swing


SMALL_MARKET = 0.5  # a harbour trading in its neighbour's wares holds this share of the neighbour's stock


def new_markets(sea=None):
    """Every port's market: a listing for each good it sells, pairing a starting stock with what local buyers
    comfortably absorb."""
    if sea is None:
        from seas import RED_SEA as sea
    traded = {port.name for port in sea.ports if any(port.name in WHERE_SOLD[product.key] for product in PRODUCTS)}
    markets = {}
    for port in sea.ports:
        # A small port with no wares of its own in goods.toml (the 4x charts' extra harbours, such as Lynn)
        # trades in what its nearest market does, at a smaller market's depth.
        source, depth = port.name, DEPTH
        if port.name not in traded and traded:
            from sailing import chart_for  # here, not at the top: sailing imports this module
            pier = {each.name: Vector2(each.position) for each in chart_for(sea).ports}
            here = pier.get(port.name, Vector2())
            source = min(sorted(traded), key=lambda name: here.distance_squared_to(pier.get(name, Vector2(1e9, 1e9))))
            depth = DEPTH * SMALL_MARKET
        markets[port.name] = {product: Listing(WHERE_SOLD[product.key][source][0] * depth,
                                               WHERE_SOLD[product.key][source][1] * depth,
                                               worth=product.worth_in(port.faith), base=base_price(product, source),
                                               rarity=rarity(product, source))
                              for product in PRODUCTS if source in WHERE_SOLD[product.key]}
    return markets


def with_customs(prices, tax):
    """What you pay for a unit and are paid for one, with a nation's customs on each: (buy, sell)."""
    buy, sell = prices
    return ceil(buy * (1 + tax)), floor(sell * (1 - tax))


def best_ware(origin, destination, taxes=(0.0, 0.0)):
    """The ware traded in both markets with the widest gap between buying here and selling there, and that
    gap per bale; (None, 0) when they share no ware. taxes: the customs paid at each end."""
    gaps = [(with_customs(destination[product].prices(product), taxes[1])[1]
             - with_customs(origin[product].prices(product), taxes[0])[0], product)
            for product in WARES if product in origin and product in destination]
    if not gaps:
        return None, 0
    gap, product = max(gaps, key=lambda pair: pair[0])
    return product, gap


@dataclass
class Hold:
    coins: int = ECONOMY["start"]["coins"]
    supplies: dict[Product, int] = field(
        default_factory=lambda: {good: ECONOMY["start"]["supplies"].get(good.key, 0) for good in SUPPLIES})
    wares: dict[Product, int] = field(default_factory=lambda: dict.fromkeys(WARES, 0))
    cargo_limit: int = CARGO_LIMIT
    supply_limit: int = SUPPLY_LIMIT
    paid: dict[Product, float] = field(default_factory=lambda: dict.fromkeys(WARES, 0.0))  # cost of what's aboard
    # Jobs taken at the guildhall (contracts.py): bales carried for others, which take room but aren't yours,
    # and your own bales promised to a guild, which can't be sold. Both are set by sailing.Voyage.sync_hold.
    freight: int = 0
    reserved: dict[Product, int] = field(default_factory=dict)

    @property
    def cargo(self):
        """Bales in the hold: your wares, and the freight you carry for others."""
        return sum(self.wares.values()) + self.freight

    def average_cost(self, product):
        """What the wares of this kind aboard cost you, on average, per unit."""
        units = self.wares.get(product, 0)
        return round(self.paid.get(product, 0.0) / units) if units else 0

    def owned(self, product):
        return self.supplies[product] if product in SUPPLIES else self.wares[product]

    def buy_blocker(self, product, listing, price=None):
        price = listing.prices(product)[0] if price is None else price
        if listing.stock == 0:
            return f"The port is out of {product.name.lower()}."
        if self.coins < price:
            return "You don't have enough coins."
        if product in SUPPLIES and self.supplies[product] >= self.supply_limit:
            return f"Your {product.name.lower()} stores are full."
        if product in WARES and self.cargo >= self.cargo_limit:
            return "Your cargo hold is full."
        return ""

    def sell_blocker(self, product):
        if product in SUPPLIES:
            return "Provisions are for the voyage."
        if not self.wares[product]:
            return f"You don't have any {product.name.lower()} to sell."
        if self.wares[product] <= self.reserved.get(product, 0):
            return f"The rest of your {product.called} is promised to a guild."
        return ""

    def buy(self, product, listing, quantity=1):
        """Buy up to quantity units, one at a time as the price climbs; None buys all you can."""
        return self.trade(product, listing, quantity, buying=True)

    def sell(self, product, listing, quantity=1):
        """Sell up to quantity units as the price falls; None sells everything aboard."""
        return self.trade(product, listing, quantity, buying=False)

    def trade(self, product, listing, quantity, buying, walk=1.0, tax=0.0, crown=None, discount=0.0):
        """walk: how far each unit of a big order moves the price, as a share of how far it moves the
        stock. 1 is the plain market; a skilled merchant negotiating in bulk walks it less (see skills
        in data/economy.toml). tax: the customs on each unit, paid into the crown's treasury. discount: what
        the port takes off what you pay, for an industry there you helped build."""
        units = total = duty = 0
        blocker = ""
        start = listing.stock
        while quantity is None or units < quantity:
            stock = listing.stock if walk == 1 else start + (listing.stock - start) * walk
            plain = listing.prices(product, stock)
            buy_price, sell_price = with_customs(plain, tax)
            buy_price = ceil(buy_price * (1 - discount))
            blocker = self.buy_blocker(product, listing, buy_price) if buying else self.sell_blocker(product)
            if blocker:
                break
            if buying:
                listing.stock -= 1
                self.coins -= buy_price
                inventory = self.supplies if product in SUPPLIES else self.wares
                inventory[product] += 1
                if product in WARES:
                    self.paid[product] = self.paid.get(product, 0.0) + buy_price
                total += buy_price
                duty += max(0, ceil(plain[0] * (1 + tax)) - plain[0])
            else:
                listing.stock += 1
                self.paid[product] = self.paid.get(product, 0.0) * (1 - 1 / self.wares[product])
                self.wares[product] -= 1
                self.coins += sell_price
                total += sell_price
                duty += plain[1] - sell_price
            units += 1
        if not units:
            return blocker
        verb, name = ("Bought" if buying else "Sold"), product.name.lower()
        amount = "one unit" if units == 1 else f"{units} units"
        message = f"{verb} {amount} of {name} for {total} coins."
        if duty:
            message = message[:-1] + (f", {duty} of them customs." if buying else f", after {duty} in customs.")
        if crown is not None:
            crown.collect(duty)
        # Say why a bulk order stopped short, but not when "all" simply ran its course.
        if quantity is not None and units < quantity and blocker:
            message += f" {blocker}"
        return message

    def quote(self, product, listing, quantity, buying, walk=1.0, tax=0.0, discount=0.0):
        """How many units an order would fill, and for how many coins in all, without trading."""
        trial_hold = Hold(self.coins, dict(self.supplies), dict(self.wares), self.cargo_limit, self.supply_limit,
                          dict(self.paid), self.freight, dict(self.reserved))
        trial_listing = replace(listing)
        before = trial_hold.coins
        trial_hold.trade(product, trial_listing, quantity, buying, walk, tax, discount=discount)
        if buying:
            units = trial_hold.owned(product) - self.owned(product)
        else:
            units = self.owned(product) - trial_hold.owned(product)
        return units, abs(trial_hold.coins - before)
