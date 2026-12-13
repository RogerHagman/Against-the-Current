"""Surface appearance follows the same fetch as the helm."""
import unittest

import numpy as np
import pygame
from pygame import Vector2

import seaway
from sailing import Chart
from seas import NORTH_SEA
from terrain import FINE
from town import CELL
from waves import BORDER, WaveField, exposure


class Waves(unittest.TestCase):
    def setUp(self):
        rows = ['~'*80 for _ in range(40)]
        rows[10] = '~'*25 + '.'*30 + '~'*25
        self.chart = Chart(tuple(rows), (), (21, 21), NORTH_SEA)
        self.field = WaveField(self.chart)

    def test_tile_centres_agree_with_game_including_shelter_and_ocean_edges(self):
        for direction in (Vector2(0, -1), Vector2(1, 0), Vector2(-1, -2).normalize()):
            share, ocean = exposure(self.chart, self.field.land, 0, 0, 80, 40, direction, 30)
            for x in range(0, 80, 3):
                for y in range(0, 40, 3):
                    length, swell = seaway.fetch(self.chart, Vector2(x+.5, y+.5), direction, 30)
                    self.assertAlmostEqual(share[y, x], seaway.height(1, length, 30, False))
                    self.assertEqual(bool(ocean[y, x]), swell)

    def test_storm_has_more_breaking_water_and_heave_than_gale(self):
        for cell in (FINE, CELL):
            def render(speed):
                return self.field.render((0, 0), (140, 70), cell, (0, speed), 4)
            calm, gale, storm = map(render, (0, 2.2, 3))
            self.assertFalse(calm.heights.any())
            self.assertGreater(storm.heights.std(), gale.heights.std())
            self.assertGreater((storm.pixels > 0xA00000).sum(), (gale.pixels > 0xA00000).sum())

    def test_camera_scroll_and_zoom_keep_the_same_wave_at_a_world_point(self):
        def patch(x, cell, time=7):
            return self.field.render((x*cell, 0), (cell*8, cell*6), cell, (0, 2.3), time)
        first = patch(0, FINE)
        moved = patch(1, FINE)
        np.testing.assert_array_equal(first.pixels[:, FINE:], moved.pixels[:, :-FINE])
        close = patch(0, CELL)
        self.assertAlmostEqual(first.heights[BORDER+FINE, BORDER+FINE], close.heights[BORDER+CELL, BORDER+CELL])
        self.assertFalse(np.array_equal(first.pixels, patch(0, FINE, 8).pixels))

    def test_fast_scroll_keeps_the_overlap_while_the_worker_catches_up(self):
        size = (96, 72)
        origin = (180, 90)
        art = pygame.Surface(size)
        deep = self.chart.sea.water['deep'][0]
        self.field.patch = self.field.render(origin, size, CELL, (0, 2), 1)
        art.fill(deep)
        self.field.paint(art, origin, CELL)
        first = pygame.surfarray.array2d(art)
        for dx, dy in ((0, BORDER+9), (-BORDER-2, 0), (BORDER+4, -BORDER-3)):
            with self.subTest(dx=dx, dy=dy):
                art.fill(deep)
                self.field.paint(art, (origin[0]+dx, origin[1]+dy), CELL)
                after = pygame.surfarray.array2d(art)
                self.assertFalse((after == art.map_rgb(deep)).any())
                overlap = art.get_rect().clip(art.get_rect().move(dx, dy))
                x, y, w, h = overlap
                np.testing.assert_array_equal(first[x:x+w, y:y+h],
                                              after[x-dx:x-dx+w, y-dy:y-dy+h])
        art.fill(deep)
        self.field.paint(art, (origin[0]+300, origin[1]), CELL)
        np.testing.assert_array_equal(pygame.surfarray.array2d(art), art.map_rgb(deep))

    def test_only_deep_water_changes_and_a_stale_zoom_is_ignored(self):
        sea = self.chart.sea.water
        colours = [*sea['deep'], *sea['flat'], *sea['beach'], sea['surf'], sea['detail']]
        art = pygame.Surface((len(colours), 30))
        for x, colour in enumerate(colours):
            art.fill(colour, (x, 0, 1, 30))
        before = pygame.surfarray.array2d(art)
        self.field.update((0, 0), art.get_size(), CELL, (0, 2), 1)
        self.field.pending.result(timeout=5)
        self.field.update((0, 0), art.get_size(), CELL, (0, 2), 1)
        self.field.paint(art, (0, 0), FINE)
        np.testing.assert_array_equal(before, pygame.surfarray.array2d(art))
        self.field.paint(art, (0, 0), CELL)
        after = pygame.surfarray.array2d(art)
        bands = len(sea['deep'])
        self.assertTrue((before[:bands] != after[:bands]).any(axis=1).all())
        np.testing.assert_array_equal(before[bands:], after[bands:])

    def test_chart_motion_fades_near_an_island_on_the_exposed_side(self):
        # The wind blows south onto the island in row 10. Shelter alone
        # cannot explain smoother water on the north side.
        def sample(t):
            patch = self.field.render((30*FINE, 0), (18*FINE, 10*FINE), FINE, (0, 2.5), t)
            return (patch.pixels[BORDER:-BORDER, BORDER:-BORDER] & 255).astype(float)

        change = abs(sample(1) - sample(2))
        self.assertGreater(change[:3*FINE].mean(), 2)
        self.assertLess(change[-FINE:].mean(), .35 * change[:3*FINE].mean())

    def test_veering_wind_does_not_spin_chart_around_the_camera(self):
        def sample(offset):
            field = WaveField(self.chart)
            field.render(offset, (180, 90), FINE, (0, 2), 1)
            return field.render(offset, (180, 90), FINE, (.3, 2), 2).pixels

        a, b = sample((0, 0)), sample((10*FINE, 0))
        np.testing.assert_array_equal(a[:, 10*FINE:], b[:, :-10*FINE])
