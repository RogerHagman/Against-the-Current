"""Painted scenes: a detailed painting on the game's grid takes a drawn scene's place."""
import unittest

import pygame

import ui
from port_ui import PAINTED, PAINTINGS, SCENE_SIZE, PortScreen


class PaintedScenes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))

    def test_every_painting_is_a_third_of_the_scene_on_the_three_pixel_grid(self):
        for name in PAINTED.values():
            painting = pygame.image.load(PAINTINGS / name)
            self.assertEqual((painting.get_width() * 3, painting.get_height() * 3), SCENE_SIZE, name)

    def test_the_northern_yard_is_painted_and_drawn_without_smoothing(self):
        screen = PortScreen(ui.Desk())
        scene = screen.scene("shipwright", "Brugge", "north")
        self.assertEqual(scene.get_size(), SCENE_SIZE)
        block = {tuple(scene.get_at((x, y))) for x in range(150, 153) for y in range(150, 153)}
        self.assertEqual(len(block), 1)  # each grid cell one colour
        self.assertEqual(screen.scene("shipwright", "Lisbon", "south").get_size(), SCENE_SIZE)

    def test_a_poor_southern_town_has_its_own_market_painting(self):
        screen = PortScreen(ui.Desk())
        poor = screen.scene("market", "Lisbon", "south", level="poor")
        steady = screen.scene("market", "Lisbon", "south", level="steady")
        self.assertEqual(poor.get_size(), SCENE_SIZE)
        self.assertNotEqual(pygame.image.tobytes(poor, "RGB"), pygame.image.tobytes(steady, "RGB"))
        self.assertIs(screen.scene("market", "Lisbon", "south", level="ruined"), poor)  # one image, kept once


if __name__ == "__main__":
    unittest.main()
