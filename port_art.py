"""The scenes beside the shipwright, the inn and the counting house, in the market stall's style.

Each is painted at one third of screen resolution and enlarged 3x, with the stall's palettes,
dithering and inked outlines, and each port tints its people the way market_art dresses its merchants.
"""
from random import Random

import pygame

from market_art import (CLAY, GROUND, INK, PIXEL, SKIN, STALLS, STONE, WOOD, DEFAULT_STALL, BEARD, dither, harbour,
                        jar, outline, sack)

PLANK = ((92, 58, 34), (128, 86, 52), (164, 118, 72))
COIR = ((120, 86, 50), (160, 120, 72))
LAMPLIGHT = ((70, 46, 34), (104, 70, 48), (150, 104, 66), (208, 160, 92))
CARPET = ((120, 34, 30), (164, 56, 40), (206, 160, 84), (52, 62, 104))
BRASS = ((140, 100, 40), (200, 156, 70), (244, 214, 130))
GOLD = ((168, 120, 40), (226, 184, 80), (252, 236, 160))
SILVER = ((130, 134, 140), (196, 200, 204), (240, 242, 244))
PAPER = ((214, 196, 158), (238, 226, 196))


def person(layer, cx, base, robe, shade, cloth, sitting=False, arm=None):
    """A small figure in the stall's style: robe, face, beard and wrapped headcloth.

    arm is the end point of a working arm (holding an adze or reaching for a cup), relative to the shoulder.
    """
    height = 22 if sitting else 34
    top = base - height
    pygame.draw.polygon(layer, robe, ((cx - 9, base), (cx - 7, top + 4), (cx + 7, top + 4), (cx + 9, base)))
    pygame.draw.polygon(layer, shade, ((cx + 2, top + 4), (cx + 7, top + 4), (cx + 9, base), (cx + 3, base)))
    if sitting:
        # Folded legs on the ground in front.
        pygame.draw.rect(layer, shade, (cx - 11, base - 4, 22, 4))
    if arm is not None:
        shoulder = (cx - 6 if arm[0] < 0 else cx + 6, top + 6)
        pygame.draw.line(layer, robe, shoulder, (shoulder[0] + arm[0], shoulder[1] + arm[1]), 3)
        pygame.draw.rect(layer, SKIN[2], (shoulder[0] + arm[0] - 1, shoulder[1] + arm[1] - 1, 3, 3))
    pygame.draw.rect(layer, SKIN[2], (cx - 4, top - 6, 8, 10))
    pygame.draw.rect(layer, SKIN[1], (cx + 2, top - 6, 2, 10))
    pygame.draw.polygon(layer, BEARD, ((cx - 4, top), (cx + 4, top), (cx + 3, top + 4), (cx - 3, top + 4)))
    layer.set_at((cx - 2, top - 3), INK)
    layer.set_at((cx + 1, top - 3), INK)
    pygame.draw.ellipse(layer, cloth[0], (cx - 6, top - 12, 12, 8))
    pygame.draw.ellipse(layer, cloth[1], (cx, top - 11, 6, 6))


def sky_and_harbour(art, width, horizon, random):
    harbour(art, width, horizon, random)
    dither(art, (0, horizon + 22, width, art.get_height() - horizon - 22), GROUND[0], GROUND[1], 6)


# ---------------------------------------------------------------- the shipwright's beach

def shipyard(size, port):
    width, height = size[0] // PIXEL, size[1] // PIXEL
    style = STALLS.get(port, DEFAULT_STALL)
    random = Random(f"yard {port}")
    art = pygame.Surface((width, height))
    horizon = int(height * 0.36)
    sky_and_harbour(art, width, horizon, random)

    work = pygame.Surface((width, height), pygame.SRCALPHA)
    # A sewn hull on the stocks, seen from the side: a straight keel on blocks, the planking rising
    # in strakes to a sheer that sweeps up to the raked stem and sternpost, and bare frames above.
    keel_y = int(height * 0.64)
    left, right = 16, width - 18
    span = right - left
    for x in (left + 8, width // 2 - 4, right - 18):
        pygame.draw.rect(work, PLANK[0], (x, keel_y + 1, 10, 6))
        pygame.draw.line(work, PLANK[1], (x, keel_y + 1), (x + 9, keel_y + 1))

    def rise(t):
        return int(9 * (2 * t - 1) ** 2)  # the sheer: low amidships, high at the ends

    planked = 4
    for strake in range(planked):
        top = [(x, keel_y - 2 - strake * 4 - rise((x - left) / span) * strake // planked) for x in range(left, right + 1, 2)]
        bottom = [(x, y + 4) for x, y in reversed(top)]
        pygame.draw.polygon(work, PLANK[1 + strake % 2], top + bottom)
        for x, y in top[2:-2:4]:
            work.set_at((x, y), COIR[0])  # one turn of coir stitching per frame
    for index, x in enumerate(range(left + 6, right - 4, 6)):
        t = (x - left) / span
        base = keel_y - 2 - planked * 4 - rise(t) * (planked - 1) // planked + 4
        pygame.draw.line(work, PLANK[0] if index % 2 else PLANK[1], (x, base), (x, base - 10 - rise(t)), 2)
    sheer = [(x, keel_y - 2 - planked * 4 - 10 - rise((x - left) / span) * 2) for x in range(left + 6, right - 3, 3)]
    pygame.draw.lines(work, PLANK[2], False, sheer, 2)
    pygame.draw.line(work, PLANK[0], (left + 2, keel_y + 1), (left - 6, keel_y - 36), 4)  # sternpost
    pygame.draw.line(work, PLANK[0], (right - 2, keel_y + 1), (right + 8, keel_y - 40), 4)  # stem
    pygame.draw.line(work, PLANK[0], (left, keel_y + 1), (right, keel_y + 1), 3)  # keel
    # A shore prop under the bilge.
    pygame.draw.line(work, PLANK[0], (width // 2 + 26, keel_y - 10), (width // 2 + 38, keel_y + 8), 2)
    # Stacked teak and a coil of coir on the sand.
    for row in range(3):
        for column in range(4 - row):
            x, y = 10 + column * 9 + row * 4, height - 30 - row * 6
            pygame.draw.ellipse(work, PLANK[2], (x, y, 8, 6))
            pygame.draw.ellipse(work, PLANK[1], (x + 2, y + 1, 4, 4))
    cx, cy = width - 30, height - 24
    for ring in range(4):
        pygame.draw.ellipse(work, COIR[ring % 2], (cx - 10 + ring, cy - 4 + ring, 22 - ring * 2, 10 - ring * 2), 2)
    # The shipwright with his adze raised, and an apprentice holding a plank.
    robe = style["robe"]
    person(work, width // 2 - 10, height - 14, robe[0], robe[1], style["turban"], arm=(-8, -10))
    pygame.draw.line(work, PLANK[0], (width // 2 - 26, height - 54), (width // 2 - 22, height - 42), 2)
    pygame.draw.rect(work, SILVER[1], (width // 2 - 29, height - 56, 5, 3))
    person(work, width // 2 + 22, height - 10, (214, 196, 158), (176, 160, 126), ((150, 52, 36), (112, 38, 28)),
           arm=(10, -2))
    pygame.draw.line(work, PLANK[2], (width // 2 + 26, height - 38), (width // 2 + 52, height - 46), 3)
    art.blit(outline(work), (0, 0))
    pygame.draw.rect(art, INK, (0, 0, width, height), 1)
    return pygame.transform.scale(art, (width * PIXEL, height * PIXEL))


# ---------------------------------------------------------------- the funduq

def arch(art, x, top, w, h, wall, shade, inside):
    """A pointed arch: a dark doorway in the wall with a lit edge."""
    pygame.draw.rect(art, inside, (x, top + w // 2, w, h - w // 2))
    pygame.draw.polygon(art, inside, ((x, top + w // 2), (x + w // 2, top), (x + w, top + w // 2)))
    pygame.draw.line(art, shade, (x + w, top + w // 2), (x + w, top + h))
    pygame.draw.line(art, wall, (x - 1, top + w // 2), (x + w // 2, top - 1))


def inn(size, port):
    width, height = size[0] // PIXEL, size[1] // PIXEL
    style = STALLS.get(port, DEFAULT_STALL)
    random = Random(f"inn {port}")
    art = pygame.Surface((width, height))
    # Evening over the courtyard.
    dusk = ((44, 52, 86), (92, 76, 104), (176, 110, 92), (226, 166, 110))
    sky = int(height * 0.18)
    for y in range(sky):
        t = y / sky * (len(dusk) - 1)
        band = min(len(dusk) - 2, int(t))
        dither(art, (0, y, width, 1), dusk[band], dusk[band + 1], int((t - band) * 16))
    # Two storeys of arcades round the courtyard: storerooms below, lodgings above.
    wall_top = sky
    dither(art, (0, wall_top, width, int(height * 0.58) - wall_top), STONE[2], STONE[0], 9)
    pygame.draw.line(art, STONE[1], (0, wall_top), (width, wall_top))
    pygame.draw.rect(art, PLANK[0], (0, wall_top + 34, width, 3))  # the gallery
    for index, x in enumerate(range(6, width - 12, 22)):
        arch(art, x, wall_top + 8, 14, 22, STONE[1], STONE[2], LAMPLIGHT[0])
        arch(art, x, wall_top + 44, 14, 30, STONE[1], STONE[2], LAMPLIGHT[1] if index % 2 else LAMPLIGHT[0])
    ground = int(height * 0.58)
    dither(art, (0, ground, width, height - ground), GROUND[0], GROUND[1], 5)
    for y in range(ground, height, 8):
        pygame.draw.line(art, GROUND[0], (0, y), (width, y))

    scene = pygame.Surface((width, height), pygame.SRCALPHA)
    # A well in the middle of the yard.
    wx, wy = width // 2 + 26, ground + 18
    pygame.draw.rect(scene, STONE[0], (wx - 12, wy, 24, 12))
    pygame.draw.rect(scene, STONE[2], (wx + 6, wy, 6, 12))
    pygame.draw.ellipse(scene, STONE[1], (wx - 13, wy - 3, 26, 7))
    pygame.draw.ellipse(scene, (30, 40, 52), (wx - 9, wy - 2, 18, 4))
    pygame.draw.line(scene, PLANK[0], (wx - 10, wy - 1), (wx - 10, wy - 18), 2)
    pygame.draw.line(scene, PLANK[0], (wx + 10, wy - 1), (wx + 10, wy - 18), 2)
    pygame.draw.line(scene, PLANK[1], (wx - 12, wy - 18), (wx + 12, wy - 18), 2)
    # Sailors on a mat, a jar and cups between them, and the innkeeper bringing more.
    mat = pygame.Rect(8, height - 48, 76, 16)
    pygame.draw.rect(scene, CARPET[0], mat)
    pygame.draw.rect(scene, CARPET[2], mat, 1)
    for x in range(mat.x + 4, mat.right - 4, 6):
        scene.set_at((x, mat.centery), CARPET[2])
    cloths = (((150, 52, 36), (112, 38, 28)), ((52, 64, 112), (36, 44, 80)), ((226, 214, 178), (190, 176, 140)))
    for index, (x, cloth) in enumerate(zip((18, 46, 72), cloths)):
        robe = ((214, 196, 158), (176, 160, 126)) if index != 1 else ((120, 94, 60), (92, 70, 44))
        person(scene, x, height - 36, robe[0], robe[1], cloth, sitting=True, arm=((6, 4) if index == 0 else (-6, 4)))
    jar(scene, 30, height - 54, 16)
    for x in (36, 58):
        pygame.draw.rect(scene, CLAY[2], (x, height - 42, 3, 3))
    robe = style["robe"]
    person(scene, width - 26, height - 16, robe[0], robe[1], style["turban"], arm=(-10, -2))
    pygame.draw.ellipse(scene, BRASS[1], (width - 48, height - 50, 14, 4))
    for x in (width - 46, width - 40):
        pygame.draw.rect(scene, CLAY[2], (x, height - 54, 3, 4))
    # Hanging lamps along the gallery.
    for x in range(20, width, 44):
        pygame.draw.line(scene, INK, (x, wall_top + 37), (x, wall_top + 42))
        pygame.draw.rect(scene, BRASS[1], (x - 2, wall_top + 42, 5, 5))
        scene.set_at((x, wall_top + 44), (255, 236, 160))
    art.blit(outline(scene), (0, 0))
    glow = pygame.Surface((width, height), pygame.SRCALPHA)
    for x in range(20, width, 44):
        pygame.draw.circle(glow, (255, 200, 120, 34), (x, wall_top + 45), 12)
    art.blit(glow, (0, 0))
    pygame.draw.rect(art, INK, (0, 0, width, height), 1)
    return pygame.transform.scale(art, (width * PIXEL, height * PIXEL))


# ---------------------------------------------------------------- the counting house

def counting_house(size, port):
    width, height = size[0] // PIXEL, size[1] // PIXEL
    style = STALLS.get(port, DEFAULT_STALL)
    random = Random(f"bank {port}")
    art = pygame.Surface((width, height))
    # A cool plastered room; through a tall arched window, the harbour.
    dither(art, (0, 0, width, height), LAMPLIGHT[1], LAMPLIGHT[2], 5)
    window = pygame.Surface((46, 70))
    harbour(window, 46, 42, random)
    wx, wy = 14, 16
    art.blit(window, (wx, wy + 10))
    pygame.draw.polygon(art, LAMPLIGHT[1], ((wx, wy + 10), (wx, wy - 2), (wx + 23, wy - 2)))
    pygame.draw.polygon(art, LAMPLIGHT[1], ((wx + 46, wy + 10), (wx + 46, wy - 2), (wx + 23, wy - 2)))
    pygame.draw.polygon(art, LAMPLIGHT[2], ((wx, wy + 10), (wx + 23, wy - 1), (wx + 46, wy + 10)), 0)
    art.blit(window.subsurface((0, 0, 46, 12)), (wx, wy + 10), special_flags=0)
    pygame.draw.lines(art, LAMPLIGHT[0], False, ((wx - 1, wy + 80), (wx - 1, wy + 10), (wx + 23, wy - 2),
                                                  (wx + 47, wy + 10), (wx + 47, wy + 80)), 2)
    # A lattice screen across the lower window.
    for x in range(wx, wx + 47, 6):
        pygame.draw.line(art, PLANK[0], (x, wy + 52), (x, wy + 80))
    pygame.draw.line(art, PLANK[0], (wx, wy + 52), (wx + 46, wy + 52), 2)
    # Shelves of ledgers and sealed bags on the right-hand wall.
    shelf = pygame.Rect(width - 66, 20, 58, 66)
    pygame.draw.rect(art, PLANK[0], shelf)
    for row in range(3):
        y = shelf.y + 4 + row * 21
        pygame.draw.rect(art, PLANK[1], (shelf.x, y + 16, shelf.width, 3))
        x = shelf.x + 3
        while x < shelf.right - 6:
            w = random.randint(3, 6)
            color = random.choice((CARPET[0], CARPET[3], PAPER[0], (88, 104, 64)))
            pygame.draw.rect(art, color, (x, y + 4 + random.randint(0, 3), w, 12))
            x += w + 1
    floor = int(height * 0.62)
    dither(art, (0, floor, width, height - floor), LAMPLIGHT[0], LAMPLIGHT[1], 6)

    scene = pygame.Surface((width, height), pygame.SRCALPHA)
    # The carpet, the money-changer seated behind his low table, his balance and his coin.
    carpet = pygame.Rect(10, floor + 4, width - 20, height - floor - 12)
    pygame.draw.rect(scene, CARPET[0], carpet)
    pygame.draw.rect(scene, CARPET[2], carpet.inflate(-6, -6), 1)
    pygame.draw.rect(scene, CARPET[3], carpet.inflate(-12, -12), 1)
    for x in range(carpet.x + 12, carpet.right - 12, 10):
        pygame.draw.polygon(scene, CARPET[1], ((x, carpet.centery), (x + 4, carpet.centery - 4),
                                               (x + 8, carpet.centery), (x + 4, carpet.centery + 4)))
    robe = style["robe"]
    person(scene, width // 2 - 6, floor + 12, robe[0], robe[1], style["turban"], sitting=True, arm=(10, 2))
    table = pygame.Rect(width // 2 - 40, floor + 10, 80, 10)
    pygame.draw.rect(scene, PLANK[1], table)
    pygame.draw.line(scene, PLANK[2], table.topleft, table.topright)
    for x in (table.x + 4, table.right - 7):
        pygame.draw.rect(scene, PLANK[0], (x, table.bottom, 3, 6))
    # The balance: a beam on a post, two pans.
    bx = table.x + 58
    pygame.draw.line(scene, BRASS[0], (bx, table.y - 1), (bx, table.y - 20), 2)
    pygame.draw.line(scene, BRASS[1], (bx - 12, table.y - 19), (bx + 12, table.y - 21), 2)
    for side, drop in ((-12, 10), (12, 8)):
        pygame.draw.line(scene, INK, (bx + side, table.y - 20), (bx + side - 3, table.y - 20 + drop))
        pygame.draw.line(scene, INK, (bx + side, table.y - 20), (bx + side + 3, table.y - 20 + drop))
        pygame.draw.ellipse(scene, BRASS[1], (bx + side - 5, table.y - 20 + drop, 10, 3))
    pygame.draw.rect(scene, GOLD[1], (bx - 14, table.y - 12, 3, 2))
    # Stacks of gold dinars and silver dirhams, and an open ledger.
    for index, (x, metal, count) in enumerate(((table.x + 6, GOLD, 5), (table.x + 13, SILVER, 7),
                                               (table.x + 20, GOLD, 3))):
        for level in range(count):
            pygame.draw.rect(scene, metal[1 + level % 2], (x, table.y - 2 - level * 2, 6, 2))
    pygame.draw.polygon(scene, PAPER[1], ((table.x + 28, table.y - 1), (table.x + 38, table.y - 4),
                                          (table.x + 48, table.y - 1), (table.x + 38, table.y + 1)))
    for y in (-2, 0):
        pygame.draw.line(scene, INK, (table.x + 31, table.y + y), (table.x + 36, table.y + y - 1))
    # An iron-bound strongbox beside him.
    box = pygame.Rect(width - 46, floor + 2, 30, 18)
    pygame.draw.rect(scene, PLANK[1], box)
    pygame.draw.rect(scene, PLANK[2], (box.x, box.y, box.width, 4))
    for x in (box.x + 5, box.right - 7):
        pygame.draw.rect(scene, SILVER[0], (x, box.y, 2, box.height))
    pygame.draw.rect(scene, BRASS[2], (box.centerx - 2, box.y + 7, 4, 4))
    sack(scene, 18, floor - 6, 16, 18, GOLD[1], GOLD[0])
    # A hanging lamp.
    pygame.draw.line(scene, INK, (width // 2 + 20, 0), (width // 2 + 20, 18))
    pygame.draw.polygon(scene, BRASS[1], ((width // 2 + 14, 18), (width // 2 + 26, 18), (width // 2 + 22, 25),
                                          (width // 2 + 18, 25)))
    scene.set_at((width // 2 + 20, 21), (255, 236, 160))
    art.blit(outline(scene), (0, 0))
    glow = pygame.Surface((width, height), pygame.SRCALPHA)
    pygame.draw.circle(glow, (255, 210, 130, 30), (width // 2 + 20, 24), 26)
    art.blit(glow, (0, 0))
    pygame.draw.rect(art, INK, (0, 0, width, height), 1)
    return pygame.transform.scale(art, (width * PIXEL, height * PIXEL))


SCENES = {"shipwright": shipyard, "inn": inn, "bank": counting_house}
