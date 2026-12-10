"""Planning a route on the whole chart (M)."""
import os
import unittest
from random import Random

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame
from pygame import Vector2

import main
from sailing import Voyage, chart_for
from seas import RED_SEA
from terrain import TILE, Camera


class PlanningOnTheWholeChart(unittest.TestCase):
    def setUp(self):
        self.chart = chart_for(RED_SEA)
        self.voyage = Voyage(self.chart, Random(1))
        jeddah = next(port for port in self.chart.ports if port.name == "Jeddah")
        self.voyage.position = Vector2(jeddah.position) + (-3, 0)
        self.voyage.docked = None
        cols, rows = self.chart.size
        self.camera = Camera((cols * TILE, rows * TILE), (1200, 800), RED_SEA.bounds)
        self.overview = pygame.Surface((cols * TILE // 10, rows * TILE // 10))
        self.rect = pygame.Rect(0, 0, 1400, 1000)

    def click_at(self, position):
        area, scale = main.overview_area(self.rect, self.overview, self.camera)
        point = (area.x + position.x * TILE * scale, area.y + position.y * TILE * scale)
        return main.overview_spot(point, self.rect, self.overview, self.camera)

    def test_clicks_lay_marks_in_turn_and_a_right_click_takes_the_last_up(self):
        voyage = self.voyage
        suakin = next(port for port in self.chart.ports if port.name == "Suakin")
        open_sea = Vector2(voyage.position) + (-2, 4)
        for target in (open_sea, Vector2(suakin.position) + (3, 0)):
            spot = self.click_at(target)
            self.assertAlmostEqual(spot.x, target.x, delta=0.2)
            main.plan_on_overview(voyage, spot)
        self.assertIsNotNone(voyage.course)
        self.assertEqual(len(voyage.route), 1)
        main.plan_on_overview(voyage, None, back=True)
        self.assertEqual(voyage.route, [])
        main.plan_on_overview(voyage, None, back=True)
        self.assertIsNone(voyage.course)

    def test_a_mark_ashore_is_refused(self):
        inland = next(Vector2(x + 0.5, 40.5) for x in range(self.chart.size[0] - 1, 0, -1)
                      if not self.chart.is_navigable(Vector2(x + 0.5, 40.5)))
        main.plan_on_overview(self.voyage, inland)
        self.assertIsNone(self.voyage.course)
        self.assertIn("ashore", self.voyage.notice)

    def test_a_leg_over_land_is_found(self):
        inland = Vector2(self.chart.size[0] - 2.5, self.voyage.position.y)
        self.assertEqual(main.legs_ashore(self.chart, [self.voyage.position, inland]), [True])
        self.assertEqual(main.legs_ashore(self.chart, [self.voyage.position, self.voyage.position + (-2, 0)]),
                         [False])


if __name__ == "__main__":
    unittest.main()
