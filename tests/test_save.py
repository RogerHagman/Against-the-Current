"""Saving a voyage and taking it up again: nothing lost, nothing changed, and bad saves refused."""
import json
import os
import tempfile
import unittest
from dataclasses import fields
from datetime import datetime, timedelta
from pathlib import Path
from random import Random
from unittest import mock

import pygame
from pygame import Vector2

import save
from market import GOODS
from sailing import PortTraffic, Voyage, chart_for
from seas import BISCAY, NARROW_SEAS
from tests.test_play import Script, key
from vessels import COG


def well_under_way():
    """A voyage with something in every corner: a cog and crew, wares, books at the counting house,
    a rare sale, two seas' traffic, and an hour or two of weather behind her."""
    chart = chart_for(NARROW_SEAS)
    traffics = {NARROW_SEAS.key: PortTraffic(chart, Random(3)), BISCAY.key: PortTraffic(chart_for(BISCAY), Random(4))}
    voyage = Voyage(chart, Random(7), ventures=[ship.venture for traffic in traffics.values() for ship in traffic.ships])
    voyage.meet(BISCAY)
    london = chart.ports[0]
    voyage.position = london.position
    voyage.toggle_dock()
    voyage.hold.coins = 40000
    voyage.buy_vessel(COG)
    voyage.hire(10)
    voyage.trade(GOODS["wool"], True, 5)
    voyage.hold.wares[GOODS["silk"]] = 3
    voyage.deposit(2000)
    voyage.buy_shares(traffics[NARROW_SEAS.key].ships[1].venture, 2)
    voyage.rare.setdefault("London", {})
    voyage.captain.set_level("trade", 1)
    voyage.toggle_dock()
    voyage.anchored = False
    for _ in range(240):
        voyage.update(1 / 10, 0.3, False, False)
        for traffic in traffics.values():
            traffic.update(1 / 10, voyage.markets, voyage.account)
    return voyage, traffics


class Places(unittest.TestCase):
    def test_a_place_is_kept_in_degrees_and_found_again_on_another_grid(self):
        from seas import RED_SEA
        from sailing import chart_for
        size = chart_for(RED_SEA).size
        jeddah = Vector2(next(port for port in chart_for(RED_SEA).ports if port.name == "Jeddah").position)
        kept = save.place(jeddah, RED_SEA)
        self.assertEqual(save.to_place(kept, RED_SEA), [jeddah.x, jeddah.y])  # the same grid: to the last bit
        lon, lat = kept[:2]
        self.assertAlmostEqual(lon, 39.2, delta=0.3)
        self.assertAlmostEqual(lat, 21.5, delta=0.3)
        # Saved on a grid four times finer (the 4x test), it comes back at the same longitude and latitude.
        finer = [lon, lat, jeddah.x * 4, jeddah.y * 4, size[0] * 4, size[1] * 4]
        back = save.to_place(finer, RED_SEA)
        self.assertAlmostEqual(back[0], jeddah.x, places=6)
        self.assertAlmostEqual(back[1], jeddah.y, places=6)


class Test4x(unittest.TestCase):
    def test_the_4x_test_saves_apart_from_the_player_s_voyage(self):
        import os
        from unittest import mock
        import main
        with tempfile.TemporaryDirectory() as folder, mock.patch.dict(
                os.environ, {"AGAINST_THE_CURRENT_SAVES": folder, "AGAINST_THE_CURRENT_CACHE": folder + "/c"}):
            usual = save.path()
            main.keep_test_apart()
            self.assertNotEqual(save.path(), usual)
            self.assertEqual(save.path().parent.name, "4x test")
            self.assertEqual(save.path().parent.parent, usual.parent)

    def test_the_4x_red_sea_is_four_times_finer_with_its_currents_in_the_same_places(self):
        import subprocess
        import sys
        script = ("import seas, sailing; c = sailing.load_chart(seas.RED_SEA); "
                  "print(c.size[0], c.size[1], seas.RED_SEA.currents[0][0].x, seas.RED_SEA.name)")
        env = dict(__import__("os").environ, AGAINST_THE_CURRENT_TEST_4X="1", SDL_VIDEODRIVER="dummy")
        out = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, env=env,
                             cwd=str(__import__("pathlib").Path(save.__file__).parent)).stdout.split()
        self.assertEqual(out[:2], ["476", "684"])
        self.assertAlmostEqual(float(out[2]), 53 * 4, delta=0.01)
        self.assertIn("4x test", " ".join(out[3:]))


class Codecs(unittest.TestCase):
    def test_every_part_of_a_voyage_is_saved(self):
        # A new Voyage field needs a line in save.CODECS (or a place in save.SPECIAL), or this fails.
        missing = {field.name for field in fields(Voyage)} - set(save.CODECS) - save.SPECIAL
        self.assertEqual(missing, set())

    def test_a_voyage_comes_back_exactly_as_it_was(self):
        voyage, traffics = well_under_way()
        log = [(12.5, "Docked at London."), (13.0, "Anchor raised.")]
        before = save.snapshot(voyage, NARROW_SEAS, traffics, log)
        saved = save.restore(json.loads(json.dumps(before)))  # through JSON, as on disk
        after = save.snapshot(saved.voyage, saved.home, saved.traffics, saved.log)
        for part in ("voyage", "traffic", "log", "home"):
            self.assertEqual(before[part], after[part], part)
        self.assertIs(saved.voyage.vessel, COG)
        self.assertEqual(saved.voyage.crew, voyage.crew)
        self.assertEqual(saved.voyage.account.shares, voyage.account.shares)

    def test_shares_are_held_in_the_traffic_s_own_ventures(self):
        voyage, traffics = well_under_way()
        saved = save.restore(save.snapshot(voyage, NARROW_SEAS, traffics))
        ships = [ship.venture for traffic in saved.traffics.values() for ship in traffic.ships]
        self.assertEqual(len(saved.voyage.ventures), len(ships))
        for venture, ship_venture in zip(saved.voyage.ventures, ships):
            self.assertIs(venture, ship_venture)  # a dividend paid to the ship reaches your account

    def test_a_save_from_before_the_new_ships_sets_them_sailing(self):
        voyage, traffics = well_under_way()
        data = save.snapshot(voyage, NARROW_SEAS, traffics)
        for state in data["traffic"].values():
            del state["ships"][3:]  # as saved when each sea had three ships
        saved = save.restore(data)
        for traffic in saved.traffics.values():
            self.assertEqual(len(traffic.ships), 6)
        self.assertEqual(len(saved.voyage.ventures), 6 * len(saved.traffics))

    def test_a_loaded_voyage_sails_on_as_the_original_would_have(self):
        voyage, traffics = well_under_way()
        saved = save.restore(json.loads(json.dumps(save.snapshot(voyage, NARROW_SEAS, traffics))))
        for state, seas in ((voyage, traffics), (saved.voyage, saved.traffics)):
            for _ in range(600):  # a couple of game days: weather, wages, markets and merchants all move
                state.update(1 / 10, -0.2, False, False)
                for traffic in seas.values():
                    traffic.update(1 / 10, state.markets, state.account)
        self.assertEqual(save.snapshot(voyage, NARROW_SEAS, traffics)["voyage"],
                         save.snapshot(saved.voyage, NARROW_SEAS, saved.traffics)["voyage"])


class Files(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix="atc-save-test-"))
        self.file = self.folder / save.FILE_NAME

    def test_saving_keeps_the_save_before(self):
        voyage, traffics = well_under_way()
        save.save(voyage, NARROW_SEAS, traffics, where=self.file)
        voyage.hold.coins = 7
        save.save(voyage, NARROW_SEAS, traffics, where=self.file)
        self.assertEqual(save.load(self.file).voyage.hold.coins, 7)
        self.assertNotEqual(save.load(self.folder / save.PREVIOUS).voyage.hold.coins, 7)
        self.assertEqual(sorted(path.name for path in self.folder.iterdir()),
                         sorted([save.PREVIOUS, save.FILE_NAME, save.BACKUPS]))
        self.assertEqual(len(list((self.folder / save.BACKUPS).iterdir())), 1)
        self.assertIn("7 coins", save.summary(self.file))

    def test_no_save_a_spoiled_save_and_a_newer_game_s_save_are_refused(self):
        self.assertIsNone(save.summary(self.file))
        with self.assertRaises(save.SaveError):
            save.load(self.file)
        self.file.write_text("{ half a voy")
        with self.assertRaises(save.SaveError):
            save.load(self.file)
        self.file.write_text(json.dumps({"voyage": {"sea": "atlantis"}, "traffic": {}}))
        with self.assertRaises(save.SaveError):
            save.load(self.file)
        voyage, traffics = well_under_way()
        data = save.snapshot(voyage, NARROW_SEAS, traffics)
        data["format"] = save.FORMAT + 1
        self.file.write_text(json.dumps(data))
        with self.assertRaises(save.SaveError) as refused:
            save.load(self.file)
        self.assertIn("newer game", str(refused.exception))
        self.assertIsNone(save.summary(self.file))

    def test_a_new_voyage_sets_the_saved_one_aside_whole(self):
        self.assertIsNone(save.set_aside(self.file))  # nothing saved, nothing to set aside
        voyage, traffics = well_under_way()
        save.save(voyage, NARROW_SEAS, traffics, where=self.file)
        voyage.hold.coins = 7
        save.save(voyage, NARROW_SEAS, traffics, where=self.file)
        when = datetime(1350, 6, 1, 9, 30)
        shelved = save.set_aside(self.file, now=when)
        self.assertFalse(self.file.exists())
        self.assertFalse((self.folder / save.PREVIOUS).exists())
        self.assertEqual(shelved.parent.name, save.EARLIER)
        self.assertEqual(save.load(shelved).voyage.hold.coins, 7)
        self.assertNotEqual(save.load(shelved.with_name(shelved.stem + ".previous.json")).voyage.hold.coins, 7)
        self.assertEqual(save.earlier(self.file), [shelved])
        save.save(voyage, NARROW_SEAS, traffics, where=self.file)  # the same second again: a name of its own
        again = save.set_aside(self.file, now=when)
        self.assertNotEqual(again, shelved)
        self.assertEqual(set(save.earlier(self.file)), {shelved, again})


class Safeguards(unittest.TestCase):
    """A voyage is never lost to a stray save, a bug or an update."""

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix="atc-guard-test-"))
        self.file = self.folder / save.FILE_NAME

    def test_the_autosave_never_replaces_another_voyage(self):
        voyage, traffics = well_under_way()
        voyage.hours = 300 * 24
        save.save(voyage, NARROW_SEAS, traffics, where=self.file)
        fresh, fresh_traffics = well_under_way()  # a new voyage saved without setting the old one aside
        fresh.hold.coins = 7
        save.save(fresh, NARROW_SEAS, fresh_traffics, where=self.file)
        self.assertEqual(save.load(self.file).voyage.hold.coins, 7)
        shelved = save.earlier(self.file)
        self.assertEqual(len(shelved), 1)
        self.assertEqual(save.load(shelved[0]).voyage.hours, 300 * 24)

    def test_the_same_voyage_saves_over_itself_and_keeps_its_id(self):
        voyage, traffics = well_under_way()
        save.save(voyage, NARROW_SEAS, traffics, where=self.file)
        taken_up = save.load(self.file).voyage
        self.assertEqual(taken_up.voyage_id, voyage.voyage_id)
        taken_up.hold.coins = 9
        save.save(taken_up, NARROW_SEAS, traffics, where=self.file)
        self.assertEqual(save.earlier(self.file), [])
        self.assertEqual(save.read(self.file)["id"], voyage.voyage_id)

    def test_a_save_from_before_ids_is_set_aside_only_when_further_along(self):
        voyage, traffics = well_under_way()
        voyage.hours = 100 * 24
        data = save.snapshot(voyage, NARROW_SEAS, traffics)
        del data["id"]
        self.file.write_text(json.dumps(data))
        taken_up = save.load(self.file).voyage  # an old save taken up and sailed on: no setting aside
        taken_up.hours += 5
        save.save(taken_up, NARROW_SEAS, traffics, where=self.file)
        self.assertEqual(save.earlier(self.file), [])
        self.file.write_text(json.dumps(data))  # but a day 1 voyage never replaces a day 100 one
        fresh, fresh_traffics = well_under_way()
        save.save(fresh, NARROW_SEAS, fresh_traffics, where=self.file)
        self.assertEqual(len(save.earlier(self.file)), 1)

    def test_backups_keep_the_recent_ones_then_one_a_day(self):
        shelf = self.folder / save.BACKUPS
        self.file.write_text("{}")
        for day in range(1, 41):
            for hour in (9, 18):
                save.back_up(self.file, now=datetime(1350, 1, 1) + timedelta(days=day, hours=hour))
        names = sorted(file.name for file in shelf.iterdir())
        self.assertEqual(len(names), save.BACKUPS_RECENT + save.BACKUPS_DAILY)
        self.assertEqual(len({name[:18] for name in names[:-save.BACKUPS_RECENT]}), save.BACKUPS_DAILY)
        save.back_up(self.file, "before 9.9.9")
        save.back_up(self.file, now=datetime(1351, 1, 1))
        self.assertTrue((shelf / "voyage before 9.9.9.json").exists())

    def test_a_save_from_another_version_is_kept_before_it_is_taken_up(self):
        voyage, traffics = well_under_way()
        data = save.snapshot(voyage, NARROW_SEAS, traffics)
        data["game"] = "0.1.0"
        self.file.write_text(json.dumps(data))
        save.load(self.file)
        kept = self.folder / save.BACKUPS / f"voyage before {save.__version__}.json"
        self.assertEqual(json.loads(kept.read_text())["game"], "0.1.0")

    def test_a_spoiled_autosave_is_set_aside_not_written_over(self):
        self.file.write_text("{ half a voy")
        voyage, traffics = well_under_way()
        save.save(voyage, NARROW_SEAS, traffics, where=self.file)
        self.assertEqual(save.earlier(self.file)[0].read_text(), "{ half a voy")


class TheMenuAsksFirst(unittest.TestCase):
    """With a voyage saved, choosing a sea asks before setting out, so a stray Enter can't start anew."""

    def setUp(self):
        import ui
        from menu import Menu
        pygame.font.init()
        self.menu = Menu(ui.load_fonts(), "Day 12, docked at Jeddah")

    def press(self, name):
        return self.menu.handle(pygame.event.Event(pygame.KEYDOWN, key=name))

    def test_a_new_voyage_takes_two_enters_and_esc_goes_back(self):
        from seas import SEAS
        self.assertEqual(self.menu.options[self.menu.chosen], "continue")
        self.press(pygame.K_RIGHT)
        self.assertIsNone(self.press(pygame.K_RETURN))  # asked, not set out
        self.assertIs(self.menu.confirming, SEAS[0])
        self.assertIsNone(self.press(pygame.K_ESCAPE))  # back: not quitting either
        self.assertIsNone(self.menu.confirming)
        self.assertIsNone(self.press(pygame.K_RETURN))
        self.assertIs(self.press(pygame.K_RETURN), SEAS[0])

    def test_moving_on_forgets_the_question_and_continue_never_asks(self):
        self.press(pygame.K_RIGHT)
        self.press(pygame.K_RETURN)
        self.press(pygame.K_RIGHT)
        self.assertIsNone(self.press(pygame.K_RETURN))  # a different sea: asked afresh
        self.press(pygame.K_DOWN)
        self.assertEqual(self.press(pygame.K_RETURN), "continue")

    def test_with_nothing_saved_one_enter_sets_out(self):
        import ui
        from menu import Menu
        from seas import SEAS
        menu = Menu(ui.load_fonts(), None)
        self.assertIs(menu.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN)), SEAS[0])


class Playing(unittest.TestCase):
    """The real loop: docking saves, quitting saves, Continue and F9 take the voyage up again."""

    def setUp(self):
        for name in (save.FILE_NAME, save.PREVIOUS):
            (save.folder() / name).unlink(missing_ok=True)

    def test_dock_quit_and_continue_from_the_menu(self):
        import main as game
        from seas import RED_SEA
        with Script({5: [key(pygame.K_e)], 8: [key(pygame.K_ESCAPE)], 10: []}, coins=4321) as run:
            game.main(RED_SEA)  # dock at Jeddah (a save), close the port, then quit (another)
        self.assertTrue(save.exists())
        self.assertIn("docked at Jeddah", save.summary())
        first = run.voyage
        with Script({2: [key(pygame.K_RETURN)], 12: []}, start_port=None) as run:
            game.main()  # the menu offers Continue first
        self.assertIsNone(run.voyage)  # no new voyage was made: the saved one was taken up
        saved = save.load()
        self.assertEqual(saved.voyage.hold.coins, first.hold.coins)
        self.assertEqual(saved.voyage.docked.name, "Jeddah")

    def test_setting_out_anew_from_the_menu_keeps_the_saved_voyage(self):
        import main as game
        from seas import RED_SEA
        with Script({5: [key(pygame.K_e)], 10: []}, coins=4321) as run:
            game.main(RED_SEA)  # dock at Jeddah and quit: saved
        first = save.load().voyage
        shelf = len(save.earlier())
        steps = {2: [key(pygame.K_RIGHT)], 3: [key(pygame.K_RETURN)], 4: [key(pygame.K_RETURN)], 20: []}
        with Script(steps, start_port=None, coins=5) as run:
            game.main()  # pick a sea, confirm, sail a moment, quit: the new voyage saves
        self.assertIsNotNone(run.voyage)
        self.assertIn("Earlier voyages", run.notices[0])
        self.assertEqual(save.load().voyage.hold.coins, 5)
        earlier = save.earlier()
        self.assertEqual(len(earlier), shelf + 1)
        kept = save.load(earlier[0]).voyage
        self.assertEqual((kept.hold.coins, kept.docked.name, kept.hours), (first.hold.coins, "Jeddah", first.hours))

    def test_f9_after_a_wreck_goes_back_to_the_last_save(self):
        import main as game
        from seas import RED_SEA

        def wreck(run):
            if run.frame == 20 and run.voyage:
                run.voyage.hull = 0

        saves, loads = [], []
        real_save, real_load = save.save, save.load

        def saving(voyage, *args, **kwargs):
            saves.append(voyage.hours)
            return real_save(voyage, *args, **kwargs)

        def loading(*args, **kwargs):
            loads.append(real_load(*args, **kwargs))
            return loads[-1]

        steps = {5: [key(pygame.K_F5)], 30: [key(pygame.K_F9)], 40: []}
        save.save, save.load = saving, loading
        try:
            with Script(steps, start_port=None, coins=999, record=wreck) as run:
                game.main(RED_SEA)
        finally:
            save.save, save.load = real_save, real_load
        self.assertTrue(run.voyage.failed)
        self.assertEqual(len(loads), 1)
        self.assertTrue(loads[0].voyage.notice.startswith("Back to your saved voyage"))
        self.assertEqual(len(saves), 2)  # F5, then quitting: the wreck itself was never saved
        resumed = save.load()
        self.assertGreater(resumed.voyage.hull, 0)
        self.assertGreater(resumed.voyage.hours, saves[0])  # the voyage taken up sailed on and was saved

    def test_the_benchmark_leaves_the_player_s_save_alone(self):
        import benchmark
        with tempfile.TemporaryDirectory() as folder:
            benchmark.run(frames=40, headless=True, folder=folder)
        self.assertFalse(save.exists())


if __name__ == "__main__":
    unittest.main()


class Slots(unittest.TestCase):
    """Numbered save slots beside the autosave (on the 4x test first)."""

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix="atc-slots-test-"))
        patch = mock.patch.dict(os.environ, {"AGAINST_THE_CURRENT_SAVES": str(self.folder)})
        patch.start()
        self.addCleanup(patch.stop)

    def test_a_slot_is_written_apart_from_the_autosave_and_named_for_where_she_is(self):
        voyage, traffics = well_under_way()
        save.save(voyage, NARROW_SEAS, traffics)
        voyage.hold.coins = 7
        save.save(voyage, NARROW_SEAS, traffics, where=save.slot_path(2), name=save.default_name(voyage))
        save.save(voyage, NARROW_SEAS, traffics, where=save.slot_path(2), name=save.default_name(voyage))
        listed = save.slots()
        self.assertEqual([number for number, *_ in listed], list(range(save.SLOTS + 1)))
        self.assertEqual(listed[0][2], "Autosave")
        self.assertNotEqual(save.load().voyage.hold.coins, 7)  # the autosave is untouched
        self.assertEqual(save.load(save.slot_path(2)).voyage.hold.coins, 7)
        self.assertIn(voyage.vessel.name if voyage.vessel.sails else "Raft", listed[2][2])
        self.assertIsNone(listed[1][2])
        # A slot's save before the last is its own, never the autosave's.
        self.assertTrue((self.folder / "slot 2.previous.json").exists())
        self.assertTrue((self.folder / save.PREVIOUS).exists() is False or
                        save.load(self.folder / save.PREVIOUS).voyage.hold.coins != 7)

    def test_renaming_keeps_the_voyage(self):
        voyage, traffics = well_under_way()
        save.save(voyage, NARROW_SEAS, traffics, where=save.slot_path(1), name="first")
        save.rename(save.slot_path(1), "  Before the storm  ")
        self.assertEqual(save.slots()[1][2], "Before the storm")
        self.assertEqual(save.load(save.slot_path(1)).voyage.hold.coins, voyage.hold.coins)

    def test_the_panel_asks_before_writing_over_and_takes_a_typed_name(self):
        import pygame
        from slots_ui import SlotPanel
        voyage, traffics = well_under_way()
        save.save(voyage, NARROW_SEAS, traffics, where=save.slot_path(1), name="first")
        panel = SlotPanel()
        panel.show("save")
        enter = pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN, unicode="\r")
        self.assertIsNone(panel.handle(enter))  # slot 1 holds a voyage: asks first
        self.assertEqual(panel.handle(enter), ("save", 1))
        panel.chosen = 0
        self.assertIsNone(panel.handle(enter))  # the autosave can't be chosen to save into
        panel.chosen = 1
        panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_r, unicode="r"))
        for _ in "first":
            panel.handle(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_BACKSPACE, unicode="\b"))
        for letter in "Aden":
            panel.handle(pygame.event.Event(pygame.KEYDOWN, key=0, unicode=letter))
        self.assertEqual(panel.handle(enter), ("rename", save.slot_path(1), "Aden"))
        panel.show("load")
        self.assertEqual(panel.chosen, 1)
        self.assertEqual(panel.handle(enter), ("load", save.slot_path(1)))

    def shelf_row(self, second=0, name=None):
        """A tiny save for tests that only show its label."""
        data = {"format": save.FORMAT, "voyage": {}, "summary": f"{second} coins",
                "saved": "2026-12-10T12:15:00", "name": name}
        save.path().write_text(json.dumps(data))
        return save.set_aside(now=datetime(2026, 12, 12, 14, 3, second))

    def test_shelved_voyages_are_listed_newest_first_without_their_previous_saves(self):
        older = self.shelf_row(1)
        newest = self.shelf_row(3, "Indian Ocean")
        middle = self.shelf_row(2)
        os.utime(older, (2000000000, 2000000000))
        newest.with_suffix(".previous.json").write_text("backup")
        rows = save.shelved()
        self.assertEqual([row[0] for row in rows], [newest, middle, older])
        self.assertEqual(rows[0][1:], ("Indian Ocean", "3 coins", "2026-12-10T12:15:00", "Indian Ocean"))
        self.assertEqual(rows[1][1], "Set aside 12 Dec, 14:03")
        same_second = [self.shelf_row(3) for _ in range(10)]
        self.assertEqual(save.earlier()[:10], same_second[::-1])

    def test_shelf_refresh_reads_only_changed_files(self):
        older = self.shelf_row(1)
        newest = self.shelf_row(2)
        original = save.shelved()
        stat = newest.stat()
        with mock.patch.object(save, "read", wraps=save.read) as read:
            self.assertEqual(save.shelved(), original)
            read.assert_not_called()
            newest.write_text(newest.read_text().replace("2 coins", "9 coins"))
            os.utime(newest, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000_000))
            self.assertEqual(save.shelved()[0][2], "9 coins")
            read.assert_called_once_with(newest)
            read.reset_mock()
            newest.write_text(newest.read_text().replace("9 coins", "10 coins"))
            os.utime(newest, ns=(stat.st_atime_ns, stat.st_mtime_ns + 1_000_000_000))
            older.unlink()
            rows = save.shelved()
            self.assertEqual([row[2] for row in rows], ["10 coins"])
            read.assert_called_once_with(newest)

    def test_renaming_an_unnamed_earlier_voyage_starts_empty(self):
        from slots_ui import SlotPanel
        file = self.shelf_row()
        panel = SlotPanel()
        panel.show("load")
        right_click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=3)
        for event in (key(pygame.K_r), right_click):
            panel.handle(event, panel.row_rect(panel.chosen).center)
            action = panel.handle(key(pygame.K_RETURN))
            self.assertEqual(action, ("rename", file, ""))
            save.rename(*action[1:])
            panel.refresh()
            self.assertIsNone(save.read(file)["name"])
            self.assertEqual(panel.listed[panel.chosen][2], "Set aside 12 Dec, 14:03")

    def test_a_spoiled_shelved_voyage_is_listed_but_not_misread(self):
        file = self.shelf_row()
        file.write_text("spoiled")
        self.assertEqual(save.shelved(), [(file, "Set aside 12 Dec, 14:03", "Can't be read", None, None)])
        with self.assertRaises(save.SaveError):
            save.load_from_panel(file)

    def test_taking_up_an_earlier_voyage_sets_the_current_one_aside(self):
        voyage, traffics = well_under_way()
        for coins in (111, 222):
            voyage.hold.coins = coins
            save.save(voyage, NARROW_SEAS, traffics)
        chosen = save.set_aside()
        for coins in (333, 444):
            voyage.hold.coins = coins
            save.save(voyage, NARROW_SEAS, traffics)
        self.assertEqual(save.load_from_panel(chosen).voyage.hold.coins, 222)
        other, original = save.earlier()
        self.assertEqual(original, chosen)
        for file, current, previous in ((other, 444, 333), (chosen, 222, 111)):
            self.assertEqual(save.load(file).voyage.hold.coins, current)
            self.assertEqual(save.load(file.with_suffix(".previous.json")).voyage.hold.coins, previous)
        self.assertFalse(save.exists())

    def test_orphan_backups_on_either_side_survive_setting_aside(self):
        stamp = datetime(2026, 12, 12, 14, 3)
        first = self.shelf_row()
        first.unlink()
        on_shelf = first.with_suffix(".previous.json")
        on_shelf.write_text("older backup")
        (self.folder / save.PREVIOUS).write_text("current backup")
        rescued = save.set_aside(now=stamp)
        self.assertNotEqual(rescued, first)
        self.assertEqual(rescued.read_text(), "current backup")
        self.assertEqual(on_shelf.read_text(), "older backup")
        self.assertEqual(save.earlier(), [rescued])

    def test_failure_to_move_the_backup_restores_the_current_pair(self):
        voyage, traffics = well_under_way()
        save.save(voyage, NARROW_SEAS, traffics)
        chosen = save.set_aside()
        archive = chosen.read_bytes()
        save.path().write_text("current")
        previous = self.folder / save.PREVIOUS
        previous.write_text("previous")
        replace = os.replace

        def fail_on_backup(source, target):
            if source == previous:
                raise OSError("backup is busy")
            replace(source, target)

        with mock.patch.object(os, "replace", side_effect=fail_on_backup):
            with self.assertRaisesRegex(save.SaveError, "backup is busy"):
                save.load_from_panel(chosen)
        self.assertEqual(save.earlier(), [chosen])
        self.assertEqual(chosen.read_bytes(), archive)
        self.assertEqual((save.path().read_text(), previous.read_text()), ("current", "previous"))

    def test_the_panel_lists_earlier_voyages_below_the_slots(self):
        from slots_ui import SlotPanel
        self.shelf_row()
        newest = self.shelf_row(1)
        save.slot_path(5).write_bytes(newest.read_bytes())
        panel = SlotPanel()
        panel.show("load")
        self.assertEqual(panel.chosen, 5)
        panel.handle(key(pygame.K_DOWN))
        self.assertEqual(panel.handle(key(pygame.K_RETURN)), ("load", newest))

    def test_save_mode_cannot_pick_an_earlier_voyage(self):
        from slots_ui import SlotPanel
        self.shelf_row()
        panel = SlotPanel()
        panel.show("save")
        self.assertEqual(len(panel.listed), save.SLOTS + 1)
        panel.chosen = save.SLOTS
        panel.handle(key(pygame.K_DOWN))
        self.assertEqual(panel.chosen, 0)
        self.assertIsNone(panel.handle(key(pygame.K_RETURN)))

    def test_renaming_an_earlier_voyage_keeps_it(self):
        from slots_ui import SlotPanel
        voyage, traffics = well_under_way()
        save.save(voyage, NARROW_SEAS, traffics, name="Aden")
        file = save.set_aside()
        panel = SlotPanel()
        panel.show("load")
        panel.handle(key(pygame.K_r))
        panel.handle(pygame.event.Event(pygame.KEYDOWN, key=0, unicode="!"))
        action = panel.handle(key(pygame.K_RETURN))
        self.assertEqual(action, ("rename", file, "Aden!"))
        save.rename(*action[1:])
        self.assertEqual(save.shelved()[0][1], "Aden!")
        self.assertEqual(save.load(file).voyage.hold.coins, voyage.hold.coins)

    def test_many_earlier_voyages_scroll_and_stay_inside_the_panel(self):
        from slots_ui import SlotPanel
        files = [self.shelf_row(i) for i in range(15)]
        panel = SlotPanel()
        panel.show("load")
        area = panel.list_area()
        self.assertTrue(area.contains(panel.row_rect(panel.chosen)))
        for _ in files[1:]:
            panel.handle(key(pygame.K_DOWN))
        self.assertTrue(area.contains(panel.row_rect(panel.chosen)))
        self.assertEqual(panel.handle(key(pygame.K_RETURN)), ("load", files[0]))
        bottom = panel.scroll
        panel.handle(pygame.event.Event(pygame.MOUSEWHEEL, y=-100))
        self.assertEqual(panel.scroll, bottom)
        visible = list(panel.row_rects())
        self.assertTrue(all(rect.colliderect(area) for _, rect in visible))
        index, rect = visible[1]
        click = pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=1)
        self.assertEqual(panel.handle(click, rect.center), ("load", panel.listed[index][1]))
        self.assertIsNone(panel.handle(click, (rect.centerx, area.top - 1)))
        self.assertTrue(panel.open)
        panel.handle(pygame.event.Event(pygame.MOUSEWHEEL, y=100))
        self.assertEqual(panel.scroll, 0)

    def test_the_panel_draws_with_earlier_voyages(self):
        import ui
        from slots_ui import SlotPanel
        self.shelf_row()
        pygame.font.init()
        panel = SlotPanel()
        panel.show("load")
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        clip = canvas.get_clip()
        with mock.patch.object(ui, "text", wraps=ui.text) as printed:
            panel.draw(canvas, ui.load_fonts())
        labels = [call.args[2] for call in printed.call_args_list]
        self.assertIn("Earlier voyages", labels)
        self.assertIn("Set aside 12 Dec, 14:03", labels)
        self.assertEqual(canvas.get_clip(), clip)

    def test_a_failed_load_moves_nothing(self):
        import main as game
        file = self.shelf_row()
        data = save.read(file)
        data["format"] += 1
        file.write_text(json.dumps(data))
        save.path().write_text('{"summary":"Current voyage"}')
        steps = {1: [key(pygame.K_RETURN)], 2: [key(pygame.K_UP), key(pygame.K_RETURN)]}
        with mock.patch.object(game.seas, "TEST_4X", True), Script(steps) as run:
            with mock.patch("ui.text", wraps=game.ui.text) as printed:
                game.main()
        self.assertIsNone(run.voyage)
        self.assertTrue(any("newer game" in str(call.args[2]) and "Update" in str(call.args[2])
                            for call in printed.call_args_list))
        self.assertEqual(save.read(file), data)
        self.assertEqual(save.read(), {"summary": "Current voyage"})
        self.assertEqual(save.earlier(), [file])

    def test_shelf_only_continue_and_in_play_f9_restore_through_quit(self):
        import main as game
        from seas import RED_SEA
        voyage, traffics = well_under_way()
        save.save(voyage, NARROW_SEAS, traffics)
        normal = save.path().read_bytes()
        with mock.patch.dict(os.environ), mock.patch.object(game.seas, "TEST_4X", True):
            game.keep_test_apart()
            save.save(voyage, NARROW_SEAS, traffics)
            chosen = save.set_aside()
            archive = chosen.read_bytes()
            with Script({1: [key(pygame.K_RETURN)], 2: [key(pygame.K_RETURN)], 4: []}) as run:
                game.main()
            self.assertIsNone(run.voyage)
            self.assertEqual(save.load().voyage.hold.coins, voyage.hold.coins)
            # Start afresh, dock to autosave, then select the oldest shelf row with Up from Autosave.
            steps = {1: [key(pygame.K_e)], 2: [key(pygame.K_F9)],
                     3: [key(pygame.K_UP), key(pygame.K_RETURN)], 5: []}
            with Script(steps, coins=1234):
                game.main(RED_SEA)
            self.assertEqual(save.load().voyage.hold.coins, voyage.hold.coins)
            self.assertEqual(save.load(save.earlier()[0]).voyage.hold.coins, 1234)
            self.assertEqual(chosen.read_bytes(), archive)
        self.assertEqual(save.path().read_bytes(), normal)
        self.assertFalse(save.earlier())
