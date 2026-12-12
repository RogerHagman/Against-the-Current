"""Check traced 4x charts (data/traces.toml): what tests/test_traced.py asserts, as a report you can read.

    python tools/check_traced.py [sea ...]      (all traced seas when none is named)

For each sea whose traced chart exists it checks: the chart's size and the tile budget, every port marked
once and the launch point, that the game loads it (docks with room for the raft), that every port can be
reached from the launch point, that the launch point is in open water, that currents start on water and the
chart's names sit on the right ground, and how well it agrees with each traced neighbour where they overlap.
Prints one JSON object per sea, and exits 1 when anything fails.
"""
import json
import os
import sys
from collections import deque
from pathlib import Path

os.environ["AGAINST_THE_CURRENT_TEST_4X"] = "1"
os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import numpy as np  # noqa: E402
from pygame import Vector2  # noqa: E402

import seas  # noqa: E402
import sailing  # noqa: E402
import trace_sea  # noqa: E402

LAND = set(sailing.LAND_TILES)
SLACK = 4  # tiles: a current or a name may sit this far from the ground it belongs on


def grid_of(path):
    return np.array([list(row) for row in Path(path).read_text(encoding="utf-8").splitlines() if row])


def near(mask, x, y, slack=SLACK):
    h, w = mask.shape
    x, y = int(x), int(y)
    return mask[max(0, y - slack):min(h, y + slack + 1), max(0, x - slack):min(w, x + slack + 1)].any()


def reachable(chart):
    """Tiles a ship can reach from the launch point, stepping tile to tile."""
    width, height = chart.size
    start = (int(chart.spawn[0]), int(chart.spawn[1]))
    seen, queue = {start}, deque([start])
    while queue:
        x, y = queue.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            nx, ny = x + dx, y + dy
            if (nx, ny) not in seen and 0 <= nx < width and 0 <= ny < height \
                    and chart.is_navigable(Vector2(nx + 0.5, ny + 0.5)):
                seen.add((nx, ny))
                queue.append((nx, ny))
    return seen


def check(key):
    plan = trace_sea.plan_for(key)
    entry = trace_sea.entries()[key]
    budget = entry.get("budget", {})
    sea = next(sea for sea in seas.SEAS if sea.key == key)
    problems, report = [], {"sea": key}
    grid = grid_of(plan.output)
    rows, cols = grid.shape
    report["size"] = [int(cols), int(rows)]
    if (cols, rows) != (plan.cols, plan.rows):
        problems.append(f"size {cols} x {rows}, expected {plan.cols} x {plan.rows}")
    if cols * rows > budget.get("tiles", 10 ** 9):
        problems.append(f"{cols * rows} tiles, over the budget of {budget['tiles']}")
    if Path(sea.chart_file) != plan.output:
        problems.append(f"the game doesn't sail it on the 4x test (chart {sea.chart_file})")
    expected = set(plan.ports) | {"@"}
    counts = {marker: int((grid == marker).sum()) for marker in expected}
    missing = sorted(marker for marker, count in counts.items() if count != 1)
    if missing:
        problems.append(f"markers not marked exactly once: {missing}")
    try:
        chart = sailing.load_chart(sea)
    except ValueError as error:
        problems.append(f"the game won't load it: {error}")
        report["problems"] = problems
        return report
    land = np.isin(grid, list(LAND))
    seen = reachable(chart)
    report["reachable_tiles"] = len(seen)
    cut_off = [port.name for port in chart.ports if (int(port.x), int(port.y)) not in seen]
    if cut_off:
        problems.append(f"ports a ship can't reach from the launch point: {cut_off}")
    sx, sy = chart.spawn
    if near(land, sx, sy, 2):
        problems.append("the launch point has land within two tiles")
    wet = [index for index, (centre, *_rest) in enumerate(sea.currents) if not near(~land, centre.x, centre.y)]
    if wet:
        problems.append(f"currents starting on land: {wet}")
    misplaced = []
    for lon, lat, text, style in sea.labels:
        x, y = sea.tile(lon, lat, chart.size)
        if not (0 <= x < cols and 0 <= y < rows):
            continue
        if style == "sea" and not near(~land, x, y) or style == "land" and not near(land, x, y):
            misplaced.append(text)
    if misplaced:
        problems.append(f"names on the wrong ground: {misplaced}")
    report["seams"] = seams(plan, grid, land)
    for other, agree in report["seams"].items():
        if agree < 0.97:
            problems.append(f"only {agree:.1%} of the overlap with {other} agrees on land and water")
    report["land_share"] = round(float(land.mean()), 3)
    report["problems"] = problems
    return report


def seams(plan, grid, land):
    """Where two traced European seas overlap, the share of overlapping tiles both call land or both water."""
    if trace_sea.entries()[plan.key]["grid"] != "europe":
        return {}
    found = {}
    for key, entry in trace_sea.entries().items():
        if key == plan.key or entry["grid"] != "europe" or not (ROOT / entry["output"]).exists():
            continue
        other = trace_sea.plan_for(key)
        step_lon = (plan.east - plan.west) / plan.cols
        step_lat = (plan.north - plan.south) / plan.rows
        dx = round((other.west - plan.west) / step_lon)
        dy = round((plan.north - other.north) / step_lat)
        x0, y0 = max(0, dx), max(0, dy)
        x1, y1 = min(plan.cols, dx + other.cols), min(plan.rows, dy + other.rows)
        if x1 <= x0 or y1 <= y0:
            continue
        theirs = np.isin(grid_of(other.output), list(LAND))[y0 - dy:y1 - dy, x0 - dx:x1 - dx]
        found[key] = round(float((land[y0:y1, x0:x1] == theirs).mean()), 4)
    return found


def traced_keys():
    return [key for key, entry in trace_sea.entries().items() if (ROOT / entry["output"]).exists()]


if __name__ == "__main__":
    failed = False
    for key in sys.argv[1:] or traced_keys():
        result = check(key)
        failed |= bool(result["problems"])
        print(json.dumps(result))
    sys.exit(1 if failed else 0)
