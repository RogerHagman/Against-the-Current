"""Every trade good and provision has its painting, and each port's special is shown in its own."""
import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame

import goods_art
import ui
from market import GOODS, SPECIALS


class GoodsArt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))

    def test_every_good_and_special_has_its_picture_in_the_icons(self):
        desk = ui.Desk()
        for product in GOODS.values():
            if product.icon != product.key:  # a stand-in picture until its own painting comes
                self.assertTrue((goods_art.ART / f"{product.icon}.png").is_file(), product.key)
                continue
            self.assertTrue((goods_art.ART / f"{product.key}.png").is_file(), product.key)
            self.assertEqual(desk.icons[product.icon].get_size(), (goods_art.ICON, goods_art.ICON))
            self.assertEqual(desk.large_icons[product.icon].get_width(), goods_art.LARGE)
        for port in SPECIALS:
            if SPECIALS[port][0].tier == "unique":  # its own painting is the good's
                continue
            self.assertIn(goods_art.special_icon(port), desk.large_icons, port)
        self.assertEqual(goods_art.slug("Málaga"), "malaga")

    def test_a_port_shows_its_special_in_its_own_picture_once_brought_out(self):
        from port_ui import PortScreen
        from tests.test_economy import docked
        voyage = docked("London")
        screen = PortScreen(ui.Desk())
        self.assertNotIn("special:London", [row.icon for row in screen.market_rows(voyage, ())])
        voyage.opened.add("London") if isinstance(voyage.opened, set) else voyage.opened.append("London")
        self.assertIn("special:London", [row.icon for row in screen.market_rows(voyage, ())])


if __name__ == "__main__":
    unittest.main()
