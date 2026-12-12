"""The 4x charts traced from Natural Earth (tools/trace_sea.py, data/traces.toml).

Every traced chart in the repository is checked by tools/check_traced.py (run in a child process, since the
4x test is chosen when the seas are built): its size and tile budget, its ports and launch point, that the
game loads it and every port can be reached, no strait too narrow for a hull where the way round is long,
the launch in open water, currents on water, names on the
right ground, and agreement with traced neighbours where they overlap. A sea listed but not yet traced is
simply skipped, so the world can be traced a sea at a time.
"""
import json
import os
import subprocess
import sys
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))

import trace_sea  # noqa: E402


def traced():
    return [key for key, entry in trace_sea.entries().items() if (ROOT / entry["output"]).exists()]


def report_dock_hints():
    from random import Random
    from types import SimpleNamespace
    from unittest.mock import patch

    from pygame import Rect, Vector2

    from sailing import Voyage, load_chart
    from seas import SEAS
    from ui import Desk

    desk = SimpleNamespace(footer_y=0, chart_rect=Rect(0, 0, 0, 0), fonts={"small": None})

    def hints(voyage):
        with patch("ui.fit_footer", return_value=()) as fit:
            Desk.draw_footer(desk, None, voyage, port_open=False, fullscreen=False)
        return [action for key, action in fit.call_args.args[1] if key == "E"]

    expected = traced()
    for sea in SEAS:
        if sea.key in expected:
            voyage = Voyage(load_chart(sea), Random(1))
            report = {"sea": sea.key, "launch": hints(voyage)}
            if sea.key == "red_sea":
                port = voyage.chart.ports[0]
                voyage.position = Vector2(port.position)
                report.update(port=port.name, alongside=hints(voyage))
                voyage.toggle_dock()
                report["docked"] = hints(voyage)
            print(json.dumps(report))


class Traced(unittest.TestCase):
    def test_no_dock_hint_at_the_start_of_any_traced_sea(self):
        with tempfile.TemporaryDirectory() as folder:
            env = dict(os.environ, SDL_VIDEODRIVER="dummy", AGAINST_THE_CURRENT_TEST_4X="1",
                       AGAINST_THE_CURRENT_SAVES=folder)
            out = subprocess.run([sys.executable, "-c", "from tests.test_traced import report_dock_hints; report_dock_hints()"],
                                 capture_output=True, text=True, cwd=ROOT, env=env)
        self.assertEqual(out.returncode, 0, out.stderr)
        reports = [json.loads(line) for line in out.stdout.splitlines() if line.startswith("{")]
        self.assertTrue(reports)
        self.assertCountEqual([report["sea"] for report in reports], traced())
        for report in reports:
            with self.subTest(sea=report["sea"]):
                self.assertEqual(report["launch"], [])
                if report["sea"] == "red_sea":
                    self.assertEqual(report["alongside"], [f"Dock at {report['port']}"])
                    self.assertEqual(report["docked"], ["Cast off"])

    def test_every_traced_chart_passes_its_checks(self):
        out = subprocess.run([sys.executable, str(ROOT / "tools" / "check_traced.py")], capture_output=True,
                             text=True, cwd=ROOT, env=dict(os.environ, SDL_VIDEODRIVER="dummy"))
        reports = [json.loads(line) for line in out.stdout.splitlines() if line.startswith("{")]
        self.assertEqual(sorted(report["sea"] for report in reports), sorted(traced()), out.stderr[-2000:])
        for report in reports:
            with self.subTest(sea=report["sea"]):
                self.assertEqual(report["problems"], [])

    def test_the_red_sea_is_traced(self):
        self.assertIn("red_sea", traced())


class Plans(unittest.TestCase):
    def test_every_entry_has_a_plan_on_its_grid(self):
        import europe
        for key, entry in trace_sea.entries().items():
            with self.subTest(sea=key):
                plan = trace_sea.plan_for(key)
                self.assertTrue(plan.ground.exists(), plan.ground)
                self.assertIn("budget", entry)
                self.assertLessEqual(plan.cols * plan.rows, entry["budget"]["tiles"])
                self.assertTrue(plan.ports)
                if entry["grid"] == "europe":
                    # On the shared grid, split four ways: corners land on whole 1x tiles from the origin.
                    columns = (plan.west - europe.ORIGIN_LON) / europe.LON_STEP
                    rows = (europe.ORIGIN_LAT - plan.north) / europe.LAT_STEP
                    self.assertAlmostEqual(columns, round(columns), places=6)
                    self.assertAlmostEqual(rows, round(rows), places=6)

    def test_european_plans_match_their_seas_bounds(self):
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        from seas import SEAS
        bounds = {sea.key: sea.bounds for sea in SEAS}
        for key, entry in trace_sea.entries().items():
            if entry["grid"] != "europe":
                continue
            with self.subTest(sea=key):
                plan = trace_sea.plan_for(key)
                for mine, theirs in zip((plan.west, plan.south, plan.east, plan.north), bounds[key]):
                    self.assertAlmostEqual(mine, theirs, places=2)


class NoSeeds(unittest.TestCase):
    def test_the_tracer_draws_nothing_by_chance(self):
        source = (ROOT / "tools" / "trace_sea.py").read_text(encoding="utf-8")
        self.assertNotIn("import random", source)
        self.assertNotIn("from random", source)
        self.assertNotIn("np.random", source)

    @unittest.skipUnless(trace_sea.data_folder().joinpath("ne_10m_land").is_dir(),
                         "Natural Earth data not here (tools/fetch_natural_earth.py)")
    def test_tracing_again_draws_the_same_chart(self):
        for key in traced():
            with self.subTest(sea=key):
                plan = trace_sea.plan_for(key)
                with tempfile.TemporaryDirectory() as folder:
                    again = replace(plan, output=Path(folder) / "again.txt")
                    trace_sea.trace(again, trace_sea.data_folder(), say=lambda *_: None)
                    self.assertEqual(again.output.read_text(), plan.output.read_text())


if __name__ == "__main__":
    unittest.main()
