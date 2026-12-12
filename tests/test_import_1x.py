"""Copying the 1x voyage into a 4x save slot (tools/import_1x_save.py): the voyage comes over where it was,
the 1x save is left alone, and a slot that holds a voyage is never written over."""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from random import Random

from pygame import Vector2

import save
from sailing import PortTraffic, Voyage, chart_for
from seas import BALTIC

ROOT = Path(__file__).resolve().parent.parent
TOOL = ROOT / "tools" / "import_1x_save.py"


def run(folder, *args):
    env = {key: value for key, value in os.environ.items() if key != "AGAINST_THE_CURRENT_TEST_4X"}
    env.update(AGAINST_THE_CURRENT_SAVES=folder, SDL_VIDEODRIVER="dummy")
    return subprocess.run([sys.executable, str(TOOL), *args], env=env, capture_output=True, text=True)


class TestImport1x(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.mkdtemp()
        chart = chart_for(BALTIC)
        traffics = {BALTIC.key: PortTraffic(chart, Random(3))}
        voyage = Voyage(chart, Random(7), ventures=[ship.venture for ship in traffics[BALTIC.key].ships])
        visby = next(port for port in chart.ports if port.name == "Visby")
        voyage.position, voyage.docked = Vector2(visby.position), visby
        voyage.hold.coins = 4321
        self.source = save.save(voyage, BALTIC, traffics, where=Path(self.folder) / "voyage.json")
        self.before = self.source.read_text(encoding="utf-8")

    def four(self, number):
        return Path(self.folder) / "4x test" / f"slot {number}.json"

    def test_the_voyage_comes_over_into_the_first_empty_slot_and_loads_at_4x(self):
        result = run(self.folder)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertTrue(self.four(1).exists())
        self.assertEqual(self.source.read_text(encoding="utf-8"), self.before)  # the 1x save untouched
        data = json.loads(self.four(1).read_text(encoding="utf-8"))
        self.assertEqual(data["voyage"]["sea"], "baltic")
        self.assertEqual(data["voyage"]["docked"], ["baltic", "Visby"])
        self.assertIn("4,321 coins", data["summary"])
        check = ("import sys, save; s = save.load(sys.argv[1]); v = s.voyage;"
                 "print(v.chart.size, v.docked.name, v.chart.is_navigable(v.position), v.nearby_port().name)")
        env = dict(os.environ, AGAINST_THE_CURRENT_TEST_4X="1", SDL_VIDEODRIVER="dummy")
        loaded = subprocess.run([sys.executable, "-c", check, str(self.four(1))], env=env, cwd=ROOT,
                                capture_output=True, text=True)
        self.assertEqual(loaded.returncode, 0, loaded.stderr)
        self.assertIn("(680, 320) Visby True Visby", loaded.stdout)  # the traced 4x Baltic

    def test_a_slot_with_a_voyage_is_never_written_over(self):
        self.four(1).parent.mkdir(parents=True)
        self.four(1).write_text("{}", encoding="utf-8")
        refused = run(self.folder, "--slot", "1")
        self.assertNotEqual(refused.returncode, 0)
        self.assertEqual(self.four(1).read_text(encoding="utf-8"), "{}")
        self.assertEqual(run(self.folder).returncode, 0)  # the next empty slot instead
        self.assertTrue(self.four(2).exists())
