"""The officers' orders ([officers.orders]): plotting the beat for a mark (B, navigation), all hands on deck
(Q, command) and ready about (K, seamanship). Each needs someone aboard with a level in its skill."""
import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from pygame import Vector2

import save
import ui
from officers import EXPERIENCE, standard
from sailing import ORDERS
from tests.test_course import at_sea
from vessels import COG

EASTERLY = Vector2(-1.0, 0)  # the wind from the east: a mark to the east lies dead to windward


def with_officers(*jobs, heading=300):
    ship = at_sea(COG, heading=heading, wind=EASTERLY)
    ship.officers = [standard(job) for job in jobs]
    return ship


def beat(ship, plot, limit=200):
    """Hours to reach a mark twenty tiles dead to windward."""
    ship.set_course(ship.position + Vector2(20, 0))
    if plot:
        ship.plot_beat()
    hours = 0.0
    while ship.course is not None and hours < limit:
        ship.update(0.05, 0, False, False)
        hours += 0.05
    return hours


class PlotTheBeat(unittest.TestCase):
    def test_it_needs_a_navigator_and_a_mark(self):
        plain = with_officers()
        plain.set_course(plain.position + Vector2(20, 0))
        plain.plot_beat()
        self.assertFalse(plain.beating)
        self.assertIn("No one aboard knows navigation", plain.notice)
        ship = with_officers("chief navigator")
        ship.plot_beat()
        self.assertFalse(ship.beating)
        self.assertIn("Set a mark first", ship.notice)

    def test_pressing_it_again_takes_the_beat_back(self):
        ship = with_officers("chief navigator")
        ship.set_course(ship.position + Vector2(20, 0))
        ship.plot_beat()
        self.assertTrue(ship.beating)
        self.assertIn("plots the beat", ship.notice)
        ship.plot_beat()
        self.assertFalse(ship.beating)

    def test_he_tacks_nearer_the_layline_than_the_helmsman(self):
        ship = with_officers("chief navigator")
        self.assertEqual(ship.overstand(), ORDERS["beat_plain"])
        ship.set_course(ship.position + Vector2(20, 0))
        ship.plot_beat()
        self.assertLess(ship.overstand(), ORDERS["beat_overstand"])

    def test_he_brings_her_up_to_a_mark_to_windward_sooner(self):
        # Beating is easier for every helm now that she keeps her way round a turn, so his edge is smaller.
        self.assertLess(beat(with_officers("chief navigator"), True), beat(with_officers(), False) * 0.96)

    def test_he_tacks_her_off_the_coast(self):
        ship = with_officers("chief navigator")
        ship.set_course(ship.position + Vector2(20, 0))
        ship.plot_beat()
        for _ in range(40):  # settle on her tack, with way on
            ship.update(0.05, 0, False, False)
        ship.coast_ahead = lambda distance, heading=None: heading is None  # the coast ahead, open water on the other tack
        ship.beat_tacked = -99.0
        ship.navigate_beat()
        self.assertIsNotNone(ship.tack_to)
        self.assertIn("tacks her off the coast", ship.notice)

    def test_with_no_way_on_or_no_room_he_bears_away_to_gather_way(self):
        ship = with_officers("chief navigator")
        ship.set_course(ship.position + Vector2(20, 0))
        ship.plot_beat()
        ship.update(0.05, 0, False, False)
        ship.velocity.update(0, 0)
        ship.speed = 0.0
        ship.coast_ahead = lambda distance, heading=None: heading is None
        ship.beat_tacked = -99.0
        ship.navigate_beat()
        self.assertIn("bears away from the coast", ship.notice)
        off = abs((ship.tack_to - ship.wind_eye() + 180) % 360 - 180)
        self.assertGreater(off, 180 - ship.best_point() + 30)  # well off the wind, to gather way

    def test_beating_teaches_navigation(self):
        plotted, steered = with_officers("chief navigator"), with_officers("chief navigator")
        for ship in (plotted, steered):
            ship.set_course(ship.position + Vector2(20, 0))
        plotted.plot_beat()
        for ship in (plotted, steered):
            for _ in range(20):
                ship.update(0.05, 0, False, False)
        gained = plotted.officers[0].experience["navigation"] - steered.officers[0].experience["navigation"]
        self.assertAlmostEqual(gained, EXPERIENCE["beat"], delta=0.1)  # an hour's plotting, on top

    def test_letting_the_mark_go_ends_the_beat(self):
        ship = with_officers("chief navigator")
        ship.set_course(ship.position + Vector2(20, 0))
        ship.plot_beat()
        ship.clear_course()
        self.assertFalse(ship.beating)


class ReadyAbout(unittest.TestCase):
    def close_hauled(self, *jobs):
        ship = with_officers(*jobs, heading=0)
        ship.heading = (-(180 - ship.best_point())) % 360
        for _ in range(100):
            ship.update(0.05, 0, False, False)
        return ship

    def test_it_needs_a_seaman(self):
        ship = with_officers()
        ship.captain.experience.clear()
        ship.ready_about()
        self.assertIsNone(ship.tack_to)
        self.assertIn("No one aboard knows seamanship", ship.notice)

    def test_ready_about_works_the_lines_immediately_and_releases_on_override(self):
        from ship_fx import trim_of
        ship = self.close_hauled("boatswain")
        self.assertFalse(trim_of(ship).hauling)
        initial = ship.heading
        ship.ready_about()
        self.assertTrue(trim_of(ship).hauling)
        ship.update(.05, 0, False, False)
        self.assertNotEqual(initial, ship.heading)
        ship.update(.05, 1, False, False)
        self.assertFalse(trim_of(ship).hauling)

    def test_she_comes_onto_the_other_tack(self):
        ship = self.close_hauled("boatswain")
        reach = (ship.heading - ship.wind_eye() + 180) % 360 - 180
        ship.ready_about()
        self.assertAlmostEqual((ship.tack_to - ship.wind_eye() + 180) % 360 - 180, -reach, places=3)
        for _ in range(40):
            ship.update(0.05, 0, False, False)
        self.assertIsNone(ship.tack_to)
        self.assertAlmostEqual((ship.heading - ship.wind_eye() + 180) % 360 - 180, -reach, delta=5)
        self.assertIn("Ready about", " ".join(ship.said))

    def test_a_smart_tack_makes_more_ground_than_one_by_hand(self):
        def ground(smart):
            ship = self.close_hauled("boatswain")
            target = (ship.wind_eye() - ((ship.heading - ship.wind_eye() + 180) % 360 - 180)) % 360
            start = Vector2(ship.position)
            if smart:
                ship.ready_about()
            for _ in range(60):
                error = (target - ship.heading + 180) % 360 - 180
                steer = 0 if smart or abs(error) < 4 else (1 if error > 0 else -1)
                ship.update(0.05, steer, False, False)
            return ship.position.x - start.x
        self.assertGreater(ground(True), ground(False) * 1.15)

    def test_taking_the_helm_ends_it(self):
        ship = self.close_hauled("boatswain")
        ship.ready_about()
        ship.update(0.05, -1, False, False)
        self.assertIsNone(ship.tack_to)

    def test_not_at_anchor(self):
        ship = self.close_hauled("boatswain")
        ship.anchored = True
        ship.ready_about()
        self.assertIsNone(ship.tack_to)


class AllHands(unittest.TestCase):
    def test_it_needs_hands_and_someone_to_command_them(self):
        ship = with_officers()
        ship.captain.experience.clear()
        ship.call_all_hands()
        self.assertEqual(ship.hands_time, 0)
        self.assertIn("command", ship.notice)
        alone = with_officers("first mate")
        alone.crew = 0
        alone.call_all_hands()
        self.assertEqual(alone.hands_time, 0)

    def test_she_is_handled_better_at_a_cost(self):
        ship = with_officers("first mate")
        handling, morale, fatigue = ship.handling(), ship.morale, ship.fatigue
        ship.call_all_hands()
        self.assertGreater(ship.fatigue, fatigue)  # turning them out tires everyone
        self.assertIn("Fatigue +", ship.notice)
        ship.fatigue = fatigue
        self.assertAlmostEqual(ship.handling(), handling * (1 + ship.hands_boost()), places=6)
        self.assertLess(ship.morale, morale)
        self.assertEqual(ship.hands_time, ORDERS["hands_hours"] + ORDERS["hands_hours_level"] * 2)
        fatigue = ship.fatigue
        ship.update(1.0, 0, False, False)
        self.assertGreater(ship.fatigue, fatigue)

    def test_they_stand_down_in_time(self):
        ship = with_officers("first mate")
        ship.call_all_hands()
        for _ in range(round(ship.hands_time / 0.25) + 1):
            ship.update(0.25, 0, False, False)
        self.assertEqual(ship.hands_time, 0)
        self.assertIn("stand down", " ".join(ship.said))


class Fatigue(unittest.TestCase):
    def test_every_order_tires_less_with_a_skilled_hand(self):
        def cost(order, *jobs):
            ship = with_officers(*jobs, heading=0)
            ship.captain.experience.clear()
            ship.set_course(ship.position + Vector2(20, 0))
            ship.fatigue = 0.0
            order(ship)
            return ship.fatigue
        for order, novice, master in ((lambda ship: ship.haul_bowlines(), "first mate", "sailing master"),
                                      (lambda ship: ship.read_water(), "first mate", "sailing master"),
                                      (lambda ship: ship.ready_about(), "first mate", "sailing master"),
                                      (lambda ship: ship.call_all_hands(), "master at arms", "first mate"),
                                      (lambda ship: ship.plot_beat(), "first mate", "chief navigator")):
            weak, strong = cost(order, novice), cost(order, master)
            self.assertGreater(weak, 0)
            self.assertLess(strong, weak)

    def test_never_less_than_a_quarter(self):
        ship = with_officers()
        ship.captain.set_level("seamanship", 5)
        self.assertEqual(ship.skill_fatigue(4.0, "seamanship"), 1.0)

    def test_working_up_to_a_mark_tires_the_crew(self):
        plotted, steered = with_officers("chief navigator"), with_officers("chief navigator")
        for ship in (plotted, steered):
            ship.set_course(ship.position + Vector2(20, 0))
            ship.fatigue = 30.0
        plotted.plot_beat()
        plotted.fatigue = 30.0
        for ship in (plotted, steered):
            for _ in range(20):
                ship.update(0.05, 0, False, False)
        self.assertGreater(plotted.fatigue, steered.fatigue)


class Shown(unittest.TestCase):
    def test_the_rail_offers_the_orders_someone_can_give(self):
        self.assertEqual(ui.orders_key(with_officers("chief navigator", "first mate")), (("B Q K", "Orders"),))
        ship = with_officers()
        ship.captain.experience.clear()
        self.assertEqual(ui.orders_key(ship), ())

    def test_the_orders_are_saved(self):
        ship = with_officers("chief navigator", "first mate")
        ship.set_course(ship.position + Vector2(20, 0))
        ship.plot_beat()
        ship.call_all_hands()
        restored = save.to_voyage(save.voyage(ship))
        self.assertEqual((restored.beating, restored.hands_time), (True, ship.hands_time))


if __name__ == "__main__":
    unittest.main()
