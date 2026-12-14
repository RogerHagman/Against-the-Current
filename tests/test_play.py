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
            events = self.steps.get(self.frame, [])
            return events(self) if callable(events) else events  # a step may be worked out as the frame comes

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

    def at_the_chart(self, steps, prepare=None):
        """A play-through with the chart table watched: where it is drawn, and its zoom each frame. The run's
        watched table is there for steps worked out as the frame comes."""
        tables = []

        class Watched(game.ChartTable):
            def __init__(self):
                super().__init__()
                self.zooms, self.sails = {}, {}
                tables.append(self)

            def draw(self, canvas, rect, overview, voyage, traffic, fonts, camera, cursor):
                self.seen = (rect, overview, camera)
                super().draw(canvas, rect, overview, voyage, traffic, fonts, camera, cursor)

        def record(run):
            if tables:
                run.watched = tables[-1]
                run.watched.zooms[run.frame] = run.watched.zoom
                run.watched.sails[run.frame] = run.voyage.sail  # as it stands before this frame's events

        real, game.ChartTable = game.ChartTable, Watched
        try:
            with Script(steps, start_port=None, prepare=prepare, record=record) as run:
                game.main(RED_SEA)
        finally:
            game.ChartTable = real
        return run, tables[-1]

    @staticmethod
    def board_click(run):
        """A click on the chart table or board in the cabin or boat, wherever the desk has drawn it."""
        corners = run.watched.cabin_table(run.watched.seen[0], run.voyage.vessel)
        middle = (sum(x for x, _ in corners) / 4, sum(y for _, y in corners) / 4)
        return [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=middle)]

    @staticmethod
    def wheel(steps, where="chart"):
        """A turn of the wheel over the middle of the chart on the table, over its tray, or anywhere (None)."""
        def event(run):
            at = (5, 5)
            if where is not None:
                rect, overview, camera = run.watched.seen
                _, area, _ = run.watched.layout(rect, overview, camera)
                at = area.center if where == "chart" else run.watched.tray_rects(rect)[1].center
            return [pygame.event.Event(pygame.MOUSEWHEEL, x=0, y=steps, flipped=False, precise_x=0.0,
                                       precise_y=float(steps), pos=at)]
        return event

    def test_map_and_cabin_shortcuts_start_empty_handed(self):
        def check(room, tool, next_key):
            def event(run):
                self.assertEqual((run.watched.room, run.watched.tool), (room, tool))
                return [key(next_key)]
            return event
        self.at_the_chart({3: [key(pygame.K_m)], 4: check("table", None, pygame.K_1),
                           5: check("table", "rule", pygame.K_1), 6: check("table", None, pygame.K_2),
                           7: check("table", "dividers", pygame.K_i), 8: check("cabin", None, pygame.K_m),
                           9: check("table", None, pygame.K_BACKSPACE), 10: check("cabin", None, pygame.K_i)})

    def test_the_wheel_zooms_the_raft_s_chart_and_it_opens_on_the_whole_sea(self):
        # M opens the chart directly, including on the raft.
        steps = {5: [key(pygame.K_m)], 15: self.wheel(3), 20: [key(pygame.K_m)],
                 25: [key(pygame.K_m)], 35: []}
        run, table = self.at_the_chart(steps)
        self.assertEqual(run.voyage.vessel.key, "raft")
        self.assertGreater(table.zooms[18], 1.5)
        self.assertEqual(table.zooms[33], 1.0)
        self.assertEqual(table.room, "table")

    def test_the_wheel_reefs_at_sea_and_zooms_at_the_table(self):
        def sunbuq(voyage):
            voyage.vessel, voyage.crew = SUNBUQ, SUNBUQ.crew_max
        steps = {5: [key(pygame.K_SPACE)], 8: self.wheel(-1, where=None),  # at sea: a reef taken in
                 12: [key(pygame.K_m)],
                 20: self.wheel(2), 24: self.wheel(-1, where="tray"), 28: []}  # at the table: zoom, never a reef
        run, table = self.at_the_chart(steps, prepare=sunbuq)
        self.assertEqual(run.voyage.vessel, SUNBUQ)
        self.assertGreater(table.zooms[23], 1.4)
        self.assertEqual(table.zooms[27], table.zooms[23])  # the tray isn't the chart
        # Each frame's record is taken before its events: a wheel at frame f shows at f + 1.
        sails = table.sails
        self.assertEqual(sails[9], sails[8] - 1)  # at sea: a reef taken in
        self.assertEqual(sails[21], sails[20])  # at the table: the wheel zooms, never reefs
        self.assertEqual(sails[25], sails[24])  # nor over its tray

    def test_turning_the_glass_needs_the_table_and_loading_starts_it_idle(self):
        def offshore(voyage):
            voyage.vessel = SUNBUQ
            voyage.position = Vector2(voyage.chart.ports[0].position) + (18, 0)
            voyage.hours = 12

        def idle(run):
            self.assertIsNone(run.watched.glass_started_at)
            return []

        def sail_on(run):
            self.assertIsNotNone(run.watched.glass_started_at)
            run.voyage.hours += 6
            return []

        def back_to_save(run):
            self.assertEqual(len(run.watched.glasses), 6)
            return [key(pygame.K_F9)]

        steps = {2: [key(pygame.K_F5), key(pygame.K_i)], 3: [key(pygame.K_3)], 4: idle,
                 5: self.board_click, 6: [key(pygame.K_l), key(pygame.K_3)], 7: idle,
                 8: [key(pygame.K_l), key(pygame.K_3)], 9: sail_on, 10: back_to_save, 11: idle}
        _, table = self.at_the_chart(steps, prepare=offshore)
        self.assertAlmostEqual(table.fix_hour, 12, delta=0.1)
        self.assertEqual(table.glasses, [])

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
            32: [key(pygame.K_RIGHTBRACKET), key(pygame.K_b)],  # the back room: a round, and the gossip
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

    def test_building_labels_toggle_by_key_and_footer_across_zoom(self):
        from unittest.mock import patch
        states, buttons = {}, {}
        draw = game.CloseView.draw_labels
        footer = game.ui.Desk.draw_footer

        def labels(view, *args, **kwargs):
            states[run.frame] = kwargs["building_labels"]
            return draw(view, *args, **kwargs)

        def watch(desk, *args, **kwargs):
            footer(desk, *args, **kwargs)
            buttons[run.frame] = desk.labels_button.copy()

        def click(script):
            button = buttons[script.frame - 1]
            self.assertTrue(button.width)
            return [pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1, pos=button.center)]

        steps = {2: [key(pygame.K_z)], 4: [key(pygame.K_n)], 6: [key(pygame.K_z)],
                 8: [key(pygame.K_z)], 10: click, 12: []}
        with Script(steps) as run, patch.object(game.CloseView, "draw_labels", labels), \
                patch.object(game.ui.Desk, "draw_footer", watch):
            game.main(NARROW_SEAS)
        self.assertEqual([states[n] for n in (3, 5, 9, 11)], [True, False, False, True])
        self.assertFalse(buttons[7].width)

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
