"""The packaged game (tools/package_game.py): it carries no source files and has no console."""
import os
import tempfile
import unittest
from importlib import util
from pathlib import Path
from unittest import mock

import pygame

import main
import terrain
from __version__ import __version__
from sailing import chart_for
from seas import NARROW_SEAS

ROOT = Path(__file__).resolve().parent.parent


def packager():
    spec = util.spec_from_file_location("package_game", ROOT / "tools" / "package_game.py")
    module = util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class Packaging(unittest.TestCase):
    def test_charts_are_known_by_the_version_without_source(self):
        chart = chart_for(NARROW_SEAS)
        with mock.patch.object(terrain, "__file__", str(ROOT / "nowhere" / "terrain.pyc")):
            packaged = terrain.chart_key(chart)
            self.assertEqual(terrain.chart_key(chart), packaged)
            with mock.patch.object(terrain, "__version__", "0.0.1"):
                self.assertNotEqual(terrain.chart_key(chart), packaged)

    def test_a_crash_is_written_beside_the_saves(self):
        with tempfile.TemporaryDirectory() as folder:
            with mock.patch.dict(os.environ, {"AGAINST_THE_CURRENT_SAVES": str(Path(folder) / "new")}):
                try:
                    raise ValueError("the bilge is full")
                except ValueError:
                    main.note_crash()
            text = (Path(folder) / "new" / "crash.txt").read_text(encoding="utf-8")
        self.assertIn(__version__, text)
        self.assertIn("ValueError: the bilge is full", text)

    def test_everything_it_carries_is_there(self):
        for source, _ in packager().CARRIED:
            self.assertTrue((ROOT / source).exists(), source)

    def test_every_folder_the_game_reads_is_carried(self):
        carried = {source for source, _ in packager().CARRIED}
        self.assertLessEqual({path.relative_to(ROOT).parts[0] for path in (
            main.ICON, *(sea.chart_file for sea in main.seas.SEAS))}, carried)

    def test_windows_shows_the_version(self):
        text = packager().version_info()
        self.assertIn(f'"ProductVersion", "{__version__}"', text)
        compile(text, "version_info.txt", "eval")  # PyInstaller evaluates it

    def test_the_icon_is_square(self):
        self.assertEqual(pygame.image.load(main.ICON).get_size(), (256, 256))


if __name__ == "__main__":
    unittest.main()
