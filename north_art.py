"""The port scenes of the north: market, shipwright, inn and counting house under a grey sky.

The same craft as market_art and port_art (painted at one third of screen resolution, Bayer-dithered,
inked round every figure), with the Narrow Seas' own things in them: timber-framed gables and a
church spire over the harbour, a clinker hull on the stocks, ale by the hearth, and the Italian
bankers' chequered counting cloth. Each port dresses its people in the colours market_art gives it.
Christian Iberia uses the same scenes under a southern sun (SOUTH_SCENES): a blue sky, dry hills,
whitewashed houses under terracotta, and belfries for spires.
"""
from functools import partial
from math import sin
from random import Random

import pygame

from market_art import BURLAP, INK, PIXEL, STALLS, bolt, dither, outline, sack

DEFAULT_STALL = STALLS["London"]

SKY = ((100, 118, 140), (134, 150, 166), (172, 180, 184), (204, 202, 190))
CLOUD = ((150, 158, 166), (190, 194, 194), (220, 220, 212))
SEA = ((44, 72, 82), (60, 90, 98), (112, 136, 138))
HILLS = ((78, 98, 70), (104, 124, 86))
DAUB = ((196, 182, 150), (222, 210, 180), (162, 148, 118))  # lime-washed wattle and daub: lit, light, shade
OAK = ((50, 34, 24), (80, 56, 38), (114, 82, 54), (150, 112, 76))
PITCH = (32, 24, 20)  # the tarred oakum in a carvel seam
ROOF = ((128, 56, 40), (156, 76, 52), (96, 42, 32))  # red clay tiles
SLATE = ((66, 70, 80), (94, 98, 108), (122, 126, 134))
STONE = ((132, 128, 118), (162, 158, 146), (104, 100, 92))
COBBLE = ((104, 98, 88), (132, 124, 110), (160, 152, 136))
MUD = ((112, 100, 78), (138, 126, 98), (160, 150, 120))
SKIN = ((150, 102, 82), (198, 148, 120), (228, 184, 154))
HAIR = (100, 70, 44)
IRON = ((44, 46, 50), (80, 84, 90), (130, 134, 140))
FIRE = ((150, 46, 20), (226, 110, 30), (252, 196, 80), (255, 240, 170))
GOLD = ((168, 120, 40), (226, 184, 80), (252, 236, 160))
SILVER = ((130, 134, 140), (196, 200, 204), (240, 242, 244))
PEWTER = ((104, 108, 112), (150, 154, 158), (196, 198, 198))
CHEESE = ((186, 140, 58), (226, 188, 96))
BAIZE = ((34, 70, 44), (50, 96, 60))
PAPER = ((214, 196, 158), (238, 226, 196))
GLASS = ((150, 168, 176), (188, 200, 200))
# The south's light.
SUN_SKY = ((90, 138, 188), (124, 166, 204), (168, 196, 212), (212, 216, 202))
BLUE_SEA = ((32, 82, 120), (46, 106, 140), (104, 150, 170))
DRY_HILLS = ((150, 132, 92), (178, 160, 114))
WHITEWASH = ((234, 228, 212), (206, 198, 178))
SAND = ((172, 148, 108), (196, 174, 130), (214, 196, 152))
FUR = ((200, 192, 176), (236, 230, 218))


def gown_and_hood(port):
    """The port's colours, as market_art gives them: the gown for the robe, the hood for the turban."""
    style = STALLS.get(port, DEFAULT_STALL)
    return style, style["robe"], style["turban"]


def finish(art):
    pygame.draw.rect(art, INK, art.get_rect(), 1)
    return pygame.transform.scale(art, (art.get_width() * PIXEL, art.get_height() * PIXEL))


# ---------------------------------------------------------------- people

def northerner(layer, cx, base, gown, hood, sitting=False, arm=None, beard=False, apron=None):
    """A small figure in the north's dress: a belted tunic to the knee over hose, and a hood whose
    cape covers the shoulders and whose long tail (the liripipe) hangs behind.

    arm is the end point of a working arm (an adze, a jug, a tankard), relative to the shoulder.
    """
    coat, shade = gown
    cowl, cowl_shade = hood
    top = base - (22 if sitting else 34)
    hem = base - (3 if sitting else 9)
    if sitting:
        pygame.draw.rect(layer, shade, (cx - 10, base - 4, 20, 4))  # the lap, on a bench
    else:
        for leg in (-4, 1):
            pygame.draw.rect(layer, shade, (cx + leg, hem, 3, base - hem))
            pygame.draw.rect(layer, OAK[0], (cx + leg - 1, base - 2, 5, 2))
    pygame.draw.polygon(layer, coat, ((cx - 8, hem), (cx - 6, top + 6), (cx + 6, top + 6), (cx + 8, hem)))
    pygame.draw.polygon(layer, shade, ((cx + 2, top + 6), (cx + 6, top + 6), (cx + 8, hem), (cx + 3, hem)))
    if apron:
        pygame.draw.rect(layer, apron, (cx - 5, top + 16, 10, hem - top - 16))
    pygame.draw.line(layer, OAK[0], (cx - 7, top + 15), (cx + 7, top + 15))  # belt
    # The hood's cape over the shoulders, the tail behind, and the face framed by the cowl.
    pygame.draw.line(layer, cowl_shade, (cx + 4, top - 8), (cx + 10, top + 4), 2)
    pygame.draw.polygon(layer, cowl, ((cx - 9, top + 11), (cx - 6, top + 2), (cx + 6, top + 2), (cx + 9, top + 11)))
    pygame.draw.polygon(layer, cowl_shade, ((cx + 2, top + 2), (cx + 6, top + 2), (cx + 9, top + 11), (cx + 3, top + 11)))
    if arm is not None:
        shoulder = (cx - 6 if arm[0] < 0 else cx + 6, top + 8)
        pygame.draw.line(layer, coat, shoulder, (shoulder[0] + arm[0], shoulder[1] + arm[1]), 3)
        pygame.draw.rect(layer, SKIN[2], (shoulder[0] + arm[0] - 1, shoulder[1] + arm[1] - 1, 3, 3))
    pygame.draw.ellipse(layer, cowl, (cx - 6, top - 12, 12, 16))
    pygame.draw.ellipse(layer, cowl_shade, (cx + 1, top - 11, 5, 14))
    pygame.draw.rect(layer, SKIN[2], (cx - 3, top - 8, 7, 9))
    pygame.draw.rect(layer, SKIN[1], (cx + 2, top - 8, 2, 9))
    pygame.draw.line(layer, HAIR, (cx - 3, top - 8), (cx + 3, top - 8))
    if beard:
        pygame.draw.rect(layer, HAIR, (cx - 3, top - 2, 7, 3))
    layer.set_at((cx - 2, top - 5), INK)
    layer.set_at((cx + 1, top - 5), INK)


def merchant(layer, cx, base, style):
    """The stallholder at full size: a fur-collared gown, a hood with its cape, a raised hand."""
    robe, shade = style["robe"]
    cowl, cowl_shade = style["turban"]
    pygame.draw.polygon(layer, robe, ((cx - 18, base), (cx - 14, base - 30), (cx - 8, base - 36),
                                      (cx + 8, base - 36), (cx + 14, base - 30), (cx + 18, base)))
    pygame.draw.polygon(layer, shade, ((cx + 3, base - 36), (cx + 8, base - 36), (cx + 14, base - 30),
                                       (cx + 18, base), (cx + 6, base)))
    # Fur down the front opening, and a purse on the girdle.
    pygame.draw.rect(layer, FUR[1], (cx - 2, base - 30, 4, 30))
    pygame.draw.line(layer, FUR[0], (cx + 1, base - 30), (cx + 1, base))
    pygame.draw.rect(layer, style["sash"], (cx - 16, base - 14, 33, 3))
    pygame.draw.rect(layer, OAK[2], (cx + 6, base - 12, 6, 7))
    pygame.draw.line(layer, OAK[1], (cx + 6, base - 7), (cx + 11, base - 7))
    # The hood's cape, wide over the shoulders and dagged along its hem.
    pygame.draw.polygon(layer, cowl, ((cx - 17, base - 26), (cx - 11, base - 40), (cx + 11, base - 40),
                                      (cx + 17, base - 26)))
    pygame.draw.polygon(layer, cowl_shade, ((cx + 4, base - 40), (cx + 11, base - 40), (cx + 17, base - 26),
                                            (cx + 6, base - 26)))
    for x in range(cx - 16, cx + 16, 4):
        pygame.draw.polygon(layer, cowl if x < cx + 4 else cowl_shade, ((x, base - 27), (x + 4, base - 27),
                                                                        (x + 2, base - 23)))
    # Raised right hand in greeting.
    pygame.draw.polygon(layer, robe, ((cx - 14, base - 30), (cx - 24, base - 40), (cx - 21, base - 44),
                                      (cx - 10, base - 34)))
    pygame.draw.rect(layer, SKIN[2], (cx - 25, base - 50, 5, 7))
    pygame.draw.line(layer, SKIN[1], (cx - 21, base - 50), (cx - 21, base - 44))
    # The cowl round the head, the tail hanging behind, a clean-shaven face.
    pygame.draw.line(layer, cowl_shade, (cx + 7, base - 60), (cx + 16, base - 40), 3)
    pygame.draw.ellipse(layer, cowl, (cx - 10, base - 64, 20, 26))
    pygame.draw.ellipse(layer, cowl_shade, (cx + 2, base - 62, 7, 22))
    pygame.draw.rect(layer, SKIN[2], (cx - 6, base - 56, 12, 15))
    pygame.draw.rect(layer, SKIN[1], (cx + 3, base - 56, 3, 15))
    pygame.draw.line(layer, HAIR, (cx - 6, base - 56), (cx + 5, base - 56), 2)
    layer.set_at((cx - 3, base - 51), INK)
    layer.set_at((cx + 2, base - 51), INK)
    pygame.draw.line(layer, SKIN[0], (cx, base - 50), (cx, base - 47))
    pygame.draw.line(layer, SKIN[0], (cx - 2, base - 44), (cx + 2, base - 44))


# ---------------------------------------------------------------- the harbour behind

def gabled_house(art, x, ground, w, h, random, south=False):
    """A narrow timber-framed house with its gable to the street and a steep tiled roof; in the south,
    a whitewashed one under a low terracotta roof."""
    if south:
        pygame.draw.rect(art, WHITEWASH[0], (x, ground - h, w, h))
        pygame.draw.rect(art, WHITEWASH[1], (x + w - 2, ground - h, 2, h))
        for wx in range(x + 2, x + w - 3, 4):
            pygame.draw.rect(art, OAK[0], (wx, ground - h + 3, 2, 3))
        peak = ground - h - w // 4 - 1
        pygame.draw.polygon(art, ROOF[1], ((x - 1, ground - h), (x + w // 2, peak), (x + w, ground - h)))
        pygame.draw.polygon(art, ROOF[2], ((x + w // 2, peak), (x + w, ground - h), (x + w // 2, ground - h)))
        return
    brick = random.random() < 0.3
    wall = ROOF[1] if brick else DAUB[0]
    pygame.draw.rect(art, wall, (x, ground - h, w, h))
    pygame.draw.rect(art, ROOF[2] if brick else DAUB[2], (x + w - 2, ground - h, 2, h))
    if not brick:
        for post in (x, x + w // 2, x + w - 1):
            pygame.draw.line(art, OAK[1], (post, ground - h), (post, ground - 1))
        pygame.draw.line(art, OAK[1], (x, ground - h // 2), (x + w - 1, ground - h // 2))
    for wx in range(x + 2, x + w - 3, 4):
        pygame.draw.rect(art, OAK[0], (wx, ground - h + 3, 2, 2))
    peak = ground - h - w // 2 - 3
    roof = random.choice((ROOF, ROOF, SLATE))
    pygame.draw.polygon(art, roof[1], ((x - 1, ground - h), (x + w // 2, peak), (x + w, ground - h)))
    pygame.draw.polygon(art, roof[2], ((x + w // 2, peak), (x + w, ground - h), (x + w // 2, ground - h)))
    pygame.draw.line(art, roof[0], (x - 1, ground - h), (x + w // 2, peak))


def church(art, x, ground, south=False):
    """A stone church tower with a tall slate spire, and the nave beside it; in the south, a whitewashed
    belfry under a low tiled cap."""
    if south:
        pygame.draw.rect(art, WHITEWASH[0], (x + 6, ground - 12, 20, 12))
        pygame.draw.polygon(art, ROOF[1], ((x + 5, ground - 12), (x + 16, ground - 16), (x + 27, ground - 12)))
        pygame.draw.rect(art, WHITEWASH[0], (x, ground - 34, 8, 34))
        pygame.draw.rect(art, WHITEWASH[1], (x + 6, ground - 34, 2, 34))
        pygame.draw.rect(art, INK, (x + 2, ground - 30, 4, 5))  # the open belfry
        pygame.draw.polygon(art, ROOF[1], ((x - 1, ground - 34), (x + 4, ground - 40), (x + 9, ground - 34)))
        art.set_at((x + 4, ground - 42), GOLD[1])
        return
    pygame.draw.rect(art, STONE[1], (x + 6, ground - 12, 20, 12))
    pygame.draw.polygon(art, SLATE[1], ((x + 5, ground - 12), (x + 16, ground - 19), (x + 27, ground - 12)))
    pygame.draw.rect(art, STONE[1], (x, ground - 30, 8, 30))
    pygame.draw.rect(art, STONE[2], (x + 6, ground - 30, 2, 30))
    pygame.draw.rect(art, INK, (x + 3, ground - 26, 2, 4))
    pygame.draw.polygon(art, SLATE[1], ((x - 1, ground - 30), (x + 4, ground - 54), (x + 9, ground - 30)))
    pygame.draw.polygon(art, SLATE[0], ((x + 4, ground - 54), (x + 9, ground - 30), (x + 4, ground - 30)))
    art.set_at((x + 4, ground - 56), GOLD[1])


def lateener(art, sx, sy):
    """A distant caravel: a low hull and two raked lateen yards with their triangles of sail."""
    hull = (60, 44, 34)
    pygame.draw.polygon(art, hull, ((sx, sy - 1), (sx + 16, sy - 2), (sx + 13, sy + 2), (sx + 2, sy + 2)))
    for mast, height in ((sx + 11, 13), (sx + 5, 10)):
        pygame.draw.line(art, hull, (mast, sy - 1), (mast, sy - height))
        pygame.draw.polygon(art, CLOUD[2], ((mast - 6, sy - 3), (mast + 3, sy - height - 2), (mast + 1, sy - 2)))
        pygame.draw.line(art, hull, (mast - 7, sy - 2), (mast + 4, sy - height - 3))


def cog(art, sx, sy, scale=1):
    """A distant cog: a round tubby hull with castles at each end and one square sail."""
    s = scale
    hull = (60, 44, 34)
    pygame.draw.polygon(art, hull, ((sx, sy - 2 * s), (sx + 16 * s, sy - 2 * s), (sx + 14 * s, sy + 3 * s),
                                    (sx + 2 * s, sy + 3 * s)))
    pygame.draw.rect(art, hull, (sx, sy - 5 * s, 4 * s, 3 * s))
    pygame.draw.rect(art, hull, (sx + 12 * s, sy - 5 * s, 4 * s, 3 * s))
    pygame.draw.line(art, hull, (sx + 8 * s, sy - 2 * s), (sx + 8 * s, sy - 17 * s), s)
    pygame.draw.rect(art, CLOUD[2], (sx + 3 * s, sy - 15 * s, 11 * s, 10 * s))
    pygame.draw.rect(art, ROOF[0], (sx + 7 * s, sy - 15 * s, 2 * s, 10 * s))
    pygame.draw.line(art, hull, (sx + 2 * s, sy - 15 * s), (sx + 15 * s, sy - 15 * s))


def harbour(art, width, horizon, random, town=True, south=False):
    """A grey northern sky, low green hills across the water, a cog, and the town along the shore; or the
    south's blue sky, dry hills, a caravel and a white town."""
    sky, sea, hills = (SUN_SKY, BLUE_SEA, DRY_HILLS) if south else (SKY, SEA, HILLS)
    for y in range(horizon):
        t = y / horizon * (len(sky) - 1)
        band = min(len(sky) - 2, int(t))
        dither(art, (0, y, width, 1), sky[band], sky[band + 1], int((t - band) * 16))
    for _ in range(1 if south else 4):
        cx, cy = random.randrange(width), random.randrange(4, max(5, horizon - 20))
        for puff in range(4):
            w = random.randint(14, 26)
            pygame.draw.ellipse(art, CLOUD[1], (cx + puff * 9 - 18, cy - random.randint(0, 4), w, 7))
        pygame.draw.line(art, CLOUD[0], (cx - 18, cy + 5), (cx + 24, cy + 5))
        pygame.draw.line(art, CLOUD[2], (cx - 10, cy), (cx + 10, cy))
    for x in range(width):
        top = horizon - 5 - int(3 + 3 * sin(x / 13) + 2 * sin(x / 5 + 1))
        pygame.draw.line(art, hills[0], (x, top), (x, horizon - 1))
        art.set_at((x, top), hills[1])
    for y in range(horizon, horizon + 22):
        dither(art, (0, y, width, 1), sea[1], sea[0], min(16, (y - horizon) * 16 // 22))
    for _ in range(22):
        x, y = random.randrange(width - 3), random.randrange(horizon + 1, horizon + 18)
        pygame.draw.line(art, sea[2], (x, y), (x + random.randint(1, 3), y))
    if south:
        lateener(art, int(width * 0.14), horizon + 8)
    else:
        cog(art, int(width * 0.14), horizon + 8)
    if not town:
        return
    x = int(width * 0.5)
    while x < width:
        w, h = random.randint(9, 13), random.randint(7, 14)
        if abs(x - width * 0.72) < 8:
            church(art, x, horizon + 2, south)
            x += 28
            continue
        gabled_house(art, x, horizon + 2, w, h, random, south)
        x += w + random.randint(0, 1)


# ---------------------------------------------------------------- goods

def cask(layer, x, y, w, h, standing=False, filling=None):
    """An oak cask with iron hoops: lying on its side (wine, ale, water) or stood up and opened (herring)."""
    if standing:
        pygame.draw.rect(layer, OAK[2], (x, y + 3, w, h - 3))
        pygame.draw.rect(layer, OAK[1], (x + w * 2 // 3, y + 3, w - w * 2 // 3, h - 3))
        for hoop in (y + 5, y + h - 3, y + h // 2 + 1):
            pygame.draw.line(layer, IRON[1], (x, hoop), (x + w - 1, hoop))
        pygame.draw.ellipse(layer, OAK[3], (x, y, w, 6))
        if filling:
            pygame.draw.ellipse(layer, filling[0], (x + 1, y + 1, w - 2, 4))
            for fx in range(x + 2, x + w - 3, 3):
                pygame.draw.line(layer, filling[1], (fx, y + 2), (fx + 2, y + 3))
        return
    pygame.draw.ellipse(layer, OAK[2], (x, y, w, h))
    pygame.draw.rect(layer, OAK[2], (x + 3, y, w - 6, h))
    pygame.draw.line(layer, OAK[3], (x + 3, y + 2), (x + w - 4, y + 2))
    pygame.draw.line(layer, OAK[1], (x + 3, y + h - 3), (x + w - 4, y + h - 3))
    for hoop in (x + 4, x + w // 2, x + w - 5):
        pygame.draw.line(layer, IRON[1], (hoop, y), (hoop, y + h - 1))
    pygame.draw.ellipse(layer, OAK[3], (x - 1, y, h * 2 // 3, h))
    pygame.draw.ellipse(layer, OAK[1], (x + 1, y + 2, h * 2 // 3 - 4, h - 4), 1)


def cheese(layer, x, y, w):
    pygame.draw.ellipse(layer, CHEESE[0], (x, y + 2, w, 6))
    pygame.draw.rect(layer, CHEESE[0], (x, y + 2, w, 4))
    pygame.draw.ellipse(layer, CHEESE[1], (x, y, w, 5))


def woolpack(layer, x, y, w, h):
    """A sarpler of wool: a great sewn bale, roped and marked with its merchant's sign."""
    pygame.draw.rect(layer, BURLAP[1], (x, y, w, h), border_radius=3)
    pygame.draw.rect(layer, BURLAP[0], (x + w * 2 // 3, y + 1, w - w * 2 // 3, h - 2))
    pygame.draw.line(layer, BURLAP[2], (x + 2, y + 1), (x + w - 3, y + 1))
    for rope in (y + h // 3, y + h * 2 // 3):
        pygame.draw.line(layer, OAK[1], (x, rope), (x + w - 1, rope))
    mx, my = x + w // 3, y + 4
    pygame.draw.line(layer, INK, (mx, my), (mx, my + 8))
    pygame.draw.line(layer, INK, (mx - 3, my + 3), (mx + 3, my + 3))
    pygame.draw.line(layer, INK, (mx, my), (mx + 3, my + 2))


def spice_box(layer, x, y):
    pygame.draw.rect(layer, OAK[2], (x, y + 4, 16, 8))
    pygame.draw.line(layer, OAK[3], (x, y + 4), (x + 15, y + 4))
    for index, colour in enumerate(((176, 52, 34), (214, 160, 52), (122, 74, 44))):
        pygame.draw.rect(layer, colour, (x + 1 + index * 5, y + 2, 4, 3))
    pygame.draw.polygon(layer, OAK[1], ((x, y + 4), (x + 2, y - 4), (x + 18, y - 4), (x + 16, y + 4)))


# ---------------------------------------------------------------- the market

def pentice(art, width, colours, depth=20):
    """A shingled pent roof over the stall, its bargeboard, and a cloth valance in the port's colours."""
    for row, y in enumerate(range(0, depth - 6, 3)):
        offset = 3 if row % 2 else 0
        for x in range(-offset, width, 6):
            pygame.draw.rect(art, OAK[2], (x, y, 6, 4))
            pygame.draw.line(art, OAK[3], (x, y), (x + 4, y))
            pygame.draw.line(art, OAK[0], (x + 5, y), (x + 5, y + 3))
    pygame.draw.rect(art, OAK[1], (0, depth - 6, width, 3))
    pygame.draw.line(art, OAK[3], (0, depth - 6), (width, depth - 6))
    for x in range(width):
        colour = colours[(x // 10) % 2]
        hang = depth + 4 - (2 if x % 10 in (0, 9) else 0)
        pygame.draw.line(art, colour, (x, depth - 3), (x, hang))
        art.set_at((x, hang + 1), INK)
    pygame.draw.line(art, INK, (0, depth - 3), (width, depth - 3))
    shade = pygame.Surface((width, 6), pygame.SRCALPHA)
    shade.fill((20, 12, 8, 70))
    art.blit(shade, (0, depth + 6))


def stall(size, port, south=False):
    width, height = size[0] // PIXEL, size[1] // PIXEL
    style = STALLS.get(port, DEFAULT_STALL)
    random = Random(f"north {port}")
    art = pygame.Surface((width, height))
    horizon = int(height * 0.40)
    harbour(art, width, horizon, random, south=south)
    counter_top = int(height * 0.66)
    # Cobbles of the market place in front of the counter.
    dither(art, (0, horizon + 22, width, height - horizon - 22), COBBLE[0], COBBLE[1], 7)
    for y in range(horizon + 25, height, 4):
        for x in range((y // 4) % 2 * 3, width, 6):
            pygame.draw.line(art, COBBLE[2], (x, y), (x + 3, y))

    figure = pygame.Surface((width, height), pygame.SRCALPHA)
    merchant(figure, width // 2 + 4, counter_top + 2, style)
    # A steelyard hung from the roof: the long beam, its hook, and the sliding weight.
    sx = width // 2 + 32
    pygame.draw.line(figure, INK, (sx, 20), (sx, counter_top - 36))
    pygame.draw.line(figure, IRON[1], (sx - 6, counter_top - 35), (sx + 20, counter_top - 37), 2)
    pygame.draw.line(figure, INK, (sx - 5, counter_top - 35), (sx - 5, counter_top - 28))
    pygame.draw.rect(figure, BURLAP[1], (sx - 9, counter_top - 28, 8, 7))
    pygame.draw.rect(figure, IRON[0], (sx + 12, counter_top - 35, 4, 5))
    art.blit(outline(figure), (0, 0))

    pygame.draw.rect(art, OAK[1], (6, counter_top, width - 12, 18))
    for board in range(10, width - 12, 12):
        pygame.draw.line(art, OAK[0], (board, counter_top + 3), (board, counter_top + 17))
    pygame.draw.rect(art, OAK[3], (4, counter_top - 3, width - 8, 3))
    pygame.draw.line(art, OAK[2], (4, counter_top), (width - 5, counter_top))
    pygame.draw.rect(art, INK, (4, counter_top - 4, width - 8, 23), 1)

    goods = pygame.Surface((width, height), pygame.SRCALPHA)
    # On the counter: broadcloth from the port's looms, cheeses and a cone of bay salt.
    bolt(goods, 12, counter_top - 9, 22, style["robe"][0], style["robe"][1])
    bolt(goods, 14, counter_top - 15, 20, (52, 64, 112), (36, 44, 80))
    cheese(goods, width - 40, counter_top - 8, 14)
    cheese(goods, width - 38, counter_top - 13, 12)
    pygame.draw.polygon(goods, (226, 222, 210), ((width - 62, counter_top - 3), (width - 55, counter_top - 10),
                                                 (width - 48, counter_top - 3)))
    # In front: a woolpack, wine casks, a herring barrel, salt, grain and a box of dear spice.
    floor = counter_top + 24
    woolpack(goods, 4, floor + 2, 26, 22)
    cask(goods, 34, floor + 10, 24, 14)
    cask(goods, 60, floor + 2, 14, 20, standing=True, filling=(SILVER[0], SILVER[2]))
    sack(goods, 78, floor + 4, 18, 20, (236, 234, 226), (204, 200, 190))
    spice_box(goods, 100, floor + 12)
    cask(goods, width - 26, floor + 4, 20, 14)
    lower = height - floor - 22
    sack(goods, 10, floor + lower - 2, 22, 18, (214, 192, 140), (176, 152, 104))
    cask(goods, 38, floor + lower + 2, 26, 15)
    cheese(goods, 70, floor + lower + 10, 16)
    bolt(goods, 92, floor + lower + 12, 30, (164, 62, 42), (118, 42, 30))
    bolt(goods, 94, floor + lower + 6, 26, (96, 110, 70), (70, 82, 50))
    art.blit(outline(goods), (0, 0))

    for pole in (3, width - 6):
        pygame.draw.rect(art, OAK[1], (pole, 16, 3, counter_top - 16))
        pygame.draw.line(art, OAK[3], (pole, 16), (pole, counter_top - 4))
        pygame.draw.rect(art, INK, (pole - 1, 16, 5, counter_top - 16), 1)
    pentice(art, width, style["awning"])
    return finish(art)


# ---------------------------------------------------------------- the shipwright's slip

def shipyard(size, port, south=False):
    width, height = size[0] // PIXEL, size[1] // PIXEL
    style, gown, hood = gown_and_hood(port)
    random = Random(f"north yard {port}")
    art = pygame.Surface((width, height))
    horizon = int(height * 0.34)
    harbour(art, width, horizon, random, town=False, south=south)
    ground = SAND if south else MUD
    dither(art, (0, horizon + 22, width, height - horizon - 22), ground[0], ground[1], 7)
    for _ in range(40):
        x, y = random.randrange(width - 4), random.randrange(horizon + 24, height)
        pygame.draw.line(art, ground[2] if random.random() < 0.6 else (176, 150, 96), (x, y), (x + 2, y))

    work = pygame.Surface((width, height), pygame.SRCALPHA)
    # In the north, a cog on the stocks: a flat keel on blocks, straight raked posts, and clinker strakes,
    # each lapped over the one below and riveted through, rising high at the ends; bare frames above. In
    # Iberia, a caravel built frame first, the southern way: her ribs stand up whole from the keel before
    # any plank goes on, and the lower strakes are laid edge to edge, flush and caulked, with a curved stem.
    keel_y = int(height * 0.62)
    left, right = 20, width - 22
    span = right - left
    for x in (left + 8, width // 2 - 4, right - 18):
        pygame.draw.rect(work, OAK[1], (x, keel_y + 1, 10, 6))
        pygame.draw.line(work, OAK[2], (x, keel_y + 1), (x + 9, keel_y + 1))

    def rise(t):
        return int(7 * (2 * t - 1) ** 2)

    planked, strake_h = (3, 5) if south else (5, 5)
    frames = 9 + 2 * planked * strake_h // 3 if south else 9  # a carvel's frames stand to the sheer
    for strake in range(planked):
        top = [(x, keel_y - 2 - (strake + 1) * strake_h - rise((x - left) / span) * strake // planked)
               for x in range(left, right + 1, 2)]
        bottom = [(x, y + strake_h + 1) for x, y in reversed(top)]
        pygame.draw.polygon(work, OAK[2 + strake % 2], top + bottom)
        if south:
            pygame.draw.lines(work, PITCH, False, [(x, y + strake_h) for x, y in top], 1)  # a caulked seam
        else:
            pygame.draw.lines(work, OAK[0], False, [(x, y + strake_h + 1) for x, y in top], 1)  # the lap's shadow
            for x, y in top[2:-2:3]:
                work.set_at((x, y + strake_h - 1), IRON[2])
    for index, x in enumerate(range(left + 6, right - 4, 6)):
        t = (x - left) / span
        base = keel_y - 2 - planked * strake_h - rise(t) * (planked - 1) // planked + 1
        pygame.draw.line(work, OAK[1] if index % 2 else OAK[2], (x, base), (x, base - frames - rise(t)), 2)
    sheer = [(x, keel_y - 2 - planked * strake_h - frames - rise((x - left) / span) * 2)
             for x in range(left + 6, right - 3, 3)]
    pygame.draw.lines(work, OAK[3], False, sheer, 2)
    pygame.draw.line(work, OAK[0], (left + 1, keel_y + 1), (left - 8, keel_y - 46), 4)  # sternpost
    if south:  # the caravel's stem sweeps up in a curve
        stem = [(right - 1 + round(10 * (1 - (1 - k / 8) ** 2)), keel_y + 1 - round(48 * k / 8)) for k in range(9)]
        pygame.draw.lines(work, OAK[0], False, stem, 4)
    else:
        pygame.draw.line(work, OAK[0], (right - 1, keel_y + 1), (right + 9, keel_y - 48), 4)  # stem
    pygame.draw.line(work, OAK[0], (left, keel_y + 1), (right, keel_y + 1), 3)
    for x in (width // 2 + 26, left + 22):
        pygame.draw.line(work, OAK[1], (x, keel_y - 14), (x + 10, keel_y + 8), 2)  # shores

    # A trestle with a baulk of oak and the long pit-saw, worked from above.
    tx, ty = 8, height - 40
    for leg in (tx + 2, tx + 30):
        pygame.draw.line(work, OAK[1], (leg - 3, ty + 14), (leg + 2, ty), 2)
        pygame.draw.line(work, OAK[1], (leg + 7, ty + 14), (leg + 2, ty), 2)
    pygame.draw.rect(work, OAK[3], (tx - 2, ty - 5, 42, 6))
    pygame.draw.ellipse(work, OAK[2], (tx + 38, ty - 5, 5, 6))
    pygame.draw.line(work, IRON[2], (tx + 18, ty - 24), (tx + 18, ty + 14), 1)
    northerner(work, tx + 12, ty - 5, ((110, 96, 70), (84, 72, 52)), ((92, 84, 70), (68, 62, 52)), arm=(5, -4))
    # Stacked planks, and a pot of pitch over a fire with its smoke drifting off.
    for row in range(3):
        pygame.draw.rect(work, OAK[2 + row % 2], (width - 56 + row * 2, height - 18 - row * 4, 30, 4))
    px, py = width - 14, height - 52
    for leg in (-6, 6):
        pygame.draw.line(work, IRON[0], (px, py - 14), (px + leg, py + 4), 1)
    pygame.draw.ellipse(work, IRON[1], (px - 5, py - 8, 10, 8))
    pygame.draw.line(work, INK, (px - 5, py - 6), (px + 4, py - 6))
    for flame, colour in enumerate(FIRE[:3]):
        pygame.draw.polygon(work, colour, ((px - 4 + flame, py + 4), (px, py - 1 + flame), (px + 4 - flame, py + 4)))
    # The shipwright with his adze up, and an apprentice carrying a plank.
    northerner(work, width // 2 - 8, height - 14, gown, hood, arm=(-8, -10), apron=BURLAP[2])
    pygame.draw.line(work, OAK[1], (width // 2 - 24, height - 56), (width // 2 - 20, height - 44), 2)
    pygame.draw.rect(work, IRON[2], (width // 2 - 27, height - 58, 5, 3))
    northerner(work, width // 2 + 24, height - 8, ((150, 132, 100), (118, 102, 76)), ((96, 110, 70), (70, 82, 50)),
               arm=(10, -2))
    pygame.draw.line(work, OAK[3], (width // 2 + 28, height - 36), (width // 2 + 54, height - 44), 3)
    art.blit(outline(work), (0, 0))
    smoke = pygame.Surface((width, height), pygame.SRCALPHA)
    for puff in range(6):
        pygame.draw.circle(smoke, (200, 200, 196, 90 - puff * 12), (px - 1 - puff, py - 14 - puff * 7), 4 + puff)
    art.blit(smoke, (0, 0))
    return finish(art)


# ---------------------------------------------------------------- the alehouse

def leaded_window(art, rect, outside=None):
    """Small diamond panes of greenish glass in their leads, in an oak frame."""
    x, y, w, h = rect
    if outside:
        art.blit(outside, (x, y))
    else:
        dither(art, rect, GLASS[0], GLASS[1], 6)
    lead = (70, 72, 74)
    art.set_clip(rect)
    for step in range(-h, w + h, 6):
        pygame.draw.line(art, lead, (x + step, y), (x + step + h, y + h))
        pygame.draw.line(art, lead, (x + step + h, y), (x + step, y + h))
    art.set_clip(None)
    pygame.draw.rect(art, OAK[1], (x - 2, y - 2, w + 4, h + 4), 2)
    pygame.draw.line(art, OAK[1], (x + w // 2, y), (x + w // 2, y + h), 2)
    pygame.draw.rect(art, OAK[3], (x - 3, y + h + 1, w + 6, 2))


def timber_wall(art, width, floor, random):
    """Lime-washed daub between oak posts and braces, under a beamed ceiling."""
    dither(art, (0, 0, width, floor), DAUB[0], DAUB[1], 7)
    pygame.draw.rect(art, OAK[0], (0, 0, width, 8))
    for x in range(10, width, 26):
        pygame.draw.rect(art, OAK[1], (x, 2, 4, 6))
    pygame.draw.rect(art, OAK[1], (0, 8, width, 5))
    pygame.draw.line(art, OAK[2], (0, 8), (width, 8))
    for x in (0, width // 2 - 2, width - 5):
        pygame.draw.rect(art, OAK[1], (x, 13, 5, floor - 13))
        pygame.draw.line(art, OAK[2], (x, 13), (x, floor))
    pygame.draw.rect(art, OAK[1], (0, floor - 4, width, 4))
    for x in (5, width // 2 + 3):
        pygame.draw.line(art, OAK[1], (x, 30), (x + 18, 13), 3)
    for _ in range(18):
        x, y = random.randrange(width), random.randrange(14, floor - 4)
        art.set_at((x, y), DAUB[2])


def inn(size, port, south=False):
    width, height = size[0] // PIXEL, size[1] // PIXEL
    style, gown, hood = gown_and_hood(port)
    random = Random(f"north inn {port}")
    art = pygame.Surface((width, height))
    floor = int(height * 0.6)
    timber_wall(art, width, floor, random)
    # Flagstones strewn with rushes.
    dither(art, (0, floor, width, height - floor), STONE[2], STONE[0], 6)
    for y in range(floor + 6, height, 9):
        pygame.draw.line(art, STONE[2], (0, y), (width, y))
    for _ in range(70):
        x, y = random.randrange(width - 4), random.randrange(floor + 2, height)
        pygame.draw.line(art, (172, 156, 92), (x, y), (x + random.randint(2, 4), y + random.choice((-1, 0, 1))))
    # The hearth: a stone fireback under a plastered hood, the fire, a pot on its chain.
    hx, hw = 10, 44
    pygame.draw.rect(art, STONE[1], (hx, floor - 36, hw, 36))
    pygame.draw.rect(art, (34, 24, 20), (hx + 6, floor - 28, hw - 12, 28))
    pygame.draw.polygon(art, DAUB[2], ((hx - 4, floor - 36), (hx + 6, floor - 62), (hx + hw - 6, floor - 62),
                                       (hx + hw + 4, floor - 36)))
    pygame.draw.polygon(art, DAUB[0], ((hx - 4, floor - 36), (hx + 6, floor - 62), (hx + 22, floor - 62),
                                       (hx + 18, floor - 36)))
    pygame.draw.rect(art, OAK[1], (hx - 6, floor - 38, hw + 12, 4))  # the mantel beam
    for row in range(3):
        pygame.draw.line(art, STONE[2], (hx, floor - 34 + row * 10), (hx + 5, floor - 34 + row * 10))
        pygame.draw.line(art, STONE[2], (hx + hw - 6, floor - 30 + row * 10), (hx + hw - 1, floor - 30 + row * 10))
    fx = hx + hw // 2
    for flame, colour in enumerate(FIRE):
        pygame.draw.polygon(art, colour, ((fx - 10 + flame * 2, floor - 2), (fx - 4 + flame, floor - 20 + flame * 4),
                                          (fx, floor - 10 + flame), (fx + 4 - flame, floor - 22 + flame * 4),
                                          (fx + 10 - flame * 2, floor - 2)))
    pygame.draw.line(art, IRON[0], (fx, floor - 28), (fx, floor - 22))
    pygame.draw.ellipse(art, IRON[1], (fx - 6, floor - 24, 12, 8))
    for log in (-8, 2):
        pygame.draw.line(art, OAK[0], (fx + log, floor - 2), (fx + log + 7, floor - 4), 2)
    # A leaded window, and a shelf of pewter.
    leaded_window(art, (width // 2 + 14, 22, 26, 24))
    pygame.draw.rect(art, OAK[2], (width - 40, 30, 34, 3))
    for x in range(width - 38, width - 8, 7):
        pygame.draw.rect(art, PEWTER[1], (x, 22, 5, 8))
        pygame.draw.line(art, PEWTER[2], (x, 22), (x, 29))
    # Ale casks on their stillage along the right-hand wall.
    stillage = pygame.Surface((width, height), pygame.SRCALPHA)
    for index in range(2):
        cask(stillage, width - 52 + index * 26, floor - 20, 24, 16)
        pygame.draw.rect(stillage, OAK[0], (width - 52 + index * 26, floor - 5, 4, 3))
    pygame.draw.rect(stillage, OAK[1], (width - 56, floor - 4, 54, 4))
    art.blit(outline(stillage), (0, 0))

    scene = pygame.Surface((width, height), pygame.SRCALPHA)
    # A ham and bunches of herbs hung from the beam.
    for x, colour in ((width // 2 - 20, (150, 78, 60)), (width // 2 - 6, (96, 118, 64)), (width // 2 + 54, (96, 118, 64))):
        pygame.draw.line(scene, INK, (x, 13), (x, 20))
        if colour[0] > 140:
            pygame.draw.ellipse(scene, colour, (x - 4, 20, 9, 14))
            pygame.draw.ellipse(scene, (200, 150, 120), (x - 2, 22, 4, 8))
        else:
            pygame.draw.polygon(scene, colour, ((x - 4, 28), (x, 20), (x + 4, 28)))
    # Three sailors on a bench behind the trestle table, and the alewife coming with a jug.
    table_y = height - 44
    sailors = ((((120, 104, 76), (92, 78, 56)), ((150, 40, 36), (112, 30, 26))),
               (((60, 74, 120), (42, 54, 90)), ((120, 110, 92), (90, 82, 68))),
               (((96, 110, 70), (70, 82, 50)), ((80, 64, 50), (58, 46, 36))))
    for index, (x, (coat, cowl)) in enumerate(zip((22, 48, 76), sailors)):
        northerner(scene, x, table_y + 4, coat, cowl, sitting=True, arm=((6, 6) if index != 1 else (-6, 6)),
                   beard=index != 2)
    table = pygame.Rect(8, table_y, 82, 7)
    pygame.draw.rect(scene, OAK[3], table)
    pygame.draw.rect(scene, OAK[2], (table.x, table.bottom - 2, table.width, 2))
    for leg in (table.x + 8, table.right - 12):
        pygame.draw.polygon(scene, OAK[1], ((leg, table.bottom), (leg + 4, table.bottom), (leg + 7, height - 14),
                                            (leg - 3, height - 14)))
    pygame.draw.rect(scene, OAK[2], (table.x + 4, height - 24, table.width - 8, 3))  # the stretcher
    for x in (18, 42, 70):
        pygame.draw.rect(scene, PEWTER[1], (x, table_y - 6, 5, 6))
        pygame.draw.line(scene, PEWTER[2], (x, table_y - 6), (x, table_y - 1))
        pygame.draw.line(scene, PEWTER[0], (x + 5, table_y - 5), (x + 6, table_y - 3))
    pygame.draw.ellipse(scene, (176, 132, 74), (54, table_y - 4, 10, 5))  # a loaf
    northerner(scene, width - 30, height - 14, gown, hood, arm=(-10, -2), apron=PAPER[1])
    pygame.draw.polygon(scene, (166, 92, 58), ((width - 50, height - 52), (width - 42, height - 52),
                                               (width - 41, height - 40), (width - 51, height - 40)))
    pygame.draw.line(scene, (196, 124, 80), (width - 49, height - 51), (width - 49, height - 42))
    art.blit(outline(scene), (0, 0))
    glow = pygame.Surface((width, height), pygame.SRCALPHA)
    for radius, alpha in ((64, 22), (40, 26), (22, 30)):
        pygame.draw.circle(glow, (255, 170, 90, alpha), (fx, floor - 12), radius)
    art.blit(glow, (0, 0))
    return finish(art)


# ---------------------------------------------------------------- the counting house

def counting_house(size, port, south=False):
    width, height = size[0] // PIXEL, size[1] // PIXEL
    style, gown, hood = gown_and_hood(port)
    random = Random(f"north bank {port}")
    art = pygame.Surface((width, height))
    floor = int(height * 0.62)
    # Plastered above, oak linenfold panelling below.
    dither(art, (0, 0, width, floor), DAUB[2], DAUB[0], 9)
    pygame.draw.rect(art, OAK[0], (0, 0, width, 6))
    panel_top = floor - 40
    pygame.draw.rect(art, OAK[1], (0, panel_top, width, floor - panel_top))
    pygame.draw.rect(art, OAK[2], (0, panel_top, width, 3))
    for x in range(4, width - 10, 16):
        pygame.draw.rect(art, OAK[0], (x, panel_top + 6, 12, floor - panel_top - 10), 1)
        for fold in (x + 4, x + 8):
            pygame.draw.line(art, OAK[2], (fold, panel_top + 9), (fold, floor - 7))
    # A leaded window over the harbour, its cogs and gables.
    view = pygame.Surface((44, 58))
    harbour(view, 44, 34, random, south=south)
    leaded_window(art, (12, 12, 44, 58), view)
    # Shelves of ledgers and a hanging bag of seals on the right.
    shelf = pygame.Rect(width - 62, 12, 56, panel_top - 18)
    pygame.draw.rect(art, OAK[0], shelf)
    for row in range(3):
        y = shelf.y + 3 + row * (shelf.height // 3)
        pygame.draw.rect(art, OAK[2], (shelf.x, y + 15, shelf.width, 3))
        x = shelf.x + 3
        while x < shelf.right - 6:
            w = random.randint(3, 6)
            colour = random.choice(((120, 34, 30), (52, 62, 104), PAPER[0], (88, 104, 64), (100, 70, 44)))
            pygame.draw.rect(art, colour, (x, y + 4 + random.randint(0, 3), w, 11))
            x += w + 1
    # A floor of red and cream tiles, set chequerwise.
    for y in range(floor, height, 8):
        for x in range(0, width, 8):
            dark = ((x + y) // 8) % 2
            pygame.draw.rect(art, (128, 74, 54) if dark else (176, 158, 124), (x, y, 8, 8))
            pygame.draw.line(art, (110, 62, 46) if dark else (156, 138, 106), (x, y + 7), (x + 7, y + 7))

    scene = pygame.Surface((width, height), pygame.SRCALPHA)
    # The factor seated behind the counting table, quill in hand.
    table = pygame.Rect(10, floor + 14, width - 20, 12)
    cx = width // 2 - 4
    settle = pygame.Rect(cx - 15, table.y - 38, 30, 40)  # the settle's high back, carved along its top
    pygame.draw.rect(scene, OAK[2], settle)
    pygame.draw.rect(scene, OAK[3], (settle.x, settle.y, settle.width, 3))
    for x in range(settle.x + 2, settle.right - 2, 5):
        pygame.draw.polygon(scene, OAK[3], ((x, settle.y), (x + 2, settle.y - 3), (x + 4, settle.y)))
    northerner(scene, cx, table.y + 6, gown, hood, sitting=True, arm=(10, 4))
    pygame.draw.line(scene, PAPER[1], (cx + 16, table.y - 2), (cx + 20, table.y - 10))
    # The counting cloth: green baize ruled in squares, with jettons laid in their columns.
    pygame.draw.rect(scene, BAIZE[1], table)
    pygame.draw.rect(scene, BAIZE[0], (table.x, table.bottom - 3, table.width, 3))
    for x in range(table.x + 4, table.right - 2, 8):
        pygame.draw.line(scene, (110, 150, 104), (x, table.y), (x, table.bottom - 4))
    pygame.draw.line(scene, (110, 150, 104), (table.x, table.y + 4), (table.right - 1, table.y + 4))
    for column, count in enumerate((3, 1, 4, 2, 0, 3)):
        for coin in range(count):
            x = table.x + 6 + column * 8 + (coin % 2) * 3
            pygame.draw.ellipse(scene, GOLD[1] if column % 2 else SILVER[1], (x, table.y + 1 + (coin // 2) * 4, 3, 2))
    for leg in (table.x + 4, table.right - 8):
        pygame.draw.rect(scene, OAK[0], (leg, table.bottom, 4, height - table.bottom - 10))
    # An open ledger, an inkhorn, a balance with florins in its pan, and a candle on its pricket.
    lx = table.right - 52
    pygame.draw.polygon(scene, PAPER[1], ((lx, table.y + 1), (lx + 10, table.y - 3), (lx + 20, table.y + 1),
                                          (lx + 10, table.y + 4)))
    for y in (-1, 1):
        pygame.draw.line(scene, INK, (lx + 3, table.y + y), (lx + 8, table.y + y - 1))
        pygame.draw.line(scene, INK, (lx + 12, table.y + y - 1), (lx + 17, table.y + y))
    pygame.draw.rect(scene, INK, (lx + 22, table.y - 3, 3, 4))
    bx = table.right - 20
    pygame.draw.line(scene, GOLD[0], (bx, table.y - 1), (bx, table.y - 20), 2)
    pygame.draw.line(scene, GOLD[1], (bx - 10, table.y - 19), (bx + 10, table.y - 21), 2)
    for side, drop in ((-10, 10), (10, 8)):
        pygame.draw.line(scene, INK, (bx + side, table.y - 20), (bx + side - 3, table.y - 20 + drop))
        pygame.draw.line(scene, INK, (bx + side, table.y - 20), (bx + side + 3, table.y - 20 + drop))
        pygame.draw.ellipse(scene, GOLD[1], (bx + side - 5, table.y - 20 + drop, 10, 3))
    pygame.draw.rect(scene, GOLD[2], (bx - 12, table.y - 12, 3, 2))
    kx = table.x + 8
    pygame.draw.rect(scene, IRON[1], (kx, table.y - 3, 6, 3))
    pygame.draw.rect(scene, (236, 228, 200), (kx + 2, table.y - 14, 3, 11))
    pygame.draw.polygon(scene, FIRE[2], ((kx + 2, table.y - 15), (kx + 3, table.y - 20), (kx + 4, table.y - 15)))
    # An iron-bound chest, and a sack of coin beside it.
    box = pygame.Rect(width - 44, height - 30, 32, 18)
    pygame.draw.rect(scene, OAK[2], box)
    pygame.draw.rect(scene, OAK[3], (box.x, box.y, box.width, 4))
    for x in (box.x + 4, box.centerx - 1, box.right - 6):
        pygame.draw.rect(scene, IRON[0], (x, box.y, 2, box.height))
    pygame.draw.rect(scene, IRON[2], (box.centerx - 3, box.y + 7, 6, 5))
    sack(scene, 12, height - 30, 16, 18, GOLD[1], GOLD[0])
    art.blit(outline(scene), (0, 0))
    glow = pygame.Surface((width, height), pygame.SRCALPHA)
    for radius, alpha in ((30, 10), (20, 14), (11, 20)):
        pygame.draw.circle(glow, (255, 214, 140, alpha), (kx + 3, table.y - 18), radius)
    art.blit(glow, (0, 0))
    return finish(art)


SCENES = {"market": stall, "shipwright": shipyard, "inn": inn, "bank": counting_house}
SOUTH_SCENES = {key: partial(paint, south=True) for key, paint in SCENES.items()}
