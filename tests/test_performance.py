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
