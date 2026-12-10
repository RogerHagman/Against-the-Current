"""The house's warehouse: wares left in a port for later, at a rent, in the counting house's Warehouse section."""
import unittest

import pygame

import save
import ui
from market import GOODS
from port_ui import PortScreen
from sailing import WAREHOUSE
from tests.test_economy import dawn, docked

SALT = GOODS["salt"]


def with_salt(port="London", units=30):
    voyage = docked(port)
    voyage.hold.wares[SALT] = units
    voyage.hold.paid[SALT] = 10.0 * units
    voyage.hold.cargo_limit = 1000
    return voyage


class Warehouse(unittest.TestCase):
    def test_wares_go_in_and_come_out_with_what_they_cost(self):
        voyage = with_salt()
        voyage.store(SALT, 20)
        self.assertEqual(voyage.hold.wares[SALT], 10)
        self.assertEqual(voyage.kept(), {SALT: 20})
        self.assertAlmostEqual(voyage.hold.paid[SALT], 100.0)
        self.assertEqual(voyage.warehouse_room(), WAREHOUSE["room"] - 20)
        voyage.take(SALT, 5)
        self.assertEqual((voyage.hold.wares[SALT], voyage.kept()[SALT]), (15, 15))
        self.assertEqual(voyage.hold.average_cost(SALT), 10)
        voyage.take(SALT)
        self.assertEqual(voyage.kept(), {})
        self.assertEqual(voyage.stored["London"], {})

    def test_what_is_stored_stays_in_its_port(self):
        voyage = with_salt()
        voyage.store(SALT)
        self.assertEqual(voyage.kept("London"), {SALT: 30})
        self.assertEqual(voyage.kept("Brugge"), {})

    def test_rent_runs_each_dawn_and_is_paid_before_anything_leaves(self):
        voyage = with_salt()
        voyage.store(SALT, 30)
        for _ in range(7):
            dawn(voyage)
        due = voyage.rent_due("London")
        self.assertAlmostEqual(due, round(WAREHOUSE["rent"] * 30 * 7), delta=1)
        voyage.hold.coins = due - 1
        voyage.take(SALT, 1)
        self.assertEqual(voyage.kept()[SALT], 30)  # the house wants its rent first
        self.assertIn("rent", voyage.notice)
        voyage.hold.coins = 1000
        voyage.take(SALT, 1)
        self.assertEqual(voyage.hold.coins, 1000 - due)
        self.assertEqual(voyage.rent_due("London"), 0)

    def test_the_room_is_limited_and_a_guild_s_bales_stay_aboard(self):
        voyage = with_salt(units=WAREHOUSE["room"] + 10)
        voyage.store(SALT)
        self.assertEqual(voyage.kept()[SALT], WAREHOUSE["room"])
        voyage.store(SALT)
        self.assertIn("full", voyage.notice)
        voyage = with_salt()
        voyage.hold.reserved[SALT] = 25
        voyage.store(SALT)
        self.assertEqual(voyage.kept()[SALT], 5)

    def test_the_hold_must_have_room_to_take_them_back(self):
        voyage = with_salt()
        voyage.store(SALT)
        voyage.hold.cargo_limit = 100
        voyage.hold.wares[GOODS["wool"]] = voyage.hold.cargo_limit
        voyage.take(SALT)
        self.assertEqual(voyage.kept()[SALT], 30)

    def test_it_is_saved(self):
        voyage = with_salt()
        voyage.store(SALT, 12)
        dawn(voyage)
        again = save.to_voyage(save.voyage(voyage))
        self.assertEqual(again.kept("London"), {SALT: 12})
        self.assertAlmostEqual(again.rent["London"], voyage.rent["London"])
        self.assertAlmostEqual(again.stored_paid["London"]["salt"], 120.0)

    def test_an_older_save_gets_the_new_goods_in_its_markets(self):
        voyage = docked("Riga")
        data = save.voyage(voyage)
        for goods in data["markets"].values():  # as a save from before the amber and the hemp
            goods.pop("amber", None), goods.pop("hemp", None)
        again = save.to_voyage(data)
        self.assertIn(GOODS["amber"], again.markets["Riga"])
        self.assertIn(GOODS["hemp"], again.markets["Riga"])
        self.assertEqual(list(again.markets["Riga"])[:2], list(voyage.markets["Riga"])[:2])  # provisions first

    def test_the_counting_house_has_a_warehouse_section(self):
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))
        voyage = with_salt()
        port = PortScreen(ui.Desk())
        port.visit(voyage)
        port.tab = [key for key, _ in port.tabs].index("bank")
        port.sections["bank"] = [key for key, _ in __import__("port_ui").SECTIONS["bank"]].index("warehouse")
        self.assertEqual(port.view, "bank:warehouse")
        rows = port.rows(voyage, ())
        self.assertEqual([row.name for row in rows], [SALT.name])
        port.lot = 1  # five bales
        port.act(voyage, (), 0, False)
        self.assertEqual(voyage.kept()[SALT], 5)
        self.assertGreater(voyage.port_hours, 0)  # storing takes its time
        voyage.port_hours = 0.0
        port.act(voyage, (), 0, True)
        self.assertEqual(voyage.kept(), {})
        port.draw(pygame.Surface(ui.CANVAS_SIZE), voyage, (), (0, 0))


class WarehousePaintings(unittest.TestCase):
    def test_the_warehouse_fills_up_in_its_painting_as_you_store(self):
        import port_ui
        voyage = with_salt(units=200)
        self.assertEqual(port_ui.warehouse_stock(voyage, "London"), "low-stock")
        voyage.store(SALT, 80)
        self.assertEqual(port_ui.warehouse_stock(voyage, "London"), "well-stocked")
        voyage.store(SALT, 120)
        self.assertEqual(port_ui.warehouse_stock(voyage, "London"), "fully-stocked")

    def test_every_sea_has_its_three_warehouse_paintings(self):
        import port_ui
        for look in ("north", "south", "levant"):
            for _, stock in port_ui.STOCKS:
                self.assertTrue((port_ui.PAINTINGS / f"warehouse-{look}-{stock}.png").is_file(), (look, stock))


if __name__ == "__main__":
    unittest.main()


class ChanceryReportPages(unittest.TestCase):
    def test_the_report_turns_its_pages_when_the_realms_overflow(self):
        # With nine seas the report holds more realms than fit above the news line: it shows a page at a time,
        # and its arrows turn them.
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))
        from tests.test_economy import docked
        voyage = docked("London")
        voyage.buy_report()
        port = PortScreen(ui.Desk())
        port.visit(voyage)
        port.tab = [key for key, _ in port.tabs].index("chancery")
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        port.draw(canvas, voyage, (), (0, 0))
        self.assertTrue(port.report_pager)
        back, ahead = port.report_pager
        self.assertLess(ahead.bottom, port.report_bottom(port.rect()) + 40)
        port.handle_click(ahead.center, False, voyage, ())
        self.assertEqual(port.report_page, 1)
        port.draw(canvas, voyage, (), (0, 0))
        port.handle_click(back.center, False, voyage, ())
        self.assertEqual(port.report_page, 0)


class PortPages(unittest.TestCase):
    def test_a_long_list_turns_its_pages(self):
        # Twelve wares aboard: the Warehouse section shows nine, and its pager turns to the rest, whose rows
        # act on their own wares.
        import port_ui
        from market import WARES
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))
        voyage = with_salt()
        wares = list(WARES)[:12]
        for product in wares:
            voyage.hold.wares[product] = 3
            voyage.hold.paid[product] = 30.0
        port = PortScreen(ui.Desk())
        port.visit(voyage)
        port.tab = [key for key, _ in port.tabs].index("bank")
        port.sections["bank"] = [key for key, _ in port_ui.SECTIONS["bank"]].index("warehouse")
        listed = port.warehouse_wares(voyage)
        self.assertEqual(len(port.rows(voyage, ())), len(listed))
        self.assertGreater(len(listed), port_ui.ROWS)
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        port.draw(canvas, voyage, (), (0, 0))
        self.assertEqual(port.page(len(listed)), (0, 2))
        _, _, ahead = port.pager_rects()
        port.handle_click(ahead.center, False, voyage, ())
        self.assertEqual(port.page(len(listed)), (1, 2))
        port.draw(canvas, voyage, (), (0, 0))
        row = port.layout()[3][0]  # the first row on the second page
        store = port.buttons(row)[0]
        port.handle_click(store.center, True, voyage, ())
        self.assertEqual(voyage.kept().get(listed[port_ui.ROWS], 0), 3)

    def test_the_hold_turns_its_pages_and_sells_from_the_second(self):
        from hold_ui import HoldPanel
        from market import WARES
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))
        voyage = with_salt()
        for product in list(WARES)[:15]:
            voyage.hold.wares[product] = 3
            voyage.hold.paid[product] = 30.0
        hold = HoldPanel(ui.Desk())
        hold.open = True
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        hold.draw(canvas, voyage, (0, 0))
        shown, pages = hold.entries(voyage)
        self.assertEqual(pages, 2)
        self.assertTrue(all(rect.bottom <= hold.pager_rects()[0].y for _, _, rect in shown))  # the pager under them
        hold.handle_click(hold.pager_rects()[2].center, voyage)
        shown, _ = hold.entries(voyage)
        kind, index, rect = shown[0]
        product = hold.lines(voyage)[index].product
        hold.handle_click(hold.sell_rects(rect)[1].center, voyage)  # Sell all
        self.assertEqual(voyage.hold.owned(product), 0)

    def test_the_ledger_pages_the_realms_that_know_you(self):
        from ledger_ui import LedgerPanel
        from nations import NATIONS
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))
        voyage = with_salt()
        for realm in NATIONS:
            voyage.names[realm] = 1.0
        book = LedgerPanel(ui.Desk())
        book.toggle()
        book.page = "Jobs"
        book.draw(pygame.Surface(ui.CANVAS_SIZE), voyage, (0, 0))
        self.assertTrue(book.name_pager)
        book.handle_click(book.name_pager[1].center)
        self.assertEqual(book.name_page, 1)
