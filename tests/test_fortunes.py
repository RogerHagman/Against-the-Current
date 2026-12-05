"""Towns' fortunes: prosperity levels, ships making or breaking their home towns, people growing and
dying, disasters striking poor towns hardest, and the chancery's report on every realm."""
import unittest
from random import Random

import fortunes
import save
from fortunes import PLACES, TOWNS, flourishing, level, prosper
from market import GOODS, SPECIALS, new_markets
from nations import NATIONS, RULES
from sailing import PortTraffic, Voyage, load_chart
from tests.test_data import docked_at
from tests.test_nations import Quiet
from vessels import JALBA


def at_level(name, port):
    """A prosperity that puts a port at a level."""
    share = dict(fortunes.LEVELS)[name]
    return max(1, round(PLACES[port].sailors * share + 0.6))


class Levels(unittest.TestCase):
    def test_a_town_s_level_follows_its_prosperity(self):
        usual = PLACES["Jeddah"].sailors
        self.assertEqual(level("Jeddah", usual), "steady")
        self.assertEqual(level("Jeddah", usual * 3), "rich")
        self.assertEqual(level("Jeddah", round(usual * 0.6)), "ruined")
        self.assertTrue(flourishing("Jeddah", at_level("thriving", "Jeddah")))
        self.assertFalse(flourishing("Jeddah", usual))

    def test_prosperity_keeps_within_its_bounds(self):
        towns = {}
        prosper(towns, "Aden", 999)
        self.assertEqual(towns["Aden"], round(PLACES["Aden"].sailors * TOWNS["most"]))
        prosper(towns, "Aden", -999)
        self.assertEqual(towns["Aden"], round(PLACES["Aden"].sailors * TOWNS["least"]))

    def test_a_thriving_town_brings_its_special_good_to_market_unasked(self):
        voyage = docked_at("Aden")
        special = SPECIALS["Aden"][0]
        self.assertNotIn(special, voyage.on_offer("Aden"))
        voyage.prosperity["Aden"] = at_level("thriving", "Aden")
        self.assertIn(special, voyage.on_offer("Aden"))
        self.assertEqual(voyage.unmet("Aden"), [])
        voyage.prosperity["Aden"] = PLACES["Aden"].sailors  # hard times again: kept back once more
        self.assertNotIn(special, voyage.on_offer("Aden"))


class People(unittest.TestCase):
    def test_every_town_in_the_world_has_people_and_prosperity_from_the_start(self):
        voyage = Voyage(load_chart(), Random(1))
        self.assertEqual(set(voyage.population), set(PLACES))
        self.assertEqual(set(voyage.prosperity), set(PLACES))

    def test_rich_towns_grow_and_ruined_ones_dwindle(self):
        prosperity = {"London": at_level("rich", "London"), "Bristol": at_level("ruined", "Bristol")}
        population = {}
        for day in range(1, 101):
            fortunes.new_day(prosperity, population, day, Quiet())
        self.assertGreater(population["London"], PLACES["London"].population)
        self.assertLess(population["Bristol"], PLACES["Bristol"].population)

    def test_the_plague_kills_and_impoverishes(self):
        prosperity, population = {}, {}
        struck = fortunes.new_day(prosperity, population, 1, Quiet(roll=0.0))  # every town, at once
        self.assertEqual(len(struck), len(PLACES))
        port, news, dead, _ = next(entry for entry in struck if entry[0] == "London")
        self.assertIn("plague", news)
        self.assertEqual(round(population["London"]),
                         round(PLACES["London"].population * TOWNS["growth"]["steady"] + PLACES["London"].population)
                         - dead)
        self.assertLess(prosperity["London"], PLACES["London"].sailors)

    def test_poor_towns_meet_more_disasters(self):
        poor, rich = 0, 0
        random = Random(3)
        for day in range(1, 2001):
            prosperity = {name: at_level("poor", name) for name in PLACES}
            poor += len(fortunes.new_day(prosperity, {}, day, random))
            prosperity = {name: at_level("rich", name) for name in PLACES}
            rich += len(fortunes.new_day(prosperity, {}, day, random))
        self.assertGreater(poor, rich * 3)

    def test_a_plague_in_this_sea_waits_to_be_told_and_reaches_the_report(self):
        voyage = docked_at("Jeddah")
        voyage.random = Quiet(roll=0.0)
        voyage.new_day()
        self.assertNotIn("plague", voyage.notice)  # nobody has told you yet
        self.assertTrue(any("plague" in words for _, words, _ in voyage.unheard))
        self.assertIn("plague", voyage.crown("Aden").news)
        self.assertLess(voyage.people("rasulids"), PLACES["Aden"].population)


class ShipsMakeTheirTowns(unittest.TestCase):
    def test_a_ship_s_good_voyage_lifts_her_home_town_and_a_lost_cargo_sinks_it(self):
        chart = load_chart()
        voyage = Voyage(chart, Random(3))
        traffic = PortTraffic(chart, Random(1))
        markets = new_markets()
        ship = traffic.ships[0]
        home = ship.home
        aden = next(port for port in chart.ports if port.name == "Aden")
        quseir = next(port for port in chart.ports if port.name == "Quseir")
        ship.port = aden
        traffic.depart(ship, markets)
        ship.cargo = (GOODS["spices"], 20, 100)  # bought for a song
        ship.destination, ship.port = quseir, quseir
        before = voyage.prosperity[home]
        traffic.random = Quiet(best=True)  # no mishap, and the best freight
        traffic.arrive(ship, markets, voyage.account, None, voyage)
        self.assertGreater(voyage.prosperity[home], before)
        self.assertLessEqual(voyage.prosperity[home] - before, TOWNS["most_per_voyage"])
        before = voyage.prosperity[home]
        ship.cargo = (GOODS["spices"], 10, 2000)
        traffic.random = Quiet(roll=0.0)  # the first hazard, for certain
        traffic.arrive(ship, markets, voyage.account, voyage.crowns, voyage)
        self.assertLessEqual(voyage.prosperity[home] - before, -TOWNS["lost_cargo"])

    def test_your_profits_lift_the_port_your_ship_is_registered_in(self):
        voyage = docked_at("Jeddah", coins=200000)
        voyage.buy_vessel(JALBA)
        voyage.register()
        self.assertEqual(voyage.home, "Jeddah")
        before = voyage.prosperity["Jeddah"]
        silk = GOODS["silk"]
        voyage.hold.wares[silk] = 20
        voyage.hold.paid[silk] = 20.0  # bought for next to nothing
        voyage.trade(silk, False, 20)
        self.assertGreater(voyage.prosperity["Jeddah"], before)


class TheChancery(unittest.TestCase):
    def test_the_report_covers_every_realm_and_is_saved(self):
        voyage = docked_at("Jeddah")
        coins = voyage.hold.coins
        voyage.buy_report()
        self.assertEqual(coins - voyage.hold.coins, RULES["report_price"])
        report = voyage.report
        self.assertEqual({entry[0] for entry in report["nations"]}, set(NATIONS))
        treasuries = [entry[1] for entry in report["nations"]]
        self.assertEqual(treasuries, sorted(treasuries, reverse=True))  # the richest first
        self.assertEqual(save.to_voyage(save.voyage(voyage)).report, report)

    def test_the_report_is_a_snapshot(self):
        voyage = docked_at("Jeddah")
        voyage.buy_report()
        before = [entry[1] for entry in voyage.report["nations"]]
        for _ in range(30):
            voyage.new_day()
        self.assertEqual([entry[1] for entry in voyage.report["nations"]], before)

    def test_only_a_port_with_a_chancery_sells_the_report(self):
        bristol = next(port for sea in fortunes.PORTS.values() for port in sea if port.name == "Bristol")
        self.assertNotIn("chancery", bristol.amenities)
        self.assertIn("chancery", PLACES["Jeddah"].amenities)


if __name__ == "__main__":
    unittest.main()
