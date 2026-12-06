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
from math import pi, sin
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
                  "inn": "Inn", "chancery": "Chancery", "guildhall": "Guildhall"}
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
    """A paved square: stalls under striped awnings, sacks and barrels, and a market cross or a well."""
    x, y = round(b.x - ox), round(b.y - oy)
    style = STYLES[b.style]
    pygame.draw.ellipse(surface, style["paving"], (x - 14, y - 16, 28, 20))
    random = Random(seed_of("market", b.x, b.y))
    for _ in range(40):
        surface.set_at((x + random.randint(-11, 11), y - 6 + random.randint(-7, 7)), shade(style["paving"], -0.1))
    if b.style == "north":
        outline_rect(surface, style["stone"], (x - 1, y - 17, 3, 11))  # the market cross
        pygame.draw.line(surface, style["stone"], (x - 2, y - 15), (x + 2, y - 15))
    else:
        pygame.draw.ellipse(surface, style["stone"], (x - 3, y - 9, 7, 4))
        pygame.draw.ellipse(surface, INK, (x - 3, y - 9, 7, 4), 1)
        surface.fill((40, 80, 96), (x - 1, y - 8, 3, 2))
    light, stripe = style["awning"]
    for sx, sy in ((-9, -10), (8, -10), (-8, 0), (9, 1)):
        stall_x, stall_y = x + sx, y + sy
        outline_rect(surface, (120, 82, 50), (stall_x - 4, stall_y - 2, 8, 3))
        for px in (stall_x - 4, stall_x + 3):
            pygame.draw.line(surface, INK, (px, stall_y - 2), (px, stall_y - 6))
        for ax in range(8):
            surface.fill(stripe if ax % 2 else light, (stall_x - 4 + ax, stall_y - 8, 1, 3))
        pygame.draw.line(surface, INK, (stall_x - 5, stall_y - 8), (stall_x + 4, stall_y - 8))
        goods = random.choice(((196, 160, 96), (120, 70, 40), (180, 60, 40), (90, 110, 60)))
        surface.fill(goods, (stall_x - 3, stall_y - 3, 2, 1))
        surface.fill(shade(goods, -0.3), (stall_x + 1, stall_y - 3, 2, 1))
    for bx in (-13, 12):
        pygame.draw.ellipse(surface, (118, 82, 48), (x + bx - 1, y - 5, 4, 5))
        pygame.draw.ellipse(surface, INK, (x + bx - 1, y - 5, 4, 5), 1)


def shipyard(surface, b, ox, oy):
    """A slipway running down into the water with a half-built hull on it, a shed, and stacked timber."""
    x, y = round(b.x - ox), round(b.y - oy)
    style = STYLES[b.style]
    toward = Vector2(b.extra["toward"])
    across = Vector2(-toward.y, toward.x)
    base = Vector2(x, y - 6)
    # The slip: timbers laid across, running from the yard into the water.
    for step in range(-4, 22, 2):
        point = base + toward * step
        pygame.draw.line(surface, (120, 88, 58), point - across * 5, point + across * 5)
    # The hull on the stocks: keel, ribs, and a few strakes planked up.
    keel_a, keel_b = base + toward * 1, base + toward * 17
    for step in range(0, 17, 2):
        point = keel_a.lerp(keel_b, step / 16)
        half = 4.2 * sin(pi * (step + 1) / 18)
        pygame.draw.line(surface, (176, 132, 84), point - across * half + (0, -3), point + across * half + (0, -3))
        pygame.draw.line(surface, (92, 64, 40), point + across * half + (0, -3), point + across * half)
    pygame.draw.line(surface, (70, 48, 32), keel_a + (0, -1), keel_b + (0, -1), 2)
    stem = keel_b + toward * 2 + (0, -7)
    pygame.draw.line(surface, (92, 64, 40), keel_b, stem, 2)
    # A shed open on one side, timber stacks and a sawpit.
    shed = pygame.Rect(x - 13, y - 22, 11, 8)
    outline_rect(surface, shade(style["timber"], 0.1), (shed.x, shed.y + 3, shed.w, 5))
    poly(surface, (110, 96, 80) if b.style == "north" else style["roof"],
         ((shed.x - 1, shed.y + 3), (shed.right, shed.y + 3), (shed.right - 2, shed.y), (shed.x + 1, shed.y)))
    for row in range(3):
        for col in range(4 - row):
            cx, cy = x + 7 + col * 2 + row, y - 16 - row * 2
            pygame.draw.circle(surface, (164, 120, 72), (cx, cy), 1)
            surface.set_at((cx, cy), (204, 170, 110))
    surface.fill((60, 44, 32), (x + 6, y - 6, 6, 2))
    sign(surface, shed.right, shed.y + 2, "ship", style["sign"])


def counting_house(surface, b, ox, oy):
    """The bankers' house: tall, of dressed stone, two storeys of windows, a strongroom door and a coin sign."""
    x, y = round(b.x - ox), round(b.y - oy)
    style = STYLES[b.style]
    ground_shadow(surface, x, y, 20)
    left, w, h = x - 10, 20, 15
    outline_rect(surface, style["stone"], (left, y - h, w, h + 1))
    for row in range(y - h + 3, y, 4):
        pygame.draw.line(surface, shade(style["stone"], -0.1), (left + 1, row), (left + w - 2, row))
    window_row(surface, left + 3, left + w - 2, y - h + 3, step=4)
    window_row(surface, left + 3, left + w - 2, y - h + 8, step=4)
    pygame.draw.ellipse(surface, (54, 38, 30), (x - 2, y - 6, 5, 6))
    surface.fill((54, 38, 30), (x - 2, y - 3, 5, 3))
    if b.style == "north":
        # A stepped gable, as on the Flemish and Hanse merchants' houses.
        steps = ((left, 0), (left + 3, 3), (left + 6, 6), (left + 9, 9))
        for sx, rise in steps:
            outline_rect(surface, style["stone"], (sx, y - h - rise - 3, w - (sx - left) * 2, 4))
        surface.fill((200, 160, 70), (x - 1, y - h - 14, 2, 2))
    else:
        outline_rect(surface, style["roof"], (left, y - h - 3, w, 4))
        for cx in range(left + 1, left + w - 1, 3):
            surface.fill(style["stone"], (cx, y - h - 5, 2, 2))
        outline_rect(surface, style["timber"], (left + 2, y - h + 6, 5, 5))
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


def inn(surface, b, ox, oy):
    """An inn with its sign out and barrels at the door; in the south, a walled funduq round a courtyard."""
    x, y = round(b.x - ox), round(b.y - oy)
    style = STYLES[b.style]
    if b.style == "north":
        ground_shadow(surface, x, y, 20)
        left, w, h, r = x - 10, 20, 9, 8
        outline_rect(surface, (214, 200, 168), (left, y - h, w, h + 1))
        for tx in range(left + 2, left + w - 1, 3):
            pygame.draw.line(surface, style["timber"], (tx, y - h + 1), (tx, y - 1))
        pygame.draw.line(surface, style["timber"], (left + 1, y - h // 2), (left + w - 2, y - h // 2))
        poly(surface, (176, 150, 90), ((left - 2, y - h), (left + w + 1, y - h), (left + w - 3, y - h - r),
                                       (left + 2, y - h - r)))  # thatch
        for ry in range(y - h - r + 2, y - h, 2):
            pygame.draw.line(surface, (150, 124, 72), (left + 1, ry), (left + w - 2, ry))
        surface.fill((40, 30, 26), (x - 1, y - 5, 3, 5))
        window_row(surface, left + 2, left + w - 2, y - h + 2, (230, 190, 100), step=5)
    else:
        left, w, h = x - 12, 24, 7
        outline_rect(surface, style["stone"], (left, y - h - 10, w, 10))  # the courtyard behind its wall
        surface.fill(style["ground"], (left + 2, y - h - 8, w - 4, 7))
        outline_rect(surface, style["stone"], (left, y - h, w, h + 1))
        pygame.draw.ellipse(surface, (54, 38, 30), (x - 3, y - 7, 6, 8))
        surface.fill((54, 38, 30), (x - 3, y - 3, 6, 3))
        surface.fill((70, 110, 56), (left + 4, y - h - 9, 4, 3))  # a palm in the courtyard
        surface.set_at((left + 5, y - h - 6), (110, 80, 52))
        window_row(surface, left + 3, left + w - 2, y - h + 2, step=6)
    for bx in (x + 5, x + 8):
        pygame.draw.ellipse(surface, (118, 82, 48), (bx, y - 3, 3, 4))
    sign(surface, x - 9 if b.style == "north" else x - 10, y - 9, "tankard", style["sign"], side=-1)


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
    x, y = round(b.x - ox), round(b.y - oy)
    style = STYLES[b.style]
    stone, lead = style["stone"], (96, 102, 112)
    south = b.style == "south"
    if south:
        lead = style["roof"]  # a tiled roof and a squat belfry, not a lead spire
    ground_shadow(surface, x, y, 26)
    nave = pygame.Rect(x - 6, y - 10, 18, 11)
    outline_rect(surface, stone, nave)
    poly(surface, lead, ((nave.x - 1, nave.y), (nave.right, nave.y), (nave.right - 2, nave.y - 7),
                         (nave.x + 1, nave.y - 7)))
    for wx in range(nave.x + 3, nave.right - 1, 4):
        surface.fill((50, 46, 56), (wx, nave.y + 3, 1, 4))
        surface.set_at((wx, nave.y + 2), shade(stone, -0.2))
    tower = pygame.Rect(x - 13, y - 19, 8, 20)
    outline_rect(surface, stone, tower)
    surface.fill((50, 46, 56), (tower.x + 3, tower.y + 4, 2, 4))
    pygame.draw.ellipse(surface, (54, 38, 30), (tower.x + 2, tower.bottom - 6, 4, 6))
    spire = 6 if south else 17
    if south:
        surface.fill((50, 46, 56), (tower.x + 2, tower.y + 1, 4, 3))  # the open belfry
    poly(surface, lead, ((tower.x - 1, tower.y), (tower.right, tower.y), (tower.centerx, tower.y - spire)))
    pygame.draw.line(surface, shade(lead, 0.35), (tower.x, tower.y - 1), (tower.centerx, tower.y - spire + 1))
    pygame.draw.line(surface, (216, 182, 96), (tower.centerx, tower.y - spire - 4), (tower.centerx, tower.y - spire))
    pygame.draw.line(surface, (216, 182, 96), (tower.centerx - 1, tower.y - spire - 3),
                     (tower.centerx + 1, tower.y - spire - 3))


def mosque(surface, b, ox, oy):
    x, y = round(b.x - ox), round(b.y - oy)
    style = STYLES[b.style]
    stone = style["stone"]
    ground_shadow(surface, x, y, 24)
    hall = pygame.Rect(x - 8, y - 11, 18, 12)
    outline_rect(surface, stone, hall)
    for ax in range(hall.x + 2, hall.right - 2, 4):
        pygame.draw.ellipse(surface, (70, 56, 46), (ax, hall.y + 4, 3, 6))
        surface.fill((70, 56, 46), (ax, hall.y + 7, 3, 4))
    pygame.draw.ellipse(surface, shade(stone, 0.2), (hall.centerx - 6, hall.y - 7, 12, 12))
    pygame.draw.ellipse(surface, INK, (hall.centerx - 6, hall.y - 7, 12, 12), 1)
    surface.fill(stone, (hall.x + 1, hall.y, hall.w - 2, 4))
    pygame.draw.line(surface, INK, (hall.x, hall.y), (hall.right - 1, hall.y))
    tower = pygame.Rect(x - 14, y - 27, 5, 28)
    outline_rect(surface, stone, tower)
    outline_rect(surface, shade(stone, -0.1), (tower.x - 1, tower.y + 8, tower.w + 2, 2))
    pygame.draw.ellipse(surface, shade(stone, 0.25), (tower.x, tower.y - 3, 5, 5))
    surface.set_at((tower.centerx, tower.y - 5), (214, 176, 96))
    surface.fill((70, 56, 46), (tower.x + 2, tower.y + 3, 1, 3))


def crane(surface, b, ox, oy):
    """A treadwheel crane on the quay, its jib out over the water with a bale on the hook."""
    x, y = round(b.x - ox), round(b.y - oy)
    style = STYLES[b.style]
    toward = Vector2(b.extra.get("toward", (0, 1)))
    side = 1 if toward.x >= 0 else -1
    ground_shadow(surface, x, y, 12)
    outline_rect(surface, (120, 90, 62), (x - 5, y - 11, 10, 12))
    poly(surface, (96, 100, 106), ((x - 7, y - 11), (x + 6, y - 11), (x, y - 17)))
    pygame.draw.circle(surface, (150, 112, 70), (x - side * 6, y - 6), 5)
    pygame.draw.circle(surface, INK, (x - side * 6, y - 6), 5, 1)
    for angle in range(0, 180, 45):
        a = Vector2(5, 0).rotate(angle)
        pygame.draw.line(surface, (110, 80, 50), (x - side * 6 - a.x, y - 6 - a.y), (x - side * 6 + a.x, y - 6 + a.y))
    tip = (x + side * 15, y - 22)
    pygame.draw.line(surface, style["timber"], (x, y - 15), tip, 2)
    pygame.draw.line(surface, INK, tip, (tip[0], tip[1] + 12))
    outline_rect(surface, (196, 168, 120), (tip[0] - 2, tip[1] + 12, 4, 3))


def castle(surface, b, ox, oy):
    x, y = round(b.x - ox), round(b.y - oy)
    style = STYLES[b.style]
    stone = style["stone_dark"]
    ground_shadow(surface, x, y, 30)
    wall = pygame.Rect(x - 13, y - 11, 26, 12)
    outline_rect(surface, stone, wall)
    for cx in range(wall.x + 1, wall.right - 1, 3):
        outline_rect(surface, stone, (cx, wall.y - 2, 2, 3))
    pygame.draw.ellipse(surface, (40, 30, 26), (x - 3, y - 8, 6, 9))
    surface.fill((40, 30, 26), (x - 3, y - 4, 6, 4))
    for tx in (wall.x - 3, wall.right - 4):
        tower = pygame.Rect(tx, y - 19, 7, 20)
        outline_rect(surface, shade(stone, 0.1), tower)
        poly(surface, style["roof"], ((tower.x - 1, tower.y), (tower.right, tower.y), (tower.centerx, tower.y - 8)))
        surface.fill((40, 30, 26), (tower.centerx, tower.y + 5, 1, 3))
    pygame.draw.line(surface, INK, (wall.right, y - 27), (wall.right, y - 33))
    surface.fill((176, 44, 40), (wall.right + 1, y - 33, 5, 3))


# ---------------------------------------------------------------- industries

def windmill(surface, b, ox, oy):
    """A post mill: a timber body turned into the wind on a single post, four sails of cloth on lattices."""
    x, y = round(b.x - ox), round(b.y - oy)
    turn = b.extra.get("turn", 0.3)
    ground_shadow(surface, x, y, 12)
    for leg in (-4, 4):
        pygame.draw.line(surface, (90, 66, 46), (x, y - 9), (x + leg, y))
    pygame.draw.line(surface, (90, 66, 46), (x, y), (x, y - 10), 2)
    body = pygame.Rect(x - 4, y - 21, 8, 11)
    outline_rect(surface, (176, 150, 112), body)
    poly(surface, (120, 96, 72), ((body.x - 1, body.y), (body.right, body.y), (body.centerx, body.y - 4)))
    hub = Vector2(x, body.y + 3)
    for index in range(4):
        arm = Vector2(0, -13).rotate(turn * 57 + index * 90)
        side = Vector2(-arm.y, arm.x).normalize() * 2.5
        pygame.draw.line(surface, (70, 52, 38), hub, hub + arm)
        poly(surface, (230, 220, 196), (hub + arm * 0.3, hub + arm, hub + arm + side, hub + arm * 0.3 + side),
             (110, 96, 80))
    pygame.draw.circle(surface, INK, hub, 1)


def sheepfold(surface, b, ox, oy):
    """A wattle fold with sheep (or goats in the south) and a shepherd's hut."""
    x, y = round(b.x - ox), round(b.y - oy)
    random = Random(seed_of("fold", b.x, b.y))
    fold = pygame.Rect(x - 11, y - 12, 20, 12)
    pygame.draw.ellipse(surface, (150, 140, 96) if b.style == "north" else (190, 160, 110), fold)
    pygame.draw.ellipse(surface, (106, 78, 48), fold, 1)
    for _ in range(11):
        sx, sy = random.randint(fold.x + 3, fold.right - 4), random.randint(fold.y + 3, fold.bottom - 3)
        coat = (238, 234, 222) if b.style == "north" else random.choice(((70, 54, 44), (196, 180, 150)))
        surface.fill(coat, (sx, sy, 3, 2))
        surface.set_at((sx + 3, sy), (60, 50, 44))
    outline_rect(surface, (150, 124, 84), (x + 8, y - 7, 6, 6))
    poly(surface, (176, 150, 90), ((x + 7, y - 7), (x + 14, y - 7), (x + 10, y - 11)))


def salt_pans(surface, b, ox, oy):
    """Shallow pans in a grid, the brine drying white, heaps of salt raked up between them."""
    x, y = round(b.x - ox), round(b.y - oy)
    for row in range(3):
        for col in range(4):
            px, py = x - 13 + col * 7, y - 16 + row * 6
            wet = (row + col) % 3
            color = ((150, 176, 184), (196, 212, 214), (236, 238, 232))[wet]
            pygame.draw.rect(surface, (120, 104, 82), (px - 1, py - 1, 7, 6))
            surface.fill(color, (px, py, 5, 4))
    for hx in (x - 9, x + 6):
        poly(surface, (246, 246, 240), ((hx - 3, y + 2), (hx + 3, y + 2), (hx, y - 2)), (150, 150, 146))


def lumber_camp(surface, b, ox, oy):
    """Felled trunks stacked by a sawpit, and a charcoal clamp smoking under its turf."""
    x, y = round(b.x - ox), round(b.y - oy)
    for row in range(2):
        pygame.draw.line(surface, (120, 84, 52), (x - 12, y - 3 - row * 3), (x + 2, y - 3 - row * 3), 3)
        pygame.draw.circle(surface, (196, 160, 110), (x + 2, y - 3 - row * 3), 1)
    pygame.draw.ellipse(surface, (70, 62, 52), (x + 3, y - 10, 11, 8))
    pygame.draw.ellipse(surface, INK, (x + 3, y - 10, 11, 8), 1)
    for puff in range(3):
        pygame.draw.circle(surface, (196, 196, 190), (x + 8 + puff, y - 13 - puff * 3), 2 - puff // 2)
    outline_rect(surface, (110, 84, 56), (x - 11, y - 14, 7, 6))
    poly(surface, (120, 110, 90), ((x - 12, y - 14), (x - 3, y - 14), (x - 7, y - 18)))


def mine(surface, b, ox, oy):
    """A shaft under a timber headframe with its winch, a spoil heap, and the miners' hut."""
    x, y = round(b.x - ox), round(b.y - oy)
    poly(surface, (110, 100, 92), ((x + 2, y), (x + 15, y), (x + 9, y - 7)), (70, 64, 58))
    for _ in range(6):
        surface.set_at((x + 5 + _ * 2, y - 2 - _ % 3), (150, 140, 128))
    surface.fill((30, 26, 24), (x - 5, y - 3, 6, 3))
    for leg in (-6, 1):
        pygame.draw.line(surface, (100, 72, 48), (x + leg, y - 2), (x - 2, y - 14), 2)
    pygame.draw.circle(surface, (130, 96, 62), (x - 2, y - 14), 2)
    outline_rect(surface, (150, 130, 104), (x - 14, y - 8, 7, 7))
    poly(surface, (110, 100, 92), ((x - 15, y - 8), (x - 6, y - 8), (x - 10, y - 12)))


def quarry(surface, b, ox, oy):
    """Pale cut faces stepping into the hill, squared blocks, and shear-legs to lift them."""
    x, y = round(b.x - ox), round(b.y - oy)
    pale = (222, 214, 192) if b.style == "north" else (230, 206, 160)
    for step in range(3):
        rect = pygame.Rect(x - 13 + step * 2, y - 16 + step * 5, 24 - step * 4, 5)
        pygame.draw.rect(surface, shade(pale, -0.08 * step), rect)
        pygame.draw.line(surface, shade(pale, -0.35), rect.bottomleft, rect.bottomright)
    for bx in (x - 10, x - 6, x + 7):
        outline_rect(surface, pale, (bx, y, 3, 3), (120, 110, 96))
    pygame.draw.line(surface, (100, 72, 48), (x + 6, y), (x + 10, y - 12))
    pygame.draw.line(surface, (100, 72, 48), (x + 14, y), (x + 10, y - 12))
    pygame.draw.line(surface, INK, (x + 10, y - 12), (x + 10, y - 5))


def vineyard(surface, b, ox, oy):
    """Rows of vines on stakes, and a press house."""
    x, y = round(b.x - ox), round(b.y - oy)
    for row in range(5):
        ry = y - 16 + row * 4
        for vx in range(x - 13, x + 8, 3):
            surface.fill((64, 96, 48), (vx, ry, 2, 2))
            surface.set_at((vx, ry + 2), (100, 72, 48))
        if row % 2:
            surface.set_at((x - 10 + row * 3, ry + 1), (100, 40, 80))
    outline_rect(surface, (204, 186, 150), (x + 8, y - 8, 7, 7))
    poly(surface, STYLES[b.style]["roof"], ((x + 7, y - 8), (x + 16, y - 8), (x + 11, y - 12)))


def tenter_yard(surface, b, ox, oy):
    """A fulling and dyeing yard: lengths of dyed broadcloth stretched on tenter frames to dry."""
    x, y = round(b.x - ox), round(b.y - oy)
    colours = ((150, 40, 40), (44, 60, 110), (90, 110, 60), (200, 170, 80))
    for row in range(3):
        ry = y - 15 + row * 5
        cloth = colours[(row + int(b.x)) % 4]
        pygame.draw.line(surface, (90, 66, 46), (x - 13, ry + 3), (x + 3, ry + 3))
        surface.fill(cloth, (x - 12, ry, 14, 3))
        pygame.draw.line(surface, shade(cloth, 0.25), (x - 12, ry), (x + 1, ry))
        for post in (x - 13, x + 3):
            pygame.draw.line(surface, (70, 52, 38), (post, ry - 1), (post, ry + 4))
    outline_rect(surface, (170, 150, 120), (x + 6, y - 9, 8, 9))
    poly(surface, (150, 66, 46), ((x + 5, y - 9), (x + 15, y - 9), (x + 10, y - 14)))
    pygame.draw.circle(surface, (130, 96, 62), (x + 16, y - 4), 3, 1)  # the fulling mill's wheel


def palm_grove(surface, b, ox, oy):
    """A date grove in rows, watered by a channel from a well with its sweep."""
    x, y = round(b.x - ox), round(b.y - oy)
    pygame.draw.line(surface, (90, 140, 150), (x - 14, y - 2), (x + 12, y - 2))
    for row in range(2):
        for col in range(4):
            px, py = x - 11 + col * 7 + row * 3, y - 14 + row * 8
            pygame.draw.line(surface, (110, 80, 52), (px, py), (px, py + 5))
            for dx, dy in ((-3, 1), (3, 1), (-2, -1), (2, -1), (0, -2)):
                pygame.draw.line(surface, (70, 116, 58), (px, py), (px + dx, py + dy))
            surface.set_at((px, py + 1), (150, 90, 40))
    pygame.draw.circle(surface, (196, 180, 150), (x + 13, y - 4), 2)
    pygame.draw.line(surface, (100, 72, 48), (x + 13, y - 4), (x + 8, y - 12))


def incense_grove(surface, b, ox, oy):
    """Frankincense and myrrh: low gnarled trees tapped for their resin, and a drying floor."""
    x, y = round(b.x - ox), round(b.y - oy)
    random = Random(seed_of("incense", b.x, b.y))
    for _ in range(6):
        tx, ty = x + random.randint(-12, 10), y + random.randint(-14, -2)
        pygame.draw.line(surface, (120, 100, 80), (tx, ty + 3), (tx - 1, ty))
        pygame.draw.line(surface, (120, 100, 80), (tx, ty + 1), (tx + 2, ty - 1))
        surface.fill((110, 120, 70), (tx - 2, ty - 2, 5, 2))
        surface.set_at((tx, ty + 2), (240, 224, 170))
    pygame.draw.ellipse(surface, (230, 214, 170), (x - 4, y - 2, 12, 4))


def kiln(surface, b, ox, oy):
    """A potter's beehive kiln smoking, with jars set out to cool."""
    x, y = round(b.x - ox), round(b.y - oy)
    pygame.draw.ellipse(surface, (160, 90, 60), (x - 7, y - 12, 12, 13))
    pygame.draw.ellipse(surface, INK, (x - 7, y - 12, 12, 13), 1)
    surface.fill((40, 20, 16), (x - 2, y - 4, 3, 3))
    pygame.draw.circle(surface, (200, 200, 194), (x - 1, y - 15), 2)
    pygame.draw.circle(surface, (214, 214, 208), (x + 1, y - 19), 1)
    for jx in range(x + 7, x + 15, 3):
        pygame.draw.ellipse(surface, (176, 104, 66), (jx, y - 4, 3, 4))
        surface.set_at((jx + 1, y - 5), (120, 70, 46))


def fishery(surface, b, ox, oy):
    """Drying racks hung with fish, a smokehouse, and a boat drawn up on the strand."""
    x, y = round(b.x - ox), round(b.y - oy)
    for row in range(2):
        ry = y - 13 + row * 6
        pygame.draw.line(surface, (100, 72, 48), (x - 12, ry), (x + 2, ry))
        for fx in range(x - 11, x + 2, 2):
            pygame.draw.line(surface, (190, 190, 180), (fx, ry + 1), (fx, ry + 3))
    outline_rect(surface, (120, 100, 80), (x + 5, y - 10, 8, 8))
    poly(surface, (90, 84, 76), ((x + 4, y - 10), (x + 14, y - 10), (x + 9, y - 14)))
    pygame.draw.circle(surface, (190, 190, 184), (x + 10, y - 17), 1)
    pygame.draw.ellipse(surface, (110, 76, 46), (x - 8, y - 1, 11, 4))
    pygame.draw.ellipse(surface, INK, (x - 8, y - 1, 11, 4), 1)


# Every building: its painter and how far it reaches from its base, for clipping.
BUILDINGS = {
    "lot": (lot, 18), "pier": (pier, 120), "house": (house, 12),
    "market": (market, 18), "shipyard": (shipyard, 34), "bank": (counting_house, 14), "inn": (inn, 16),
    "chancery": (chancery, 24), "chandler": (chandler, 16), "guildhall": (guildhall, 30),
    "church": (church, 22), "mosque": (mosque, 22), "crane": (crane, 22), "castle": (castle, 22),
    "windmill": (windmill, 18), "sheepfold": (sheepfold, 16), "salt_pans": (salt_pans, 16),
    "lumber_camp": (lumber_camp, 16), "mine": (mine, 16), "quarry": (quarry, 16), "vineyard": (vineyard, 16),
    "tenter_yard": (tenter_yard, 18), "palm_grove": (palm_grove, 16), "incense_grove": (incense_grove, 16),
    "kiln": (kiln, 16), "fishery": (fishery, 16),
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
    Industry("quarry", "Quarry", "stone", "D^A"),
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
