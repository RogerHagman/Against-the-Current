"""Draw the Narrow Seas tile chart: the Channel and the southern North Sea, Cornwall to the Elbe.

Coastlines are hand-traced (longitude, latitude) polygons, good to about a tenth of a degree.
Each tile is water where its centre falls outside every land polygon, or on one of the carved
channels that keep the river ports open at tile scale; land otherwise, with its kind chosen by
the region rules below. Run it from the repository root:

    python tools/narrow_seas.py maps/narrow_seas.txt

Tiles are 0.11 degrees of longitude by 0.10 of latitude, which at 52 degrees north widens the
east-west scale by about half, as the Red Sea chart does.
"""
import sys
from random import Random

WEST, NORTH = -6.5, 55.6
LON_STEP, LAT_STEP = 0.11, 0.10
COLS, ROWS = 146, 80

BRITAIN = [
    (-4.9, 56.4), (-4.9, 55.75), (-4.65, 55.46), (-4.86, 55.24), (-5.02, 55.0), (-5.15, 54.85), (-4.86, 54.63),
    (-4.85, 54.85), (-4.39, 54.68), (-4.2, 54.85), (-3.85, 54.85), (-3.6, 54.95), (-3.2, 54.95), (-3.39, 54.87),
    (-3.55, 54.6), (-3.6, 54.5), (-3.4, 54.25), (-3.23, 54.1), (-2.9, 54.05), (-3.05, 53.8), (-3.0, 53.45),
    (-3.32, 53.35), (-3.5, 53.32), (-3.86, 53.34), (-4.08, 53.27), (-4.03, 53.32), (-4.35, 53.42), (-4.55, 53.4),
    (-4.68, 53.31), (-4.52, 53.22), (-4.4, 53.13), (-4.33, 53.08), (-4.5, 52.95), (-4.78, 52.8), (-4.4, 52.88),
    (-4.13, 52.92), (-4.12, 52.86), (-4.06, 52.72), (-4.05, 52.55), (-4.08, 52.41), (-4.36, 52.21), (-4.68, 52.1),
    (-4.98, 52.0), (-5.3, 51.9), (-5.17, 51.68), (-4.7, 51.67), (-4.4, 51.72), (-4.3, 51.56), (-3.98, 51.57),
    (-3.9, 51.62), (-3.7, 51.48), (-3.17, 51.45), (-2.95, 51.55), (-2.65, 51.63), (-2.45, 51.72), (-2.6, 51.55),
    (-2.7, 51.5), (-2.85, 51.44), (-2.98, 51.33), (-3.05, 51.2), (-3.47, 51.2), (-4.2, 51.2), (-4.55, 51.0),
    (-4.8, 50.6), (-5.05, 50.42), (-5.5, 50.2), (-5.72, 50.06), (-5.2, 49.96), (-5.05, 50.15), (-4.2, 50.35),
    (-3.64, 50.22), (-3.45, 50.6), (-2.95, 50.7), (-2.45, 50.55), (-1.95, 50.6), (-1.75, 50.72), (-1.3, 50.82),
    (-0.8, 50.75), (-0.1, 50.81), (0.1, 50.77), (0.25, 50.74), (0.3, 50.77), (0.6, 50.85), (0.97, 50.92),
    (1.17, 51.08), (1.32, 51.12), (1.38, 51.15), (1.42, 51.25), (1.44, 51.38), (1.03, 51.36), (0.85, 51.42),
    (0.55, 51.45), (0.3, 51.46), (0.1, 51.49), (0.3, 51.51), (0.7, 51.53), (0.85, 51.54), (0.95, 51.65),
    (0.95, 51.78), (1.15, 51.79), (1.28, 51.86), (1.3, 51.95), (1.58, 52.09), (1.68, 52.32), (1.76, 52.48),
    (1.73, 52.6), (1.6, 52.75), (1.3, 52.93), (0.85, 52.97), (0.49, 52.95), (0.38, 52.78), (0.1, 52.82),
    (-0.02, 52.97), (0.2, 53.04), (0.33, 53.1), (0.34, 53.15), (0.26, 53.34), (0.15, 53.47), (0.0, 53.55),
    (-0.07, 53.57), (-0.2, 53.62), (-0.35, 53.68), (-0.7, 53.7), (-0.33, 53.73), (0.0, 53.64), (0.12, 53.58),
    (-0.16, 53.9), (-0.19, 54.08), (-0.08, 54.12), (-0.4, 54.28), (-0.62, 54.48), (-1.15, 54.62), (-1.3, 54.75),
    (-1.35, 54.95), (-1.45, 55.05), (-1.55, 55.3), (-1.8, 55.65), (-2.0, 55.8), (-2.5, 56.0), (-3.0, 56.4),
]
CONTINENT = [
    (-2.05, 46.8), (-2.2, 47.12), (-2.15, 47.28), (-2.55, 47.3), (-2.75, 47.5), (-3.12, 47.48), (-3.2, 47.65),
    (-3.5, 47.7), (-3.9, 47.8), (-4.2, 47.8), (-4.37, 47.8), (-4.35, 48.0), (-4.73, 48.04), (-4.3, 48.1),
    (-4.55, 48.2), (-4.62, 48.3), (-4.78, 48.36), (-4.77, 48.52), (-4.6, 48.6), (-4.3, 48.67), (-3.98, 48.72),
    (-3.55, 48.83), (-3.2, 48.86), (-3.0, 48.78), (-2.75, 48.55), (-2.55, 48.6), (-2.3, 48.68), (-2.03, 48.64),
    (-1.85, 48.68), (-1.6, 48.63), (-1.5, 48.66), (-1.57, 48.83), (-1.6, 49.0), (-1.62, 49.2), (-1.75, 49.38),
    (-1.85, 49.6), (-1.94, 49.72), (-1.75, 49.68), (-1.62, 49.65), (-1.4, 49.7), (-1.26, 49.69), (-1.27, 49.55),
    (-1.15, 49.38), (-1.0, 49.38), (-0.6, 49.34), (-0.25, 49.29), (0.0, 49.35), (0.22, 49.42), (0.4, 49.45),
    (0.2, 49.48), (0.08, 49.52), (0.07, 49.6), (0.2, 49.7), (0.37, 49.77), (0.7, 49.87), (1.08, 49.93),
    (1.4, 50.06), (1.55, 50.2), (1.62, 50.37), (1.58, 50.55), (1.6, 50.73), (1.58, 50.87), (1.85, 50.96),
    (2.37, 51.05), (2.6, 51.1), (2.92, 51.23), (3.35, 51.38), (3.6, 51.37), (4.05, 51.35), (4.3, 51.33),
    (4.1, 51.42), (3.75, 51.44), (3.55, 51.46), (3.45, 51.54), (3.7, 51.6), (3.85, 51.7), (4.05, 51.83),
    (4.13, 51.98), (4.3, 52.12), (4.47, 52.28), (4.58, 52.47), (4.64, 52.7), (4.72, 52.95), (4.8, 52.93),
    (5.0, 52.8), (5.08, 52.65), (5.05, 52.5), (4.95, 52.4), (5.2, 52.32), (5.5, 52.32), (5.62, 52.38),
    (5.85, 52.5), (5.9, 52.65), (5.75, 52.8), (5.6, 52.85), (5.4, 52.9), (5.38, 53.05), (5.45, 53.2),
    (5.65, 53.32), (5.95, 53.4), (6.3, 53.42), (6.6, 53.45), (6.9, 53.38), (7.18, 53.25), (7.2, 53.35),
    (7.05, 53.5), (7.15, 53.6), (7.6, 53.67), (7.95, 53.7), (8.08, 53.6), (8.15, 53.45), (8.3, 53.55),
    (8.5, 53.6), (8.5, 53.7), (8.68, 53.88), (9.1, 53.82), (9.5, 53.7), (9.9, 53.6), (9.9, 53.75), (9.5, 53.8),
    (9.2, 53.9), (8.95, 53.95), (8.85, 54.08), (8.85, 54.2), (8.65, 54.28), (8.6, 54.4), (8.9, 54.5), (8.6, 54.9),
    (8.65, 55.1), (8.55, 55.45), (8.08, 55.56), (8.12, 56.5), (11.0, 56.5), (11.0, 46.8),
]
IRELAND = [(-8.0, 55.3), (-6.15, 55.22), (-5.95, 55.1), (-5.8, 54.85), (-5.75, 54.7), (-5.45, 54.5), (-5.5, 54.3),
           (-5.85, 54.2), (-6.08, 54.03), (-6.25, 53.95), (-6.35, 53.9), (-6.25, 53.7), (-6.12, 53.5), (-6.05, 53.38),
           (-6.2, 53.33), (-6.1, 53.22), (-6.0, 52.98), (-6.15, 52.7), (-6.35, 52.4), (-6.36, 52.18), (-7.0, 52.1),
           (-7.5, 51.9), (-8.0, 52.0)]
ISLANDS = [
    [(-5.8, 55.3), (-5.6, 55.29), (-5.45, 55.5), (-5.4, 55.9), (-5.65, 55.9), (-5.75, 55.5)],  # Kintyre
    [(-5.35, 55.45), (-5.1, 55.45), (-5.05, 55.65), (-5.25, 55.72), (-5.4, 55.6)],  # Arran
    [(-4.38, 54.42), (-4.3, 54.3), (-4.42, 54.18), (-4.62, 54.06), (-4.8, 54.07), (-4.72, 54.2), (-4.6, 54.35)],
    [(-1.57, 50.67), (-1.45, 50.72), (-1.3, 50.77), (-1.1, 50.73), (-1.08, 50.67), (-1.3, 50.58), (-1.5, 50.64)],
    [(-2.27, 49.15), (-1.98, 49.15), (-1.98, 49.27), (-2.26, 49.27)],  # Jersey
    [(-2.7, 49.4), (-2.5, 49.4), (-2.48, 49.52), (-2.64, 49.52)],  # Guernsey
    [(-5.16, 48.42), (-5.02, 48.42), (-5.02, 48.5), (-5.14, 48.5)],  # Ushant
    [(4.7, 52.98), (4.76, 53.2), (4.94, 53.16), (4.88, 53.0)],  # Texel
    [(5.15, 53.36), (5.62, 53.47), (5.65, 53.39), (5.2, 53.31)],  # Terschelling
    [(5.66, 53.48), (5.95, 53.5), (5.96, 53.42), (5.67, 53.41)],  # Ameland
    [(6.6, 53.62), (6.8, 53.65), (6.82, 53.55), (6.65, 53.54)],  # Borkum
    [(6.88, 53.71), (7.38, 53.78), (7.4, 53.69), (6.9, 53.63)],  # Juist and Norderney
    [(7.45, 53.79), (7.96, 53.83), (7.97, 53.75), (7.47, 53.71)],  # Langeoog and Spiekeroog
    [(8.27, 54.72), (8.44, 54.72), (8.47, 55.06), (8.33, 55.06)],  # Sylt
]
LANDMASSES = [("britain", BRITAIN), ("continent", CONTINENT), ("ireland", IRELAND)] + [("island", p) for p in ISLANDS]
# Shoal water that dries at low tide: the Wadden Sea, the Wash, the Goodwin Sands and the Flemish banks.
FLATS = [
    [(4.7, 52.9), (4.85, 53.25), (5.4, 53.47), (6.3, 53.56), (7.0, 53.68), (7.8, 53.82), (8.3, 53.95), (8.35, 54.3),
     (8.2, 54.6), (8.2, 55.4), (9.2, 55.4), (9.2, 53.4), (5.3, 52.85)],
    [(0.0, 52.75), (0.55, 52.75), (0.55, 53.1), (0.0, 53.1)],
    [(1.5, 51.15), (1.62, 51.18), (1.6, 51.32), (1.5, 51.3)],
    [(2.2, 51.12), (2.7, 51.22), (2.75, 51.28), (2.25, 51.2)],
]
# Channels kept open so ships can reach the river ports: (points, half-width in tiles).
CHANNELS = [
    ([(1.3, 51.45), (0.9, 51.47), (0.55, 51.49), (0.3, 51.49), (0.0, 51.5), (-0.22, 51.505)], 1.6),  # Thames
    ([(-1.95, 50.68), (-1.6, 50.72), (-1.36, 50.79), (-1.36, 50.86), (-1.45, 50.94)], 1.6),  # Solent, Southampton
    ([(-1.36, 50.79), (-1.0, 50.77)], 1.4),
    ([(-3.7, 51.33), (-3.2, 51.38), (-2.9, 51.46), (-2.72, 51.5), (-2.6, 51.47)], 1.6),  # Severn and Avon
    ([(3.25, 51.44), (3.36, 51.33), (3.4, 51.27)], 1.6),  # the Zwin up to Sluis, Bruges' outport
    ([(-0.05, 49.47), (0.18, 49.48), (0.32, 49.47)], 1.6),  # the Seine mouth at Harfleur
    ([(8.4, 53.78), (8.5, 53.55), (8.52, 53.4), (8.62, 53.22), (8.8, 53.08), (8.88, 53.04)], 1.6),  # Weser
    ([(-1.3, 55.02), (-1.45, 55.0), (-1.55, 54.98)], 1.6),  # the Tyne up to Newcastle
    ([(-3.25, 53.4), (-3.1, 53.32), (-2.95, 53.25)], 1.6),  # the Dee up to Chester
    ([(8.57, 53.9), (9.01, 53.85), (9.56, 53.78)], 1.4),  # the Elbe mouth past Cuxhaven
    ([(6.92, 54.0), (6.92, 53.7), (7.09, 53.5), (7.2, 53.4)], 1.4),  # the Ems into the Dollart, towards Emden
    ([(0.43, 53.55), (0.1, 53.62), (-0.29, 53.7)], 1.4),  # the Humber up to Hull
]
# Port markers and their anchorages; the launch point lies off the North Foreland.
PORTS = (("1", -0.12, 51.505), ("2", 3.37, 51.31), ("3", -1.41, 50.9), ("4", 1.85, 51.02), ("5", 0.16, 49.48),
         ("6", 8.8, 53.08), ("7", -2.64, 51.48), ("8", -1.5, 54.99), ("9", -6.05, 53.35),
         ("0", -2.97, 53.26), ("@", 1.75, 51.42))


def inside(point, polygon):
    x, y = point
    hit = False
    for (x0, y0), (x1, y1) in zip(polygon, polygon[1:] + polygon[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def tile_of(lon, lat):
    return (lon - WEST) / LON_STEP, (NORTH - lat) / LAT_STEP


def near_line(point, line, width):
    """Whether a tile-space point lies within width tiles of a polyline given in degrees."""
    x, y = point
    pts = [tile_of(*p) for p in line]
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        dx, dy = x1 - x0, y1 - y0
        t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy)))
        if (x - x0 - t * dx) ** 2 + (y - y0 - t * dy) ** 2 < width ** 2:
            return True
    return False


def land_kind(lon, lat, mass, coastal, random):
    """The ground at a point: F field, B bocage, H heath and moor, f fen and marsh, D downs, T oakwood,
    P pinewood, A mountains, . dunes."""
    def box(w, e, s, n):
        return w <= lon <= e and s <= lat <= n
    roll = random.random()
    if mass == "island":
        if lon > 4.5:
            return "."  # the Frisian islands are dune and marram
        mass = "britain" if lat > 50.5 else "continent"
    if coastal:
        if box(3.4, 4.8, 51.85, 53.0) or box(2.3, 3.5, 50.95, 51.45) or box(8.0, 8.7, 55.0, 55.6):
            return "."
        if box(5.3, 9.9, 53.0, 55.0) or box(0.5, 1.3, 51.45, 51.95) or box(-3.2, -2.6, 51.15, 51.5) \
                or box(-0.2, 0.45, 52.7, 53.15):
            return "f"
    if box(-4.2, -3.6, 52.8, 53.2) or box(-3.4, -2.9, 54.3, 54.65):
        return "A" if roll < 0.7 else "H"  # Snowdonia and the Lake fells
    if box(-0.45, 0.5, 52.25, 53.0) or box(3.6, 5.4, 51.4, 52.95) or box(-3.05, -2.6, 50.95, 51.3) \
            or box(4.9, 6.6, 52.6, 53.4):
        return "f"
    if (box(5.5, 6.2, 51.95, 52.45) or box(7.2, 9.6, 52.55, 53.35) or box(4.8, 5.9, 51.0, 51.4)
            or box(-4.1, -3.65, 50.45, 50.75) or box(-3.95, -3.4, 51.03, 51.22) or box(-4.75, -4.45, 50.48, 50.65)
            or box(-2.4, -1.7, 53.15, 54.9) or box(-1.25, -0.55, 54.2, 54.5) or box(0.4, 0.9, 52.3, 52.55)
            or box(-4.6, -2.4, 55.0, 56.0) or box(8.3, 9.6, 54.3, 55.6)):
        return "H"
    if box(4.7, 6.3, 49.75, 50.45):
        return "P"  # the Ardennes
    if (box(-0.6, 0.8, 50.9, 51.15) or box(-2.75, -2.35, 51.7, 51.95) or box(-1.25, -0.9, 52.95, 53.3)
            or box(1.3, 1.8, 49.8, 50.05) or box(2.5, 3.2, 49.15, 49.5) or box(8.4, 9.9, 49.8, 51.4)
            or box(7.9, 9.0, 51.75, 52.15) or box(-2.0, -1.5, 52.15, 52.45)):
        return "T" if roll < 0.8 else "F"
    if ((mass == "britain" and lon < -2.95 and 51.55 < lat < 53.45) or box(-1.1, 0.3, 50.82, 51.0)
            or box(-0.7, 1.3, 51.18, 51.32) or box(-1.2, -0.4, 51.55, 51.85) or box(-2.3, -1.6, 51.65, 52.1)
            or box(-2.4, -1.5, 50.95, 51.35) or box(-2.9, -2.0, 50.65, 50.95) or box(6.3, 8.4, 49.6, 51.4)
            or box(-0.3, 0.2, 53.1, 53.6) or box(-0.8, -0.2, 53.8, 54.15)):
        return "D" if roll < 0.85 else "T"
    if ((mass == "continent" and lon < 0.4 and lat < 49.8) or (mass == "britain" and lon < -3.0 and lat < 51.3)
            or (mass == "britain" and lon < -2.3 and lat > 52.6) or mass == "ireland"):
        return "B" if roll < 0.85 else "T"
    return "F" if roll < 0.88 else "T" if roll < 0.95 else "B"


def smooth_noise(seed, cell):
    """Value noise on a grid of cell tiles, bilinearly blended: returns a function of tile x and y in -1..1."""
    grid = Random(seed)
    values = [[grid.uniform(-1, 1) for _ in range(COLS // cell + 3)] for _ in range(ROWS // cell + 3)]

    def at(x, y):
        gx, gy = x / cell, y / cell
        ix, iy = int(gx), int(gy)
        fx, fy = gx - ix, gy - iy
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy)
        top = values[iy][ix] * (1 - fx) + values[iy][ix + 1] * fx
        bottom = values[iy + 1][ix] * (1 - fx) + values[iy + 1][ix + 1] * fx
        return top * (1 - fy) + bottom * fy
    return at


def main(path):
    random = Random(17)
    # Region edges wander: each tile looks up its ground at a point nudged by two layers of smooth noise.
    wobble_x = [smooth_noise(3, 6), smooth_noise(5, 2)]
    wobble_y = [smooth_noise(4, 6), smooth_noise(6, 2)]
    centre = lambda x, y: (WEST + (x + 0.5) * LON_STEP, NORTH - (y + 0.5) * LAT_STEP)
    mass = [[None] * COLS for _ in range(ROWS)]
    for y in range(ROWS):
        for x in range(COLS):
            point = centre(x, y)
            if any(near_line((x + 0.5, y + 0.5), line, width) for line, width in CHANNELS):
                continue
            mass[y][x] = next((name for name, polygon in LANDMASSES if inside(point, polygon)), None)
    rows = []
    for y in range(ROWS):
        row = []
        for x in range(COLS):
            lon, lat = centre(x, y)
            if mass[y][x] is None:
                row.append("%" if any(inside((lon, lat), flat) for flat in FLATS) else "~")
                continue
            coastal = any(0 <= x + dx < COLS and 0 <= y + dy < ROWS and mass[y + dy][x + dx] is None
                          for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)))
            jx = wobble_x[0](x, y) * 0.32 + wobble_x[1](x, y) * 0.12
            jy = wobble_y[0](x, y) * 0.22 + wobble_y[1](x, y) * 0.08
            row.append(land_kind(lon + jx, lat + jy, mass[y][x], coastal, random))
        rows.append(row)
    for marker, lon, lat in PORTS:
        x, y = (int(v) for v in tile_of(lon, lat))
        if rows[y][x] not in "~%":
            raise SystemExit(f"Marker {marker} at ({x}, {y}) falls on land ({rows[y][x]!r}).")
        rows[y][x] = marker
    with open(path, "w", encoding="utf-8") as out:
        out.write("\n".join("".join(row) for row in rows) + "\n")
    print(f"{COLS} x {ROWS} tiles; bounds {WEST:.3f}E-{WEST + COLS * LON_STEP:.3f}E, "
          f"{NORTH - ROWS * LAT_STEP:.3f}N-{NORTH:.3f}N")


if __name__ == "__main__":
    main(sys.argv[1])
