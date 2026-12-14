"""Painted scenes: a detailed painting on the game's grid takes a drawn scene's place."""
import unittest

import pygame

import ui
from port_ui import PAINTED, PAINTINGS, SCENE_SIZE, PortScreen
from tests.test_economy import docked


class PaintedScenes(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))

    def test_every_painting_fits_the_scene_on_the_grid_or_at_full_size(self):
        for name in PAINTED.values():
            size = pygame.image.load(PAINTINGS / name).get_size()
            self.assertIn(size, (SCENE_SIZE, (SCENE_SIZE[0] // 3, SCENE_SIZE[1] // 3)), name)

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

    def test_every_guildhall_is_painted_for_its_sea_and_standing(self):
        screen = PortScreen(ui.Desk())
        for style, port in (("north", "Brugge"), ("south", "Lisbon"), ("levant", "Aden")):
            poor, steady, rich = (screen.scene("guildhall", port, style, level=level)
                                  for level in ("poor", "steady", "rich"))
            pictures = {pygame.image.tobytes(scene, "RGB") for scene in (poor, steady, rich)}
            self.assertEqual(len(pictures), 3, style)
            self.assertEqual(poor.get_size(), SCENE_SIZE)
            self.assertIs(screen.scene("guildhall", port, style, level="ruined"), poor)
            self.assertIs(screen.scene("guildhall", port, style, level="thriving"), rich)

    def test_the_northern_counting_house_is_painted_at_three_standings(self):
        screen = PortScreen(ui.Desk())
        poor, steady, rich = (screen.scene("bank", "Brugge", "north", level=level) for level in ("poor", "steady", "rich"))
        self.assertEqual(len({pygame.image.tobytes(scene, "RGB") for scene in (poor, steady, rich)}), 3)
        self.assertIs(screen.scene("bank", "Brugge", "north", level="ruined"), poor)
        self.assertEqual(screen.scene("bank", "Lisbon", "south").get_size(), SCENE_SIZE)  # drawn elsewhere

    def test_every_shipyard_market_and_chandler_is_painted_for_its_sea_and_standing(self):
        screen = PortScreen(ui.Desk())
        for tab in ("shipwright", "market", "chandler"):
            for style, port in (("north", "Brugge"), ("south", "Lisbon"), ("levant", "Aden")):
                poor, steady, rich = (screen.scene(tab, port, style, level=level) for level in ("poor", "steady", "rich"))
                self.assertEqual(len({pygame.image.tobytes(s, "RGB") for s in (poor, steady, rich)}), 3, (tab, style))
                self.assertIs(screen.scene(tab, port, style, level="ruined"), poor)

    def test_the_chancery_is_painted_in_every_sea(self):
        screen = PortScreen(ui.Desk())
        for style, port in (("north", "Brugge"), ("south", "Lisbon"), ("levant", "Aden")):
            poor, steady, rich = (screen.scene("chancery", port, style, ("england",), level)
                                  for level in ("poor", "steady", "rich"))
            self.assertEqual(len({pygame.image.tobytes(s, "RGB") for s in (poor, steady, rich)}), 3, style)
            self.assertIs(screen.scene("chancery", port, style, ("england",), "ruined"), poor)

    def test_chart_house_renders_each_region_and_standing_at_full_size(self):
        screen = PortScreen(ui.Desk())
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        regions = (("north", "London"), ("south", "Seville"), ("levant", "Aden"))
        grades = (("ruined", "poor"), ("poor", "poor"), ("steady", "steady"),
                  ("thriving", "prosperous"), ("rich", "prosperous"))
        pictures = set()
        for style, port in regions:
            voyage = docked(port)
            screen.visit(voyage)
            screen.tab = [key for key, _ in screen.tabs].index("charthouse")
            rect = screen.scene_rect.inflate(-140, -140)
            for level, grade in grades:
                with self.subTest(port=port, level=level):
                    voyage.level = lambda _port: level
                    screen.draw(canvas, voyage, (), (0, 0))
                    asset = pygame.image.load(PAINTINGS / f"charthouse-{style}-{grade}.png")
                    self.assertEqual(asset.get_size(), SCENE_SIZE)
                    scaled = pygame.transform.smoothscale(asset, screen.scene_rect.size)
                    expected = pygame.image.tobytes(scaled.subsurface((70, 70, *rect.size)), "RGB")
                    self.assertEqual(pygame.image.tobytes(canvas.subsurface(rect), "RGB"), expected)
                    pictures.add(expected)
        self.assertEqual(len(pictures), 9)

    def test_the_northern_inn_lives_without_its_light_pulsing(self):
        import scene_life
        screen = PortScreen(ui.Desk())
        painting = screen.scene("inn", "Brugge", "north", level="steady")
        life = scene_life.LIVES["inn-north.png"]
        frames = []
        for tick in (0, 55, 120):  # asleep by the hearth, leaping up, asleep over the fire
            canvas = painting.copy()
            life(canvas, canvas.get_rect(), tick, painting)
            frames.append(canvas)
        moved = [pygame.mask.from_threshold(frame, (0, 0, 0), (1, 1, 1, 255)) for frame in frames]
        self.assertTrue(all(m.count() > 0 for m in moved))  # the cat's dark coat is drawn
        changed = sum(painting.get_at((x, y)) != frames[1].get_at((x, y))
                      for x in range(0, SCENE_SIZE[0], 3) for y in range(0, SCENE_SIZE[1], 3))
        self.assertLess(changed, SCENE_SIZE[0] * SCENE_SIZE[1] // 9 // 20)  # only small things move
        self.assertNotEqual(pygame.image.tobytes(frames[0], "RGB"), pygame.image.tobytes(frames[2], "RGB"))


if __name__ == "__main__":
    unittest.main()
