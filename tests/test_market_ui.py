import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame

import market_ui
import ui
from market import GOODS, WARES
from port_ui import PortScreen
from tests.test_economy import docked


class MarketTab(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))

    def setUp(self):
        self.voyage = docked("London")
        self.screen = PortScreen(ui.Desk())
        self.screen.visit(self.voyage)
        self.screen.tab = [key for key, _ in self.screen.tabs].index("market")

    def draw(self):
        self.screen.draw(pygame.Surface(ui.CANVAS_SIZE), self.voyage, (), (0, 0))

    def test_the_panel_s_buttons_trade_the_chosen_good_at_the_chosen_lot(self):
        screen, voyage = self.screen, self.voyage
        self.draw()
        offered = [product for product in voyage.on_offer("London") if product in WARES]
        screen.handle_click(market_ui.row_rects(screen, len(offered))[1].center, False, voyage, ())
        self.assertEqual(screen.selected["market:wares"], 1)
        screen.handle_click(market_ui.lot_rects(screen)[1].center, False, voyage, ())  # a lot of 5
        self.assertEqual(screen.lot, 1)
        label, enabled = market_ui.trade_label(screen, voyage, offered[1], voyage.on_offer("London")[offered[1]], True)
        self.assertTrue(enabled)
        self.assertTrue(label.startswith("Buy 5"))
        buy, sell = market_ui.trade_rects(screen)
        screen.handle_click(buy.center, False, voyage, ())
        self.assertEqual(voyage.hold.owned(offered[1]), 5)
        screen.handle_click(sell.center, False, voyage, ())
        self.assertEqual(voyage.hold.owned(offered[1]), 0)

    def test_the_link_opens_market_rates_on_the_same_good_and_the_ledger_trades_nothing(self):
        screen, voyage = self.screen, self.voyage
        screen.selected["market:wares"] = 2
        good = [product for product in voyage.on_offer("London") if product in WARES][2]
        screen.handle_click(market_ui.link_rect(screen).center, False, voyage, ())
        self.assertEqual(screen.section, "rates")
        self.assertIs(market_ui.chosen(screen, voyage, ())[0], good)
        self.draw()  # without a bookkeeper: the figures stay blank
        coins = voyage.hold.coins
        screen.act(voyage, (), 0, 0)
        self.assertEqual(voyage.hold.coins, coins)
        voyage.reads_rates = lambda product: True
        self.draw()

    def test_the_category_chip_steps_through_the_trades_here(self):
        screen, voyage = self.screen, self.voyage
        screen.show_rates(voyage, ())
        steps = market_ui.categories(voyage)
        self.assertIsNone(steps[0])
        everything = len(screen.rows(voyage, ()))
        screen.handle_click(market_ui.category_rect(screen).center, False, voyage, ())
        self.assertEqual(screen.category, steps[1])
        rows = screen.rows(voyage, ())
        self.assertLess(len(rows), everything)
        self.assertTrue(all(GOODS[next(k for k, g in GOODS.items() if g.name == row.name)].category == steps[1]
                            for row in rows))
        self.draw()

    def test_provisions_have_only_a_buy_button(self):
        screen, voyage = self.screen, self.voyage
        screen.switch_section(1)
        self.assertEqual(screen.section, "provisions")
        self.assertIsNone(market_ui.trade_rects(screen, True)[1])
        self.draw()

    def test_every_good_has_its_word(self):
        self.assertEqual(set(market_ui.WORDS), set(GOODS))


if __name__ == "__main__":
    unittest.main()
