"""The captain's ledger: what you're worth, reckoned only as well as you can read the markets; the worth
written each dawn; the marks of what moved it; and the book itself, opened with L."""
import json
import unittest
from random import Random

import pygame

import ledger
import save
import ui
from bank import Venture
from ledger_ui import LedgerPanel, assets_height, fit_assets, nice_step
from market import GOODS
from sailing import MAX_HULL, PortTraffic
from tests.test_data import docked_at
from tests.test_nations import Quiet
from tests.test_play import Script, key
from vessels import JALBA, trade_in


def with_cargo(skilled):
    """Docked at Jeddah on a jalba, with spices aboard bought for next to nothing, and a bookkeeper or not."""
    voyage = docked_at("Jeddah", coins=200000)
    voyage.buy_vessel(JALBA)
    if skilled:
        voyage.hire_bookkeeper()
    spices = GOODS["spices"]
    voyage.hold.wares[spices] = 10
    voyage.hold.paid[spices] = 100.0
    voyage.random = Quiet()
    return voyage



def sit_with(voyage, who):
    """Move the clock to the next hour when `who` sits at the back room's table."""
    port = voyage.docked.name
    start = int(voyage.hours) + 1
    voyage.hours = next(hour + 0.5 for hour in range(start, start + 24 * 7)
                        if voyage.at_table(port, hour + 0.5) == who)

class Reckoning(unittest.TestCase):
    def test_worth_adds_what_you_own_and_takes_what_you_owe(self):
        voyage = with_cargo(skilled=False)
        voyage.deposit(5000)
        voyage.borrow(2000)
        venture = Venture("Saint Mary", "Jeddah")
        voyage.ventures.append(venture)
        voyage.account.shares[venture.name] = 3
        reckoning = ledger.reckon(voyage)
        self.assertEqual(reckoning.ship, trade_in(JALBA, MAX_HULL))
        self.assertEqual(reckoning.deposit, 5000)
        self.assertEqual(reckoning.debt, 2000)
        self.assertEqual([(entry[0], entry[1]) for entry in reckoning.shares], [(venture, 3)])
        self.assertEqual(reckoning.worth, reckoning.purse + 100 + reckoning.ship + 5000
                         + reckoning.shares[0][2] - 2000)

    def test_an_untrained_captain_counts_cargo_at_cost(self):
        reckoning = ledger.reckon(with_cargo(skilled=False))
        self.assertEqual([(ware.units, ware.cost, ware.fetch) for ware in reckoning.wares], [(10, 100, None)])
        self.assertTrue(reckoning.at_cost)

    def test_a_bookkeeper_prices_cargo_at_the_last_market(self):
        voyage = with_cargo(skilled=True)
        reckoning = ledger.reckon(voyage)
        spices = GOODS["spices"]
        fetch = voyage.prices("Jeddah", spices, voyage.buyer("Jeddah", spices))[1]
        self.assertEqual(reckoning.market, "Jeddah")
        self.assertEqual(reckoning.wares[0].fetch, fetch * 10)
        self.assertFalse(reckoning.at_cost)

    def test_with_no_market_seen_even_a_bookkeeper_counts_at_cost(self):
        voyage = with_cargo(skilled=True)
        voyage.last_market = None
        self.assertIsNone(ledger.reckon(voyage).wares[0].fetch)

    def test_reckoning_a_ware_the_market_doesn_t_list_sets_up_no_buyer(self):
        voyage = with_cargo(skilled=True)
        silk = GOODS["silk"]
        voyage.hold.wares[silk] = 2
        voyage.hold.paid[silk] = 50.0
        rare = {port: dict(listings) for port, listings in voyage.rare.items()}
        ledger.reckon(voyage)
        self.assertEqual({port: dict(listings) for port, listings in voyage.rare.items()}, rare)

    def test_a_day_s_costs_and_how_long_the_purse_lasts(self):
        voyage = with_cargo(skilled=True)
        voyage.hire(10)
        voyage.borrow(1000)
        costs = dict(ledger.daily_costs(voyage))
        self.assertEqual(costs["Wages for 10 sailors"], -50)  # 35 a week each
        bookkeeper = voyage.officer("bookkeeper")
        self.assertEqual(costs[f"{bookkeeper.name}, bookkeeper"], -bookkeeper.wage)
        self.assertLess(costs["Interest on the loan"], 0)

    def test_interest_too_small_to_make_a_coin_is_left_out(self):
        voyage = docked_at("Jeddah", coins=200)
        voyage.deposit(4)
        self.assertEqual(ledger.daily_costs(voyage), [])


class WrittenEachDawn(unittest.TestCase):
    def test_each_dawn_writes_the_day_s_worth(self):
        voyage = with_cargo(skilled=False)
        for _ in range(3):
            voyage.day += 1
            voyage.new_day()
        self.assertEqual([day for day, _ in voyage.worth_days], [1, 2, 3])
        self.assertEqual(voyage.worth_days[-1][1], ledger.reckon(voyage).worth)
        ledger.record_day(voyage)  # the same day again: written over, not twice
        self.assertEqual(len(voyage.worth_days), 3)

    def test_the_ledger_is_saved(self):
        voyage = with_cargo(skilled=True)
        voyage.day += 1
        voyage.new_day()
        voyage.random = Random(2)  # a real one, to be saved
        again = save.to_voyage(save.voyage(voyage))
        self.assertEqual(again.worth_days, voyage.worth_days)
        self.assertEqual(again.ledger_marks, voyage.ledger_marks)
        self.assertEqual(again.last_market, "Jeddah")


class Marks(unittest.TestCase):
    def test_a_ship_bought_and_a_bookkeeper_hired(self):
        voyage = with_cargo(skilled=True)
        self.assertEqual([entry["kind"] for entry in ledger.shown(voyage)], ["ship", "ledger"])
        self.assertEqual(ledger.shown(voyage)[0]["title"], "Bought a jalba")

    def test_a_sale_is_marked_once_it_makes_or_loses_enough_and_lots_add_up(self):
        voyage = docked_at("Jeddah", coins=200000)
        spices = GOODS["spices"]
        voyage.hold.wares[spices] = 40
        voyage.hold.paid[spices] = 40.0  # one coin a bale: every sale is nearly all gain
        voyage.trade(spices, False, 1)
        self.assertEqual(ledger.shown(voyage), [])  # a small gain: kept as a tally, not shown
        while not ledger.shown(voyage):
            voyage.trade(spices, False, 1)
        sale = ledger.shown(voyage)[0]
        self.assertEqual(sale["title"], "Sold spices in Jeddah")
        self.assertGreaterEqual(sale["gain"], ledger.RULES["mark_sale_at"])
        self.assertEqual(sale["lines"][0], f"{sale['units']} bales")
        self.assertEqual(len([entry for entry in voyage.ledger_marks if entry.get("sale")]), 1)  # one mark

    def test_a_small_tally_from_an_earlier_day_is_forgotten(self):
        voyage = docked_at("Jeddah", coins=200000)
        ledger.mark_sale(voyage, "Jeddah", GOODS["spices"], 1, 10)
        voyage.day += 1
        ledger.mark(voyage, "ledger", "Something else")
        self.assertEqual([entry["title"] for entry in voyage.ledger_marks], ["Something else"])

    def test_a_venture_you_hold_shares_in_miscarries(self):
        voyage = docked_at("Jeddah")
        traffic = PortTraffic(voyage.chart, Random(1))
        ship = traffic.ships[0]
        port = next(port for port in voyage.chart.ports if GOODS["spices"] in voyage.markets[port.name])
        ship.cargo = (GOODS["spices"], 20, 1200)
        ship.port = ship.destination = port
        voyage.account.shares[ship.venture.name] = 4
        traffic.random = Quiet(roll=0.0)  # the first hazard, for certain
        traffic.arrive(ship, voyage.markets, voyage.account, voyage.crowns, voyage)
        mark = ledger.shown(voyage)[-1]
        self.assertEqual((mark["kind"], mark["title"]), ("wreck", "A venture miscarried"))
        self.assertIn(ship.venture.name, mark["lines"][0])
        self.assertIn("your 4 shares: -", mark["lines"][1])

    def test_the_ledger_keeps_only_the_latest_marks(self):
        voyage = docked_at("Jeddah")
        for count in range(ledger.RULES["most_marks"] + 5):
            ledger.mark(voyage, "ledger", f"Mark {count}")
        self.assertEqual(len(voyage.ledger_marks), ledger.RULES["most_marks"])
        self.assertEqual(voyage.ledger_marks[-1]["title"], f"Mark {ledger.RULES['most_marks'] + 4}")


class TheBook(unittest.TestCase):
    def setUp(self):
        pygame.font.init()

    def test_up_and_down_step_through_the_marks(self):
        voyage = with_cargo(skilled=True)
        book = LedgerPanel(ui.Desk())
        book.toggle()
        book.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP), voyage)
        self.assertEqual(book.chosen, 0)  # from the latest (the bookkeeper) back to the ship
        book.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP), voyage)
        self.assertEqual(book.chosen, 0)
        book.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN), voyage)
        self.assertEqual(book.chosen, 1)

    def test_a_click_outside_the_book_shuts_it(self):
        book = LedgerPanel(ui.Desk())
        book.toggle()
        book.handle_click(book.rect().center)
        self.assertTrue(book.open)
        book.handle_click((5, 5))
        self.assertFalse(book.open)

    def test_a_crowded_page_sums_wares_first_then_shares(self):
        voyage = with_cargo(skilled=False)
        for name in ("wine", "herring", "cloth", "grain", "silk", "iron", "wool"):
            product = GOODS[name]
            voyage.hold.wares[product] = 2
            voyage.hold.paid[product] = 20.0
        for count in range(5):
            venture = Venture(f"Ship {count}", "Jeddah")
            voyage.ventures.append(venture)
            voyage.account.shares[venture.name] = 1
        voyage.deposit(500)
        voyage.borrow(300)
        reckoning = ledger.reckon(voyage)
        self.assertEqual(fit_assets(reckoning, 5000), (5, 3))
        roomy = assets_height(reckoning, 5, 3)
        self.assertEqual(fit_assets(reckoning, roomy - 1), (4, 3))  # a ware row goes first
        self.assertEqual(fit_assets(reckoning, assets_height(reckoning, 2, 3) - 1), (2, 2))  # then a share
        for room in (roomy - 300, 300):
            wares, shares = fit_assets(reckoning, room)
            self.assertTrue(assets_height(reckoning, wares, shares) <= room or (wares, shares) == (0, 1))  # or as few as it goes

    def test_the_net_worth_stays_on_a_crowded_page(self):
        voyage = with_cargo(skilled=False)
        for name in ("wine", "herring", "cloth", "grain", "silk", "iron", "wool"):
            voyage.hold.wares[GOODS[name]] = 1
            voyage.hold.paid[GOODS[name]] = 10.0
        for count in range(5):
            venture = Venture(f"Ship {count}", "Jeddah")
            venture.last = "Fitting out"
            voyage.ventures.append(venture)
            voyage.account.shares[venture.name] = 1
        voyage.deposit(500)
        voyage.borrow(300)
        book = LedgerPanel(ui.Desk())
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        page = book.pages()[0]
        written = book.draw_assets(canvas, page, voyage, ledger.reckon(voyage))
        self.assertLessEqual(written.bottom, page.bottom)

    def test_one_left_over_is_shown_not_summed(self):
        voyage = with_cargo(skilled=False)
        for name in ("wine", "herring", "cloth", "grain", "silk"):  # six kinds in all
            voyage.hold.wares[GOODS[name]] = 1
            voyage.hold.paid[GOODS[name]] = 10.0
        self.assertEqual(fit_assets(ledger.reckon(voyage), 5000)[0], 6)

    def test_round_steps_for_the_worth_line(self):
        self.assertEqual([nice_step(span) for span in (4, 30, 9000, 41000)], [1, 10, 5000, 20000])

    def test_l_opens_the_ledger_in_the_game_and_esc_shuts_it(self):
        import main as game
        from seas import RED_SEA
        drawn = []
        real_draw = LedgerPanel.draw

        def draw(panel, canvas, voyage, cursor):
            drawn.append(voyage.day)
            return real_draw(panel, canvas, voyage, cursor)

        LedgerPanel.draw = draw
        try:
            steps = {4: [key(pygame.K_l)], 6: [key(pygame.K_UP)], 8: [key(pygame.K_ESCAPE)], 12: []}
            with Script(steps, start_port=0):
                game.main(RED_SEA)
        finally:
            LedgerPanel.draw = real_draw
        self.assertEqual(len(drawn), 4)  # frames 4 to 7: open until Esc


def in_every_sea():
    """Docked at Jeddah with the merchant ships of every sea to buy into, as after reaching them all."""
    from sailing import chart_for
    from seas import SEAS
    voyage = docked_at("Jeddah", coins=200000)
    voyage.ventures[:] = [ship.venture for sea in SEAS for ship in PortTraffic(chart_for(sea), Random(1)).ships]
    return voyage


class Investments(unittest.TestCase):
    def setUp(self):
        pygame.font.init()

    def test_holdings_go_sea_by_sea_the_most_valuable_first(self):
        voyage = in_every_sea()
        baltic = [venture for venture in voyage.ventures if ledger.SEA_OF[venture.name].key == "baltic"]
        red = [venture for venture in voyage.ventures if ledger.SEA_OF[venture.name].key == "red_sea"]
        voyage.account.shares.update({baltic[0].name: 2, baltic[1].name: 5, red[2].name: 1})
        names = [holding.venture.name for holding in ledger.holdings(voyage)]
        self.assertEqual(names, [red[2].name, baltic[1].name, baltic[0].name])
        seas = {sea.key: (ships, held) for sea, ships, held, _ in ledger.by_sea(voyage)}
        self.assertEqual(seas["baltic"], (6, 2))
        self.assertEqual(seas["iberia"], (6, 0))

    def test_tab_turns_the_page_and_a_tab_s_click_opens_it(self):
        voyage = with_cargo(skilled=True)
        book = LedgerPanel(ui.Desk())
        book.toggle()
        book.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB), voyage)
        self.assertEqual(book.page, "Investments")
        book.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_UP), voyage)
        self.assertIsNone(book.chosen)  # the marks are on the Assets page
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        book.draw(canvas, voyage, (0, 0))
        assets = next(tab for tab, page in book.tabs if page == "Assets")
        book.handle_click(assets.center)  # above the book, but a tab: it stays open
        self.assertTrue(book.open)
        self.assertEqual(book.page, "Assets")

    def test_every_share_held_in_the_world_is_listed(self):
        voyage = in_every_sea()
        for venture in voyage.ventures:
            voyage.account.shares[venture.name] = 1
        book = LedgerPanel(ui.Desk())
        book.page = "Investments"
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        drawn = []
        real = ui.text

        def spy(surface, font, value, *rest, **named):
            drawn.append(value)
            return real(surface, font, value, *rest, **named)

        import ledger_ui
        ledger_ui.text = spy
        try:
            book.draw(canvas, voyage, (0, 0))
            # More ships than two columns hold: a page of them at a time, and the arrows turn to the rest.
            self.assertTrue(book.share_pager)
            for _ in range(10):
                book.handle_click(book.share_pager[1].center)
                book.draw(canvas, voyage, (0, 0))
        finally:
            ledger_ui.text = real
        from seas import SEAS
        self.assertEqual(len(ledger.holdings(voyage)), 6 * len(SEAS))
        named = {venture.name for venture in voyage.ventures if venture.name in drawn}
        self.assertEqual(len(named), len(voyage.ventures))  # every ship, by name, on one page or another


class TheFooterFits(unittest.TestCase):
    def test_crowded_keys_go_short_one_word_at_a_time(self):
        pygame.font.init()
        font = ui.load_fonts()["small"]
        keys = (("Up / Down", "Shake out / take in a reef"), ("E", "Dock at Southampton"), ("F11", "Full screen"),
                ("M", "Whole chart"))
        roomy = ui.fit_footer(font, keys, 5000)
        self.assertEqual(roomy, keys)
        shorter = (keys[0], keys[1], ("F11", "Full"), ("M", "Chart"))
        room = sum(font.size(key)[0] + 62 + font.size(action)[0] for key, action in shorter)
        self.assertEqual(ui.fit_footer(font, keys, room), shorter)  # the reef's words go last



class TheLog(unittest.TestCase):
    def setUp(self):
        pygame.font.init()
        pygame.display.init()
        pygame.display.set_mode((1, 1))

    def written(self, entries=60):
        voyage = with_cargo(skilled=False)
        voyage.said.clear()  # what setting her up said is not this log's
        log = ui.ShipLog()
        for index in range(entries):
            voyage.hours = 6 + index * 1.7
            voyage.notice = f"Entry {index}: " + "a long notice that runs on and on " * (index % 3)
            log.watch(voyage)
        return voyage, log

    def test_the_log_keeps_the_voyage_and_the_sidebar_its_latest(self):
        voyage, log = self.written(ui.LOG_SIZE + 20)
        self.assertEqual(len(log.entries), ui.LOG_SIZE)
        self.assertTrue(log.entries[0][1].startswith(f"Entry {ui.LOG_SIZE + 19}"))
        font = ui.Desk().fonts["small"]
        line = ui.clipped(font, log.entries[1][1], 300)
        self.assertLessEqual(font.size(line)[0], 300)
        self.assertTrue(line.endswith("…"))
        self.assertEqual(ui.clipped(font, "One reef.", 300), "One reef.")

    def test_the_ledger_pages_back_through_the_log(self):
        voyage, log = self.written()
        book = LedgerPanel(ui.Desk())
        book.log, book.page = log, "Log"
        book.toggle()
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        book.draw(canvas, voyage, (0, 0))
        spread = book.spans["Log"]
        self.assertTrue(10 < spread < 60)

        def press(key):
            book.handle_key(pygame.event.Event(pygame.KEYDOWN, key=key), voyage)

        press(pygame.K_DOWN)
        self.assertEqual(book.tops["Log"], 1)
        press(pygame.K_PAGEDOWN)
        self.assertEqual(book.tops["Log"], 1 + spread)
        for _ in range(10):
            press(pygame.K_PAGEDOWN)
        self.assertEqual(book.tops["Log"], 59)  # no further back than the first entry
        book.draw(canvas, voyage, (0, 0))
        press(pygame.K_HOME)
        self.assertEqual(book.tops["Log"], 0)
        book.log = ui.ShipLog()  # an empty log draws its page all the same
        book.draw(canvas, voyage, (0, 0))



class TheNews(unittest.TestCase):
    def setUp(self):
        pygame.font.init()
        pygame.display.init()
        pygame.display.set_mode((1, 1))

    def test_the_log_keeps_to_your_ship_and_the_news_keeps_the_rest(self):
        voyage = with_cargo(skilled=False)
        voyage.said.clear()
        log = ui.ShipLog()
        voyage.notice = "Anchor raised."
        log.watch(voyage)
        voyage.tell("ventures", "The Mubaraka reached Aden: 40 coins paid into your account.")
        log.watch(voyage)
        self.assertEqual(voyage.notice, "The Mubaraka reached Aden: 40 coins paid into your account.")
        voyage.hours += 1
        voyage.tell("news", "Plague in Suakin.", show=False)
        voyage.notice = "Plague in Suakin. 2 unpaid sailors deserted."  # a dawn's notice, news and ship together
        log.watch(voyage)
        self.assertEqual([words for _, words in log.entries], ["2 unpaid sailors deserted.", "Anchor raised."])
        self.assertEqual([tag for _, tag, _ in voyage.news], ["news", "ventures"])

    def test_two_notices_in_one_step_both_reach_the_log(self):
        voyage = with_cargo(skilled=False)
        voyage.said.clear()
        log = ui.ShipLog()
        voyage.notice = "Your purse couldn't pay the crew at dawn: 3 unpaid sailors deserted."
        voyage.notice = "She's overpressed, heeling hard and sagging to leeward. Take in a reef (Down)."
        log.watch(voyage)  # once a frame, after both
        self.assertEqual([words for _, words in log.entries][::-1], [
            "Your purse couldn't pay the crew at dawn: 3 unpaid sailors deserted.",
            "She's overpressed, heeling hard and sagging to leeward. Take in a reef (Down)."])
        self.assertEqual(voyage.said, [])

    def test_rumours_and_trade_secrets_are_filed_as_news(self):
        voyage = docked_at("Jeddah")
        sit_with(voyage, "merchant")
        voyage.gossip()
        sit_with(voyage, "sailor")
        voyage.gossip()
        self.assertTrue(all(tag == "rumour" for _, tag, _ in voyage.news))
        next(words for _, _, words in voyage.news if words.startswith("A merchant from"))
        sailor = next(words for _, _, words in voyage.news if words.startswith("A sailor says"))
        self.assertIn(sailor, voyage.notice)  # the sailor at the table has his say

    def test_the_inn_has_word_from_abroad_once(self):
        voyage = docked_at("Jeddah")
        voyage.unheard = [(voyage.day, "Fire swept through Visby, and 300 died.", "Visby"),
                         (voyage.day - 30, "Famine in Riga: 900 dead of hunger.", "Riga")]  # too stale to tell
        sit_with(voyage, "sailor")  # the sea's news is a sailor's to tell
        voyage.gossip()
        self.assertEqual([tag for _, tag, _ in voyage.news].count("news"), 1)
        self.assertIn("Visby", voyage.notice)
        voyage.gossip()
        self.assertEqual([tag for _, tag, _ in voyage.news].count("news"), 1)  # told once

    def test_the_inn_shows_what_a_round_brought(self):
        # The talk is news, which the ship's log leaves out, so the inn itself must show it, or the round
        # takes your coins for nothing you can see.
        from port_ui import PortScreen
        voyage = docked_at("Jeddah")
        voyage.unheard = [(voyage.day, "Fire swept through Visby, and 300 died.", "Visby")]
        port = PortScreen(ui.Desk())
        port.visit(voyage)
        sit_with(voyage, "merchant")
        port.tab = [key for key, _ in port.tabs].index("inn")
        self.assertEqual(port.talk_tonight(voyage), [])
        coins = voyage.hold.coins
        port.buy_round(voyage)
        self.assertLess(voyage.hold.coins, coins)
        talk = port.talk_tonight(voyage)
        self.assertTrue(talk[0].startswith("A merchant from"))
        self.assertFalse(any("Visby" in line for line in talk))  # only the one in the chair talks
        sit_with(voyage, "sailor")
        port.buy_round(voyage)
        talk = port.talk_tonight(voyage)
        self.assertTrue(any("Visby" in line for line in talk))
        self.assertTrue(any(line.startswith("A sailor says") for line in talk))
        port.draw(pygame.Surface(ui.CANVAS_SIZE), voyage, (), (0, 0))
        port.buy_round(voyage)
        self.assertFalse(any("Visby" in line for line in port.talk_tonight(voyage)))  # word from abroad told once

    def test_the_house_s_letters_are_read_at_the_counting_house_not_the_inn(self):
        # Letters once filled the inn's speech box too, and pushed the talk you'd paid for out of it.
        from port_ui import PortScreen
        voyage = docked_at("Jeddah")
        voyage.post = [f"A letter from the house's factor at Aden: letter {number}." for number in range(4)]
        port = PortScreen(ui.Desk())
        port.visit(voyage)
        sit_with(voyage, "merchant")
        port.tab = [key for key, _ in port.tabs].index("inn")
        port.buy_round(voyage)
        heard = port.heard(voyage)
        self.assertTrue(any(line.startswith("A merchant from") for line in heard))
        self.assertFalse(any(line in heard for line in voyage.post))
        port.tab = [key for key, _ in port.tabs].index("bank")
        self.assertEqual(port.heard(voyage), voyage.post[::-1])  # newest first
        port.tab = [key for key, _ in port.tabs].index("market")
        self.assertEqual(port.talk_tonight(voyage), [])

    def test_a_town_s_news_waits_until_someone_tells_you(self):
        voyage = docked_at("Jeddah")
        voyage.random = Quiet(roll=0.0)  # a plague in every town
        voyage.new_day()
        self.assertNotIn("plague", voyage.notice)
        self.assertFalse(any("plague" in words for _, _, words in voyage.news))
        voyage.random = Random(1)
        voyage.hold.coins = 5000
        heard = ""
        sit_with(voyage, "sailor")
        for _ in range(20):  # a sailor at the inn tells the freshest word first
            voyage.gossip()
            heard += voyage.notice
        self.assertIn("A sailor at the inn brings word", heard)
        self.assertIn("plague", heard)
        told = [words for _, tag, words in voyage.news if tag == "news"]
        self.assertEqual(len(told), len(set(told)))  # no word of a town told twice

    def test_you_see_a_town_s_news_for_yourself_when_you_put_in(self):
        voyage = docked_at("Jeddah")
        voyage.unheard = [(voyage.day, "Fire swept through Jeddah's souk.", "Jeddah"),
                          (voyage.day, "Plague in Aden.", "Aden")]
        voyage.toggle_dock()
        voyage.toggle_dock()
        self.assertEqual(voyage.quay, ["On the quay at Jeddah: Fire swept through Jeddah's souk."])
        self.assertEqual([words for _, words, _ in voyage.unheard], ["Plague in Aden."])
        self.assertEqual(voyage.news[0][1:], ("news", voyage.quay[0]))
        from port_ui import PortScreen
        port = PortScreen(ui.Desk())
        port.visit(voyage)
        port.draw(pygame.Surface(ui.CANVAS_SIZE), voyage, (), (0, 0))
        voyage.toggle_dock()
        self.assertEqual(voyage.quay, [])

    @staticmethod
    def comes_in(voyage, at, mishap=False):
        """One of your ventures comes in to at, carrying spice bought cheap, by mishap or by luck."""
        traffic = PortTraffic(voyage.chart, Random(1))
        ship = traffic.ships[0]
        port = next(port for port in voyage.chart.ports if port.name == at)
        ship.cargo = (GOODS["spices"], 20, 100)
        ship.port = ship.destination = port
        voyage.account.shares[ship.venture.name] = 4
        traffic.random = Quiet(roll=0.0) if mishap else Quiet(best=True)
        return ship, traffic.arrive(ship, voyage.markets, voyage.account, voyage.crowns, voyage)

    def test_the_house_writes_of_your_ventures_and_the_letters_wait_at_a_counting_house(self):
        voyage = docked_at("Jeddah")
        voyage.toggle_dock()  # at sea
        deposit = voyage.account.deposit
        ship, notice = self.comes_in(voyage, "Aden")
        self.assertEqual(notice, "")  # nobody to tell you yet
        self.assertGreater(voyage.account.deposit, deposit)  # but the house has paid it in
        self.assertEqual(len(voyage.letters), 1)
        self.assertFalse(any(ship.venture.name in words for _, _, words in voyage.news))
        voyage.toggle_dock()  # back in at Jeddah, which has a counting house
        self.assertEqual(voyage.letters, [])
        self.assertEqual(voyage.quay, [])  # the letters aren't the port's news
        letter = voyage.post[-1]
        self.assertTrue(letter.startswith("A letter from the house's factor at Aden: the " + ship.venture.name))
        self.assertEqual(voyage.news[0][1:], ("ventures", letter))

    def test_letters_wait_where_there_is_no_counting_house(self):
        from sailing import Voyage, load_chart
        from seas import NARROW_SEAS
        chart = load_chart(NARROW_SEAS)
        voyage = Voyage(chart, Random(3))
        voyage.position = next(port for port in chart.ports if port.name == "Bristol").position
        voyage.toggle_dock()
        self.assertNotIn("bank", voyage.sea.port("Bristol").amenities)
        voyage.write_letter("London", "the Christopher came in.")
        voyage.toggle_dock()
        voyage.toggle_dock()
        self.assertEqual(len(voyage.letters), 1)
        self.assertEqual(voyage.post, [])

    def test_a_loss_runs_ahead_of_the_letter_as_talk(self):
        voyage = docked_at("Jeddah")
        voyage.toggle_dock()
        ship, _ = self.comes_in(voyage, "Aden", mishap=True)
        self.assertIn("Her shares fell", voyage.letters[0][1])
        talk = voyage.unheard[0]
        self.assertEqual(talk[2], "Aden")
        self.assertIn(f"The {ship.venture.name} lost her cargo on a reef off Aden", talk[1])
        voyage.toggle_dock()
        voyage.random = Random(1)
        sit_with(voyage, "sailor")
        voyage.gossip()
        self.assertIn(f"A sailor at the inn brings word: The {ship.venture.name}", voyage.notice)

    def test_you_see_her_come_in_if_you_lie_in_the_port(self):
        voyage = docked_at("Aden")
        ship, notice = self.comes_in(voyage, "Aden")
        self.assertTrue(notice.startswith(f"You watch the {ship.venture.name} come in"))
        self.assertEqual(voyage.letters, [])
        ship, notice = self.comes_in(voyage, "Aden", mishap=True)
        self.assertIn("limp in", notice)
        self.assertEqual(voyage.unheard, [])  # you saw it: nobody need tell you

    def test_the_news_is_saved_with_the_voyage(self):
        voyage = docked_at("Jeddah")
        voyage.tell("secret", "The merchants of Aden now offer you their frankincense.", show=False)
        restored = save.to_voyage(json.loads(json.dumps(save.voyage(voyage))))
        self.assertEqual(restored.news, voyage.news)

    def test_the_news_page_filters_by_tag(self):
        voyage = with_cargo(skilled=False)
        for index in range(30):
            voyage.hours += 2
            voyage.tell(("news", "ventures", "rumour", "secret")[index % 4], f"Item {index}.", show=False)
        book = LedgerPanel(ui.Desk())
        book.page = "News"
        book.toggle()
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        book.draw(canvas, voyage, (0, 0))
        self.assertEqual(len(book.entries(voyage)), 30)
        book.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_4), voyage)  # rumours
        self.assertEqual({tag for _, tag, _ in book.entries(voyage)}, {"rumour"})
        book.draw(canvas, voyage, (0, 0))
        chip, tag = book.chips[-1]
        book.handle_click(chip.center)
        self.assertEqual(book.filter, "secret")
        book.handle_click(book.chips[0][0].center)
        self.assertIsNone(book.filter)


if __name__ == "__main__":
    unittest.main()


class OnlyTheOneInTheChair(unittest.TestCase):
    def test_a_merchant_tells_prices_and_a_sailor_the_news_never_both(self):
        voyage = docked_at("Jeddah")
        voyage.unheard = [(voyage.day, "Fire swept through Visby, and 300 died.", "Visby")]
        sit_with(voyage, "merchant")
        voyage.gossip()
        tags = [tag for _, tag, _ in voyage.news]
        self.assertNotIn("news", tags)
        self.assertIn("rumour", tags)
        merchants = sum(words.startswith("A merchant from") for _, _, words in voyage.news)
        sit_with(voyage, "sailor")
        voyage.gossip()
        self.assertEqual(sum(words.startswith("A merchant from") for _, _, words in voyage.news), merchants)
        self.assertIn("news", [tag for _, tag, _ in voyage.news])
