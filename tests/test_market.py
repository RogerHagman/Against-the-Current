"""Markets: what a harbour trades."""
import unittest
class HarboursWithoutWares(unittest.TestCase):
    """A harbour with no wares of its own in goods.toml (the 4x charts' extras, such as Lynn) trades in its
    nearest market's, and the merchant still greets you if its market is bare."""

    def test_a_harbour_without_wares_trades_in_its_neighbours(self):
        from market import WHERE_SOLD, new_markets, SMALL_MARKET
        from seas import NARROW_SEAS
        kept = {key: dict(ports) for key, ports in WHERE_SOLD.items()}
        try:
            for ports in WHERE_SOLD.values():
                ports.pop("London", None)
            markets = new_markets(NARROW_SEAS)
            self.assertTrue(markets["London"])
            neighbour = next(name for name, listings in markets.items()
                             if name != "London" and set(listings) == set(markets["London"]))
            product = next(iter(markets["London"]))
            self.assertAlmostEqual(markets["London"][product].stock, markets[neighbour][product].stock * SMALL_MARKET)
        finally:
            for key, ports in kept.items():
                WHERE_SOLD[key].clear()
                WHERE_SOLD[key].update(ports)

    def test_a_bare_market_still_greets(self):
        import market_art
        self.assertEqual(len(market_art.greeting("Lynn", {})), 1)
