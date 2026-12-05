"""The sailing master: an officer signed on at the inn who reads the next spell of weather in the sky hours
before it comes, and reads the water longer and with less strain."""
import unittest
from unittest import mock

from pygame import Vector2

import save
import ui
from market import SUPPLIES
from sailing import OFFICERS, READ_WATER_FATIGUE, READ_WATER_SECONDS, SAILING_MASTER, SKILL_RECOVERY_SECONDS
from tests.test_data import docked_at
from tests.test_nations import Quiet
from tests.test_ship_fx import under_way
from vessels import COG, JALBA
from weather import GALE

GALE_SPELL = (Vector2(0, GALE + 0.2), 10.0)  # a gale from the north, for ten hours


def weathering(officers=()):
    """A cog under way, stores full, in weather that changes: her spell runs out an hour past the
    sailing master's foresight."""
    ship = under_way(COG)
    for product in SUPPLIES:
        ship.hold.supplies[product] = ship.hold.supply_limit
    ship.steady = False
    ship.wind_time = SAILING_MASTER["foresight"] + 1
    ship.officers = list(officers)
    return ship


class Hiring(unittest.TestCase):
    def test_he_signs_on_at_the_inn_into_an_officer_s_berth(self):
        voyage = docked_at("Jeddah", coins=200000)
        voyage.buy_vessel(JALBA)
        coins = voyage.hold.coins
        voyage.hire_officer("sailing master")
        self.assertEqual(voyage.officers, ["sailing master"])
        self.assertEqual(coins - voyage.hold.coins, SAILING_MASTER["fee"])
        voyage.hire_bookkeeper()  # a jalba has one berth
        self.assertIn("no officer's berth free", voyage.notice)
        voyage.dismiss_officer("sailing master")
        self.assertEqual(voyage.officers, [])

    def test_both_officers_are_paid_at_dawn(self):
        voyage = docked_at("Jeddah", coins=200000)
        voyage.buy_vessel(JALBA)
        voyage.officers = list(OFFICERS)  # as a ship with two berths would carry them
        voyage.random = Quiet()
        coins = voyage.hold.coins
        voyage.new_day()
        self.assertEqual(coins - voyage.hold.coins, sum(terms["wage"] for terms, _, _ in OFFICERS.values()))

    def test_he_is_saved_with_the_voyage(self):
        voyage = docked_at("Jeddah", coins=200000)
        voyage.buy_vessel(JALBA)
        voyage.hire_officer("sailing master")
        self.assertEqual(save.to_voyage(save.voyage(voyage)).officers, ["sailing master"])


class Foresight(unittest.TestCase):
    def test_he_reads_a_gale_in_the_sky_hours_before_it_comes(self):
        ship = weathering(["sailing master"])
        with mock.patch("sailing.new_spell", return_value=GALE_SPELL):
            ship.update_weather(2.0)  # into the hours he can see ahead
        self.assertIn("gale will make up from the N", ship.notice)
        self.assertEqual(ship.foreseen(), GALE_SPELL[0])
        self.assertEqual(ui.helm_note(ship), ("Gale foreseen from the N  ·  Close-reef in good time", ui.CAUTION))
        ship.sail = 0
        self.assertNotEqual(ui.helm_note(ship)[1], ui.CAUTION)  # close-reefed, she is ready for it

    def test_what_he_reads_is_the_weather_that_comes(self):
        ship = weathering(["sailing master"])
        with mock.patch("sailing.new_spell", return_value=GALE_SPELL):
            ship.update_weather(2.0)
        with mock.patch("sailing.new_spell", side_effect=AssertionError("drawn twice")):
            ship.update_weather(SAILING_MASTER["foresight"])
        self.assertEqual(ship.wind_goal, GALE_SPELL[0])
        self.assertIsNone(ship.wind_next)

    def test_without_him_the_gale_comes_unheralded(self):
        ship = weathering()
        notice = ship.notice
        with mock.patch("sailing.new_spell", return_value=GALE_SPELL):
            ship.update_weather(2.0)
        self.assertIsNotNone(ship.wind_next)  # the weather is settled all the same
        self.assertIsNone(ship.foreseen())
        self.assertEqual(ship.notice, notice)
        self.assertNotEqual(ui.helm_note(ship)[1], ui.CAUTION)

    def test_in_port_he_counsels_biding_there(self):
        voyage = docked_at("Jeddah", coins=200000)
        voyage.officers = ["sailing master"]
        voyage.wind_next = GALE_SPELL
        for product in SUPPLIES:
            voyage.hold.supplies[product] = voyage.hold.supply_limit
        self.assertEqual(ui.helm_note(voyage), ("Gale foreseen from the N  ·  Bide in port", ui.CAUTION))

    def test_the_coming_spell_is_saved(self):
        voyage = docked_at("Jeddah")
        voyage.wind_next = GALE_SPELL
        restored = save.to_voyage(save.voyage(voyage))
        self.assertEqual(restored.wind_next, GALE_SPELL)
        voyage.wind_next = None
        self.assertIsNone(save.to_voyage(save.voyage(voyage)).wind_next)


class ReadingTheWater(unittest.TestCase):
    def test_he_reads_the_water_longer_and_with_less_strain(self):
        ship = weathering()
        ship.read_water()
        self.assertEqual(ship.water_read_time, READ_WATER_SECONDS)
        ship.read_water()
        self.assertEqual(ship.fatigue, READ_WATER_FATIGUE)
        master = weathering(["sailing master"])
        master.read_water()
        self.assertEqual(master.water_read_time, SAILING_MASTER["read_seconds"])
        self.assertGreater(SAILING_MASTER["read_seconds"], READ_WATER_SECONDS)
        master.read_water()
        self.assertEqual(master.fatigue, SAILING_MASTER["read_fatigue"])
        self.assertEqual(master.skill_recovery, SKILL_RECOVERY_SECONDS)


if __name__ == "__main__":
    unittest.main()
