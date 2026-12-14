"""The back room and the full News entry share the record of a round."""
import unittest
from unittest.mock import patch

import pygame

import almanac
import inn_dialogue
import save
import ui
from ledger_ui import LedgerPanel
from port_ui import PortScreen
from sailing import BOOK, GOSSIP_PRICE, LORE, PORT_TIME
from tests.test_economy import docked


def key(code):
    return pygame.event.Event(pygame.KEYDOWN, key=code, mod=0)


class InnDialogue(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))
        cls.desk = ui.Desk()
        cls.canvas = pygame.Surface(ui.CANVAS_SIZE)

    def setUp(self):
        self.v = docked("London", 1000)
        self.v.hours = 20
        self.port = PortScreen(self.desk)
        self.book = self.port.book = LedgerPanel(self.desk)
        self.port.visit(self.v)
        self.port.tab = [k for k, _ in self.port.tabs].index("inn")
        self.port.sections["inn"] = 1

    def click(self, action):
        choices = inn_dialogue.choices(self.port.dialogue_box(), self.port.conversation, self.desk.fonts)
        rect = next(rect for rect, name, _ in choices if name == action)
        self.port.handle_click(rect.center, False, self.v, ())

    def test_sailor_three_items_one_charge(self):
        v = self.v
        v.at_table = lambda port: "sailor"
        v.weather_wise = lambda: "You read the signs and reckon on an ordinary winter."
        v.unheard = [(v.day, "Fire swept through Visby.", "Visby")]
        self.click("buy")
        talk = self.port.conversation
        self.assertEqual([p.entry for p in talk.pages], v.news[:3][::-1])
        self.assertEqual(len(talk.pages), 3)
        self.assertFalse(talk.current.quoted)
        self.port.handle_key(key(pygame.K_b), v, ())
        self.click("next")
        self.assertEqual(talk.current.words, "Fire swept through Visby.")
        self.click("read")
        self.assertEqual(self.book.reader.paragraphs, [talk.current.entry[2]])
        self.book.handle_key(key(pygame.K_RIGHT), v)
        self.assertEqual(self.book.reader.index, 2)
        self.book.handle_key(key(pygame.K_ESCAPE), v)
        self.assertFalse(self.book.open)
        self.assertEqual(talk.index, 1)
        self.click("back")
        for code in (pygame.K_RETURN, pygame.K_SPACE, pygame.K_1):
            self.port.handle_key(key(code), v, ())
        self.assertIsNone(self.port.conversation)
        self.assertEqual(v.hold.coins, 1000 - GOSSIP_PRICE)
        self.assertEqual(v.port_hours, PORT_TIME["inn"])

    def test_merchant_price_then_book(self):
        v = self.v
        v.at_table = lambda port: "merchant"
        v.book_port = lambda: "Brugge"
        v.nao_index()
        with patch.dict(BOOK, rumour=1):
            self.port.act(v, (), 0, 0)
        talk = self.port.conversation
        self.assertEqual(len(talk.pages), 2)
        self.assertIn("merchant from", talk.current.entry[2])
        self.click("next")
        self.assertIn(BOOK["title"], talk.current.words)
        self.assertEqual(talk.current.entry, v.news[0])
        self.port.handle_key(key(pygame.K_RIGHT), v, ())
        self.assertIsNone(self.port.conversation)
        self.assertEqual(self.port.key, "bank")

    def test_tale_keeps_the_teller_and_one_ledger_entry(self):
        v = self.v
        v.at_table = lambda port: None if v.tale_told else "seadog-2"
        self.click("buy")
        talk = self.port.conversation
        self.assertIsNone(v.seadog)
        self.assertEqual(len(talk.pages), 3)
        self.assertEqual(self.port.guest(v), "seadog-2")
        self.assertEqual(len(v.news), 1)
        owed = v.port_hours
        for index in range(3):
            self.port.draw(self.canvas, v, (), (0, 0))
            v.hours += v.pass_port_time(talk.time_step(v, 10))
            if index == 1:
                self.click("read")
                self.assertEqual(self.book.reader.paragraphs, [p.words for p in talk.pages])
                self.book.draw(self.canvas, v, (0, 0))
                self.book.handle_click((0, 0))
                self.click("back")
                self.assertAlmostEqual(talk.time_step(v, 10), 0)
                self.click("next")
            self.click("next")
        v.hours += v.pass_port_time(10)
        self.assertAlmostEqual(v.hours, 20 + owed)
        self.assertIsNone(self.port.guest(v))

    def test_all_tales_are_complete(self):
        for tale in LORE["tales"]:
            words = " ".join(tale["words"].split())
            parts = inn_dialogue.passages(tale["title"], words)
            self.assertEqual(len(parts), 3, tale["title"])
            self.assertEqual(" ".join(parts), words)

    def test_saved_price_and_date_survive_newer_news_and_filtering(self):
        v = self.v
        v.hours = 24 * 42 + 13.5
        v.tell("rumour", "A merchant from Brugge says ale sells there for 18, 6 more than it costs in London.")
        v = save.to_voyage(save.voyage(v))
        v.hours += 48
        v.tell("news", "Word from the quay.")
        b = self.book
        b.open, b.page = True, "News"
        b.handle_key(key(pygame.K_4), v)
        b.draw(self.canvas, v, (-1, -1))
        b.handle_click(b.news_rows[0][0].center)
        self.assertEqual(b.reader.heard, f"Heard {almanac.date(42)}  ·  Day 43  ·  13:30")
        self.assertEqual(b.reader.prices[0][1], "12 coins")
        self.assertEqual(b.reader.prices[-1], ("Difference per bale", "+6 coins", ui.GREEN_INK))
        b.draw(self.canvas, v, (0, 0))
        b.handle_key(key(pygame.K_ESCAPE), v)
        self.assertTrue(b.open)
        self.assertEqual(b.filter, "rumour")
        b.handle_key(key(pygame.K_RETURN), v)
        self.assertEqual(b.reader.title, "Ale to Brugge")

    def test_long_entry_is_complete_and_can_be_paged(self):
        words = "A long report from the counting house. " * 90
        self.v.tell("ventures", words)
        self.book.read(self.v.news)
        reader = self.book.reader
        self.assertGreater(reader.last, 0)
        self.assertEqual(" ".join(reader.lines), words.strip())
        self.book.handle_key(key(pygame.K_PAGEDOWN), self.v)
        self.assertEqual(reader.page, 1)
        self.book.handle_key(key(pygame.K_PAGEUP), self.v)
        self.assertEqual(reader.page, 0)

    def test_next_note_respects_filter_and_is_stable_when_news_arrives(self):
        for i in range(40):
            self.v.tell("rumour" if i % 2 else "news", f"Report {i}.")
        b = self.book
        b.open, b.page, b.filter = True, "News", "rumour"
        b.draw(self.canvas, self.v, (-1, -1))
        b.handle_click(b.news_rows[1][0].center)
        reader = b.reader
        self.assertEqual(len(reader.notes), 20)
        self.assertEqual(reader.paragraphs, ["Report 37."])
        self.v.tell("rumour", "A later report.")
        b.handle_click(next(r.center for r, _, action in reader.buttons() if action == "next"))
        self.assertEqual(reader.paragraphs, ["Report 35."])
        b.handle_key(key(pygame.K_LEFT), self.v)
        self.assertEqual(reader.index, 1)
        b.handle_key(key(pygame.K_RIGHT), self.v)
        self.assertEqual(reader.index, 2)
        reader.show(19)
        b.handle_key(key(pygame.K_RIGHT), self.v)
        self.assertEqual(reader.paragraphs, ["Report 1."])
        b.handle_click(next(r.center for r, _, action in reader.buttons() if action == "close"))
        self.assertIsNone(b.reader)
        self.assertTrue(b.open)
        self.assertEqual(b.filter, "rumour")
