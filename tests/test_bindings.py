"""Bindings are a one-time expense and do not replace the books' contents."""
from dataclasses import replace
import unittest
from unittest.mock import patch

import pygame

import book_art
import charthouse_ui as shop
import save
import ui
from ledger_ui import LedgerPanel, SIZE
from port_ui import PortScreen
from sailing import BINDINGS
from tests.test_economy import docked


class Bindings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))
        cls.desk = ui.Desk()
        cls.canvas = pygame.Surface(ui.CANVAS_SIZE)

    def setUp(self):
        self.v = docked("London", 1000)
        self.port = PortScreen(self.desk)
        self.port.visit(self.v)
        self.port.tab = list(dict(self.port.tabs)).index("chandler")

    def test_chandler_and_old_save(self):
        v, port = self.v, self.port
        data = save.voyage(v)
        del data["bindings"], data["bought_bindings"]
        self.assertEqual(save.to_voyage(data).binding("ledger"), "ledger-work")
        port.handle_click(port.section_rects()[1].center, False, v, ())
        self.assertEqual(port.lot_sizes, ())
        v.news = [(1, "rumour", "A ship at anchor.")]
        for index, key in enumerate(BINDINGS["ledger"]):
            before = v.hold.coins
            port.handle_click(port.buttons(port.layout()[3][index])[0].center, False, v, ())
            self.assertEqual(v.binding("ledger"), key)
            self.assertEqual(before - v.hold.coins, BINDINGS["ledger"][key]["price"])
            port.draw(self.canvas, v, (), (-1, -1))
        loaded = save.to_voyage(save.voyage(v))
        self.assertEqual(loaded.binding("ledger"), "ledger-fine")
        for index in (0, 2, 3):
            port.act(loaded, (), index, 0)
        self.assertEqual(loaded.news, v.news)
        self.assertEqual(loaded.hold.coins, v.hold.coins)
        self.assertEqual(loaded.binding("ledger"), "ledger-fine")

    def test_no_credit_or_free_books(self):
        self.v.hold.coins = 0
        self.v.bind_book("ledger", "marine")
        self.assertEqual(self.v.binding("ledger"), "ledger-work")
        self.v.hold.coins = 1000
        self.v.bind_book("book", "weather-fine")
        self.v.bind_book("rutter", "rutter-fine")
        self.v.docked = None
        self.v.bind_book("ledger", "marine")
        self.assertEqual(self.v.hold.coins, 1000)
        self.assertFalse(self.v.bought_bindings)

    def test_reference_books_are_independent(self):
        v, port = self.v, self.port
        port.tab = list(dict(port.tabs)).index("charthouse")
        v.book = v.rutter = True
        v.studied = 51
        for index, volume in enumerate(("book", "rutter")):
            work, fine = BINDINGS[volume]
            for button in (1, 0, 1):
                port.act(v, (), index, button)
                self.assertEqual(v.binding(volume), fine if button else work)
            port.draw(self.canvas, v, (), (-1, -1))
        self.assertEqual(v.studied, 51)
        self.assertEqual(v.hold.coins, 700)
        panel = LedgerPanel(self.desk)
        panel.page = "Books"
        for panel.open_volume in (0, 1):
            panel.draw(self.canvas, v, (-1, -1))

    def test_five_books_share_one_first_leaf_preview(self):
        v, port = self.v, self.port
        port.tab = list(dict(port.tabs)).index("charthouse")
        books = [replace(shop.BOOKS[i % 2], name=f"Volume {i + 1}") for i in range(5)]
        with patch.object(shop, "BOOKS", books), patch.object(shop, "draw_leaf", wraps=shop.draw_leaf) as leaf:
            self.assertEqual([i for i, _ in shop.shelf_rows(port, 5)], [0, 1, 2])
            port.draw(self.canvas, v, (), (-1, -1))
            port.handle_click(port.pager_rects()[2].center, False, v, ())
            self.assertEqual(port.selected["charthouse"], 3)
            port.draw(self.canvas, v, (), (-1, -1))
            self.assertIs(leaf.call_args.args[-1], books[3].data["pages"][0])
            rows = shop.shelf_rows(port, 5)
            self.assertEqual([i for i, _ in rows], [3, 4])
            port.handle_click(rows[1][1].center, False, v, ())
            self.assertEqual(port.selected["charthouse"], 4)
            port.draw(self.canvas, v, (), (-1, -1))
            self.assertIs(leaf.call_args.args[-1], books[4].data["pages"][0])
            port.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_PAGEUP), v, ())
            self.assertEqual(port.selected["charthouse"], 0)
            port.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_PAGEDOWN), v, ())
            self.assertEqual(port.selected["charthouse"], 3)
        port.draw(self.canvas, v, (), (-1, -1))
        self.assertEqual(port.selected["charthouse"], 1)
        self.assertEqual(v.hold.coins, 1000)

    def test_preview_before_purchase_and_rebinding(self):
        v, port = self.v, self.port
        port.tab = list(dict(port.tabs)).index("charthouse")
        def click(box):
            port.handle_click(box.center, False, v, ())
        click(shop.shelf_rows(port, 2)[1][1])
        click(shop.EDITIONS[1])
        click(shop.ACTION)
        self.assertFalse(v.rutter)
        self.assertEqual(v.hold.coins, 1000)
        click(shop.COVER)
        click(shop.ACTION)
        self.assertTrue(v.rutter)
        self.assertEqual(v.hold.coins, 750)
        for key in (pygame.K_RIGHTBRACKET, pygame.K_RETURN):
            port.handle_key(pygame.event.Event(pygame.KEYDOWN, key=key), v, ())
        self.assertEqual(v.binding("rutter"), "rutter-fine")
        click(shop.ACTION)
        self.assertEqual(v.hold.coins, 600)

    def test_asset_formats(self):
        keys = {key for editions in BINDINGS.values() for key in editions}
        for key in keys:
            self.assertEqual(book_art.spread(key).get_size(), SIZE)
        for key in keys | {"crimson"}:
            cover = pygame.image.load(book_art.ROOT / "covers" / f"{key}.png")
            self.assertEqual(cover.get_size(), (416, 484))
            self.assertEqual(cover.get_bitsize(), 24)
