"""The frame-time benchmark: python main.py --benchmark

The game plays a scripted voyage in its own window for about half a minute: a cog under way in the
Narrow Seas, turning steadily so new ship images are drawn, with the close view on for a stretch and the
whole chart for a moment. Then it prints how the frames went and writes the same report, with the
machine's details, to a file beside the game, to compare machines or versions, and every frame's
times to a CSV file of the same name, for graphs.

    python main.py --benchmark              # in a window, as a player sees it
    python main.py --benchmark --headless   # no window, for comparing code changes on one machine
    python main.py --benchmark --frames 3000
    python main.py --benchmark --window 1920x1080   # a window of this size, whatever the desktop

Each frame is timed four ways:
  work      from the frame's start until the canvas is on screen: everything the game does, and with
            vsync (in a window) the wait for the screen too; headless, it is all work
  draw      the part of that before presenting the canvas
  present   handing the canvas to the display; with vsync this includes waiting for the screen
  interval  from one frame's start to the next: what the eye sees. At 60 Hz a steady game holds 16.7 ms;
            a frame over one and a half times the screen's interval is a visible hitch.
"""
import collections
import os
import platform
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

import pygame
from pygame import Vector2

from __version__ import __version__

# The parts of each frame the report breaks the time into: module, class (or None), function.
PARTS = (("main", None, "present"), ("main", None, "draw_chart"), ("ui", "Desk", "draw"),
         ("close", "CloseView", "draw"), ("close", "CloseView", "paint_some"), ("ships", None, "render"),
         ("sailing", "Voyage", "update"), ("sailing", "PortTraffic", "update"), ("audio", "Soundboard", "update"))


class Autopilot:
    """Sails the scripted voyage, keying the game frame by frame, and times every frame."""

    def __init__(self, frames, headless=False, window=None):
        self.sea = None  # a sea (seas.Sea) to sail from its launch point, or None for the usual start
        self.frames, self.headless, self.window = frames, headless, window
        self.summary = "The benchmark did not run."
        self.count = 0
        self.started = None
        self.records = []  # (work, draw, present, interval, parts, view) for each frame after the first
        self.parts = collections.defaultdict(float)
        self.present_start = self.present_end = None
        key = lambda code: pygame.event.Event(pygame.KEYDOWN, key=code, mod=0, unicode="", scancode=0)
        self.steps = {int(frames * 0.35): [key(pygame.K_z)], int(frames * 0.7): [key(pygame.K_z)],
                      int(frames * 0.76): [key(pygame.K_m)], int(frames * 0.82): [key(pygame.K_m)]}

    def view(self, frame):
        """What the script shows on this frame: the chart, the close view, or the whole chart."""
        share = frame / self.frames
        return "close" if 0.35 <= share < 0.7 else "whole chart" if 0.76 <= share < 0.82 else "chart"

    def frame_table(self):
        """Every timed frame as CSV, for graphs: times in milliseconds."""
        rows = ["frame,view,work_ms,draw_ms,present_ms,interval_ms"]
        for index, (work, draw, present, interval, _, view) in enumerate(self.records, 1):
            rows.append(f"{index},{view},{work * 1000:.3f},{draw * 1000:.3f},{present * 1000:.3f},"
                        f"{interval * 1000:.3f}")
        return "\n".join(rows) + "\n"

    def begin(self, voyage):
        import seas
        from vessels import COG
        if self.sea is not None:  # --sea: from that sea's launch point, in open water
            voyage.position = Vector2(voyage.chart.spawn)
        elif seas.TEST_4X:  # --test-4x: the 4x Red Sea, in open water off Jeddah
            voyage.position = seas.RED_SEA.tile(38.6, 21.4, voyage.chart.size)
        else:
            voyage.position = seas.NARROW_SEAS.tile(-1.0, 50.3, voyage.chart.size)
        voyage.vessel, voyage.crew, voyage.anchored, voyage.heading = COG, 10, False, 200

    def frame(self, voyage, events):
        """Called at the start of each frame with its events; returns them with the script's keys added."""
        now = time.perf_counter()
        if self.started is not None and self.present_end is not None:
            self.records.append((self.present_end - self.started, self.present_start - self.started,
                                 self.present_end - self.present_start, now - self.started, dict(self.parts),
                                 self.view(self.count)))
        self.parts.clear()
        self.started, self.present_start, self.present_end = now, None, None
        self.count += 1
        # Ignore the player's keys and clicks: only the script steers. Closing the window still stops it.
        events = [event for event in events if event.type == pygame.QUIT]
        if 200 < self.count < self.frames * 0.8:
            voyage.heading = (voyage.heading + 0.6) % 360
        if self.count >= self.frames:
            return [pygame.event.Event(pygame.QUIT)]
        return events + self.steps.get(self.count, [])

    def instrument(self):
        """Wrap each part of the frame in a timer. Returns a function that puts the parts back."""
        import importlib
        originals = []
        for module_name, class_name, name in PARTS:
            owner = importlib.import_module(module_name)
            if class_name:
                owner = getattr(owner, class_name)
            real = getattr(owner, name)
            originals.append((owner, name, real))
            label = f"{class_name or module_name}.{name}"

            def timed(*args, real=real, label=label, **kwargs):
                start = time.perf_counter()
                if label == "main.present":
                    self.present_start = start
                try:
                    return real(*args, **kwargs)
                finally:
                    end = time.perf_counter()
                    self.parts[label] += end - start
                    if label == "main.present":
                        self.present_end = end
            setattr(owner, name, timed)

        def restore():
            for owner, name, real in originals:
                setattr(owner, name, real)
        return restore

    # --- the report
    def finish(self, refresh):
        """The voyage is over: write the report while the display is still open to describe."""
        self.summary = self.report(self.headless, refresh)

    def report(self, headless, refresh):
        records = self.records[30:]  # the first frames settle in
        if not records:
            return "No frames were timed: the benchmark was stopped early."
        lines = [f"Against the Current {__version__} frame benchmark, {datetime.now():%Y-%m-%d %H:%M}", ""]
        lines += [f"{name:10} {value}" for name, value in machine(headless, refresh)]
        lines.append("")
        budget = 1000 / refresh
        lines.append(f"{len(records)} frames; target {refresh} Hz, {budget:.1f} ms a frame")
        lines.append(f"{'':10} {'median':>8} {'p90':>8} {'p99':>8} {'max':>8}   (ms)")
        for index, name in enumerate(("work", "draw", "present", "interval")):
            values = sorted(record[index] * 1000 for record in records)
            at = lambda share: values[min(len(values) - 1, int(len(values) * share))]
            lines.append(f"{name:10} {at(0.5):8.1f} {at(0.9):8.1f} {at(0.99):8.1f} {values[-1]:8.1f}")
        share = lambda count: f"{count} frames ({count / len(records):.1%})"
        hitches = sum(record[3] * 1000 > budget * 1.5 for record in records)
        lines.append(f"visible hitches (interval over {budget * 1.5:.1f} ms): {share(hitches)}")
        lines.append(f"draw over budget: {share(sum(record[1] * 1000 > budget for record in records))}")
        if headless:  # no vsync to wait on, so work is all work
            lines.append(f"work over budget: {share(sum(record[0] * 1000 > budget for record in records))}")
        lines.append("")
        totals = collections.defaultdict(float)
        for record in records:
            for label, seconds in record[4].items():
                totals[label] += seconds
        lines.append("mean ms a frame, by part:")
        for label, seconds in sorted(totals.items(), key=lambda item: -item[1]):
            lines.append(f"  {label:24} {seconds / len(records) * 1000:6.2f}")
        lines.append("")
        lines.append("slowest frames (work, then the parts over half a millisecond):")
        for record in sorted(records, key=lambda record: -record[0])[:8]:
            parts = ", ".join(f"{label} {seconds * 1000:.1f}" for label, seconds in
                              sorted(record[4].items(), key=lambda item: -item[1]) if seconds > 0.0005)
            lines.append(f"  {record[0] * 1000:6.1f} ms: {parts}")
        return "\n".join(lines)


def cpu_name():
    try:
        if sys.platform.startswith("linux"):
            for line in Path("/proc/cpuinfo").read_text().splitlines():
                if line.startswith("model name"):
                    return line.split(":", 1)[1].strip()
        if sys.platform == "darwin":
            return subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True,
                                  text=True, timeout=5).stdout.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return platform.processor() or platform.machine()


def machine(headless, refresh):
    """What the report says about the machine: enough to compare, nothing personal."""
    from main import display_window
    window = display_window()
    desktop = pygame.display.get_desktop_sizes()[0] if pygame.display.get_init() else ("?", "?")
    return (("system", f"{platform.system()} {platform.release()}"),
            ("cpu", f"{cpu_name()}, {os.cpu_count()} threads"),
            ("python", platform.python_version()),
            ("pygame", f"pygame-ce {pygame.version.ver}, SDL {'.'.join(map(str, pygame.get_sdl_version()))}"),
            ("video", f"{pygame.display.get_driver()}{' (headless)' if headless else ''}"),
            ("display", f"desktop {desktop[0]}x{desktop[1]}, window {window.size[0]}x{window.size[1]}, "
                        f"refresh {refresh} Hz"))


def run(frames=1700, headless=False, window=None, folder=None, sea=None):
    """Run the benchmark, print the report and save it (beside the game, or in folder). Returns the
    report's path."""
    if headless:
        os.environ["SDL_VIDEODRIVER"] = "dummy"
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")
    import main as game
    from seas import NARROW_SEAS, RED_SEA, TEST_4X
    import seas
    autopilot = Autopilot(frames, headless, window)
    chosen = next((each for each in seas.SEAS if each.key == sea), None) if sea else None
    if sea and chosen is None:
        raise SystemExit(f"No sea {sea!r}: {', '.join(each.key for each in seas.SEAS)}")
    autopilot.sea = chosen
    restore = autopilot.instrument()
    try:
        game.main(chosen or (RED_SEA if TEST_4X else NARROW_SEAS), autopilot=autopilot)
    finally:
        restore()
    text = autopilot.summary
    print(text)
    beside = Path(sys.executable if getattr(sys, "frozen", False) else __file__).parent
    path = Path(folder or beside) / f"benchmark-{__version__}{'-4x' if TEST_4X else ''}{'-' + sea if sea else ''}-{datetime.now():%Y%m%d-%H%M%S}.txt"
    path.write_text(text + "\n", encoding="utf-8")
    path.with_suffix(".csv").write_text(autopilot.frame_table(), encoding="utf-8")
    print(f"\nSaved to {path}, and every frame's times to {path.with_suffix('.csv').name}")
    return path
