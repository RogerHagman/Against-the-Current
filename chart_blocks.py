"""The chart painted a block at a time, every pixel placed by where it lies in the world.

A chart is cut into square blocks of BLOCK tiles. Each block is painted on its own, and the same
stretch of coast comes out the same in any block and on any chart that shares the grid, because
nothing in the painting is rolled from a seed: the noise that roughens coasts and ground, the warp of
terrain borders, and where trees, peaks and reeds stand are all hashes of the pixel's place on the
world grid (whole art pixels counted from 0 degrees of longitude and latitude). Blurred versions of the
tile grid (the shallows fading off a coast, the ground's height) are averaged over cells aligned to that
same grid, so blocks meet without a seam.

Blocks are kept on disk (terrain.cache_dir) once painted. In play only the blocks around the view are
held in memory (Blocks.draw); the whole-chart view uses a small copy put together once (Blocks.overview).
"""
import zlib
from collections import OrderedDict
from math import ceil, floor

import numpy
import pygame

from sailing import LAND_TILES
from terrain import (BAYER, FINE, HEATHER, KINDS, PAINT_PIXEL, TERRAIN, TILE, cache_dir, chart_key, lonlat_point,
                     make_mound, make_peak, paint_town, paint_tree)

BLOCK = 64  # tiles along a side of a block
BLOCK_ART = BLOCK * FINE  # art pixels along a side
BLOCK_PIXELS = BLOCK * TILE  # screen pixels along a side
MARGIN = 32  # art pixels painted round a block, so props and shading that cross its edge match the next one
KEEP = 30  # blocks held in memory at once (the view and the ring round it take up to about 20)
SAND = KINDS.index(".")


# ---------------------------------------------------------------- the world grid

def world_origin(chart):
    """The chart's north-west corner on the world grid, in whole tiles: its west edge over a tile's width of
    longitude, and its north edge over a tile's height of latitude, counted southward."""
    west, south, east, north = chart.sea.bounds
    cols, rows = chart.size
    lon_step, lat_step = (east - west) / cols, (north - south) / rows
    return round(west / lon_step), round(-north / lat_step)


def hashed(x, y, salt):
    """A well-mixed 64-bit hash of whole numbers x and y (arrays), different for each salt."""
    with numpy.errstate(over="ignore"):
        h = (numpy.asarray(x, numpy.int64).astype(numpy.uint64) * numpy.uint64(0x9E3779B97F4A7C15)
             ^ numpy.asarray(y, numpy.int64).astype(numpy.uint64) * numpy.uint64(0xC2B2AE3D27D4EB4F)
             ^ numpy.uint64((salt * 0x165667B19E3779F9) & 0xFFFFFFFFFFFFFFFF))
        h ^= h >> numpy.uint64(30)
        h *= numpy.uint64(0xBF58476D1CE4E5B9)
        h ^= h >> numpy.uint64(27)
        h *= numpy.uint64(0x94D049BB133111EB)
        h ^= h >> numpy.uint64(31)
    return h


def byte_hash(x, y, salt):
    return (hashed(x, y, salt) >> numpy.uint64(56)).astype(numpy.float64)


def unit_hash(x, y, salt):
    """A hash in 0..1."""
    return (hashed(x, y, salt) >> numpy.uint64(11)).astype(numpy.float64) / float(1 << 53)


def value_noise(gx, gy, cell, salt):
    """Smooth noise in 0..255 at world art pixels gx, gy (2-D arrays): hashed values on a lattice of cell
    pixels, blended bilinearly."""
    if cell == 1:
        return byte_hash(gx, gy, salt)
    lx, ly = numpy.floor_divide(gx, cell), numpy.floor_divide(gy, cell)
    fx, fy = (gx - lx * cell) / cell, (gy - ly * cell) / cell
    a, b = byte_hash(lx, ly, salt), byte_hash(lx + 1, ly, salt)
    c, d = byte_hash(lx, ly + 1, salt), byte_hash(lx + 1, ly + 1, salt)
    return numpy.floor((a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy)


# ---------------------------------------------------------------- tile fields

class TileFields:
    """The chart's tile grid as numbers: land, banks, coral, ground height and roughness, and the kind of
    ground, for sampling at any art pixel. Tiles beyond the edge repeat the edge."""

    def __init__(self, chart):
        rows = chart.rows
        self.cols, self.rows = chart.size
        grid = numpy.array([list(row) for row in rows])
        land = numpy.isin(grid, list(LAND_TILES))
        self.layers = {
            "land": numpy.where(land, 255.0, 0.0),
            "banks": numpy.where(grid == "%", 255.0, 0.0),
            "reefy": (numpy.where(numpy.vectorize(lambda t: not (t in TERRAIN and not TERRAIN[t].reef))(grid),
                                  255.0, 0.0) if chart.sea.warm else numpy.zeros(grid.shape)),
            "height": numpy.vectorize(lambda t: TERRAIN[t].height if t in TERRAIN else 0)(grid).astype(float),
            "rough": numpy.vectorize(lambda t: TERRAIN[t].rough if t in TERRAIN else 0)(grid).astype(float),
        }
        self.kind = numpy.vectorize(lambda t: KINDS.index(t) if t in TERRAIN else -1)(grid)
        self.origin = world_origin(chart)

    def take(self, layer, ty, tx):
        """Layer values at tile indices (arrays), the edge repeated beyond the chart."""
        return layer[numpy.clip(ty, 0, self.rows - 1), numpy.clip(tx, 0, self.cols - 1)]

    def sample(self, name, px, py, blur=1):
        """A layer blurred over cells of blur tiles (aligned to the world grid) and blended bilinearly to
        art pixels px, py (chart pixels, 2-D arrays)."""
        layer = self.layers[name]
        ox, oy = self.origin
        # The pixel's place in world tiles, then in cells of blur tiles counted from the world's origin.
        ux = ((px + 0.5) / FINE + ox) / blur - 0.5
        uy = ((py + 0.5) / FINE + oy) / blur - 0.5
        cx, cy = numpy.floor(ux).astype(numpy.int64), numpy.floor(uy).astype(numpy.int64)
        fx, fy = ux - cx, uy - cy
        # The cells the window touches, each averaged over its blur x blur tiles.
        x_lo, x_hi, y_lo, y_hi = int(cx.min()), int(cx.max()) + 1, int(cy.min()), int(cy.max()) + 1
        tx = numpy.arange(x_lo * blur, (x_hi + 1) * blur) - ox
        ty = numpy.arange(y_lo * blur, (y_hi + 1) * blur) - oy
        tiles = layer[numpy.clip(ty, 0, self.rows - 1)][:, numpy.clip(tx, 0, self.cols - 1)]
        grid = tiles.reshape(y_hi - y_lo + 1, blur, x_hi - x_lo + 1, blur).mean(axis=(1, 3))

        def cell(x, y):
            return grid[y - y_lo, x - x_lo]

        a, b, c, d = cell(cx, cy), cell(cx + 1, cy), cell(cx, cy + 1), cell(cx + 1, cy + 1)
        return (a * (1 - fx) + b * fx) * (1 - fy) + (c * (1 - fx) + d * fx) * fy


# ---------------------------------------------------------------- painting

class Window:
    """Everything the painter knows about a rectangle of art pixels: (x, y, width, height) on the chart."""

    def __init__(self, fields, sea, x, y, width, height):
        self.x, self.y, self.width, self.height = x, y, width, height
        py, px = numpy.mgrid[y:y + height, x:x + width]
        ox, oy = fields.origin
        gx, gy = px + ox * FINE, py + oy * FINE  # world art pixels
        self.gx, self.gy = gx, gy
        near = fields.sample("land", px, py)
        middle = fields.sample("land", px, py, 3)
        far = fields.sample("land", px, py, 9)
        banks = fields.sample("banks", px, py)
        reefy = fields.sample("reefy", px, py, 2) if sea.warm else numpy.zeros(px.shape)
        heights = fields.sample("height", px, py)
        roughness = fields.sample("rough", px, py)
        coarse = value_noise(gx, gy, FINE + 4, 1)
        medium = value_noise(gx, gy, 3, 2)
        fine = value_noise(gx, gy, 1, 3)
        warp_x, warp_y = value_noise(gx, gy, 5, 4), value_noise(gx, gy, 5, 5)
        self.landness = near + (medium - 128) * 0.30 + (coarse - 128) * 0.22
        land = self.landness > 128
        self.land = land
        # Look up the tile through a gentle warp so terrain borders wander like real ground.
        tx = numpy.floor(px / FINE + (warp_x - 128) / 290).astype(numpy.int64)
        ty = numpy.floor(py / FINE + (warp_y - 128) / 290).astype(numpy.int64)
        kind = fields.take(fields.kind, ty, tx)
        own = fields.take(fields.kind, py // FINE, px // FINE)
        kind = numpy.where(kind >= 0, kind, numpy.where(own >= 0, own, SAND))
        self.kind = kind
        self.kinds = numpy.where(land, kind + 1, 0).astype(numpy.uint8)
        self.elevation = numpy.where(land, heights + roughness * (coarse - 128) / 42
                                     + roughness * (medium - 128) / 260, 0.0)
        self.near, self.middle, self.far, self.banks, self.reefy = near, middle, far, banks, reefy
        self.coarse, self.medium, self.fine, self.warp = coarse, medium, fine, warp_x
        self.px, self.py = px, py

    def at(self, x, y):
        """Index into the window's arrays for chart pixel x, y, or None outside it."""
        if self.x <= x < self.x + self.width and self.y <= y < self.y + self.height:
            return y - self.y, x - self.x
        return None


def colours(window, sea):
    """The window's pixels (height, width, 3) and water bands (255 on land)."""
    deep, flat, detail, surf, beach = (sea.water[key] for key in ("deep", "flat", "detail", "surf", "beach"))
    w = window
    shape = w.landness.shape
    xs, ys = w.gx, w.gy
    threshold = (numpy.array(BAYER)[(ys & 3) * 4 + (xs & 3)] + 0.5) / 16
    fine, medium, coarse = w.fine, w.medium, w.coarse
    kind, land, landness = w.kind, w.land, w.landness

    height_of = numpy.array([TERRAIN[key].height for key in KINDS])
    ramps = numpy.array([TERRAIN[key].ramp for key in KINDS], numpy.uint8)
    names = [TERRAIN[key].name for key in KINDS]
    beachy = land & (landness < 146) & (height_of[kind] < 150)
    elevation = w.elevation
    se = numpy.pad(elevation, 1, mode="edge")[2:, 2:]
    nw = numpy.pad(elevation, 1, mode="edge")[:-2, :-2]
    lit = (se - nw) / 7 + (fine - 128) / 520
    nudge = numpy.zeros(shape)
    field, bocage, downs = (kind == names.index(name) for name in ("field", "bocage", "downs"))
    block = (xs // 12) * 7 + (ys // 9) * 13
    along = numpy.where(block % 3 != 0, xs, ys)
    nudge = numpy.where(field, numpy.where((along // 2) % 2 != 0, 0.55, -0.15), nudge)
    wobble = (w.warp.astype(numpy.int64) - 128) // 48
    hedge = ((xs + wobble) % 10 == 0) | ((ys - wobble) % 8 == 0)
    nudge = numpy.where(bocage, numpy.where(hedge, -1.6, numpy.where(medium > 140, 0.2, 0.0)), nudge)
    nudge = numpy.where(downs, numpy.where(fine > 200, 0.3, 0.0), nudge)
    step = 2 + lit + threshold - 0.5 + nudge
    shade = numpy.clip(numpy.floor(step + 0.5), 0, 4).astype(numpy.int64)
    pixels = ramps[kind, shade]
    fen = (kind == names.index("fen")) & (fine > 196) & (medium > 150)
    pixels[fen] = deep[3]
    heath = (kind == names.index("heath")) & (fine > 214) & ~fen
    pixels[heath] = HEATHER
    pixels[beachy & (fine > 150)] = beach[1]
    pixels[beachy & (fine <= 150)] = beach[0]

    reef = w.reefy > 128
    bank = w.banks
    bank = numpy.where(bank > 12, bank + ((medium - 128) * 0.9 + (coarse - 128) * 0.6 + (fine - 128) * 0.15)
                       * numpy.minimum(1, bank / 90), bank)
    depth = 0.62 * w.middle + 0.38 * w.far + (coarse - 128) * 0.25 + numpy.maximum(0, landness - 40) * 1.4
    band = numpy.clip(numpy.floor(depth / 255 * 5.2 + threshold - 0.5), 0, 3).astype(numpy.int64)
    water = numpy.array(deep, numpy.uint8)[band]
    cases = [
        (reef & (landness > 104), numpy.where((fine > 168)[..., None], flat[1], flat[0]), 4),
        (reef & (landness > 93), numpy.where((fine > 70)[..., None], surf, flat[0]), 4),
        (bank > 120, numpy.where((fine > 222)[..., None], detail,
                                 numpy.where(((fine + medium) > 300)[..., None], flat[1], flat[0])), 4),
        (bank > 100, numpy.where((fine > 120)[..., None], surf, deep[3]), 3),
    ]
    for test, colour, value in reversed(cases):
        water = numpy.where(test[..., None], colour, water)
        band = numpy.where(test, value, band)
    pixels = numpy.where(land[..., None], pixels, water).astype(numpy.uint8)
    return pixels, numpy.where(land, 255, band).astype(numpy.uint8)


SPRITES = None


def sprites():
    """The peaks and mounds props are stamped from: a fixed set, drawn the same on every run."""
    global SPRITES
    if SPRITES is None:
        from random import Random
        random = Random(41)  # the shapes of the stamps only; where they stand is the world's
        mountain, hills = TERRAIN["A"].ramp, TERRAIN["^"].ramp
        SPRITES = {
            "peaks": [make_peak(random.randint(9, 17), random.randint(6, 11), mountain, random) for _ in range(12)],
            "snowy": [make_peak(random.randint(10, 15), random.randint(7, 10), TERRAIN["*"].ramp, random, True)
                      for _ in range(4)],
            "mounds": [make_mound(random.randint(6, 9), random.randint(3, 4), hills) for _ in range(5)],
            "green": [make_mound(random.randint(6, 9), random.randint(3, 4), TERRAIN["S"].ramp) for _ in range(4)],
            "downs": [make_mound(random.randint(8, 12), random.randint(3, 4), TERRAIN["D"].ramp) for _ in range(4)],
            "moors": [make_mound(random.randint(6, 10), random.randint(3, 4), TERRAIN["H"].ramp) for _ in range(4)],
        }
    return SPRITES


def props(window, warm):
    """The trees, peaks, mounds and reeds standing in the window: (world y, world x, chart x, chart y, sprite)
    on a grid of 7 x 5 world pixels, each cell's spot, roll and pick hashed from its place."""
    stamps = sprites()
    w = window
    gx0, gy0 = int(w.gx[0, 0]), int(w.gy[0, 0])
    cells_x = numpy.arange(floor(gx0 / 7), ceil((gx0 + w.width) / 7) + 1)
    cells_y = numpy.arange(floor(gy0 / 5), ceil((gy0 + w.height) / 5) + 1)
    cx, cy = numpy.meshgrid(cells_x, cells_y)
    x = cx * 7 + (hashed(cx, cy, 11) % numpy.uint64(7)).astype(numpy.int64)
    y = cy * 5 + (hashed(cx, cy, 12) % numpy.uint64(5)).astype(numpy.int64)
    roll = unit_hash(cx, cy, 13)
    pick = hashed(cx, cy, 14)
    inside = (x >= gx0) & (x < gx0 + w.width) & (y >= gy0) & (y < gy0 + w.height)
    found = []
    for wx, wy, r, p in zip(x[inside], y[inside], roll[inside], pick[inside]):
        j, i = wy - gy0, wx - gx0
        if not w.kinds[j, i] or w.landness[j, i] < 175:
            continue
        kind = KINDS[w.kinds[j, i] - 1]
        elevation = w.elevation[j, i]
        p = int(p)
        sprite = None
        if kind == "A" and r < 0.30 and elevation > 150:
            sprite = stamps["peaks"][p % 12]
        elif kind == "*" and r < 0.42:
            sprite = stamps["snowy"][p % 4]
        elif kind == "^" and r < 0.10 and elevation > 95:
            sprite = stamps["mounds"][p % 5]
        elif kind == "S" and r < 0.12:
            sprite = stamps["green"][p % 4]
        elif kind in (",", "S") and r < 0.30:
            sprite = "acacia"
        elif kind == '"' and r < 0.75:
            sprite = "palm"
        elif kind == "T" and r < 0.9:
            sprite = "broadleaf"
        elif kind == "." and r < 0.025 and warm:
            sprite = "acacia"
        elif kind == "P" and r < 0.85:
            sprite = "pine"
        elif kind == "B" and r < 0.22:
            sprite = "broadleaf"
        elif kind == "F" and r < 0.03:
            sprite = "broadleaf"
        elif kind == "D" and r < 0.10:
            sprite = stamps["downs"][p % 4]
        elif kind == "H" and r < 0.09 and elevation > 85:
            sprite = stamps["moors"][p % 4]
        elif kind == "f" and r < 0.25:
            sprite = "reed"
        if sprite is not None:
            found.append((int(wy), int(wx), int(i + w.x), int(j + w.y), sprite))
    return sorted(found, key=lambda item: (item[0], item[1]))


class TownLandness:
    """Landness looked up by flat index on a window, as paint_town reads it."""

    def __init__(self, window):
        self.window = window

    def __getitem__(self, index):
        y, x = divmod(index, self.window.width)
        return float(self.window.landness[y, x])


class Shifted:
    """A port moved into a patch's own pixels."""

    def __init__(self, port, dx, dy):
        self.name = port.name
        self.position = pygame.Vector2(port.position) - (dx / FINE, dy / FINE)


def town_patch(fields, chart, port):
    """A port's town and jetty, painted once on a transparent patch: (the patch, its top-left art pixel)."""
    from random import Random
    span = 96
    x0, y0 = int(port.position.x * FINE) - span, int(port.position.y * FINE) - span
    window = Window(fields, chart.sea, x0, y0, span * 2, span * 2)
    patch = pygame.Surface((span * 2, span * 2), pygame.SRCALPHA)
    random = Random(zlib.crc32(port.name.encode()))  # each town keeps its own layout, wherever it is painted
    paint_town(patch, TownLandness(window), patch.get_size(), Shifted(port, x0, y0),
               chart.sea.port(port.name).town, chart.sea.warm, random)
    return patch, (x0, y0)


def paint_block(chart, fields, towns, bx, by):
    """One block at art scale: (the painting, each pixel's kind, each pixel's water band)."""
    x0, y0 = bx * BLOCK_ART - MARGIN, by * BLOCK_ART - MARGIN
    size = BLOCK_ART + 2 * MARGIN
    window = Window(fields, chart.sea, x0, y0, size, size)
    pixels, band = colours(window, chart.sea)
    paint = pygame.image.frombytes(numpy.ascontiguousarray(pixels).tobytes(), (size, size), "RGB")
    for _, _, x, y, sprite in props(window, chart.sea.warm):
        x, y = x - x0, y - y0
        if isinstance(sprite, str):
            paint_tree(paint, x, y, sprite)
        else:
            paint.blit(sprite, (x - sprite.get_width() // 2, y - sprite.get_height() + 1))
    for patch, (px, py) in towns:
        paint.blit(patch, (px - x0, py - y0))
    inner = pygame.Rect(MARGIN, MARGIN, BLOCK_ART, BLOCK_ART)
    block = paint.subsurface(inner).copy()
    kinds = window.kinds[MARGIN:-MARGIN, MARGIN:-MARGIN].copy()
    bands = band[MARGIN:-MARGIN, MARGIN:-MARGIN].copy()
    return block, kinds, bands


# ---------------------------------------------------------------- the store

class Blocks:
    """A chart's painting as blocks: painted once and kept on disk, held in memory only near the view."""

    def __init__(self, chart, fonts=None, cache=True):
        self.chart = chart
        self.fonts = fonts
        self.cache = cache
        cols, rows = chart.size
        self.size = (cols * TILE, rows * TILE)  # the whole painting at screen scale
        self.art_size = (cols * FINE, rows * FINE)
        self.count = (ceil(cols / BLOCK), ceil(rows / BLOCK))
        self.paintings = {} if chart.sea.chart_file.stem.endswith("_4x") else None
        self.held = OrderedDict()  # (bx, by) -> (screen surface, kinds, bands)
        self._fields = None
        self._towns = None
        self.folder = cache_dir() / f"{chart_key(chart)}-blocks"

    # --- painting and the disk
    @property
    def fields(self):
        if self._fields is None:
            self._fields = TileFields(self.chart)
        return self._fields

    @property
    def towns(self):
        if self._towns is None:
            self._towns = [town_patch(self.fields, self.chart, port) for port in self.chart.ports]
        return self._towns

    def art(self, bx, by):
        """A block at art scale, from the disk or painted: (painting, kinds, bands)."""
        image_path = self.folder / f"{bx}-{by}.png"
        data_path = self.folder / f"{bx}-{by}.bin"
        if self.cache:
            try:
                paint = pygame.image.load(str(image_path))
                data = zlib.decompress(data_path.read_bytes())
                count = BLOCK_ART * BLOCK_ART
                if len(data) == 2 * count:
                    kinds = numpy.frombuffer(data[:count], numpy.uint8).reshape(BLOCK_ART, BLOCK_ART)
                    bands = numpy.frombuffer(data[count:], numpy.uint8).reshape(BLOCK_ART, BLOCK_ART)
                    return paint, kinds, bands
            except (OSError, pygame.error, zlib.error):
                pass
        towns = [(patch, spot) for patch, spot in self.towns
                 if pygame.Rect(spot, patch.get_size()).colliderect(
                     (bx * BLOCK_ART - MARGIN, by * BLOCK_ART - MARGIN, BLOCK_ART + 2 * MARGIN,
                      BLOCK_ART + 2 * MARGIN))]
        paint, kinds, bands = paint_block(self.chart, self.fields, towns, bx, by)
        if self.cache:
            try:
                self.folder.mkdir(parents=True, exist_ok=True)
                pygame.image.save(paint, str(image_path))
                data_path.write_bytes(zlib.compress(kinds.tobytes() + bands.tobytes(), 6))
            except (OSError, pygame.error):
                pass
        return paint, kinds, bands

    def paint_all(self, progress=None):
        """Make sure every block is on disk (painting those that aren't), and build the overview."""
        small = []
        for by in range(self.count[1]):
            for bx in range(self.count[0]):
                paint, _, _ = self.art(bx, by)
                small.append(((bx, by), paint))
                if progress:
                    progress(len(small) / (self.count[0] * self.count[1]))
        return small

    def block(self, bx, by):
        """A block at screen scale with the chart's labels, held in memory while it is near the view."""
        key = (bx, by)
        if key in self.held:
            self.held.move_to_end(key)
            return self.held[key]
        paint, kinds, bands = self.art(bx, by)
        surface = pygame.transform.scale(paint, (BLOCK_PIXELS, BLOCK_PIXELS))
        if self.fonts:
            self.draw_labels(surface, bx * BLOCK_PIXELS, by * BLOCK_PIXELS)
        if pygame.display.get_surface() is not None:
            surface = surface.convert()
        if self.paintings is not None:
            self.paintings[key] = paint
        self.held[key] = (surface, kinds, bands)
        while len(self.held) > KEEP:
            old, _ = self.held.popitem(last=False)
            if self.paintings is not None:
                del self.paintings[old]
        return self.held[key]

    def draw_labels(self, surface, ox, oy):
        """The chart's names, drawn on the block where they fall (a name across an edge is drawn on both)."""
        sea = self.chart.sea
        for longitude, latitude, text, style in sea.labels:
            x, y = lonlat_point(longitude, latitude, self.size, sea.bounds)
            x, y = x - ox, y - oy
            if not (-BLOCK_PIXELS < x < surface.get_width() + BLOCK_PIXELS and -200 < y < surface.get_height() + 200):
                continue
            font = self.fonts[style]
            colour = {"sea": (176, 208, 216), "land": (92, 58, 38), "small": (18, 52, 64)}[style]
            spaced = "\u2009".join(text) if style == "sea" else text
            image = font.render(spaced, True, colour)
            if style in ("land", "small"):
                glow = font.render(spaced, True, (236, 214, 170) if style == "land" else (150, 222, 206))
                for dx, dy in ((-2, 0), (2, 0), (0, -2), (0, 2)):
                    surface.blit(glow, glow.get_rect(center=(x + dx, y + dy)))
            surface.blit(image, image.get_rect(center=(x, y)))

    # --- what the game asks of it
    def draw_water(self, scene, offset, waves, art):
        """Compose at paint resolution, then add the full-resolution lettering."""
        ox, oy = offset
        for bx, by in self.around(offset, scene.get_size(), ring=0):
            self.block(bx, by)
            art.blit(self.paintings[bx, by], (bx*BLOCK_ART-ox//PAINT_PIXEL, by*BLOCK_ART-oy//PAINT_PIXEL))
        waves.paint(art, (ox//PAINT_PIXEL, oy//PAINT_PIXEL), FINE)
        pygame.transform.scale(art, scene.get_size(), scene)
        if self.fonts:
            self.draw_labels(scene, ox, oy)

    def draw(self, scene, offset):
        """The chart in view: the blocks under it, blitted at the camera's offset."""
        ox, oy = offset
        width, height = scene.get_size()
        for by in range(max(0, int(oy) // BLOCK_PIXELS), min(self.count[1], int(oy + height) // BLOCK_PIXELS + 1)):
            for bx in range(max(0, int(ox) // BLOCK_PIXELS),
                            min(self.count[0], int(ox + width) // BLOCK_PIXELS + 1)):
                surface = self.block(bx, by)[0]
                scene.blit(surface, (bx * BLOCK_PIXELS - ox, by * BLOCK_PIXELS - oy))

    def around(self, offset, size, ring=1):
        """The blocks under the view and ring blocks beyond it, nearest the view's centre first."""
        ox, oy = offset
        width, height = size
        first_x, last_x = int(ox) // BLOCK_PIXELS - ring, int(ox + width) // BLOCK_PIXELS + ring
        first_y, last_y = int(oy) // BLOCK_PIXELS - ring, int(oy + height) // BLOCK_PIXELS + ring
        centre = ((ox + width / 2) / BLOCK_PIXELS, (oy + height / 2) / BLOCK_PIXELS)
        keys = [(bx, by) for by in range(max(0, first_y), min(self.count[1], last_y + 1))
                for bx in range(max(0, first_x), min(self.count[0], last_x + 1))]
        return sorted(keys, key=lambda key: (key[0] + 0.5 - centre[0]) ** 2 + (key[1] + 0.5 - centre[1]) ** 2)

    def prefetch(self, offset, size):
        """Load one block just beyond the view, if one isn't held yet: a block a frame, so the ship never
        sails into one that has to be loaded while you watch. Returns the block it loaded, or None."""
        for key in self.around(offset, size):
            if key not in self.held:
                self.block(*key)
                return key
        return None

    def band_at(self, x, y):
        """The water band at chart art pixel x, y (255 on land and beyond the chart)."""
        if not (0 <= x < self.art_size[0] and 0 <= y < self.art_size[1]):
            return 255
        bx, by = x // BLOCK_ART, y // BLOCK_ART
        bands = self.block(bx, by)[2]
        return int(bands[y - by * BLOCK_ART, x - bx * BLOCK_ART])

    def kind_at(self, x, y):
        if not (0 <= x < self.art_size[0] and 0 <= y < self.art_size[1]):
            return 0
        bx, by = x // BLOCK_ART, y // BLOCK_ART
        kinds = self.block(bx, by)[1]
        return int(kinds[y - by * BLOCK_ART, x - bx * BLOCK_ART])

    def overview(self, factor, paint=True):
        """The whole chart scaled by factor, put together from every block (painting any not yet on disk),
        and kept on disk as one small image. With paint False, only the image on disk, or None."""
        width, height = max(1, round(self.size[0] * factor)), max(1, round(self.size[1] * factor))
        path = self.folder / f"overview-{width}x{height}.png"
        if self.cache:
            try:
                return pygame.image.load(str(path))
            except (OSError, pygame.error):
                pass
        if not paint:
            return None
        art = pygame.Surface(self.art_size)
        for (bx, by), paint in self.paint_all():
            art.blit(paint, (bx * BLOCK_ART, by * BLOCK_ART))
        scale = factor * PAINT_PIXEL
        image = pygame.transform.smoothscale(art, (width, height)) if scale < 1 else \
            pygame.transform.scale(art, (width, height))
        if self.cache:
            try:
                self.folder.mkdir(parents=True, exist_ok=True)
                pygame.image.save(image, str(path))
            except (OSError, pygame.error):
                pass
        return image

    def region(self, rect):
        """A rectangle of the chart at screen scale, from the blocks it covers (for the close view's
        stand-in before its own painting is ready)."""
        rect = pygame.Rect(rect).clip(pygame.Rect((0, 0), self.size))
        image = pygame.Surface(rect.size)
        if not rect.width or not rect.height:
            return image
        for by in range(rect.top // BLOCK_PIXELS, (rect.bottom - 1) // BLOCK_PIXELS + 1):
            for bx in range(rect.left // BLOCK_PIXELS, (rect.right - 1) // BLOCK_PIXELS + 1):
                image.blit(self.block(bx, by)[0], (bx * BLOCK_PIXELS - rect.x, by * BLOCK_PIXELS - rect.y))
        return image
