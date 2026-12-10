"""Port towns and the country around them, as the close view draws them.

A town is laid out once from the chart: a pier from the anchorage to the shore, then a lot (one chart tile)
for each amenity the port offers, so you can tell from the ground what the port has: the shipyard on the shore
with a hull on its slipway, the market square with its stalls, the counting house and the inn with their signs.
Landmarks (a church, a mosque, a quay crane, a castle) take lots next, and houses fill the rest.

Around the town stand its industries: windmills on open fields, sheepfolds on the downs, salt pans in the fens,
mines in the moors. A port's prosperity decides how many; as towns grow richer, or a player invests, more
appear. Each building type is a painter registered in BUILDINGS, so new special buildings slot in with a
placement rule and a painter.

Coordinates are art pixels at the close view's scale: CELL art pixels to a chart tile.
"""
from dataclasses import dataclass, field
from math import cos, pi, sin
from random import Random
from zlib import crc32

import pygame
from pygame import Vector2

from gamedata import ECONOMY

CELL = 28  # art pixels per chart tile in the close view
INK = (40, 30, 26)
SHADOW = (0, 0, 0, 70)

# What a player sees named over each building in the close view.
AMENITY_LABELS = {"market": "Market", "chandler": "Chandler", "shipwright": "Shipyard", "bank": "Counting house",
                  "inn": "Inn", "chancery": "Chancery", "guildhall": "Guildhall",
                  "charthouse": "Chart house"}
# The chart house's own name in each style of town: the casa de cartas of Iberia, the warrāq of the Red Sea.
CHART_HOUSE_LABELS = {"north": "Chart house", "south": "Casa de cartas", "levant": "Warrāq"}
STYLES = {
    # Ground, paving, stone, plaster, timber, roof tiles, awnings, and the colour of the town's signs.
    "levant": {"ground": (214, 194, 152), "paving": (226, 212, 178), "stone": (232, 224, 204),
               "stone_dark": (190, 176, 150), "timber": (110, 74, 46), "roof": (236, 230, 214),
               "awning": ((236, 228, 206), (58, 104, 80)), "sign": (214, 168, 70)},
    "north": {"ground": (138, 124, 96), "paving": (166, 154, 128), "stone": (186, 178, 160),
              "stone_dark": (138, 130, 118), "timber": (66, 46, 34), "roof": (150, 66, 46),
              "awning": ((226, 214, 186), (150, 40, 36)), "sign": (200, 160, 70)},
    # Christian Iberia: whitewash under terracotta, built like the south but roofed and belled.
    "south": {"ground": (196, 178, 136), "paving": (220, 206, 172), "stone": (234, 228, 212),
              "stone_dark": (198, 186, 162), "timber": (110, 74, 46), "roof": (184, 98, 64),
              "awning": ((236, 228, 206), (160, 52, 36)), "sign": (214, 168, 70)},
}


def shade(color, amount):
    """Darken (amount < 0) or lighten (amount > 0) a colour."""
    if amount < 0:
        return tuple(max(0, round(c * (1 + amount))) for c in color[:3])
    return tuple(min(255, round(c + (255 - c) * amount)) for c in color[:3])


def seed_of(*parts):
    return crc32("/".join(str(part) for part in parts).encode())


@dataclass
class Building:
    kind: str  # a key of BUILDINGS
    x: float  # the middle of its base, in art pixels
    y: float
    style: str
    label: str = ""
    colours: tuple = ()
    extra: dict = field(default_factory=dict)
    ground: bool = False  # drawn flat under everything else: lots, piers, slipways

    @property
    def bounds(self):
        reach = BUILDINGS[self.kind][1]
        return pygame.Rect(self.x - reach, self.y - reach * 2, reach * 2, reach * 2 + 8)


@dataclass
class Town:
    port: str
    landing: tuple  # the shore tile the pier runs to
    buildings: list
    reserved: set  # tiles taken by the town and its industries: no trees or rocks there
    labels: list  # (art point, text, kind) to write over buildings in the close view


# ---------------------------------------------------------------- small parts

def outline_rect(surface, color, rect, edge=INK):
    pygame.draw.rect(surface, color, rect)
    pygame.draw.rect(surface, edge, rect, 1)


def poly(surface, color, points, edge=INK):
    pygame.draw.polygon(surface, color, points)
    pygame.draw.polygon(surface, edge, points, 1)


def ground_shadow(surface, x, y, w):
    layer = pygame.Surface((w + 6, 6), pygame.SRCALPHA)
    pygame.draw.ellipse(layer, SHADOW, layer.get_rect())
    surface.blit(layer, (x - w // 2 + 1, y - 3))


ICONS = {
    # 5 x 5 sign pictures: # is the sign's colour, o is ink.
    "coin": (".###.", "#o#o#", "##o##", "#o#o#", ".###."),
    "tankard": ("####.", "#oo##", "#oo.#", "#oo##", "####."),
    "sack": ("..#..", ".###.", "#####", "##o##", ".###."),
    "ship": ("..#..", "..##.", "..#..", "#####", ".###."),
    "key": (".##..", "#..#.", ".##..", "..#..", "..###"),
    "anchor": ("..#..", ".###.", "..#..", "#.#.#", ".###."),
    "scroll": ("####.", "#ooo#", "#####", "#ooo#", ".####"),
    "compass": ("..o..", ".#o#.", "oo#oo", ".#o#.", "..o.."),
}


def sign(surface, x, y, icon, color, side=1):
    """A board hanging from an iron bracket on a wall, showing the trade inside."""
    pygame.draw.line(surface, INK, (x, y), (x + side * 7, y))
    pygame.draw.line(surface, INK, (x + side * 2, y), (x + side * 2, y + 2))
    pygame.draw.line(surface, INK, (x + side * 6, y), (x + side * 6, y + 2))
    left = x + side * 4 - 3
    board = pygame.Rect(left - 1, y + 2, 9, 8)
    outline_rect(surface, (236, 222, 186), board)
    for row, line in enumerate(ICONS[icon]):
        for col, mark in enumerate(line):
            if mark != ".":
                surface.set_at((left + 1 + col, y + 3 + row), color if mark == "#" else INK)


def window_row(surface, x0, x1, y, color=(46, 36, 34), step=4):
    for x in range(x0, x1, step):
        surface.fill(color, (x, y, 2, 2))


# ---------------------------------------------------------------- textures and shading
# The close-view sprites are lit from the upper left: a light top edge, the right-hand side in shade,
# and a shadow thrown onto the ground to the right.

WOOD = (128, 90, 56)
WOOD_DARK = (84, 58, 38)
SLATE = (82, 92, 112)
THATCH = (198, 164, 98)
GOLD = (226, 180, 72)
DARK = (46, 34, 28)


def cast_shadow(surface, left, right, y, height, lean=4):
    """The shadow a building throws on the ground to its right."""
    up = max(2, min(5, height // 3))
    layer = pygame.Surface((right - left + lean + 3, up + 3), pygame.SRCALPHA)
    pygame.draw.polygon(layer, SHADOW, ((2, up + 2), (right - left, up + 2), (right - left, 0),
                                        (right - left + lean, up - 1), (right - left + lean + 2, up + 2)))
    surface.blit(layer, (left, y - up - 1))


def bricks(course=3, block=6):
    """Coursed masonry: mortar lines, the joints staggered course to course."""
    def mark(x, y):
        if y % course == course - 1:
            return -0.12
        if (x + (block // 2) * ((y // course) % 2)) % block == 0:
            return -0.1
        if (x * 7 + y * 13) % 23 == 0:
            return 0.08
        return None
    return mark


def boards(step=3):
    """Upright planks."""
    return lambda x, y: -0.18 if x % step == 0 else (0.08 if (x * 5 + y * 3) % 17 == 0 else None)


def courses(step=2):
    """Tile or slate courses on a roof, the joints staggered."""
    def mark(x, y):
        if y % step == step - 1:
            return -0.2
        if (x + 2 * ((y // step) % 2)) % 4 == 0:
            return -0.1
        return None
    return mark


def straw(x, y):
    """Thatch: ragged rows of straw."""
    if y % 3 == 2 and (x * 3 + y) % 4:
        return -0.16
    if (x * 5 + y * 7) % 6 == 0:
        return 0.12
    return None


def painted(surface, color, points, texture=None, edge=INK, lit=True):
    """A polygon filled with color, worked with a texture (a function of the pixel's place in the shape,
    giving a shade or None), its right-hand edge shaded and its top lit, and outlined."""
    points = [(round(px), round(py)) for px, py in points]
    left, top = min(p[0] for p in points), min(p[1] for p in points)
    w, h = max(p[0] for p in points) - left + 1, max(p[1] for p in points) - top + 1
    layer = pygame.Surface((w, h), pygame.SRCALPHA)
    pygame.draw.polygon(layer, color, [(px - left, py - top) for px, py in points])
    mask = pygame.mask.from_surface(layer)
    for row in range(h):
        xs = [col for col in range(w) if mask.get_at((col, row))]
        if not xs:
            continue
        for col in xs:
            amount = texture(col, row) if texture else None
            if lit and col >= xs[-1] - 1:
                amount = (amount or 0) - 0.16
            if lit and row == 1:
                amount = (amount or 0) + 0.18
            if amount:
                layer.set_at((col, row), shade(color, amount))
    surface.blit(layer, (left, top))
    if edge:
        pygame.draw.polygon(surface, edge, points, 1)


def block(surface, color, rect, texture=None, edge=INK, lit=True):
    rect = pygame.Rect(rect)
    painted(surface, color, (rect.topleft, (rect.right - 1, rect.top), (rect.right - 1, rect.bottom - 1),
                             (rect.left, rect.bottom - 1)), texture, edge, lit)


def arch(surface, x, y, w, h, color=DARK):
    """An arched opening whose bottom left corner is at x, y (the sill or the ground)."""
    surface.fill(color, (x, y - h + w // 2, w, h - w // 2))
    pygame.draw.ellipse(surface, color, (x, y - h, w, w + 1))


def lit_window(surface, x, y, w=2, h=3):
    surface.fill((236, 196, 104), (x, y, w, h))
    surface.fill((178, 120, 52), (x, y + h - 1, w, 1))


def puffs(surface, x, y, count=4):
    """Smoke rising and drifting right."""
    for n in range(count):
        r = 1 + n // 2
        pygame.draw.circle(surface, shade((206, 204, 196), n * 0.06), (x + n * 2 - n // 3, y - n * 3), r)


def crate(surface, x, y):
    block(surface, (168, 126, 76), (x, y - 4, 5, 5), lambda cx, cy: -0.2 if cx == cy or cx + cy == 4 else None)


def barrel(surface, x, y):
    pygame.draw.ellipse(surface, (130, 88, 52), (x, y - 5, 5, 6))
    pygame.draw.line(surface, (80, 64, 54), (x + 1, y - 3), (x + 3, y - 3))
    pygame.draw.ellipse(surface, INK, (x, y - 5, 5, 6), 1)


def jar(surface, x, y, color=(176, 102, 64)):
    pygame.draw.ellipse(surface, color, (x - 2, y - 5, 5, 5))
    surface.fill(color, (x - 1, y - 6, 3, 1))
    surface.set_at((x - 1, y - 4), shade(color, 0.3))
    pygame.draw.ellipse(surface, INK, (x - 2, y - 5, 5, 5), 1)
    surface.fill(INK, (x - 1, y - 7, 3, 1))


def cottage(surface, left, y, w, h, wall, roof, roof_texture=None, rise=5, door=None, wall_texture=None):
    """A small building, wall to the street under a roof seen from the front."""
    block(surface, wall, (left, y - h, w, h + 1), wall_texture)
    painted(surface, roof, ((left - 2, y - h + 1), (left + w + 1, y - h + 1), (left + w - 2, y - h - rise),
                            (left + 1, y - h - rise)), roof_texture or courses())
    if door is not None:
        surface.fill(DARK, (door, y - 4, 3, 5))


def tree(surface, x, y, color=(66, 104, 50), r=4):
    pygame.draw.circle(surface, shade(color, -0.3), (x + 1, y + 1), r)
    pygame.draw.circle(surface, color, (x, y), r)
    pygame.draw.circle(surface, shade(color, 0.2), (x - 1, y - 1), r // 2)


# ---------------------------------------------------------------- houses

def house(surface, b, ox, oy):
    x, y = round(b.x - ox), round(b.y - oy)
    roof, wall, timber = b.colours
    w, h, r = b.extra["w"], b.extra["h"], b.extra["r"]
    left = x - w // 2
    ground_shadow(surface, x, y, w)
    if b.style == "north":
        outline_rect(surface, wall, (left, y - h, w, h + 1))
        if b.extra.get("timbered"):
            for tx in range(left + 2, left + w - 1, 3):
                pygame.draw.line(surface, timber, (tx, y - h + 1), (tx, y - 1))
            pygame.draw.line(surface, timber, (left + 1, y - h // 2), (left + w - 2, y - h // 2))
        surface.fill((40, 30, 26), (x - 1, y - 4, 2, 4))  # door
        window_row(surface, left + 2, left + w - 2, y - h + 2, step=4)
        if b.extra.get("gable_front"):
            # Gable end to the street, Flemish fashion: a steep triangle of wall under the roof's edge.
            poly(surface, wall, ((left, y - h), (left + w - 1, y - h), (x, y - h - r)))
            pygame.draw.line(surface, roof, (left - 1, y - h), (x, y - h - r - 1), 2)
            pygame.draw.line(surface, shade(roof, -0.25), (x, y - h - r - 1), (left + w, y - h), 2)
            surface.fill((46, 36, 34), (x - 1, y - h - r // 2, 2, 2))
        else:
            poly(surface, roof, ((left - 1, y - h), (left + w, y - h), (left + w - 2, y - h - r), (left + 1, y - h - r)))
            pygame.draw.line(surface, shade(roof, 0.25), (left + 2, y - h - r), (left + w - 3, y - h - r))
            for ry in range(y - h - r + 2, y - h, 2):
                pygame.draw.line(surface, shade(roof, -0.15), (left + 1, ry), (left + w - 2, ry))
            if b.extra.get("chimney"):
                outline_rect(surface, (150, 70, 50), (left + w - 4, y - h - r - 2, 2, 4))
    else:
        # Coral-stone: flat lime roofs behind a parapet, a carved wooden window bay, a small arched door.
        d = max(3, r // 2)
        outline_rect(surface, wall, (left, y - h, w, h + 1))
        outline_rect(surface, roof, (left, y - h - d, w, d + 1))
        pygame.draw.line(surface, shade(roof, 0.4), (left + 1, y - h - d + 1), (left + w - 2, y - h - d + 1))
        pygame.draw.line(surface, shade(wall, -0.2), (left + 1, y - h + 1), (left + w - 2, y - h + 1))
        surface.fill((60, 44, 36), (x - 1, y - 4, 2, 4))
        surface.set_at((x - 1, y - 5), wall)
        if w >= 9:
            outline_rect(surface, timber, (left + 2, y - h + 2, 4, 4))
            for lx in range(left + 3, left + 6, 2):
                surface.set_at((lx, y - h + 3), shade(timber, 0.4))
        window_row(surface, x + 2, left + w - 1, y - h + 3, step=3)


# ---------------------------------------------------------------- the port's amenities

def pier(surface, b, ox, oy):
    """Planks on piles from the shore out to the anchorage."""
    start, end = Vector2(b.extra["start"]) - (ox, oy), Vector2(b.extra["end"]) - (ox, oy)
    along = end - start
    if not along.length_squared():
        return
    across = Vector2(-along.y, along.x).normalize() * 3
    length = int(along.length())
    for step in range(0, length + 1, 2):
        point = start + along * (step / max(1, length))
        pygame.draw.line(surface, (152, 112, 72) if step % 4 else (126, 90, 58), point - across, point + across, 2)
        if step % 8 == 0:
            for side in (-1, 1):
                pile = point + across * side * 1.2
                surface.fill((60, 44, 32), (round(pile.x), round(pile.y) + 1, 1, 2))
    if b.extra.get("quay"):
        # A stone quay along the waterfront where the pier lands.
        qa, qb = Vector2(b.extra["quay"][0]) - (ox, oy), Vector2(b.extra["quay"][1]) - (ox, oy)
        pygame.draw.line(surface, (120, 112, 100), qa, qb, 5)
        pygame.draw.line(surface, (172, 164, 148), qa, qb, 3)


def lot(surface, b, ox, oy):
    """Beaten earth or paving under a lot, ragged so the town doesn't sit on a grid."""
    x, y = round(b.x - ox), round(b.y - oy)
    random = Random(seed_of("lot", b.x, b.y))
    color = b.colours[0]
    for _ in range(9):
        w, h = random.randint(14, 24), random.randint(10, 18)
        pygame.draw.ellipse(surface, color, (x + random.randint(-14, 14) - w // 2,
                                             y + random.randint(-12, 10) - h // 2, w, h))
    for _ in range(18):
        surface.set_at((x + random.randint(-14, 14), y + random.randint(-12, 12)), shade(color, -0.12))


def market(surface, b, ox, oy):
    """A square of four stalls under striped awnings round a paved cross: a market cross in the north,
    a well in the south."""
    x, y = round(b.x - ox), round(b.y - oy)
    style = STYLES[b.style]
    paving = style["paving"]
    block(surface, paving, (x - 3, y - 22, 7, 25), bricks(2, 3), edge=None, lit=False)
    block(surface, paving, (x - 15, y - 11, 31, 6), bricks(2, 3), edge=None, lit=False)
    light, stripe = style["awning"]
    random = Random(seed_of("market", b.x, b.y))
    for sx, sy in ((-9, -12), (9, -12), (-9, 1), (9, 1)):
        cx, cy = x + sx, y + sy
        cast_shadow(surface, cx - 5, cx + 5, cy, 8, 3)
        block(surface, WOOD, (cx - 5, cy - 4, 11, 4), boards(2))  # the counter
        goods = random.sample(((196, 160, 96), (120, 150, 60), (190, 70, 46), (226, 200, 120), (130, 90, 56)), 3)
        for n, colour in enumerate(goods):
            surface.fill(colour, (cx - 4 + n * 3, cy - 6, 3, 2))
            surface.set_at((cx - 4 + n * 3, cy - 6), shade(colour, 0.3))
        for px in (cx - 5, cx + 5):
            pygame.draw.line(surface, WOOD_DARK, (px, cy - 4), (px, cy - 8))
        awning = pygame.Rect(cx - 6, cy - 11, 13, 4)
        for ax in range(awning.w):
            colour = stripe if (ax // 2) % 2 else light
            surface.fill(colour, (awning.x + ax, awning.y, 1, 3))
            surface.set_at((awning.x + ax, awning.y + 3), shade(colour, -0.25) if ax % 2 else colour)
        pygame.draw.rect(surface, INK, awning, 1)
    if b.style == "north":
        block(surface, style["stone"], (x - 1, y - 20, 3, 14))  # the market cross
        block(surface, style["stone"], (x - 3, y - 18, 7, 2), lit=False)
        surface.fill(shade(style["stone"], -0.3), (x - 1, y - 6, 4, 1))
    else:
        pygame.draw.ellipse(surface, style["stone_dark"], (x - 5, y - 9, 11, 6))  # the well
        surface.fill(style["stone_dark"], (x - 5, y - 6, 11, 3))
        pygame.draw.ellipse(surface, style["stone"], (x - 5, y - 11, 11, 6))
        pygame.draw.ellipse(surface, (40, 70, 86), (x - 3, y - 10, 7, 4))
        pygame.draw.ellipse(surface, INK, (x - 5, y - 11, 11, 6), 1)
        pygame.draw.lines(surface, INK, False, ((x - 5, y - 8), (x - 5, y - 4), (x + 5, y - 4), (x + 5, y - 8)))


def shipyard(surface, b, ox, oy):
    """A boatbuilders' shed with its sign, a hull in frame on the stocks, crates, and a slipway of planks
    running down into the water."""
    x, y = round(b.x - ox), round(b.y - oy)
    style = STYLES[b.style]
    toward = Vector2(b.extra["toward"])
    across = Vector2(-toward.y, toward.x)
    base = Vector2(x, y - 4)
    for step in range(0, 26, 2):  # the slip, out over the water on piles
        point = base + toward * step
        colour = (150, 110, 70) if step % 4 else (126, 90, 58)
        pygame.draw.line(surface, colour, point - across * 4, point + across * 4, 2)
    for side in (-1, 1):
        rail = across * side * 4
        pygame.draw.line(surface, WOOD_DARK, base + rail, base + rail + toward * 25)
        tip = base + rail + toward * 25
        pygame.draw.line(surface, WOOD_DARK, tip, tip + (0, 3), 2)
    # The shed, dark planked under a shingle roof.
    shed = pygame.Rect(x - 18, y - 16, 14, 8)
    cast_shadow(surface, shed.x, shed.right, shed.bottom, 10)
    cottage(surface, shed.x, shed.bottom, shed.w, shed.h,
            shade(style["timber"], 0.15) if b.style == "north" else (150, 112, 74),
            (86, 72, 62) if b.style == "north" else (218, 206, 180), rise=4, door=shed.x + 3,
            wall_texture=boards(3))
    sign(surface, shed.right, shed.y - 1, "anchor", style["sign"])
    # The hull in frame: a keel, a stem and sternpost, ribs standing.
    hx, hy = x + 12, y - 8
    for rx in range(-9, 10):
        bottom = hy - round(3 * (rx / 9) ** 4)
        surface.fill(WOOD_DARK, (hx + rx, bottom, 1, 2))
    for rx in range(-8, 9, 2):
        bottom = hy - round(3 * (rx / 9) ** 4)
        gunwale = hy - 6 - round(3 * (rx / 9) ** 2)
        pygame.draw.line(surface, (180, 134, 82), (hx + rx, bottom - 1), (hx + rx, gunwale))
        surface.set_at((hx + rx, gunwale), (214, 170, 110))
    for rx in range(-9, 10):
        surface.set_at((hx + rx, hy - 6 - round(3 * (rx / 9) ** 2)), (120, 86, 52))
        surface.set_at((hx + rx, hy - 3 - round(2 * (rx / 9) ** 2)), (140, 100, 60))
    for sx in (hx - 6, hx + 6):  # the stocks
        surface.fill(WOOD_DARK, (sx, hy + 1, 2, 2))
    crate(surface, shed.x + 1, y - 2)
    crate(surface, hx + 10, y)


def counting_house(surface, b, ox, oy):
    """The bankers' house of dressed stone with a coin on its sign: in the north a tall front under stepped
    gables with a gilded finial, in the south a whitewashed block under a battlemented parapet."""
    x, y = round(b.x - ox), round(b.y - oy)
    style = STYLES[b.style]
    stone = style["stone"]
    if b.style == "north":
        left, w, h = x - 10, 20, 16
        cast_shadow(surface, left, left + w, y, h + 12)
        for rise, inset in ((4, 0), (8, 3), (12, 6)):  # the stepped gable, step by step
            block(surface, stone, (left + inset, y - h - rise, w - inset * 2, 5), bricks())
        block(surface, stone, (x - 2, y - h - 15, 4, 4), bricks())
        surface.fill(GOLD, (x - 1, y - h - 19, 2, 4))
        surface.set_at((x - 1, y - h - 19), shade(GOLD, 0.5))
        block(surface, stone, (left, y - h, w, h + 1), bricks())
        surface.fill(DARK, (x - 1, y - h - 7, 2, 2))
        for wx in range(left + 3, left + w - 2, 4):
            surface.fill(DARK, (wx, y - h + 3, 2, 3))
            surface.fill(DARK, (wx, y - h + 8, 2, 2))
        arch(surface, x - 2, y, 5, 7, (86, 54, 34))
        pygame.draw.line(surface, DARK, (x, y - 4), (x, y - 1))
    else:
        left, w, h = x - 11, 21, 15
        cast_shadow(surface, left, left + w, y, h)
        block(surface, stone, (left, y - h, w, h + 1), bricks(4, 7))
        for cx in range(left, left + w - 1, 3):  # the parapet
            block(surface, stone, (cx, y - h - 3, 2, 4), lit=False)
        pygame.draw.line(surface, INK, (left, y - h), (left + w - 1, y - h))
        for row in (y - h + 3, y - h + 8):
            for wx in range(left + 3, left + w - 2, 4):
                surface.fill(DARK, (wx, row, 2, 3))
        arch(surface, x - 2, y, 5, 7, (110, 70, 44))
    sign(surface, left + w, y - h + 5, "coin", style["sign"])


def chandler(surface, b, ox, oy):
    """The ship chandler's: a low storehouse by the water, its door open under a pentice, casks stacked
    beside it, a coil of rope on the ground, and an anchor on its sign."""
    x, y = round(b.x - ox), round(b.y - oy)
    style = STYLES[b.style]
    ground_shadow(surface, x, y, 20)
    left, w, h = x - 9, 15, 8
    outline_rect(surface, style["stone"] if b.style != "north" else shade(style["timber"], 0.25), (left, y - h, w, h + 1))
    surface.fill((54, 38, 30), (left + 5, y - 6, 4, 6))  # the open door
    poly(surface, style["roof"], ((left - 1, y - h), (left + w, y - h), (left + w - 2, y - h - 4), (left + 1, y - h - 4)))
    pygame.draw.line(surface, shade(style["timber"], -0.2), (left - 2, y - h + 1), (left + w + 1, y - h + 1))
    for cx, cy in ((x + 8, y - 2), (x + 11, y - 2), (x + 9, y - 5)):  # casks
        pygame.draw.ellipse(surface, (124, 84, 48), (cx - 1, cy - 2, 4, 4))
        pygame.draw.ellipse(surface, INK, (cx - 1, cy - 2, 4, 4), 1)
    pygame.draw.circle(surface, (196, 168, 112), (x - 12, y - 1), 2)  # a coil of rope
    pygame.draw.circle(surface, INK, (x - 12, y - 1), 2, 1)
    surface.set_at((x - 12, y - 1), (150, 120, 76))
    sign(surface, left + w, y - h + 2, "anchor", style["sign"])


def chancery(surface, b, ox, oy):
    """The chancery: a stone hall with a squat tower, its door under an arch, and the realm's flag on a
    pole from the tower, so you can tell from the street whose clerks sit inside."""
    x, y = round(b.x - ox), round(b.y - oy)
    style = STYLES[b.style]
    ground_shadow(surface, x, y, 22)
    left, w, h = x - 11, 16, 11
    outline_rect(surface, style["stone"], (left, y - h, w, h + 1))
    window_row(surface, left + 3, left + w - 2, y - h + 3, step=4)
    pygame.draw.ellipse(surface, (54, 38, 30), (left + 6, y - 6, 5, 6))
    surface.fill((54, 38, 30), (left + 6, y - 3, 5, 3))
    outline_rect(surface, style["roof"], (left, y - h - 3, w, 4))
    tower = left + w - 1
    outline_rect(surface, shade(style["stone"], -0.06), (tower, y - h - 9, 7, h + 10))
    window_row(surface, tower + 2, tower + 6, y - h - 5, step=4)
    for cx in range(tower, tower + 7, 2):
        surface.fill(shade(style["stone"], -0.06), (cx, y - h - 11, 1, 2))
    pole = tower + 3
    pygame.draw.line(surface, (70, 54, 40), (pole, y - h - 11), (pole, y - h - 22))
    flag = b.extra.get("flag")
    if flag:
        for fy, row in enumerate(flag):
            for fx, colour in enumerate(row):
                surface.fill(colour, (pole + 1 + fx, y - h - 22 + fy, 1, 1))


def chart_house(surface, b, ox, oy):
    """The chart house: a narrow, tall house of three floors for the light the copyists need, rows of windows,
    and a compass rose on its sign. In the north it stands under a steep gable; elsewhere under a flat roof
    with a little loggia on top, where charts are dried."""
    x, y = round(b.x - ox), round(b.y - oy)
    style = STYLES[b.style]
    left, w, h = x - 7, 13, 17
    cast_shadow(surface, left, left + w, y, h + 6)
    wall = (222, 206, 170) if b.style == "north" else style["stone"]
    block(surface, wall, (left, y - h, w, h + 1))
    if b.style == "north":
        for tx in (left + 1, left + w - 2):
            pygame.draw.line(surface, style["timber"], (tx, y - h + 1), (tx, y - 1))
        for row in (y - h + 5, y - h + 10):
            pygame.draw.line(surface, style["timber"], (left + 1, row), (left + w - 2, row))
        poly(surface, style["roof"], ((left - 1, y - h), (x - 1, y - h - 10), (left + w, y - h)))
        surface.fill(DARK, (x - 2, y - h - 5, 2, 2))
    else:
        block(surface, shade(wall, -0.08), (left + 2, y - h - 5, w - 4, 5), lit=False)
        for cx in (left + 4, left + 7):  # the loggia's openings
            surface.fill(DARK, (cx, y - h - 3, 2, 3))
        pygame.draw.line(surface, INK, (left, y - h), (left + w - 1, y - h))
    for row in (y - h + 2, y - h + 7):
        window_row(surface, left + 3, left + w - 2, row, step=4)
    window_row(surface, left + 3, left + 5, y - h + 12)  # beside the door
    surface.fill((54, 38, 30), (x - 1, y - 4, 3, 4))  # the door
    sign(surface, left + w, y - h + 4, "compass", style["sign"])


def inn(surface, b, ox, oy):
    """In the north, a timber-framed inn under deep thatch, its windows lit, a tankard on its sign and
    casks at the door. In the south and the Levant, the funduq: a long whitewashed house round a
    courtyard, an arcade to the street and a vine over its wall."""
    x, y = round(b.x - ox), round(b.y - oy)
    style = STYLES[b.style]
    if b.style == "north":
        left, w, h = x - 11, 22, 9
        cast_shadow(surface, left, left + w, y, h + 8)
        block(surface, (222, 206, 170), (left, y - h, w, h + 1))
        for tx in range(left + 3, left + w - 1, 4):
            pygame.draw.line(surface, style["timber"], (tx, y - h + 1), (tx, y - 1))
        pygame.draw.line(surface, style["timber"], (left + 1, y - h + 4), (left + w - 2, y - h + 4))
        for wx in range(left + 1, left + w - 2, 4):
            if abs(wx + 1 - x) > 2:
                lit_window(surface, wx + 1, y - h + 1, 2, 2)
                lit_window(surface, wx + 1, y - h + 5, 2, 2)
        surface.fill(DARK, (x - 1, y - 5, 3, 6))
        painted(surface, THATCH, ((left - 2, y - h + 1), (left + w + 1, y - h + 1), (left + w - 3, y - h - 9),
                                  (left + 2, y - h - 9)), straw)
        pygame.draw.line(surface, shade(THATCH, -0.35), (left - 1, y - h + 1), (left + w, y - h + 1))
        sign(surface, left, y - h + 1, "tankard", style["sign"], side=-1)
        crate(surface, left + w - 4, y + 1)
        barrel(surface, left + w + 1, y)
    else:
        left, w, h = x - 13, 26, 9
        stone = style["stone"]
        cast_shadow(surface, left, left + w, y, h + 4)
        block(surface, shade(stone, -0.05), (left + 3, y - h - 4, w - 3, 5), lit=False)  # the far range
        block(surface, stone, (left, y - h, w, h + 1), bricks(4, 8))
        for ax in range(left + 2, left + w - 4, 5):  # the arcade
            arch(surface, ax, y, 4, 7, (96, 74, 54))
        pygame.draw.line(surface, INK, (left, y - h), (left + w - 1, y - h))
        for vx, vy in ((left + 1, y - h - 1), (left + 3, y - h), (left + 2, y - h + 2), (left + 4, y - h - 2),
                       (left + w - 5, y - h - 5), (left + w - 3, y - h - 4)):  # the vine
            pygame.draw.circle(surface, (84, 128, 58), (vx, vy), 1)
            surface.set_at((vx, vy - 1), (130, 170, 84))
        pygame.draw.line(surface, (96, 74, 54), (left + 2, y - h + 3), (left + 2, y - 1))
        crate(surface, left + w - 5, y + 1)
        crate(surface, left + w - 1, y + 1)
        sign(surface, left, y - h + 1, "tankard", style["sign"], side=-1)


def notice_board(surface, x, y):
    """A board of posted jobs on two posts by a door, papers pinned to it."""
    pygame.draw.line(surface, INK, (x, y - 1), (x, y - 7))
    pygame.draw.line(surface, INK, (x + 6, y - 1), (x + 6, y - 7))
    outline_rect(surface, (110, 74, 46), (x - 1, y - 9, 9, 6))
    for px, py in ((x, y - 8), (x + 3, y - 8), (x + 5, y - 7)):
        surface.fill((240, 228, 196), (px, py, 2, 3))


def guildhall(surface, b, ox, oy):
    """The guildhall, where merchants, guilds and the crown post their jobs. In the north, a timbered hall over
    an open stone arcade with a bell turret on its ridge; in the Levant, the wakala, a merchants' block with a
    great arched gate and a latticed balcony over it; in Iberia, a whitewashed hall over an arcade with a
    bell-cote. Each has a board of notices by its door and a scroll on its sign."""
    x, y = round(b.x - ox), round(b.y - oy)
    style = STYLES[b.style]
    dark = (54, 38, 30)
    ground_shadow(surface, x, y, 24)
    if b.style == "north":
        left, w = x - 11, 22
        outline_rect(surface, style["stone"], (left, y - 6, w, 7))  # the arcade, open on the street
        for ax in range(left + 2, left + w - 3, 5):
            pygame.draw.ellipse(surface, dark, (ax, y - 5, 4, 5))
            surface.fill(dark, (ax, y - 2, 4, 2))
        outline_rect(surface, (214, 200, 168), (left - 1, y - 13, w + 2, 7))  # the jettied hall above
        for tx in range(left + 1, left + w + 1, 3):
            pygame.draw.line(surface, style["timber"], (tx, y - 12), (tx, y - 8))
        pygame.draw.line(surface, style["timber"], (left, y - 10), (left + w, y - 10))
        window_row(surface, left + 2, left + w - 1, y - 12, (230, 190, 100), step=6)
        poly(surface, style["roof"], ((left - 2, y - 13), (left + w + 1, y - 13), (left + w - 4, y - 22),
                                      (left + 3, y - 22)))
        outline_rect(surface, (214, 200, 168), (x - 2, y - 26, 4, 5))  # the bell turret
        poly(surface, style["roof"], ((x - 3, y - 26), (x + 2, y - 26), (x, y - 30)))
        surface.fill(dark, (x - 1, y - 25, 2, 2))
    elif b.style == "levant":
        left, w, h = x - 12, 24, 15
        outline_rect(surface, style["stone"], (left, y - h, w, h + 1))
        for row in range(y - h + 4, y, 4):
            pygame.draw.line(surface, shade(style["stone"], -0.08), (left + 1, row), (left + w - 2, row))
        pygame.draw.ellipse(surface, dark, (x - 3, y - 9, 7, 8))  # the great gate
        surface.fill(dark, (x - 3, y - 4, 7, 4))
        outline_rect(surface, style["timber"], (x - 4, y - 14, 9, 4))  # the latticed balcony over it
        for lx in range(x - 3, x + 4, 2):
            surface.set_at((lx, y - 12), shade(style["timber"], 0.4))
        for wx in (left + 3, left + 7, left + w - 9, left + w - 5):  # small arched windows
            pygame.draw.ellipse(surface, dark, (wx, y - h + 3, 2, 3))
        for cx in range(left, left + w, 3):  # the parapet
            surface.fill(style["stone"], (cx, y - h - 2, 2, 2))
    else:
        left, w = x - 11, 22
        outline_rect(surface, style["stone"], (left, y - 12, w, 13))
        for ax in range(left + 2, left + w - 3, 5):  # the arcade
            pygame.draw.ellipse(surface, dark, (ax, y - 6, 4, 6))
            surface.fill(dark, (ax, y - 3, 4, 3))
        window_row(surface, left + 3, left + w - 2, y - 10, step=5)
        outline_rect(surface, style["roof"], (left - 1, y - 15, w + 2, 4))
        outline_rect(surface, style["stone"], (x - 3, y - 21, 6, 6))  # the bell-cote
        pygame.draw.ellipse(surface, dark, (x - 1, y - 20, 3, 4))
        surface.fill((200, 160, 70), (x - 1, y - 18, 2, 2))
    notice_board(surface, left + w + 2, y)
    sign(surface, left, y - 10 if b.style != "levant" else y - 12, "scroll", style["sign"], side=-1)


# ---------------------------------------------------------------- landmarks

def church(surface, b, ox, oy):
    """A stone church: a west tower under a slate spire and a gilt cross, a nave with tall windows. In
    Iberia the roof is tiled and the tower ends in an open belfry."""
    x, y = round(b.x - ox), round(b.y - oy)
    style = STYLES[b.style]
    stone = style["stone"]
    south = b.style == "south"
    roof = style["roof"] if south else SLATE
    cast_shadow(surface, x - 13, x + 13, y, 20)
    nave = pygame.Rect(x - 6, y - 11, 19, 12)
    painted(surface, roof, ((nave.x - 1, nave.y + 1), (nave.right + 1, nave.y + 1), (nave.right - 2, nave.y - 7),
                            (nave.x + 1, nave.y - 7)), courses())
    block(surface, stone, nave, bricks())
    for wx in range(nave.x + 3, nave.right - 2, 4):
        arch(surface, wx, nave.y + 9, 2, 6, (50, 46, 60))
    tower = pygame.Rect(x - 14, y - 22, 9, 23)
    block(surface, stone, tower, bricks())
    arch(surface, tower.x + 3, tower.y + 9, 3, 5, (50, 46, 60))
    arch(surface, tower.x + 2, y + 1, 5, 7, (92, 58, 36))
    if south:
        arch(surface, tower.x + 2, tower.y + 4, 5, 4, DARK)  # the open belfry with its bell
        surface.fill(GOLD, (tower.x + 4, tower.y + 2, 1, 1))
        spire = 5
    else:
        spire = 18
    painted(surface, roof, ((tower.x - 1, tower.y + 1), (tower.right, tower.y + 1),
                            (tower.centerx, tower.y - spire)), courses(3))
    top = tower.y - spire
    pygame.draw.line(surface, GOLD, (tower.centerx, top - 5), (tower.centerx, top - 1))
    pygame.draw.line(surface, GOLD, (tower.centerx - 1, top - 4), (tower.centerx + 1, top - 4))


def mosque(surface, b, ox, oy):
    """A prayer hall under a white dome with its finial, arched windows in a row, and a slender minaret
    with its balcony and a crescent at the top."""
    x, y = round(b.x - ox), round(b.y - oy)
    stone = STYLES[b.style]["stone"]
    cast_shadow(surface, x - 15, x + 12, y, 22)
    hall = pygame.Rect(x - 7, y - 12, 19, 13)
    drum = pygame.Rect(hall.centerx - 7, hall.y - 3, 14, 4)
    pygame.draw.ellipse(surface, shade(stone, -0.12), (drum.x, drum.y - 9, 14, 15))
    pygame.draw.ellipse(surface, shade(stone, 0.25), (drum.x + 1, drum.y - 9, 11, 13))
    pygame.draw.ellipse(surface, (255, 252, 240), (drum.x + 3, drum.y - 7, 4, 4))
    pygame.draw.ellipse(surface, INK, (drum.x, drum.y - 9, 14, 15), 1)
    block(surface, stone, drum, lit=False)
    surface.fill(GOLD, (drum.centerx - 1, drum.y - 12, 2, 3))
    block(surface, stone, hall, bricks(4, 7))
    for ax in range(hall.x + 2, hall.right - 3, 4):
        arch(surface, ax, hall.bottom, 3, 8, (70, 54, 44))
    tower = pygame.Rect(x - 15, y - 30, 6, 31)
    block(surface, stone, tower, bricks(5, 6))
    block(surface, shade(stone, -0.08), (tower.x - 1, tower.y + 9, tower.w + 2, 2), lit=False)
    arch(surface, tower.x + 2, tower.y + 7, 2, 4, (70, 54, 44))
    pygame.draw.ellipse(surface, shade(stone, 0.2), (tower.x, tower.y - 4, 6, 7))
    pygame.draw.ellipse(surface, INK, (tower.x, tower.y - 4, 6, 7), 1)
    cx = tower.centerx
    pygame.draw.line(surface, GOLD, (cx, tower.y - 6), (cx, tower.y - 4))
    surface.fill(GOLD, (cx - 1, tower.y - 9, 1, 3))
    surface.set_at((cx, tower.y - 10), GOLD)
    surface.set_at((cx, tower.y - 7), GOLD)


def crane(surface, b, ox, oy):
    """A treadwheel crane on the stone quay: a timber house under a slate cap, the great wheel at its
    side, and the jib out over the water with a bale on the hook."""
    x, y = round(b.x - ox), round(b.y - oy)
    toward = Vector2(b.extra.get("toward", (0, 1)))
    side = 1 if toward.x >= 0 else -1
    block(surface, (172, 166, 152), (x - 13, y - 1, 27, 4), bricks(2, 5), lit=False)  # the quay
    cast_shadow(surface, x - 5, x + 5, y, 16)
    house = pygame.Rect(x - 5, y - 12, 10, 13)
    block(surface, WOOD, house, boards(3))
    surface.fill(DARK, (x - 1, y - 5, 3, 6))
    painted(surface, SLATE, ((x - 7, y - 11), (x + 6, y - 11), (x, y - 19)), courses())
    wheel = (x - side * 8, y - 7)
    pygame.draw.circle(surface, (160, 118, 72), wheel, 6)
    pygame.draw.circle(surface, (120, 84, 52), wheel, 4)
    for angle in range(0, 180, 45):
        a = Vector2(6, 0).rotate(angle)
        pygame.draw.line(surface, WOOD_DARK, (wheel[0] - a.x, wheel[1] - a.y), (wheel[0] + a.x, wheel[1] + a.y))
    pygame.draw.circle(surface, INK, wheel, 6, 1)
    surface.fill(INK, (wheel[0] - 1, wheel[1] - 1, 2, 2))
    tip = (x + side * 16, y - 25)
    pygame.draw.line(surface, WOOD_DARK, (x, y - 16), tip, 3)
    pygame.draw.line(surface, (150, 108, 64), (x, y - 17), tip)
    for t in (0.3, 0.55, 0.8):  # the jib's cross-pieces
        px, py = x + (tip[0] - x) * t, y - 16 + (tip[1] - y + 16) * t
        surface.set_at((round(px), round(py) - 1), INK)
    pygame.draw.line(surface, INK, tip, (tip[0], tip[1] + 14))
    block(surface, (170, 128, 80), (tip[0] - 2, tip[1] + 14, 5, 4), lambda cx, cy: -0.2 if cy == 1 else None)


def castle(surface, b, ox, oy):
    """A curtain wall between two round towers under red cones, a gate, battlements, and a flag."""
    x, y = round(b.x - ox), round(b.y - oy)
    style = STYLES[b.style]
    stone = style["stone_dark"]
    cast_shadow(surface, x - 16, x + 16, y, 22)
    wall = pygame.Rect(x - 12, y - 12, 24, 13)
    for cx in range(wall.x, wall.right - 1, 3):
        block(surface, stone, (cx, wall.y - 3, 2, 4), lit=False)
    block(surface, stone, wall, bricks())
    arch(surface, x - 3, y + 1, 6, 9, DARK)
    pygame.draw.line(surface, (60, 48, 40), (x - 2, y - 3), (x + 2, y - 3))
    roof = (184, 62, 48)
    for tx in (wall.x - 5, wall.right - 3):
        tower = pygame.Rect(tx, y - 22, 8, 23)
        block(surface, shade(stone, 0.08), tower, bricks())
        arch(surface, tower.centerx - 1, tower.y + 8, 2, 4, DARK)
        painted(surface, roof, ((tower.x - 1, tower.y + 1), (tower.right, tower.y + 1),
                                (tower.centerx, tower.y - 9)), courses())
    pole = wall.right + 1
    pygame.draw.line(surface, INK, (pole, y - 31), (pole, y - 38))
    surface.fill((196, 48, 40), (pole + 1, y - 38, 6, 4))
    surface.fill(shade((196, 48, 40), -0.25), (pole + 1, y - 35, 6, 1))


# ---------------------------------------------------------------- industries

def windmill(surface, b, ox, oy):
    """A post mill: a planked body on a trestle, turned into the wind, four lattice sails clothed in canvas."""
    x, y = round(b.x - ox), round(b.y - oy)
    turn = b.extra.get("turn", 0.3)
    cast_shadow(surface, x - 4, x + 4, y, 10)
    for leg in (-5, 5):
        pygame.draw.line(surface, WOOD_DARK, (x, y - 8), (x + leg, y))
    pygame.draw.line(surface, WOOD_DARK, (x - 5, y), (x + 5, y))
    pygame.draw.line(surface, WOOD_DARK, (x, y), (x, y - 11), 2)
    body = pygame.Rect(x - 5, y - 23, 10, 13)
    block(surface, (164, 126, 82), body, boards(2))
    surface.fill(DARK, (x - 1, y - 15, 3, 4))
    painted(surface, (110, 80, 54), ((body.x - 1, body.y + 1), (body.right, body.y + 1), (body.right - 2, body.y - 4),
                                     (body.x + 1, body.y - 4)), courses())
    hub = Vector2(x, body.y + 2)
    for index in range(4):
        arm = Vector2(0, -15).rotate(turn * 57 + 40 + index * 90)
        side = Vector2(-arm.y, arm.x).normalize() * 4
        pygame.draw.line(surface, WOOD_DARK, hub, hub + arm, 2)
        sail = (hub + arm * 0.25, hub + arm, hub + arm + side, hub + arm * 0.25 + side)
        pygame.draw.polygon(surface, (238, 228, 206), sail)
        for t in (0.45, 0.65, 0.85):
            pygame.draw.line(surface, (176, 156, 126), hub + arm * t, hub + arm * t + side)
        pygame.draw.line(surface, (176, 156, 126), hub + arm * 0.25 + side * 0.5, hub + arm + side * 0.5)
        pygame.draw.polygon(surface, (96, 74, 54), sail, 1)
    pygame.draw.circle(surface, INK, hub, 2)


def sheepfold(surface, b, ox, oy):
    """A ring of dry-stone wall with sheep (goats in the south) inside, and the shepherd's hut by the gate."""
    x, y = round(b.x - ox), round(b.y - oy)
    cx, cy, rx, ry = x - 5, y - 6, 10, 5
    stones = []
    for n in range(26):
        angle = 2 * pi * n / 26
        if 0.15 < angle < 0.55:  # the gate
            continue
        stones.append((round(cx + rx * cos(angle)), round(cy + ry * sin(angle))))
    back = sorted((s for s in stones if s[1] <= cy), key=lambda s: s[1])
    front = sorted((s for s in stones if s[1] > cy), key=lambda s: s[1])
    flock = ((-4, -2), (0, -3), (3, -1), (-6, 1), (-1, 1), (4, 2))

    def stone(sx, sy):
        surface.fill((112, 106, 98), (sx - 1, sy - 1, 3, 3))
        surface.fill((186, 180, 168), (sx - 1, sy - 2, 3, 2))
        surface.set_at((sx - 1, sy - 2), (214, 208, 196))

    for s in back:
        stone(*s)
    north = b.style == "north"
    for n, (dx, dy) in enumerate(flock):
        coat = (240, 236, 224) if north else ((80, 62, 50), (204, 188, 156), (150, 110, 74))[n % 3]
        sx, sy = cx + dx, cy + dy
        surface.fill(shade(coat, -0.25), (sx, sy, 4, 2))
        surface.fill(coat, (sx, sy - 1, 4, 2))
        surface.fill((54, 46, 42), (sx + (4 if n % 2 else -1), sy - 1, 1, 2))
    for s in front:
        stone(*s)
    hut = x + 8
    cast_shadow(surface, hut, hut + 9, y, 10)
    cottage(surface, hut, y, 9, 7, (204, 186, 150), (150, 92, 54), rise=5, door=hut + 3, wall_texture=bricks(3, 5))


def salt_pans(surface, b, ox, oy):
    """A grid of shallow pans in a timber frame, the brine drying white, little heaps of raked salt
    along the front."""
    x, y = round(b.x - ox), round(b.y - oy)
    frame = pygame.Rect(x - 15, y - 19, 30, 17)
    pygame.draw.rect(surface, (96, 70, 46), frame)
    for row in range(3):
        for col in range(4):
            px, py = frame.x + 2 + col * 7, frame.y + 2 + row * 5
            dry = (row * 2 + col) % 4
            brine = ((126, 176, 200), (164, 204, 220), (206, 228, 234), (240, 244, 240))[dry]
            surface.fill(brine, (px, py, 5, 3))
            surface.fill(shade(brine, 0.4), (px, py, 2, 1))
    pygame.draw.rect(surface, INK, frame, 1)
    pygame.draw.line(surface, (150, 112, 74), (frame.x + 1, frame.y + 1), (frame.right - 2, frame.y + 1))
    for hx in range(frame.x + 3, frame.right - 2, 6):
        pygame.draw.polygon(surface, (248, 248, 242), ((hx - 2, y + 1), (hx + 2, y + 1), (hx, y - 2)))
        pygame.draw.line(surface, (186, 186, 178), (hx + 1, y), (hx + 2, y + 1))


def lumber_camp(surface, b, ox, oy):
    """A woodcutters' hut, a stack of sawn logs showing their ends, and a charcoal clamp smoking under turf."""
    x, y = round(b.x - ox), round(b.y - oy)
    cast_shadow(surface, x - 15, x - 4, y - 7, 8)
    cottage(surface, x - 15, y - 7, 11, 6, (140, 100, 62), (104, 80, 58), rise=4, door=x - 12,
            wall_texture=boards(2))
    for row, count in ((0, 4), (1, 3)):
        for n in range(count):
            lx, ly = x - 13 + n * 4 + row * 2, y - row * 3
            pygame.draw.circle(surface, (176, 120, 64), (lx, ly), 2)
            pygame.draw.circle(surface, INK, (lx, ly), 2, 1)
            surface.set_at((lx, ly), (222, 176, 112))
    clamp = pygame.Rect(x + 2, y - 10, 13, 10)
    pygame.draw.ellipse(surface, (56, 50, 46), clamp)
    for n in range(8):
        surface.set_at((clamp.x + 2 + (n * 5) % 9, clamp.y + 3 + (n * 3) % 5), (92, 84, 76))
    pygame.draw.ellipse(surface, (84, 78, 70), (clamp.x + 2, clamp.y + 1, 5, 3))
    pygame.draw.ellipse(surface, INK, clamp, 1)
    puffs(surface, clamp.centerx, clamp.y - 1, 5)
    for n in range(3):  # a bundle of billets
        surface.fill((150, 110, 66), (x + 3 + n * 2, y + 1, 1, 2))


def mine(surface, b, ox, oy):
    """An adit driven into the rock under a timber frame, a hoist with its bucket, and a heap of ore."""
    x, y = round(b.x - ox), round(b.y - oy)
    rock = (124, 110, 118)
    painted(surface, rock, ((x - 17, y - 2), (x - 14, y - 15), (x - 7, y - 21), (x + 3, y - 20), (x + 8, y - 12),
                            (x + 6, y - 2)), lambda cx, cy: 0.15 if (cx + cy * 2) % 9 == 0 else (
        -0.15 if (cx * 3 + cy) % 7 == 0 else None), edge=shade(rock, -0.4))
    adit = pygame.Rect(x - 10, y - 10, 9, 10)
    surface.fill((18, 14, 14), (adit.x + 1, adit.y + 2, adit.w - 2, adit.h - 2))
    for px in (adit.x, adit.right - 2):
        block(surface, WOOD, (px, adit.y + 1, 2, adit.h), lit=False)
    block(surface, WOOD, (adit.x - 2, adit.y - 1, adit.w + 4, 3), lit=False)
    pygame.draw.line(surface, (112, 100, 92), (adit.x + 2, y), (adit.x + 2, y + 2))
    pygame.draw.line(surface, (112, 100, 92), (adit.right - 3, y), (adit.right - 3, y + 2))
    pole = x + 4
    pygame.draw.line(surface, WOOD_DARK, (pole, y), (pole, y - 14), 2)
    pygame.draw.line(surface, WOOD_DARK, (pole - 5, y - 14), (pole + 2, y - 14), 2)
    pygame.draw.line(surface, INK, (pole - 4, y - 13), (pole - 4, y - 9))
    block(surface, (150, 112, 70), (pole - 6, y - 9, 4, 4), lit=False)
    for n, (dx, dy) in enumerate(((0, 0), (3, 0), (6, 0), (9, 0), (2, -2), (5, -2), (8, -2), (4, -4), (7, -4))):
        ox_, oy_ = x + 7 + dx, y + dy
        pygame.draw.circle(surface, (60, 58, 62), (ox_, oy_), 2)
        surface.set_at((ox_ - 1, oy_ - 1), (116, 112, 118))


def quarry(surface, b, ox, oy):
    """Terraces of pale stone cut back into the hill, squared blocks waiting, and shear-legs lifting one."""
    x, y = round(b.x - ox), round(b.y - oy)
    pale = (222, 214, 192) if b.style == "north" else (232, 214, 172)
    for step in range(3):  # the terraces, each a lit top and a cut face
        top = y - 21 + step * 6
        left, right = x - 17 + step * 3, x + 12 - step * 3
        surface.fill(shade(pale, 0.2), (left, top, right - left, 2))
        block(surface, shade(pale, -0.06 - 0.04 * step), (left, top + 2, right - left, 5),
              lambda cx, cy: -0.25 if cx % 5 == 4 else (-0.12 if cy == 2 and cx % 3 == 0 else None),
              edge=shade(pale, -0.5))
    for bx, by in ((x - 10, y + 1), (x - 6, y + 1), (x - 8, y - 2)):
        block(surface, pale, (bx, by - 3, 4, 4), lambda cx, cy: 0.2 if cy == 0 else None,
              edge=shade(pale, -0.5))
    legs = (x + 9, y - 14)
    pygame.draw.line(surface, WOOD_DARK, (x + 5, y + 1), legs, 2)
    pygame.draw.line(surface, WOOD_DARK, (x + 13, y + 1), legs, 2)
    pygame.draw.line(surface, WOOD_DARK, legs, (legs[0] - 4, legs[1] - 2))
    pygame.draw.line(surface, INK, (legs[0] - 3, legs[1] - 1), (legs[0] - 3, y - 6))
    block(surface, pale, (legs[0] - 5, y - 6, 4, 4), edge=shade(pale, -0.5))


def vineyard(surface, b, ox, oy):
    """Rows of vines trained on stakes, running up the slope, and a press house."""
    x, y = round(b.x - ox), round(b.y - oy)
    for row in range(4):
        for n in range(8):
            vx, vy = x - 19 + row * 2 + n * 2, y - 1 - row * 6 - n
            if n in (0, 7):
                pygame.draw.line(surface, WOOD_DARK, (vx, vy), (vx, vy - 4))
            surface.fill((56, 92, 44), (vx, vy - 4, 3, 3))
            surface.set_at((vx, vy - 4), (110, 150, 70))
            surface.set_at((vx + 2, vy - 2), (40, 70, 36))
            if (n + row) % 3 == 0:
                surface.set_at((vx + 1, vy - 2), (96, 40, 84))
    cast_shadow(surface, x + 7, x + 15, y, 10)
    cottage(surface, x + 7, y, 8, 7, (226, 214, 186), STYLES[b.style]["roof"], rise=4, door=x + 9)


def tenter_yard(surface, b, ox, oy):
    """A dyers' yard: lengths of red, blue and undyed broadcloth stretched to dry on tenter frames."""
    x, y = round(b.x - ox), round(b.y - oy)
    cloths = ((170, 44, 44), (60, 90, 168), (232, 224, 200))
    for row, cloth in enumerate(cloths):
        ry = y - 18 + row * 7
        left, right = x - 13, x + 13
        cast_shadow(surface, left, right, ry + 5, 5, 3)
        pygame.draw.line(surface, WOOD_DARK, (left - 1, ry), (right + 1, ry))
        pygame.draw.line(surface, WOOD_DARK, (left - 1, ry + 5), (right + 1, ry + 5))
        block(surface, cloth, (left + 1, ry + 1, right - left - 1, 4),
              lambda cx, cy: -0.14 if cx % 3 == 0 else (0.15 if cy == 0 else None), edge=shade(cloth, -0.45))
        for post in (left, right):
            pygame.draw.line(surface, (100, 72, 48), (post, ry - 1), (post, ry + 6))
            surface.set_at((post, ry - 1), (150, 110, 70))


def palm_grove(surface, b, ox, oy):
    """Date palms heavy with fruit, watered by a stone-lined channel."""
    x, y = round(b.x - ox), round(b.y - oy)
    channel = ((x - 16, y), (x - 6, y), (x - 6, y - 4), (x + 2, y - 4), (x + 2, y - 8), (x + 10, y - 8))
    pygame.draw.lines(surface, (178, 166, 140), False, channel, 4)
    pygame.draw.lines(surface, (86, 156, 178), False, channel, 2)
    for px, py, tall in ((-11, -6, 15), (3, -11, 16), (-4, -2, 11), (12, -1, 15)):
        foot = (x + px, y + py)
        top = (foot[0] + 1, foot[1] - tall)
        cast_shadow(surface, foot[0] - 1, foot[0] + 1, foot[1], 6, 4)
        for t in range(0, tall, 2):
            surface.fill((126, 92, 58), (foot[0] + (t * 1) // tall, foot[1] - t - 1, 2, 2))
            surface.set_at((foot[0] + (t * 1) // tall + 1, foot[1] - t - 1), (86, 62, 40))
        for dx, dy, ex, ey in ((-6, 1, -7, 4), (6, 1, 7, 4), (-5, -2, -7, 0), (5, -2, 7, 0), (-2, -4, -3, -3),
                               (2, -4, 3, -3), (0, -4, 0, -4)):
            pygame.draw.line(surface, (44, 100, 46), top, (top[0] + dx, top[1] + dy))
            pygame.draw.line(surface, (90, 150, 66), top, (top[0] + dx, top[1] + dy - 1))
            surface.set_at((top[0] + ex, top[1] + ey), (44, 100, 46))
        for dx in (-2, 1):
            surface.fill((214, 128, 44), (top[0] + dx, top[1] + 1, 2, 2))
            surface.set_at((top[0] + dx, top[1] + 2), (160, 80, 30))


def incense_grove(surface, b, ox, oy):
    """Frankincense trees, low and gnarled under flat crowns, on stony ground; their bark is cut for the resin."""
    x, y = round(b.x - ox), round(b.y - oy)
    for rx, ry in ((-15, 0), (12, 2), (-2, 2), (9, -17)):
        pygame.draw.ellipse(surface, (176, 168, 152), (x + rx, y + ry - 2, 4, 3))
        surface.set_at((x + rx + 1, y + ry - 2), (214, 208, 196))
    for tx, ty in ((-8, -10), (6, -6), (-3, 0)):
        foot = (x + tx, y + ty)
        cast_shadow(surface, foot[0] - 2, foot[0] + 2, foot[1], 6, 4)
        pygame.draw.line(surface, (104, 76, 52), foot, (foot[0], foot[1] - 4), 2)
        pygame.draw.line(surface, (104, 76, 52), (foot[0], foot[1] - 3), (foot[0] - 4, foot[1] - 7))
        pygame.draw.line(surface, (104, 76, 52), (foot[0], foot[1] - 3), (foot[0] + 4, foot[1] - 7))
        surface.set_at((foot[0] + 1, foot[1] - 2), (240, 226, 170))
        for cx, cy in ((-6, -8), (-3, -9), (0, -9), (3, -9), (6, -8), (-1, -8)):
            pygame.draw.ellipse(surface, (70, 94, 40), (foot[0] + cx - 2, foot[1] + cy - 1, 5, 3))
        for cx, cy in ((-5, -10), (-2, -10), (1, -10), (4, -10)):
            pygame.draw.ellipse(surface, (118, 146, 62), (foot[0] + cx - 1, foot[1] + cy, 4, 2))
            surface.set_at((foot[0] + cx, foot[1] + cy), (168, 186, 92))


def kiln(surface, b, ox, oy):
    """A potter's beehive kiln of brick, fired and smoking, with jars set out round it to cool."""
    x, y = round(b.x - ox), round(b.y - oy)
    cast_shadow(surface, x - 7, x + 7, y, 12)
    dome = pygame.Rect(x - 8, y - 15, 16, 17)
    layer = pygame.Surface(dome.size, pygame.SRCALPHA)
    pygame.draw.ellipse(layer, (168, 96, 62), (0, 0, dome.w, dome.h + 6))
    mask = pygame.mask.from_surface(layer)
    for row in range(dome.h):
        for col in range(dome.w):
            if mask.get_at((col, row)):
                if row % 3 == 2 or (col + (row // 3) * 2) % 4 == 0:
                    layer.set_at((col, row), (122, 66, 44))
                elif col > dome.w * 0.7:
                    layer.set_at((col, row), (140, 78, 52))
                elif col < dome.w * 0.35 and row < dome.h * 0.5:
                    layer.set_at((col, row), (196, 124, 84))
    surface.blit(layer, dome.topleft)
    pygame.draw.arc(surface, INK, (dome.x, dome.y, dome.w, dome.h + 6), 0, pi)
    pygame.draw.line(surface, INK, (dome.x, y - 3), (dome.x, y + 1))
    pygame.draw.line(surface, INK, (dome.right - 1, y - 3), (dome.right - 1, y + 1))
    pygame.draw.line(surface, INK, (dome.x, y + 1), (dome.right - 1, y + 1))
    arch(surface, x - 2, y + 1, 5, 6, (40, 18, 12))
    surface.fill((246, 160, 50), (x - 1, y - 2, 3, 3))
    surface.set_at((x, y - 3), (255, 228, 120))
    puffs(surface, x + 1, dome.y - 2, 5)
    for jx, jy in ((x - 12, y + 1), (x + 11, y), (x + 14, y + 2), (x + 10, y - 4)):
        jar(surface, jx, jy)


def fishery(surface, b, ox, oy):
    """A fisherman's hut on stilts at the water's edge under its thatch, and a rack of fish drying."""
    x, y = round(b.x - ox), round(b.y - oy)
    cast_shadow(surface, x - 15, x - 1, y, 12)
    for px in (x - 15, x - 9, x - 3):
        pygame.draw.line(surface, WOOD_DARK, (px, y - 2), (px, y + 3), 2)
    block(surface, (150, 110, 70), (x - 17, y - 4, 16, 2), boards(2), lit=False)
    left = x - 15
    block(surface, (214, 200, 166), (left, y - 12, 12, 9))
    surface.fill(DARK, (left + 5, y - 9, 3, 5))
    painted(surface, THATCH, ((left - 2, y - 11), (left + 13, y - 11), (left + 10, y - 18), (left + 1, y - 18)), straw)
    rack = pygame.Rect(x + 2, y - 14, 13, 12)
    for px in (rack.x, rack.right):
        pygame.draw.line(surface, WOOD_DARK, (px, rack.y), (px, rack.bottom), 2)
    pygame.draw.line(surface, WOOD_DARK, (rack.x, rack.y), (rack.right, rack.y))
    pygame.draw.line(surface, WOOD_DARK, (rack.x, rack.y + 7), (rack.right, rack.y + 7))
    for fx in range(rack.x + 2, rack.right - 1, 3):
        for top in (rack.y + 1, rack.y + 8):
            surface.fill((196, 204, 210), (fx, top, 2, 4))
            surface.set_at((fx, top), (120, 128, 136))
            surface.set_at((fx + 1, top + 3), (120, 128, 136))


# Every building: its painter and how far it reaches from its base, for clipping.
BUILDINGS = {
    "lot": (lot, 18), "pier": (pier, 120), "house": (house, 12),
    "market": (market, 18), "shipyard": (shipyard, 34), "bank": (counting_house, 20), "inn": (inn, 22),
    "chancery": (chancery, 24), "chandler": (chandler, 16), "charthouse": (chart_house, 30), "guildhall": (guildhall, 30),
    "church": (church, 24), "mosque": (mosque, 22), "crane": (crane, 22), "castle": (castle, 22),
    "windmill": (windmill, 20), "sheepfold": (sheepfold, 18), "salt_pans": (salt_pans, 16),
    "lumber_camp": (lumber_camp, 16), "mine": (mine, 18), "quarry": (quarry, 18), "vineyard": (vineyard, 20),
    "tenter_yard": (tenter_yard, 18), "palm_grove": (palm_grove, 20), "incense_grove": (incense_grove, 16),
    "kiln": (kiln, 18), "fishery": (fishery, 18),
}


@dataclass(frozen=True)
class Industry:
    key: str
    name: str
    produces: str
    terrains: str  # the chart tiles it can stand on
    styles: tuple = ("north", "levant", "south")
    coastal: bool = False  # needs the shore
    seas: tuple = ()  # the only seas it grows in, if it has any (frankincense is Arabian)
    goods: tuple = ()  # the market goods (goods.toml) it adds to, the first a port deals in; none can't be funded


# What each kind of ground can be put to. Investing in industry, and towns growing on their own, place these.
INDUSTRIES = (
    Industry("windmill", "Windmill", "flour", "FD", ("north",), goods=("grain", "food")),
    Industry("sheepfold", "Sheepfold", "wool", "DHFB,S", goods=("wool",)),
    Industry("salt_pans", "Salt pans", "salt", "f.:", coastal=True, goods=("salt",)),
    Industry("lumber_camp", "Timber and charcoal", "lumber", "TP", goods=("timber",)),
    Industry("mine", "Mine", "iron, tin and lead", "HA^", goods=("iron",)),
    Industry("quarry", "Quarry", "stone", "D^A", goods=("slate", "whetstones", "statuary")),
    Industry("vineyard", "Vineyard", "wine", "FB,", ("north", "south"), goods=("wine",)),
    Industry("tenter_yard", "Cloth yard", "cloth", "BF", ("north", "south"), goods=("cloth",)),
    Industry("palm_grove", "Date grove", "dates", '"', ("levant", "south"), goods=("dates",)),
    Industry("incense_grove", "Incense grove", "frankincense", ",S^", ("levant",), seas=("red_sea",),
             goods=("frankincense",)),
    Industry("kiln", "Potter's kiln", "pottery", ",.F", ("levant", "south")),
    Industry("fishery", "Fishery", "fish", ".fFBD\",", coastal=True, goods=("herring", "food")),
)
INDUSTRY = {industry.key: industry for industry in INDUSTRIES}


def industry_count(prosperity):
    """How many industries a town supports: one, and another for every so many points of prosperity
    (data/economy.toml)."""
    return 1 + prosperity // ECONOMY["towns"]["prosperity_per_industry"]


# ---------------------------------------------------------------- laying out a town

def lay_out(chart, sea, port, prosperity=None, invested=()):
    """Place the port's pier, amenities, landmarks, houses and industries. invested is extra industry
    keys a player has paid for; they take sites after the town's own."""
    info = sea.port(port.name)
    style = sea.look(port.name)
    palette = STYLES[style]
    random = Random(seed_of(sea.key, port.name))
    dock = port.position
    cols, rows = chart.size

    def land(x, y):
        return 0 <= x < cols and 0 <= y < rows and chart.is_land(x, y)

    def water_sides(x, y):
        return [(dx, dy) for dx, dy in ((0, 1), (1, 0), (0, -1), (-1, 0)) if not land(x + dx, y + dy)]

    def centre(tile):
        return Vector2(tile[0] + 0.5, tile[1] + 0.5)

    near = [(x, y) for y in range(int(dock.y) - 9, int(dock.y) + 10) for x in range(int(dock.x) - 9, int(dock.x) + 10)
            if land(x, y)]
    if not near:
        return Town(port.name, None, [], set(), [])
    shore = [tile for tile in near if water_sides(*tile)]
    landing = min(shore or near, key=lambda tile: centre(tile).distance_squared_to(dock))
    lots = sorted((tile for tile in near if centre(tile).distance_to(centre(landing)) <= 4.2),
                  key=lambda tile: centre(tile).distance_to(centre(landing)) + random.uniform(0, 0.4))
    used = {landing}
    buildings, labels = [], []

    def art(tile, dx=0.5, dy=0.75):
        return tile[0] * CELL + dx * CELL, tile[1] * CELL + dy * CELL

    def take(prefer=None, coast=None):
        for tile in lots:
            if tile in used:
                continue
            if coast is not None and bool(water_sides(*tile)) != coast:
                continue
            if prefer and not prefer(tile):
                continue
            used.add(tile)
            return tile
        return None

    # The pier runs from the anchorage to the landing's waterfront, with a stone quay along it.
    side = min(water_sides(*landing) or [(0, 1)],
               key=lambda s: (centre(landing) + Vector2(s) * 0.5).distance_squared_to(dock))
    edge = (centre(landing) + Vector2(side) * 0.42) * CELL
    across = Vector2(-side[1], side[0]) * CELL * 0.45
    buildings.append(Building("lot", *art(landing, 0.5, 0.5), style, colours=(palette["paving"],), ground=True))
    buildings.append(Building("pier", 0, 0, style, ground=True,
                              extra={"start": tuple(edge), "end": tuple(dock * CELL),
                                     "quay": (tuple(edge - across), tuple(edge + across))}))
    if "crane" in info.landmarks:
        spot = edge - Vector2(side) * 6 + across * 0.55
        buildings.append(Building("crane", spot.x, spot.y, style, extra={"toward": side}))

    def place(kind, tile, label="", **extra):
        buildings.append(Building("lot", *art(tile, 0.5, 0.5), style, colours=(palette["ground"],), ground=True))
        x, y = art(tile)
        buildings.append(Building(kind, x, y, style, label=label, extra=extra))
        if label:
            labels.append(((x, y - 30), label, "amenity"))

    if "shipwright" in info.amenities:
        tile = take(coast=True) or take()
        if tile:
            toward = water_sides(*tile)
            toward = toward[0] if toward else side
            place("shipyard", tile, AMENITY_LABELS["shipwright"], toward=toward)
    if "market" in info.amenities:
        tile = take(coast=False) or take()
        if tile:
            place("market", tile, AMENITY_LABELS["market"])
    if "chandler" in info.amenities:
        tile = take(coast=True) or take()  # by the water, where the ships are fitted out
        if tile:
            place("chandler", tile, AMENITY_LABELS["chandler"])
    if "bank" in info.amenities:
        tile = take(coast=False) or take()
        if tile:
            place("bank", tile, AMENITY_LABELS["bank"])
    if "inn" in info.amenities:
        tile = take() or None
        if tile:
            place("inn", tile, "Funduq" if style == "levant" else AMENITY_LABELS["inn"])
    if "market" in info.amenities:  # every port with a market has a guildhall, the wakala in the Levant
        tile = take(coast=False) or take()
        if tile:
            place("guildhall", tile, "Wakala" if style == "levant" else AMENITY_LABELS["guildhall"])
    if "chancery" in info.amenities:
        from nations import NATIONS
        tile = take(coast=False) or take()
        if tile:
            place("chancery", tile, "Dīwān" if style == "levant" else AMENITY_LABELS["chancery"],
                  flag=NATIONS[info.nation].pixels())
    if "charthouse" in info.amenities:
        tile = take(coast=False) or take()
        if tile:
            place("charthouse", tile, CHART_HOUSE_LABELS.get(style, AMENITY_LABELS["charthouse"]))
    for landmark in info.landmarks:
        if landmark == "crane":
            continue
        tile = take(coast=False) or take()
        if tile:
            place(landmark, tile)

    # Houses fill the town's remaining lots, two or three to a lot.
    roof, wall, timber = info.town.colours
    for _ in range(max(3, info.town.radius - 3)):
        tile = take()
        if tile is None:
            break
        buildings.append(Building("lot", *art(tile, 0.5, 0.5), style, colours=(palette["ground"],), ground=True))
        for slot in range(random.randint(2, 3)):
            dx, dy = ((0.28, 0.42), (0.72, 0.5), (0.5, 0.95))[slot]
            w = random.randint(8, 12)
            buildings.append(Building(
                "house", tile[0] * CELL + dx * CELL + random.uniform(-2, 2), tile[1] * CELL + dy * CELL, style,
                colours=(shade(roof, random.uniform(-0.12, 0.1)), shade(wall, random.uniform(-0.08, 0.06)), timber),
                extra={"w": w, "h": random.randint(6, 9), "r": random.randint(5, 8), "chimney": random.random() < 0.4,
                       "timbered": random.random() < 0.6, "gable_front": random.random() < 0.35}))

    # The country round about: industries on the ground that suits them.
    level = info.sailors if prosperity is None else prosperity
    wanted = [industry for industry in INDUSTRIES
              if style in industry.styles and (not industry.seas or sea.key in industry.seas)]
    random.shuffle(wanted)
    keys = [industry.key for industry in wanted][:industry_count(level)] + list(invested)
    reserved = set(used)
    ring = [(x, y) for (x, y) in near if (x, y) not in used and 2.5 <= centre((x, y)).distance_to(dock) <= 8.5
            and all(land(x + dx, y + dy) or (dx, dy) in ((0, 1), (1, 0), (0, -1), (-1, 0))
                    for dx in (-1, 0, 1) for dy in (-1, 0, 1))]
    random.shuffle(ring)
    for key in keys:
        industry = INDUSTRY[key]
        sites = [tile for tile in ring if tile not in reserved and chart.rows[tile[1]][tile[0]] in industry.terrains
                 and bool(water_sides(*tile)) == industry.coastal
                 and not any((tile[0] + dx, tile[1] + dy) in reserved for dx in (-1, 0, 1) for dy in (-1, 0, 1))]
        if not sites:
            continue
        tile = sites[0]
        reserved.add(tile)
        x, y = art(tile, 0.5, 0.8)
        buildings.append(Building(key, x, y, style, label=industry.name, extra={"turn": random.random()}))
        labels.append(((x, y - 28), industry.name, "industry"))
    buildings.sort(key=lambda b: (not b.ground, b.y))
    return Town(port.name, landing, buildings, reserved, labels)


def draw_buildings(surface, buildings, origin, area=None):
    """Paint the buildings that reach into area (art pixels), with origin the surface's top-left."""
    ox, oy = origin
    for building in buildings:
        if area is not None and building.kind != "pier" and not area.colliderect(building.bounds):
            continue
        BUILDINGS[building.kind][0](surface, building, ox, oy)
