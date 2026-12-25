"""Paints a chart of tiles as dense pixel art, and animates the water on top.

The chart is a grid of terrain tiles (see LAND_TILES and WATER_TILES in
sailing.py). Every tile becomes a 7 x 7 patch of art pixels, each later drawn
as a 3 x 3 block on screen. Coastlines, depth and relief come from blurred
versions of the tile grid, so any chart drawn from these tiles gets the same
treatment: reefs and surf along warm coasts, sand and mud flats in cold ones,
banded depths with ordered dithering, hill shading lit from the north-west,
and pixel props such as peaks, acacias, palms, pines, hedgerows and port towns.
Each sea (seas.py) brings its own water colours, chart names and town styles.
"""
import hashlib
import os
import sys
import zlib
from dataclasses import dataclass
from math import cos, sin
from pathlib import Path
from random import Random

import numpy
import pygame
from pygame import Vector2

from __version__ import __version__
from sailing import CALM_CURRENT_SPEED, LAND_TILES, current_at

TILE = 21
PAINT_PIXEL = 3
FINE = TILE // PAINT_PIXEL
FONT_DIR = Path(__file__).with_name("assets") / "fonts"
BAYER = (0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5)


@dataclass(frozen=True)
class Terrain:
    name: str
    ramp: tuple  # five colours, shadow to highlight
    height: int  # rough elevation, 0-255
    rough: int  # how broken the surface is
    reef: bool = True  # warm, dry coasts grow fringing coral


TERRAIN = {
    ".": Terrain("sand", ((182, 134, 84), (206, 162, 106), (224, 188, 130), (238, 207, 154), (248, 225, 180)), 30, 14),
    ":": Terrain("salt flat", ((178, 160, 126), (196, 180, 146), (210, 196, 164), (220, 208, 180), (230, 220, 196)),
                 12, 3),
    ",": Terrain("scrub", ((156, 126, 80), (184, 154, 100), (206, 178, 120), (224, 197, 142), (238, 214, 164)), 40, 16),
    '"': Terrain("fertile", ((66, 94, 50), (88, 118, 60), (112, 140, 72), (138, 160, 88), (164, 180, 106)), 22, 6),
    "^": Terrain("hills", ((124, 84, 58), (154, 108, 74), (182, 138, 94), (206, 166, 116), (226, 192, 142)), 105, 46),
    "A": Terrain("mountains", ((90, 58, 46), (120, 80, 60), (152, 106, 76), (182, 136, 98), (210, 168, 126)), 165, 70),
    "S": Terrain("steppe", ((98, 110, 64), (124, 134, 76), (150, 156, 92), (176, 176, 110), (198, 194, 130)), 80, 26),
    "T": Terrain("forest", ((32, 60, 40), (44, 80, 48), (60, 100, 58), (80, 120, 68), (102, 138, 80)), 60, 22, False),
    "*": Terrain("snow", ((150, 160, 178), (184, 194, 210), (214, 222, 234), (234, 240, 247), (250, 252, 255)),
                 210, 60, False),
    # The north: ploughed open fields in strips, hedged bocage, heath and moor, fen, chalk downs and pinewood.
    "F": Terrain("field", ((104, 108, 58), (128, 130, 68), (154, 150, 82), (178, 168, 98), (198, 186, 118)),
                 18, 4, False),
    "B": Terrain("bocage", ((44, 72, 42), (64, 94, 52), (86, 116, 62), (110, 136, 74), (134, 156, 90)), 32, 10,
                 False),
    "H": Terrain("heath", ((80, 62, 62), (106, 84, 78), (132, 110, 92), (156, 136, 108), (180, 162, 128)), 95, 30,
                 False),
    "f": Terrain("fen", ((66, 88, 70), (86, 108, 80), (108, 126, 92), (132, 146, 106), (156, 166, 124)), 4, 2,
                 False),
    "D": Terrain("downs", ((94, 122, 68), (118, 146, 82), (144, 168, 98), (170, 188, 116), (196, 206, 142)), 70,
                 14, False),
    "P": Terrain("pinewood", ((24, 44, 36), (34, 58, 44), (46, 74, 52), (62, 90, 60), (82, 106, 70)), 55, 18,
                 False),
}
KINDS = list(TERRAIN)
HEATHER = (122, 82, 110)
def chart_point(position):
    return round(position.x * TILE), round(position.y * TILE)


class Camera:
    """The part of the painted chart in view, following the ship across the world."""

    FOLLOW = 3.0  # how quickly the view catches up, per second

    def __init__(self, world_size, view_size, bounds):
        self.bounds_deg = bounds  # west, south, east and north edges of the whole chart
        self.world = Vector2(world_size)
        self.view = Vector2(view_size)
        self.origin = Vector2()

    def target(self, position):
        goal = Vector2(chart_point(position)) - self.view / 2
        return Vector2(max(0.0, min(self.world.x - self.view.x, goal.x)),
                       max(0.0, min(self.world.y - self.view.y, goal.y)))

    def follow(self, position, seconds=None):
        """Ease toward centring position; with no time given, jump straight there."""
        goal = self.target(position)
        if seconds is None:
            self.origin = goal
        else:
            self.origin += (goal - self.origin) * min(1.0, seconds * self.FOLLOW)

    @property
    def offset(self):
        # Whole art pixels, so the chart's pixel grid never shimmers as the view slides.
        return (round(self.origin.x / PAINT_PIXEL) * PAINT_PIXEL, round(self.origin.y / PAINT_PIXEL) * PAINT_PIXEL)

    def to_view(self, point):
        x, y = self.offset
        return point[0] - x, point[1] - y

    def visible(self, point, margin=0):
        x, y = self.to_view(point)
        return -margin <= x < self.view.x + margin and -margin <= y < self.view.y + margin

    def bounds(self):
        """West, south, east and north edges of the view, in degrees."""
        west, south, east, north = self.bounds_deg
        x, y = self.offset
        lon = lambda px: west + px / self.world.x * (east - west)
        lat = lambda py: north - py / self.world.y * (north - south)
        return lon(x), lat(y + self.view.y), lon(x + self.view.x), lat(y)


def mix(first, second, amount):
    return tuple(round(a + (b - a) * amount) for a, b in zip(first, second))


def lonlat_point(longitude, latitude, size, bounds):
    west, south, east, north = bounds
    return ((longitude - west) / (east - west) * size[0], (north - latitude) / (north - south) * size[1])


# ---------------------------------------------------------------- fields

def tile_field(rows, value):
    width, height = len(rows[0]), len(rows)
    small = pygame.Surface((width, height))
    for y, row in enumerate(rows):
        for x, tile in enumerate(row):
            v = value(tile)
            small.set_at((x, y), (v, v, v))
    return small


def enlarge(small, size, blur=1):
    # pygame's smoothscale interpolates in C.
    if blur > 1:
        small = pygame.transform.smoothscale(small, (max(2, small.get_width() // blur),
                                                     max(2, small.get_height() // blur)))
    return numpy.frombuffer(pygame.image.tobytes(pygame.transform.smoothscale(small, size), "RGB")[0::3], numpy.uint8)


def noise(size, cells, seed):
    """Value noise in 0..255, one byte per art pixel: random bytes on a grid of cells, smoothed up to size.
    The bytes are Random(seed).randrange(256), drawn in one go from the same Mersenne Twister, which numpy
    takes over from Random's state."""
    width, height = max(2, size[0] // cells), max(2, size[1] // cells)
    twister = numpy.random.MT19937()
    state = Random(seed).getstate()[1]
    twister.state = {"bit_generator": "MT19937", "state": {"key": numpy.array(state[:-1], dtype=numpy.uint32),
                                                           "pos": state[-1]}}
    # randrange(256) takes nine bits (word >> 23) and draws again when they come to 256 or more.
    wanted, drawn = width * height, numpy.zeros(0, numpy.uint64)
    while len(drawn) < wanted:
        words = twister.random_raw(2 * (wanted - len(drawn)) + 64) >> 23
        drawn = numpy.concatenate((drawn, words[words < 256]))
    values = drawn[:wanted].astype(numpy.uint8).tobytes()
    if cells == 1:
        return numpy.frombuffer(values, numpy.uint8)
    small = pygame.image.frombytes(bytes(numpy.repeat(numpy.frombuffer(values, numpy.uint8), 3)), (width, height),
                                   "RGB")
    return numpy.frombuffer(pygame.image.tobytes(pygame.transform.smoothscale(small, size), "RGB")[0::3], numpy.uint8)


# ---------------------------------------------------------------- painting

@dataclass
class Painted:
    surface: pygame.Surface  # final chart at screen scale
    kinds: bytearray  # 0 for water, else 1 + index into KINDS, per art pixel
    water_band: bytearray  # 0 open sea ... 4 reef, per art pixel; 255 on land
    size: tuple


def cache_dir():
    """Where painted charts are kept between runs: AGAINST_THE_CURRENT_CACHE if set, else the user's cache
    folder (~/.cache on Linux, %LOCALAPPDATA% on Windows, ~/Library/Caches on a Mac)."""
    if os.environ.get("AGAINST_THE_CURRENT_CACHE"):
        return Path(os.environ["AGAINST_THE_CURRENT_CACHE"])
    if sys.platform == "win32":
        base = Path(os.environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Caches"
    else:
        base = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache")
    return base / "against-the-current" / "charts"


def painter():
    """What identifies the painter's code: its source, or in a packaged game, which carries none, the version."""
    try:
        return Path(__file__).read_bytes()
    except OSError:
        return __version__.encode()


def chart_key(chart):
    """A digest of everything a chart's painting depends on: its tiles, its sea's colours and towns, and the
    painter's own code. Change any of them and the cached painting is no longer used."""
    sea = chart.sea
    digest = hashlib.sha1()
    for part in ("\n".join(chart.rows), sea.key, repr(sorted(sea.water.items())), sea.warm,
                 repr([(port.name, port.x, port.y, sea.port(port.name).town) for port in chart.ports]),
                 painter()):
        digest.update(part if isinstance(part, bytes) else str(part).encode())
        digest.update(b"\0")
    return f"{sea.key}-{digest.hexdigest()[:16]}"


def load_painting(chart):
    """The chart's painting at art scale, with its kinds and water bands, from the cache; None if it isn't there
    or can't be read."""
    folder, key = cache_dir(), chart_key(chart)
    try:
        paint = pygame.image.load(str(folder / f"{key}.png"))
        data = zlib.decompress((folder / f"{key}.bin").read_bytes())
    except (OSError, pygame.error, zlib.error):
        return None
    size = paint.get_size()
    count = size[0] * size[1]
    if len(data) != 2 * count:
        return None
    return paint, bytearray(data[:count]), bytearray(data[count:])


def save_painting(chart, paint, kinds, water_band):
    """Keep a chart's painting for the next run. A cache that can't be written is only slower, never an error."""
    folder, key = cache_dir(), chart_key(chart)
    try:
        folder.mkdir(parents=True, exist_ok=True)
        for old in folder.glob(f"{chart.sea.key}-*"):  # an older painting of this sea is stale now
            if not old.name.startswith(key):
                old.unlink()
        pygame.image.save(paint, str(folder / f"{key}.png"))
        (folder / f"{key}.bin").write_bytes(zlib.compress(bytes(kinds) + bytes(water_band), 6))
    except (OSError, pygame.error):
        pass


def paint_chart(chart, fonts=None, cache=True):
    """The chart painted, at screen scale, with its labels. The painting is kept on disk (cache_dir), so a sea
    painted once comes up at once on later runs; cache=False paints it afresh and leaves the cache alone."""
    cached = load_painting(chart) if cache else None
    if cached:
        paint, kinds, water_band = cached
    else:
        paint, kinds, water_band = paint_art(chart)
        if cache:
            save_painting(chart, paint, kinds, water_band)
    width, height = paint.get_size()
    surface = pygame.transform.scale(paint, (width * PAINT_PIXEL, height * PAINT_PIXEL))
    if fonts:
        draw_labels(surface, fonts, chart.sea.labels, chart.sea.bounds)
    return Painted(surface, kinds, water_band, (width, height))


def paint_art(chart):
    """Paint a chart at art scale: (the painting, each pixel's kind, each water pixel's band)."""
    sea = chart.sea
    deep, flat, detail, surf, beach = (sea.water[key] for key in ("deep", "flat", "detail", "surf", "beach"))
    rows = chart.rows
    width, height = len(rows[0]) * FINE, len(rows) * FINE
    size = (width, height)
    is_land = lambda tile: tile in LAND_TILES
    land_small = tile_field(rows, lambda tile: 255 if is_land(tile) else 0)
    near = enlarge(land_small, size)
    middle = enlarge(land_small, size, blur=3)
    far = enlarge(land_small, size, blur=9)
    banks = enlarge(tile_field(rows, lambda tile: 255 if tile == "%" else 0), size)
    if sea.warm:
        reefy = enlarge(tile_field(rows, lambda tile: 0 if tile in TERRAIN and not TERRAIN[tile].reef else 255),
                        size, 2)
    else:
        reefy = bytes(width * height)  # no coral in cold seas
    heights = enlarge(tile_field(rows, lambda tile: TERRAIN[tile].height if tile in TERRAIN else 0), size)
    roughness = enlarge(tile_field(rows, lambda tile: TERRAIN[tile].rough if tile in TERRAIN else 0), size)
    coarse, medium, fine = noise(size, FINE + 4, 1), noise(size, 3, 2), noise(size, 1, 3)
    warp_x, warp_y = noise(size, 5, 4), noise(size, 5, 5)

    # Every art pixel at once, as numpy arrays in reading order; the sums run in the same order as they would
    # pixel by pixel, so the painting comes out the same to the last bit.
    count = width * height
    near, middle, far, banks, reefy, heights, roughness, coarse, medium, fine, warp_x, warp_y = (
        numpy.frombuffer(field, numpy.uint8).astype(numpy.int64) if not isinstance(field, numpy.ndarray)
        else field.astype(numpy.int64)
        for field in (near, middle, far, banks, reefy, heights, roughness, coarse, medium, fine, warp_x, warp_y))
    ys, xs = numpy.divmod(numpy.arange(count), width)
    landness = near + (medium - 128) * 0.30 + (coarse - 128) * 0.22
    land = landness > 128

    # Look up the tile through a gentle warp so terrain borders wander like real ground.
    grid = numpy.array([[KINDS.index(tile) if tile in TERRAIN else -1 for tile in row] for row in rows])
    tx = numpy.trunc(xs / FINE + (warp_x - 128) / 290).astype(numpy.int64)
    ty = numpy.trunc(ys / FINE + (warp_y - 128) / 290).astype(numpy.int64)
    inside = (tx >= 0) & (tx < grid.shape[1]) & (ty >= 0) & (ty < grid.shape[0])
    sand = KINDS.index(".")
    kind = numpy.where(inside, grid[numpy.clip(ty, 0, grid.shape[0] - 1), numpy.clip(tx, 0, grid.shape[1] - 1)],
                       sand)
    own = grid[ys // FINE, xs // FINE]
    kind = numpy.where(kind >= 0, kind, numpy.where(own >= 0, own, sand))
    kinds_array = numpy.where(land, kind + 1, 0)
    elevation = numpy.where(land, heights + roughness * (coarse - 128) / 42 + roughness * (medium - 128) / 260, 0.0)

    threshold = (numpy.array(BAYER)[(ys & 3) * 4 + (xs & 3)] + 0.5) / 16
    pixels = numpy.zeros((count, 3), numpy.uint8)

    # Land: beaches on low shores, else the ground's ramp, lit from the north-west and patterned.
    height_of = numpy.array([TERRAIN[key].height for key in KINDS])
    ramps = numpy.array([TERRAIN[key].ramp for key in KINDS], numpy.uint8)
    names = [TERRAIN[key].name for key in KINDS]
    beachy = land & (landness < 146) & (height_of[kind] < 150)
    se = elevation[numpy.minimum(numpy.arange(count) + width + 1, count - 1)]
    nw = elevation[numpy.maximum(numpy.arange(count) - width - 1, 0)]
    lit = (se - nw) / 7 + (fine - 128) / 520
    nudge = numpy.zeros(count)
    field, bocage, downs = (kind == names.index(name) for name in ("field", "bocage", "downs"))
    block = (xs // 12) * 7 + (ys // 9) * 13
    along = numpy.where(block % 3 != 0, xs, ys)
    nudge = numpy.where(field, numpy.where((along // 2) % 2 != 0, 0.55, -0.15), nudge)
    wobble = (warp_x - 128) // 48
    hedge = ((xs + wobble) % 10 == 0) | ((ys - wobble) % 8 == 0)
    nudge = numpy.where(bocage, numpy.where(hedge, -1.6, numpy.where(medium > 140, 0.2, 0.0)), nudge)
    nudge = numpy.where(downs, numpy.where(fine > 200, 0.3, 0.0), nudge)
    step = 2 + lit + threshold - 0.5 + nudge
    shade = numpy.clip(numpy.trunc(step + 0.5), 0, 4).astype(numpy.int64)
    ground = ramps[kind, shade]
    fen = (kind == names.index("fen")) & (fine > 196) & (medium > 150)
    ground[fen] = deep[3]
    heath = (kind == names.index("heath")) & (fine > 214) & ~fen
    ground[heath] = HEATHER
    beach_colour = numpy.where((fine > 150)[:, None], numpy.array(beach[1], numpy.uint8),
                               numpy.array(beach[0], numpy.uint8))
    pixels[land] = numpy.where(beachy[:, None], beach_colour, ground)[land]

    # Water: reefs and surf, charted banks with ragged edges, else depth in dithered bands.
    reef = reefy > 128
    bank = banks.astype(numpy.float64)
    ragged = bank > 12  # ragged edges and coral heads, only around charted banks
    bank = numpy.where(ragged, bank + ((medium - 128) * 0.9 + (coarse - 128) * 0.6 + (fine - 128) * 0.15)
                       * numpy.minimum(1, bank / 90), bank)
    depth = 0.62 * middle + 0.38 * far + (coarse - 128) * 0.25 + numpy.maximum(0, landness - 40) * 1.4
    depth_band = numpy.clip(numpy.trunc(depth / 255 * 5.2 + threshold - 0.5), 0, 3).astype(numpy.int64)
    colour = lambda c: numpy.broadcast_to(numpy.array(c, numpy.uint8), (count, 3))
    choose = lambda test, a, b: numpy.where(test[:, None], a, b)
    flat_of = lambda test: choose(test, colour(flat[1]), colour(flat[0]))
    cases = [
        (reef & (landness > 104), flat_of(fine > 168), 4),
        (reef & (landness > 93), choose(fine > 70, colour(surf), colour(flat[0])), 4),
        (bank > 120, choose(fine > 222, colour(detail), flat_of((fine + medium) > 300)), 4),
        (bank > 100, choose(fine > 120, colour(surf), colour(deep[3])), 3),
    ]
    water_colour = numpy.array(deep, numpy.uint8)[depth_band]
    band = depth_band.copy()
    for test, shade_colour, value in reversed(cases):
        water_colour = choose(test, shade_colour, water_colour)
        band = numpy.where(test, value, band)
    sea_pixels = ~land
    pixels[sea_pixels] = water_colour[sea_pixels]
    water_band = bytearray(numpy.where(land, 255, band).astype(numpy.uint8).tobytes())
    kinds = bytearray(kinds_array.astype(numpy.uint8).tobytes())
    landness, elevation = landness.tolist(), elevation.tolist()
    pixels = pixels.tobytes()

    paint = pygame.image.frombytes(bytes(pixels), size, "RGB")
    random = Random(41)
    paint_props(paint, kinds, landness, elevation, size, random, sea.warm)
    for port in chart.ports:
        paint_town(paint, landness, size, port, sea.port(port.name).town, sea.warm, random)
    return paint, kinds, water_band


def texture(name, x, y, i, fine, medium, warp):
    """A nudge to a land pixel's shade that draws the ground's pattern: field strips, hedgerows."""
    if name == "field":
        # Open fields ploughed in strips, each furlong turned its own way.
        block = (x // 12) * 7 + (y // 9) * 13
        along = x if block % 3 else y
        return 0.55 if (along // 2) % 2 else -0.15
    if name == "bocage":
        wobble = (warp[i] - 128) // 48
        if (x + wobble) % 10 == 0 or (y - wobble) % 8 == 0:
            return -1.6  # a hedgerow
        return 0.2 if medium[i] > 140 else 0.0
    if name == "downs":
        return 0.3 if fine[i] > 200 else 0.0
    return 0.0


# ---------------------------------------------------------------- props

def make_peak(width, height, ramp, random, snowcap=False):
    sprite = pygame.Surface((width + 2, height + 2), pygame.SRCALPHA)
    apex = width // 2 + random.randint(-1, 1)
    left = [(0, height), (apex, 0)]
    right = [(apex, 0), (width, height)]
    # A jagged shoulder on each side keeps the peaks from looking like stamps.
    shoulder = (apex // 2, height // 2 + random.randint(-1, 1))
    pygame.draw.polygon(sprite, ramp[3], (left[0], shoulder, (apex, 0), (apex, height)))
    pygame.draw.polygon(sprite, ramp[1], ((apex, 0), (width, height), (apex, height)))
    pygame.draw.line(sprite, ramp[4], (apex, 0), shoulder)
    for _ in range(max(1, width // 4)):
        gx = random.randint(apex + 1, max(apex + 1, width - 2))
        gy = random.randint(height // 2, height - 1)
        sprite.set_at((gx, gy), ramp[0])
    if snowcap:
        pygame.draw.polygon(sprite, (244, 246, 250), ((apex, 0), (apex - 2, 2), (apex + 2, 2)))
    pygame.draw.line(sprite, ramp[0], (0, height), (width, height))
    return sprite


def make_mound(width, height, ramp):
    sprite = pygame.Surface((width + 1, height + 1), pygame.SRCALPHA)
    pygame.draw.ellipse(sprite, ramp[1], (0, 0, width, height * 2))
    pygame.draw.ellipse(sprite, ramp[3], (0, 0, width - 2, height * 2 - 1))
    sprite.fill((0, 0, 0, 0), (0, height, width + 1, height + 1))
    pygame.draw.line(sprite, ramp[0], (1, height - 1), (width - 1, height - 1))
    return sprite


def paint_tree(surface, x, y, kind):
    if kind == "acacia":
        # Flat-topped thorn tree: a dark canopy, a lit crown and a shadow to the south-east.
        surface.set_at((x + 1, y + 2), (150, 118, 76))
        surface.fill((92, 98, 56), (x - 1, y, 4, 1))
        surface.fill((70, 80, 46), (x - 1, y + 1, 4, 1))
        surface.set_at((x, y), (124, 128, 72))
        surface.set_at((x + 1, y + 1), (60, 66, 40))
    elif kind == "palm":
        surface.set_at((x, y + 1), (110, 80, 52))
        surface.set_at((x, y + 2), (96, 70, 46))
        for dx, dy, color in ((-1, 0, (70, 110, 56)), (1, 0, (70, 110, 56)), (0, -1, (96, 138, 66)),
                              (-2, 1, (52, 88, 46)), (2, 1, (52, 88, 46)), (0, 0, (84, 124, 60))):
            surface.set_at((x + dx, y + dy), color)
    elif kind == "broadleaf":
        pygame.draw.circle(surface, (36, 66, 42), (x, y), 2)
        surface.set_at((x - 1, y - 1), (90, 126, 72))
        surface.set_at((x + 1, y + 2), (26, 44, 32))
    elif kind == "pine":
        # A dark cone with a lit western edge and a short trunk.
        surface.set_at((x, y + 2), (70, 52, 38))
        for row, half in enumerate((0, 0, 1, 1, 2)):
            surface.fill((28, 50, 40), (x - half, y - 3 + row, half * 2 + 1, 1))
            surface.set_at((x - half, y - 3 + row), (60, 90, 62))
    elif kind == "reed":
        surface.set_at((x, y), (150, 140, 90))
        surface.set_at((x, y + 1), (96, 108, 70))
        surface.set_at((x + 2, y + 1), (150, 140, 90))
        surface.set_at((x + 2, y + 2), (96, 108, 70))


def paint_props(surface, kinds, landness, elevation, size, random, warm=True):
    width, height = size
    sprites = []
    mountain, hills = TERRAIN["A"].ramp, TERRAIN["^"].ramp
    peaks = [make_peak(random.randint(9, 17), random.randint(6, 11), mountain, random) for _ in range(12)]
    snowy = [make_peak(random.randint(10, 15), random.randint(7, 10), TERRAIN["*"].ramp, random, True)
             for _ in range(4)]
    mounds = [make_mound(random.randint(6, 9), random.randint(3, 4), hills) for _ in range(5)]
    green_mounds = [make_mound(random.randint(6, 9), random.randint(3, 4), TERRAIN["S"].ramp) for _ in range(4)]
    downs = [make_mound(random.randint(8, 12), random.randint(3, 4), TERRAIN["D"].ramp) for _ in range(4)]
    moors = [make_mound(random.randint(6, 10), random.randint(3, 4), TERRAIN["H"].ramp) for _ in range(4)]
    for gy in range(0, height, 5):
        for gx in range(0, width, 7):
            x = gx + random.randint(0, 6)
            y = gy + random.randint(0, 4)
            if not (0 <= x < width and 0 <= y < height):
                continue
            i = y * width + x
            if not kinds[i] or landness[i] < 175:
                continue
            kind = KINDS[kinds[i] - 1]
            roll = random.random()
            if kind == "A" and roll < 0.30 and elevation[i] > 150:
                sprites.append((y, x, random.choice(peaks)))
            elif kind == "*" and roll < 0.42:
                sprites.append((y, x, random.choice(snowy)))
            elif kind == "^" and roll < 0.10 and elevation[i] > 95:
                sprites.append((y, x, random.choice(mounds)))
            elif kind == "S" and roll < 0.12:
                sprites.append((y, x, random.choice(green_mounds)))
            elif kind in (",", "S") and roll < 0.30:
                sprites.append((y, x, "acacia"))
            elif kind == '"' and roll < 0.75:
                sprites.append((y, x, "palm"))
            elif kind == "T" and roll < 0.9:
                sprites.append((y, x, "broadleaf"))
            elif kind == "." and roll < 0.025 and warm:
                sprites.append((y, x, "acacia"))
            elif kind == "P" and roll < 0.85:
                sprites.append((y, x, "pine"))
            elif kind == "B" and roll < 0.22:
                sprites.append((y, x, "broadleaf"))
            elif kind == "F" and roll < 0.03:
                sprites.append((y, x, "broadleaf"))
            elif kind == "D" and roll < 0.10:
                sprites.append((y, x, random.choice(downs)))
            elif kind == "H" and roll < 0.09 and elevation[i] > 85:
                sprites.append((y, x, random.choice(moors)))
            elif kind == "f" and roll < 0.25:
                sprites.append((y, x, "reed"))
    for y, x, sprite in sorted(sprites, key=lambda item: item[0]):
        if isinstance(sprite, str):
            paint_tree(surface, x, y, sprite)
        else:
            surface.blit(sprite, (x - sprite.get_width() // 2, y - sprite.get_height() + 1))


def paint_town(surface, landness, size, port, town, warm, random):
    width, height = size
    dock = Vector2(port.position) * FINE
    best = None
    for dy in range(-24, 25):
        for dx in range(-24, 25):
            x, y = int(dock.x) + dx, int(dock.y) + dy
            if 0 <= x < width and 0 <= y < height and landness[y * width + x] > 140:
                distance = dx * dx + dy * dy
                if best is None or distance < best[0]:
                    best = (distance, Vector2(x, y))
    if best is None:
        return
    shore = best[1]
    inland = (shore - dock).normalize()
    radius = town.radius
    roof, wall, wood = town.colours
    center = shore + inland * (radius * 0.75)
    houses = []
    for _ in range(radius * 5):
        offset = Vector2(random.uniform(-radius, radius), random.uniform(-radius, radius) * 0.8)
        spot = center + offset
        x, y = int(spot.x), int(spot.y)
        if offset.length() > radius or not (2 <= x < width - 8 and 6 <= y < height - 2):
            continue
        if landness[y * width + x] < 150:
            continue
        if any(abs(x - hx) < 5 and abs(y - hy) < 4 for hx, hy, _, _, _ in houses):
            continue
        houses.append((x, y, random.randint(3, 6), random.randint(2, 3), random.randint(2, 4)))
    # A ring of palms and gardens, or orchards and hedged closes, behind the houses.
    for _ in range(radius * 2):
        spot = center + Vector2(radius + 2, 0).rotate(random.uniform(0, 360)) * random.uniform(0.8, 1.15)
        x, y = int(spot.x), int(spot.y)
        if 0 <= x < width and 0 <= y < height and landness[y * width + x] > 150:
            paint_tree(surface, x, y, "palm" if warm else "broadleaf")
    for x, y, w, d, h in sorted(houses, key=lambda house: house[1]):
        if town.houses == "gabled":
            paint_gabled_house(surface, x, y, w, h, roof, wall, wood)
            continue
        # Coral-stone houses: a flat lime roof, a shaded south wall and dark windows.
        surface.fill((60, 46, 38), (x + 1, y - h + 1, w + 1, d + h))
        surface.fill(wall, (x, y - h + d, w, h))
        surface.fill(roof, (x, y - h, w, d))
        pygame.draw.line(surface, mix(roof, (255, 255, 255), 0.35), (x, y - h), (x + w - 1, y - h))
        for wx in range(x + 1, x + w - 1, 2):
            surface.set_at((wx, y - h + d + 1), (70, 52, 42))
        if w >= 5 and random.random() < 0.5:
            surface.fill(wood, (x + 1, y - h + d, w - 2, 1))
    if town.tower and houses:
        x, y = int(center.x), int(center.y) - 2
        if town.tower == "minaret":
            surface.fill((60, 46, 38), (x + 1, y - 10, 3, 11))
            surface.fill(wall, (x, y - 10, 2, 10))
            surface.fill(roof, (x - 1, y - 7, 4, 1))
            surface.fill(roof, (x, y - 12, 2, 2))
            surface.set_at((x, y - 13), (210, 170, 96))
        else:
            # A church: a stone tower under a tall lead-grey spire.
            stone, lead = (196, 186, 164), (92, 98, 108)
            surface.fill((50, 42, 38), (x + 1, y - 8, 4, 9))
            surface.fill(stone, (x - 1, y - 8, 4, 9))
            surface.set_at((x, y - 5), (50, 42, 38))
            for row in range(7):
                half = 2 - row // 3
                surface.fill(lead, (x - 1 + (2 - half), y - 9 - row, half * 2, 1))
            surface.set_at((x, y - 16), (216, 182, 96))
    # The jetty: planks on posts from the shore out to the anchorage.
    steps = max(1, int(shore.distance_to(dock)))
    for step in range(steps + 1):
        point = shore.lerp(dock, step / steps)
        surface.fill((152, 112, 72), (int(point.x), int(point.y), 2, 2))
        if step % 3 == 0:
            surface.set_at((int(point.x), int(point.y) + 2), (70, 50, 36))


def paint_gabled_house(surface, x, y, w, h, roof, wall, wood):
    """A northern house: a steep tiled or thatched gable over plastered or brick walls with dark timbers."""
    top = y - h
    surface.fill((44, 36, 32), (x + 1, top - 1, w + 1, h + 4))
    surface.fill(wall, (x, top + 2, w, h))
    for wx in range(x, x + w, 3):
        surface.fill(wood, (wx, top + 2, 1, h))
    surface.set_at((x + w // 2, y + 1), (52, 40, 34))
    # The roof: a ridge and two slopes, lit on the north-west.
    for row in range(3):
        surface.fill(roof, (x - (row > 0), top - 1 + row, w + 2 * (row > 0), 1))
    pygame.draw.line(surface, mix(roof, (255, 236, 210), 0.3), (x, top - 1), (x + w - 1, top - 1))
    pygame.draw.line(surface, mix(roof, (0, 0, 0), 0.3), (x, top + 1), (x + w, top + 1))


def draw_labels(surface, fonts, labels, bounds):
    size = surface.get_size()
    for longitude, latitude, text, style in labels:
        font = fonts[style]
        color = {"sea": (176, 208, 216), "land": (92, 58, 38), "small": (18, 52, 64)}[style]
        spaced = "\u2009".join(text) if style == "sea" else text
        image = font.render(spaced, True, color)
        point = lonlat_point(longitude, latitude, size, bounds)
        if style in ("land", "small"):
            glow = font.render(spaced, True, (236, 214, 170) if style == "land" else (150, 222, 206))
            for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
                surface.blit(glow, glow.get_rect(center=(point[0] + dx, point[1] + dy)))
        surface.blit(image, image.get_rect(center=point))


# ---------------------------------------------------------------- moving water

def crest_frames():
    frames = []
    for strength in (0.35, 0.7, 1.0):
        frame = pygame.Surface((5 * PAINT_PIXEL, 2 * PAINT_PIXEL), pygame.SRCALPHA)
        color = (170, 214, 226, round(255 * strength))
        shadow = (14, 40, 64, round(120 * strength))
        for x, y in ((0, 1), (1, 0), (2, 0), (3, 0), (4, 1)):
            frame.fill(color, (x * PAINT_PIXEL, y * PAINT_PIXEL, PAINT_PIXEL, PAINT_PIXEL))
        frame.fill(shadow, (PAINT_PIXEL, PAINT_PIXEL, 3 * PAINT_PIXEL, PAINT_PIXEL))
        frames.append(frame)
    return frames


WATER_CELL = 240  # painted pixels along a side of the cells moving water is filed under


class WaterMotion:
    """Wave crests that come and go on open water, and foam that shows the current when read."""

    def __init__(self, chart, blocks):
        self.frames = crest_frames()
        self.waves = None
        self.art = None
        self.blocks = blocks
        self.by_block = {}  # (bx, by) -> (crests, surf), worked out when the block is first in view
        self.crest_columns = {}  # (bx, by) -> the block's crests as four numpy rows: x, y, phase, speed
        random = Random(53)
        self.foam = []
        cols, rows = chart.size
        for y in range(1, rows, 2):
            for x in range(1, cols, 2):
                point = Vector2(x + random.uniform(-0.65, 0.65), y + random.uniform(-0.65, 0.65))
                if not chart.is_navigable(point):
                    continue
                current = current_at(point, chart.sea.currents)
                if current.length() < CALM_CURRENT_SPEED or random.random() < 0.17:
                    continue
                direction = current.normalize()
                if chart.can_sail_between(point - direction * 1.5, point + direction * 1.0):
                    self.foam.append((point, current, direction, random.random()))

    def water_of(self, bx, by):
        """A block's wave crests and surf, in chart pixels: crests on a grid of 9 x 6 art pixels over open
        water, nudged by a hash of their place; surf flecks on reef flats away from the shore."""
        key = (bx, by)
        if key not in self.by_block:
            from chart_blocks import BLOCK_ART, hashed, unit_hash
            from chart_blocks import world_origin
            _, kinds, bands = self.blocks.block(bx, by)
            ox, oy = world_origin(self.blocks.chart)
            x0, y0 = bx * BLOCK_ART, by * BLOCK_ART
            gx0, gy0 = x0 + ox * FINE, y0 + oy * FINE
            crests = []
            for gy in (() if self.waves else range(gy0 - gy0 % 6, gy0 + BLOCK_ART, 6)):
                for gx in range(gx0 - gx0 % 9, gx0 + BLOCK_ART, 9):
                    h = int(hashed(gx, gy, 21))
                    x, y = gx + (h % 7) - 3 - gx0, gy + ((h >> 8) % 5) - 2 - gy0
                    if 0 <= x < BLOCK_ART - 4 and 0 <= y < BLOCK_ART and bands[y, x] <= 2 and bands[y, x + 4] <= 2:
                        crests.append(((x + x0) * PAINT_PIXEL, (y + y0) * PAINT_PIXEL,
                                       ((h >> 16) % 628) / 100, 0.6 + ((h >> 26) % 50) / 100))
            surf = []
            reef = bands == 4
            if reef.any():
                gy, gx = numpy.mgrid[gy0:gy0 + BLOCK_ART, gx0:gx0 + BLOCK_ART]
                chance = unit_hash(gx, gy, 22)
                padded = numpy.pad(kinds, 2)
                near_land = ((padded[:-4, 2:-2] > 0) | (padded[4:, 2:-2] > 0) | (padded[2:-2, :-4] > 0)
                             | (padded[2:-2, 4:] > 0))
                for y, x in zip(*numpy.nonzero(reef & (chance < 0.05) & ~near_land)):
                    surf.append(((x + x0) * PAINT_PIXEL, (y + y0) * PAINT_PIXEL,
                                 float(unit_hash(gx[y, x], gy[y, x], 23)) * 6.28))
            self.by_block[key] = (crests, surf)
            # The crests again as columns (x, y, phase, speed), so a frame can pick out the ones showing at once.
            self.crest_columns[key] = numpy.array(crests, dtype=float).reshape(-1, 4).T.copy()
        return self.by_block[key]

    def prefetch(self, offset, size):
        """Work out the crests and surf of one block just beyond the view, a block a frame."""
        for key in self.blocks.around(offset, size):
            if key not in self.by_block:
                self.water_of(*key)
                return key
        return None

    def blocks_in_view(self, offset, size, margin):
        from chart_blocks import BLOCK_PIXELS
        ox, oy = offset
        across, down = self.blocks.count
        for by in range(max(0, int(oy - margin) // BLOCK_PIXELS), min(down, int(oy + size[1]) // BLOCK_PIXELS + 1)):
            for bx in range(max(0, int(ox - margin) // BLOCK_PIXELS),
                            min(across, int(ox + size[0]) // BLOCK_PIXELS + 1)):
                yield bx, by

    def in_view(self, which, offset, size, margin):
        for bx, by in self.blocks_in_view(offset, size, margin):
            yield from self.water_of(bx, by)[which]

    def draw_sea(self, surface, elapsed, voyage, offset):
        size = tuple(n//PAINT_PIXEL for n in surface.get_size())
        if self.art is None or self.art.get_size() != size:
            self.art = pygame.Surface(size)
        wind = voyage.wind_mean if voyage.wind_mean is not None else voyage.wind
        self.waves.update(tuple(v//PAINT_PIXEL for v in offset), size, FINE, wind, elapsed)
        self.blocks.draw_water(surface, offset, self.waves, self.art)

    def draw(self, surface, elapsed, raft_position, reading, offset=(0, 0)):
        frames = self.frames
        ox, oy = offset
        width, height = surface.get_size()
        crests = []
        # Each block's crests at once in numpy: those on screen, then those whose swell is up.
        for bx, by in (() if self.waves else self.blocks_in_view(offset, (width, height), 16)):
            self.water_of(bx, by)
            xs, ys, phases, speeds = self.crest_columns[bx, by]
            xs, ys = xs - ox, ys - oy
            seen = (-16 < xs) & (xs < width) & (-8 < ys) & (ys < height)
            if not seen.any():
                continue
            xs, ys = xs[seen], ys[seen]
            swell = numpy.sin(elapsed * speeds[seen] * 1.3 + phases[seen])
            up = swell > 0.35
            steps = numpy.minimum(2, ((swell[up] - 0.35) * 4.6).astype(int)).tolist()
            crests.extend((frames[step], spot) for step, spot in zip(steps, zip(xs[up].tolist(), ys[up].tolist())))
        surface.fblits(crests)
        for x, y, phase in self.in_view(1, offset, (width, height), 0):
            x, y = x - ox, y - oy
            if 0 <= x < width and 0 <= y < height and sin(elapsed * 2.1 + phase) > 0.55:
                surface.fill((226, 244, 236), (x, y, PAINT_PIXEL, PAINT_PIXEL))
        if reading <= 0:
            return
        radius_squared = 8.5 ** 2
        for point, current, direction, offset in self.foam:
            distance_squared = point.distance_squared_to(raft_position)
            if distance_squared >= radius_squared:
                continue
            fade = min(1.0, (radius_squared - distance_squared) / 18, reading * 3)
            progress = (elapsed * 0.48 + offset) % 1
            fade *= 1 - abs(progress * 2 - 1) * 0.52
            color = mix((40, 96, 122), (226, 246, 236), fade)
            head = point + current * ((progress - 0.5) * 2.1)
            length = (0.35 + current.length() * 1.8) * (0.73 + 0.46 * offset)
            across = Vector2(-direction.y, direction.x)
            # Streaks of foam drawn on the pixel grid, thinning toward the tail.
            for step in range(6):
                spot = head - direction * (length * step / 5) + across * (offset - 0.5) * 0.25 * step / 5
                px, py = chart_point(spot)
                px, py = px - ox, py - oy
                size = PAINT_PIXEL if step else PAINT_PIXEL * 2 - 1
                surface.fill(color, (px - px % PAINT_PIXEL, py - py % PAINT_PIXEL, size, size))
