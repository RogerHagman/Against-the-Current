"""Trades: the industries the goods belong to, and the price levels they keep in every port.

Every good belongs to a trade (data/goods.toml, category). Every port in the world keeps a level for each
trade, and each good its market deals in keeps a level of its own on its listing (market.Listing.level):
both are shares of the ordinary price, starting at 1.

The two pull on each other, each by a share of the move:
- a move in a trade (a boom or slump, a famine, a fire) carries spread of itself to every good of that
  trade in the port at once;
- a move in a good (the trade you do in it) carries pull of itself to its trade.

Every day each level closes part of its gap to where it rests. A trade rests at 1, lower when its nation's
customs strangle trade, and its luxuries higher in a rich town and lower in a ruined one. A good rests at
1 + spread * (its trade's level - 1), so a trade that stays up keeps its goods up, by a share.

The rules are under [trades] in data/economy.toml.
"""
from gamedata import ECONOMY

RULES = ECONOMY["trades"]
TRADES = dict(RULES["names"])  # trade key: its name on the board


def clamp(level):
    return max(RULES["lowest"], min(RULES["highest"], level))


def fresh():
    """A port's trades on a new voyage: every one at the ordinary level."""
    return dict.fromkeys(TRADES, 1.0)


def move_trade(levels, listings, trade, change):
    """Move a port's trade by change, and each of its goods there by spread of it. levels: the port's trade
    levels; listings: every listing the port keeps, by product."""
    if not change or trade not in levels:
        return
    levels[trade] = clamp(levels[trade] + change)
    for product, listing in listings:
        if product.category == trade:
            listing.level = clamp(listing.level + RULES["spread"] * change)


def move_good(levels, product, listing, change):
    """Move a good's level in a port by change, and its trade there by pull of it."""
    if not change:
        return
    listing.level = clamp(listing.level + change)
    if product.category in levels:
        levels[product.category] = clamp(levels[product.category] + RULES["pull"] * change)


def resting(trade, town_level="steady", squeeze=0.0, lift=None):
    """Where a trade's level settles in a port: 1, less its nation's customs burden, and for luxuries more
    or less as its town prospers. lift: how far its realm's wars and crises raise (or lower) each trade's rest
    (wars.py)."""
    rest = 1.0 - RULES["burden_sag"] * squeeze + (lift or {}).get(trade, 0.0)
    if trade == "luxuries":
        rest += RULES["luxuries"].get(town_level, 0.0)
    return rest


def good_resting(trade_level):
    """Where a good's level settles: a share of its trade's move."""
    return 1.0 + RULES["spread"] * (trade_level - 1.0)


def settle(levels, listings, town_level="steady", squeeze=0.0, lift=None, weather=None):
    """A day's settling in a port: each trade toward its rest, then each good toward its trade's share, raised
    or lowered by the winter where weather (a good's key to a share more or less) says so."""
    rate = RULES["settle"]
    for trade in levels:
        levels[trade] += (resting(trade, town_level, squeeze, lift) - levels[trade]) * rate
    for product, listing in listings:
        if product.category in levels:
            rest = good_resting(levels[product.category]) * (1 + (weather or {}).get(product.key, 0.0))
            listing.level += (rest - listing.level) * rate


def boom(levels, listings, random):
    """Now and then one of a port's trades booms or slumps. Returns (trade, change), or None."""
    if random.random() >= RULES["boom_chance"]:
        return None
    trade = list(TRADES)[random.randrange(len(TRADES))]
    low, high = RULES["boom"]
    change = random.uniform(low, high) * (1 if random.random() < 0.5 else -1)
    move_trade(levels, listings, trade, change)
    return trade, change


def news(trade, change, port):
    """A line of news for a boom or slump."""
    name = TRADES[trade].lower()
    return (f"{TRADES[trade]} boom in {port}." if change > 0 else f"The {name} trade slumps in {port}.")
