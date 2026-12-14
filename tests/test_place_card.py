"""Clicking a building in the close view opens its card: a painting, the port and realm, and what it is for."""
import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame
from pygame import Vector2

import ui
from tests.test_economy import docked


class PlaceCards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))

    def test_every_industry_and_landmark_has_its_painting(self):
        from place_card import LANDMARKS, closeup_file
        from town import INDUSTRIES
        for industry in INDUSTRIES:
            self.assertIsNotNone(closeup_file(industry.key, industry.styles[0]), industry.key)
        for kind in list(LANDMARKS) + ["market", "shipyard", "bank", "inn"]:
            for style in ("north", "south", "levant"):
                self.assertIsNotNone(closeup_file(kind, style), (kind, style))
        self.assertNotEqual(closeup_file("market", "north"), closeup_file("market", "levant"))

    def test_hiding_building_labels_keeps_industries_and_port_names(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        from close import CloseView
        voyage = docked("London")
        port = voyage.docked
        town = SimpleNamespace(landing=port.position,
                               labels=[((70, 80), "Market", "amenity"), ((140, 80), "Mill", "industry")])
        view = SimpleNamespace(chart=SimpleNamespace(ports=[port]), towns={"London": town},
                               to_screen=lambda point: (160, 120))
        fonts = {name: Mock(wraps=font) for name, font in ui.load_fonts().items()}
        CloseView.draw_labels(view, pygame.Surface((320, 240)), voyage, fonts, building_labels=False)
        fonts["small"].render.assert_not_called()
        self.assertEqual(fonts["italic"].render.call_args.args[0], "Mill")
        self.assertEqual(fonts["market_title"].render.call_args.args[0], "London")

    def test_a_click_finds_the_building_drawn_there(self):
        import chart_blocks
        from close import CloseView
        from place_card import building_at
        from town import CELL
        voyage = docked("London")
        view = CloseView(voyage.chart, chart_blocks.Blocks(voyage.chart), voyage.prosperity)
        market = next(b for b in view.towns["London"].buildings if b.kind == "market")

        class Looking:  # the view as drawn, one art pixel to a screen pixel from the world's corner
            towns = view.towns

            @staticmethod
            def position_at(point):
                return Vector2(point) / CELL

        self.assertEqual(building_at(Looking, (market.x, market.y - 8)), ("London", market))
        self.assertIsNone(building_at(Looking, (2, 2)))

    def test_shipyard_card_lists_the_ships_for_sale(self):
        from types import SimpleNamespace
        from place_card import PlaceCard
        voyage = docked("Aden")
        rows, _ = PlaceCard(ui.Desk()).facts(voyage, "Aden", SimpleNamespace(kind="shipyard"))
        self.assertIn(("Builds", ", ".join(ship.name for ship in voyage.shipwright()), None), rows)

    def test_its_card_names_the_port_and_realm(self):
        import chart_blocks
        from close import CloseView
        from place_card import PlaceCard
        voyage = docked("London")
        view = CloseView(voyage.chart, chart_blocks.Blocks(voyage.chart), voyage.prosperity)
        card = PlaceCard(ui.Desk())
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        kinds = set()
        for building in view.towns["London"].buildings:
            if building.ground or building.kind in ("house", "pier", "lot") or building.kind in kinds:
                continue
            kinds.add(building.kind)
            card.show("London", building)
            card.draw(canvas, voyage, (0, 0))
            rows, nation = card.facts(voyage, "London", building)
            self.assertEqual(rows[0][1], "London")
            self.assertIn("England", rows[1][1])
        self.assertTrue({"market", "church", "guildhall", "chancery"} <= kinds)
        card.handle_click(card.rect().center)
        self.assertTrue(card.open)
        card.handle_click((5, 5))
        self.assertFalse(card.open)


if __name__ == "__main__":
    unittest.main()
