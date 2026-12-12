"""Keeping frames short: ship images, close-view painting, the text cache and the benchmark."""
import os
import tempfile
import unittest

import pygame

import ships
import ui
from tests.test_play import Script  # noqa: F401  (sets up the dummy display like the other play tests)


class ShipImages(unittest.TestCase):
    def test_one_new_ship_image_a_frame_and_a_near_one_stands_in(self):
        import shipyard
        art = shipyard.art("cog")
        wind = pygame.Vector2(1, 0)
        ships.next_frame()
        first = art.sprite(30, wind, 0)
        self.assertEqual(len(art.cache), 1)
        # The frame's drawing is spent: a few degrees round, the image already drawn stands in.
        stand_in = art.sprite(34, wind, 0)
        self.assertIs(stand_in, first)
        self.assertEqual(len(art.cache), 1)
        ships.next_frame()
        self.assertIsNot(art.sprite(34, wind, 0), first)  # next frame it is drawn for real
        self.assertEqual(len(art.cache), 2)

    def test_the_portrait_waits_for_a_frame_the_chart_drew_no_ship_but_not_for_ever(self):
        import shipyard
        art = shipyard.art("cog")
        wind = pygame.Vector2(1, 0)
        ships.next_frame()
        shown, _ = art.portrait(15, wind, room=(224, 164))
        heading = 0
        for frame in range(ships.PORTRAIT_PATIENCE):
            ships.next_frame()
            art.sprite(heading, wind, 0)  # the chart turning, a new image each frame
            heading += 12
            ships.next_frame()
            self.assertIs(art.portrait(15, wind, ships.FURLED, room=(224, 164))[0], shown, frame)
            self.assertEqual(ships.renders_left, ships.RENDERS_PER_FRAME)  # the chart's turn this frame
        ships.next_frame()
        art.sprite(heading, wind, 0)
        ships.next_frame()
        self.assertIsNot(art.portrait(15, wind, ships.FURLED, room=(224, 164))[0], shown)  # waited long enough
        ships.next_frame()
        ships.next_frame()  # a quiet frame: a new portrait is drawn at once
        self.assertIsNot(art.portrait(15, wind, ships.FULL_SAIL, room=(224, 164), frame=1)[0], shown)


class ShipPlacing(unittest.TestCase):
    """render() places a ship's points, outlines and normals all at once in numpy; every float must come out as
    the point-by-point arithmetic gave it, so the images stay the same pixel for pixel."""

    def test_points_are_placed_as_one_by_one(self):
        from math import cos, radians, sin
        import shipyard
        from pygame import Vector3
        for key in ("cog", "carrack", "junk", "faering"):
            art = shipyard.art(key)
            model = art.build(5, ships.FULL_SAIL, 1)
            for heading, heel in ((0, 0.0), (90, 0.0), (163.7, 4.0), (271.3, -6.5)):
                turns = {}

                def turn_for(rig):
                    if rig is not None and rig not in turns:
                        turns[rig] = ships.rig_turn(rig, heading)
                    return turns.get(rig)

                runs = [(points, False, turn_for(rig)) for points, _, _, rig in model.faces]
                placed, counts, x, y, z = ships.place_all(runs, None, heading, heel, 0.0)
                ch, sh = cos(radians(heading)), sin(radians(heading))
                hc, hs = cos(radians(heel)), sin(radians(heel))
                for (points, _, turn), run in zip(runs, placed):
                    for point, got in zip(points, run):
                        world = ships.face_viewer(Vector3(point.x * ch - point.y * sh, point.x * sh + point.y * ch,
                                                          point.z), turn)
                        if heel:
                            along, across = world.x * ch + world.y * sh, world.y * ch - world.x * sh
                            across, up = across * hc + world.z * hs, world.z * hc - across * hs
                            world = Vector3(along * ch - across * sh, along * sh + across * ch, up)
                        self.assertEqual(tuple(got), tuple(world), (key, heading))
                faces = [(run, None, None) for run in placed]
                starts = [0]
                for count in counts:
                    starts.append(starts[-1] + count)
                normals = ships.face_normals(faces, starts, x, y, z)
                for run in placed:
                    if len(run) >= 3:
                        self.assertEqual(tuple(normals[id(run)]), tuple(ships.normal_of(run)), key)


class CloseViewPainting(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import close
        import sailing
        import chart_blocks
        from seas import NARROW_SEAS
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((8, 8))
        chart = sailing.load_chart(NARROW_SEAS)
        cls.painted = chart_blocks.Blocks(chart, ui.chart_fonts(ui.load_fonts()))
        cls.chart, cls.close = chart, close

    def test_a_chunk_painted_in_stages_matches_one_painted_at_once(self):
        whole = self.close.CloseView(self.chart, self.painted)
        staged = self.close.CloseView(self.chart, self.painted)
        whole.paint_chunk(6, 4)
        calls = 0
        while (6, 4) not in staged.chunks:
            staged.paint_some([(6, 4)], budget=0.0)  # one stage a call
            calls += 1
        self.assertGreater(calls, 4)
        self.assertEqual(pygame.image.tobytes(whole.chunks[6, 4][0], "RGB"),
                         pygame.image.tobytes(staged.chunks[6, 4][0], "RGB"))

    def test_painting_gives_way_to_a_ship_drawn_before_the_close_view(self):
        """The sidebar's portrait is drawn before the close view: painting waits on it as on the chart's ships,
        though never two frames running."""
        import sailing
        from types import SimpleNamespace
        view = self.close.CloseView(self.chart, self.painted)
        painted = []
        view.paint_some = lambda keys, budget: painted.append(budget)
        view.draw_ships = lambda *args, **kwargs: None
        view.draw_labels = lambda *args, **kwargs: None
        scene = pygame.Surface((300, 200))
        voyage = sailing.Voyage(self.chart)
        traffic = SimpleNamespace(ships=[])
        ships.next_frame()
        ships.renders_left -= 1  # the portrait took this frame's drawing
        view.draw(scene, voyage, traffic, {}, None, 0.0)
        self.assertEqual(painted, [])
        ships.next_frame()
        ships.renders_left -= 1
        view.draw(scene, voyage, traffic, {}, None, 0.0)
        self.assertEqual(len(painted), 1)  # never two frames running
        ships.next_frame()
        view.draw(scene, voyage, traffic, {}, None, 0.0)
        self.assertEqual(len(painted), 2)


    def test_the_scene_is_composed_as_it_was_scaling_only_what_shows(self):
        """composite() scales the art straight into the scene and only the ship layer's busy part: the same
        pixels as scaling all of both up and cropping them."""
        import random
        import shipyard
        view = self.close.CloseView(self.chart, self.painted)
        rng = random.Random(3)
        art = shipyard.art("cog")
        ships_drawn = 0
        for size in ((540, 336), (541, 337), (300, 200)):
            canvas = pygame.Surface((size[0] + 40, size[1] + 30))
            scene = canvas.subsurface(pygame.Rect((20, 10), size))
            vw, vh = view.view_size(scene)
            view.art = pygame.Surface((vw, vh))
            view.big = pygame.Surface((vw * self.close.ART, vh * self.close.ART))
            view.layer = pygame.Surface((size[0] // self.close.SHIP_SCALE + 1, size[1] // self.close.SHIP_SCALE + 1),
                                        pygame.SRCALPHA)
            for _ in range(4):
                pixels = bytes(rng.randrange(256) for _ in range(vw * vh * 3))
                view.art.blit(pygame.image.frombytes(pixels, (vw, vh), "RGB"), (0, 0))
                view.layer.fill((0, 0, 0, 0))
                for _ in range(rng.randrange(4)):
                    point = (rng.uniform(0, view.layer.get_width()), rng.uniform(0, view.layer.get_height()))
                    art.draw(view.layer, point, rng.uniform(0, 360), pygame.Vector2(1, 0.3), 1.0, 0.7, 1)
                ships_drawn += view.layer.get_bounding_rect().width > 0
                canvas.fill((9, 9, 9))
                view.composite(scene)
                composed = pygame.image.tobytes(canvas, "RGB")
                canvas.fill((9, 9, 9))
                pygame.transform.scale(view.art, view.big.get_size(), view.big)  # the old way
                scene.blit(view.big, (0, 0))
                scene.blit(pygame.transform.scale_by(view.layer, self.close.SHIP_SCALE), (0, 0))
                self.assertEqual(composed, pygame.image.tobytes(canvas, "RGB"), size)
        self.assertGreater(ships_drawn, 3)


class MovingWater(unittest.TestCase):
    def test_the_crests_picked_at_once_are_the_ones_the_old_loop_drew(self):
        """WaterMotion.draw picks each block's crests in numpy; the picture is the one crest-by-crest gave."""
        import random
        from math import sin
        import chart_blocks
        import sailing
        from seas import NARROW_SEAS
        from terrain import WaterMotion
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((8, 8))
        chart = sailing.load_chart(NARROW_SEAS)
        blocks = chart_blocks.Blocks(chart, ui.chart_fonts(ui.load_fonts()))
        water = WaterMotion(chart, blocks)
        size, rng, crests_seen = (640, 420), random.Random(7), 0
        for trial in range(40):
            ox = rng.uniform(0, blocks.size[0] - size[0])
            oy = rng.uniform(0, blocks.size[1] - size[1])
            offset = (int(ox), int(oy)) if trial % 2 else (ox, oy)
            elapsed = rng.uniform(0, 3000)
            drawn, expected = pygame.Surface(size), pygame.Surface(size)
            water.draw(drawn, elapsed, pygame.Vector2(), 0, offset)
            # The loop it replaced, crest by crest.
            crests = []
            for x, y, phase, speed in water.in_view(0, offset, size, 16):
                x, y = x - offset[0], y - offset[1]
                if -16 < x < size[0] and -8 < y < size[1]:
                    swell = sin(elapsed * speed * 1.3 + phase)
                    if swell > 0.35:
                        crests.append((water.frames[min(2, int((swell - 0.35) * 4.6))], (x, y)))
            expected.fblits(crests)
            for x, y, phase in water.in_view(1, offset, size, 0):
                x, y = x - offset[0], y - offset[1]
                if 0 <= x < size[0] and 0 <= y < size[1] and sin(elapsed * 2.1 + phase) > 0.55:
                    expected.fill((226, 244, 236), (x, y, 3, 3))
            crests_seen += len(crests)
            self.assertEqual(pygame.image.tobytes(drawn, "RGB"), pygame.image.tobytes(expected, "RGB"), trial)
        self.assertGreater(crests_seen, 100)


class UnderTheChartTable(unittest.TestCase):
    def test_full_track_and_rutter_at_both_zooms_on_the_large_chart(self):
        from statistics import median
        from time import perf_counter
        from types import SimpleNamespace
        from chart_table import ChartTable, MOST_ZOOM, TRACK_HOURS
        from main import frame_rate
        from sailing import Voyage, chart_for
        from seas import NARROW_SEAS
        from terrain import Camera, TILE
        from tests.test_chart_table import narrow_chart_4x
        from vessels import SUNBUQ

        pygame.display.init()
        pygame.display.set_mode((8, 8))
        pygame.font.init()
        fonts = ui.load_fonts()
        chart = narrow_chart_4x()
        voyage = Voyage(chart_for(NARROW_SEAS))
        voyage.chart = chart
        voyage.vessel, voyage.rutter = SUNBUQ, True
        voyage.position = chart.sea.tile(-2.05, 49.72, chart.size)
        table = ChartTable()
        table.room = "table"
        table.tick(voyage)
        table.turn_glass(voyage)
        voyage.hours += TRACK_HOURS
        voyage.position += (24, 0)
        table.tick(voyage)
        self.assertEqual(len(table.glasses), TRACK_HOURS)
        canvas = pygame.Surface((1600, 1000))
        rect = canvas.get_rect()
        camera = Camera(pygame.Vector2(chart.size) * TILE, rect.size, chart.sea.bounds)
        overview = pygame.Surface((1400, 1000))
        traffic = SimpleNamespace(ships=[])

        def draw():
            start = perf_counter()
            table.draw(canvas, rect, overview, voyage, traffic, fonts, camera, None)
            return perf_counter() - start

        budget = 1 / frame_rate()
        for zoom in (1, MOST_ZOOM):
            table.zoom = zoom
            _, area, scale = table.prepare(voyage, rect, overview, camera)
            table.pan = voyage.position * TILE - pygame.Vector2(area.size) / (2 * scale * zoom)
            draw()  # load the paintings before timing redraws
            rebuilds = []
            for _ in range(7):
                table._sheet = None
                rebuilds.append(draw())
            self.assertLess(median(rebuilds), budget, ("rebuild", zoom))
            self.assertLess(median(draw() for _ in range(9)), budget, ("cached", zoom))

    def test_the_sea_under_the_chart_table_is_not_drawn(self):
        """M covers the chart with the chart table: the chart and close view aren't drawn beneath it, in either
        view, and are drawn again once it is put away."""
        import main as game
        from seas import RED_SEA
        from tests.test_play import key
        drawn = []
        real_chart, real_close = game.draw_chart, game.CloseView.draw
        game.draw_chart = lambda *args, **kwargs: drawn.append(("chart", run.frame)) or real_chart(*args, **kwargs)
        game.CloseView.draw = lambda *args, **kwargs: drawn.append(("close", run.frame)) or real_close(*args, **kwargs)
        steps = {4: [key(pygame.K_m)], 10: [key(pygame.K_m)], 14: [key(pygame.K_z)], 18: [key(pygame.K_m)],
                 24: [key(pygame.K_m)], 28: []}
        try:
            with Script(steps, start_port=None) as run:
                game.main(RED_SEA)
        finally:
            game.draw_chart, game.CloseView.draw = real_chart, real_close
        frames = {frame for _, frame in drawn}
        self.assertFalse(frames & set(range(5, 10)))  # the table over the chart
        self.assertFalse(frames & set(range(19, 24)))  # and over the close view
        self.assertIn(("chart", 12), drawn)
        self.assertIn(("close", 16), drawn)
        self.assertIn(("close", 26), drawn)


class MerchantRoutes(unittest.TestCase):
    def test_lines_and_tiles_are_judged_as_point_by_point(self):
        """can_sail_between tries a long line's points at once, and open_cell answers open water at once: the
        same answers as is_navigable point by point, so the merchants' routes are the same."""
        import random
        from math import ceil
        import sailing
        from seas import NARROW_SEAS
        chart = sailing.load_chart(NARROW_SEAS)
        width, height = chart.size
        rng = random.Random(11)
        for _ in range(1500):
            start = pygame.Vector2(rng.uniform(-2, width + 2), rng.uniform(-2, height + 2))
            end = start + pygame.Vector2(rng.uniform(-30, 30), rng.uniform(-30, 30))
            steps = max(1, ceil(start.distance_to(end) * 4))
            expected = all(chart.is_navigable(start.lerp(end, step / steps)) for step in range(1, steps + 1))
            self.assertEqual(chart.can_sail_between(start, end), expected, (start, end))
        for _ in range(3000):
            cell = rng.randrange(-2, width + 2), rng.randrange(-2, height + 2)
            self.assertEqual(chart.open_cell(cell), chart.is_navigable(pygame.Vector2(cell) + (0.5, 0.5)), cell)

    def test_a_port_s_search_taken_up_again_finds_the_same_routes(self):
        import sailing
        from seas import RED_SEA
        chart = sailing.load_chart(RED_SEA)
        searches = {}
        for origin in chart.ports[:3]:
            for destination in chart.ports:
                if destination is not origin:
                    self.assertEqual(sailing.port_route(chart, origin, destination, searches),
                                     sailing.port_route(chart, origin, destination))


class TextCache(unittest.TestCase):
    def test_lines_are_rendered_once_and_the_cache_stays_bounded(self):
        pygame.font.init()
        font = ui.load_fonts()["small"]
        first = font.render("Wind from SW", True, (0, 0, 0))
        self.assertIs(font.render("Wind from SW", True, (0, 0, 0)), first)
        self.assertIsNot(font.render("Wind from SW", True, (9, 0, 0)), first)
        for number in range(font.CACHED + 50):
            font.render(str(number), True, (0, 0, 0))
        self.assertLessEqual(len(font.rendered), font.CACHED)


    def test_the_footer_is_fitted_once_for_the_same_keys_and_room(self):
        pygame.font.init()
        font = ui.load_fonts()["small"]
        keys = (("Up / Down", "Shake out / take in a reef"), ("F11", "Full screen"), ("M", "Whole chart"))
        tight = ui.fitted_footer(font, keys, 400)
        self.assertEqual(ui.fit_footer(font, keys, 400), tight)
        measured = []
        real = font.size
        font.size = lambda words: measured.append(words) or real(words)
        try:
            self.assertEqual(ui.fit_footer(font, keys, 400), tight)
            self.assertEqual(measured, [])  # kept from the first time
            self.assertEqual(ui.fit_footer(font, keys, 5000), keys)  # more room is fitted afresh
            self.assertTrue(measured)
        finally:
            del font.size


class CompassDials(unittest.TestCase):
    def test_turned_overlays_are_kept_by_the_whole_degree_and_bounded(self):
        pygame.display.init()
        pygame.display.set_mode((8, 8))
        if not ui.PaintedDials.present():
            self.skipTest("Roger's dial paintings are not here")
        dials = ui.PaintedDials()
        first, place = dials.turned(dials.needle, 40.2, (100, 100))
        self.assertIs(dials.turned(dials.needle, 39.7, (100, 100))[0], first)
        self.assertEqual(pygame.image.tobytes(first, "RGBA"),
                         pygame.image.tobytes(pygame.transform.rotozoom(dials.needle, -40, 1), "RGBA"))
        self.assertEqual(place.center, (100, 100))
        self.assertIs(dials.turned(dials.needle, 360.2, (100, 100))[0], dials.turned(dials.needle, 0, (9, 9))[0])
        for bearing in range(300):
            dials.turned(dials.markers["wind"], bearing, (0, 0))
        self.assertLessEqual(len(dials.turns), dials.TURNS_KEPT)


class Benchmark(unittest.TestCase):
    def test_a_short_headless_benchmark_writes_its_report(self):
        import benchmark
        import main
        real = main.present
        with tempfile.TemporaryDirectory() as folder:
            path = benchmark.run(frames=90, headless=True, folder=folder)
            report = path.read_text()
        self.assertIn("visible hitches", report)
        self.assertIn("Desk.draw", report)
        self.assertIs(main.present, real)  # the timers are taken off again
        self.assertEqual(os.environ["SDL_VIDEODRIVER"], "dummy")


if __name__ == "__main__":
    unittest.main()
