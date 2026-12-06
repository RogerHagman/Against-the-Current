"""Finishing the economy (0.35): investing in industry at the counting house, wars and crises among the
realms, the chart cache, the Lisbon yard's caravel and the world's outer edge."""
import os
import tempfile
import unittest
from random import Random
from unittest import mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame
from pygame import Vector2

import save
import trades
import ui
import wars
from nations import NATIONS, UPKEEP
from sailing import INDUSTRY_RULES, Voyage, chart_for
from seas import NATION_OF, SEAS

SEA = {sea.key: sea for sea in SEAS}


def docked(port, coins=20000):
    """A voyage docked at a port of any sea."""
    sea = next(sea for sea in SEA.values() if port in sea.port_names.values())
    chart = chart_for(sea)
    voyage = Voyage(chart, Random(3))
    voyage.hold.coins = coins
    voyage.position = next(place for place in chart.ports if place.name == port).position
    voyage.toggle_dock()
    return voyage


class Investing(unittest.TestCase):
    def test_london_s_counting_house_offers_industries_its_market_deals_in(self):
        voyage = docked("London")
        offered = voyage.investable("London")
        self.assertTrue(offered)
        listed = {product.key for product in voyage.markets["London"]}
        for industry, product in offered:
            self.assertIn(product.key, listed)
            self.assertIn(product.key, industry.goods)
            self.assertIn(industry.key, INDUSTRY_RULES["prices"])

    def test_funding_one_builds_it_adds_stock_and_lifts_the_town(self):
        voyage = docked("London")
        industry, product = voyage.investable("London")[0]
        listing = voyage.markets["London"][product]
        usual, coins, prosperity = listing.usual, voyage.hold.coins, voyage.prosperity["London"]
        before = voyage.industries("London")
        voyage.invest(industry)
        price = INDUSTRY_RULES["prices"][industry.key]
        self.assertEqual(voyage.hold.coins, coins - price)
        self.assertEqual(listing.usual, usual + max(1, round(usual * INDUSTRY_RULES["stock"])))
        self.assertGreater(voyage.prosperity["London"], prosperity)
        self.assertEqual(voyage.funded("London"), [industry.key])
        self.assertIn(industry.key, voyage.industries("London") | before)
        self.assertIn("You fund", voyage.notice)

    def test_it_pays_every_dawn_more_when_its_good_sells_dear(self):
        voyage = docked("London")
        industry, product = voyage.investable("London")[0]
        voyage.invest(industry)
        price = INDUSTRY_RULES["prices"][industry.key]
        listing = voyage.markets["London"][product]
        daily = voyage.industry_income()
        self.assertGreater(daily, 0)
        deposit = voyage.account.deposit
        voyage.new_day()
        self.assertGreater(voyage.account.deposit, deposit)
        listing.level = 1.8  # a boom in it
        self.assertGreater(voyage.industry_yield("London", industry.key, price, product.key), daily)

    def test_no_more_than_the_most_in_one_port_and_never_on_credit(self):
        voyage = docked("London", coins=100)
        industry, _ = voyage.investable("London")[0]
        voyage.invest(industry)
        self.assertEqual(voyage.funded("London"), [])
        self.assertIn("short", voyage.notice)
        voyage.hold.coins = 100000
        for _ in range(INDUSTRY_RULES["most"] + 2):
            offered = voyage.investable("London")
            if offered:
                voyage.invest(offered[0][0])
        self.assertLessEqual(len(voyage.funded("London")), INDUSTRY_RULES["most"])
        if len(voyage.funded("London")) == INDUSTRY_RULES["most"]:
            self.assertEqual(voyage.investable("London"), [])

    def test_the_ledger_counts_them_and_saving_keeps_them(self):
        import ledger
        voyage = docked("London")
        worth = ledger.reckon(voyage).worth
        industry, _ = voyage.investable("London")[0]
        voyage.invest(industry)
        price = INDUSTRY_RULES["prices"][industry.key]
        reckoning = ledger.reckon(voyage)
        self.assertEqual(reckoning.industries, round(price * INDUSTRY_RULES["worth"]))
        self.assertEqual(reckoning.worth, worth - price + reckoning.industries)
        restored = save.to_voyage(save.voyage(voyage))
        self.assertEqual(restored.invested, voyage.invested)
        self.assertEqual(restored.industry_income(), voyage.industry_income())


class InvestingOnScreen(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))

    def test_the_counting_house_splits_into_account_industry_and_shares(self):
        from port_ui import PortScreen, SECTIONS
        from sailing import PortTraffic
        voyage = docked("London")
        ventures = PortTraffic(voyage.chart).ventures
        port = PortScreen(ui.Desk())
        port.visit(voyage)
        port.tab = [key for key, _ in port.tabs].index("bank")
        self.assertEqual(port.section, "account")
        self.assertEqual([row.name for row in port.rows(voyage, ventures)], ["Deposit", "Loan"])
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        for index in range(len(SECTIONS["bank"])):
            port.sections["bank"] = index
            for row in range(len(port.rows(voyage, ventures))):
                port.selected[port.view] = row
                port.draw(canvas, voyage, ventures, (0, 0))
                port.summary(voyage, ventures, row, port.rows(voyage, ventures))
        # The chips switch sections, by click or by [ and ].
        port.handle_click(port.section_rects()[1].center, False, voyage, ventures)
        self.assertEqual(port.section, "industry")
        offered = voyage.investable("London")
        self.assertEqual([row.name for row in port.rows(voyage, ventures)], [industry.name for industry, _ in offered])
        port.act(voyage, ventures, 1, False)  # fund the second
        self.assertEqual(voyage.funded("London"), [offered[1][0].key])
        self.assertEqual(port.rows(voyage, ventures)[0].yours, f"{round(INDUSTRY_RULES['prices'][offered[1][0].key] * INDUSTRY_RULES['worth']):,}")
        port.switch_section(1)
        self.assertEqual(port.section, "shares")
        self.assertEqual(port.rows(voyage, ventures)[0].name, ventures[0].name)
        port.lot = 0
        port.act(voyage, ventures, 0, False)  # one share
        self.assertEqual(voyage.account.held(ventures[0]), 1)
        port.switch_section(1)
        self.assertEqual(port.section, "account")
        self.assertIn("Industries", [row.name for row in port.rows(voyage, ventures)])

    def test_the_close_view_stands_it_round_the_town_and_the_ledger_lists_it(self):
        from close import CloseView
        from ledger_ui import LedgerPanel
        import terrain
        voyage = docked("London")
        industry, _ = voyage.investable("London")[0]
        voyage.invest(industry)
        view = CloseView(voyage.chart, terrain.paint_chart(voyage.chart), voyage.prosperity, voyage.funded_towns())
        laid = [building.kind for building in view.towns["London"].buildings]
        self.assertIn(industry.key, laid)
        book = LedgerPanel(ui.Desk())
        for page in ("Assets", "Investments"):
            book.page = page
            book.draw(pygame.Surface(ui.CANVAS_SIZE), voyage, (0, 0))


class Wars(unittest.TestCase):
    def test_rivals_are_real_realms_sharing_a_sea(self):
        from seas import PORTS
        for a, b in wars.RIVALS:
            self.assertIn(a, NATIONS)
            self.assertIn(b, NATIONS)
            self.assertTrue(any({a, b} <= {port.nation for port in ports} for ports in PORTS.values()), (a, b))

    def test_wars_break_out_run_their_course_and_end_in_peace(self):
        held, crises = [], {}
        random = Random(4)
        seen = set()
        for _ in range(3000):
            for kind, _, _ in wars.new_day(held, crises, random, list(NATIONS)):
                seen.add(kind)
        self.assertEqual(seen, {"war", "peace", "crisis", "over"})
        low, high = wars.RULES["days"]
        for war in held:
            self.assertLessEqual(war[2], high)

    def war(self, voyage, a="england", b="france"):
        """Make two realms go to war at the next dawn, and nothing else happen."""
        def outbreak(held, crises, random, realms):
            held.append([a, b, 90])
            return [("war", (a, b), None)]
        with mock.patch("wars.new_day", side_effect=outbreak):
            voyage.new_day()

    def test_a_war_raises_customs_and_moves_prices(self):
        voyage = docked("London")
        crown = voyage.crowns["england"]
        customs = voyage.customs("London")
        raw = voyage.trades["London"]["raw materials"]
        self.war(voyage)
        self.assertTrue(wars.at_war(voyage.wars, "france", "england"))
        self.assertAlmostEqual(crown.levy, wars.RULES["levy"])
        self.assertGreater(voyage.customs("London"), customs)
        self.assertGreater(voyage.trades["London"]["raw materials"], raw)
        self.assertGreater(voyage.trades["Harfleur"]["raw materials"], 1.0)
        # While it lasts, the trades rest higher, so they stay up.
        lifted = wars.lift(voyage.wars, voyage.crises, "england")
        self.assertGreater(trades.resting("raw materials", lift=lifted), trades.resting("raw materials"))
        self.assertIn("at war", voyage.crowns["england"].news)
        self.assertTrue(any("are at war" in words for _, _, words in voyage.news))  # this sea's war, told at once

    def test_a_war_drains_its_treasury(self):
        quiet, fighting = docked("London"), docked("London")
        self.war(fighting)
        with mock.patch("wars.new_day", return_value=[]):
            quiet.new_day()
            for _ in range(20):
                quiet.new_day()
                fighting.new_day()
        for realm in ("france", "england"):  # the levy brings in less than the war costs
            self.assertLess(fighting.crowns[realm].treasury, quiet.crowns[realm].treasury - UPKEEP[realm] * 5)

    def test_an_enemy_flag_may_not_trade_or_take_jobs(self):
        from market import WARES
        voyage = docked("London")
        voyage.flag = "france"
        self.war(voyage)
        product = next(product for product in voyage.on_offer("London") if product in WARES)
        coins = voyage.hold.coins
        voyage.trade(product, True, 1)
        self.assertEqual(voyage.hold.coins, coins)
        self.assertIn("at war", voyage.notice)
        offers = voyage.job_offers()
        if offers:
            self.assertTrue(voyage.job_blocker(offers[0]))
        voyage.flag = "england"
        voyage.trade(product, True, 1)
        self.assertLess(voyage.hold.coins, coins)

    def test_the_chancery_reports_who_is_at_war(self):
        from port_ui import PortScreen
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))
        voyage = docked("London")
        self.war(voyage)
        voyage.buy_report()
        entry = next(entry for entry in voyage.report["nations"] if entry[0] == "england")
        self.assertIn("at war with the Kingdom of France", entry[7])
        port = PortScreen(ui.Desk())
        port.visit(voyage)
        port.tab = [key for key, _ in port.tabs].index("chancery")
        port.draw(pygame.Surface(ui.CANVAS_SIZE), voyage, (), (0, 0))
        port.ledger_focus = "england"
        self.assertIn("at war", port.summary(voyage, (), 0, port.rows(voyage, ())))

    def test_a_crisis_costs_its_realm_and_lifts_its_trades(self):
        voyage = docked("London")
        treasury = voyage.crowns["england"].treasury
        food = voyage.trades["London"]["foodstuffs"]

        def harvest(held, crises, random, realms):
            crises["england"] = [0, 40]
            return [("crisis", ("england",), 0)]
        with mock.patch("wars.new_day", side_effect=harvest):
            voyage.new_day()
        self.assertLess(voyage.crowns["england"].treasury, treasury)
        self.assertGreater(voyage.trades["London"]["foodstuffs"], food)
        self.assertIn("harvest", voyage.strife_words("england"))

    def test_saving_keeps_the_wars_and_their_levies(self):
        voyage = docked("London")
        self.war(voyage)
        voyage.crises["sweden"] = [1, 30]
        restored = save.to_voyage(save.voyage(voyage))
        self.assertEqual(restored.wars, voyage.wars)
        self.assertEqual(restored.crises, voyage.crises)
        self.assertAlmostEqual(restored.crowns["england"].levy, wars.RULES["levy"])
        self.assertAlmostEqual(restored.crowns["sweden"].levy, wars.CRISES[1]["levy"])


class ChartCache(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.display.set_mode((1, 1))

    def test_a_painted_chart_comes_back_from_the_cache_the_same(self):
        import terrain
        chart = chart_for(SEA["biscay"])
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ,
                                                                       {"AGAINST_THE_CURRENT_CACHE": folder}):
            fresh = terrain.paint_chart(chart)
            self.assertTrue(list(terrain.cache_dir().glob("biscay-*.png")))
            with mock.patch("terrain.paint_art", side_effect=AssertionError("painted again")):
                cached = terrain.paint_chart(chart)
        self.assertEqual(cached.size, fresh.size)
        self.assertEqual(cached.kinds, fresh.kinds)
        self.assertEqual(cached.water_band, fresh.water_band)
        self.assertEqual(pygame.image.tobytes(cached.surface, "RGB"), pygame.image.tobytes(fresh.surface, "RGB"))

    def test_a_cache_that_cannot_be_written_only_paints(self):
        import terrain
        chart = chart_for(SEA["biscay"])
        with tempfile.NamedTemporaryFile() as blocker, mock.patch.dict(
                os.environ, {"AGAINST_THE_CURRENT_CACHE": os.path.join(blocker.name, "charts")}):
            painted = terrain.paint_chart(chart)
        self.assertEqual(painted.surface.get_width(), painted.size[0] * terrain.PAINT_PIXEL)


class Fixes(unittest.TestCase):
    def test_the_world_s_outer_edge_does_no_harm(self):
        chart = chart_for(SEA["red_sea"])
        voyage = Voyage(chart, Random(3))
        cols, rows = chart.size
        column = next(x for x in range(cols) if chart.is_navigable(Vector2(x + 0.5, rows - 0.6))
                      and chart.is_navigable(Vector2(x + 0.5, rows - 1.4)))
        voyage.position = Vector2(column + 0.5, rows - 0.65)
        impact = voyage.move(Vector2(0, 0.5), Vector2(0, 30))
        self.assertEqual(impact, 0.0)
        self.assertLess(voyage.position.y, rows)
        self.assertFalse(chart.is_navigable(Vector2(column + 0.5, rows - 0.15)))
        self.assertTrue(chart.is_navigable(Vector2(column + 0.5, rows - 0.15), edge=False))

    def test_the_iberian_yard_builds_a_carvel_hull(self):
        import north_art
        from port_ui import SCENE_SIZE
        pygame.display.init()
        pygame.display.set_mode((1, 1))
        south = north_art.shipyard(SCENE_SIZE, "Lisbon", south=True)
        north = north_art.shipyard(SCENE_SIZE, "London")
        colours = lambda image: {tuple(image.get_at((x, y)))[:3] for x in range(0, image.get_width(), 2)
                                 for y in range(image.get_height() // 3, image.get_height() * 2 // 3, 2)}
        self.assertIn(north_art.PITCH, colours(south))  # caulked seams
        self.assertNotIn(north_art.PITCH, colours(north))  # clinker laps instead


if __name__ == "__main__":
    unittest.main()
