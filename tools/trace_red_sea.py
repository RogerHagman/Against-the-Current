"""Trace the 4x Red Sea from Natural Earth's 1:10m coastlines (public domain, naturalearthdata.com).

    python tools/trace_red_sea.py <natural-earth-folder> [out]

The folder holds ne_10m_land/, ne_10m_minor_islands/ and ne_10m_reefs/ as unpacked from Natural Earth.
Tiles keep their true shape: 0.0294 degrees of longitude by 0.0276 of latitude (about 1.65 nautical miles
each way at 20 N), so the chart runs 476 tiles across and 684 down, and north-south passages take their
real share of the voyage. The ground of each land tile (desert, hills, mountains, scrub...) is carried over
from the hand-drawn Red Sea chart (map.txt) at the same longitude and latitude, the nearest land there if that spot was sea.
Reefs come from the old chart and from Natural Earth's reef lines, on water only. Each port's anchorage goes
on the nearest water touching its real shore, and the castaway's start where it was."""

import sys
from pathlib import Path

import numpy as np
import shapefile
from PIL import Image, ImageDraw
from scipy import ndimage

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from sailing import LAND_TILES  # noqa: E402

WEST, SOUTH, EAST, NORTH = 31.998, 11.080, 46.013, 29.947
COLS, ROWS = 476, 684
FINE = 4  # samples a tile each way while rasterizing
PORTS = {"1": (39.17, 21.48), "2": (37.33, 19.11), "3": (39.45, 15.61), "4": (34.28, 26.10), "5": (45.03, 12.78),
         # the 4x test's own ports: Aydhab, Yanbu, al-Tur, Zeila
         "6": (36.49, 22.33), "7": (38.06, 24.09), "8": (33.62, 28.24), "9": (43.47, 11.36)}
START = (37.96, 20.82)  # the castaway, off the Hijaz, where the hand chart had him


def to_fine(lon, lat):
    return ((lon - WEST) / (EAST - WEST) * COLS * FINE, (NORTH - lat) / (NORTH - SOUTH) * ROWS * FINE)


def tile_of(lon, lat):
    x, y = to_fine(lon, lat)
    return int(y // FINE), int(x // FINE)


def lonlat(row, col):
    return WEST + (col + 0.5) * (EAST - WEST) / COLS, NORTH - (row + 0.5) * (NORTH - SOUTH) / ROWS


def signed_area(ring):
    return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(ring, ring[1:] + ring[:1])) / 2


def land_mask(folder):
    image = Image.new("L", (COLS * FINE, ROWS * FINE), 0)
    draw = ImageDraw.Draw(image)
    for name in ("ne_10m_land", "ne_10m_minor_islands"):
        for shape in shapefile.Reader(str(folder / name / f"{name}.shp")).shapes():
            x0, y0, x1, y1 = shape.bbox
            if x1 < WEST - 1 or x0 > EAST + 1 or y1 < SOUTH - 1 or y0 > NORTH + 1:
                continue
            parts = list(shape.parts) + [len(shape.points)]
            rings = [shape.points[a:b] for a, b in zip(parts, parts[1:])]
            # Shapefile outer rings run clockwise (negative area in lon/lat), holes the other way.
            for ring in sorted(rings, key=lambda ring: signed_area(ring) > 0):
                points = [to_fine(lon, lat) for lon, lat in ring]
                draw.polygon(points, fill=0 if signed_area(ring) > 0 else 255)
    fine = np.asarray(image, dtype=float) / 255
    return fine.reshape(ROWS, FINE, COLS, FINE).mean(axis=(1, 3)) > 0.5


def reef_lines(folder):
    image = Image.new("L", (COLS * FINE, ROWS * FINE), 0)
    draw = ImageDraw.Draw(image)
    for shape in shapefile.Reader(str(folder / "ne_10m_reefs" / "ne_10m_reefs.shp")).shapes():
        parts = list(shape.parts) + [len(shape.points)]
        for a, b in zip(parts, parts[1:]):
            draw.line([to_fine(lon, lat) for lon, lat in shape.points[a:b]], fill=255, width=FINE)
    return np.asarray(image).reshape(ROWS, FINE, COLS, FINE).max(axis=(1, 3)) > 0


def world_noise(lon, lat, cell):
    """Smooth noise in -1..1 fixed to the world: a lattice every `cell` degrees, hashed from its own place, so
    the same spot always gets the same value (no random seed; Roger: it's a world map)."""
    x, y = lon / cell, lat / cell
    i, j = np.floor(x), np.floor(y)
    fx, fy = x - i, y - j
    fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)

    def hashed(a, b):
        return (np.sin(a * 127.1 + b * 311.7) * 43758.5453) % 1.0 * 2 - 1

    top = hashed(i, j) * (1 - fx) + hashed(i + 1, j) * fx
    bottom = hashed(i, j + 1) * (1 - fx) + hashed(i + 1, j + 1) * fx
    return top * (1 - fy) + bottom * fy


def old_chart():
    rows = [row for row in (ROOT / "map.txt").read_text(encoding="utf-8").splitlines() if row]
    return np.array([list(row) for row in rows])


def main(folder, out):
    land = land_mask(folder)
    old = old_chart()
    oh, ow = old.shape
    rr, cc = np.mgrid[0:ROWS, 0:COLS]
    lon = WEST + (cc + 0.5) * (EAST - WEST) / COLS
    lat = NORTH - (rr + 0.5) * (NORTH - SOUTH) / ROWS
    # The old chart's tiles are coarse: look it up through a smooth wander of about a tile, so its blocks
    # become ragged patches rather than squares.
    step_lon, step_lat = (EAST - WEST) / ow, (NORTH - SOUTH) / oh
    wlon = lon + step_lon * (0.8 * world_noise(lon, lat, 0.35) + 0.4 * world_noise(lon + 50, lat, 0.12))
    wlat = lat + step_lat * (0.8 * world_noise(lon, lat + 50, 0.35) + 0.4 * world_noise(lon, lat + 90, 0.12))
    orow = np.clip(((NORTH - wlat) / (NORTH - SOUTH) * oh).astype(int), 0, oh - 1)
    ocol = np.clip(((wlon - WEST) / (EAST - WEST) * ow).astype(int), 0, ow - 1)
    old_land = np.isin(old, list(LAND_TILES))
    # The nearest old land tile to every old tile, for ground where the hand chart had sea.
    _, (near_r, near_c) = ndimage.distance_transform_edt(~old_land, return_indices=True)
    ground = old[near_r[orow, ocol], near_c[orow, ocol]]
    grid = np.where(land, ground, "~")
    # Reefs: Natural Earth's reef lines, and the coral that fringes most of these shores, in patches, a tile or
    # two off the land. (The hand chart's reef blocks are too coarse to carry over.)
    near = ndimage.distance_transform_edt(~land)
    fringe = (near <= 2.3) & (world_noise(lon, lat, 0.18) + 0.5 * world_noise(lon + 20, lat, 0.06) > 0.25)
    reef = (reef_lines(folder) | fringe) & ~land
    grid[reef] = "%"
    # The open sea: the water joined to the Gulf of Aden at the chart's east edge.
    water = ~land
    labels, _ = ndimage.label(water)
    sea = labels == labels[int(ROWS * 0.93), COLS - 2]
    shore = sea & ndimage.binary_dilation(land, structure=np.ones((3, 3)))
    open_water = sea & ~shore
    # A dock sits on water just off the shore, with room all round for the raft (no land beside it, only aslant).
    quay = sea & (near >= 1.4) & (near <= 2.3)
    for marker, (plon, plat) in PORTS.items():
        row, col = tile_of(plon, plat)
        candidates = np.argwhere(quay & (grid == "~"))
        distance = (candidates[:, 0] - row) ** 2 + (candidates[:, 1] - col) ** 2
        r, c = candidates[np.argmin(distance)]
        grid[r, c] = marker
        print(f"{marker}: real {plon, plat} -> tile {r, c} at {tuple(round(v, 3) for v in lonlat(r, c))}")
    row, col = tile_of(*START)
    candidates = np.argwhere(open_water & (grid == "~"))
    r, c = candidates[np.argmin((candidates[:, 0] - row) ** 2 + (candidates[:, 1] - col) ** 2)]
    grid[r, c] = "@"
    Path(out).write_text("\n".join("".join(row) for row in grid) + "\n", encoding="utf-8")
    print(f"{COLS} x {ROWS}: {land.mean():.0%} land, {reef.sum()} reef tiles -> {out}")


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2] if len(sys.argv) > 2 else ROOT / "maps" / "red_sea_4x.txt")
