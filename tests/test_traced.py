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
from unittest.mock import patch

import numpy as np
from pygame import Vector2
from scipy import ndimage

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

    desk = SimpleNamespace(footer_y=0, room_buttons={}, chart_rect=Rect(0, 0, 0, 0), fonts={"small": None})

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

    def test_baltic_leftovers_on_the_4x_chart(self):
        from sailing import Chart

        plan = trace_sea.plan_for("baltic")
        rows = tuple(plan.output.read_text().splitlines())
        chart = Chart(rows, (), (0, 0))
        grid = np.array([list(row) for row in rows])
        tile = plan.tile_of

        def connected(mask, northwest, southeast, start, end):
            # Restrict the search to this part of the coast (no sailing round Jutland).
            top, left = tile(*northwest)
            bottom, right = tile(*southeast)
            labels, _ = ndimage.label(mask[top:bottom + 1, left:right + 1])
            r, c = tile(*start)
            label = labels[r - top, c - left]
            r, c = tile(*end)
            return label != 0 and labels[r - top, c - left] == label

        inner = (8.4, 56.65)
        north_sea = (8.13, 56.73)
        water = ~chart.land()
        self.assertEqual(grid[tile(8.28125, 56.7375)], ".")
        self.assertTrue(water[tile(*north_sea)])
        self.assertFalse(connected(water, (8.05, 57.1), (8.65, 56.5), inner, north_sea))

        def ship_route(northwest, southeast, start, end):
            top, left = tile(*northwest)
            bottom, right = tile(*southeast)
            fits = np.zeros_like(water)
            for r in range(top, bottom + 1):
                for c in range(left, right + 1):
                    fits[r, c] = chart.is_navigable(Vector2(c + 0.5, r + 0.5))
            return connected(fits, northwest, southeast, start, end)

        self.assertTrue(ship_route((8.2, 57.12), (10.46, 56.53), inner, (10.44, 56.99)))
        self.assertEqual(grid[tile(8.60, 54.50)], "f")
        self.assertFalse(connected(chart.land(), (8.3, 54.75), (9.1, 54.35),
                                   (8.60, 54.50), (8.86, 54.51)))  # Strand lies offshore
        self.assertTrue(connected(grid == ".", (18.34, 54.84), (18.86, 54.57),
                                  (18.37, 54.79), (18.81, 54.61)))  # sand from the mainland to Hel
        self.assertTrue(ship_route((18.42, 54.78), (18.92, 54.54), (18.60, 54.65), (18.84, 54.72)))

    def test_the_red_sea_is_traced(self):
        self.assertIn("red_sea", traced())


class Plans(unittest.TestCase):
    def test_fills_make_land(self):
        with tempfile.TemporaryDirectory() as folder:
            ground = Path(folder) / "ground.txt"
            ground.write_text("F\n")
            plan = trace_sea.Plan("test", 0, 0, 20, 20, 20, 20, ground, Path(folder) / "trace.txt",
                                  ports={}, start=(2, 2), channels=[[(10, 4), (10, 16)]], reefs=False,
                                  fills=(("f", [(5, 5), (15, 5), (15, 15), (5, 15)]),))
            with patch.object(trace_sea, "land_mask", return_value=np.zeros((20, 20), dtype=bool)):
                grid = trace_sea.trace(plan, None, say=lambda *_: None)
            self.assertEqual(grid[plan.tile_of(7, 10)], "f")
            self.assertEqual(grid[plan.tile_of(10, 10)], "~")
            self.assertEqual(grid[plan.tile_of(17, 10)], "~")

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
