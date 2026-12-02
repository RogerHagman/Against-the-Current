"""Grow the tile chart outward into new regions, drawn from real coastlines.

The hand-drawn Red Sea block stays exactly as it is; new rows and columns around it are
classified tile by tile: water where a tile's centre falls inside one of the region's sea
polygons (longitude, latitude), land elsewhere, with the kind of land chosen by the region
rules below and a little noise. Run it from the repository root:

    python tools/extend_map.py OLD_MAP NEW_MAP

Each tile is 10.6/90 degrees of longitude wide and 12.1/59 degrees of latitude high, the
scale of the original chart, so the old block slots in whole.
"""
import sys
from random import Random

LON_STEP = 10.6 / 90
LAT_STEP = 12.1 / 59
OLD_BOUNDS = (34.0, 11.9, 44.6, 24.0)
# How many tiles to add on each side: west, south, east, north.
GROW = (17, 4, 12, 29)

# Sea polygons for the new ground, as (longitude, latitude) points.
NORTHERN_RED_SEA = (
    # Up the Egyptian shore past Quseir to Suez...
    (35.53, 23.8), (35.5, 24.2), (35.25, 24.6), (34.95, 25.1), (34.62, 25.6), (34.3, 26.1), (34.02, 26.6),
    (33.88, 27.0), (33.72, 27.35), (33.5, 27.7), (33.15, 28.2), (32.85, 28.7), (32.66, 29.2), (32.57, 29.6),
    (32.55, 29.97),
    # ...down the Sinai's west shore to Ras Muhammad...
    (32.66, 29.95), (32.75, 29.6), (32.92, 29.3), (33.12, 28.95), (33.38, 28.55), (33.62, 28.2), (33.9, 27.92),
    (34.22, 27.7),
    # ...up the Gulf of Aqaba to Aqaba and back down the Arabian side...
    (34.38, 27.95), (34.47, 28.25), (34.54, 28.55), (34.64, 28.9), (34.78, 29.22), (34.9, 29.52), (35.02, 29.52),
    (34.97, 29.25), (34.88, 28.95), (34.8, 28.6), (34.74, 28.3), (34.66, 28.08),
    # ...past Tiran, Duba, al-Wajh and Yanbu to the old chart's edge.
    (34.85, 27.88), (35.25, 27.68), (35.7, 27.33), (36.05, 26.85), (36.45, 26.22), (36.82, 25.68), (37.25, 25.06),
    (37.62, 24.62), (38.05, 24.2), (38.4, 23.8),
)
GULF_OF_ADEN = (
    # Along the Yemeni shore from Bab al-Mandab, round Aden, and out to the east...
    (43.3, 12.75), (43.6, 12.72), (44.0, 12.66), (44.4, 12.7), (44.75, 12.76), (44.95, 12.75), (45.08, 12.72),
    (45.18, 12.84), (45.45, 13.02), (45.7, 13.3), (46.2, 13.42),
    # ...south past the chart's edge, and back along the Somali shore by Zeila and Djibouti.
    (46.2, 10.8), (43.8, 10.8), (43.55, 11.2), (43.4, 11.38), (43.22, 11.5), (43.12, 11.6), (42.85, 11.55),
    (42.55, 11.62), (42.7, 11.82), (43.05, 11.84), (43.2, 11.95), (43.3, 12.3),
)
SEAS = (NORTHERN_RED_SEA, GULF_OF_ADEN)
# Strips of fertile ground: the Nile, which runs just west of the old chart.
NILE = ((32.0, 26.32), (32.72, 26.16), (32.8, 25.6), (32.88, 25.0), (32.9, 24.1), (32.6, 23.2), (32.0, 22.6))
NILE_SOUTH = ((32.0, 19.25), (33.3, 19.5), (33.62, 18.6), (33.97, 17.7), (33.0, 16.5), (32.5, 15.6),
              (32.0, 15.2))
# Tiles of the old chart to open as water, in the new grid's (column, row): the old chart ended at Bab
# al-Mandab and drew it as a dog-leg too tight to sail; the real strait is some 26 km wide.
OPEN_WATER = ((95, 81), (93, 83), (97, 83))
# Marker tiles for new ports: character, longitude and latitude of the anchorage.
PORTS = (("4", 34.45, 26.1), ("5", 45.0, 12.48))


def inside(point, polygon):
    x, y = point
    hit = False
    for (x0, y0), (x1, y1) in zip(polygon, polygon[1:] + polygon[:1]):
        if (y0 > y) != (y1 > y) and x < x0 + (y - y0) * (x1 - x0) / (y1 - y0):
            hit = not hit
    return hit


def near_line(point, line, width):
    x, y = point
    for (x0, y0), (x1, y1) in zip(line, line[1:]):
        dx, dy = x1 - x0, y1 - y0
        t = max(0.0, min(1.0, ((x - x0) * dx + (y - y0) * dy) / (dx * dx + dy * dy)))
        if (x - x0 - t * dx) ** 2 + (y - y0 - t * dy) ** 2 < width ** 2:
            return True
    return False


def land_kind(lon, lat, shore, random):
    """The kind of ground at a point, from the region and its distance to the sea (in degrees)."""
    roll = random.random()
    if near_line((lon, lat), NILE, 0.09) or near_line((lon, lat), NILE_SOUTH, 0.09):
        return '"'
    if shore < 0.22:
        return "." if roll < 0.7 else ":" if lat < 13.5 or lat > 27 else ","
    if lat > 27.7 and 33.4 < lon < 34.7 and lat < 29.0:
        return "A" if roll < 0.75 else "^"  # the high granite of southern Sinai
    if lat > 29.0 and lon < 35.0:
        return "^" if roll < 0.35 else "."  # the Tih plateau
    if lon < 34.5 and lat > 24.0:
        # The Eastern Desert: the Red Sea Hills behind a sand plain, then desert toward the Nile.
        if shore < 0.55:
            return "^" if roll < 0.6 else "."
        if shore < 1.1:
            return "A" if roll < 0.6 else "^"
        return "." if roll < 0.55 else "^" if roll < 0.8 else ":"
    if lat > 24.0:
        # The Hijaz and Midian mountains behind the coast, then the Nafud and Najd beyond.
        if shore < 0.6:
            return "^" if roll < 0.5 else ","
        if shore < 1.5:
            return "A" if roll < 0.65 else "^"
        return "." if roll < 0.5 else "," if roll < 0.75 else "^"
    if lat > 12.6 and lon > 44.6:
        return "^" if shore < 0.6 and roll < 0.6 else "A" if shore >= 0.6 and roll < 0.6 else ","
    if lat < 11.9 and lon > 42.0:
        return "^" if shore > 0.5 and roll < 0.5 else "." if roll < 0.7 else ","  # the Somali and Afar coast
    return None  # elsewhere: carry on what the old chart shows at its edge


def main(old_path, new_path):
    old = open(old_path, encoding="utf-8").read().splitlines()
    west, south, east, north = GROW
    width, height = len(old[0]) + west + east, len(old) + north + south
    random = Random(11)
    west_lon = OLD_BOUNDS[0] - west * LON_STEP
    north_lat = OLD_BOUNDS[3] + north * LAT_STEP

    def centre(x, y):
        return west_lon + (x + 0.5) * LON_STEP, north_lat - (y + 0.5) * LAT_STEP

    sea = [[False] * width for _ in range(height)]
    for y in range(height):
        for x in range(width):
            ox, oy = x - west, y - north
            if 0 <= ox < len(old[0]) and 0 <= oy < len(old):
                sea[y][x] = old[oy][ox] in "~%"
            else:
                sea[y][x] = any(inside(centre(x, y), polygon) for polygon in SEAS)
    # Distance to the sea, in degrees, for every land tile (a coarse brute-force search).
    water = [(x, y) for y in range(height) for x in range(width) if sea[y][x]]
    rows = []
    for y in range(height):
        row = []
        for x in range(width):
            ox, oy = x - west, y - north
            if 0 <= ox < len(old[0]) and 0 <= oy < len(old):
                row.append(old[oy][ox])
                continue
            if sea[y][x]:
                row.append("~")
                continue
            lon, lat = centre(x, y)
            near = [(wx, wy) for wx, wy in water if abs(wx - x) < 20 and abs(wy - y) < 12]
            shore = min((((wx - x) * LON_STEP) ** 2 + ((wy - y) * LAT_STEP) ** 2) ** 0.5 for wx, wy in near) \
                if near else 9.0
            kind = land_kind(lon, lat, shore, random)
            if kind is None:
                # Beyond the old chart's edge: continue its nearest edge tile, with a little variety.
                edge = old[min(max(oy, 0), len(old) - 1)][min(max(ox, 0), len(old[0]) - 1)]
                edge = edge if edge not in "~%123@" else "."
                kind = edge if random.random() < 0.8 else random.choice("^A,S" if edge in "AS^" else ".,^")
            row.append(kind)
        rows.append(row)
    for x, y in OPEN_WATER:
        rows[y][x] = "~"
    for marker, lon, lat in PORTS:
        x = round((lon - west_lon) / LON_STEP - 0.5)
        y = round((north_lat - lat) / LAT_STEP - 0.5)
        rows[y][x] = marker
    open(new_path, "w", encoding="utf-8").write("\n".join("".join(row) for row in rows) + "\n")
    print(f"{width} x {height} tiles; bounds {west_lon:.3f}E-{west_lon + width * LON_STEP:.3f}E, "
          f"{north_lat - height * LAT_STEP:.3f}N-{north_lat:.3f}N")


if __name__ == "__main__":
    main(*sys.argv[1:3])
