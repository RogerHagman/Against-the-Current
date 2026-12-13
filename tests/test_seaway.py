"""The sea state (seaway.py): waves from the wind over the open water upwind, and how each ship takes them."""
import unittest

from pygame import Vector2

import seaway
from sailing import Chart, Port
from seas import BISCAY, NARROW_SEAS
from vessels import VESSELS


def chart(rows, sea=NARROW_SEAS):
    return Chart(tuple(rows), (Port("Here", 1.5, 1.5),), (1.5, 1.5), sea)


# Land down the west side, then open water out to an eastern edge.
LEE = chart(["." + "~" * 79] * 5)


class Fetch(unittest.TestCase):
    def test_under_a_weather_shore_the_fetch_is_short_and_far_from_it_long(self):
        west = Vector2(-1, 0)  # a westerly blows from the west: the fetch runs back west to the land
        self.assertEqual(seaway.fetch(LEE, Vector2(3.5, 2.5), west, 60), (2, False))
        self.assertEqual(seaway.fetch(LEE, Vector2(70.5, 2.5), west, 60), (60, False))

    def test_open_water_past_an_ocean_edge_brings_the_swell(self):
        sea = chart(["~" * 80] * 5, BISCAY)  # Biscay's ocean lies west
        self.assertEqual(seaway.fetch(sea, Vector2(5.5, 2.5), Vector2(-1, 0), 60), (60, True))
        self.assertEqual(seaway.fetch(sea, Vector2(75.5, 2.5), Vector2(1, 0), 60), (60, False))  # east is land


class States(unittest.TestCase):
    def test_a_fresh_breeze_raises_a_slight_sea_inshore_and_a_rough_one_offshore(self):
        self.assertLessEqual(seaway.state(seaway.height(1.5, 1, 60, False)), 1)
        self.assertEqual(seaway.state(seaway.height(1.5, 60, 60, False)), 3)
        self.assertGreater(seaway.height(1.0, 60, 60, True), seaway.height(1.0, 60, 60, False))

    def test_small_boats_suffer_in_a_big_sea_and_big_ships_ride_it(self):
        faering, hulk = VESSELS["faering"], VESSELS["hulk"]
        self.assertLess(seaway.drive_factor(3, faering), 1)
        self.assertEqual(seaway.drive_factor(3, hulk), 1)
        self.assertGreater(seaway.drive_factor(1, faering), 1)  # in her element inshore
        self.assertEqual(seaway.words(3, faering)[1], "heavy for her")

    def test_every_ship_says_what_sea_she_rides(self):
        for vessel in VESSELS.values():
            self.assertIn(vessel.seas, range(len(seaway.NAMES)), vessel.key)
        self.assertLess(VESSELS["faering"].seas, VESSELS["cog"].seas)


class Seams(unittest.TestCase):
    def test_a_sea_two_states_too_big_wears_her_hull_but_never_past_a_leak(self):
        from sailing import LEAK_HULL, MAX_HULL
        from tests.test_ships import docked
        from vessels import FAERING
        voyage = docked()
        voyage.docked, voyage.anchored, voyage.vessel = None, False, FAERING
        voyage.sea_state = lambda: 4  # very rough, three above her slight
        voyage.hull = MAX_HULL
        voyage.work_her_seams(10)
        self.assertLess(voyage.hull, MAX_HULL)
        voyage.work_her_seams(1000)
        self.assertEqual(voyage.hull, LEAK_HULL)
        voyage.hull = MAX_HULL
        voyage.sea_state = lambda: 2  # one above: slower and tiring, but no wear
        voyage.work_her_seams(10)
        self.assertEqual(voyage.hull, MAX_HULL)
