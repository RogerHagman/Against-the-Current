"""Jobs at the guildhall (contracts.py, [contracts] in data/economy.toml): freight, guild orders, envoys and
rescues, drawn per port and period; taken for an advance, done for the fee, late for less, broken for a
forfeit; your name with each realm; the guildhall's tab, the ledger's Jobs page, and saving."""
import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame
from pygame import Vector2

import contracts
import save
import ui
from contracts import RULES
from market import GOODS
from seas import NATION_OF, RED_SEA
from tests.test_data import docked_at
from vessels import MARKAB


def sail_to(voyage, name):
    """Cast off and put in at another port of the sea at once."""
    if voyage.docked:
        voyage.toggle_dock()
    voyage.position = next(port for port in voyage.chart.ports if port.name == name).position
    voyage.toggle_dock()


def with_job(kind, port="Jeddah", vessel=None, coins=20000, test=lambda job: True):
    """A voyage docked at port with a job of this kind posted to it: the first seed that posts one."""
    for seed in range(400):
        voyage = docked_at(port, coins=coins)
        if vessel is not None:
            voyage.buy_vessel(vessel)
        voyage.recruit_seed = seed
        job = next((job for job in voyage.job_offers() if job.kind == kind and test(job)), None)
        if job is not None:
            return voyage, job
    raise AssertionError(f"no {kind} job posted at {port}")


class Drawing(unittest.TestCase):
    def test_a_port_posts_the_same_jobs_all_period_and_new_ones_after(self):
        first = contracts.offers(7, RED_SEA, "Jeddah", 0, 64)
        self.assertEqual(first, contracts.offers(7, RED_SEA, "Jeddah", 0, 64))
        self.assertNotEqual(first, contracts.offers(7, RED_SEA, "Jeddah", 1, 64))
        self.assertTrue(first)
        self.assertLessEqual(len(first), RULES["drawn"])

    def test_every_kind_is_posted_and_sensible(self):
        seen = set()
        for seed in range(40):
            for port in RED_SEA.ports:
                for job in contracts.offers(seed, RED_SEA, port.name, 0, 64):
                    seen.add(job.kind)
                    self.assertGreaterEqual(job.days, 1)
                    self.assertGreater(job.fee, 0)
                    self.assertIn(job.destination, RED_SEA.port_names.values())
                    if job.kind in ("freight", "envoy"):
                        self.assertNotEqual(job.destination, job.origin)
                    else:
                        self.assertEqual(job.destination, job.origin)
                    if job.kind in ("freight", "supply"):
                        self.assertIn(job.good, GOODS)
                        self.assertGreaterEqual(job.bales, 2)
        self.assertEqual(seen, set(contracts.KINDS))

    def test_a_guild_wants_what_its_town_doesnt_make(self):
        from market import rarity
        for seed in range(30):
            for job in contracts.offers(seed, RED_SEA, "Jeddah", 0, 64):
                if job.kind == "supply":
                    self.assertNotEqual(rarity(job.product, "Jeddah"), "plentiful")

    def test_farther_pays_more(self):
        voyage = docked_at("Jeddah")
        near = min(voyage.sea.ports[1:], key=lambda port: contracts.distance("red_sea", "Jeddah", port.name))
        far = max(voyage.sea.ports[1:], key=lambda port: contracts.distance("red_sea", "Jeddah", port.name))
        self.assertLess(contracts.distance("red_sea", "Jeddah", near.name), contracts.distance("red_sea", "Jeddah", far.name))
        short = contracts.Job("envoy", "x", "Jeddah", near.name, "red_sea", 3, 10, 0, 0,
                              tiles=contracts.distance("red_sea", "Jeddah", near.name))
        long = contracts.Job("envoy", "x", "Jeddah", far.name, "red_sea", 3, 10, 0, 0,
                             tiles=contracts.distance("red_sea", "Jeddah", far.name))
        self.assertLess(contracts.priced(short, 1).fee, contracts.priced(long, 1).fee)

    def test_no_job_pays_less_than_the_least_for_its_distance(self):
        job = contracts.priced(contracts.Job("envoy", "x", "Jeddah", "Aden", "red_sea", 3, 1, 0, 0, tiles=50), 1.0)
        self.assertEqual(job.fee, round(RULES["least_fee"] + RULES["least_per_tile"] * 50))
        self.assertEqual(job.advance, round(job.fee * RULES["advance"]))


class Showing(unittest.TestCase):
    def test_a_stranger_is_shown_a_few_and_a_merchant_one_more(self):
        voyage = docked_at("Jeddah")
        self.assertEqual(voyage.jobs_shown("mamluks"), RULES["shown"])
        voyage.captain.set_level("trade", RULES["reveal_at"])
        self.assertEqual(voyage.jobs_shown("mamluks"), RULES["shown"] + 1)

    def test_a_good_name_shows_more_and_pays_more_and_a_shunned_captain_gets_nothing(self):
        voyage = docked_at("Jeddah")
        plain = voyage.job_factor("mamluks")
        voyage.names["mamluks"] = 4
        self.assertGreater(voyage.jobs_shown("mamluks"), RULES["shown"])
        self.assertGreater(voyage.job_factor("mamluks"), plain)
        voyage.names["mamluks"] = RULES["shunned"]
        self.assertEqual(voyage.job_offers(), [])

    def test_a_novice_is_paid_a_little_over_until_he_has_kept_a_few(self):
        voyage = docked_at("Jeddah")
        self.assertAlmostEqual(voyage.novice(), RULES["novice_pay"])
        voyage.job_record["mamluks"] = [RULES["novice_jobs"] // 2, 0]
        self.assertAlmostEqual(voyage.novice(), RULES["novice_pay"] / 2)
        voyage.job_record["mamluks"] = [RULES["novice_jobs"], 0]
        self.assertEqual(voyage.novice(), 0)

    def test_a_raft_is_shown_raft_work_first_and_cant_carry_people(self):
        voyage, job = with_job("envoy")
        shown = voyage.job_offers()
        needs = [contracts.needs_ship(offer) for offer in shown]
        self.assertEqual(needs, sorted(needs))
        self.assertIn("ship", voyage.job_blocker(job))

    def test_a_job_taken_isnt_posted_again(self):
        voyage, job = with_job("freight")
        voyage.take_job(job)
        self.assertNotIn(job.tag, [offer.tag for offer in voyage.job_offers()])


class Freight(unittest.TestCase):
    def test_freight_is_loaded_for_an_advance_takes_room_and_cant_be_sold(self):
        voyage, job = with_job("freight")
        coins = voyage.hold.coins
        voyage.take_job(job)
        self.assertEqual(voyage.hold.coins, coins + job.advance)
        self.assertEqual(voyage.hold.freight, job.bales)
        self.assertEqual(voyage.hold.cargo, job.bales)
        self.assertEqual(voyage.hold.wares[job.product], 0)  # not yours
        self.assertEqual(voyage.jobs[0].due, voyage.day + job.days - 1)
        self.assertIn("pays", voyage.notice)

    def test_no_room_no_freight(self):
        voyage, job = with_job("freight")
        voyage.hold.wares[GOODS["salt"]] = voyage.hold.cargo_limit
        self.assertIn("no room", voyage.job_blocker(job))
        voyage.take_job(job)
        self.assertEqual(voyage.jobs, [])

    def test_landed_in_time_it_pays_the_rest_and_makes_your_name(self):
        voyage, job = with_job("freight")
        voyage.take_job(job)
        coins = voyage.hold.coins
        sail_to(voyage, job.destination)
        self.assertEqual(len(voyage.jobs), 1)  # handed over at the market, not on the quay
        self.assertIn("hand over at the market", voyage.notice)
        voyage.hand_over_at_market(job.destination)
        self.assertEqual(voyage.jobs, [])
        self.assertEqual(voyage.hold.freight, 0)
        self.assertIn("factor", voyage.jobs_done[0]["speaker"])
        self.assertIn(f"{job.fee - job.advance:,} coins", voyage.jobs_done[0]["said"])
        self.assertEqual(voyage.hold.coins, coins + job.fee - job.advance)
        self.assertEqual(voyage.name_with(job.realm), RULES["kept"])
        self.assertEqual(voyage.job_record[job.realm], [1, 0])
        self.assertEqual(voyage.ledger_marks[-1]["title"], f"Freight done at {job.destination}")
        self.assertIn("paid", " ".join(voyage.said))

    def test_late_pays_less(self):
        voyage, job = with_job("freight")
        voyage.take_job(job)
        voyage.day = voyage.jobs[0].due + 2
        coins = voyage.hold.coins
        sail_to(voyage, job.destination)
        voyage.hand_over_at_market(job.destination)
        self.assertIn("2 days late", voyage.jobs_done[0]["said"])
        self.assertEqual(voyage.hold.coins, coins + round(job.fee * (1 - 2 * RULES["late_cut"])) - job.advance)
        self.assertEqual(voyage.name_with(job.realm), RULES["late"])

    def test_too_late_it_is_broken_and_the_bales_are_yours_at_their_worth(self):
        voyage, job = with_job("freight")
        voyage.take_job(job)
        voyage.day = voyage.jobs[0].due + RULES["give_up"] + 1
        coins = voyage.hold.coins
        notices = []
        voyage.overdue_jobs(notices)
        self.assertEqual(voyage.jobs, [])
        self.assertEqual(voyage.hold.coins, coins - job.advance - job.forfeit)
        self.assertGreaterEqual(job.forfeit, job.value)
        self.assertEqual(voyage.hold.wares[job.product], job.bales)
        self.assertEqual(voyage.hold.average_cost(job.product), round(job.value / job.bales))
        self.assertLess(voyage.name_with(job.realm), 0)
        self.assertIn("too late", notices[0])

    def test_a_forfeit_you_cant_pay_goes_on_your_account(self):
        voyage, job = with_job("freight", coins=0)
        voyage.take_job(job)
        voyage.hold.coins = 10
        voyage.give_up_job(voyage.jobs[0])
        self.assertEqual(voyage.hold.coins, 0)
        self.assertEqual(round(voyage.account.debt), job.advance + job.forfeit - 10)

    def test_lost_with_the_ship_to_mutiny(self):
        voyage, job = with_job("freight", vessel=MARKAB)
        voyage.take_job(job)
        voyage.mutiny()
        self.assertEqual(voyage.jobs, [])
        self.assertEqual(voyage.hold.freight, 0)
        self.assertEqual(voyage.hold.wares[job.product], 0)  # gone with her
        self.assertEqual(voyage.job_record[job.realm], [0, 1])

    def test_deserters_cant_carry_off_what_isnt_yours(self):
        voyage, job = with_job("freight")
        voyage.take_job(job)
        self.assertEqual(voyage.carry_off(4), 0)
        self.assertEqual(voyage.hold.freight, job.bales)


class GuildOrders(unittest.TestCase):
    def test_bales_promised_to_a_guild_cant_be_sold_and_are_handed_over_when_you_hold_them(self):
        voyage, job = with_job("supply")
        voyage.take_job(job)
        product = job.product
        self.assertEqual(voyage.hold.reserved, {product: job.bales})
        voyage.hold.wares[product] = job.bales + 1
        voyage.hold.paid[product] = 10.0 * (job.bales + 1)
        voyage.trade(product, False, None)
        self.assertEqual(voyage.hold.wares[product], job.bales)  # one sold, the rest kept back
        voyage.trade(product, False)
        self.assertIn("promised", voyage.notice)
        coins = voyage.hold.coins
        self.assertTrue(voyage.deliver(voyage.jobs[0]))
        self.assertEqual(voyage.hold.wares[product], 0)
        self.assertEqual(voyage.hold.coins, coins + job.fee - job.advance)
        self.assertEqual(voyage.hold.reserved, {})

    def test_a_job_done_shows_its_card_until_you_go_on(self):
        from job_card import JobCard
        pygame.font.init()
        voyage, job = with_job("supply")
        voyage.take_job(job)
        voyage.hold.wares[job.product] = job.bales
        self.assertEqual(voyage.jobs_done, [])
        voyage.deliver(voyage.jobs[0])
        self.assertEqual(len(voyage.jobs_done), 1)
        done = voyage.jobs_done[0]
        self.assertEqual((done["pay"], done["port"], done["late"]), (job.fee - job.advance, "Jeddah", 0))
        card = JobCard(ui.Desk())
        self.assertTrue(card.open(voyage))
        card.draw(pygame.Surface(ui.CANVAS_SIZE), voyage)
        self.assertFalse(card.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_h), voyage))
        self.assertTrue(card.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN), voyage))
        self.assertFalse(card.open(voyage))

    def test_short_of_bales_the_guild_waits(self):
        voyage, job = with_job("supply")
        voyage.take_job(job)
        self.assertFalse(voyage.deliver(voyage.jobs[0]))
        self.assertIn(f"{job.bales} more bales", voyage.notice)
        self.assertEqual(len(voyage.jobs), 1)


class Envoys(unittest.TestCase):
    def test_an_envoy_eats_with_the_crew_and_goes_ashore_at_his_port(self):
        voyage, job = with_job("envoy", vessel=MARKAB)
        mouths = voyage.mouths
        voyage.take_job(job)
        self.assertEqual(voyage.passengers, 1)
        self.assertGreater(voyage.mouths, mouths)
        self.assertIn(job.who, voyage.notice)
        sail_to(voyage, job.destination)
        self.assertEqual(voyage.jobs, [])
        self.assertIn(f"{job.who} goes ashore", " ".join(voyage.said))


class Rescues(unittest.TestCase):
    def test_the_wreck_is_marked_and_her_people_come_aboard_within_reach(self):
        voyage, job = with_job("rescue", vessel=MARKAB)
        voyage.take_job(job)
        self.assertEqual(voyage.wrecks(), [Vector2(job.spot)])
        self.assertTrue(voyage.chart.is_navigable(Vector2(job.spot)))
        sail_to(voyage, job.destination)  # back without them: nothing to land
        self.assertEqual(len(voyage.jobs), 1)
        voyage.toggle_dock()
        voyage.position = Vector2(job.spot) + (RULES["rescue_reach"] * 2, 0)
        voyage.take_off_survivors()
        self.assertFalse(voyage.jobs[0].aboard)
        voyage.position = Vector2(job.spot) + (0.5, 0)
        voyage.update(0.01, 0, False, False)  # sailing by: they only wave
        self.assertFalse(voyage.jobs[0].aboard)
        self.assertEqual(voyage.jobs[0].stage, "anchor")  # told to anchor
        voyage.toggle_anchor()
        voyage.wind = Vector2(0.5, 0)  # a moderate breeze: the boats can go
        hours = voyage.rescue_hours(voyage.jobs[0])
        voyage.take_off_survivors(hours / 2)
        self.assertFalse(voyage.jobs[0].aboard)
        self.assertIn("boats go over", voyage.notice)
        voyage.wind = Vector2(3.0, 0)  # a storm: no boat can go over, and the work waits
        voyage.take_off_survivors(hours)
        self.assertFalse(voyage.jobs[0].aboard)
        self.assertIn("too hard", voyage.notice)
        voyage.wind = Vector2(0.5, 0)
        voyage.take_off_survivors(hours / 2 + 0.01)
        self.assertTrue(voyage.jobs[0].aboard)
        voyage.toggle_anchor()
        self.assertEqual(voyage.wrecks(), [])
        self.assertEqual(voyage.passengers, job.heads)
        coins = voyage.hold.coins
        sail_to(voyage, job.destination)
        self.assertEqual(voyage.jobs, [])
        self.assertEqual(voyage.hold.coins, coins + job.fee - job.advance)

    def test_too_late_no_one_is_left_on_the_wreck(self):
        voyage, job = with_job("rescue", vessel=MARKAB)
        voyage.take_job(job)
        voyage.day = voyage.jobs[0].due + 1
        notices = []
        voyage.overdue_jobs(notices)
        self.assertEqual(voyage.jobs, [])
        self.assertIn("no one is left", notices[0])


class Names(unittest.TestCase):
    def test_a_name_eases_back_each_dawn(self):
        voyage = docked_at("Jeddah")
        voyage.names = {"mamluks": 1.0, "rasulids": -1.0}
        voyage.overdue_jobs([])
        self.assertAlmostEqual(voyage.names["mamluks"], 1 - RULES["ease"])
        self.assertAlmostEqual(voyage.names["rasulids"], -1 + RULES["ease"])

    def test_names_have_words(self):
        self.assertEqual(contracts.standing_word(0), "unknown")
        self.assertEqual(contracts.standing_word(RULES["shunned"]), "shunned")
        self.assertEqual(contracts.standing_word(RULES["highest"]), "honoured")


class Saving(unittest.TestCase):
    def test_jobs_names_and_the_freight_aboard_are_saved(self):
        voyage, job = with_job("freight")
        voyage.take_job(job)
        voyage.names["rasulids"] = -1.5
        voyage.job_record["rasulids"] = [2, 1]
        restored = save.restore(save.snapshot(voyage, voyage.sea, {}))
        again = restored.voyage
        self.assertEqual(again.jobs, voyage.jobs)
        self.assertEqual(again.jobs_taken, voyage.jobs_taken)
        self.assertEqual(again.names, voyage.names)
        self.assertEqual(again.job_record, voyage.job_record)
        self.assertEqual(again.hold.freight, job.bales)

    def test_an_old_save_has_no_jobs(self):
        voyage = docked_at("Jeddah")
        data = save.snapshot(voyage, voyage.sea, {})
        for name in ("jobs", "jobs_taken", "names", "job_record"):
            del data["voyage"][name]
        again = save.restore(data).voyage
        self.assertEqual((again.jobs, again.names, again.hold.freight), ([], {}, 0))


class Screens(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))

    def test_every_port_with_a_market_has_a_guildhall_and_it_takes_jobs(self):
        from port_ui import PortScreen
        voyage, job = with_job("freight")
        port = PortScreen(ui.Desk())
        port.visit(voyage)
        keys = [key for key, _ in port.tabs]
        self.assertIn("guildhall", keys)
        port.tab = keys.index("guildhall")
        self.assertEqual(port.title(voyage), "The wakala of")
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        rows = port.rows(voyage, ())
        for row in range(len(rows)):
            port.selected["guildhall"] = row
            port.draw(canvas, voyage, (), (0, 0))
        index = [entry for _, entry in port.guildhall_jobs(voyage)].index(job)
        port.act(voyage, (), index, False)
        self.assertEqual([taken.tag for taken in voyage.jobs], [job.tag])
        self.assertEqual(port.guildhall_jobs(voyage)[0], ("hand", voyage.jobs[0]))
        port.switch_section(1)  # Yours: the jobs in hand
        self.assertEqual(port.section, "yours")
        self.assertEqual(len(port.rows(voyage, ())), 1)
        port.act(voyage, (), 0, True)  # give it up
        self.assertEqual(voyage.jobs, [])
        self.assertIn(NATION_OF["Jeddah"], voyage.job_record)

    def test_every_port_with_a_market_has_a_guildhall_on_its_quay(self):
        import town
        from sailing import chart_for
        from seas import SEAS
        for sea in SEAS:
            chart = chart_for(sea)
            for port in chart.ports:
                laid = town.lay_out(chart, sea, port)
                labels = [label for _, label, kind in laid.labels if kind == "amenity"]
                self.assertIn("Wakala" if sea.look(port.name) == "levant" else "Guildhall", labels, port.name)
        canvas = pygame.Surface((200, 200))
        for style in town.STYLES:
            town.guildhall(canvas, town.Building("guildhall", 100, 120, style), 0, 0)

    def test_the_ledger_has_a_jobs_page(self):
        from ledger_ui import PAGES, LedgerPanel
        self.assertIn("Jobs", PAGES)
        voyage, job = with_job("freight")
        voyage.take_job(job)
        book = LedgerPanel(ui.Desk())
        book.page = "Jobs"
        book.draw(pygame.Surface(ui.CANVAS_SIZE), voyage, (0, 0))
        mark = pygame.Surface((240, 240))
        ui.draw_wreck(mark, (150, 90))
        drawn = {tuple(mark.get_at((x, y)))[:3] for x in range(0, 240, 2) for y in range(0, 240, 2)}
        self.assertTrue({ui.RUBRIC, ui.WOOD_LIGHT} <= drawn)  # the red loop, and the flotsam


if __name__ == "__main__":
    unittest.main()
