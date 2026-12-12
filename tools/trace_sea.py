"""Trace a sea's 4x chart from Natural Earth's 1:10m coastlines (public domain, naturalearthdata.com).

    python tools/trace_sea.py <sea> [--data <natural-earth-folder>]
    python tools/trace_sea.py --list

Each sea is an entry in data/traces.toml. The data folder holds ne_10m_land/, ne_10m_minor_islands/ and
ne_10m_reefs/ as unpacked from Natural Earth (default: $NATURAL_EARTH, else ~/.cache/natural-earth); run
tools/fetch_natural_earth.py once to fetch them.

Two kinds of grid:
  - "europe": the European seas' shared grid (tools/europe.py), each tile split four ways each way, so the
    traced seas meet exactly at their seams as the hand-drawn ones do. The window, ports, launch point and
    river channels come from the sea's own section in tools/<sea>.py.
  - "own": a sea on its own grid (the Red Sea), with bounds, size, ports and start given in the entry.

What is drawn:
  - Land from Natural Earth's land and minor islands, on water where under half a tile is land.
  - The ground of each land tile (fields, heath, desert, hills...) is carried over from the sea's hand-drawn
    chart at the same longitude and latitude, looked up through a small wander fixed to the world so its
    coarse blocks come out as ragged patches (the nearest old land where the old chart had sea).
  - Terrain-tagged land polygons where a section corrects the traced coast.
  - River channels from the section, carved land to water, so river ports can still be reached.
  - Reefs, where the entry asks: Natural Earth's reef lines and a fringe of coral patches off the shore.
  - Each port on the nearest water off its real shore with room all round for the raft; the launch point
    in open water nearest where it was.
No random numbers anywhere: every patch is placed by its longitude and latitude (Roger: it's a world map).
"""
import argparse
import importlib
import os
import sys
import tomllib
from dataclasses import dataclass
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))
from sailing import LAND_TILES  # noqa: E402

TRACES = ROOT / "data" / "traces.toml"
FINE = 4  # samples a tile each way while rasterizing
QUAY = (1.4, 2.3)  # a dock's distance from land, in tiles: no land beside it, only aslant
CHANNEL_HALF_WIDTH = 1.3  # tiles: a carved river is a little over two tiles wide, room for a ship


@dataclass
class Plan:
    key: str
    west: float
    south: float
    east: float
    north: float
    cols: int
    rows: int
    ground: Path
    output: Path
    ports: dict  # marker -> (lon, lat)
    start: tuple
    channels: list  # (polyline of (lon, lat))
    reefs: bool
    fills: tuple = ()  # (ground tile, polygon of (lon, lat))

    def to_fine(self, lon, lat):
        return ((lon - self.west) / (self.east - self.west) * self.cols * FINE,
                (self.north - lat) / (self.north - self.south) * self.rows * FINE)

    def tile_of(self, lon, lat):
        x, y = self.to_fine(lon, lat)
        return int(y // FINE), int(x // FINE)

    def lonlat(self, row, col):
        return (self.west + (col + 0.5) * (self.east - self.west) / self.cols,
                self.north - (row + 0.5) * (self.north - self.south) / self.rows)


def entries():
    with open(TRACES, "rb") as file:
        return tomllib.load(file)


def plan_for(key):
    entry = entries()[key]
    fills = ()
    if entry["grid"] == "europe":
        import europe
        module = importlib.import_module(entry.get("section", key))
        section = getattr(module, "SECTION", None)
        scale = entry.get("scale", 4)
        if section:
            west, north, cols, rows = section.west, section.north, section.cols, section.rows
            listed, lines = section.ports, section.channels
        else:  # the Narrow Seas, drawn before the shared Section existed: the same grid, in module constants
            west, north, cols, rows = module.WEST, module.NORTH, module.COLS, module.ROWS
            listed, lines = module.PORTS, module.CHANNELS
        east, south = west + cols * europe.LON_STEP, north - rows * europe.LAT_STEP
        # Every port marked on the hand-drawn chart (ports added later included), at the section's own
        # longitude and latitude where it gives one.
        ports = markers_on(ROOT / entry["ground"], west, south, east, north)
        ports.update({marker: (lon, lat) for marker, lon, lat in listed})
        start = ports.pop("@")
        channels = [line for line, _ in lines]
        channels.extend(getattr(module, "TRACE_CHANNELS", ()))
        fills = getattr(module, "TRACE_FILLS", ())
        cols, rows = cols * scale, rows * scale
    else:
        west, south, east, north = entry["bounds"]
        cols, rows = entry["size"]
        ports = {marker: tuple(place) for marker, place in entry["ports"].items()}
        start = tuple(entry["start"])
        channels = [[tuple(point) for point in line] for line in entry.get("channels", [])]
    ports.update({marker: tuple(place) for marker, place in entry.get("extra_ports", {}).items()})
    return Plan(key, west, south, east, north, cols, rows, ROOT / entry["ground"], ROOT / entry["output"], ports,
                start, channels, entry.get("reefs", False), fills)


def markers_on(chart, west, south, east, north):
    """The port markers (and launch point) on a hand-drawn chart, at their tiles' centres in degrees."""
    rows = [row for row in chart.read_text(encoding="utf-8").splitlines() if row]
    found = {}
    for y, row in enumerate(rows):
        for x, tile in enumerate(row):
            if tile.isdigit() or tile == "@":
                found[tile] = (west + (x + 0.5) * (east - west) / len(row), north - (y + 0.5) * (north - south) / len(rows))
    return found


def signed_area(ring):
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1])) / 2


def land_mask(plan, folder):
    import shapefile
    image = Image.new("L", (plan.cols * FINE, plan.rows * FINE), 0)
    draw = ImageDraw.Draw(image)
    for name in ("ne_10m_land", "ne_10m_minor_islands"):
        for shape in shapefile.Reader(str(folder / name / f"{name}.shp")).shapes():
            x0, y0, x1, y1 = shape.bbox
            if x1 < plan.west - 1 or x0 > plan.east + 1 or y1 < plan.south - 1 or y0 > plan.north + 1:
                continue
            parts = list(shape.parts) + [len(shape.points)]
            rings = [shape.points[a:b] for a, b in zip(parts, parts[1:])]
            # Shapefile outer rings run clockwise (negative area in lon/lat), holes the other way.
            for ring in sorted(rings, key=lambda ring: signed_area(ring) > 0):
                draw.polygon([plan.to_fine(lon, lat) for lon, lat in ring], fill=0 if signed_area(ring) > 0 else 255)
    fine = np.asarray(image, dtype=float) / 255
    return fine.reshape(plan.rows, FINE, plan.cols, FINE).mean(axis=(1, 3)) > 0.5


def lines_mask(plan, polylines, width):
    image = Image.new("L", (plan.cols * FINE, plan.rows * FINE), 0)
    draw = ImageDraw.Draw(image)
    for line in polylines:
        draw.line([plan.to_fine(lon, lat) for lon, lat in line], fill=255, width=max(1, int(width * FINE)))
    return np.asarray(image).reshape(plan.rows, FINE, plan.cols, FINE).max(axis=(1, 3)) > 0


def reef_lines(plan, folder):
    import shapefile
    polylines = []
    for shape in shapefile.Reader(str(folder / "ne_10m_reefs" / "ne_10m_reefs.shp")).shapes():
        parts = list(shape.parts) + [len(shape.points)]
        polylines += [shape.points[a:b] for a, b in zip(parts, parts[1:])]
    return lines_mask(plan, polylines, 1)


def world_noise(lon, lat, cell):
    """Smooth noise in -1..1 fixed to the world: a lattice every `cell` degrees, hashed from its own place, so
    the same spot always gets the same value (no random seed)."""
    x, y = lon / cell, lat / cell
    i, j = np.floor(x), np.floor(y)
    fx, fy = x - i, y - j
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)

    def hashed(a, b):
        return (np.sin(a * 127.1 + b * 311.7) * 43758.5453) % 1.0 * 2 - 1

    top = hashed(i, j) * (1 - fx) + hashed(i + 1, j) * fx
    bottom = hashed(i, j + 1) * (1 - fx) + hashed(i + 1, j + 1) * fx
    return top * (1 - fy) + bottom * fy


def ground_of(plan, lon, lat):
    """Each tile's ground from the hand-drawn chart, through a world-fixed wander of about one old tile."""
    old = np.array([list(row) for row in plan.ground.read_text(encoding="utf-8").splitlines() if row])
    oh, ow = old.shape
    span_lon, span_lat = plan.east - plan.west, plan.north - plan.south
    step_lon, step_lat = span_lon / ow, span_lat / oh
    wlon = lon + step_lon * (0.8 * world_noise(lon, lat, 0.35) + 0.4 * world_noise(lon + 50, lat, 0.12))
    wlat = lat + step_lat * (0.8 * world_noise(lon, lat + 50, 0.35) + 0.4 * world_noise(lon, lat + 90, 0.12))
    orow = np.clip(((plan.north - wlat) / span_lat * oh).astype(int), 0, oh - 1)
    ocol = np.clip(((wlon - plan.west) / span_lon * ow).astype(int), 0, ow - 1)
    old_land = np.isin(old, list(LAND_TILES))
    if not old_land.any():
        return np.full(lon.shape, ".")
    _, (near_r, near_c) = ndimage.distance_transform_edt(~old_land, return_indices=True)
    return old[near_r[orow, ocol], near_c[orow, ocol]]


def nearest(candidates, row, col):
    spots = np.argwhere(candidates)
    if not len(spots):
        raise SystemExit("No water fit for a dock or the launch on this chart.")
    return spots[np.argmin((spots[:, 0] - row) ** 2 + (spots[:, 1] - col) ** 2)]


def trace(plan, folder, say=print):
    land = land_mask(plan, folder)
    rr, cc = np.mgrid[0:plan.rows, 0:plan.cols]
    lon, lat = plan.lonlat(rr, cc)
    ground = ground_of(plan, lon, lat)
    for tile, polygon in plan.fills:
        image = Image.new("1", (plan.cols * FINE, plan.rows * FINE))
        ImageDraw.Draw(image).polygon([plan.to_fine(*point) for point in polygon], fill=1)
        fill = np.asarray(image).reshape(plan.rows, FINE, plan.cols, FINE).mean(axis=(1, 3)) > 0.5
        land |= fill
        ground[fill] = tile
    if plan.channels:
        land &= ~lines_mask(plan, plan.channels, CHANNEL_HALF_WIDTH * 2)
    grid = np.where(land, ground, "~")
    near = ndimage.distance_transform_edt(~land)
    reef = np.zeros_like(land)
    if plan.reefs:
        # Natural Earth's reef lines, and coral fringing the shore in patches a tile or two off the land.
        fringe = (near <= 2.3) & (world_noise(lon, lat, 0.18) + 0.5 * world_noise(lon + 20, lat, 0.06) > 0.25)
        reef = (reef_lines(plan, folder) | fringe) & ~land
        grid[reef] = "%"
    # The open sea: the largest body of water on the chart. Lakes and cut-off pools are left as they are.
    labels, count = ndimage.label(~land)
    sizes = ndimage.sum(np.ones_like(labels), labels, range(1, count + 1))
    sea = labels == 1 + int(np.argmax(sizes))
    quay = sea & (near >= QUAY[0]) & (near <= QUAY[1])
    for marker, (plon, plat) in sorted(plan.ports.items()):
        r, c = nearest(quay & (grid == "~"), *plan.tile_of(plon, plat))
        grid[r, c] = marker
        say(f"{marker}: real ({plon}, {plat}) -> tile ({r}, {c}) at "
            f"({plan.lonlat(r, c)[0]:.3f}, {plan.lonlat(r, c)[1]:.3f})")
    # The launch point: open water with no land within two tiles, nearest where the hand chart had it.
    r, c = nearest(sea & (near > 2.9) & (grid == "~"), *plan.tile_of(*plan.start))
    grid[r, c] = "@"
    plan.output.parent.mkdir(parents=True, exist_ok=True)
    plan.output.write_text("\n".join("".join(row) for row in grid) + "\n", encoding="utf-8")
    say(f"{plan.key}: {plan.cols} x {plan.rows}, {land.mean():.0%} land, {int(reef.sum())} reef tiles -> "
        f"{plan.output}")
    return grid


def data_folder(given=None):
    return Path(given or os.environ.get("NATURAL_EARTH") or Path.home() / ".cache" / "natural-earth")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("sea", nargs="?")
    parser.add_argument("--data", help="Natural Earth folder")
    parser.add_argument("--list", action="store_true", help="list the seas in data/traces.toml")
    options = parser.parse_args()
    if options.list or not options.sea:
        for key, entry in entries().items():
            print(f"{key:12} {entry['grid']:7} -> {entry['output']}")
    else:
        trace(plan_for(options.sea), data_folder(options.data))
