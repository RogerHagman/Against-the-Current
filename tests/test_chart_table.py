"""The chart table (M): laying a course with the instruments, and the reward for one well laid."""
import os
import unittest
from random import Random
from types import SimpleNamespace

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


class CabinShortcuts(unittest.TestCase):
    def test_props_on_every_painting_use_the_fitted_area(self):
        from vessels import VESSELS
        rect = pygame.Rect(73, 132, 1890, 1176)
        area, _ = chart_table.fitted(rect)
        table = ChartTable()
        for vessel in VESSELS.values():
            with self.subTest(vessel=vessel.key):
                if chart_table.open_boat(vessel):
                    spots = {"deck": (.6, .18)}
                    for name, (x, y, w, h) in chart_table.BOAT_OBJECTS[vessel.key].items():
                        spots[name] = x+w/2, y+h/2
                else:
                    spots = {"ledger": (.72, .51), "Log": (.28, .65), "bunk": (.13, .45),
                             "deck": (.53, .2), "chest": (.9, .57), "table": (.5, .56),
                             "attire": (.90, .28)}
                    if chart_table.cabin_tier(vessel) < 3:
                        spots["rations"] = (.14, .17)
                for name, (x, y) in spots.items():
                    point = area.x + x*area.w, area.y + y*area.h
                    self.assertEqual(table.cabin_target(point, rect, vessel)[0], name)
                    result = table.click(SimpleNamespace(vessel=vessel), point, rect, None, None)
                    if name in ("bunk", "chest", "attire"):
                        self.assertEqual((result, table.room, table.preview), (None, "cabin", name))
                        table.click(SimpleNamespace(vessel=vessel), point, rect, None, None)
                        self.assertIsNone(table.preview)
                    else:
                        self.assertEqual(result, None if name == "table" else name)
                    table.enter("cabin")

    def test_bunk_checks_the_officer_roster_without_advancing_time(self):
        from officers import Person
        voyage = Voyage(chart_for(RED_SEA), Random(1))
        hours = voyage.hours
        voyage.officers = [Person("Hans", "bookkeeper")]
        self.assertIn("inn", chart_table.cabin_preview("bunk", voyage))
        voyage.officers.append(Person("Elsa", "first mate"))
        self.assertIn("Elsa", chart_table.cabin_preview("bunk", voyage))
        self.assertEqual(voyage.hours, hours)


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
        self.table.pick_tool("1")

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

    def test_empty_hands_and_putting_down_tools_leave_the_course_alone(self):
        table, voyage = self.table, self.voyage
        point = self.point_of(voyage.position + (-2, 4))
        table.click(voyage, point, self.rect, self.overview, self.camera)
        course = Vector2(voyage.course)
        table.enter("table")
        self.assertIsNone(table.tool)
        for back in (False, True):
            table.click(voyage, point, self.rect, self.overview, self.camera, back=back)
        for index, key in enumerate(("1", "2")):
            table.pick_tool(key)
            if key == "2":
                table.click(voyage, point, self.rect, self.overview, self.camera)
                self.assertIsNotNone(table.divider)
            table.pick_tool(key)
            self.assertEqual((table.tool, table.divider), (None, None))
            table.pick_tool(key)
            table.click(voyage, table.tray_rects(self.rect)[index].center, self.rect, self.overview, self.camera)
            self.assertIsNone(table.tool)
        self.assertEqual(voyage.course, course)
        self.assertEqual(voyage.route, [])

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
        self.assertTrue(chart_table.open_boat(VESSELS["raft"]))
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
        self.table.enter("table")
        for tool in ("1", "2"):
            self.table.pick_tool(tool)
            self.table.draw(canvas, self.rect, self.overview, voyage, Traffic(), fonts, self.camera,
                            self.point_of(voyage.position + (-6, 8)))


class Zoomed(AtTheTable):
    """The wheel's zoom and the middle button's pan: everything on the chart stays where it belongs."""

    def setUp(self):
        super().setUp()
        _, self.area, self.scale = self.table.layout(self.rect, self.overview, self.camera)

    def expected(self, tile, zoom, pan):
        """Where a tile should fall on the canvas, worked out from scratch rather than through the table."""
        k = self.scale * zoom
        return Vector2(self.area.x + (tile[0] * TILE - pan[0]) * k, self.area.y + (tile[1] * TILE - pan[1]) * k)

    def wheel(self, point, steps):
        return self.table.zoom_at(point, steps, self.rect, self.overview, self.camera)

    def test_the_zoom_stops_at_four_times_and_at_the_whole_sea(self):
        table = self.table
        for _ in range(30):
            self.wheel(self.area.center, 1)
        self.assertAlmostEqual(table.zoom, chart_table.MOST_ZOOM)
        for _ in range(30):
            self.wheel(self.area.center, -1)
        self.assertEqual(table.zoom, 1.0)
        self.assertEqual(table.pan, Vector2())
        self.assertFalse(self.wheel(self.rect.topleft, 1))  # off the chart: nothing
        self.assertEqual(table.zoom, 1.0)

    def test_the_spot_under_the_cursor_stays_put(self):
        point = (self.area.x + self.area.width * 0.3, self.area.y + self.area.height * 0.6)
        before = self.table.to_tile(point, self.area, self.scale)
        self.wheel(point, 3)
        self.assertGreater(self.table.zoom, 1.9)
        self.assertLess(self.table.to_tile(point, self.area, self.scale).distance_to(before), 0.05)

    def test_canvas_and_tile_agree_at_any_zoom_and_pan(self):
        table = self.table
        table.zoom, table.pan = 2.5, Vector2(900, 1300)
        table.keep_in(self.area, self.scale)
        pan = Vector2(table.pan)
        for tile in (Vector2(40, 60), Vector2(55.5, 70.25), self.voyage.position):
            point = table.to_canvas(tile, self.area, self.scale)
            self.assertLess(point.distance_to(self.expected(tile, 2.5, pan)), 1e-6)
            if self.area.collidepoint(point):
                self.assertLess(table.to_tile(point, self.area, self.scale).distance_to(tile), 1e-6)

    def test_marks_are_laid_true_when_zoomed_in(self):
        voyage, table = self.voyage, self.table
        suakin = next(port for port in self.chart.ports if port.name == "Suakin")
        targets = (Vector2(voyage.position) + (-2, 4), Vector2(suakin.position) + (3, 0))
        for target in targets:
            self.wheel(tuple(self.expected(target, table.zoom, table.pan)), 30)  # 4x, about the target
            self.assertAlmostEqual(table.zoom, 4.0)
            point = tuple(self.expected(target, table.zoom, table.pan))
            self.assertTrue(self.area.collidepoint(point))
            table.click(voyage, point, self.rect, self.overview, self.camera)
        laid = [Vector2(voyage.course), *map(Vector2, voyage.route)]
        self.assertEqual(len(laid), 2)
        for start, target, mark in zip((voyage.position, laid[0]), targets, laid):
            # Where clicked, or onto the rhumb line through it: SNAP degrees off at most.
            self.assertLess(mark.distance_to(target), start.distance_to(target) * 0.08 + 0.05)
        table.click(voyage, (0, 0), self.rect, self.overview, self.camera, back=True)
        self.assertEqual(voyage.route, [])

    def test_a_click_on_a_spot_panned_out_of_view_lays_nothing(self):
        table = self.table
        hidden = Vector2(self.voyage.position) + (-2, 4)  # open water
        self.wheel(self.area.topleft + Vector2(5, 5), 30)  # 4x on the sea's far corner
        self.assertFalse(self.area.collidepoint(table.to_canvas(hidden, self.area, self.scale)))
        self.assertIsNone(table.to_tile(tuple(table.to_canvas(hidden, self.area, self.scale)), self.area, self.scale))
        table.click(self.voyage, tuple(table.to_canvas(hidden, self.area, self.scale)), self.rect, self.overview,
                    self.camera)
        self.assertIsNone(self.voyage.course)

    def test_the_dividers_read_the_same_at_any_zoom(self):
        table = self.table
        table.pick_tool("2")
        first, second = Vector2(self.voyage.position) + (-2, 2), Vector2(self.voyage.position) + (-30, 30)
        table.click(self.voyage, self.point_of(first), self.rect, self.overview, self.camera)
        hover = table.to_tile(self.point_of(second), self.area, self.scale)
        reading = table.measure(self.voyage, hover)
        self.wheel(self.point_of(second), 30)  # 4x about the second point: the first is off in the margin
        self.assertFalse(self.area.collidepoint(table.to_canvas(table.divider, self.area, self.scale)))
        hover = table.to_tile(tuple(self.expected(second, table.zoom, table.pan)), self.area, self.scale)
        self.assertLess(hover.distance_to(second), 0.05)
        self.assertEqual(table.measure(self.voyage, hover), reading)
        self.assertIn("miles", reading)

    def test_the_pan_keeps_to_the_sea(self):
        table = self.table
        table.start_drag(self.area.center, self.rect, self.overview, self.camera)
        table.drag_to(self.area.center + Vector2(300, 200), self.rect, self.overview, self.camera)
        self.assertEqual(table.pan, Vector2())  # the whole sea: nowhere to pan
        table.end_drag()
        self.wheel(self.area.center, 30)
        self.assertTrue(table.start_drag(self.area.center, self.rect, self.overview, self.camera))
        table.drag_to(self.area.center + Vector2(-5000, -5000), self.rect, self.overview, self.camera)
        # Zoomed in, the sea's edges come to the vellum's edges (the vellum is a little wider than the sea's area).
        world = Vector2(self.area.size) / self.scale
        zoomed = self.scale * table.zoom
        off = (Vector2(table.vellum.topleft) - self.area.topleft) / zoomed
        seen = Vector2(table.vellum.size) / zoomed
        self.assertAlmostEqual(table.pan.x, world.x - seen.x - off.x, places=4)
        self.assertAlmostEqual(table.pan.y, world.y - seen.y - off.y, places=4)
        table.drag_to(self.area.center + Vector2(5000, 5000), self.rect, self.overview, self.camera)
        self.assertAlmostEqual(table.pan.x, -off.x, places=4)
        self.assertAlmostEqual(table.pan.y, -off.y, places=4)
        table.end_drag()
        self.assertIsNone(table.grab)
        self.assertFalse(table.start_drag(self.rect.topleft, self.rect, self.overview, self.camera))

    def test_the_view_opens_on_the_whole_sea(self):
        table = self.table
        self.wheel(self.area.center, 4)
        table.reset_view()
        self.assertEqual((table.zoom, table.pan), (1.0, Vector2()))
        self.wheel(self.area.center, 4)
        table.room = "cabin"
        corners = table.cabin_table(self.rect, self.voyage.vessel)
        table.click(self.voyage, (sum(x for x, _ in corners) / 4, sum(y for _, y in corners) / 4), self.rect,
                    self.overview, self.camera)
        self.assertEqual((table.room, table.zoom), ("table", 1.0))
        table.tick(self.voyage)
        self.wheel(self.area.center, 4)
        table.tick(self.voyage)
        self.assertGreater(table.zoom, 1)  # the same sea: kept
        self.voyage.chart = chart_for(__import__("seas").NARROW_SEAS)
        table.tick(self.voyage)
        self.assertEqual(table.zoom, 1.0)

    def test_the_sheet_shows_the_right_stretch_of_coast(self):
        """A landmark painted on the overview at a known tile, and a rhumb rose, fall where they should zoomed."""
        pygame.display.set_mode((64, 64))
        cols, rows = self.chart.size
        overview = pygame.Surface((cols * TILE // 7, rows * TILE // 7))  # not the vellum's size
        overview.fill((0, 0, 0))
        landmark = Vector2(50, 50)
        at = landmark * TILE * overview.get_width() / (cols * TILE)
        pygame.draw.rect(overview, (255, 0, 0), (int(at.x) - 1, int(at.y) - 1, 3, 3))
        table = self.table
        self.wheel(tuple(self.expected(landmark, 1, (0, 0))) + Vector2(30, -20), 30)
        self.wheel(tuple(self.expected(landmark, table.zoom, table.pan)), -2)
        sheet = table.sheet(self.voyage, overview, self.area, self.scale, None, inked=False)
        spot = self.expected(landmark, table.zoom, table.pan) - table.vellum.topleft  # the sheet is the vellum
        reds = [(x, y) for x in range(int(spot.x) - 30, int(spot.x) + 30) for y in range(int(spot.y) - 30,
                int(spot.y) + 30) if 0 <= x < sheet.get_width() and 0 <= y < sheet.get_height()
                and sheet.get_at((x, y))[0] > 200]
        self.assertTrue(reds)
        middle = Vector2(sum(x for x, _ in reds) / len(reds), sum(y for _, y in reds) / len(reds))
        self.assertLess(middle.distance_to(spot), table.zoom * self.scale * TILE * 0.5 + 2)
        world = Vector2(self.area.size) / self.scale
        centre = self.expected(world / 2 / TILE, table.zoom, table.pan)
        self.assertLess(table.roses(self.area, self.scale)[0].distance_to(centre), 1e-6)

    def test_a_still_view_is_drawn_from_the_cache(self):
        table, built = self.table, []
        build = table.build_sheet
        table.build_sheet = lambda *args: built.append(1) or build(*args)
        self.wheel(self.area.center, 5)
        first = table.sheet(self.voyage, self.overview, self.area, self.scale, None)
        self.assertIs(table.sheet(self.voyage, self.overview, self.area, self.scale, None), first)
        self.assertEqual(len(built), 1)
        table.start_drag(self.area.center, self.rect, self.overview, self.camera)
        table.drag_to(self.area.center + Vector2(40, 0), self.rect, self.overview, self.camera)
        self.assertIsNot(table.sheet(self.voyage, self.overview, self.area, self.scale, None), first)
        self.assertEqual(len(built), 2)

    def test_an_off_screen_rule_stays_small(self):
        pygame.display.set_mode((64, 64))
        table, made = self.table, []
        table.zoom = 4.0
        smoothscale = pygame.transform.smoothscale
        canvas = pygame.Surface(self.rect.size)
        try:
            pygame.transform.smoothscale = lambda image, size: made.append(size) or smoothscale(image, size)
            a, b = self.area.center, Vector2(self.area.center) + (40000, 30000)
            table.draw_straightedge(canvas, Vector2(a), b, self.area)
        finally:
            pygame.transform.smoothscale = smoothscale
        self.assertTrue(made)
        self.assertLess(made[-1][0], Vector2(self.area.size).length() + 400)

    def test_it_draws_zoomed_in_on_every_board(self):
        pygame.display.set_mode((64, 64))
        canvas = pygame.Surface((2560, 1440))
        fonts = ui.load_fonts()
        voyage = self.voyage
        from vessels import VESSELS

        class Traffic:
            ships = []
        self.table.click(voyage, self.point_of(voyage.position + (-2, 4)), self.rect, self.overview, self.camera)
        self.table.click(voyage, self.point_of(voyage.position + (-30, 40)), self.rect, self.overview, self.camera)
        for key in ("cog", "raft", "faering"):
            voyage.vessel = VESSELS[key]
            self.table.enter("table")
            self.wheel(self.point_of(voyage.position), 30)
            for tool in ("1", "2"):
                self.table.pick_tool(tool)
                self.table.draw(canvas, self.rect, self.overview, voyage, Traffic(), fonts, self.camera,
                                self.area.center)
            self.table.click(voyage, self.area.center, self.rect, self.overview, self.camera)  # dividers point
            self.table.draw(canvas, self.rect, self.overview, voyage, Traffic(), fonts, self.camera,
                            (self.area.right - 3, self.area.bottom - 3))
            self.table.draw_bare(canvas, self.rect, self.overview, voyage, Traffic(), fonts, self.camera, None)
            self.table.reset_view()

    def test_the_pricked_track_is_inked_where_the_zoom_and_pan_put_it(self):
        pygame.display.set_mode((64, 64))
        canvas = pygame.Surface(self.rect.size)
        fonts = ui.load_fonts()
        voyage, table = self.voyage, self.table

        class Traffic:
            ships = []
        pricked = Vector2(voyage.position) + (6, -5)  # away from the ship, the rose's middle and the pin's head
        table.track = [(0, Vector2(pricked)), (1, Vector2(voyage.position))]
        table.room = "table"
        self.wheel(self.point_of(pricked), 6)
        table.start_drag(self.area.center, self.rect, self.overview, self.camera)
        table.drag_to(self.area.center + Vector2(30, -20), self.rect, self.overview, self.camera)
        table.end_drag()
        self.assertGreater(table.zoom, 1.5)
        at = self.expected(pricked, table.zoom, table.pan)
        self.assertTrue(self.area.collidepoint(at))
        track = table.track
        table.track = []
        table.draw(canvas, self.rect, self.overview, voyage, Traffic(), fonts, self.camera, None)
        bare = canvas.copy()
        table.track = track
        table.draw(canvas, self.rect, self.overview, voyage, Traffic(), fonts, self.camera, None)

        def inked(centre):
            """Pixels within a prick's reach of a point that the track changed, and how many are its ink."""
            changed = ink = 0
            for dx in range(-4, 5):
                for dy in range(-4, 5):
                    point = (round(centre.x) + dx, round(centre.y) + dy)
                    if canvas.get_at(point) != bare.get_at(point):
                        changed += 1
                        ink += tuple(canvas.get_at(point))[:3] == tuple(ui.INK)[:3]
            return changed, ink
        changed, ink = inked(at)
        self.assertGreater(ink, 4)  # the prick, inked where the zoom and pan put it
        self.assertEqual(inked(at + Vector2(20, 20))[0], 0)  # and not a little off it

    def test_the_wheel_mid_drag_takes_the_hold_afresh(self):
        table, here = self.table, Vector2(self.area.center)
        table.room = "table"
        self.wheel(here, 6)
        table.start_drag(here, self.rect, self.overview, self.camera)
        self.wheel(here, 3)  # the wheel turned with the middle button still down
        pan = Vector2(table.pan)
        table.drag_to(here, self.rect, self.overview, self.camera)  # no move yet: the chart doesn't jump
        self.assertEqual(table.pan, pan)

    def test_the_dividers_reading_stays_on_the_vellum(self):
        pygame.display.set_mode((64, 64))
        fonts = ui.load_fonts()
        voyage, table = self.voyage, self.table

        class Canvas(pygame.Surface):
            def blit(self, source, dest, *args, **kwargs):
                if source is label[0]:
                    placed.append(pygame.Rect(dest))
                return super().blit(source, dest, *args, **kwargs)
        label, placed = [None], []
        small = fonts["small"]

        class Small:
            def render(self, text, *args):
                surface = small.render(text, *args)
                if "miles" in text:
                    label[0] = surface
                return surface
        fonts = dict(fonts, small=Small())
        table.room = "table"
        self.wheel(self.area.center, 6)
        table.pick_tool("2")
        top = (self.area.centerx - 40, self.area.top + 3)
        table.click(voyage, top, self.rect, self.overview, self.camera)
        table.draw(Canvas(self.rect.size), self.rect, self.overview, voyage, type("Traffic", (), {"ships": []})(),
                   fonts, self.camera, (self.area.centerx + 40, self.area.top + 3))
        self.assertTrue(placed)
        self.assertTrue(self.area.contains(placed[-1]))

    def test_the_raft_lays_marks_zoomed_in_from_her_own_board(self):
        from vessels import VESSELS
        voyage = self.voyage
        voyage.vessel = VESSELS["raft"]
        table = ChartTable()
        corners = table.cabin_table(self.rect, voyage.vessel)
        table.click(voyage, (sum(x for x, _ in corners) / 4, sum(y for _, y in corners) / 4), self.rect,
                    self.overview, self.camera)
        self.assertEqual(table.room, "table")
        table.pick_tool("1")
        target = Vector2(voyage.position) + (-2, 4)
        table.zoom_at(tuple(self.expected(target, 1, (0, 0))), 30, self.rect, self.overview, self.camera)
        self.assertAlmostEqual(table.zoom, 4.0)
        table.click(voyage, tuple(self.expected(target, table.zoom, table.pan)), self.rect, self.overview,
                    self.camera)
        self.assertIsNotNone(voyage.course)
        self.assertLess(Vector2(voyage.course).distance_to(target), 0.4)


if __name__ == "__main__":
    unittest.main()


class Seamless(unittest.TestCase):
    """The vellum goes on across the reached seas of a world (Roger): marks laid in the next sea, routes that run
    over the seam, and a mark laid on a port that docks her there."""

    def setUp(self):
        from seas import NARROW_SEAS, NORTH_SEA
        from vessels import VESSELS
        pygame.init()
        self.here, self.north = chart_for(NARROW_SEAS), chart_for(NORTH_SEA)
        self.voyage = Voyage(self.here, Random(1))
        self.voyage.vessel = VESSELS["cog"]
        self.voyage.docked = None
        cols, rows = self.here.size
        self.camera = Camera((cols * TILE, rows * TILE), (1200, 800), NARROW_SEAS.bounds)
        self.overview = pygame.Surface((cols * TILE // 10, rows * TILE // 10))
        self.rect = pygame.Rect(0, 0, 2000, 1100)
        self.table = ChartTable()
        self.table.room = "table"
        self.table.pick_tool("1")
        self.reached = [(self.north, None)]
        self.table.neighbours = lambda voyage: self.reached
        self.table.prepare(self.voyage, self.rect, self.overview, self.camera)

    def north_water(self):
        """A tile of open North Sea well beyond the Narrow Seas' chart, as a tile on the Narrow Seas' chart."""
        cols, rows = self.north.size
        for y in range(rows // 4, rows // 2):
            for x in range(cols // 3, cols):
                if self.north.is_navigable(Vector2(x + 0.5, y + 0.5)):
                    lon, lat = self.north.sea.lonlat((x + 0.5, y + 0.5), self.north.size)
                    return self.voyage.sea.tile(lon, lat, self.here.size)
        raise AssertionError("no North Sea water")

    def test_the_next_sea_lies_beyond_the_edge_and_takes_marks(self):
        table, voyage = self.table, self.voyage
        x0, y0, x1, y1 = table.bounds_for(None, None)
        self.assertLess(y0, -50)  # the North Sea lies above the Narrow Seas' chart
        spot = self.north_water()
        self.assertLess(spot.y, 0)
        self.assertTrue(table.water(voyage, spot))
        self.assertIs(table.on_chart(voyage, spot)[0], self.north)
        self.reached = []  # not reached: no chart of it, and no mark laid there
        table.prepare(voyage, self.rect, self.overview, self.camera)
        self.assertIsNone(table.water(voyage, spot))

    def test_the_view_zooms_out_and_pans_over_the_reached_seas(self):
        table = self.table
        _, area, scale = table.prepare(self.voyage, self.rect, self.overview, self.camera)
        self.assertLess(table.least_zoom(area, scale), 1.0)
        table.zoom_at(area.center, -20, self.rect, self.overview, self.camera)
        self.assertAlmostEqual(table.zoom, table.least_zoom(area, scale))
        top = table.to_tile(table.vellum.midtop + Vector2(0, 2), area, scale)
        self.assertLess(top.y, -50)  # zoomed out, the North Sea is on the vellum above
        sheet = table.sheet(self.voyage, self.overview, area, scale, None)
        self.assertEqual(sheet.get_size(), table.vellum.size)

    def test_a_route_runs_over_the_seam_and_on_into_the_next_sea(self):
        voyage = self.voyage
        cols, rows = self.here.size
        mark = self.north_water()
        lon, lat = voyage.sea.lonlat(mark, self.here.size)
        for x in range(cols):  # somewhere along the top edge with water on both sides of the seam
            voyage.chart, voyage.position = self.here, Vector2(x + 0.5, 0.8)
            if not self.here.is_navigable(voyage.position):
                continue
            voyage.set_course(mark)
            if voyage.cross_edge(Vector2(0, -1)):
                break
        else:
            self.fail("no open seam between the Narrow Seas and the North Sea")
        self.assertIs(voyage.chart, self.north)
        self.assertLess(voyage.course.distance_to(self.north.sea.tile(lon, lat, self.north.size)), 1e-6)

    def test_a_mark_laid_on_a_port_docks_her_on_arriving(self):
        table, voyage = self.table, self.voyage
        london = next(port for port in self.here.ports if port.name == "London")
        voyage.position = next(Vector2(london.position) + Vector2(dx, dy) for dx in range(-12, 13) for dy in range(-12, 13)
                               if 6 < Vector2(dx, dy).length() < 12
                               and self.here.is_navigable(Vector2(london.position) + Vector2(dx, dy)))
        _, area, scale = table.prepare(voyage, self.rect, self.overview, self.camera)
        point = table.to_canvas(london.position, area, scale) + Vector2(4, 3)  # a near miss still hooks the port
        table.click(voyage, point, self.rect, self.overview, self.camera)
        self.assertEqual(voyage.bound_for, "London")
        self.assertLess(voyage.course.distance_to(london.position), 2.8)
        self.assertIn("London", voyage.notice)
        voyage.position = Vector2(voyage.course)
        voyage.next_mark()
        self.assertIs(voyage.docked, london)
        self.assertIn("docked", voyage.notice)
        # A mark laid after the port's: the port is no longer the route's end.
        voyage.toggle_dock()
        voyage.set_course(Vector2(voyage.position))
        self.assertIsNone(voyage.bound_for)

    def test_marks_laid_in_port_on_a_port_dock_her_after_casting_off(self):
        table, voyage = self.table, self.voyage
        london, calais = (next(port for port in self.here.ports if port.name == name) for name in ("London", "Calais"))
        voyage.position = Vector2(calais.position)
        voyage.docked = calais
        table.tick(voyage)
        _, area, scale = table.prepare(voyage, self.rect, self.overview, self.camera)
        table.click(voyage, table.to_canvas(london.position, area, scale), self.rect, self.overview, self.camera)
        self.assertEqual(table.pending_port, "London")
        voyage.docked = None
        table.tick(voyage)
        self.assertEqual(voyage.bound_for, "London")
        self.assertIn("docks at London", voyage.notice)


class TheLedgerOnTheDesk(AtTheTable):
    def test_the_book_on_the_desk_opens_the_ledger(self):
        book = self.table.ledger_rect(self.rect, self.voyage.vessel)
        self.assertEqual(self.table.click(self.voyage, book.center, self.rect, self.overview, self.camera), "ledger")
        self.assertIsNone(self.voyage.course)  # no mark laid under it
        _, area, _ = self.table.layout(self.rect, self.overview, self.camera)
        self.assertFalse(book.colliderect(self.table.vellum))


class Sandglass(unittest.TestCase):
    def setUp(self):
        from vessels import VESSELS
        self.voyage = Voyage(chart_for(RED_SEA), Random(1))
        self.voyage.vessel = VESSELS["cog"]
        self.voyage.position = Vector2(self.voyage.chart.ports[0].position) + (18, 0)
        self.voyage.docked = None
        self.voyage.hours = 0
        self.table = ChartTable()
        self.table.tick(self.voyage)

    def test_exact_marks_and_discount_from_the_turn(self):
        voyage, table = self.voyage, self.table
        start = Vector2(voyage.position)
        voyage.hours = 1.25
        voyage.position += (2.5, 0)
        table.tick(voyage)
        per_hour = table.doubt(voyage) / voyage.hours
        table.turn_glass(voyage)
        for hour in (1.3, 2.8, 4.25):
            voyage.hours = hour
            voyage.position = start + (2 * hour, 0)
            table.turn_glass(voyage)  # turning a running glass leaves the reckoning alone
            table.tick(voyage)
        self.assertEqual([hour for hour, _ in table.track], [0, 1, 2, 3, 4])
        self.assertEqual([hour for hour, _ in table.glasses], [1.5, 2.5, 3.5])
        for hour, point in table.glasses + table.track:
            self.assertLess(point.distance_to(start + (2 * hour, 0)), 1e-8)
        self.assertAlmostEqual(table.doubt(voyage), (1.25 + 3 / 2) * per_hour)
        self.assertGreater(table.doubt(voyage), 0)

    def test_fix_dock_and_raft(self):
        from vessels import VESSELS
        voyage, table = self.voyage, self.table
        offshore = Vector2(voyage.position)
        table.turn_glass(voyage)
        voyage.hours += 1
        table.tick(voyage)
        voyage.position = Vector2(voyage.chart.ports[0].position)
        table.tick(voyage)
        table.turn_glass(voyage)
        self.assertIsNone(table.glass_started_at)
        self.assertEqual(table.doubt(voyage), 0)
        voyage.position = offshore
        voyage.hours += chart_table.TRACK_HOURS
        table.tick(voyage)
        self.assertEqual(table.glasses, [])
        table.turn_glass(voyage)
        voyage.hours += 1
        table.tick(voyage)
        self.assertTrue(table.glasses)
        voyage.docked = voyage.chart.ports[0]
        table.tick(voyage)
        table.turn_glass(voyage)
        self.assertIsNone(table.glass_started_at)
        self.assertEqual((table.glasses, table.track), ([], []))
        self.assertEqual(table.doubt(voyage), 0)
        voyage.docked = None
        voyage.vessel = VESSELS["raft"]
        table.turn_glass(voyage)
        self.assertIsNone(table.glass_started_at)

    def test_clicking_the_glass_preserves_the_dividers_point(self):
        voyage, table = self.voyage, self.table
        table.room = "table"
        table.pick_tool("2")
        table.divider = Vector2(32, 18)
        rect = pygame.Rect((0, 0), chart_table.ART_SIZE)
        camera = Camera(Vector2(voyage.chart.size) * TILE, rect.size, voyage.sea.bounds)
        table.click(voyage, chart_table.RESTS["glass"].center, rect, pygame.Surface((8, 8)), camera)
        self.assertEqual(table.glass_started_at, voyage.hours)
        self.assertEqual((table.tool, table.divider), ("dividers", Vector2(32, 18)))

    def test_marks_keep_their_coordinates_across_a_seam(self):
        from seas import NARROW_SEAS, NORTH_SEA
        voyage, table = self.voyage, self.table
        voyage.chart = chart_for(NARROW_SEAS)
        voyage.position = voyage.sea.tile(2, 55, voyage.chart.size)
        table.tick(voyage)
        table.turn_glass(voyage)
        voyage.hours += 1
        table.tick(voyage)
        voyage.chart = chart_for(NORTH_SEA)
        voyage.position = voyage.sea.tile(2, 55, voyage.chart.size)
        table.tick(voyage)
        self.assertEqual(table.glass_started_at, 0)
        self.assertEqual(len(table.glasses), 1)
        self.assertLess(table.glasses[0][1].distance_to(voyage.position), 1e-7)
        voyage.chart = chart_for(RED_SEA)
        table.tick(voyage)
        self.assertIsNone(table.glass_started_at)
        self.assertEqual(table.glasses, [])


def narrow_chart_4x():
    from dataclasses import replace
    from unittest.mock import patch
    import seas
    from sailing import load_chart
    with patch.dict(os.environ, AGAINST_THE_CURRENT_TEST_4X="1"), patch.object(seas, "TEST_4X", True):
        sea = replace(seas.NARROW_SEAS, ports=seas.read_ports()["narrow_seas"])
        return load_chart(seas.traced(sea))


class RutterDangers(unittest.TestCase):
    def setUp(self):
        from seas import NARROW_SEAS
        pygame.font.init()
        self.chart = chart_for(NARROW_SEAS)
        self.voyage = Voyage(self.chart, Random(1))

    def test_the_book_covers_three_races_and_six_shoals_on_both_maps(self):
        voyage = self.voyage
        key = self.chart.sea.key
        self.assertEqual(voyage.rutter_dangers(key), [])
        voyage.rutter = True
        dangers = voyage.rutter_dangers(key)
        self.assertEqual([name for kind, name, *_ in dangers if kind == "race"],
                         ["the Alderney Race", "the Portland Race", "the Raz de Sein"])
        shoals = [(name, lon, lat) for kind, name, lon, lat, _ in dangers if kind == "shoal"]
        self.assertEqual({name for name, *_ in shoals}, {"Goodwin Sands", "the Shambles", "Les Minquiers",
                                                        "Les Écréhou", "the Owers", "the Casquets"})
        self.assertEqual(voyage.rutter_dangers("north_sea"), [])
        for chart in (self.chart, narrow_chart_4x()):
            for name, lon, lat in shoals:
                x, y = map(int, chart.sea.tile(lon, lat, chart.size))
                self.assertTrue(any(chart.rows[y + dy][x + dx] in "~%" for dx in range(-2, 3)
                                    for dy in range(-2, 3)), (name, chart.size))

    def test_goodwin_sands_covers_the_same_water_on_the_large_chart(self):
        voyage = self.voyage
        voyage.rutter = True
        overview = pygame.Surface((800, 600))
        font = ui.load_fonts()["plate_italic_small"]
        patches = []
        for chart in (self.chart, narrow_chart_4x()):
            voyage.chart = chart
            table = ChartTable()
            rect = pygame.Rect((0, 0), chart_table.ART_SIZE)
            camera = Camera(Vector2(chart.size) * TILE, rect.size, chart.sea.bounds)
            _, area, scale = table.prepare(voyage, rect, overview, camera)
            table.zoom = chart_table.MOST_ZOOM
            centre = chart.sea.tile(1.58, 51.25, chart.size)
            table.pan = centre * TILE - Vector2(area.size) / (2 * scale * table.zoom)
            ink = pygame.Surface(table.vellum.size)
            table.ink_dangers(ink, voyage, area, scale, font)
            box = pygame.Rect(0, 0, 31, 31)
            box.center = Vector2(area.center) - table.vellum.topleft
            dots = {(x, y) for x in range(box.width) for y in range(box.height)
                    if ink.get_at((box.x + x, box.y + y))[:3] == chart_table.BLACK_WIND}
            self.assertGreater(len(dots), 12)
            patches.append(dots)
        self.assertEqual(patches[0], patches[1])

    def test_ownership_and_reached_seas_control_the_cached_ink(self):
        from seas import NORTH_SEA
        voyage = self.voyage
        font = ui.load_fonts()["plate_italic_small"]
        for neighbour in (False, True):
            voyage.chart = chart_for(NORTH_SEA) if neighbour else self.chart
            table = ChartTable()
            overview = pygame.Surface((800, 600))
            rect = pygame.Rect((0, 0), chart_table.ART_SIZE)
            camera = Camera(Vector2(voyage.chart.size) * TILE, rect.size, voyage.sea.bounds)
            _, area, scale = table.prepare(voyage, rect, overview, camera)
            tile = voyage.sea.tile(-2.05, 49.72, voyage.chart.size)
            table.zoom = 2
            table.pan = tile * TILE - Vector2(area.size) / (2 * scale * table.zoom)

            def sheet():
                return table.sheet(voyage, overview, area, scale, font)

            voyage.rutter = False
            plain = sheet()
            voyage.rutter = True
            if neighbour:
                self.assertEqual(pygame.image.tobytes(sheet(), "RGB"), pygame.image.tobytes(plain, "RGB"))
                table.neighbours = lambda v: [(self.chart, overview)]
                table.gather(voyage)
                voyage.rutter = False
                plain = sheet()
                voyage.rutter = True
            ink = sheet()
            self.assertIs(sheet(), ink)
            self.assertIsNot(plain, ink)
            mark = pygame.Rect(0, 0, 18, 18)
            mark.center = Vector2(area.center) - table.vellum.topleft

            def patch(surface, box):
                return pygame.image.tobytes(surface.subsurface(box), "RGB")

            self.assertNotEqual(patch(plain, mark), patch(ink, mark))
            self.assertEqual(patch(plain, (0, 0, 20, 20)), patch(ink, (0, 0, 20, 20)))
