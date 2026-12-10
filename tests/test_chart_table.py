"""The chart table (M): laying a course with the instruments, and the reward for one well laid."""
import os
import unittest
from random import Random

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame
from pygame import Vector2

import chart_table
import ui
from chart_table import ChartTable, beat, bearing_of, point_name, snapped
from sailing import Voyage, chart_for
from seas import RED_SEA
from terrain import TILE, Camera


class Instruments(unittest.TestCase):
    def test_bearings_and_points(self):
        self.assertAlmostEqual(bearing_of(Vector2(0, -1)), 0)
        self.assertAlmostEqual(bearing_of(Vector2(1, 0)), 90)
        self.assertEqual(point_name(45), "NE")
        self.assertEqual(point_name(11.25), "NbE")

    def test_a_leg_near_a_rhumb_line_is_laid_along_it(self):
        start = Vector2(10, 10)
        spot, wind = snapped(start, start + Vector2(10, -9.6))  # a hair off north-east
        self.assertEqual(wind, 4)
        self.assertAlmostEqual(bearing_of(spot - start), 45, places=4)
        self.assertAlmostEqual(spot.distance_to(start), Vector2(10, -9.6).length(), places=4)
        spot, wind = snapped(start, start + chart_table.along_bearing(50.6) * 10)  # between the winds: left as drawn
        self.assertIsNone(wind)

    def test_the_marteloio_makes_good_a_leg_into_the_wind(self):
        # Wind's eye due east (game heading 0), close-hauled 45 off: a leg due east needs two equal boards.
        boards = beat(Vector2(), Vector2(10, 0), 0, 45)
        (u1, a), (u2, b) = boards
        made = u1 * a + u2 * b
        self.assertAlmostEqual(made.x, 10, places=6)
        self.assertAlmostEqual(made.y, 0, places=6)
        self.assertAlmostEqual(a, b, places=6)
        self.assertGreater(a + b, 10)
        self.assertIsNone(beat(Vector2(), Vector2(-10, 0), 0, 45))  # running free: no boards


class AtTheTable(unittest.TestCase):
    def setUp(self):
        pygame.init()
        self.chart = chart_for(RED_SEA)
        self.voyage = Voyage(self.chart, Random(1))
        from vessels import VESSELS
        self.voyage.vessel = VESSELS["cog"]  # a decked ship, with a cabin and its chart table
        jeddah = next(port for port in self.chart.ports if port.name == "Jeddah")
        self.voyage.position = Vector2(jeddah.position) + (-3, 0)
        self.voyage.docked = None
        cols, rows = self.chart.size
        self.camera = Camera((cols * TILE, rows * TILE), (1200, 800), RED_SEA.bounds)
        self.overview = pygame.Surface((cols * TILE // 10, rows * TILE // 10))
        self.rect = pygame.Rect(0, 0, 2000, 1100)
        self.table = ChartTable()
        self.table.room = "table"

    def point_of(self, tile):
        _, area, scale = self.table.layout(self.rect, self.overview, self.camera)
        return tuple(self.table.to_canvas(tile, area, scale))

    def test_clicks_lay_marks_and_a_right_click_takes_the_last_up(self):
        voyage, table = self.voyage, self.table
        suakin = next(port for port in self.chart.ports if port.name == "Suakin")
        for target in (Vector2(voyage.position) + (-2, 4), Vector2(suakin.position) + (3, 0)):
            table.click(voyage, self.point_of(target), self.rect, self.overview, self.camera)
        self.assertIsNotNone(voyage.course)
        self.assertEqual(len(voyage.route), 1)
        self.assertIsNotNone(table.plan)
        table.click(voyage, (0, 0), self.rect, self.overview, self.camera, back=True)
        self.assertEqual(voyage.route, [])
        table.click(voyage, (0, 0), self.rect, self.overview, self.camera, back=True)
        self.assertIsNone(voyage.course)
        self.assertIsNone(table.plan)

    def test_a_mark_ashore_is_refused(self):
        inland = next(Vector2(x + 0.5, 40.5) for x in range(self.chart.size[0] - 1, 0, -1)
                      if not self.chart.is_navigable(Vector2(x + 0.5, 40.5)))
        self.table.click(self.voyage, self.point_of(inland), self.rect, self.overview, self.camera)
        self.assertIsNone(self.voyage.course)
        self.assertIn("ashore", self.voyage.notice)

    def test_the_tray_and_keys_pick_the_tool(self):
        table = self.table
        self.assertTrue(table.pick_tool("2"))
        self.assertEqual(table.tool, "dividers")
        table.click(self.voyage, table.tray_rects(self.rect)[0].center, self.rect, self.overview, self.camera)
        self.assertEqual(table.tool, "rule")
        self.assertFalse(table.pick_tool("x"))

    def test_the_dividers_measure_and_lay_no_course(self):
        table = self.table
        table.pick_tool("2")
        table.click(self.voyage, self.point_of(self.voyage.position + (-2, 2)), self.rect, self.overview,
                    self.camera)
        self.assertIsNotNone(table.divider)
        self.assertIsNone(self.voyage.course)

    def test_a_course_sailed_as_reckoned_is_rewarded(self):
        voyage, table = self.voyage, self.table
        table.tick(voyage)
        voyage.crew, voyage.morale = 10, 50.0
        learned = dict(voyage.captain.experience)
        table.click(voyage, self.point_of(voyage.position + (-2, 4)), self.rect, self.overview, self.camera)
        end = table.plan["end"]
        voyage.hours += table.plan["hours"]
        voyage.position = Vector2(end)
        voyage.clear_course("You've reached your mark.")
        table.tick(voyage)
        self.assertIn("Landfall as reckoned", voyage.notice)
        self.assertGreater(voyage.morale, 50.0)
        self.assertGreater(voyage.captain.experience.get("navigation", 0), learned.get("navigation", 0))

    def test_a_slow_passage_is_not_punished(self):
        voyage, table = self.voyage, self.table
        table.tick(voyage)
        voyage.crew, voyage.morale = 10, 50.0
        table.click(voyage, self.point_of(voyage.position + (-2, 4)), self.rect, self.overview, self.camera)
        end = table.plan["end"]
        voyage.hours += table.plan["hours"] * 3
        voyage.position = Vector2(end)
        voyage.clear_course("You've reached your mark.")
        table.tick(voyage)
        self.assertNotIn("Landfall", voyage.notice)
        self.assertEqual(voyage.morale, 50.0)

    def test_the_reckoning_widens_at_sea_and_closes_by_a_port(self):
        voyage, table = self.voyage, self.table
        voyage.position = Vector2(voyage.position) + (-20, 0)
        table.tick(voyage)
        voyage.hours += 10
        table.tick(voyage)
        self.assertGreater(table.doubt(voyage), 1)
        voyage.position = Vector2(self.chart.ports[0].position)
        table.tick(voyage)
        self.assertEqual(table.doubt(voyage), 0)

    def test_a_course_laid_in_port_is_taken_up_on_casting_off(self):
        voyage, table = self.voyage, self.table
        jeddah = next(port for port in self.chart.ports if port.name == "Jeddah")
        voyage.position = Vector2(jeddah.position)
        voyage.docked = jeddah
        table.tick(voyage)
        targets = [Vector2(jeddah.position) + (-5, 3), Vector2(jeddah.position) + (-9, 9)]
        for target in targets:
            table.click(voyage, self.point_of(target), self.rect, self.overview, self.camera)
        self.assertIsNone(voyage.course)
        self.assertEqual(len(table.pending), 2)
        table.click(voyage, (0, 0), self.rect, self.overview, self.camera, back=True)
        self.assertEqual(len(table.pending), 1)
        table.click(voyage, self.point_of(targets[1]), self.rect, self.overview, self.camera)
        voyage.docked = None  # cast off
        table.tick(voyage)
        self.assertEqual(table.pending, [])
        self.assertIsNotNone(voyage.course)
        self.assertEqual(len(voyage.route), 1)
        self.assertIsNotNone(table.plan)
        self.assertIn("chart table", voyage.notice)

    def test_the_cabin_opens_onto_the_table(self):
        table = ChartTable()
        self.assertEqual(table.room, "cabin")
        table.click(self.voyage, self.rect.topleft, self.rect, self.overview, self.camera)
        self.assertEqual(table.room, "cabin")
        corners = table.cabin_table(self.rect)
        middle = (sum(x for x, _ in corners) / 4, sum(y for _, y in corners) / 4)
        table.click(self.voyage, middle, self.rect, self.overview, self.camera)
        self.assertEqual(table.room, "table")
        self.assertIsNone(self.voyage.course)

    def test_finer_ships_have_finer_cabins(self):
        from vessels import VESSELS
        tiers = {key: chart_table.cabin_tier(vessel) for key, vessel in VESSELS.items()}
        self.assertEqual(tiers["balinger"], 0)
        self.assertEqual(tiers["markab"], 3)
        self.assertLess(tiers["caravel"], tiers["cog"])
        self.assertTrue(chart_table.raft(VESSELS["raft"]))
        self.assertTrue(chart_table.open_boat(VESSELS["faering"]))
        self.assertFalse(chart_table.open_boat(VESSELS["cog"]))

    def test_an_open_boat_has_her_own_view_and_chart_board(self):
        from vessels import VESSELS
        self.voyage.vessel = VESSELS["faering"]
        table = ChartTable()
        corners = table.cabin_table(self.rect, self.voyage.vessel)
        self.assertNotEqual(corners, table.cabin_table(self.rect))
        middle = (sum(x for x, _ in corners) / 4, sum(y for _, y in corners) / 4)
        table.click(self.voyage, middle, self.rect, self.overview, self.camera)
        self.assertEqual(table.room, "table")
        self.assertTrue(table.pick_tool("2"))

    def test_a_raft_has_only_the_chart_in_hand(self):
        from vessels import VESSELS
        self.voyage.vessel = VESSELS["raft"]
        table = self.table = ChartTable()
        table.bare = True
        self.assertFalse(table.pick_tool("2"))
        target = Vector2(self.voyage.position) + (-2, 4)
        table.click(self.voyage, self.point_of(target), self.rect, self.overview, self.camera)
        self.assertEqual(table.room, "cabin")  # no cabin to leave: the click laid a mark straight away
        self.assertIsNotNone(self.voyage.course)
        self.assertIsNone(table.plan)  # and no reckoning to be rewarded for

    def test_it_draws(self):
        pygame.display.set_mode((64, 64))
        canvas = pygame.Surface((2560, 1440))
        fonts = ui.load_fonts()
        voyage = self.voyage
        self.table.click(voyage, self.point_of(voyage.position + (-2, 4)), self.rect, self.overview, self.camera)

        class Traffic:
            ships = []
        self.table.room = "cabin"
        self.table.draw(canvas, self.rect, self.overview, voyage, Traffic(), fonts, self.camera, self.rect.center)
        self.table.room = "table"
        voyage.vessel, before = __import__("vessels").VESSELS["raft"], voyage.vessel
        self.table.draw(canvas, self.rect, self.overview, voyage, Traffic(), fonts, self.camera, self.rect.center)
        for key in ("faering", "pescareza", "sunbuq"):
            voyage.vessel = __import__("vessels").VESSELS[key]
            for room in ("cabin", "table"):
                self.table.room = room
                self.table.draw(canvas, self.rect, self.overview, voyage, Traffic(), fonts, self.camera,
                                self.rect.center)
        voyage.vessel = before
        self.table.room = "table"
        for tool in ("1", "2"):
            self.table.pick_tool(tool)
            self.table.draw(canvas, self.rect, self.overview, voyage, Traffic(), fonts, self.camera,
                            self.point_of(voyage.position + (-6, 8)))


if __name__ == "__main__":
    unittest.main()
