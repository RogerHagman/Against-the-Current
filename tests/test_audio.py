"""Sound: which beds rise and which cues sound for what happens on the voyage."""
import tempfile
import unittest
from random import Random

from pygame import Vector2

import audio
from audio import AUDIO, BEDS, CUES, Scene, Soundboard, Soundscape
from market import GOODS
from sailing import chart_for
from seas import NARROW_SEAS
from tests.test_ships import docked
from tests.test_weather import OPEN_SEA, at_sea
from vessels import COG
from weather import STORM


def listen(voyage, scape=None, seconds=1 / 30, frames=1, scene=None):
    """Run the soundscape over some frames; returns every cue it played."""
    scape = scape or Soundscape(Random(1))
    heard = []
    for _ in range(frames):
        heard += scape.update(voyage, seconds, scene)
    return heard


class Recordings(unittest.TestCase):
    def test_every_sound_named_is_in_the_library(self):
        for file in BEDS.values():
            self.assertTrue((AUDIO / file).exists(), file)
        for files, volume in CUES.values():
            for file in files:
                self.assertTrue((AUDIO / file).exists(), file)
            self.assertTrue(0 < volume <= 1)


class WhatTheCrewDoes(unittest.TestCase):
    def test_docking_and_casting_off_and_the_anchor(self):
        voyage = docked()
        scape = Soundscape(Random(1))
        listen(voyage, scape)
        voyage.toggle_dock()  # cast off
        self.assertIn("mooring", listen(voyage, scape))
        voyage.toggle_anchor()
        self.assertIn("anchor", listen(voyage, scape))
        voyage.position = voyage.chart.ports[0].position
        voyage.toggle_dock()
        self.assertIn("mooring", listen(voyage, scape))

    def test_trading_rings_the_coins_and_sets_down_the_cargo(self):
        voyage = docked()
        scape = Soundscape(Random(1))
        listen(voyage, scape)
        salt = GOODS["salt"]
        voyage.trade(salt, True, 5)
        heard = listen(voyage, scape)
        self.assertIn("coins", heard)
        self.assertIn("cargo", heard)

    def test_reefing_splitting_straining_and_losing_the_mast(self):
        ship = at_sea(COG)
        ship.chart, ship.position = OPEN_SEA, Vector2(21, 21)
        scape = Soundscape(Random(1))
        listen(ship, scape)
        ship.trim(-1)
        self.assertIn("luff", listen(ship, scape))
        ship.strain = 31
        self.assertIn("strain", listen(ship, scape))
        ship.notice = "A sail splits with a crack like a gun! The crew bends on a spare, close-reefed."
        ship.sail = 0
        heard = listen(ship, scape)
        self.assertIn("split", heard)
        self.assertNotIn("luff", heard)  # the split, not a reef
        ship.dismasted, ship.hull = True, ship.hull - 15
        heard = listen(ship, scape)
        for cue in audio.MAST:
            self.assertIn(cue, heard)

    def test_a_shore_strike_jars_the_timbers(self):
        ship = at_sea(COG)
        scape = Soundscape(Random(1))
        listen(ship, scape)
        ship.hull -= 6
        self.assertIn("impact", listen(ship, scape))

    def test_the_paddle_strokes_while_you_paddle(self):
        raft = docked()
        raft.docked, raft.anchored = None, False
        raft.chart, raft.position = OPEN_SEA, Vector2(21, 21)
        heard = listen(raft, frames=90, scene=Scene(paddling=True))  # three seconds
        self.assertEqual(heard.count("oar"), 4)  # a stroke straight away, then one every 0.85 s
        self.assertEqual(listen(raft, frames=90).count("oar"), 0)

    def test_a_loaded_voyage_is_not_heard_as_a_change(self):
        scape = Soundscape(Random(1))
        listen(docked(coins=100), scape)
        self.assertEqual([cue for cue in listen(docked(coins=99999), scape) if cue in ("coins", "mooring")], [])


class TheBeds(unittest.TestCase):
    def test_open_sea_in_a_moderate_breeze(self):
        ship = at_sea(COG)
        ship.chart, ship.position = OPEN_SEA, Vector2(21, 21)
        ship.set_wind(Vector2(1.0, 0))
        scape = Soundscape(Random(1))
        listen(ship, scape)
        levels = scape.levels
        self.assertEqual(levels["sea"], 1.0)
        self.assertGreater(levels["breeze"], 0.5)
        self.assertLess(levels["storm_wind"], 0.1)
        self.assertEqual((levels["market"], levels["tavern"], levels["heavy_rain"]), (0, 0, 0))

    def test_a_storm_howls_pours_and_thunders(self):
        ship = at_sea(COG)
        ship.chart, ship.position = OPEN_SEA, Vector2(21, 21)
        ship.set_wind(Vector2(STORM + 0.3, 0))
        ship.anchored = True
        scape = Soundscape(Random(2))
        heard = listen(ship, scape, seconds=0.5, frames=200)  # a hundred seconds
        self.assertGreater(scape.levels["storm_wind"], 0.9)
        self.assertEqual(scape.levels["heavy_rain"], 1.0)
        self.assertGreaterEqual(heard.count("thunder"), 2)

    def test_the_red_sea_s_breeze_is_dry_air(self):
        ship = at_sea()  # a jalba in the Red Sea
        ship.set_wind(Vector2(1.0, 0))
        scape = Soundscape(Random(1))
        listen(ship, scape)
        self.assertGreater(scape.levels["dry_air"], 0.5)
        self.assertEqual(scape.levels["breeze"], 0)
        self.assertEqual(scape.levels["light_rain"], 0)

    def test_in_port_the_market_and_the_inn(self):
        voyage = docked()
        scape = Soundscape(Random(1))
        listen(voyage, scape, scene=Scene(port_tab="market"))
        market = dict(scape.levels)
        self.assertEqual((market["market"], market["tavern"]), (1.0, 0.0))
        # The sea and the shore make way for the market.
        self.assertLess(market["sea"] * audio.BED_GAIN["sea"], market["market"] * audio.BED_GAIN["market"] / 3)
        self.assertLess(market["shore"] * audio.BED_GAIN["shore"], market["market"] * audio.BED_GAIN["market"] / 2)
        listen(voyage, scape, scene=Scene(port_tab="inn"))
        inn = scape.levels
        self.assertEqual(inn["tavern"], 1.0)
        self.assertLess(inn["market"], 0.2)
        self.assertLess(inn["sea"], market["sea"])  # indoors, fainter still
        self.assertLess(inn["sea"] * audio.BED_GAIN["sea"], inn["tavern"] * audio.BED_GAIN["tavern"] / 5)
        voyage.toggle_dock()
        listen(voyage, scape)
        self.assertEqual(scape.levels["sea"], 1.0)  # back at sea, the sea comes back

    def test_the_shore_laps_louder_nearer_the_coast(self):
        chart = chart_for(NARROW_SEAS)
        ship = at_sea(COG)
        ship.chart = chart
        far = Soundscape(Random(1))
        ship.position = Vector2(20, 60)  # out in the Channel's western approaches
        listen(ship, far)
        ship.position = chart.ports[0].position  # up the Thames at London
        near = Soundscape(Random(1))
        listen(ship, near)
        self.assertGreater(near.levels["shore"], far.levels["shore"])


class Playing(unittest.TestCase):
    def test_the_soundboard_plays_without_a_sound_card_and_keeps_its_volume(self):
        folder = tempfile.mkdtemp(prefix="atc-sound-")
        board = Soundboard(folder, Random(1))
        voyage = docked()
        for _ in range(30):
            board.update(voyage, 1 / 30, Scene(port_tab="market"))
        self.assertIn("half", board.cycle_volume())
        self.assertIn("off", board.cycle_volume())
        board.update(voyage, 1 / 30)
        self.assertEqual(Soundboard(folder).volume, 0.0)  # the choice is remembered
        self.assertIn("full", board.cycle_volume())
        board.silence()


if __name__ == "__main__":
    unittest.main()
