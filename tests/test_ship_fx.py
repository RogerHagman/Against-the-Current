"""The rig as the art shows it (reefed, furled, heeling, straining, luffing, dismasted), and what happens to it."""
import unittest

import pygame
from pygame import Vector2

import ship_fx
from sailing import MAX_HULL
from ship_fx import ShipFx, trim_of
from ships import FLUTTER_FRAMES, FULL_SAIL, FURLED, Trim, brace_for, rig_turn, swing_for, trimmed
from shipyard import SHIPYARD, art
from tests.test_weather import OPEN_SEA, at_sea
from vessels import COG, SAIL_SPREAD
from weather import GALE

FRAME = 1 / 30


def sail_area(model):
    """The area of a model's sail cloth, as seen from abeam."""
    total = 0.0
    for points, _, layer, _ in model.faces:
        if layer == "sail":
            a, b, c = points[0], points[1], points[2]
            total += abs((b - a).cross(c - a).y) / 2 * (2 if len(points) == 4 else 1)
    return total


def built(key, trim, wind=90.0):
    with trimmed(trim):
        return SHIPYARD[key].build(wind)


def tallest_mast(model):
    return max(head.z for _, head in model.masts)


def under_way(vessel=COG, wind=Vector2(0, 1.2), heading=0):
    ship = at_sea(vessel)
    ship.chart, ship.position, ship.heading = OPEN_SEA, Vector2(21, 21), heading  # the open Atlantic
    ship.charted |= {port.name for port in OPEN_SEA.ports}  # so no landfall is sighted over what a test reads
    ship.set_wind(wind)
    return ship


def run(fx, ship, seconds, step=FRAME):
    """Sail on, the effects following her frame by frame."""
    for _ in range(round(seconds / step)):
        ship.update(step, 0, False, False)
        fx.update(ship, step, art(ship.vessel.key))


class TrimArt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.display.set_mode((1, 1))

    def test_every_ship_draws_in_every_trim(self):
        trims = (FULL_SAIL, Trim(0.5), FURLED, Trim(1.0, strained=True, heel=12), Trim(1.0, luffing=True, heel=0),
                 Trim(0.25, dismasted=True), Trim(0.75, heel=-18))
        wind = Vector2(0.3, 1)
        for key in SHIPYARD:
            ship = art(key)
            for trim in trims:
                for frame in range(3):
                    image, _ = ship.sprite(20, wind, frame, trim=trim)
                    self.assertGreater(image.get_width(), 0, (key, trim))
            image, _ = ship.falling(20, wind, Trim(0.75), 48)
            self.assertGreater(image.get_bounding_rect().width, 0, key)

    def test_reefing_shortens_the_sail_and_furling_takes_it_all_in(self):
        for key in ("cog", "caravel", "junk", "jalba"):
            areas = [sail_area(built(key, Trim(spread))) for spread in (1.0, 0.75, 0.5, 0.25)]
            self.assertEqual(areas, sorted(areas, reverse=True), key)
            self.assertLess(areas[-1], areas[0] * 0.5, key)
            self.assertEqual(sail_area(built(key, FURLED)), 0, key)

    def test_a_dismasted_ship_shows_a_stump_and_a_scrap_of_sail(self):
        for key in SHIPYARD:
            whole, broken = built(key, FULL_SAIL), built(key, Trim(0.25, dismasted=True))
            self.assertLess(tallest_mast(broken), tallest_mast(whole) * 0.6, key)
            self.assertLess(sail_area(broken), sail_area(whole) * 0.4, key)
            self.assertGreater(sail_area(broken), 0, key)

    def test_a_straining_sail_bellies_and_a_luffing_one_shivers(self):
        from ships import sail_fill
        self.assertGreater(sail_fill(Trim(strained=True), 0)(0.5, 0.5), sail_fill(FULL_SAIL, 0)(0.5, 0.5))

        def centre(trim):
            with trimmed(trim):
                sail = [point for points, _, layer, _ in SHIPYARD["cog"].build(150).faces if layer == "sail"
                        for point in points]
            return sum((Vector2(point.x, point.y) for point in sail), Vector2()) / len(sail)

        self.assertGreater(centre(Trim(strained=True)).distance_to(centre(FULL_SAIL)), 0.3)
        frames = []
        for frame in range(3):
            with trimmed(Trim(luffing=True), frame):
                frames.append([point.y for points, _, layer, _ in SHIPYARD["cog"].build(150).faces
                               if layer == "sail" for point in points])
        self.assertNotEqual(frames[0], frames[1])

    def test_sails_move_at_every_setting_with_the_head_fixed_to_the_yard(self):
        for key in SHIPYARD:
            for spread in SAIL_SPREAD:
                frames = []
                for frame in (0, 2, FLUTTER_FRAMES):
                    with trimmed(Trim(spread), frame):
                        model = SHIPYARD[key].build(100)
                    frames.append([points for points, _, layer, _ in model.faces if layer == "sail"])
                self.assertEqual(frames[0][0][:2], frames[1][0][:2], key)
                self.assertNotEqual(frames[0], frames[1], (key, spread))
                self.assertEqual(frames[0], frames[2], key)

    def test_the_yard_turns_continuously_through_edge_on(self):
        rig = next(rig for _, _, layer, rig in built("cog", FULL_SAIL, 0).faces if layer == "sail")
        self.assertAlmostEqual(rig_turn(rig, -0.001)[1], rig_turn(rig, 0.001)[1], places=4)

    def test_yards_pass_through_centre_when_changing_tack(self):
        for turn, crossing in ((brace_for, 180), (swing_for, 0), (swing_for, 180)):
            self.assertEqual(turn(crossing), 0)
            self.assertAlmostEqual(turn(crossing - 11.25), -turn(crossing + 11.25))
            self.assertLess(abs(turn(crossing + 11.25)), 25)

    def test_the_deck_watch_works_a_line_on_each_sailing_ship(self):
        for key in SHIPYARD:
            if key == "raft":
                continue
            poses = set()
            for frame in range(FLUTTER_FRAMES):
                with trimmed(Trim(bowlines=True, hauling=True), frame):
                    model = SHIPYARD[key].build(110)
                self.assertIsNotNone(model.lead, key)
                self.assertTrue(any(end == model.lead for _, end, _ in model.lines), key)
                poses.update(pose for _, pose, _, _ in model.figures)
            self.assertTrue({"haul", "pull", "brace"} <= poses, key)

    def test_the_cache_keeps_each_trim_apart(self):
        ship = art("cog")
        wind = Vector2(0, 1)
        full, _ = ship.sprite(0, wind, 0)
        import ships
        ships.next_frame()
        reefed, _ = ship.sprite(0, wind, 0, trim=Trim(0.5))
        self.assertIsNot(full, reefed)
        self.assertIs(ship.sprite(0, wind, 0)[0], full)

    def test_a_long_voyage_through_every_trim_keeps_only_so_many_images(self):
        import ships
        ship, wind, keep = art("balinger"), Vector2(0, 1), ships.MOST_TRIMMED
        ships.MOST_TRIMMED = 5
        try:
            ship.sprite(0, wind, 0)
            for heel in range(0, 30, 3):
                ships.next_frame()
                ship.sprite(0, wind, 0, flag="france", trim=Trim(heel=heel))
            trimmed = [key for key in ship.cache if key[3] != FULL_SAIL]
            self.assertEqual(len(trimmed), 5)
            self.assertIn((*ship.steps(0, wind)[::2], 0, FULL_SAIL), ship.cache)  # full sail is never let go
            self.assertLessEqual(len(ship.flown), 6)
        finally:
            ships.MOST_TRIMMED = keep

    def test_her_heel_leans_her_rig_to_leeward(self):
        from ships import render
        ship = art("cog")
        step = ship.steps(0, Vector2(0, 1))
        upright, _ = render(ship.build(step[2], FULL_SAIL, 0), step[1])
        heeled, _ = render(ship.build(step[2], Trim(heel=18), 0), step[1], heel=ship.heel(Trim(heel=18), step[2]))
        self.assertNotEqual(upright.get_bounding_rect().size, heeled.get_bounding_rect().size)


class TrimOfTheVoyage(unittest.TestCase):
    def test_sails_are_furled_in_port_and_at_anchor(self):
        ship = under_way()
        self.assertGreater(trim_of(ship).spread, 0)
        ship.toggle_anchor()
        self.assertEqual(trim_of(ship).spread, 0)
        ship.toggle_anchor()
        ship.docked = ship.chart.ports[0]
        self.assertEqual(trim_of(ship).spread, 0)

    def test_bowlines_hold_after_the_crew_finish_hauling(self):
        ship = under_way()
        ship.haul_bowlines()
        self.assertTrue(trim_of(ship).hauling)
        ship.bowline_time = 1
        self.assertFalse(trim_of(ship).hauling)
        self.assertTrue(trim_of(ship).bowlines)
        ship.bowline_time = 0
        self.assertFalse(trim_of(ship).bowlines)

    def test_the_art_follows_the_crew_reefing(self):
        ship = under_way()
        ship.trim(-1)
        ship.trim(-1)
        self.assertTrue(trim_of(ship).hauling)
        spreads = []
        for _ in range(60):
            ship.update(FRAME, 0, False, False)
            spreads.append(trim_of(ship).spread)
        self.assertFalse(trim_of(ship).hauling)
        self.assertEqual(spreads[-1], SAIL_SPREAD[1])
        self.assertGreater(len(set(spreads)), 2)  # it shortens step by step as the crew takes in the reefs

    def test_she_heels_as_the_wind_presses_her(self):
        light, fresh = under_way(wind=Vector2(0, 0.6)), under_way(wind=Vector2(0, 1.5))
        self.assertLess(trim_of(light).heel, trim_of(fresh).heel)
        self.assertLessEqual(trim_of(under_way(wind=Vector2(0, 2.4))).heel, ship_fx.MOST_HEEL)

    def test_head_to_wind_her_sails_shiver_and_she_stands_upright(self):
        ship = under_way(wind=Vector2(-1.2, 0), heading=0)  # the wind dead ahead
        trim = trim_of(ship)
        self.assertTrue(trim.luffing)
        self.assertEqual(trim.heel, 0)

    def test_a_straining_rig_and_a_lost_mast_show(self):
        ship = under_way()
        ship.strain = 35
        self.assertTrue(trim_of(ship).strained)
        ship.dismasted = True
        trim = trim_of(ship)
        self.assertTrue(trim.dismasted)
        self.assertEqual(trim.heel, 0)


class WhatHappensToTheRig(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.display.set_mode((1, 1))

    def test_the_mast_topples_into_the_sea_and_leaves_wreckage(self):
        fx, ship = ShipFx(seed=1), under_way(wind=Vector2(0, GALE + 0.2))
        run(fx, ship, 0.2)
        ship.strain = 99.99
        run(fx, ship, FRAME * 2)
        self.assertTrue(ship.dismasted)
        self.assertIsNotNone(fx.topple)
        self.assertFalse(fx.topple[0].dismasted)  # the rig that falls is the one she had
        angles = []
        while fx.topple:
            angles.append(fx.fall_angle())
            canvas = pygame.Surface((400, 300), pygame.SRCALPHA)
            fx.draw(canvas, (200, 200), art("cog"), ship.heading, ship.wind, 1.0)
            run(fx, ship, FRAME)
        self.assertEqual(angles, sorted(angles))
        self.assertEqual(angles[0], 0)  # it hangs a moment before it goes
        self.assertGreaterEqual(angles[-1], 80)
        self.assertTrue(any(bit.floats for bit in fx.bits))  # wreckage drifting astern

    def test_a_split_sail_blows_away_downwind(self):
        fx, ship = ShipFx(seed=2), under_way(wind=Vector2(0, 1.8))
        run(fx, ship, 0.2)
        ship.strain = 99.99
        run(fx, ship, FRAME * 2)
        self.assertIn("sail splits", ship.notice)
        cloth = [bit for bit in fx.bits if bit.flutter]
        self.assertGreater(len(cloth), 5)
        start = sum((bit.pos for bit in cloth), Vector2()) / len(cloth)
        run(fx, ship, 0.4)
        moved = sum((bit.pos for bit in cloth), Vector2()) / len(cloth) - start
        self.assertGreater(moved.y, 0)  # the wind blows south, down the screen

    def test_a_shore_strike_jolts_her_and_the_anchor_splashes(self):
        fx, ship = ShipFx(seed=3), under_way()
        run(fx, ship, 0.1)
        self.assertEqual(fx.shake, 0)
        ship.hull = MAX_HULL - 10
        run(fx, ship, FRAME)
        self.assertTrue(fx.jolt > 0 and fx.bits)
        shakes = set()
        for _ in range(6):
            run(fx, ship, FRAME)
            shakes.add(fx.shake)
        self.assertGreater(len(shakes), 1)
        run(fx, ship, 1.5)
        fx.bits.clear()
        ship.toggle_anchor()
        run(fx, ship, FRAME)
        self.assertGreater(len(fx.bits), 5)

    def test_a_straining_rig_shudders(self):
        fx, ship = ShipFx(seed=4), under_way()
        ship.strain = 40
        shakes = set()
        for _ in range(10):
            ship.strain = 40
            run(fx, ship, FRAME)
            shakes.add(fx.shake)
        self.assertGreater(len(shakes), 1)

    def test_a_save_taken_up_dismasted_plays_nothing(self):
        fx, ship = ShipFx(seed=5), under_way()
        run(fx, ship, 0.1)
        loaded = under_way()
        loaded.dismasted = True
        run(fx, loaded, 0.2)
        self.assertIsNone(fx.topple)
        self.assertTrue(fx.trim.dismasted)

    def test_pressed_hard_she_throws_spray_over_the_bow(self):
        fx, ship = ShipFx(seed=6), under_way(wind=Vector2(0, 1.5))
        for _ in range(90):
            ship.velocity.update(ship.vessel.full_way, 0)
            run(fx, ship, FRAME)
        self.assertTrue(any(bit.colour == ship_fx.SPRAY for bit in fx.bits))
        calm, idle = ShipFx(seed=7), under_way(wind=Vector2(0, 0.5))
        for _ in range(90):
            idle.velocity.update(idle.vessel.full_way, 0)
            run(calm, idle, FRAME)
        self.assertFalse(calm.bits)


if __name__ == "__main__":
    unittest.main()
