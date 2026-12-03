"""Saving a voyage and taking it up again: nothing lost, nothing changed, and bad saves refused."""
import json
import tempfile
import unittest
from dataclasses import fields
from pathlib import Path
from random import Random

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
    voyage.skills["textiles"] = 1
    voyage.toggle_dock()
    voyage.anchored = False
    for _ in range(240):
        voyage.update(1 / 10, 0.3, False, False)
        for traffic in traffics.values():
            traffic.update(1 / 10, voyage.markets, voyage.account)
    return voyage, traffics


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
        self.assertEqual(sorted(path.name for path in self.folder.iterdir()), sorted([save.PREVIOUS, save.FILE_NAME]))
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
