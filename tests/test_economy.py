"""Finishing the economy (0.35): investing in industry at the counting house, wars and crises among the
realms, the chart cache, the Lisbon yard's caravel and the world's outer edge."""
import os
from pathlib import Path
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
from gamedata import ECONOMY
from nations import NATIONS, UPKEEP
from sailing import HOURS_PER_DAY, INDUSTRY_RULES, Voyage, chart_for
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


def dawn(voyage):
    """A day passes, as the clock turns it over."""
    voyage.hours += HOURS_PER_DAY
    voyage.day += 1
    voyage.new_day()


def standing_in(voyage, port, industry):
    """Pay a whole project for an industry and let the days pass until it stands."""
    voyage.invest(industry, voyage.industry_price(industry))
    entry = voyage.projects[port][-1]
    while not voyage.standing(entry):
        dawn(voyage)
    return entry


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

    def test_beginning_one_starts_a_project_and_wins_the_realm_s_favour(self):
        voyage = docked("London")
        industry, product = voyage.investable("London")[0]
        coins, name = voyage.hold.coins, voyage.name_with(NATION_OF["London"])
        voyage.invest(industry, 500)
        self.assertEqual(voyage.hold.coins, coins - 500)
        self.assertEqual(voyage.projects["London"], [[industry.key, product.key, 500, 500, None]])
        self.assertEqual(voyage.funded("London"), [])
        self.assertGreater(voyage.name_with(NATION_OF["London"]), name)
        self.assertIn("merchants of London", voyage.notice)

    def test_the_merchants_fund_it_slowly_then_it_takes_weeks_to_build(self):
        voyage = docked("London")
        industry, product = voyage.investable("London")[0]
        voyage.invest(industry, 100)
        entry = voyage.projects["London"][0]
        price = voyage.industry_price(industry)
        dawn(voyage)
        self.assertGreater(entry[2], 100)
        self.assertLess(entry[2], price)
        self.assertEqual(entry[3], 100)
        days = 1
        while entry[4] is None:
            dawn(voyage)
            days += 1
        self.assertGreater(days, 30)  # months of the merchants' coins
        self.assertEqual(entry[4], voyage.day + voyage.build_days(industry))
        self.assertGreaterEqual(voyage.build_days(industry), INDUSTRY_RULES["build"])
        listing = voyage.markets["London"][product]
        usual = listing.usual
        while not voyage.standing(entry):
            self.assertEqual(voyage.funded("London"), [])
            dawn(voyage)
        self.assertEqual(voyage.funded("London"), [industry.key])
        self.assertGreater(listing.usual, usual)
        self.assertIn(industry.key, voyage.funded_towns()["London"])

    def test_your_share_buys_its_good_cheaper_there_up_to_a_fifth_off(self):
        voyage = docked("London")
        industry, product = voyage.investable("London")[0]
        self.assertEqual(voyage.discount("London", product), 0)
        standing_in(voyage, "London", industry)
        self.assertAlmostEqual(voyage.discount("London", product), INDUSTRY_RULES["discount"])
        self.assertEqual(INDUSTRY_RULES["discount"], 0.2)
        # Half of it is half the discount.
        other = docked("London")
        other.invest(industry, voyage.industry_price(industry) // 2)
        entry = other.projects["London"][0]
        while not other.standing(entry):
            dawn(other)
        self.assertAlmostEqual(other.discount("London", product), 0.1, places=2)
        # And the market charges it.
        listing = voyage.markets["London"][product]
        listing.stock = max(listing.stock, 10)
        cheap, _ = voyage.prices("London", product, listing)
        coins = voyage.hold.coins
        voyage.trade(product, True, 1)
        self.assertEqual(voyage.hold.coins, coins - cheap)
        voyage.projects["London"][0][3] = 0
        dear, _ = voyage.prices("London", product, listing)
        self.assertGreater(dear, cheap)

    def test_it_belongs_to_the_realm_and_raises_its_prosperity(self):
        voyage = docked("London")
        realm = NATION_OF["London"]
        industries = voyage.realm_industries(realm)
        self.assertEqual(voyage.raised().get("London", 0), 0)
        industry, _ = voyage.investable("London")[0]
        others = {name: level for name, level in voyage.prosperity.items() if name != "London"}
        standing_in(voyage, "London", industry)
        voyage.prosperity.update(others)  # the realm's other towns as they were, so only London's change counts
        self.assertEqual(voyage.raised()["London"], INDUSTRY_RULES["prosperity"])
        self.assertGreaterEqual(voyage.realm_industries(realm), industries + 1)
        import ledger
        self.assertFalse(hasattr(ledger.reckon(voyage), "industries"))

    def test_no_more_than_the_most_projects_in_one_port(self):
        voyage = docked("London", coins=0)
        industry, _ = voyage.investable("London")[0]
        voyage.invest(industry)
        self.assertNotIn("London", voyage.projects)
        self.assertIn("empty", voyage.notice)
        voyage.hold.coins = 100000
        for _ in range(INDUSTRY_RULES["most"] + 2):
            offered = voyage.investable("London")
            if offered:
                voyage.invest(offered[0][0])
        self.assertLessEqual(len(voyage.projects["London"]), INDUSTRY_RULES["most"])
        if len(voyage.projects["London"]) == INDUSTRY_RULES["most"]:
            self.assertEqual(voyage.investable("London"), [])

    def test_saving_keeps_the_projects(self):
        voyage = docked("London")
        industry, _ = voyage.investable("London")[0]
        voyage.invest(industry, 300)
        dawn(voyage)
        restored = save.to_voyage(save.voyage(voyage))
        self.assertEqual(restored.projects, voyage.projects)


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
        # The chips switch sections, by click or by [ and ].
        port.handle_click(port.section_rects()[1].center, False, voyage, ventures)
        self.assertEqual(port.section, "industry")
        offered = voyage.investable("London")
        self.assertEqual([row.name for row in port.rows(voyage, ventures)], [industry.name for industry, _ in offered])
        self.assertEqual(port.rows(voyage, ventures)[0].buttons[0].label, "Begin")
        port.lot = 0
        port.act(voyage, ventures, 1, False)  # begin the second with a hundred
        self.assertEqual([entry[0] for entry in voyage.projects["London"]], [offered[1][0].key])
        row = port.rows(voyage, ventures)[0]
        self.assertEqual((row.name, row.buttons[0].label), (offered[1][0].name, "Add"))
        port.act(voyage, ventures, 0, False)  # a hundred more
        self.assertEqual(voyage.projects["London"][0][3], 200)
        # Every row of every section draws, being funded, built and standing.
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        for stage in range(3):
            for index in range(len(SECTIONS["bank"])):
                port.sections["bank"] = index
                for at in range(len(port.rows(voyage, ventures))):
                    port.selected[port.view] = at
                    port.draw(canvas, voyage, ventures, (0, 0))
                    port.summary(voyage, ventures, at, port.rows(voyage, ventures))
            entry = voyage.projects["London"][0]
            if stage == 0:
                port.sections["bank"] = 1
                port.lot = len(port.lot_sizes) - 1
                port.act(voyage, ventures, 0, False)  # All: pays the rest
                self.assertIsNotNone(entry[4])
            elif stage == 1:
                while not voyage.standing(entry):
                    dawn(voyage)
        port.sections["bank"] = 1
        self.assertIn("off", port.rows(voyage, ventures)[0].yours)
        port.sections["bank"] = 0
        port.switch_section(-1)
        self.assertEqual(port.section, "warehouse")  # [ wraps round to the last section
        port.switch_section(-1)
        self.assertEqual(port.section, "shares")
        self.assertEqual(port.rows(voyage, ventures)[0].name, ventures[0].name)
        port.lot = 0
        port.act(voyage, ventures, 0, False)  # one share
        self.assertEqual(voyage.account.held(ventures[0]), 1)

    def test_the_close_view_stands_it_round_the_town_and_the_ledger_lists_it(self):
        from close import CloseView
        from ledger_ui import LedgerPanel
        import chart_blocks
        voyage = docked("London")
        industry, _ = voyage.investable("London")[0]
        standing_in(voyage, "London", industry)
        view = CloseView(voyage.chart, chart_blocks.Blocks(voyage.chart), voyage.prosperity, voyage.funded_towns())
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


class Garrisons(unittest.TestCase):
    def test_every_port_has_a_garrison_and_a_realm_s_power_is_their_sum(self):
        voyage = docked("London")
        for port in wars.PLACES:
            if NATION_OF.get(port):
                self.assertGreaterEqual(voyage.garrisons[port], wars.GARRISONS["least"])
        england = sum(men for port, men in voyage.garrisons.items() if NATION_OF[port] == "england")
        self.assertEqual(voyage.soldiers("england"), england)
        self.assertEqual(voyage.power("england"), england / 100)  # a point for every hundred soldiers
        # The sultan's mamluks outnumber their few towns' people.
        self.assertGreater(voyage.power("mamluks"), voyage.power("rasulids"))

    def test_at_war_a_realm_musters_and_the_weaker_loses_more(self):
        voyage = docked("London")
        england, france = voyage.power("england"), voyage.power("france")
        self.assertGreater(england, france)
        voyage.wars.append(["england", "france", 200])
        voyage.set_levies()
        for _ in range(40):
            dawn(voyage)
        self.assertGreater(voyage.power("england"), england)
        self.assertLess(voyage.garrisons["Harfleur"] / wars.usual_garrison("Harfleur"),
                        voyage.garrisons["London"] / wars.usual_garrison("London"))

    def test_at_peace_the_weaker_pays_the_stronger(self):
        voyage = docked("London")
        voyage.crowns["france"].treasury = 100000
        england, france = voyage.crowns["england"].treasury, voyage.crowns["france"].treasury
        words = voyage.make_peace("england", "france")
        paid = round(UPKEEP["france"] * wars.GARRISONS["indemnity"])
        self.assertEqual(voyage.crowns["france"].treasury, france - paid)
        self.assertEqual(voyage.crowns["england"].treasury, england + paid)
        self.assertIn("pays", words)

    def test_the_report_shows_power_and_the_port_s_garrison_while_it_is_fresh(self):
        from port_ui import PortScreen
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))
        voyage = docked("London")
        self.assertIsNone(voyage.port_report("London"))
        voyage.buy_report()
        entry = next(entry for entry in voyage.report["nations"] if entry[0] == "england")
        self.assertEqual(entry[8], round(voyage.power("england"), 1))
        self.assertEqual(entry[9], voyage.soldiers("england"))
        men, people, day = voyage.port_report("London")
        self.assertEqual((men, day), (voyage.garrisons["London"], voyage.day))
        self.assertGreater(people, 0)
        port = PortScreen(ui.Desk())
        port.visit(voyage)
        for tab in ("chancery", "market"):
            port.tab = [key for key, _ in port.tabs].index(tab)
            port.draw(pygame.Surface(ui.CANVAS_SIZE), voyage, (), (0, 0))
        voyage.day += ECONOMY["nations"]["report_fresh"] + 1
        self.assertIsNone(voyage.port_report("London"))

    def test_saving_keeps_the_garrisons_and_an_old_save_gets_them(self):
        voyage = docked("London")
        voyage.garrisons["London"] = 123
        data = save.voyage(voyage)
        self.assertEqual(save.to_voyage(data).garrisons["London"], 123)
        del data["garrisons"]
        self.assertEqual(save.to_voyage(data).garrisons, wars.garrisons())


class ChartCache(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.display.set_mode((1, 1))

    def test_a_painted_block_comes_back_from_the_cache_the_same(self):
        import chart_blocks
        chart = chart_for(SEA["biscay"])
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(os.environ,
                                                                       {"AGAINST_THE_CURRENT_CACHE": folder}):
            fresh = chart_blocks.Blocks(chart).art(1, 0)
            self.assertTrue(list(Path(folder).glob("biscay-*-blocks/1-0.png")))
            with mock.patch("chart_blocks.paint_block", side_effect=AssertionError("painted again")):
                cached = chart_blocks.Blocks(chart).art(1, 0)
        self.assertEqual(cached[1].tobytes(), fresh[1].tobytes())
        self.assertEqual(cached[2].tobytes(), fresh[2].tobytes())
        self.assertEqual(pygame.image.tobytes(cached[0], "RGB"), pygame.image.tobytes(fresh[0], "RGB"))

    def test_a_cache_that_cannot_be_written_only_paints(self):
        import chart_blocks
        chart = chart_for(SEA["biscay"])
        with tempfile.NamedTemporaryFile() as blocker, mock.patch.dict(
                os.environ, {"AGAINST_THE_CURRENT_CACHE": os.path.join(blocker.name, "charts")}):
            surface, kinds, bands = chart_blocks.Blocks(chart).block(0, 0)
        self.assertEqual(surface.get_width(), chart_blocks.BLOCK_PIXELS)

    def test_blocks_meet_without_a_seam(self):
        # The ground and water are worked out from the world, not the block: a block's pixels are the same as
        # the same place in a window painted across two blocks.
        import chart_blocks
        chart = chart_for(SEA["biscay"])
        fields = chart_blocks.TileFields(chart)
        size = chart_blocks.BLOCK_ART
        both = chart_blocks.colours(chart_blocks.Window(fields, chart.sea, 0, 0, size * 2, size), chart.sea)[0]
        # (A pixel's shading looks one pixel to the north-west, so the block's window starts one pixel early,
        # as blocks are painted with a margin.)
        right = chart_blocks.colours(chart_blocks.Window(fields, chart.sea, size - 1, 0, size + 1, size), chart.sea)[0]
        self.assertEqual(both[:, size:].tobytes(), right[:, 1:].tobytes())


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


    def test_freight_you_carry_shows_in_the_hold_and_the_guildhall_as_aboard(self):
        import hold_ui
        from port_ui import PortScreen
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))
        for port in ("Brugge", "London", "Bremen", "Calais", "Southampton"):  # wherever freight is posted
            voyage = docked(port)
            job = next((job for job in voyage.job_offers() if job.kind == "freight"), None)
            if job:
                break
        self.assertNotIn("aboard", job.brief())
        voyage.take_job(job)
        self.assertIn("aboard", job.brief(True))
        self.assertIn("In your hold", job.terms(True))
        panel = hold_ui.HoldPanel(ui.Desk())
        panel.draw(pygame.Surface(ui.CANVAS_SIZE), voyage, (0, 0))
        panel.handle_click(panel.row_rects(1)[0].center, voyage)  # a freight row sells nothing
        self.assertEqual(voyage.hold.freight, job.bales)
        port = PortScreen(ui.Desk())
        port.visit(voyage)
        port.tab = [key for key, _ in port.tabs].index("guildhall")
        port.switch_section(1)  # Yours
        row = port.rows(voyage, ())[0]
        self.assertIn("aboard", row.cells[0][1])


if __name__ == "__main__":
    unittest.main()
