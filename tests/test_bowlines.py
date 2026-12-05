"""Hauling the bowlines (W, sailing.Voyage.haul_bowlines): for a few hours she points higher and makes less
leeway, at the cost of the work. The best seaman aboard points her higher and keeps them taut longer."""
import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from pygame import Vector2

import save
from market import SUPPLIES
from officers import EFFECTS, EXPERIENCE, standard
from tests.test_ship_fx import under_way
from vessels import BALINGER, COG, RAFT, SAIL_SPREAD
from weather import SAIL

NORTHERLY = Vector2(0, 1.0)  # the wind from the north: making ground to windward is going north


def close_hauled(vessel=COG, off=70, crew=None):
    """A ship under way off the wind's eye by `off` degrees, wind from the north, stores full."""
    ship = under_way(vessel, NORTHERLY, heading=(270 + off) % 360)
    for product in SUPPLIES:
        ship.hold.supplies[product] = 50
    ship.crew = vessel.crew_min if crew is None else crew
    return ship


def to_windward(bowlines, crew=None, vessel=BALINGER):
    """The best ground made to windward an hour, over her close-hauled headings, close-reefed."""
    best = 0.0
    for off in range(40, 95, 5):
        ship = close_hauled(vessel, off, crew)
        ship.sail, ship.spread = 0, SAIL_SPREAD[0]
        if bowlines:
            ship.haul_bowlines()
        start = Vector2(ship.position)
        for _ in range(120):
            ship.update(0.05, 0, False, False)
        best = max(best, (start.y - ship.position.y) / 6)
    return best


class Hauling(unittest.TestCase):
    def test_hauling_them_tires_and_holds_some_hours(self):
        ship = close_hauled()
        ship.fatigue = 0.0
        ship.haul_bowlines()
        self.assertEqual(ship.bowline_time, SAIL["bowline_hours"])
        self.assertGreater(ship.fatigue, 0.0)
        self.assertIn("bowlines taut", ship.notice)

    def test_they_slacken_in_time_and_the_log_says_so(self):
        ship = close_hauled()
        ship.haul_bowlines()
        for _ in range(round(SAIL["bowline_hours"] / 0.25) + 1):
            ship.update(0.25, 0, False, False)
        self.assertEqual(ship.bowline_time, 0.0)
        self.assertIn("slackened", " ".join(ship.said))

    def test_no_bowlines_on_a_raft_or_in_port(self):
        raft = close_hauled(RAFT, crew=0)
        raft.haul_bowlines()
        self.assertEqual(raft.bowline_time, 0.0)
        ship = close_hauled()
        ship.position = ship.chart.ports[0].position
        ship.docked = ship.chart.ports[0]
        ship.haul_bowlines()
        self.assertEqual(ship.bowline_time, 0.0)

    def test_they_are_saved(self):
        ship = close_hauled()
        ship.haul_bowlines()
        restored = save.to_voyage(save.voyage(ship))
        self.assertEqual(restored.bowline_time, ship.bowline_time)


class Pointing(unittest.TestCase):
    def test_close_hauled_she_draws_as_if_further_off_the_wind(self):
        ship = close_hauled(off=50)  # 130 degrees on the point-of-sail scale: barely drawing
        plain = ship.drawing()
        ship.haul_bowlines()
        self.assertGreater(ship.drawing(), plain)
        self.assertAlmostEqual(ship.drawing_point(), 130 - SAIL["bowline_degrees"], places=3)

    def test_off_the_wind_they_change_nothing(self):
        ship = close_hauled(off=150)  # a broad reach
        plain = ship.drawing()
        ship.haul_bowlines()
        self.assertEqual(ship.drawing(), plain)

    def test_a_better_seaman_points_higher_and_longer(self):
        plain, skilled = close_hauled(), close_hauled()
        skilled.officers = [standard("sailing master")]  # seamanship 2
        for ship in (plain, skilled):
            ship.haul_bowlines()
        self.assertAlmostEqual(skilled.bowline_degrees(), SAIL["bowline_degrees"] + 2 * EFFECTS["bowline_degrees"])
        self.assertAlmostEqual(skilled.bowline_time, SAIL["bowline_hours"] + 2 * EFFECTS["bowline_hours"])
        self.assertGreater(skilled.bowline_degrees(), plain.bowline_degrees())

    def test_alone_you_haul_them_half_as_well(self):
        alone = close_hauled(crew=0)
        self.assertAlmostEqual(alone.bowline_degrees(), SAIL["bowline_degrees"] * SAIL["alone_trim"])

    def test_she_makes_more_ground_to_windward(self):
        self.assertGreater(to_windward(True), to_windward(False) * 1.1)

    def test_alone_too(self):
        self.assertGreater(to_windward(True, crew=0), to_windward(False, crew=0))

    def test_working_her_that_hard_teaches_seamanship(self):
        plain, hauled = close_hauled(), close_hauled()
        hauled.haul_bowlines()
        for ship in (plain, hauled):
            ship.update(1.0, 0, False, False)
        gained = hauled.captain.experience.get("seamanship", 0) - plain.captain.experience.get("seamanship", 0)
        self.assertGreater(gained, 0)
        self.assertLessEqual(gained, EXPERIENCE["bowlines"] + 1e-9)


if __name__ == "__main__":
    unittest.main()
