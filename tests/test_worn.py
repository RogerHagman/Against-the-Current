"""Long-term fatigue (Voyage.wear_down): driven at 100%, the crew wear down for longer."""
import unittest

from sailing import MAX_FATIGUE
from tests.test_ships import docked
from weather import WORN


def at_sea():
    voyage = docked()
    voyage.docked, voyage.anchored = None, False
    return voyage


class LongTermFatigue(unittest.TestCase):
    def test_it_builds_only_at_the_end_of_their_strength(self):
        voyage = at_sea()
        voyage.fatigue = 90
        voyage.wear_down(5)
        self.assertEqual(voyage.worn, 0)
        voyage.fatigue = MAX_FATIGUE
        voyage.wear_down(5)
        self.assertAlmostEqual(voyage.worn, WORN["build"] * 5)
        voyage.wear_down(1000)
        self.assertEqual(voyage.worn, WORN["most"])

    def test_rest_will_not_lift_the_day_s_fatigue_below_it(self):
        voyage = at_sea()
        voyage.worn, voyage.fatigue = 30, 10
        voyage.wear_down(0.1)
        self.assertGreaterEqual(voyage.fatigue, voyage.worn)
        self.assertGreater(voyage.worn, 29)

    def test_it_eases_slowest_at_sea_and_fastest_in_port(self):
        eased = {}
        for place in ("sea", "anchor", "port"):
            voyage = at_sea() if place != "port" else docked()
            voyage.anchored = place == "anchor"
            voyage.worn = voyage.fatigue = 40
            voyage.fatigue = 41  # below the top, so it eases
            voyage.wear_down(10)
            eased[place] = 40 - voyage.worn
        self.assertLess(eased["sea"], eased["anchor"])
        self.assertLess(eased["anchor"], eased["port"])

    def test_a_night_at_the_inn_takes_off_a_good_share(self):
        voyage = docked()
        voyage.worn, voyage.fatigue = 40, 60
        voyage.sleeping, voyage.port_hours = True, 0.5
        voyage.pass_port_time(1)
        self.assertLess(voyage.worn, 40)
        self.assertGreaterEqual(voyage.fatigue, voyage.worn)

    def test_it_is_saved(self):
        import save
        self.assertIn("worn", save.CODECS)


class WornCrews(unittest.TestCase):
    def test_a_worn_crew_works_her_less_well(self):
        voyage = at_sea()
        voyage.fatigue = 40
        fresh = voyage.handling()
        voyage.worn = 40
        self.assertLess(voyage.handling(), fresh)
