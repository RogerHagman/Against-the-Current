"""Benchmark a traced 4x sea against its budget in data/traces.toml.

    python tools/bench_sea.py <sea> [--frames 900]

Paints the whole chart from nothing into a fresh cache (time and peak memory), then sails the game's
benchmark on it from the launch point (main.py --test-4x --benchmark --headless --sea <sea>) and reads the
frame times. Prints one JSON object and exits 1 when anything is over budget. Times depend on the machine:
compare runs on the same one.
"""
import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def paint(key, cache):
    """In a child process, so its memory is its own: paint every block, report seconds and peak MB."""
    script = f"""
import os, resource, sys, time
sys.path.insert(0, {str(ROOT)!r})
import pygame
pygame.init(); pygame.display.set_mode((8, 8))
import seas, sailing
from chart_blocks import Blocks
sea = next(sea for sea in seas.SEAS if sea.key == {key!r})
start = time.perf_counter()
blocks = Blocks(sailing.chart_for(sea))
blocks.paint_all()
print(round(time.perf_counter() - start, 1), resource.getrusage(resource.RUSAGE_SELF).ru_maxrss // 1024,
      blocks.count[0] * blocks.count[1])
"""
    env = dict(os.environ, AGAINST_THE_CURRENT_TEST_4X="1", AGAINST_THE_CURRENT_CACHE=cache,
               SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    out = subprocess.run([sys.executable, "-c", script], capture_output=True, text=True, env=env, cwd=ROOT)
    if out.returncode:
        raise SystemExit(out.stderr[-2000:])
    seconds, peak, blocks = out.stdout.split()[-3:]
    return float(seconds), int(peak), int(blocks)


def frames(key, cache, count):
    saves = tempfile.mkdtemp(prefix="atc-bench-saves-")
    env = dict(os.environ, AGAINST_THE_CURRENT_CACHE=cache, AGAINST_THE_CURRENT_SAVES=saves,
               SDL_VIDEODRIVER="dummy", SDL_AUDIODRIVER="dummy")
    report = tempfile.mkdtemp(prefix="atc-bench-report-")
    out = subprocess.run([sys.executable, "-c", f"""
import sys; sys.argv = ['main.py', '--test-4x']; sys.path.insert(0, {str(ROOT)!r})
import os; os.environ['AGAINST_THE_CURRENT_TEST_4X'] = '1'
import benchmark
benchmark.run({count}, True, None, folder={report!r}, sea={key!r})
"""], capture_output=True, text=True, env=env, cwd=ROOT)
    if out.returncode:
        raise SystemExit(out.stderr[-2000:])
    text = out.stdout
    interval = re.search(r"^interval\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)\s+([\d.]+)", text, re.M)
    hitches = re.search(r"visible hitches .*?\(([\d.]+)%\)", text)
    parts = re.findall(r"^\s+(\S+\.\S+)\s+([\d.]+)$", text, re.M)
    return {"median_ms": float(interval[1]), "p90_ms": float(interval[2]), "p99_ms": float(interval[3]),
            "max_ms": float(interval[4]), "hitch_pct": float(hitches[1]) if hitches else 0.0,
            "top_parts": {name: float(ms) for name, ms in parts[:5]}}


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("sea")
    parser.add_argument("--frames", type=int, default=900)
    options = parser.parse_args()
    sys.path.insert(0, str(ROOT / "tools"))
    import trace_sea
    budget = trace_sea.entries()[options.sea].get("budget", {})
    cache = tempfile.mkdtemp(prefix="atc-bench-cache-")
    start = time.perf_counter()
    seconds, peak, blocks = paint(options.sea, cache)
    result = {"sea": options.sea, "paint_seconds": seconds, "peak_mb": peak, "blocks": blocks}
    result.update(frames(options.sea, cache, options.frames))
    over = []
    if seconds > budget.get("paint_seconds", float("inf")):
        over.append(f"paint {seconds} s > {budget['paint_seconds']} s")
    if peak > budget.get("peak_mb", float("inf")):
        over.append(f"peak {peak} MB > {budget['peak_mb']} MB")
    if result["p99_ms"] > budget.get("frame_p99_ms", float("inf")):
        over.append(f"frame P99 {result['p99_ms']} ms > {budget['frame_p99_ms']} ms")
    result["over_budget"] = over
    result["took_seconds"] = round(time.perf_counter() - start)
    print(json.dumps(result))
    sys.exit(1 if over else 0)


if __name__ == "__main__":
    main()
