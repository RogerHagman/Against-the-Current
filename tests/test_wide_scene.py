"""The shipwright's wide tab: a detailed painting on the game's grid, its keeper's word as a caption, and compact
rows whose single button sits where a click finds it."""
import unittest

import pygame

import ui
from port_ui import PAINTED, PAINTINGS, WIDE_SCENE, PortScreen
from tests.test_economy import docked


class WideShipwright(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))

    def open_yard(self, port):
        voyage = docked(port)
        screen = PortScreen(ui.Desk())
        screen.visit(voyage)
        screen.tab = [key for key, _ in screen.tabs].index("shipwright")
        return voyage, screen

    def test_every_painting_is_on_the_three_pixel_grid(self):
        for name in PAINTED.values():
            painting = pygame.image.load(PAINTINGS / name)
            self.assertEqual((painting.get_width() * 3, painting.get_height() * 3), WIDE_SCENE, name)

    def test_the_northern_yard_is_painted_and_the_others_drawn_wide(self):
        voyage, screen = self.open_yard("Brugge")
        scene = screen.wide_scene("shipwright", "Brugge", voyage.sea.look("Brugge"))
        self.assertEqual(scene.get_size(), WIDE_SCENE)
        block = {tuple(scene.get_at((x, y))) for x in range(300, 303) for y in range(300, 303)}
        self.assertEqual(len(block), 1)  # each grid cell one colour, drawn without smoothing
        voyage, screen = self.open_yard("Lisbon")
        self.assertEqual(screen.wide_scene("shipwright", "Lisbon", voyage.sea.look("Lisbon")).get_size(), WIDE_SCENE)

    def test_both_sections_draw_and_a_click_on_the_single_button_buys(self):
        voyage, screen = self.open_yard("Brugge")
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        for section in (1, 0):
            screen.sections["shipwright"] = section
            screen.draw(canvas, voyage, (), (0, 0))
        _, _, _, rects, _ = screen.layout()
        rows = screen.rows(voyage, ())
        target = next(index for index, row in enumerate(rows) if row.buttons[0].enabled)
        button = screen.buttons(rects[target], rows[target].buttons[1] is None)[0]
        bought = voyage.shipwright()[screen.whole_index(voyage, (), target)]
        screen.handle_click(button.center, False, voyage, ())
        self.assertIs(voyage.vessel, bought)


if __name__ == "__main__":
    unittest.main()
