"""Markets: what a harbour trades."""
import tomllib
import unittest


class EveryHarbourTrades(unittest.TestCase):
    """Every port on any chart, 1x or 4x, has wares of its own in goods.toml. A port without any crashed the
    merchant's greeting (Lynn, 0.54.1), so a sea tracer that adds a port must add its wares too."""

    def test_every_port_has_wares_of_its_own(self):
        with open("data/ports.toml", "rb") as file:
            seas = tomllib.load(file)
        with open("data/goods.toml", "rb") as file:
            goods = tomllib.load(file)
        sold = {port for good in goods.values() if isinstance(good, dict) for port in good.get("markets", {})}
        bare = [port["name"] for ports in seas.values() if isinstance(ports, list) for port in ports
                if port["name"] not in sold and "market" in port.get("amenities", ["market"])]
        self.assertEqual(bare, [])

    def test_a_bare_market_still_greets(self):
        import market_art
        self.assertEqual(len(market_art.greeting("Lynn", {})), 1)
