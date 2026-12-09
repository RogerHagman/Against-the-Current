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


class MarketRatesListsWhatYouKnow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))

    def rates(self, visit_all=True):
        import port_ui
        voyage = docked("London")
        if visit_all:
            voyage.visited |= set(voyage.chart.ports)
        screen = PortScreen(ui.Desk())
        screen.visit(voyage)
        screen.tab = [key for key, _ in screen.tabs].index("market")
        screen.sections["market"] = [key for key, _ in port_ui.SECTIONS["market"]].index("rates")
        return voyage, screen

    def test_every_ware_met_in_another_port_is_listed_even_where_it_is_not_traded(self):
        voyage, screen = self.rates()
        listed = {product for product, _ in screen.market_goods(voyage)}
        self.assertTrue(voyage.discovered() <= listed)
        elsewhere = voyage.discovered() - set(voyage.on_offer("London"))
        self.assertTrue(elsewhere)  # the Narrow Seas trade more than London does
        rows = screen.rows(voyage, ())
        self.assertEqual(len(rows), len(voyage.discovered()))
        stranger = next(iter(elsewhere))
        listing = voyage.rate_listing("London", stranger)
        self.assertGreater(voyage.prices("London", stranger, listing)[1], 0)  # a rare buyer would pay for it

    def test_a_ware_you_have_never_met_is_not_listed(self):
        voyage, screen = self.rates(visit_all=False)
        voyage.visited = set()
        self.assertNotIn(GOODS["pearls"], {product for product, _ in screen.market_goods(voyage)})

    def test_the_pager_turns_the_pages(self):
        voyage, screen = self.rates()
        for product in WARES:  # a hold that has met every ware
            voyage.hold.wares[product] = 1
        rows = len(screen.rows(voyage, ()))
        self.assertGreater(rows, market_ui.PAGE)
        self.assertEqual(market_ui.page(screen, rows), (0, -(-rows // market_ui.PAGE)))
        screen.draw(pygame.Surface(ui.CANVAS_SIZE), voyage, (), (0, 0))
        back, _, ahead = market_ui.pager_rects(screen)
        screen.handle_click(ahead.center, False, voyage, ())
        self.assertEqual(screen.selected["market:rates"], market_ui.PAGE)
        self.assertEqual(list(market_ui.row_rects(screen, rows))[0], market_ui.PAGE)
        screen.draw(pygame.Surface(ui.CANVAS_SIZE), voyage, (), (0, 0))
        screen.handle_click(back.center, False, voyage, ())
        self.assertEqual(screen.selected["market:rates"], 0)
