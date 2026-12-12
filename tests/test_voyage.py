"""Supplies, fatigue, hull and port rules for the raft voyage."""
import unittest
from math import isclose
from random import Random
from unittest import mock

from pygame import Vector2

from market import MOST_WARES, CARGO_LIMIT, FOOD, PRODUCTS, SALT, SUPPLY_LIMIT, WATER, Hold, new_markets
from sailing import DOCK_RANGE, LEAK_HULL, ORDERS, READ_WATER_SECONDS, SKILL_RECOVERY_SECONDS, Voyage, load_chart
from ui import dock_key

CHART = load_chart()
# These tests read the base rates of fatigue and stores, so they keep the air comfortable; the Red Sea's
# heat and the north's cold are tested in tests/test_sky.py.
COMFORTABLE = mock.patch.object(Voyage, "air", return_value=18.0)


def setUpModule():
    COMFORTABLE.start()


def tearDownModule():
    COMFORTABLE.stop()


class Supplies(unittest.TestCase):
    def test_stores_drain_at_their_own_rates_and_can_end_the_voyage(self):
        v = Voyage(CHART, Random(2))
        for _ in range(90):
            v.update(1, 0, False, False)
        # Nothing is eaten before the voyage has begun.
        self.assertEqual(v.health, 100)
        self.assertEqual(v.hold.supplies, {FOOD: 5, WATER: 6})
        v.toggle_anchor()
        v.toggle_anchor()
        v.update(61, 0, False, False)
        self.assertEqual(v.hold.supplies, {FOOD: 1, WATER: 0})
        self.assertTrue(isclose(v.health, 98.35))
        self.assertEqual(v.hull, 100)
        v.update(15, 0, False, False)
        self.assertEqual(v.hold.supplies, {FOOD: 0, WATER: 0})
        self.assertLess(v.health, 75)
        v.update(90, 0, False, False)
        self.assertTrue(v.failed)
        self.assertEqual((v.health, v.hull, v.speed), (0, 100, 0))
        v.read_water()
        self.assertEqual(v.water_read_time, 0)


class Fatigue(unittest.TestCase):
    def test_leaks_tire_the_crew_and_repairs_stop_them(self):
        v = Voyage(CHART, Random(2))
        v.hull = LEAK_HULL + 1
        v.update(1, 0, False, False)
        self.assertFalse(v.leaking)
        self.assertEqual(v.fatigue, 0)
        v.hull = LEAK_HULL
        v.update(2, 0, False, False)
        self.assertTrue(v.leaking)
        self.assertEqual(v.fatigue, 8)
        v.repair()
        self.assertTrue(v.leaking)  # mending takes hours now (Roger)
        v.mend(v.mend_left)
        v.fatigue = 8
        v.update(1, 0, False, False)
        self.assertFalse(v.leaking)
        self.assertEqual((v.fatigue, v.lumber), (2, 1))

    def test_reading_the_water_too_often_tires(self):
        v = Voyage(CHART, Random(2))
        reading = ORDERS["read_fatigue"]  # each reading's own small cost, with no seaman aboard
        v.read_water()
        self.assertEqual((v.water_read_time, v.fatigue), (READ_WATER_SECONDS, reading))
        v.read_water()
        self.assertEqual(v.fatigue, 8 + 2 * reading)  # and again too soon, the strain on top
        v.update(SKILL_RECOVERY_SECONDS, 0, False, False)
        # Twelve hours at anchor rest the crew and the skill alike.
        self.assertEqual(v.fatigue, 0)
        v.read_water()
        self.assertEqual(v.fatigue, reading)

    def test_paddling_into_a_strong_headwind_is_hard_work(self):
        v = Voyage(CHART, Random(2))
        v.toggle_anchor()
        v.set_wind(Vector2(-1.6, 0))
        start = v.position.copy()
        for _ in range(240):
            v.update(1 / 60, 0, True, False)
        self.assertTrue(15 < v.fatigue < 25)
        self.assertEqual(v.health, 100)
        self.assertGreater(v.position.x, start.x + 5)
        v.update(1, 0, False, False)
        self.assertLess(v.fatigue, 17)


class Ports(unittest.TestCase):
    def test_dock_hint_appears_within_pier_radius(self):
        v = Voyage(CHART, Random(2))
        self.assertEqual(dock_key(v), ())
        port = CHART.ports[0]
        v.position = port.position - Vector2(DOCK_RANGE + 0.01, 0)
        self.assertEqual(dock_key(v), ())
        v.position = port.position - Vector2(DOCK_RANGE - 0.01, 0)
        self.assertEqual(dock_key(v), (("E", f"Dock at {port.name}"),))

    def test_port_rest_and_supplies(self):
        v = Voyage(CHART, Random(2))
        v.toggle_anchor()
        v.position = CHART.ports[0].position
        v.toggle_dock()
        v.health, v.hull = 60, LEAK_HULL
        v.hold.supplies[WATER] = 0
        v.fatigue = 20
        v.update(1, 0, False, False)
        self.assertTrue(v.docked)
        self.assertEqual(v.health, 60)
        self.assertLess(v.fatigue, 20)
        v.trade(WATER, True)
        v.update(2, 0, False, False)
        self.assertEqual((v.health, v.hold.owned(WATER)), (65, 1))
        v.trade(FOOD, True)
        self.assertEqual((v.hold.owned(FOOD), v.hold.cargo), (6, 0))

    def test_every_port_sells_provisions_first_then_its_own_wares(self):
        for market in new_markets().values():
            self.assertEqual(tuple(market)[:2], PRODUCTS[:2])
            self.assertLessEqual(len(market) - 2, MOST_WARES)


class Hold_(unittest.TestCase):
    def test_cargo_and_supply_limits(self):
        hold = Hold(coins=5000)
        listing = new_markets()["Suakin"]
        for _ in range(CARGO_LIMIT):
            hold.buy(SALT, listing[SALT])
        for _ in range(SUPPLY_LIMIT):
            hold.buy(WATER, listing[WATER])
        self.assertEqual((hold.cargo, hold.owned(WATER)), (CARGO_LIMIT, SUPPLY_LIMIT))
        self.assertIn("full", hold.buy(WATER, listing[WATER]))

    def test_bulk_orders_and_quotes_agree(self):
        hold = Hold(coins=1000)
        listing = new_markets()["Jeddah"][SALT]
        units, cost = hold.quote(SALT, listing, 5, buying=True)
        message = hold.buy(SALT, listing, 5)
        self.assertEqual((units, hold.owned(SALT), 1000 - hold.coins), (5, 5, cost))
        self.assertIn("5 units", message)
        units, gain = hold.quote(SALT, listing, None, buying=False)
        before = hold.coins
        hold.sell(SALT, listing, None)
        self.assertEqual((units, hold.owned(SALT), hold.coins - before), (5, 0, gain))

    def test_a_short_order_says_why(self):
        message = Hold(coins=200).buy(SALT, new_markets()["Jeddah"][SALT], 5)
        self.assertIn("enough coins", message)
        self.assertTrue(message.startswith("Bought"))
        # Buying "all" simply runs its course without a complaint.
        self.assertNotIn("enough coins", Hold(coins=200).buy(SALT, new_markets()["Jeddah"][SALT], None))


if __name__ == "__main__":
    unittest.main()
