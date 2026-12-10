"""Draw a section of the European chart. Every section sits on one grid with the Narrow Seas, so
their tiles line up and a ship sailing off one section's edge comes out on the next.

The grid: tile columns are 0.11 degrees of longitude and rows 0.10 of latitude, counted from
6.5 W, 55.6 N (the Narrow Seas' corner). A section is a window on it: its own corner, a size,
hand-traced coastlines good to about a tenth of a degree, shoal flats, channels kept open so the
river ports can be reached at tile scale, port markers, and region rules for the ground. Where two
sections overlap (the Baltic's south-west corner covers the German Bight and Jutland, as the
Narrow Seas does), both trace the same coast. Run it from the repository root:

    python tools/europe.py baltic maps/baltic.txt
    python tools/europe.py biscay maps/biscay.txt
    python tools/europe.py iberia maps/iberia.txt
    python tools/europe.py north_sea maps/north_sea.txt
    python tools/europe.py ireland maps/ireland.txt
    python tools/europe.py gulf maps/gulf.txt
    python tools/europe.py western_med maps/western_med.txt
"""
import importlib
import sys
from dataclasses import dataclass
from math import floor
from pathlib import Path
from random import Random
from typing import Callable

ORIGIN_LON, ORIGIN_LAT = -6.5, 55.6
LON_STEP, LAT_STEP = 0.11, 0.10
RAFT_RADIUS = 0.58  # sailing.RAFT_RADIUS: a ship needs water two tiles wide to pass
SAMPLE = 4  # raft positions tried per tile, each way
POCKET = 4 * SAMPLE * SAMPLE  # water regions smaller than four tiles are coves, left alone
DETOUR = 4  # tiles: water either side of a gap that only meets further off than this is a narrow too


@dataclass
class Section:
    """One window on the grid. column and row are its north-west corner, in grid tiles."""
    column: int
    row: int
    cols: int
    rows: int
    landmasses: list  # (name, polygon of (lon, lat)), tested in order
    flats: list  # polygons of shoal water
    channels: list  # (polyline of (lon, lat), half-width in tiles)
    ports: tuple  # (marker, lon, lat): "1".."9" and "0" for ports, "@" for the launch point
    land_kind: Callable  # (lon, lat, mass name, coastal, random) -> terrain character
    seed: int = 17

    @property
    def west(self):
        return ORIGIN_LON + self.column * LON_STEP

    @property
    def north(self):
        return ORIGIN_LAT - self.row * LAT_STEP

    def tile_of(self, lon, lat):
        return (lon - self.west) / LON_STEP, (self.north - lat) / LAT_STEP

    def centre(self, x, y):
        return self.west + (x + 0.5) * LON_STEP, self.north - (y + 0.5) * LAT_STEP


def inside(point, polygon):
    x, y = point
    hit = False
    for (x0, y0), (x1, y1) in zip(polygon, polygon[1:] + polygon[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def near_line(section, point, line, width):
    """Whether a tile-space point lies within width tiles of a polyline given in degrees."""
    x, y = point
    pts = [section.tile_of(*p) for p in line]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1 - x0, y1 - y0
        t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy)))
        if (x - x0 - t * dx) ** 2 + (y - y0 - t * dy) ** 2 < width ** 2:
            return True
    return False


def smooth_noise(seed, cell, cols, rows):
    """Value noise on a grid of cell tiles, bilinearly blended: returns a function of tile x and y in -1..1."""
    grid = Random(seed)
    values = [[grid.uniform(-1, 1) for _ in range(cols // cell + 3)] for _ in range(rows // cell + 3)]

    def at(x, y):
        gx, gy = x / cell, y / cell
        ix, iy = int(gx), int(gy)
        fx, fy = gx - ix, gy - iy
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        top = values[iy][ix] * (1 - fx) + values[iy][ix + 1] * fx
        bottom = values[iy + 1][ix] * (1 - fx) + values[iy + 1][ix + 1] * fx
        return top * (1 - fy) + bottom * fy
    return at


def box(lon, lat):
    """A test for whether (lon, lat) lies in a west, east, south, north box: box(lon, lat)(w, e, s, n)."""
    return lambda w, e, s, n: w <= lon <= e and s <= lat <= n


def raft_regions(land):
    """Where the raft fits, sampled SAMPLE times a tile each way, split into connected regions.
    Returns each sample's region (or -1) and each region's size."""
    rows_, cols = len(land), len(land[0])
    step = 1 / SAMPLE

    def fits(px, py):
        for y in range(floor(py - RAFT_RADIUS), floor(py + RAFT_RADIUS) + 1):
            for x in range(floor(px - RAFT_RADIUS), floor(px + RAFT_RADIUS) + 1):
                if not (0 <= x < cols and 0 <= y < rows_) or land[y][x]:
                    cx, cy = min(max(px, x), x + 1), min(max(py, y), y + 1)
                    if (px - cx) ** 2 + (py - cy) ** 2 < RAFT_RADIUS ** 2:
                        return False
        return True

    width, height = cols * SAMPLE, rows_ * SAMPLE
    room = [[fits((i + 0.5) * step, (j + 0.5) * step) for i in range(width)] for j in range(height)]
    region, sizes = [[-1] * width for _ in range(height)], []
    for j in range(height):
        for i in range(width):
            if room[j][i] and region[j][i] < 0:
                label, stack, size = len(sizes), [(i, j)], 0
                region[j][i] = label
                while stack:
                    a, b = stack.pop()
                    size += 1
                    for a2, b2 in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                        if 0 <= a2 < width and 0 <= b2 < height and room[b2][a2] and region[b2][a2] < 0:
                            region[b2][a2] = label
                            stack.append((a2, b2))
                sizes.append(size)
    return region, sizes


def joined_nearby(region, x, y, samples):
    """Whether the raft can get between all the samples without going more than DETOUR tiles from (x, y)."""
    height, width = len(region), len(region[0])
    left, top = max(0, (x - DETOUR) * SAMPLE), max(0, (y - DETOUR) * SAMPLE)
    right, bottom = min(width, (x + DETOUR + 1) * SAMPLE), min(height, (y + DETOUR + 1) * SAMPLE)
    start = next(iter(samples))
    seen, stack = {start}, [start]
    while stack:
        a, b = stack.pop()
        for a2, b2 in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
            if left <= a2 < right and top <= b2 < bottom and region[b2][a2] >= 0 and (a2, b2) not in seen:
                seen.add((a2, b2))
                stack.append((a2, b2))
    return samples <= seen


def narrows(land):
    """Water tiles where two stretches of open water the raft can reach come within a tile of each other
    but the raft cannot pass between them: the gaps between islets that look open on the painted chart.
    That holds too where the two stretches do meet, but only the long way round."""
    rows_, cols = len(land), len(land[0])
    region, sizes = raft_regions(land)
    reaches = [[set() for _ in range(cols)] for _ in range(rows_)]
    room = [[set() for _ in range(cols)] for _ in range(rows_)]
    for j, line in enumerate(region):
        for i, label in enumerate(line):
            if label >= 0 and sizes[label] >= POCKET:
                reaches[j // SAMPLE][i // SAMPLE].add(label)
                room[j // SAMPLE][i // SAMPLE].add((i, j))
    found = []
    for y in range(rows_):
        for x in range(cols):
            if land[y][x]:
                continue
            near, samples, coast = set(), set(), False
            for dy in (-1, 0, 1):
                for dx in (-1, 0, 1):
                    if not (0 <= x + dx < cols and 0 <= y + dy < rows_) or land[y + dy][x + dx]:
                        coast = True
                    else:
                        near |= reaches[y + dy][x + dx]
                        samples |= room[y + dy][x + dx]
            if len(near) > 1 or (coast and samples and not joined_nearby(region, x, y, samples)):
                found.append((x, y))
    return found


def open_narrows(mass):
    """Wear away land until every narrow is passable, a tile at a time, always the tile beside a narrow
    with the least land round it: an islet or the tip of a headland, never the body of a coast.
    Returns the worn tiles."""
    rows_, cols = len(mass), len(mass[0])
    land = [[name is not None for name in line] for line in mass]
    worn = set()
    while True:
        found = narrows(land)
        if not found:
            return worn

        def crowd(x, y):
            return sum(land[y + dy][x + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                       if 0 <= x + dx < cols and 0 <= y + dy < rows_)
        candidates = {(x + dx, y + dy) for x, y in found for dy in (-1, 0, 1) for dx in (-1, 0, 1)
                      if 0 <= x + dx < cols and 0 <= y + dy < rows_ and land[y + dy][x + dx]}
        x, y = min(candidates, key=lambda tile: (crowd(*tile), tile[1], tile[0]))
        land[y][x] = False
        worn.add((x, y))


def draw(section):
    """The section's rows of tile characters."""
    cols, rows_ = section.cols, section.rows
    random = Random(section.seed)
    # Region edges wander: each tile looks up its ground at a point nudged by two layers of smooth noise.
    wobble_x = [smooth_noise(section.seed + 3, 6, cols, rows_), smooth_noise(section.seed + 5, 2, cols, rows_)]
    wobble_y = [smooth_noise(section.seed + 4, 6, cols, rows_), smooth_noise(section.seed + 6, 2, cols, rows_)]
    mass = [[None] * cols for _ in range(rows_)]
    for y in range(rows_):
        for x in range(cols):
            if any(near_line(section, (x + 0.5, y + 0.5), line, width) for line, width in section.channels):
                continue
            point = section.centre(x, y)
            mass[y][x] = next((name for name, polygon in section.landmasses if inside(point, polygon)), None)
    worn = open_narrows(mass)
    if worn:
        print(f"Wore away {len(worn)} land tiles to open narrows the raft could not pass: {sorted(worn)}")
    rows = []
    for y in range(rows_):
        row = []
        for x in range(cols):
            lon, lat = section.centre(x, y)
            if mass[y][x] is None:
                row.append("%" if any(inside((lon, lat), flat) for flat in section.flats) else "~")
                continue
            coastal = any(0 <= x + dx < cols and 0 <= y + dy < rows_
                          and (mass[y + dy][x + dx] is None or (x + dx, y + dy) in worn)
                          for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            jx = wobble_x[0](x, y) * 0.32 + wobble_x[1](x, y) * 0.12
            jy = wobble_y[0](x, y) * 0.22 + wobble_y[1](x, y) * 0.08
            # A worn tile still takes its roll, so the ground beyond it comes out as it did before.
            kind = section.land_kind(lon + jx, lat + jy, mass[y][x], coastal, random)
            row.append("~" if (x, y) in worn else kind)
        rows.append(row)
    for marker, lon, lat in section.ports:
        x, y = (int(v) for v in section.tile_of(lon, lat))
        if rows[y][x] not in "~%":
            raise SystemExit(f"Marker {marker} at ({x}, {y}) falls on land ({rows[y][x]!r}).")
        rows[y][x] = marker
    return rows


def main(name, path):
    section = importlib.import_module(name).SECTION
    rows = draw(section)
    Path(path).write_text("\n".join("".join(row) for row in rows) + "\n", encoding="utf-8")
    east, south = section.west + section.cols * LON_STEP, section.north - section.rows * LAT_STEP
    print(f"{name}: {section.cols} x {section.rows} tiles; bounds ({section.west:.2f}, {south:.2f}, "
          f"{east:.2f}, {section.north:.2f})")


if __name__ == "__main__":
    sys.path.insert(0, str(Path(__file__).parent))
    main(sys.argv[1], sys.argv[2])
