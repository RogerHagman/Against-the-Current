"""Nations: who holds each port, their flags, the customs you pay, registering your ship, and how a
heavy tax slows a nation's trade."""
import unittest
from random import Random

import pygame

import save
from market import GOODS, SALT, new_markets, with_customs
from nations import (ALIEN, BANK, FLAG_SIZE, NATIONS, PEOPLE, RULES, UPKEEP, Crown, flag_image, income, pennant,
                     standing, trade_left)
from sailing import PortTraffic, Voyage, load_chart
from seas import BISCAY, NARROW_SEAS, NATION_OF, PORTS, RED_SEA, SEAS
from tests.test_data import docked_at
from vessels import COG, JALBA, RAFT


class Quiet:
    """A random source whose every roll comes out the same: high by default, so nothing happens."""

    def __init__(self, roll=0.99, best=False):
        self.roll, self.best = roll, best  # best: every range rolls its top

    def random(self):
        return self.roll

    def randrange(self, n):
        return 0

    def randint(self, low, high):
        return high if self.best else low

    def uniform(self, low, high):
        return high if self.best else low


class TheRealms(unittest.TestCase):
    def test_every_port_is_held_by_a_nation_and_every_nation_holds_a_port(self):
        held = set()
        for sea in SEAS:
            for port in sea.ports:
                self.assertIn(port.nation, NATIONS, port.name)
                held.add(port.nation)
        self.assertEqual(held, set(NATIONS))
        self.assertEqual(NATION_OF["Calais"], "england")  # English since the siege of 1347
        self.assertEqual(NATION_OF["Bordeaux"], "england")  # and Gascony English all along
        self.assertEqual(sum(len(ports) for ports in PORTS.values()), len(NATION_OF))

    def test_flags_are_whole_and_rates_are_shares(self):
        for nation in NATIONS.values():
            self.assertEqual(len(nation.flag), FLAG_SIZE[1], nation.key)
            letters = dict(nation.colours)
            for row in nation.flag:
                self.assertEqual(len(row), FLAG_SIZE[0], nation.key)
                self.assertLessEqual(set(row), set(letters), nation.key)
            self.assertTrue(0 <= nation.tax < 0.3, nation.key)
            self.assertGreaterEqual(nation.treasury, 0)
            image = flag_image(nation, 3)
            self.assertEqual(image.get_size(), (FLAG_SIZE[0] * 3, FLAG_SIZE[1] * 3))
        self.assertLess(RULES["bearable"], RULES["ruinous"])
        self.assertGreater(ALIEN, 1)

    def test_pennants_fly_the_flag_s_strong_colour(self):
        self.assertEqual(pennant(NATIONS["england"])[1], dict(NATIONS["england"].colours)["R"])
        self.assertEqual(pennant(NATIONS["teutonic"])[1], dict(NATIONS["teutonic"].colours)["K"])
        self.assertEqual(pennant(NATIONS["france"])[1], dict(NATIONS["france"].colours)["B"])


class Customs(unittest.TestCase):
    def test_buying_and_selling_pay_customs_into_the_crown_s_treasury(self):
        voyage = docked_at("Jeddah")
        crown = voyage.crown("Jeddah")
        self.assertAlmostEqual(voyage.customs("Jeddah"), NATIONS["mamluks"].tax * ALIEN)  # you fly no flag
        product, listing = next((product, listing) for product, listing in voyage.on_offer("Jeddah").items()
                                if product.kind == "ware")
        plain = listing.prices(product)
        buy, sell = voyage.prices("Jeddah", product, listing)
        self.assertEqual((buy, sell), with_customs(plain, voyage.customs("Jeddah")))
        self.assertGreater(buy, plain[0])
        self.assertLess(sell, plain[1])
        coins, treasury = voyage.hold.coins, crown.treasury
        voyage.trade(product, True)
        self.assertEqual(coins - voyage.hold.coins, buy)
        self.assertAlmostEqual(crown.treasury - treasury, buy - plain[0])
        self.assertIn("customs", voyage.notice)
        treasury = crown.treasury
        voyage.trade(product, False)
        self.assertGreater(crown.treasury, treasury)

    def test_the_quote_counts_the_customs(self):
        voyage = docked_at("Aden")
        listing = voyage.on_offer("Aden")[GOODS["food"]]
        units, cost = voyage.hold.quote(GOODS["food"], listing, 1, True, tax=voyage.customs("Aden"))
        self.assertEqual(cost, voyage.prices("Aden", GOODS["food"], listing)[0])

    def test_a_crown_s_day_takes_in_its_taxes_and_pays_its_ports_upkeep(self):
        crown = Crown.of(NATIONS["england"])
        before = crown.treasury
        crown.new_day("england", Quiet())
        people = PEOPLE["england"]
        self.assertEqual(people, sum(port.population for port in NARROW_SEAS.ports + BISCAY.ports
                                     if port.nation == "england"))
        taken = people * (RULES["head_tax"] + RULES["commerce"] * crown.rate * trade_left(crown.burden))
        self.assertAlmostEqual(crown.treasury - before, taken - UPKEEP["england"])
        self.assertGreater(taken, UPKEEP["england"])  # an ordinary day pays its way
        # Fewer people after a plague, or towns doing badly, bring in less.
        self.assertLess(income("england", 0.04, 0.04, people=people * 0.7), income("england", 0.04, 0.04))
        self.assertLess(income("england", 0.04, 0.04, thriving=0.5), income("england", 0.04, 0.04))

    def test_a_crown_raises_its_customs_when_short_and_lowers_them_when_flush(self):
        crown = Crown.of(NATIONS["england"])
        crown.treasury = UPKEEP["england"] * (RULES["low"] - 5)
        crown.history = [crown.treasury + 1000]  # and falling
        self.assertIn("Raised", crown.review("england"))
        self.assertAlmostEqual(crown.rate, NATIONS["england"].tax + RULES["step"])
        crown.treasury = UPKEEP["england"] * (RULES["high"] + 5)
        crown.history = [crown.treasury - 1000]  # and rising
        self.assertIn("Lowered", crown.review("england"))
        self.assertAlmostEqual(crown.rate, NATIONS["england"].tax)
        crown.history = [crown.treasury + 1000]  # flush but already falling: hold
        self.assertEqual(crown.review("england"), "")
        self.assertEqual(standing(crown, "england"), "flush")
        crown.treasury = -1
        self.assertEqual(standing(crown, "england"), "in debt")

    def test_outlays_and_windfalls_move_the_treasury_and_make_news(self):
        crown = Crown.of(NATIONS["castile"])
        before = crown.treasury
        news = crown.new_day("castile", Quiet(roll=0.0))  # an outlay for certain
        self.assertTrue(news)
        self.assertEqual(crown.news, news)
        self.assertLess(crown.treasury - before, -UPKEEP["castile"] * 5)

    def test_the_world_s_budgets_rise_and_fall_over_the_years(self):
        crowns = {key: Crown.of(nation) for key, nation in NATIONS.items()}
        random, rates, lows, highs = Random(7), set(), 0, 0
        for _ in range(3 * 365):
            for key, crown in crowns.items():
                crown.new_day(key, random)
                rates.add((key, crown.rate))
                lows += crown.reserve(key) < RULES["low"]
                highs += crown.reserve(key) > RULES["high"]
        raised = {key for key, rate in rates if rate > NATIONS[key].tax}
        lowered = {key for key, rate in rates if rate < NATIONS[key].tax}
        self.assertGreater(len(raised), 3)
        self.assertGreater(len(lowered), 3)
        self.assertTrue(lows and highs)
        for crown in crowns.values():
            self.assertTrue(RULES["lowest"] <= crown.rate <= RULES["highest"])

    def test_a_nation_s_burden_follows_its_tax_and_slows_its_markets(self):
        crown = Crown.of(NATIONS["hanse"])
        self.assertEqual((crown.squeeze, crown.drift), (0.0, 1.0))  # the Hanse's pennies weigh on no one
        crown.rate = 0.3  # a war levy, say
        crown.treasury = 1e9  # and no review to undo it
        for _ in range(RULES["memory"]):
            crown.burden += (crown.rate - crown.burden) / RULES["memory"]
        self.assertGreater(crown.burden, 0.15)
        self.assertGreater(crown.squeeze, 0.5)
        for _ in range(5 * RULES["memory"]):
            crown.burden += (crown.rate - crown.burden) / RULES["memory"]
        self.assertEqual(crown.squeeze, 1.0)
        self.assertAlmostEqual(crown.drift, RULES["slowest"])

    def test_heavily_taxed_ports_restock_more_slowly(self):
        voyage = docked_at("Jeddah")
        jeddah, aden = voyage.markets["Jeddah"], voyage.markets["Aden"]
        common = next(product for product in jeddah if product in aden and product.kind == "ware")
        voyage.crowns["mamluks"].burden = RULES["ruinous"]
        voyage.crowns["rasulids"].burden = 0.0
        for listing in (jeddah[common], aden[common]):
            listing.stock = 0
        voyage.new_day()
        self.assertLess(jeddah[common].stock / jeddah[common].usual, aden[common].stock / aden[common].usual)


class YourFlag(unittest.TestCase):
    def test_register_your_ship_to_pay_a_nation_s_own_customs(self):
        voyage = docked_at("Jeddah")
        self.assertIs(voyage.vessel, RAFT)
        voyage.register()
        self.assertIsNone(voyage.flag)
        self.assertIn("raft", voyage.notice)
        voyage.buy_vessel(JALBA)
        fee = voyage.registry_fee()
        self.assertEqual(fee, round(JALBA.price * RULES["register"] + 0.4999))
        coins, treasury = voyage.hold.coins, voyage.crowns["mamluks"].treasury
        voyage.register()
        self.assertEqual(voyage.flag, "mamluks")
        self.assertEqual(coins - voyage.hold.coins, fee)
        self.assertEqual(voyage.crowns["mamluks"].treasury - treasury, fee)
        self.assertIn("Mamluk flag", voyage.notice)
        self.assertAlmostEqual(voyage.customs("Jeddah"), NATIONS["mamluks"].tax)
        self.assertAlmostEqual(voyage.customs("Quseir"), NATIONS["mamluks"].tax)  # every Mamluk port
        self.assertAlmostEqual(voyage.customs("Aden"), NATIONS["rasulids"].tax * ALIEN)  # but not Aden
        coins = voyage.hold.coins
        voyage.register()
        self.assertEqual(voyage.hold.coins, coins)  # already hers: nothing to pay
        self.assertIn("already", voyage.notice)

    def test_the_flag_and_the_crowns_are_saved(self):
        voyage = docked_at("Jeddah")
        voyage.flag = "mamluks"
        voyage.crowns["mamluks"].treasury += 123
        voyage.crowns["rasulids"].rate = 0.2
        voyage.crowns["rasulids"].loan, voyage.crowns["rasulids"].rate_days = 0.025, 7
        restored = save.to_voyage(save.voyage(voyage))
        self.assertEqual(restored.flag, "mamluks")
        self.assertEqual(restored.crowns["mamluks"].treasury, voyage.crowns["mamluks"].treasury)
        self.assertEqual(restored.crowns["rasulids"].rate, 0.2)
        self.assertEqual((restored.crowns["rasulids"].loan, restored.crowns["rasulids"].rate_days), (0.025, 7))

    def test_a_save_from_before_the_rates_lends_at_each_realms_usual(self):
        voyage = docked_at("Jeddah")
        data = save.voyage(voyage)
        data["crowns"] = {key: state[:6] for key, state in data["crowns"].items()}
        restored = save.to_voyage(data)
        self.assertEqual(restored.crowns["mamluks"].loan, NATIONS["mamluks"].loan_rate)
        self.assertEqual(restored.crowns["mamluks"].deposit, NATIONS["mamluks"].deposit_rate)

    def test_a_save_from_before_the_nations_opens_every_crown_it_needs(self):
        voyage = docked_at("Jeddah")
        data = save.voyage(voyage)
        del data["crowns"], data["flag"]
        restored = save.to_voyage(data)
        self.assertIsNone(restored.flag)
        self.assertEqual(set(restored.crowns), set(NATIONS))


class MerchantShips(unittest.TestCase):
    def test_merchant_ships_fly_their_home_flag_and_pay_customs(self):
        chart = load_chart()
        voyage = Voyage(chart, Random(3))
        traffic = PortTraffic(chart, Random(1))
        for ship in traffic.ships:
            self.assertEqual(ship.flag, NATION_OF[ship.port.name])
        markets = new_markets()
        ship = traffic.ships[0]
        aden = next(port for port in chart.ports if port.name == "Aden")
        quseir = next(port for port in chart.ports if port.name == "Quseir")
        ship.port, ship.flag = aden, "rasulids"
        rasulids, mamluks = voyage.crowns["rasulids"], voyage.crowns["mamluks"]
        before = rasulids.treasury
        traffic.random = Random(1)
        traffic.ports = [aden, quseir]  # bound for Quseir, so she buys what pays there
        traffic.depart(ship, markets, voyage.crowns)
        self.assertIsNotNone(ship.cargo)
        self.assertGreater(rasulids.treasury, before)
        before = mamluks.treasury
        ship.destination, ship.port = quseir, quseir
        traffic.arrive(ship, markets, voyage.account, voyage.crowns)
        self.assertGreater(mamluks.treasury, before)

    def test_ruinous_customs_leave_the_merchants_sailing_light(self):
        chart = load_chart()
        voyage = Voyage(chart, Random(3))
        for crown in voyage.crowns.values():
            crown.rate = 0.6
        traffic = PortTraffic(chart, Random(1))
        markets = new_markets()
        for ship in traffic.ships:
            traffic.depart(ship, markets, voyage.crowns)
            self.assertIsNone(ship.cargo, ship.name)


class Pennants(unittest.TestCase):
    def test_a_ship_flies_her_nation_s_colours(self):
        import ships
        import shipyard
        from pygame import Vector2
        ships.next_frame()
        art = shipyard.art(COG.key)
        plain, _ = art.sprite(0, Vector2(1, 0))
        flown, _ = art.sprite(0, Vector2(1, 0), flag="france")
        colours = lambda image: {tuple(image.get_at((x, y)))[:3] for x in range(image.get_width())
                                 for y in range(image.get_height()) if image.get_at((x, y)).a}
        red, blue = set(ships.RAMPS["pennant"]), set(pennant(NATIONS["france"]))
        self.assertTrue(red & colours(plain))
        self.assertFalse(red & colours(flown))
        self.assertTrue(blue & colours(flown))
        self.assertEqual(colours(plain) - red, colours(flown) - blue)  # nothing else changes


if __name__ == "__main__":
    pygame.init()
    unittest.main()


class Rates(unittest.TestCase):
    """What money costs under each flag: a nation's own lever, pulled at most once in rate_wait days."""

    def crown(self, reserve, trend):
        crown = Crown.of(NATIONS["england"])
        crown.treasury = UPKEEP["england"] * reserve
        crown.history = [crown.treasury - trend]
        crown.rate_days = BANK["rate_wait"]
        return crown

    def test_every_realm_lends_dearer_than_it_pays(self):
        for nation in NATIONS.values():
            self.assertLess(nation.deposit_rate, nation.loan_rate, nation.key)
            self.assertTrue(BANK["loan_lowest"] <= nation.loan_rate <= BANK["loan_highest"], nation.key)

    def test_a_short_crown_makes_money_dear_and_a_flush_one_cheap(self):
        usual = NATIONS["england"]
        crown = self.crown(RULES["low"] - 5, -1000)
        self.assertIn("Raised the rate on loans", crown.set_rates("england"))
        self.assertAlmostEqual(crown.loan, usual.loan_rate + BANK["rate_step"])
        self.assertAlmostEqual(crown.deposit, usual.deposit_rate + BANK["rate_step"])
        crown = self.crown(RULES["high"] + 5, 1000)
        self.assertIn("Lowered the rate on loans", crown.set_rates("england"))
        self.assertAlmostEqual(crown.loan, usual.loan_rate - BANK["rate_step"])

    def test_it_moves_its_rates_at_most_once_in_the_wait(self):
        crown = self.crown(RULES["low"] - 5, -1000)
        crown.set_rates("england")
        raised = crown.loan
        for _ in range(BANK["rate_wait"] - 1):
            crown.rate_days += 1
            self.assertEqual(crown.set_rates("england"), "")
        self.assertEqual(crown.loan, raised)
        crown.rate_days += 1
        crown.set_rates("england")
        self.assertGreater(crown.loan, raised)

    def test_in_ordinary_times_the_rates_ease_back_to_the_usual(self):
        usual = NATIONS["england"]
        crown = self.crown((RULES["low"] + RULES["high"]) / 2, 0)
        self.assertEqual(crown.set_rates("england"), "")  # at its usual already: nothing to do
        crown.loan, crown.deposit = usual.loan_rate + 0.005, usual.deposit_rate + 0.005
        self.assertIn("back toward", crown.set_rates("england"))
        self.assertAlmostEqual(crown.loan, usual.loan_rate + 0.004)
        self.assertEqual(crown.rate_days, 0)

    def test_the_rates_keep_within_their_bounds(self):
        crown = self.crown(RULES["low"] - 5, -1000)
        crown.loan = crown.deposit = BANK["loan_highest"]
        crown.set_rates("england")
        self.assertEqual(crown.loan, BANK["loan_highest"])
        self.assertLessEqual(crown.deposit, BANK["deposit_highest"])

    def test_a_crown_takes_the_action_at_dawn_when_it_may(self):
        crown = self.crown(RULES["low"] - 5, -1000)
        crown.rate_days = BANK["rate_wait"] - 1
        news = crown.new_day("england", Quiet())
        self.assertIn("rate on loans", news)
        self.assertEqual(crown.rate_days, 0)
