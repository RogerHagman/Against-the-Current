"""The ship's stores and the crew's rations: what the chandler sells, the awning the shipwright rigs, what is
issued at sea against the heat and the cold, and what short or generous rations cost and give."""
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import pygame

import save
import ui
from market import FOOD, WATER
from port_ui import PortScreen
from rations_ui import RationsPanel, easing, lasting
from vessels import CANNONBALL_PRICE, GOING_RATE
from sailing import AWNING, RATIONS, STORES, SUPPLY_RULES
from seas import NARROW_SEAS
from tests.test_data import docked_at
from tests.test_desk import sailing
from tests.test_ship_detail import in_london
from vessels import BALINGER, COG
from weather import severity


def in_the(ship, celsius):
    """Hold the air round the ship at a temperature for the rest of the test."""
    patcher = mock.patch.object(type(ship), "air", return_value=float(celsius))
    patcher.start()
    return patcher


class Chandler(unittest.TestCase):
    def test_a_christian_chandler_sells_every_store(self):
        london = in_london()
        self.assertTrue(all(london.sells_store(key) for key in STORES))
        coins = london.hold.coins
        london.buy_store("wine", 3)
        self.assertEqual(london.stores["wine"], 3)
        self.assertEqual(london.hold.coins, coins - 3 * STORES["wine"]["price"])

    def test_no_drink_in_a_muslim_port(self):
        jeddah = docked_at("Jeddah")
        self.assertTrue(jeddah.sells_store("vinegar"))
        self.assertTrue(jeddah.sells_store("remedies"))
        for drink in ("ale", "wine", "aqua_vitae"):
            self.assertFalse(jeddah.sells_store(drink))
            jeddah.buy_store(drink)
            self.assertNotIn(drink, jeddah.stores)

    def test_stores_fill_only_to_the_ship_s_limit(self):
        london = in_london()
        london.buy_store("vinegar", None)  # all you can
        self.assertEqual(london.stores["vinegar"], london.hold.supply_limit)
        coins = london.hold.coins
        london.buy_store("vinegar")
        self.assertEqual(london.hold.coins, coins)
        self.assertIn("full", london.notice)

    def test_nothing_is_sold_at_sea(self):
        ship = sailing()
        coins = ship.hold.coins
        ship.buy_store("ale")
        self.assertEqual((ship.hold.coins, ship.stores.get("ale", 0)), (coins, 0))


class Awning(unittest.TestCase):
    def test_a_raft_has_no_deck_for_one(self):
        london = in_london()
        london.buy_awning()
        self.assertFalse(london.awning)

    def test_the_yard_rigs_one_and_it_goes_with_the_ship(self):
        london = in_london()
        london.buy_vessel(COG)
        coins = london.hold.coins
        london.buy_awning()
        self.assertTrue(london.awning)
        self.assertEqual(london.hold.coins, coins - london.awning_price())
        london.buy_vessel(BALINGER)
        self.assertIs(london.vessel, BALINGER)
        self.assertFalse(london.awning)

    def test_it_spares_the_crew_some_of_the_heat(self):
        ship = sailing()
        patcher = in_the(ship, 35)
        self.addCleanup(patcher.stop)
        bare = ship.bite()[0]
        ship.awning = True
        self.assertAlmostEqual(ship.bite()[0], bare * (1 - AWNING["eases"]))
        self.assertEqual(ship.bite()[1], 0.0)


class Issued(unittest.TestCase):
    def test_drink_is_given_only_in_the_cold(self):
        ship = sailing()
        ship.stores.update(ale=5, vinegar=5)
        patcher = in_the(ship, 18)
        ship.issue_stores(10.0)
        self.assertEqual(ship.stores, {"ale": 5, "vinegar": 5})
        patcher.stop()
        patcher = in_the(ship, 0)
        self.addCleanup(patcher.stop)
        self.assertEqual(ship.issuing("cold"), ["ale"])
        self.assertEqual(ship.issuing("heat"), ["vinegar"])
        ship.issue_stores(ship.store_hours("ale") * 2 + 0.1)
        self.assertEqual(ship.stores, {"ale": 3, "vinegar": 5})  # the vinegar kept for the heat

    def test_what_is_issued_eases_the_bite(self):
        ship = sailing()
        patcher = in_the(ship, -10)
        self.addCleanup(patcher.stop)
        bare = ship.bite()[1]
        self.assertAlmostEqual(bare, severity(20))
        ship.stores["wine"] = 2
        self.assertAlmostEqual(ship.bite()[1], bare * (1 - STORES["wine"]["eases"]))
        ship.stores["aqua_vitae"] = 1  # each spares its share of what is left
        self.assertAlmostEqual(ship.bite()[1], bare * (1 - STORES["wine"]["eases"]) * (1 - STORES["aqua_vitae"]["eases"]))
        ship.rations["wine"] = ship.rations["aqua_vitae"] = 0.0  # given none
        self.assertAlmostEqual(ship.bite()[1], bare)

    def test_a_bigger_ration_spares_more_and_runs_out_sooner(self):
        ship = sailing()
        full = ship.store_hours("wine")
        ship.rations["wine"] = 1.5
        self.assertAlmostEqual(ship.store_hours("wine"), full / 1.5)
        ship.stores["wine"] = 1
        self.assertAlmostEqual(ship.eased("cold"), min(0.9, STORES["wine"]["eases"] * 1.5))

    def test_remedies_dress_the_crew_s_hurts_when_health_runs_low(self):
        ship = sailing()
        ship.stores["remedies"] = 2
        remedy = STORES["remedies"]
        ship.health = remedy["below"] + 5
        ship.issue_stores(1.0)
        self.assertEqual(ship.stores["remedies"], 2)
        ship.health = remedy["below"] - 10
        ship.issue_stores(1.0)
        self.assertEqual(ship.stores["remedies"], 1)
        self.assertEqual(ship.health, remedy["below"] - 10 + remedy["heals"])


class Rations(unittest.TestCase):
    def test_the_menu_steps_through_its_rations(self):
        ship = sailing()
        self.assertEqual(ship.ration("food"), 1.0)
        ship.set_ration("food", -1)
        self.assertEqual(ship.ration("food"), 0.9)
        for _ in range(20):
            ship.set_ration("food", -1)
        self.assertEqual(ship.ration("food"), RATIONS["provisions"][0])
        for _ in range(20):
            ship.set_ration("wine", -1)
        self.assertEqual(ship.ration("wine"), 0.0)  # drink can be stopped altogether; food can't

    def test_short_rations_stretch_the_stores(self):
        ship = sailing()
        full = ship.ration_hours(WATER)
        ship.rations["water"] = 0.8
        self.assertAlmostEqual(ship.ration_hours(WATER), full / 0.8)

    def test_four_fifths_rations_wear_the_crew_far_less_than_going_without(self):
        def health_lost(ration, units):
            ship = sailing()
            patcher = in_the(ship, 18)
            ship.rations["food"] = ration
            ship.hold.supplies[FOOD] = units
            ship.health, ship.begun = 100.0, True
            ship.consume_supplies(48.0)
            patcher.stop()
            return 100.0 - ship.health
        rate = SUPPLY_RULES[FOOD][1]
        short = health_lost(0.8, 100)
        self.assertAlmostEqual(short, 48.0 * RATIONS["short_health"] * 0.2 ** 2 * rate)
        starving = health_lost(1.0, 0)
        self.assertAlmostEqual(starving, 48.0 * rate)
        self.assertLess(short, starving / 5)
        self.assertLess(health_lost(0.9, 100), short)  # and each step shorter costs more than the last
        self.assertGreater(health_lost(0.5, 100), short * 4)

    def test_generous_rations_rest_the_crew(self):
        ship = sailing()
        self.assertEqual(ship.rations_rest(), 0.0)
        ship.rations["water"] = 1.5
        self.assertAlmostEqual(ship.rations_rest(), RATIONS["generous_rest"] * 0.5)
        ship.hold.supplies[WATER] = 0
        self.assertEqual(ship.rations_rest(), 0.0)  # none to be generous with

    def test_stores_rations_and_the_awning_are_saved(self):
        voyage = in_london()
        voyage.hold.coins = 40000
        voyage.buy_vessel(COG)
        voyage.buy_awning()
        voyage.buy_store("ale", 4)
        voyage.rations.update(food=0.8, ale=1.25)
        voyage.store_time["ale"] = 0.5
        folder = Path(tempfile.mkdtemp(prefix="atc-stores-test-"))
        save.save(voyage, NARROW_SEAS, {}, where=folder / save.FILE_NAME)
        back = save.load(folder / save.FILE_NAME).voyage
        self.assertEqual((back.stores, back.rations, back.store_time, back.awning),
                         ({"ale": 4}, {"food": 0.8, "ale": 1.25}, {"ale": 0.5}, True))


class Screens(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))

    def test_the_chandler_tab_lists_and_sells_its_stores(self):
        voyage = in_london()
        port = PortScreen(ui.Desk())
        port.visit(voyage)
        port.tab = [key for key, _ in port.tabs].index("chandler")
        keys = port.chandler_keys(voyage)
        self.assertEqual(keys, list(STORES))
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        for row in range(len(keys)):
            port.selected["chandler"] = row
            port.draw(canvas, voyage, (), (0, 0))
        port.act(voyage, (), keys.index("vinegar"), False)
        self.assertEqual(voyage.stores, {"vinegar": 1})
        jeddah = docked_at("Jeddah")
        self.assertEqual(port.chandler_keys(jeddah), ["vinegar", "remedies"])

    def test_the_chandler_has_a_shop_of_its_own_in_every_look(self):
        from chandler_art import LOOKS, chandlery
        from port_ui import SCENE_SIZE, SCENES
        for look, port in (("north", "London"), ("south", "Lisbon"), ("levant", "Jeddah")):
            self.assertIn(look, LOOKS)
            shop = SCENES[look]["chandler"](SCENE_SIZE, port)
            self.assertEqual(shop.get_size(), SCENE_SIZE)
            self.assertNotEqual(pygame.image.tobytes(shop, "RGB"),
                                pygame.image.tobytes(SCENES[look]["market"](SCENE_SIZE, port), "RGB"))
        self.assertEqual(pygame.image.tobytes(chandlery(SCENE_SIZE, "London"), "RGB"),
                         pygame.image.tobytes(chandlery(SCENE_SIZE, "London"), "RGB"))  # the same each time

    def test_cannonball_lots_and_old_saves(self):
        voyage = in_london()
        port = PortScreen(ui.Desk())
        port.visit(voyage)
        port.tab = [key for key, _ in port.tabs].index("shipwright")
        port.switch_section(1)
        index = [row.name for row in port.rows(voyage, ())].index("Cannonballs")
        voyage.hold.coins = 13 * CANNONBALL_PRICE + 1
        self.assertEqual(voyage.cannonballs, 0)
        _, _, _, rows, lots = port.layout()
        port.handle_click(lots[1].center, False, voyage, ())
        port.handle_click(port.buttons(rows[index])[0].center, False, voyage, ())
        self.assertEqual(voyage.cannonballs, 5)
        port.handle_key(SimpleNamespace(key=pygame.K_b, mod=0), voyage, ())
        self.assertEqual(voyage.cannonballs, 10)
        port.handle_key(SimpleNamespace(key=pygame.K_b, mod=pygame.KMOD_SHIFT), voyage, ())
        self.assertEqual((voyage.cannonballs, voyage.hold.coins), (13, 1))
        self.assertFalse(port.rows(voyage, ())[index].buttons[0].enabled)
        voyage.buy_cannonballs()
        self.assertEqual((voyage.cannonballs, voyage.hold.coins), (13, 1))
        data = save.voyage(voyage)
        self.assertEqual(save.to_voyage(data).cannonballs, 13)
        del data["cannonballs"]
        self.assertEqual(save.to_voyage(data).cannonballs, 0)
        voyage.docked = None
        voyage.hold.coins = 100
        voyage.buy_cannonballs()
        self.assertEqual((voyage.cannonballs, voyage.hold.coins), (13, 100))

    def test_the_shipyard_rigs_the_awning(self):
        voyage = in_london()
        voyage.buy_vessel(COG)
        port = PortScreen(ui.Desk())
        port.visit(voyage)
        port.tab = [key for key, _ in port.tabs].index("shipwright")
        port.switch_section(1)  # the yard
        port.act(voyage, (), 3, False)  # its fourth row: the awning
        self.assertTrue(voyage.awning)

    def test_the_rations_menu_sets_and_shows_each_ration(self):
        ship = sailing()
        ship.stores["wine"] = 2
        panel = RationsPanel(ui.Desk())
        panel.open = True
        keys = panel.keys()
        press = lambda key: panel.handle_key(SimpleNamespace(key=key, mod=0), ship)
        press(pygame.K_LEFT)  # the sailors' pay, the first row
        self.assertEqual(ship.pay, GOING_RATE - 1)
        self.assertEqual(panel.row(ship, "pay")[4][0], "Below the going rate: less loyal")
        press(pygame.K_DOWN)
        press(pygame.K_LEFT)  # food
        self.assertEqual(ship.ration("food"), 0.9)
        for _ in range(keys.index("wine") - 1):
            press(pygame.K_DOWN)
        press(pygame.K_RIGHT)
        self.assertEqual(ship.ration("wine"), 1.25)
        panel.selected = keys.index("remedies")
        press(pygame.K_LEFT)
        self.assertNotIn("remedies", ship.rations)  # remedies are used as needed
        self.assertEqual(panel.row(ship, "food")[4][0], "Barely short: they hardly feel it")
        ship.rations["food"] = 0.8
        self.assertEqual(panel.row(ship, "food")[4][0], "Short rations: health wears a little")
        ship.rations["food"] = 0.5
        self.assertEqual(panel.row(ship, "food")[4], ("Starvation rations: health wears very fast", ui.RUBRIC))
        ship.rations["food"] = 0.9
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        panel.draw(canvas, ship, (0, 0))
        plus = panel.stepper_rects(panel.row_rects()[keys.index("water")])[1]
        panel.handle_click(plus.center, ship)
        self.assertEqual(ship.ration("water"), 1.1)
        panel.handle_click((0, 0), ship)  # outside it
        self.assertFalse(panel.open)

    def test_what_a_store_does_reads_in_words(self):
        ship = sailing()
        ship.stores["wine"] = 2
        panel = RationsPanel(ui.Desk())
        self.assertEqual(panel.row(ship, "wine")[4][0], "Keeps much of the cold off them")
        ship.rations["wine"] = 0.25
        self.assertEqual(panel.row(ship, "wine")[4][0], "Takes the edge off the cold")
        patcher = in_the(ship, -5)
        self.addCleanup(patcher.stop)
        self.assertEqual(panel.row(ship, "wine")[4], ("Given now: takes the edge off the cold", ui.GREEN_INK))
        self.assertEqual(easing(0.95, "heat"), "keeps the worst of the heat off them")

    def test_how_long_a_store_lasts_reads_in_days_and_hours(self):
        self.assertEqual(lasting(5.5), "5 h")
        self.assertEqual(lasting(50), "2 d 2 h")
        self.assertEqual(lasting(48), "2 d")
        self.assertEqual(lasting(float("inf")), "not issued")


if __name__ == "__main__":
    unittest.main()
