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

    def buy(self, product, listing):
        blocker = self.buy_blocker(product, listing)
        if blocker:
            return blocker
        price, _ = listing.prices(product)
        listing.stock -= 1
        self.coins -= price
        inventory = self.supplies if product in SUPPLIES else self.wares
        inventory[product] += 1
        return f"Bought one unit of {product.name.lower()} for {price} coins."

    def sell(self, product, listing):
        blocker = self.sell_blocker(product)
        if blocker:
            return blocker
        _, price = listing.prices(product)
        listing.stock += 1
        self.wares[product] -= 1
        self.coins += price
        return f"Sold one unit of {product.name.lower()} for {price} coins."
