"""Headless play-throughs of the real main loop, driven by scripted key presses."""
import time
import unittest

import pygame
from pygame import Vector2

import main as game
import sailing
from seas import NARROW_SEAS, RED_SEA
from vessels import SUNBUQ


def key(code, mod=0):
    return pygame.event.Event(pygame.KEYDOWN, key=code, mod=mod)


class Script:
    """Feeds the loop one frame's events at a time, records notices, and quits at the end."""

    def __init__(self, steps, start_port=0, coins=None, record=None, prepare=None):
        self.steps, self.frame, self.notices, self.voyage, self.times = steps, 0, [], None, []
        self.start_port, self.coins, self.record, self.prepare = start_port, coins, record, prepare
        self.real_get, self.real_voyage = pygame.event.get, game.Voyage

    def __enter__(self):
        script = self

        class Watched(self.real_voyage):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                if script.start_port is not None:
                    self.position = self.chart.ports[script.start_port].position
                if script.coins is not None:
                    self.hold.coins = script.coins
                if script.prepare:
                    script.prepare(self)
                script.voyage = self

        def get(*args, **kwargs):
            self.frame += 1
            self.times.append(time.perf_counter())
            self.real_get()
            if self.voyage is not None and (not self.notices or self.notices[-1] != self.voyage.notice):
                self.notices.append(self.voyage.notice)
            if self.record:
                self.record(self)
            if self.frame > max(self.steps):
                return [pygame.event.Event(pygame.QUIT)]
            return self.steps.get(self.frame, [])

        game.Voyage = Watched
        pygame.event.get = get
        return self

    def __exit__(self, *exc):
        pygame.event.get, game.Voyage = self.real_get, self.real_voyage


class Play(unittest.TestCase):
    def setUp(self):
        # Each play-through starts with no saved voyage (the tests' own save folder: tests/__init__.py).
        import save
        for name in (save.FILE_NAME, save.PREVIOUS):
            (save.folder() / name).unlink(missing_ok=True)

    def test_sailing_reading_repairing_and_the_chart(self):
        steps = {5: [key(pygame.K_SPACE)], 30: [key(pygame.K_c)], 40: [key(pygame.K_c)], 60: [key(pygame.K_r)],
                 70: [key(pygame.K_m)], 80: [key(pygame.K_m)], 120: [key(pygame.K_F11)], 130: [key(pygame.K_F11)],
                 160: []}
        with Script(steps, start_port=None) as run:
            game.main(RED_SEA)
        self.assertIn("Anchor raised.", run.notices)
        self.assertIn("Repeatedly reading the water adds fatigue.", run.notices)

    def test_a_day_in_port(self):
        steps = {
            5: [key(pygame.K_e)],  # dock: the port screen opens on the market
            10: [key(pygame.K_2)],  # the Wares section: salt, its first row, in lots of 5
            12: [key(pygame.K_b)],
            16: [key(pygame.K_s, pygame.KMOD_SHIFT)],  # sell it all back
            20: [key(pygame.K_RIGHT), key(pygame.K_RIGHT)],  # past the chandler to the shipwright: the sunbuq is the first row
            22: [key(pygame.K_b)],
            26: [key(pygame.K_RIGHT), key(pygame.K_1)],  # the inn: sign on four
            28: [key(pygame.K_b)] * 4,
            32: [key(pygame.K_RIGHTBRACKET)] * 2 + [key(pygame.K_b)],  # the back room: a round, and the gossip
            36: [key(pygame.K_RIGHT), key(pygame.K_3)],  # the counting house: deposit 1,000
            38: [key(pygame.K_b)],
            40: [key(pygame.K_RIGHTBRACKET)] * 2 + [key(pygame.K_1), key(pygame.K_b)],  # the Shares section: one share
            44: [key(pygame.K_e)],  # cast off
            46: [key(pygame.K_SPACE), key(pygame.K_DOWN)],  # a sailing ship: Down shortens sail
            60: [],
        }
        with Script(steps, coins=6000) as run:
            game.main(RED_SEA)
        voyage = run.voyage
        text = "\n".join(run.notices)
        self.assertIn("Bought 5 units of salt", text)
        self.assertIn("Sold 5 units of salt", text)
        self.assertIs(voyage.vessel, SUNBUQ)
        self.assertEqual(voyage.crew, 4)
        self.assertIn("A merchant from", text)
        self.assertAlmostEqual(voyage.account.deposit, 1000, delta=20)  # a dawn's interest, if business ran past one
        self.assertEqual(sum(voyage.account.shares.values()), 1)
        self.assertIsNone(voyage.docked)
        self.assertEqual(voyage.sail, 2)
        self.assertIn("One reef.", text)

    def test_the_menu_starts_a_voyage_in_the_narrow_seas(self):
        steps = {2: [key(pygame.K_RIGHT)], 3: [key(pygame.K_RETURN)], 8: [key(pygame.K_SPACE)],
                 9: [key(pygame.K_DOWN)], 40: []}
        with Script(steps, start_port=None) as run:
            game.main()
        voyage = run.voyage
        self.assertIs(voyage.sea, NARROW_SEAS)
        self.assertEqual(voyage.chart.ports[0].name, "London")
        self.assertIn("London", run.notices[0])

    def test_the_close_view_follows_the_ship_and_draws_the_town(self):
        frames = []
        steps = {3: [key(pygame.K_z)], 5: [key(pygame.K_SPACE)], 70: [key(pygame.K_z)], 80: [key(pygame.K_z)],
                 120: []}
        with Script(steps, start_port=0, record=lambda run: frames.append(time.perf_counter())) as run:
            game.main(NARROW_SEAS)
        gaps = sorted(b - a for a, b in zip(frames[10:], frames[11:]))
        self.assertLess(gaps[len(gaps) // 2], 0.06)  # chunks paint a few a frame; the loop keeps going

    def test_every_port_shows_its_amenities_up_close(self):
        import close
        import terrain
        for sea in (RED_SEA, NARROW_SEAS):
            chart = sailing.load_chart(sea)
            view = close.CloseView(chart, terrain.Painted(pygame.Surface((8, 8)), b"", b"", (8, 8)))
            for port in chart.ports:
                kinds = {building.kind for building in view.towns[port.name].buildings}
                offered = {"shipwright": "shipyard"}
                for amenity in sea.port(port.name).amenities:
                    self.assertIn(offered.get(amenity, amenity), kinds, port.name)
                self.assertEqual("shipyard" in kinds, "shipwright" in sea.port(port.name).amenities, port.name)
                self.assertIn("pier", kinds)

    def test_industries_stand_on_ground_that_suits_them_and_grow_with_the_town(self):
        import town
        chart = sailing.load_chart(NARROW_SEAS)
        london = chart.ports[0]
        poor = town.lay_out(chart, NARROW_SEAS, london, prosperity=0)
        rich = town.lay_out(chart, NARROW_SEAS, london, prosperity=40)
        industries = lambda laid: [b for b in laid.buildings if b.kind in town.INDUSTRY]
        self.assertLess(len(industries(poor)), len(industries(rich)))
        for building in industries(rich):
            tile = chart.rows[int(building.y // town.CELL)][int(building.x // town.CELL)]
            self.assertIn(tile, town.INDUSTRY[building.kind].terrains, building.kind)
        invested = town.lay_out(chart, NARROW_SEAS, london, prosperity=0, invested=("windmill",))
        self.assertIn("windmill", [b.kind for b in industries(invested)])

    def test_northern_ports_have_their_own_scenes(self):
        import port_ui
        painted = []
        real = dict(port_ui.SCENES["north"])
        for tab, paint in real.items():
            port_ui.SCENES["north"][tab] = lambda size, port, tab=tab, paint=paint: painted.append((tab, port)) or paint(size, port)
        steps = {5: [key(pygame.K_e)], 8: [key(pygame.K_RIGHT)], 11: [key(pygame.K_RIGHT)],
                 14: [key(pygame.K_RIGHT)], 17: [key(pygame.K_RIGHT)], 21: []}
        try:
            with Script(steps) as run:
                game.main(NARROW_SEAS)
        finally:
            port_ui.SCENES["north"].update(real)
        # Every northern scene the play-through opens is a painting (assets/scenes), none drawn.
        self.assertEqual(painted, [])

    def test_the_desk_follows_the_ship_into_the_next_sea(self):
        from seas import BISCAY
        from vessels import COG

        def under_way_off_brittany(voyage):
            voyage.position = NARROW_SEAS.tile(-5.5, 47.75, voyage.chart.size)
            voyage.vessel, voyage.crew, voyage.anchored = COG, 10, False
            voyage.heading = 90
            voyage.set_wind(Vector2(0, 1.3))

        steps = {3: [key(pygame.K_z)], 40: [key(pygame.K_z)], 60: [key(pygame.K_m)], 66: []}
        with Script(steps, start_port=None, prepare=under_way_off_brittany) as run:
            game.main(NARROW_SEAS)
        self.assertIs(run.voyage.sea, BISCAY)
        self.assertIn("You sail on into the Bay of Biscay.", run.notices)

    def test_starting_over_after_a_wreck_keeps_trading_in_every_sea_sailed(self):
        # Biscay's merchants keep sailing after the restart, and dock in markets the new voyage must know.
        from seas import BISCAY
        from vessels import COG
        voyages = []

        def under_way_off_brittany(voyage):
            voyages.append(voyage)
            if len(voyages) == 1:
                voyage.position = NARROW_SEAS.tile(-5.5, 47.75, voyage.chart.size)
                voyage.vessel, voyage.crew, voyage.anchored = COG, 10, False
                voyage.heading = 90
            voyage.set_wind(Vector2(0, 1.3))

        def wreck_in_biscay(run):
            if run.voyage is voyages[0] and run.voyage.sea is BISCAY:
                run.voyage.hull = 0

        steps = {60: [key(pygame.K_RETURN)], 90: []}
        with Script(steps, start_port=None, prepare=under_way_off_brittany, record=wreck_in_biscay) as run:
            game.main(NARROW_SEAS)
        self.assertEqual(len(voyages), 2)
        again = voyages[1]
        self.assertIs(again.sea, NARROW_SEAS)
        for port in NARROW_SEAS.ports + BISCAY.ports:
            self.assertIn(port.name, again.markets)
            self.assertIn(port.name, again.inns)

    def test_selling_a_rare_ware_from_the_hold(self):
        from market import GOODS
        silk, salt = GOODS["silk"], GOODS["salt"]

        def silk_and_salt(voyage):
            voyage.hold.wares[silk], voyage.hold.wares[salt] = 3, 2

        steps = {5: [key(pygame.K_e)], 8: [key(pygame.K_h)], 10: [key(pygame.K_DOWN)],
                 12: [key(pygame.K_s)], 14: [key(pygame.K_UP), key(pygame.K_s, pygame.KMOD_SHIFT)], 18: []}
        with Script(steps) as run:
            run.prepare = silk_and_salt
            game.main(RED_SEA)
        self.assertIn("Sold one unit of silk", "\n".join(run.notices))
        self.assertEqual((run.voyage.hold.owned(silk), run.voyage.hold.owned(salt)), (2, 0))

    def test_quitting_from_the_menu(self):
        with Script({2: [key(pygame.K_ESCAPE)]}, start_port=None) as run:
            game.main()
        self.assertIsNone(run.voyage)

    def test_the_loop_keeps_pace(self):
        with Script({200: []}, start_port=None) as run:
            game.main(RED_SEA)
        frames = sorted(b - a for a, b in zip(run.times[20:], run.times[21:]))
        # Generous, so a busy machine doesn't fail it: the median frame well inside 1/30 s.
        self.assertLess(frames[len(frames) // 2], 1 / 30)


if __name__ == "__main__":
    unittest.main()
