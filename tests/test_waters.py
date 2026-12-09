import unittest
from random import Random

import pygame
from pygame import Vector2

import save
import waters
from sailing import LORE, RUTTER, SEADOGS
from tests.test_economy import docked


def at_sea(port="Southampton"):
    """A voyage just off a port, under way, its weather left to run."""
    voyage = docked(port)
    voyage.toggle_dock()
    voyage.anchored = False
    return voyage


class Fog(unittest.TestCase):
    def test_fog_forms_in_light_airs_over_the_channel_and_never_in_the_red_sea(self):
        chances = Random(5)
        foggy = 0
        for _ in range(3000):
            hours = 105 * 24 + chances.random() * 24 * 30  # spring
            lon, lat = chances.uniform(-5, 8), chances.uniform(48, 55)
            fog = waters.fog_at("narrow_seas", lon, lat, hours, 0.4)
            foggy += fog >= waters.FOG["thick"]
            self.assertEqual(waters.fog_at("narrow_seas", lon, lat, hours, waters.FOG["calm"]), 0.0)  # blown away
            self.assertEqual(waters.fog_at("red_sea", 40, 20, hours, 0.2), 0.0)
        self.assertTrue(0.02 < foggy / 3000 < 0.5)

    def test_a_bank_lies_in_the_same_place_and_burns_off_by_afternoon(self):
        spot = next((lon, lat, day) for day in range(90, 200) for lon in range(-5, 8) for lat in range(48, 55)
                    if waters.fog_at("narrow_seas", lon, lat, day * 24 + 7, 0.3) > 0.5)
        lon, lat, day = spot
        morning = waters.fog_at("narrow_seas", lon, lat, day * 24 + 7, 0.3)
        self.assertEqual(morning, waters.fog_at("narrow_seas", lon, lat, day * 24 + 7, 0.3))
        self.assertLess(waters.fog_at("narrow_seas", lon, lat, day * 24 + 11.5, 0.3), morning)

    def test_fog_names_the_sky_hides_ships_and_blinds_the_navigator(self):
        voyage = at_sea()
        voyage.captain.experience["navigation"] = 10 ** 6
        voyage.fog = lambda: 0.9
        sky = voyage.sky()
        self.assertEqual((sky.name, sky.icon), ("Fog", "fog"))
        self.assertLess(voyage.sight(), 3)
        self.assertIsNone(voyage.predicted_wind())
        voyage.fog = lambda: 0.4
        self.assertEqual(voyage.sky().name, "Mist")
        voyage.fog = lambda: 0.0
        self.assertEqual(voyage.sight(), float("inf"))

    def test_the_fog_is_drawn_round_the_ship_clear_at_her_and_thick_beyond(self):
        from sky import WeatherLayer
        pygame.display.init()
        voyage = at_sea()
        voyage.fog = lambda: 0.9
        scene = pygame.Surface((800, 600))
        scene.fill((20, 40, 60))
        WeatherLayer().draw(scene, voyage, 0.0, (400, 300), 21)
        self.assertEqual(scene.get_at((400, 300))[:3], (20, 40, 60))
        self.assertGreater(scene.get_at((10, 10))[0], 150)


class Races(unittest.TestCase):
    def test_the_tide_turns_twice_a_day_and_runs_hardest_at_springs(self):
        period = waters.RACES["period"]
        self.assertAlmostEqual(waters.stream(period / 4), 1.0, places=2)
        self.assertLess(waters.stream(3 * period / 4), -0.99)
        neaps = 24 * waters.RACES["springs"] / 2
        self.assertLess(max(abs(waters.stream(neaps + hour / 10)) for hour in range(130)), 0.5)
        race = waters.PLACES[0]
        self.assertEqual(max(waters.running(race, neaps + hour / 10) for hour in range(130)), 0.0)
        running = sum(waters.running(race, hour / 10) > 0 for hour in range(24 * 15 * 10)) / (24 * 15 * 10)
        self.assertTrue(0.03 < running < 0.3)

    def test_every_race_lies_on_open_water(self):
        from sailing import chart_for
        from seas import SEAS
        for race in waters.PLACES:
            sea = next(sea for sea in SEAS if sea.key == race.sea)
            chart = chart_for(sea)
            self.assertTrue(chart.is_navigable(Vector2(sea.tile(race.lon, race.lat, chart.size))), race.name)

    def test_a_running_race_seizes_spins_and_strains_her_and_lets_her_go(self):
        voyage = at_sea()
        race, centre = voyage.races()[0]
        voyage.hours = next(hour / 10 for hour in range(2000) if waters.running(race, hour / 10) > 0.8)
        voyage.position = Vector2(centre) + Vector2(0.2, 0)
        voyage.wind = Vector2(2.0, 0)
        heading, hull = voyage.heading, voyage.hull
        push = voyage.in_the_race(0.5)
        self.assertGreater(push.length(), 0.8)
        self.assertNotEqual(voyage.heading, heading)
        self.assertLess(voyage.hull, hull)
        self.assertEqual(voyage.race, race.name)
        self.assertIn(race.name, voyage.news[0][2])
        voyage.position = Vector2(centre) + Vector2(race.radius + 1, 0)
        self.assertEqual(voyage.in_the_race(0.5), Vector2())
        self.assertIn("through", voyage.notice)

    def test_a_slack_race_lets_her_pass(self):
        voyage = at_sea()
        race, centre = voyage.races()[0]
        voyage.hours = next(hour / 10 for hour in range(2000) if abs(waters.stream(hour / 10, race.phase)) < 0.1)
        voyage.position = Vector2(centre)
        self.assertEqual(voyage.in_the_race(1.0), Vector2())

    def test_reading_the_water_shows_a_race_and_the_rutter_marks_them_all(self):
        voyage = at_sea()
        race, centre = voyage.races()[0]
        voyage.hours = next(hour / 10 for hour in range(2000) if waters.running(race, hour / 10) > 0.5)
        voyage.position = Vector2(centre) + Vector2(4, 0)
        self.assertEqual(voyage.race_signs(), [])
        voyage.water_read_time = 1.0
        sign = voyage.race_signs()[0]
        self.assertTrue(sign[4] and sign[2] > 0 and sign[6] == race.name)
        voyage.water_read_time = 0.0
        voyage.rutter = True
        signs = voyage.race_signs()
        self.assertEqual(len(signs), len(voyage.races()))
        self.assertTrue(all(marked for *_, marked, _ in signs))


class Rutter(unittest.TestCase):
    def test_the_rutter_is_sold_at_the_chart_houses_of_the_north_and_iberia(self):
        voyage = docked("London")
        self.assertTrue(voyage.sells_rutter("London"))
        self.assertTrue(voyage.sells_rutter("Lisbon"))
        self.assertFalse(voyage.sells_rutter("Southampton"))  # no chart house
        self.assertFalse(voyage.sells_rutter("Jeddah"))  # the warrāq's seas have no such races
        voyage.buy_rutter()
        self.assertTrue(voyage.rutter)
        self.assertEqual(voyage.hold.coins, 20000 - RUTTER["book"]["price"])
        self.assertTrue(save.to_voyage(save.voyage(voyage)).rutter)

    def test_the_ledger_opens_each_book_aboard(self):
        import ui
        from ledger_ui import BOOKS, LedgerPanel
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))
        voyage = docked("London")
        voyage.rutter = True
        book = LedgerPanel(ui.Desk())
        self.assertIn(BOOKS, book.shown(voyage))
        self.assertEqual(book.volume(voyage)["title"], RUTTER["title"])
        voyage.book = True
        book.page = BOOKS
        book.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_2), voyage)
        self.assertEqual(book.volume(voyage)["title"], RUTTER["title"])
        book.draw(pygame.Surface(ui.CANVAS_SIZE), voyage, (0, 0))
        book.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_1), voyage)
        self.assertIn("Meteorologica", book.volume(voyage)["title"])


class TheInn(unittest.TestCase):
    def test_a_merchant_talks_prices_and_a_sailor_the_sea(self):
        voyage = docked("Southampton")
        for who in ("merchant", "sailor"):
            voyage.hours = next(24 * 5 + hour for hour in range(8, 26)
                                if voyage.at_table("Southampton", 24 * 5 + hour) == who)
            voyage.news.clear()
            voyage.gossip()
            told = [words for _, _, words in voyage.news]
            if who == "merchant":
                self.assertTrue(any(words.startswith("A merchant from") for words in told))
            else:
                self.assertTrue(any(words in told for words in (line["words"] for line in LORE["sailors"])))

    def test_the_table_has_its_comings_and_goings_and_a_seadog_each_evening(self):
        voyage = docked("Southampton")
        for day in range(60):
            seen = [voyage.at_table("Southampton", 24 * day + hour) for hour in range(2, 26)]
            seadogs = [who for who in seen if who in SEADOGS]
            self.assertIn(len(seadogs), (1, 2))  # an hour or two of an evening
            self.assertTrue(all(who is None for who in seen[:6]))  # nobody in the small hours
            for start, end, who in voyage.table_visits("Southampton", day):
                self.assertGreaterEqual(end - start, 1)  # everyone stays an hour at least
        hours = [voyage.at_table("Southampton", 24 * day + hour) for day in range(60) for hour in range(8, 26)]
        self.assertTrue({"merchant", "sailor", None} <= set(hours))  # and now and then the table is empty
        voyage.hours = next(24 * 7 + hour for hour in range(8, 26) if voyage.at_table("Southampton", 24 * 7 + hour) is None)
        coins = voyage.hold.coins
        voyage.gossip()
        self.assertEqual(voyage.hold.coins, coins)  # no round for an empty table
        voyage.wait_at_inn()
        self.assertEqual(voyage.port_hours, 1.0)

    def test_an_old_seadog_tells_a_tale_a_visit_and_never_the_same_twice(self):
        voyage = docked("Southampton")
        told = 0
        for day in range(40):
            for hour in range(18, 26):
                voyage.hours = 24 * day + hour + 0.25
                voyage.hold.coins = 20000
                voyage.gossip()
                if voyage.seadog is not None:
                    self.assertIn(voyage.seadog[2], SEADOGS)
                    self.assertNotEqual(voyage.at_table("Southampton"), voyage.seadog[2])  # told, and gone
                    self.assertTrue(2 <= voyage.port_hours <= 3)  # after two or three hours of it
                    self.assertEqual(save.to_voyage(save.voyage(voyage)).tale_told, voyage.tale_told)
                    told += 1
                    voyage.seadog = None
                voyage.port_hours = 0.0
        tales = [tale["title"] for tale in LORE["tales"] if "narrow_seas" in tale.get("seas", ("narrow_seas",))]
        self.assertEqual(sorted(voyage.tales), sorted(tales))  # each told once, then no more
        self.assertEqual(told, len(tales))
        self.assertEqual(save.to_voyage(save.voyage(voyage)).tales, voyage.tales)

    def test_the_seadog_s_card_shows_his_tale_and_goes_on_a_key(self):
        import ui
        from seadog_card import SeadogCard
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))
        voyage = docked("Southampton")
        card = SeadogCard(ui.Desk())
        self.assertFalse(card.open(voyage))
        voyage.seadog = (LORE["tales"][0]["title"], LORE["tales"][0]["words"], "seadog-2")
        card.draw(pygame.Surface(ui.CANVAS_SIZE), voyage)
        self.assertTrue(card.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN), voyage))
        self.assertFalse(card.open(voyage))

    def test_every_guest_has_a_living_painting_of_their_own(self):
        import scene_life
        from port_ui import BACK_ROOMS, PAINTINGS
        self.assertEqual(len(set(BACK_ROOMS.values())), len(BACK_ROOMS))  # one each
        for who, name in BACK_ROOMS.items():
            self.assertTrue((PAINTINGS / name).is_file(), who)
            self.assertIn(name, scene_life.LIVES, who)

    def test_the_arch_leads_to_the_back_room_and_back(self):
        import scene_life
        import ui
        from port_ui import DOORS, PortScreen
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))
        voyage = docked("London")
        voyage.hours = 24 * 3 + 21
        screen = PortScreen(ui.Desk())
        screen.visit(voyage)
        screen.tab = [key for key, _ in screen.tabs].index("inn")
        panel = screen.layout()[0]
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        arch = DOORS["inn-north.png"][0].move(panel.x + 48, panel.y + 48).center
        screen.handle_click(arch, False, voyage, ())
        self.assertEqual(screen.section, "back")
        name = screen.painting_name(voyage, "London")
        self.assertTrue(name.startswith("backroom-north-"))
        self.assertIn(name, scene_life.LIVES)
        screen.draw(canvas, voyage, (), arch)
        from port_ui import ROUNDS
        names = [row.name for row in screen.rows(voyage, ())]
        self.assertEqual(names[0], ROUNDS[voyage.at_table("London")])  # the round, named for who sits there
        self.assertEqual(len(names), 1 + len(screen.inn_people(voyage)))  # and the officers at the back table
        back = DOORS[name][0].move(panel.x + 48, panel.y + 48).center
        screen.handle_click(back, False, voyage, ())
        self.assertEqual(screen.section, "crew")
        self.assertFalse(set(ROUNDS.values()) & {row.name for row in screen.rows(voyage, ())})