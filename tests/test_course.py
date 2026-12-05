"""Steering for a mark set with the mouse (sailing.Voyage.course): the helm takes her there, as near the
wind as she'll sail, until she reaches it or you take the helm."""
import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from pygame import Vector2

import save
from market import SUPPLIES
from sailing import COURSE_REACHED, MOST_MARKS
from tests.test_ship_fx import under_way
from vessels import COG, RAFT, polar

EASTERLY = Vector2(-1.0, 0)  # the wind from the east, blowing west


def at_sea(vessel=COG, heading=0, wind=EASTERLY):
    ship = under_way(vessel, wind, heading=heading)
    for product in SUPPLIES:
        ship.hold.supplies[product] = 50
    ship.crew = vessel.crew_min
    ship.said.clear()
    return ship


def sail(ship, hours, step=0.05):
    for _ in range(round(hours / step)):
        ship.update(step, 0, False, False)


class Route(unittest.TestCase):
    def test_shift_click_lays_the_next_mark(self):
        ship = at_sea()
        first, second = ship.position + Vector2(0, 5), ship.position + Vector2(4, 9)
        ship.set_course(first)
        ship.set_course(second, add=True)
        self.assertEqual((ship.course, ship.route), (first, [second]))
        self.assertIn("Mark 2 laid", ship.notice)

    def test_a_plain_click_starts_a_new_route(self):
        ship = at_sea()
        ship.set_course(ship.position + Vector2(0, 5))
        ship.set_course(ship.position + Vector2(4, 9), add=True)
        fresh = ship.position + Vector2(-3, 3)
        ship.set_course(fresh)
        self.assertEqual((ship.course, ship.route), (fresh, []))

    def test_shift_click_with_no_route_sets_the_first_mark(self):
        ship = at_sea()
        mark = ship.position + Vector2(0, 5)
        ship.set_course(mark, add=True)
        self.assertEqual((ship.course, ship.route), (mark, []))

    def test_she_sails_the_marks_in_turn(self):
        ship = at_sea(heading=90)
        first, second = ship.position + Vector2(0, 3), ship.position + Vector2(0, 6)
        ship.set_course(first)
        ship.set_course(second, add=True)
        for _ in range(4000):
            ship.update(0.05, 0, False, False)
            if ship.course == second:
                break
        self.assertEqual((ship.course, ship.route), (second, []))
        self.assertIn("Steering for the next, the last", " ".join(ship.said))

    def test_a_route_holds_so_many_marks(self):
        ship = at_sea()
        ship.set_course(ship.position + Vector2(0, 1))
        for step in range(MOST_MARKS + 3):
            ship.set_course(ship.position + Vector2(step, 2), add=True)
        self.assertEqual(1 + len(ship.route), MOST_MARKS)

    def test_letting_go_clears_the_whole_route(self):
        ship = at_sea()
        ship.set_course(ship.position + Vector2(0, 5))
        ship.set_course(ship.position + Vector2(4, 9), add=True)
        ship.clear_course()
        self.assertEqual((ship.course, ship.route), (None, []))

    def test_the_route_is_saved(self):
        ship = at_sea()
        ship.set_course(ship.position + Vector2(0, 5))
        ship.set_course(ship.position + Vector2(4, 9), add=True)
        self.assertEqual(save.to_voyage(save.voyage(ship)).route, ship.route)


class Steering(unittest.TestCase):
    def test_the_helm_brings_her_round_for_the_mark(self):
        ship = at_sea(heading=0)  # heading east; the mark lies due south, a beam reach
        ship.set_course(ship.position + Vector2(0, 30))
        self.assertIn("Steering for your mark", ship.notice)
        sail(ship, 2)
        self.assertAlmostEqual(ship.heading, 90, delta=8)

    def test_she_makes_for_it_and_lets_it_go_on_arriving(self):
        ship = at_sea(heading=90)
        mark = ship.position + Vector2(0, 4)
        ship.set_course(mark)
        for _ in range(4000):
            ship.update(0.05, 0, False, False)
            if ship.course is None:
                break
        self.assertIsNone(ship.course)
        self.assertLess(ship.position.distance_to(mark), COURSE_REACHED + 0.5)
        self.assertIn("reached your mark", " ".join(ship.said))

    def test_into_the_wind_she_sails_close_hauled_on_her_tack(self):
        ship = at_sea(heading=330)  # the mark lies dead to windward, east; she is on the tack heading north of it
        ship.set_course(ship.position + Vector2(40, 0))
        sail(ship, 3)
        self.assertAlmostEqual(ship.point_of_sail(), ship.best_point(), delta=6)
        self.assertGreater(ship.heading, 180)  # still north of east: she holds her tack

    def test_close_hauled_is_where_she_makes_most_ground_to_windward(self):
        ship = at_sea()
        best = ship.best_point()
        self.assertTrue(100 <= best <= 125, best)  # a square rig, about 68 degrees off the wind
        self.assertGreater(polar(ship.vessel.rig, best), 0)
        ship.haul_bowlines()
        self.assertGreater(ship.best_point(), best)  # the bowlines taut, she points higher

    def test_taking_the_helm_lets_the_mark_go(self):
        ship = at_sea()
        ship.set_course(ship.position + Vector2(0, 30))
        ship.update(0.05, 1, False, False)
        self.assertIsNone(ship.course)
        self.assertIn("take the helm", ship.notice)

    def test_the_raft_paddles_for_it(self):
        raft = at_sea(RAFT, heading=0, wind=Vector2(0, 0.2))
        raft.crew = 0
        start = Vector2(raft.position)
        raft.set_course(raft.position + Vector2(0, 20))
        sail(raft, 3)
        self.assertGreater(raft.position.y - start.y, 1.0)

    def test_no_mark_alongside_the_quay(self):
        ship = at_sea()
        ship.docked = ship.chart.ports[0]
        ship.set_course(ship.position + Vector2(5, 5))
        self.assertIsNone(ship.course)

    def test_the_mark_is_saved(self):
        ship = at_sea()
        self.assertIsNone(save.to_voyage(save.voyage(ship)).course)
        ship.set_course(ship.position + Vector2(3, 4))
        self.assertEqual(save.to_voyage(save.voyage(ship)).course, ship.course)


if __name__ == "__main__":
    unittest.main()
