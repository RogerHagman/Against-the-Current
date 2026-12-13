"""Both sailing views must agree on water colour, including port approaches."""
import unittest
from unittest.mock import patch

import numpy as np
import pygame

from gamedata import load
from sailing import Chart, Port
from seas import BALTIC, SEAS
from terrain import FINE
from town import CELL
from water_art import REGIONS, Water
from waves import WaveField


class RegionalWater(unittest.TestCase):
    def test_every_traced_sea_and_named_approach(self):
        traces = load('traces')
        self.assertEqual(set(REGIONS), set(traces))
        for sea in SEAS:
            if sea.key not in traces:
                continue
            with self.subTest(sea=sea.key):
                names = {p.name for p in sea.ports}
                names.update(p['name'] for p in load('ports').get(sea.key+'_4x', []))
                self.assertLessEqual(set(REGIONS[sea.key].get('ports', {})), names)
                ports = tuple(Port(name, 3, 5) for name in names)
                field = WaveField(Chart(('~'*12,)*10, ports, (3, 5), sea))
                for cell in (FINE, CELL):
                    field.render((0, 0), (80, 60), cell, (1, 0), 0)

    def test_port_fades_back_to_the_region_and_follows_the_chart(self):
        chart = Chart(('~'*40,)*30, (Port('Stockholm', 10, 10),), (2, 2), BALTIC)
        region = dict(REGIONS['baltic'], ports={})
        ordinary = WaveField(Chart(chart.rows, (), chart.spawn, BALTIC))
        region['ports']['Stockholm'] = dict(offset=[4, 0], radius=6, palette=['ff0000']*5)
        with patch.dict(REGIONS, baltic=region):
            local = WaveField(chart)
        for cell in (FINE, CELL):
            def reds(field):
                return field.bed.sample(10*cell, 10*cell, 12*cell, 1, cell)[0][0, ::cell]
            diff = reds(local)-reds(ordinary)
            self.assertGreater(diff[4], 200)
            self.assertGreater(diff[4], diff[8])
            self.assertGreater(diff[8], 0)
            np.testing.assert_array_equal(diff[10:], 0)

    def test_same_bottom_after_zoom_and_cache_rebuild(self):
        chart = Chart(('~'*40,)*3 + ('.'*40,)*2 + ('~'*40,)*20, (), (0, 0), BALTIC)
        bed = WaveField(chart).bed
        wide = bed.sample(0, 0, 120, 120, FINE)
        close = bed.sample(0, 0, 120, 120, CELL)
        moved = bed.sample(43, 9, 120, 120, FINE)
        for a, b, c in zip(wide, close, moved):
            np.testing.assert_array_equal(a[:30, :30], b[::4, ::4])
            np.testing.assert_array_equal(a[9:, 43:], c[:-9, :-43])
        self.assertGreater(wide[1][5*FINE, 0], wide[1][-1, 0])

    def test_scroll_strips_match_a_fresh_render_in_both_directions(self):
        chart = Chart(('~'*30,)*6 + ('.'*30,)*3, (Port('Stockholm', 4, 4),), (0, 0), BALTIC)
        bed = WaveField(chart).bed
        for x, y in ((100, 80), (144, 137), (90, 62), (46, 130), (102, 74)):
            cached = bed.sample(x, y, 128, 112, CELL)
            for layer, fresh in zip(cached, bed.build(x, y, 128, 112, CELL)):
                np.testing.assert_array_equal(layer, fresh)

    def test_fen_ink_on_land_stays_put(self):
        chart = Chart(('~'*10, 'F'*10), (), (0, 0), BALTIC)
        field = WaveField(chart)
        for cell in (FINE, CELL):
            art = pygame.Surface((cell, cell*2))
            ink = art.map_rgb(BALTIC.water['deep'][3])
            art.fill(ink)
            field.patch = field.render((0, 0), art.get_size(), cell, (0, 1), 0)
            field.paint(art, (0, 0), cell)
            np.testing.assert_array_equal(pygame.surfarray.array2d(art)[:, cell:], ink)

    def test_invalid_profiles(self):
        for args in (dict(spacing=0), dict(palette=['ffffff']), dict(shine=2), dict(clarity=-1)):
            with self.assertRaises(ValueError):
                Water(**(REGIONS['north_sea'] | args))
