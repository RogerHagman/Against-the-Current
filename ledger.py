"""The captain's ledger: what you own and owe, reckoned as well as you can reckon it, and the marks of the
voyage that moved it.

What your cargo would fetch is a merchant's knowledge. A captain who can read a good's market (a bookkeeper
aboard, or skill of their own: sailing.Voyage.reads_rates) values it at what the last market you traded in
pays for it now; anyone else can only count what it cost them. Everything else in the ledger is plain to
all: the purse, the stores, what a yard allows for your ship, the counting house's books and your shares.

The voyage writes the ledger as it goes:
- each dawn, its net worth as you'd reckon it then (Voyage.worth_days), for the ledger's day-by-day line;
- the marks: a ship bought, a bookkeeper signed on or gone, a sale that made or lost a good deal, and a
  venture you hold shares in that miscarried (Voyage.ledger_marks). Each is drawn on the line by its day.

The rules are under [ledger] in data/economy.toml. The ledger itself is drawn by ledger_ui.py.
"""
from dataclasses import dataclass, field

import fortunes
import trades
from gamedata import ECONOMY
from market import SUPPLIES, rare_listing
from seas import SEAS
from vessels import SAILOR_WAGE, trade_in

RULES = ECONOMY["ledger"]
SEA_OF = {merchant[0]: sea for sea in SEAS for merchant in sea.merchants}  # each merchant ship's sea, by name
BOOKKEEPER_WAGE = ECONOMY["skills"]["bookkeeper"]["wage"]
OFFICER_WAGES = {"bookkeeper": BOOKKEEPER_WAGE, "sailing master": ECONOMY["skills"]["sailing_master"]["wage"]}


@dataclass
class Ware:
    """One kind of ware aboard: what it cost you, and what it would fetch, when you can tell."""
    product: object
    units: int
    cost: int
    fetch: int | None = None  # None: you can't read its market, or have seen no market yet

    @property
    def value(self):
        return self.cost if self.fetch is None else self.fetch


@dataclass
class Reckoning:
    """Everything you own and owe, as the ledger's Assets page shows it."""
    purse: int
    wares: list[Ware]
    market: str | None  # the market the cargo is priced at
    ship: int  # what a yard allows for her
    deposit: int
    shares: list = field(default_factory=list)  # (venture, shares held, their value)
    debt: int = 0

    @property
    def cargo_cost(self):
        return sum(ware.cost for ware in self.wares)

    @property
    def cargo_value(self):
        return sum(ware.value for ware in self.wares)

    @property
    def priced(self):
        """Whether any ware is valued at a market, not at cost."""
        return any(ware.fetch is not None for ware in self.wares)

    @property
    def at_cost(self):
        """Whether the cargo is counted only at what it cost: no ware of it could be priced."""
        return bool(self.wares) and not self.priced

    @property
    def worth(self):
        return (self.purse + self.cargo_value + self.ship + self.deposit
                + sum(value for _, _, value in self.shares) - self.debt)


def fetch(voyage, port, product):
    """What one unit of a ware would fetch in a port's market now, customs and all, or 0 where no one there
    will buy it. Looks without touching: a ware the market doesn't list is priced as a rarity, as the hold
    would sell it, but no rare buyer is set up for it."""
    listing = voyage.markets.get(port, {}).get(product) or voyage.rare.get(port, {}).get(product)
    if listing is None:
        place = fortunes.PLACES.get(port)
        if place is None:
            return 0
        listing = rare_listing(product, place.faith, port)
        listing.level = trades.good_resting(voyage.trades[port][product.category]) if port in voyage.trades else 1.0
    if not listing.worth:
        return 0
    return voyage.prices(port, product, listing)[1]


def reckon(voyage):
    """The voyage's assets and debts, as its captain can reckon them now."""
    hold = voyage.hold
    market = voyage.last_market
    wares = []
    for product, units in hold.wares.items():
        if not units:
            continue
        cost = round(hold.average_cost(product) * units)
        priced = market is not None and voyage.reads_rates(product)
        wares.append(Ware(product, units, cost, fetch(voyage, market, product) * units if priced else None))
    account = voyage.account
    shares = [(venture, held, round(held * venture.prices()[1]))
              for venture in voyage.ventures if (held := account.held(venture))]
    return Reckoning(hold.coins, wares, market, trade_in(voyage.vessel, voyage.hull), round(account.deposit),
                     shares, round(account.debt))


@dataclass
class Holding:
    """Your shares in one merchant ship's venture."""
    venture: object
    sea: object
    held: int
    value: int  # what the house would pay for them now


def holdings(voyage):
    """Every venture you hold shares in, in any sea: sea by sea in the order of the sea menu, the most
    valuable first within each."""
    order = {sea.key: index for index, sea in enumerate(SEAS)}
    owned = [Holding(venture, SEA_OF.get(venture.name), held, round(held * venture.prices()[1]))
             for venture in voyage.ventures if (held := voyage.account.held(venture))]
    return sorted(owned, key=lambda holding: (order.get(holding.sea.key, len(order)) if holding.sea else len(order),
                                              -holding.value))


def by_sea(voyage):
    """For each sea whose ships you can buy into (every sea reached): (sea, ships, ships you hold shares in,
    their value), in the order of the sea menu."""
    seas = []
    for sea in SEAS:
        ventures = [venture for venture in voyage.ventures if SEA_OF.get(venture.name) is sea]
        if ventures:
            held = [venture for venture in ventures if voyage.account.held(venture)]
            value = sum(round(voyage.account.held(venture) * venture.prices()[1]) for venture in held)
            seas.append((sea, len(ventures), len(held), value))
    return seas


def daily_costs(voyage):
    """What a day at sea costs and earns, as (what, coins) pairs: costs negative, earnings positive."""
    costs = []
    if voyage.crew:
        costs.append((f"Wages for {voyage.crew} sailor{'s' * (voyage.crew > 1)}", -voyage.crew * SAILOR_WAGE))
    for officer in voyage.officers:
        costs.append((f"The {officer}", -OFFICER_WAGES[officer]))
    deposit_rate, loan_rate = voyage.rates()
    if interest := round(voyage.account.debt * loan_rate):
        costs.append(("Interest on the loan", -interest))
    if interest := round(voyage.account.deposit * deposit_rate):
        costs.append(("Interest on the deposit", interest))
    return costs  # a sum too small to come to a coin a day is left out


def stores_hours(voyage):
    """How many hours at sea the food and water aboard will last, whichever runs out first."""
    return min(voyage.ration_hours(product) * voyage.hold.owned(product) for product in SUPPLIES)


# ---------------------------------------------------------------- writing the ledger

def record_day(voyage):
    """Dawn: write the day's net worth. A day already written (a save taken up again) is written over."""
    worth = reckon(voyage).worth
    if voyage.worth_days and voyage.worth_days[-1][0] == voyage.day:
        voyage.worth_days[-1] = (voyage.day, worth)
    else:
        voyage.worth_days.append((voyage.day, worth))


def mark(voyage, kind, title, *lines, **extra):
    """Set a mark in the ledger, on today. kind picks its icon: "coins", "ship", "ledger" or "wreck"."""
    # A sale tally from an earlier day that never grew big enough is forgotten.
    voyage.ledger_marks[:] = [entry for entry in voyage.ledger_marks
                              if entry.get("shown", True) or entry["day"] == voyage.day]
    voyage.ledger_marks.append({"day": voyage.day, "kind": kind, "title": title, "lines": list(lines), **extra})
    del voyage.ledger_marks[:-RULES["most_marks"]]


def shown(voyage):
    """The marks the ledger draws, oldest first."""
    return [entry for entry in voyage.ledger_marks if entry.get("shown", True)]


def mark_sale(voyage, port, product, units, gain):
    """A sale that made or lost a good deal on what the ware cost. Sales of one ware in one port on one day
    add up to one mark, so selling a lot at a time counts too: it shows once the gain or loss is big enough
    (mark_sale_at), and until then is kept as a tally."""
    key = f"{port}/{product.key}"
    today = next((entry for entry in reversed(voyage.ledger_marks)
                  if entry["day"] == voyage.day and entry.get("sale") == key), None)
    if today is None:
        mark(voyage, "coins", "", sale=key, units=0, gain=0, shown=False)
        today = voyage.ledger_marks[-1]
    today["units"] += units
    today["gain"] += round(gain)
    today["shown"] = today["shown"] or abs(today["gain"]) >= RULES["mark_sale_at"]
    today["title"] = f"Sold {product.name.lower()} in {port}"
    bales = f"{today['units']} bale{'s' * (today['units'] > 1)}"
    today["lines"] = [bales, f"{today['gain']:+,} on what it cost"]
