from dataclasses import dataclass, field
from math import ceil, floor


CARGO_LIMIT = 16
SUPPLY_LIMIT = 18


@dataclass(frozen=True)
class Product:
    name: str
    base_price: int


FOOD = Product("Food", 16)
WATER = Product("Water", 12)
SALT = Product("Salt", 46)
CLOTH = Product("Cloth", 62)
SPICES = Product("Spices", 90)
WARES = (SALT, CLOTH, SPICES)
SUPPLIES = (FOOD, WATER)
PRODUCTS = (*SUPPLIES, *WARES)


@dataclass
class Listing:
    stock: int
    demand: int

    def prices(self, product):
        buy_price = self.price_for_stock(product, self.stock)
        sell_price = self.price_for_stock(product, self.stock + 1)
        return ceil(buy_price * 1.08), floor(sell_price * 0.88)

    def price_for_stock(self, product, stock):
        scarcity = (self.demand - stock) / self.demand
        return product.base_price * max(0.65, min(1.65, 1 + scarcity * 0.65))


def new_markets():
    # Each pair is starting stock and the stock local buyers would comfortably absorb.
    port_stocks = {
        "Jeddah": ((30, 24), (32, 24), (7, 15), (21, 14), (14, 12)),
        "Suakin": ((24, 25), (20, 24), (23, 15), (7, 15), (5, 15)),
        "Massawa": ((28, 21), (25, 21), (16, 15), (8, 16), (20, 13)),
    }
    return {
        port: {product: Listing(*numbers) for product, numbers in zip(PRODUCTS, stock)}
        for port, stock in port_stocks.items()
    }


@dataclass
class Hold:
    coins: int = 1000
    supplies: dict[Product, int] = field(default_factory=lambda: {FOOD: 5, WATER: 6})
    wares: dict[Product, int] = field(default_factory=lambda: dict.fromkeys(WARES, 0))

    @property
    def cargo(self):
        return sum(self.wares.values())

    def owned(self, product):
        return self.supplies[product] if product in SUPPLIES else self.wares[product]

    def buy_blocker(self, product, listing):
        price, _ = listing.prices(product)
        if listing.stock == 0:
            return f"The port is out of {product.name.lower()}."
        if self.coins < price:
            return "You don't have enough coins."
        if product in SUPPLIES and self.supplies[product] >= SUPPLY_LIMIT:
            return f"Your {product.name.lower()} stores are full."
        if product in WARES and self.cargo >= CARGO_LIMIT:
            return "Your cargo hold is full."
        return ""

    def sell_blocker(self, product):
        if product in SUPPLIES:
            return "Provisions are for the voyage."
        if not self.wares[product]:
            return f"You don't have any {product.name.lower()} to sell."
        return ""

    def buy(self, product, listing, quantity=1):
        """Buy up to quantity units, one at a time as the price climbs; None buys all you can."""
        return self.trade(product, listing, quantity, buying=True)

    def sell(self, product, listing, quantity=1):
        """Sell up to quantity units as the price falls; None sells everything aboard."""
        return self.trade(product, listing, quantity, buying=False)

    def trade(self, product, listing, quantity, buying):
        units = total = 0
        blocker = ""
        while quantity is None or units < quantity:
            blocker = self.buy_blocker(product, listing) if buying else self.sell_blocker(product)
            if blocker:
                break
            buy_price, sell_price = listing.prices(product)
            if buying:
                listing.stock -= 1
                self.coins -= buy_price
                inventory = self.supplies if product in SUPPLIES else self.wares
                inventory[product] += 1
                total += buy_price
            else:
                listing.stock += 1
                self.wares[product] -= 1
                self.coins += sell_price
                total += sell_price
            units += 1
        if not units:
            return blocker
        verb, name = ("Bought" if buying else "Sold"), product.name.lower()
        amount = "one unit" if units == 1 else f"{units} units"
        message = f"{verb} {amount} of {name} for {total} coins."
        # Say why a bulk order stopped short, but not when "all" simply ran its course.
        if quantity is not None and units < quantity and blocker:
            message += f" {blocker}"
        return message

    def quote(self, product, listing, quantity, buying):
        """How many units an order would fill, and for how many coins in all, without trading."""
        trial_hold = Hold(self.coins, dict(self.supplies), dict(self.wares))
        trial_listing = Listing(listing.stock, listing.demand)
        before = trial_hold.coins
        trial_hold.trade(product, trial_listing, quantity, buying)
        if buying:
            units = trial_hold.owned(product) - self.owned(product)
        else:
            units = self.owned(product) - trial_hold.owned(product)
        return units, abs(trial_hold.coins - before)
