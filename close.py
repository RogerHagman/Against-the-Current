"""The close view: the water round the ship at four times the chart's scale.

This is how the sea will look in a fight, and the view for picking a way through a tricky passage. The
ground is repainted from the same chart tiles, in square chunks of CHUNK tiles, a few each frame, so the
first look costs no pause: until a chunk is ready, the chart's own painting is shown scaled up in its place.

Each chunk is painted at art resolution with whole-surface pygame operations (smoothscaled fields, threshold
masks, shifted blends), so no pixel loop runs in Python: the coast is the 50% contour of the land tiles,
roughened by noise that is the same for every chunk, so neighbouring chunks meet without a seam. Then come
props per tile (trees, peaks, reeds, sheep) and the towns from town.py, with their pier, amenities,
landmarks and industries. Art pixels are drawn ART screen pixels square, as on the chart; ships are drawn
twice their chart size.
"""
from math import ceil, sin
from random import Random
from time import perf_counter

import pygame
from pygame import Vector2

import ships
from sailing import LAND_TILES
from terrain import BAYER, KINDS, TERRAIN, TILE, make_mound, make_peak
from town import CELL, INK, draw_buildings, lay_out, seed_of, shade

ART = 3  # screen pixels per art pixel, as on the chart
CHUNK = 8  # chart tiles along a chunk's side
MARGIN = 4  # tiles of context painted round a chunk and cropped away, so fields agree across seams
SPAN = CHUNK + 2 * MARGIN
CHUNK_ART = CHUNK * CELL
# pygame's smoothscale samples the source at d * (n - 1) / size, so a span of SPAN tiles scaled to this size
# puts dest pixel d exactly d / CELL tiles from the first tile's centre, the same in every chunk.
SPAN_ART = CELL * (SPAN - 1)
CROP = MARGIN * CELL - CELL // 2  # where the chunk itself starts inside its painted span
SHIP_SCALE = 2
# Seconds of chunk painting allowed per frame. A chunk takes 20 to 35 ms, so it is painted in stages
# (paint_steps) spread over frames; until it is done the chart's own painting stands in for it.
PAINT_BUDGET = 0.004
FOLLOW = 4.0


# ---------------------------------------------------------------- surface helpers

def gray(data, size):
    """A grey RGB surface from one byte per pixel."""
    rgb = bytearray(len(data) * 3)
    rgb[0::3] = rgb[1::3] = rgb[2::3] = data
    return pygame.image.frombytes(bytes(rgb), size, "RGB")


def above(surface, level):
    """A mask of the pixels brighter than level (0-254)."""
    t = 255 - level
    return pygame.mask.from_threshold(surface, (255, 255, 255, 255), (t, t, t, 255))


def scaled(surface, factor):
    """The surface's values multiplied by factor (0-1)."""
    out = surface.copy()
    v = max(0, min(255, round(factor * 255)))
    out.fill((v, v, v), special_flags=pygame.BLEND_RGB_MULT)
    return out


def level(value):
    """Where a 0-255 field value lands once roughen() has scaled it and added the noise's mean."""
    return round(61 + value * 0.6)


def masked(mask, source, empty):
    """source where mask is set, empty elsewhere."""
    out = pygame.Surface(source.get_size())
    out.fill(empty)
    mask.to_surface(out, setsurface=source, unsetsurface=None, unsetcolor=None)
    return out


def tiled(tile, size):
    out = pygame.Surface(size)
    for y in range(0, size[1], tile.get_height()):
        for x in range(0, size[0], tile.get_width()):
            out.blit(tile, (x, y))
    return out


def paint(mask, surface, color=None, texture=None):
    """Draw mask's set pixels onto surface in a colour or from a texture of the same size."""
    if texture is not None:
        mask.to_surface(surface, setsurface=texture, unsetsurface=None, unsetcolor=None)
    else:
        mask.to_surface(surface, setcolor=color, unsetcolor=None)


# ---------------------------------------------------------------- props at close scale

def broadleaf(surface, x, y, r, ramp):
    shadow = pygame.Surface((r * 2 + 4, r + 2), pygame.SRCALPHA)
    pygame.draw.ellipse(shadow, (0, 0, 0, 60), shadow.get_rect())
    surface.blit(shadow, (x - r + 1, y - 1))
    pygame.draw.line(surface, (80, 58, 40), (x, y), (x, y - 3))
    pygame.draw.circle(surface, ramp[0], (x, y - r - 2), r)
    pygame.draw.circle(surface, ramp[1], (x - 1, y - r - 3), r - 1)
    pygame.draw.circle(surface, ramp[2], (x - 1, y - r - 4), max(1, r - 2))
    surface.set_at((x - 2, y - r - 5), ramp[3])


def pine(surface, x, y, h):
    pygame.draw.line(surface, (70, 52, 38), (x, y), (x, y - 2))
    for row in range(h):
        half = 1 + row * 3 // h
        top = y - h - 2 + row
        surface.fill((26, 48, 38), (x - half, top, half * 2 + 1, 1))
        surface.set_at((x - half, top), (60, 92, 64))
    surface.set_at((x, y - h - 3), (44, 70, 52))


def palm(surface, x, y):
    for step in range(7):
        surface.set_at((x + step // 3, y - step), (118, 86, 54) if step % 2 else (96, 70, 46))
    top = (x + 2, y - 7)
    for dx, dy in ((-5, 2), (5, 2), (-4, -1), (4, -1), (0, -3), (-2, 3), (3, 3)):
        pygame.draw.line(surface, (66, 112, 56), top, (top[0] + dx, top[1] + dy))
    surface.set_at(top, (110, 150, 80))
    surface.set_at((top[0], top[1] + 1), (150, 90, 40))


def acacia(surface, x, y):
    pygame.draw.line(surface, (120, 96, 68), (x, y), (x, y - 4))
    pygame.draw.line(surface, (120, 96, 68), (x, y - 3), (x - 2, y - 5))
    surface.fill((84, 96, 52), (x - 5, y - 7, 10, 2))
    surface.fill((112, 124, 70), (x - 4, y - 8, 7, 1))


def tuft(surface, x, y, colour, size=2):
    for dx in range(-size, size + 1, 2):
        surface.set_at((x + dx, y - abs(dx) // 2 - 1), colour)
        surface.set_at((x + dx, y), shade(colour, -0.3))


def reeds(surface, x, y):
    for dx in (-2, 0, 2, 3):
        h = 3 + (dx * 7) % 3
        pygame.draw.line(surface, (120, 128, 76), (x + dx, y), (x + dx, y - h))
        surface.set_at((x + dx, y - h), (150, 120, 70))


def sheep(surface, x, y):
    surface.fill((238, 236, 226), (x, y, 3, 2))
    surface.set_at((x + 3, y), (60, 50, 44))
    surface.set_at((x, y + 2), (70, 60, 52))
    surface.set_at((x + 2, y + 2), (70, 60, 52))


# ---------------------------------------------------------------- the view

class CloseView:
    def __init__(self, chart, painted, prosperity=None, invested=None):
        self.chart = chart
        self.waves = None
        self.sea = chart.sea
        self.cols, self.rows = chart.size
        self.world = Vector2(self.cols * CELL, self.rows * CELL)
        self.chart_paint = painted  # the chart's blocks
        self.chunks = {}
        self.painting = None  # the chunk being painted in stages: (key, its paint_steps)
        self.waited = False  # whether this frame's painting gave way to drawing a ship
        self.fallbacks = {}
        self.origin = None
        random = Random(seed_of("close", self.sea.key))
        # World-wide noise, so every chunk sees the same roughness where they meet.
        pad = SPAN
        self.pad = pad
        cw, ch = (self.cols + pad * 2) * 2, (self.rows + pad * 2) * 2
        self.coarse = gray(random.randbytes(cw * ch), (cw, ch))
        mw, mh = (self.cols + pad * 2) * 7, (self.rows + pad * 2) * 7
        self.medium = gray(random.randbytes(mw * mh), (mw, mh))
        # Repeating textures have a period of one chunk, so every chunk sees them the same way.
        fine = gray(random.randbytes(CHUNK_ART * CHUNK_ART), (CHUNK_ART, CHUNK_ART))
        self.fine = tiled(fine, (SPAN_ART, SPAN_ART))
        grain = scaled(self.fine, 0.14)
        grain.fill((219, 219, 219), special_flags=pygame.BLEND_RGB_ADD)
        self.grain = grain
        bayer = pygame.Surface((4, 4))
        for index, value in enumerate(BAYER):
            v = value * 16
            bayer.set_at((index % 4, index // 4), (v, v, v))
        self.bayer = tiled(bayer, (SPAN_ART, SPAN_ART))
        self.textures = {}
        self.peaks = [make_peak(random.randint(18, 30), random.randint(12, 20), TERRAIN["A"].ramp, random)
                      for _ in range(8)]
        self.snowy = [make_peak(random.randint(18, 26), random.randint(14, 18), TERRAIN["*"].ramp, random, True)
                      for _ in range(4)]
        self.mounds = {kind: [make_mound(random.randint(12, 18), random.randint(5, 7), TERRAIN[kind].ramp)
                              for _ in range(4)] for kind in ("^", "S", "D", "H")}
        self.prosperity = dict(prosperity or {})
        self.invested = {port: list(keys) for port, keys in (invested or {}).items()}  # the industries you funded
        self.towns = {port.name: lay_out(chart, self.sea, port, self.prosperity.get(port.name),
                                         self.invested.get(port.name, ()))
                      for port in chart.ports}
        self.reserved = set().union(*(town.reserved for town in self.towns.values()))
        self.art = None
        self.big = None
        self.layer = None

    # --- towns grow
    def update_towns(self, prosperity, invested=None):
        """Relay out any town whose prosperity changed, or where you funded an industry, and repaint the ground
        round it."""
        invested = invested or {}
        for port in self.chart.ports:
            level = prosperity.get(port.name)
            funded = list(invested.get(port.name, ()))
            if level is None or (level == self.prosperity.get(port.name)
                                 and funded == self.invested.get(port.name, [])):
                continue
            self.prosperity[port.name] = level
            self.invested[port.name] = funded
            self.towns[port.name] = lay_out(self.chart, self.sea, port, level, funded)
            px, py = int(port.position.x) // CHUNK, int(port.position.y) // CHUNK
            for key in [key for key in self.chunks if abs(key[0] - px) <= 2 and abs(key[1] - py) <= 2]:
                del self.chunks[key]
            if self.painting and abs(self.painting[0][0] - px) <= 2 and abs(self.painting[0][1] - py) <= 2:
                self.painting = None  # begun before the town changed: start it again
        self.reserved = set().union(*(town.reserved for town in self.towns.values()))

    # --- fields
    def tile(self, x, y):
        x = max(0, min(self.cols - 1, x))
        y = max(0, min(self.rows - 1, y))
        return self.chart.rows[y][x]

    def field(self, x0, y0, value, blur=1):
        """A value per tile over the span, smoothly interpolated to art pixels. blur averages blocks of
        blur x blur tiles first (blocks line up across the world, since spans start on even tiles)."""
        small = pygame.Surface((SPAN, SPAN))
        for y in range(SPAN):
            for x in range(SPAN):
                v = value(self.tile(x0 + x, y0 + y))
                small.set_at((x, y), (v, v, v))
        if blur == 1:
            return pygame.transform.smoothscale(small, (SPAN_ART, SPAN_ART))
        cells = SPAN // blur
        small = pygame.transform.smoothscale(small, (cells, cells))
        size = CELL * blur * (cells - 1)
        out = pygame.Surface((SPAN_ART, SPAN_ART))
        # A block's centre sits (blur - 1) / 2 tiles past its first tile's centre.
        out.blit(pygame.transform.smoothscale(small, (size, size)), (CELL * (blur - 1) // 2,) * 2)
        return out

    def noise(self, x0, y0):
        """The world's coarse (2 a tile) and medium (7 a tile) noise over this chunk's span, at art resolution."""
        px, py = x0 + self.pad, y0 + self.pad
        out = []
        for grid, per in ((self.coarse, 2), (self.medium, 7)):
            cells = SPAN * per
            part = grid.subsurface((px * per, py * per, cells, cells))
            size = CELL // per * (cells - 1)
            out.append(pygame.transform.smoothscale(part, (size, size)).subsurface((0, 0, SPAN_ART, SPAN_ART)))
        return out

    @staticmethod
    def roughen(field, coarse, medium):
        """A field scaled into headroom and roughened with noise; compare it with level(), not raw values."""
        # The noise stays under half the field's swing, so open water never throws up a stray speck of land.
        out = scaled(field, 0.6)
        out.blit(scaled(coarse, 0.36), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        out.blit(scaled(medium, 0.12), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        return out

    # --- ground textures, one per terrain kind, dithered through its colour ramp
    def texture(self, kind):
        if kind in self.textures:
            return self.textures[kind]
        terrain = TERRAIN[kind]
        ramp = terrain.ramp
        random = Random(seed_of("texture", kind))
        size = (CHUNK_ART, CHUNK_ART)
        cells = 32
        noise = gray(random.randbytes(cells * cells), (cells, cells))
        # Wrap the noise so the texture repeats without a seam every chunk.
        wrapped = tiled(noise, (cells + 1, cells + 1))
        medium = pygame.transform.smoothscale(wrapped, size)  # 33 samples over 224: the last is the first
        mix = pygame.transform.average_surfaces((medium, self.bayer.subsurface((0, 0, *size))))
        tex = pygame.Surface(size)
        tex.fill(ramp[2])
        paint(above(mix, 150), tex, ramp[3])
        paint(above(mix, 182), tex, ramp[4])
        low = above(mix, 104)
        low.invert()
        paint(low, tex, ramp[1])
        fine = self.fine.subsurface((0, 0, *size))
        paint(above(fine, 238), tex, ramp[0])
        name = terrain.name
        if name == "field":
            # Open fields ploughed in strips, each furlong turned its own way.
            for by in range(0, CHUNK_ART, 32):
                for bx in range(0, CHUNK_ART, 56):
                    tone = ramp[random.choice((1, 2, 3, 3))]
                    if random.random() < 0.5:
                        for sx in range(bx + 1, bx + 55, 6):
                            tex.fill(tone, (sx, by + 1, 3, 30))
                    else:
                        for sy in range(by + 1, by + 31, 6):
                            tex.fill(tone, (bx + 1, sy, 54, 3))
        elif name == "bocage":
            for y in range(0, CHUNK_ART, 32):
                points = [(x, y + (0 if x in (0, CHUNK_ART) else random.randint(-3, 3)))
                          for x in range(0, CHUNK_ART + 1, 16)]
                pygame.draw.lines(tex, ramp[0], False, points, 2)
            for x in range(0, CHUNK_ART, 56):
                points = [(x + (0 if y in (0, CHUNK_ART) else random.randint(-3, 3)), y)
                          for y in range(0, CHUNK_ART + 1, 16)]
                pygame.draw.lines(tex, ramp[0], False, points, 2)
        elif name == "fen":
            for _ in range(14):
                w, h = random.randint(6, 18), random.randint(3, 7)
                x, y = random.randrange(CHUNK_ART), random.randrange(CHUNK_ART)
                for dx in (0, -CHUNK_ART):
                    for dy in (0, -CHUNK_ART):
                        pygame.draw.ellipse(tex, self.sea.water["deep"][3], (x + dx, y + dy, w, h))
                        pygame.draw.ellipse(tex, ramp[0], (x + dx, y + dy, w, h), 1)
        elif name == "heath":
            paint(above(fine, 214), tex, (124, 82, 112))
        elif name in ("sand", "salt flat"):
            for _ in range(30):
                x, y = random.randrange(CHUNK_ART - 10), random.randrange(CHUNK_ART - 2)
                pygame.draw.line(tex, ramp[3 if name == "sand" else 4], (x, y), (x + random.randint(4, 9), y + 1))
        tex = tiled(tex, (SPAN_ART, SPAN_ART))
        self.textures[kind] = tex
        return tex

    # --- painting a chunk
    def paint_chunk(self, cx, cy):
        """Paint a chunk in one go."""
        for _ in self.paint_steps(cx, cy):
            pass

    def paint_steps(self, cx, cy):
        """Paint a chunk, pausing (yield) between stages so the work can be spread over frames."""
        x0, y0 = cx * CHUNK - MARGIN, cy * CHUNK - MARGIN
        sea = self.sea
        deep, flat, surf, beach = (sea.water[key] for key in ("deep", "flat", "surf", "beach"))
        coarse, medium = self.noise(x0, y0)
        land_value = lambda tile: 255 if tile in LAND_TILES else 0
        solid = self.roughen(self.field(x0, y0, land_value), coarse, medium)
        land = above(solid, level(128))
        yield

        image = pygame.Surface((SPAN_ART, SPAN_ART))
        image.fill(deep[0])
        # Depth: the coast's distance, blurred wide, banded with ordered dithering.
        depth = pygame.transform.average_surfaces((self.field(x0, y0, land_value, 2),
                                                   self.field(x0, y0, land_value, 4)))
        depth.blit(scaled(self.bayer, 0.25), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        depth.blit(scaled(coarse, 0.2), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
        for band, edge in ((1, 46), (2, 84), (3, 128)):
            paint(above(depth, edge), image, deep[band])
        yield
        if sea.warm:
            paint(above(solid, level(100)), image, flat[0])
            paint(above(solid, level(110)), image, flat[1])
        else:
            paint(above(solid, level(104)), image, deep[3])
        paint(above(solid, level(120)), image, surf)
        shoal = self.roughen(self.field(x0, y0, lambda tile: 255 if tile == "%" else 0), coarse, medium)
        paint(above(shoal, level(128)), image, flat[0])
        paint(above(shoal, level(168)), image, flat[1])
        crust = above(shoal, level(150)).overlap_mask(above(self.fine, 230), (0, 0))
        paint(crust, image, sea.water["detail"])
        yield

        # The ground: the most common kind under everything, then each other kind through its own contour.
        tiles = [self.tile(x0 + x, y0 + y) for y in range(SPAN) for x in range(SPAN)]
        kinds = [tile for tile in tiles if tile in TERRAIN]
        if kinds:
            base = max(set(kinds), key=kinds.count)
            paint(land, image, texture=self.texture(base))
            yield
            for kind in sorted(set(kinds) - {base}, key=KINDS.index):
                contour = self.roughen(self.field(x0, y0, lambda tile, k=kind: 255 if tile == k else 0),
                                       coarse, medium)
                paint(land.overlap_mask(above(contour, level(128)), (0, 0)), image, texture=self.texture(kind))
                yield
            # Beaches: the strip of land nearest the sea, except under cliffs and hills.
            strand = land.copy()
            strand.erase(above(solid, level(150)), (0, 0))
            low = self.field(x0, y0, lambda tile: 255 if tile in TERRAIN and TERRAIN[tile].height >= 90 else 0)
            strand.erase(above(low, 128), (0, 0))
            sand = pygame.Surface((SPAN_ART, SPAN_ART))
            sand.fill(beach[0])
            paint(above(self.fine, 150), sand, beach[1])
            paint(strand, image, texture=sand)
            yield
            # Hill shading, lit from the north-west.
            height = self.field(x0, y0, lambda tile: TERRAIN[tile].height if tile in TERRAIN else 0, 2)
            height.blit(scaled(coarse, 0.25), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
            dark = pygame.Surface((SPAN_ART, SPAN_ART))
            dark.blit(height, (3, 3))
            dark.blit(height, (0, 0), special_flags=pygame.BLEND_RGB_SUB)
            light = height.copy()
            shifted = pygame.Surface((SPAN_ART, SPAN_ART))
            shifted.blit(height, (3, 3))
            light.blit(shifted, (0, 0), special_flags=pygame.BLEND_RGB_SUB)
            dark.blit(dark, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
            light.blit(light, (0, 0), special_flags=pygame.BLEND_RGB_ADD)
            image.blit(masked(land, dark, (0, 0, 0)), (0, 0), special_flags=pygame.BLEND_RGB_SUB)
            image.blit(masked(land, light, (0, 0, 0)), (0, 0), special_flags=pygame.BLEND_RGB_ADD)
            image.blit(masked(land, self.grain, (255, 255, 255)), (0, 0), special_flags=pygame.BLEND_RGB_MULT)
            yield
            self.paint_props(image, land, x0, y0)
            yield

        area = pygame.Rect(x0 * CELL + CELL // 2, y0 * CELL + CELL // 2, SPAN_ART, SPAN_ART)
        for town in self.towns.values():
            draw_buildings(image, town.buildings, area.topleft, area)
        yield

        crop = pygame.Rect(CROP, CROP, CHUNK_ART, CHUNK_ART)
        chunk = image.subsurface(crop).copy()
        # Where the water moves: crests out in the open, surf along the shore.
        random = Random(seed_of("crests", cx, cy))
        crests, breakers = [], []
        for _ in range(140):
            x, y = random.randrange(crop.x, crop.right), random.randrange(crop.y, crop.bottom)
            value = solid.get_at((x, y))[0]
            if land.get_at((x, y)):
                continue
            if value < level(70) and len(crests) < 22:
                crests.append((x - crop.x, y - crop.y, random.uniform(0, 6.28), random.uniform(0.7, 1.2)))
            elif level(104) <= value < level(126) and len(breakers) < 30:
                breakers.append((x - crop.x, y - crop.y, random.uniform(0, 6.28)))
        self.chunks[cx, cy] = (chunk, crests, breakers)

    def paint_props(self, image, land, x0, y0):
        warm = self.sea.warm
        props = []
        for ty in range(y0 + MARGIN - 1, y0 + MARGIN + CHUNK + 1):
            for tx in range(x0 + MARGIN - 1, x0 + MARGIN + CHUNK + 1):
                if (tx, ty) in self.reserved or not (0 <= tx < self.cols and 0 <= ty < self.rows):
                    continue
                kind = self.chart.rows[ty][tx]
                if kind not in TERRAIN:
                    continue
                random = Random(seed_of("props", tx, ty))
                count = {"T": 6, "P": 7, "B": 2, '"': 3, "f": 4, "H": 3, "F": 1, "D": 2, ",": 1, "S": 2, ".": 2,
                         "A": 1, "*": 1, "^": 1}.get(kind, 0)
                for _ in range(count):
                    x = (tx - x0) * CELL - CELL // 2 + random.randint(2, CELL - 3)
                    y = (ty - y0) * CELL - CELL // 2 + random.randint(4, CELL - 2)
                    if not (0 <= x < SPAN_ART and 0 <= y < SPAN_ART) or not land.get_at((x, y)):
                        continue
                    props.append((y, x, kind, random.random(), random))
        for y, x, kind, roll, random in sorted(props, key=lambda prop: prop[0]):
            if kind == "T" or (kind == "B" and roll < 0.8) or (kind == "F" and roll < 0.2):
                broadleaf(image, x, y, random.randint(3, 5), TERRAIN["T"].ramp[1:])
            elif kind == "P":
                pine(image, x, y, random.randint(7, 11))
            elif kind == '"':
                palm(image, x, y)
            elif kind in (",", "S") and roll < 0.5:
                acacia(image, x, y)
            elif kind == "S":
                image.blit(random.choice(self.mounds["S"]), (x - 8, y - 6))
            elif kind == "." and warm and roll < 0.12:
                acacia(image, x, y)
            elif kind == "." and not warm:
                tuft(image, x, y, (150, 150, 90))
            elif kind == "A" and roll < 0.75:
                peak = random.choice(self.peaks)
                image.blit(peak, (x - peak.get_width() // 2, y - peak.get_height()))
            elif kind == "*":
                peak = random.choice(self.snowy)
                image.blit(peak, (x - peak.get_width() // 2, y - peak.get_height()))
            elif kind == "^" and roll < 0.5:
                image.blit(random.choice(self.mounds["^"]), (x - 8, y - 6))
            elif kind == "H":
                if roll < 0.25:
                    image.blit(random.choice(self.mounds["H"]), (x - 8, y - 6))
                else:
                    tuft(image, x, y, (124, 82, 112), 3)
            elif kind == "f":
                reeds(image, x, y)
            elif kind == "D":
                if roll < 0.4:
                    for _ in range(random.randint(2, 4)):
                        sheep(image, x + random.randint(-5, 5), y + random.randint(-3, 3))
                elif roll < 0.55:
                    image.blit(random.choice(self.mounds["D"]), (x - 8, y - 6))

    def fallback(self, cx, cy):
        """Until a chunk is painted: the chart's own painting of it, scaled up."""
        if (cx, cy) not in self.fallbacks:
            source = pygame.Rect(cx * CHUNK * TILE, cy * CHUNK * TILE, CHUNK * TILE, CHUNK * TILE)
            source = source.clip(pygame.Rect((0, 0), self.chart_paint.size))
            image = pygame.Surface((CHUNK_ART, CHUNK_ART))
            image.fill(self.sea.water["deep"][0])
            if source.width and source.height:
                part = self.chart_paint.region(source)
                size = (round(source.width * CELL / TILE), round(source.height * CELL / TILE))
                image.blit(pygame.transform.scale(part, size), (0, 0))
            self.fallbacks[cx, cy] = image
        return self.fallbacks[cx, cy]

    # --- per frame
    def view_size(self, scene):
        return ceil(scene.get_width() / ART) + 1, ceil(scene.get_height() / ART) + 1

    def follow(self, position, view, seconds=None):
        goal = Vector2(position) * CELL - Vector2(view) / 2
        goal.x = max(0.0, min(self.world.x - view[0], goal.x))
        goal.y = max(0.0, min(self.world.y - view[1], goal.y))
        if self.origin is None or seconds is None:
            self.origin = goal
        else:
            self.origin += (goal - self.origin) * min(1.0, seconds * FOLLOW)

    @property
    def offset(self):
        return int(self.origin.x), int(self.origin.y)

    def screen_of(self, position):
        """Where a chart position is drawn in the scene, or None until the view has been drawn."""
        if self.origin is None or self.art is None:
            return None
        return self.to_screen(Vector2(position) * CELL)

    def to_screen(self, art_point):
        ox, oy = self.offset
        return (art_point[0] - ox) * ART, (art_point[1] - oy) * ART

    def position_at(self, point):
        """The chart position drawn at a point in the scene, or None until the view has been drawn."""
        if self.origin is None or self.art is None:
            return None
        ox, oy = self.offset
        return Vector2((point[0] / ART + ox) / CELL, (point[1] / ART + oy) / CELL)

    def bounds(self, scene):
        """West, south, east and north edges of the view, in degrees, for the desk's degree scale."""
        west, south, east, north = self.sea.bounds
        ox, oy = self.offset
        w, h = scene.get_width() / ART, scene.get_height() / ART
        lon = lambda px: west + px / self.world.x * (east - west)
        lat = lambda py: north - py / self.world.y * (north - south)
        return lon(ox), lat(oy + h), lon(ox + w), lat(oy)

    def paint_some(self, needed, budget=PAINT_BUDGET):
        """Carry on painting chunks, nearest needed first, for about budget seconds: stage by stage, so one
        chunk's 20 to 35 ms is spread over several frames instead of stalling one."""
        start = perf_counter()
        while True:  # at least one stage, then on while the budget lasts
            if self.painting is None or self.painting[0] in self.chunks:
                key = next((key for key in needed if key not in self.chunks), None)
                if key is None:
                    return
                self.painting = key, self.paint_steps(*key)
            try:
                next(self.painting[1])
            except StopIteration:
                self.painting = None
            if perf_counter() - start >= budget:
                return

    def draw(self, scene, voyage, traffic, fleet, fonts, elapsed, seconds=None, fx=None, *, building_labels=True):
        view = self.view_size(scene)
        if self.art is None or self.art.get_size() != view:
            self.art = pygame.Surface(view)
            self.big = pygame.Surface((view[0] * ART, view[1] * ART))
            self.layer = pygame.Surface((scene.get_width() // SHIP_SCALE + 1, scene.get_height() // SHIP_SCALE + 1),
                                        pygame.SRCALPHA)
        if self.origin is None:  # the game loop eases the view along with follow(); start on the ship
            self.follow(voyage.position, view)
        ox, oy = self.offset
        first = ox // CHUNK_ART, oy // CHUNK_ART
        last = (ox + view[0]) // CHUNK_ART, (oy + view[1]) // CHUNK_ART
        visible = [(cx, cy) for cy in range(first[1], last[1] + 1) for cx in range(first[0], last[0] + 1)]
        ship = Vector2(voyage.position) * CELL / CHUNK_ART
        visible.sort(key=lambda key: ship.distance_squared_to((key[0] + 0.5, key[1] + 0.5)))
        around = [(cx, cy) for cy in range(first[1] - 1, last[1] + 2) for cx in range(first[0] - 1, last[0] + 2)
                  if (cx, cy) not in visible and 0 <= cx * CHUNK < self.cols and 0 <= cy * CHUNK < self.rows]
        missing = [key for key in visible if key not in self.chunks]
        # The ships first: a frame that has drawn a new ship image has spent its time, and the land waits a
        # frame (an unpainted chunk shows the chart's painting meanwhile), but never two running.
        # Any image drawn this frame counts, the sidebar's portrait (drawn before this) too.
        if self.waves:
            wind = voyage.wind_mean if voyage.wind_mean is not None else voyage.wind
            self.waves.update(self.offset, view, CELL, wind, elapsed)
        self.draw_ships(voyage, traffic, fleet, elapsed, fx)
        self.waited = ships.renders_left < ships.RENDERS_PER_FRAME and not self.waited
        if not self.waited:
            self.paint_some(missing or around, PAINT_BUDGET if missing else PAINT_BUDGET / 2)

        art = self.art
        flicker = elapsed
        for cx, cy in visible:
            at = (cx * CHUNK_ART - ox, cy * CHUNK_ART - oy)
            if (cx, cy) not in self.chunks:
                art.blit(self.fallback(cx, cy), at)
                continue
            chunk, crests, breakers = self.chunks[cx, cy]
            art.blit(chunk, at)
            water = self.sea.water
            for x, y, phase, speed in (() if self.waves else crests):
                wave = sin(flicker * speed * 1.6 + phase)
                if wave > 0.2:
                    length = 2 + int(wave * 3)
                    art.fill(water["deep"][3], (at[0] + x - length // 2, at[1] + y, length, 1))
                    if wave > 0.75:
                        art.fill(water["surf"], (at[0] + x - 1, at[1] + y - 1, 2, 1))
            for x, y, phase in breakers:
                if sin(flicker * 2.2 + phase) > 0.35:
                    art.fill(water["surf"], (at[0] + x, at[1] + y, 2, 1))
        if self.waves:
            self.waves.paint(art, self.offset, CELL)
        self.composite(scene)
        self.draw_labels(scene, voyage, fonts, building_labels=building_labels)

    def composite(self, scene):
        """The art scaled up onto the scene, cropped at its right and bottom edges, and the ship layer over it.
        Where the scene is a whole number of art pixels across, the art's part in view is scaled straight into
        it; and only the part of the ship layer with ships on it is scaled and laid over (the rest is clear)."""
        width, height = scene.get_size()
        if width % ART == 0 and height % ART == 0 and self.art.get_bitsize() == scene.get_bitsize():
            pygame.transform.scale(self.art.subsurface((0, 0, width // ART, height // ART)), (width, height), scene)
        else:
            pygame.transform.scale(self.art, self.big.get_size(), self.big)
            scene.blit(self.big, (0, 0))
        shown = self.layer.get_bounding_rect()
        if shown.width and shown.height:
            scene.blit(pygame.transform.scale_by(self.layer.subsurface(shown), SHIP_SCALE),
                       (shown.x * SHIP_SCALE, shown.y * SHIP_SCALE))

    def draw_ships(self, voyage, traffic, fleet, elapsed, fx=None):
        """The ships in view, onto the ship layer at half the scene's scale."""
        layer = self.layer
        layer.fill((0, 0, 0, 0))
        vessels = [(ship.position, ship.heading, fleet[ship.vessel.key],
                    ship.speed / ship.vessel.full_way if ship.destination else 0.0, index + 1, ship.flag)
                   for index, ship in enumerate(traffic.ships)]
        vessels.append((voyage.position, voyage.heading, fleet[voyage.vessel.key],
                        voyage.speed / voyage.vessel.full_way, 0, voyage.flag))
        bounds = layer.get_rect().inflate(160, 160)
        for position, heading, art, way, phase, flag in sorted(vessels, key=lambda vessel: vessel[0].y):
            x, y = self.to_screen(Vector2(position) * CELL)
            point = (x / SHIP_SCALE, y / SHIP_SCALE)
            if bounds.collidepoint(point):
                motion = self.waves.motion(position, heading, CELL) if self.waves else None
                if phase == 0 and fx is not None:  # yours, with her trim and what is happening to her rig
                    fx.draw(layer, point, art, heading, voyage.wind, elapsed, way, flag, motion)
                else:
                    art.draw(layer, point, heading, voyage.wind, elapsed, way, phase, flag, motion=motion)

    def draw_labels(self, scene, voyage, fonts, *, building_labels=True):
        area = scene.get_rect()
        placed = []
        for port in self.chart.ports:
            if not voyage.on_charts(port.name):
                continue  # port fog: its name isn't on your charts yet
            town = self.towns[port.name]
            for point, text, kind in town.labels:
                if kind == "amenity" and not building_labels:
                    continue
                x, y = self.to_screen(point)
                if not area.collidepoint(x, y):
                    continue
                font = fonts["small"] if kind == "amenity" else fonts["italic"]
                image = font.render(text, True, INK if kind == "amenity" else (70, 52, 40))
                tag = image.get_rect(midbottom=(x, y)).inflate(16, 2)
                for _ in range(4):  # step up past any tag already written there
                    if tag.collidelist(placed) < 0:
                        break
                    tag.y -= tag.height + 4
                placed.append(tag)
                fill = (240, 226, 190) if kind == "amenity" else (226, 214, 184)
                pygame.draw.rect(scene, fill, tag, border_radius=3)
                pygame.draw.rect(scene, INK, tag, 2, border_radius=3)
                pygame.draw.line(scene, INK, tag.midbottom, (x, y + 10), 2)
                scene.blit(image, image.get_rect(center=tag.center))
            if town.landing is None:
                continue
            # The port's name goes out over the water, beyond the pier's end.
            seaward = Vector2(port.position) - (Vector2(town.landing) + (0.5, 0.5))
            seaward = seaward.normalize() if seaward.length_squared() else Vector2(0, 1)
            x, y = self.to_screen((Vector2(port.position) + seaward * 2.4) * CELL)
            if not area.inflate(300, 300).collidepoint(x, y):
                continue
            image = fonts["market_title"].render(port.name, True, INK)
            tag = image.get_rect(center=(x, y)).inflate(40, 6)
            tag.clamp_ip(area.inflate(-12, -12))
            pygame.draw.rect(scene, (240, 226, 190), tag, border_radius=4)
            pygame.draw.rect(scene, INK, tag, 4, border_radius=4)
            scene.blit(image, image.get_rect(center=tag.center))
