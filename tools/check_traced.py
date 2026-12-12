"""Check traced 4x charts (data/traces.toml): what tests/test_traced.py asserts, as a report you can read.

    python tools/check_traced.py [sea ...]      (all traced seas when none is named)

For each sea whose traced chart exists it checks: the chart's size and the tile budget, every port marked
once and the launch point, that the game loads it (docks with room for the raft), that every port can be
reached from the launch point, that the launch point is in open water, that currents start on water and the
chart's names sit on the right ground, that no strait is too narrow for a ship where going round costs a
long detour (a chokepoint), and how well it agrees with each traced neighbour where they overlap.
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
DETOUR = 3.0  # a narrow strait is a chokepoint when sailing round it is this many times longer than through
DETOUR_MIN = 25  # tiles: and at least this much further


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


def ship_distances(seen, start):
    """Steps from start to every tile in seen, moving tile to tile as reachable() does."""
    dist, queue = {start: 0}, deque([start])
    while queue:
        x, y = queue.popleft()
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            step = (x + dx, y + dy)
            if step in seen and step not in dist:
                dist[step] = dist[(x, y)] + 1
                queue.append(step)
    return dist


def chokepoints(grid, seen, lonlat):
    """Straits with water on the chart that a ship's hull won't fit through, where the way round is long.

    A strait is a run of water tiles no ship can stand in that opens at two or more places onto water a ship
    reaches. It counts when the shortest sail between two of its mouths is DETOUR times the straight line
    and DETOUR_MIN tiles more. Returns, for each, its middle and the two mouths as [lon, lat], the tiles
    straight and the tiles sailed: a channel from mouth to mouth opens it."""
    from scipy import ndimage
    water = np.isin(grid, ["~", "%", "@"]) | np.char.isdigit(grid)
    ship = np.zeros(grid.shape, dtype=bool)
    for x, y in seen:
        ship[y, x] = True
    narrow, count = ndimage.label(water & ~ship)
    found = []
    for index in range(1, count + 1):
        strait = narrow == index
        if strait.sum() > 400:
            continue  # a lagoon or bay closed off whole, not a strait: the reach check covers ports in it
        rim = ndimage.binary_dilation(strait) & ship
        mouths, many = ndimage.label(rim, structure=np.ones((3, 3)))
        if many < 2:
            continue
        ends = [tuple(int(v) for v in np.argwhere(mouths == m)[0][::-1]) for m in range(1, many + 1)]
        dist = ship_distances(seen, ends[0])
        for end in ends[1:]:
            straight = abs(end[0] - ends[0][0]) + abs(end[1] - ends[0][1])
            sailed = dist.get(end)
            if sailed is None or (sailed > DETOUR * straight and sailed - straight > DETOUR_MIN):
                row, col = np.argwhere(strait).mean(axis=0)
                spot = lambda r, c: [round(float(v), 3) for v in lonlat(r, c)]
                found.append({"at": spot(row, col), "mouths": [spot(ends[0][1], ends[0][0]), spot(end[1], end[0])],
                              "straight": straight, "sailed": sailed})
                break
    return found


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
    report["chokepoints"] = chokepoints(grid, seen, plan.lonlat)
    if report["chokepoints"]:
        problems.append(f"{len(report['chokepoints'])} straits too narrow for a ship's hull, with a long way round "
                        "(see chokepoints): carve a channel from mouth to mouth for each a ship used c. 1350")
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
