"""The ship chandler's shop: rope, tar, lanterns and the crew's stores, behind a counter on the quay.

Painted like the other port scenes (a third of screen resolution, Bayer-dithered, inked round every
figure), once for each look: the north's timber and daub under a grey sky, the south's whitewash and
terracotta under a blue one, and the Levant's coral stone and pointed arch. In each, coils of rope and
tackle blocks hang from the beam, lanterns and flasks of aqua vitae and vinegar stand on the shelves,
the chandler waits behind his counter, and tar, casks and an anchor crowd the floor.
"""
from random import Random

import pygame

import market_art
import north_art
from market_art import CLAY, INK, PIXEL, dither, jar, outline
from north_art import GLASS, IRON, OAK, PEWTER, ROOF, WHITEWASH, cask, gown_and_hood, leaded_window, northerner
from port_art import BRASS, COIR, PLANK, arch, person

HEMP = ((132, 108, 70), (176, 150, 102), (206, 184, 136))  # tarred hemp is darker: HEMP[0]
TAR = ((22, 18, 16), (48, 40, 34))
HORN = ((226, 176, 88), (252, 226, 150))  # a lantern's horn panes, lit
VINEGAR = ((92, 112, 54), (130, 150, 76))
AQUA_VITAE = ((112, 150, 170), (168, 200, 210))
# Each look: the wall, its shade and specks, the beam, the floor's two tones and its joints.
LOOKS = {
    "north": {"wall": (north_art.DAUB[0], north_art.DAUB[1]), "speck": north_art.DAUB[2], "beam": OAK,
              "floor": (OAK[1], OAK[2]), "joint": OAK[0], "rope": HEMP},
    "south": {"wall": (WHITEWASH[1], WHITEWASH[0]), "speck": WHITEWASH[1], "beam": OAK,
              "floor": (ROOF[2], ROOF[0]), "joint": ROOF[2], "rope": HEMP},
    "levant": {"wall": (market_art.STONE[2], market_art.STONE[0]), "speck": market_art.STONE[2], "beam": PLANK,
               "floor": (market_art.GROUND[0], market_art.GROUND[1]), "joint": market_art.GROUND[0], "rope": COIR},
}


# ---------------------------------------------------------------- the chandler's wares

def coil(layer, cx, cy, w, h, rope, rings=4):
    """A coil of rope seen from the side: rings inside one another, the lit strand and the shaded one."""
    for ring in range(rings):
        pygame.draw.ellipse(layer, rope[ring % 2], (cx - w // 2 + ring * 2, cy - h // 2 + ring,
                                                    w - ring * 4, h - ring * 2), 2)
    pygame.draw.ellipse(layer, INK, (cx - 2, cy - 1, 4, 2))


def hanging_coil(layer, x, beam, drop, rope):
    """A coil hung from the beam on a lashing, as chandlers kept them."""
    pygame.draw.line(layer, INK, (x, beam), (x, beam + drop))
    pygame.draw.ellipse(layer, rope[1], (x - 8, beam + drop, 16, 24), 3)
    pygame.draw.ellipse(layer, rope[0], (x - 6, beam + drop + 2, 12, 20), 2)
    pygame.draw.rect(layer, rope[-1], (x - 2, beam + drop - 1, 4, 4))  # the lashing


def block(layer, x, y, wood):
    """A tackle block: an oval shell with the sheave's pin, and its strop above."""
    pygame.draw.line(layer, INK, (x + 3, y - 6), (x + 3, y))
    pygame.draw.ellipse(layer, wood[2], (x, y, 7, 10))
    pygame.draw.ellipse(layer, wood[1], (x + 4, y + 1, 3, 8))
    layer.set_at((x + 3, y + 5), IRON[2])


def lantern(layer, x, y, lit=True):
    """A ship's lantern: an iron frame round horn panes, a cone of a top and a ring to hang it by."""
    pygame.draw.rect(layer, HORN[0] if lit else PEWTER[0], (x, y + 4, 7, 9))
    if lit:
        pygame.draw.rect(layer, HORN[1], (x + 2, y + 6, 3, 5))
    for post in (x, x + 3, x + 6):
        pygame.draw.line(layer, IRON[0], (post, y + 4), (post, y + 12))
    pygame.draw.polygon(layer, IRON[1], ((x - 1, y + 4), (x + 3, y), (x + 7, y + 4)))
    pygame.draw.rect(layer, IRON[0], (x - 1, y + 13, 9, 2))
    pygame.draw.circle(layer, IRON[1], (x + 3, y - 1), 1)


def flask(layer, x, y, glass):
    """A round glass flask with a long neck: aqua vitae's or vinegar's."""
    pygame.draw.ellipse(layer, glass[0], (x, y + 5, 8, 8))
    pygame.draw.ellipse(layer, glass[1], (x + 1, y + 6, 3, 3))
    pygame.draw.rect(layer, glass[0], (x + 3, y, 2, 6))
    pygame.draw.rect(layer, OAK[2], (x + 3, y - 1, 2, 2))  # the stopper


def bundle(layer, x, y):
    """Remedies: a linen bundle tied with red thread, herbs sticking out of the top."""
    pygame.draw.rect(layer, north_art.PAPER[1], (x, y + 3, 9, 7), border_radius=2)
    pygame.draw.line(layer, (176, 52, 40), (x, y + 6), (x + 8, y + 6))
    pygame.draw.line(layer, (176, 52, 40), (x + 4, y + 3), (x + 4, y + 9))
    for sprig in (x + 2, x + 5, x + 7):
        pygame.draw.line(layer, (96, 118, 64), (sprig, y + 3), (sprig - 1, y))


def anchor(layer, x, y, h):
    """An iron anchor leaning on the wall: ring, wooden stock, shank, curved arms and their flukes."""
    pygame.draw.circle(layer, IRON[1], (x, y + 2), 3, 1)
    pygame.draw.rect(layer, OAK[2], (x - 9, y + 6, 18, 3))
    pygame.draw.line(layer, OAK[3], (x - 9, y + 6), (x + 8, y + 6))
    pygame.draw.line(layer, IRON[1], (x, y + 4), (x, y + h), 3)
    pygame.draw.arc(layer, IRON[1], (x - 12, y + h - 14, 24, 16), 3.3, 6.1, 3)
    for side in (-1, 1):
        tip = (x + side * 12, y + h - 9)
        pygame.draw.polygon(layer, IRON[2], (tip, (tip[0] - side * 2, tip[1] - 6), (tip[0] + side * 3, tip[1] - 4)))


def tar_barrel(layer, x, y):
    """An open barrel of pine tar, a ladle standing in it."""
    cask(layer, x, y, 18, 22, standing=True, filling=(TAR[0], TAR[1]))
    pygame.draw.line(layer, OAK[1], (x + 12, y + 2), (x + 18, y - 10), 2)
    pygame.draw.rect(layer, IRON[1], (x + 9, y + 1, 4, 2))


# ---------------------------------------------------------------- the shop

def chandlery(size, port, look="north"):
    """The chandler's shop in port, in its sea's look: "north", "south" or "levant"."""
    width, height = size[0] // PIXEL, size[1] // PIXEL
    palette = LOOKS[look]
    rope = palette["rope"]
    random = Random(f"chandler {look} {port}")
    art = pygame.Surface((width, height))
    floor = int(height * 0.6)

    # The back wall under its beams, and the floor before the counter.
    dither(art, (0, 0, width, floor), *palette["wall"], 8)
    for _ in range(24):
        art.set_at((random.randrange(width), random.randrange(12, floor)), palette["speck"])
    beam = palette["beam"]
    pygame.draw.rect(art, beam[0], (0, 0, width, 7))
    pygame.draw.rect(art, beam[1], (0, 7, width, 5))
    pygame.draw.line(art, beam[2], (0, 7), (width, 7))
    if look != "levant":
        for x in (0, width - 5):
            pygame.draw.rect(art, OAK[1], (x, 12, 5, floor - 12))
            pygame.draw.line(art, OAK[2], (x, 12), (x, floor))
    dither(art, (0, floor, width, height - floor), *palette["floor"], 7)
    if look == "south":  # terracotta tiles
        for y in range(floor + 5, height, 8):
            pygame.draw.line(art, palette["joint"], (0, y), (width, y))
            for x in range((y // 8) % 2 * 6, width, 12):
                pygame.draw.line(art, palette["joint"], (x, y), (x, y + 7))
    elif look == "north":  # boards running into the room
        for x in range(-40, width + 40, 12):
            pygame.draw.line(art, palette["joint"], (width // 2 + (x - width // 2) // 3, floor), (x, height))
    else:  # beaten earth
        for _ in range(40):
            x, y = random.randrange(width - 3), random.randrange(floor + 2, height)
            pygame.draw.line(art, palette["joint"], (x, y), (x + 2, y))

    # The way out onto the quay: a leaded window in the north, open shutters in the south, an arch in the
    # Levant, and the harbour beyond.
    opening = pygame.Rect(9, 20, 44, 52)
    view = pygame.Surface(opening.size)
    if look == "levant":
        market_art.harbour(view, opening.width, 30, random)
        dither(view, (0, 52, opening.width, opening.height - 52), *palette["floor"], 6)
        shaped = pygame.Surface(opening.size)
        shaped.fill((1, 2, 3))
        arch(shaped, 0, 0, opening.width, opening.height, (1, 2, 3), (1, 2, 3), (0, 0, 0))
        shaped.set_colorkey((0, 0, 0))
        view.blit(shaped, (0, 0))
        view.set_colorkey((1, 2, 3))
        art.blit(view, opening)
        pygame.draw.line(art, market_art.STONE[1], (opening.x - 1, opening.y + opening.width // 2),
                         (opening.centerx, opening.y - 1), 2)
        pygame.draw.line(art, market_art.STONE[1], (opening.centerx, opening.y - 1),
                         (opening.right, opening.y + opening.width // 2), 2)
    else:
        north_art.harbour(view, opening.width, 30, random, south=look == "south")
        if look == "north":
            leaded_window(art, opening, view)
        else:
            art.blit(view, opening)
            pygame.draw.rect(art, OAK[1], opening.inflate(4, 4), 2)
            for side in (opening.x - 14, opening.right + 2):  # the shutters, folded back
                pygame.draw.rect(art, (52, 96, 120), (side, opening.y, 12, opening.height))
                for slat in range(opening.y + 3, opening.bottom - 2, 5):
                    pygame.draw.line(art, (36, 70, 92), (side + 1, slat), (side + 10, slat))
            pygame.draw.rect(art, OAK[3], (opening.x - 3, opening.bottom + 2, opening.width + 6, 2))

    # Shelves on the right-hand wall: lanterns, flasks of aqua vitae and vinegar, and remedies.
    shelf_x = width - 58
    stock = pygame.Surface((width, height), pygame.SRCALPHA)
    for shelf_y in (40, 66):
        pygame.draw.rect(stock, beam[2], (shelf_x, shelf_y, 52, 3))
        pygame.draw.line(stock, beam[1], (shelf_x, shelf_y + 3), (shelf_x + 51, shelf_y + 3))
    for index, x in enumerate(range(shelf_x + 3, shelf_x + 48, 12)):
        lantern(stock, x, 25, lit=index % 2 == 0)
    for index, x in enumerate(range(shelf_x + 2, shelf_x + 26, 9)):
        flask(stock, x, 53, AQUA_VITAE if index % 2 == 0 else VINEGAR)
    if look == "levant":
        jar(stock, shelf_x + 30, 50, 16)
    else:
        bundle(stock, shelf_x + 30, 56)
    bundle(stock, shelf_x + 41, 56)
    # From the beam: coils of rope beside the window, and tackle blocks over it.
    hanging_coil(stock, 63, 12, 8, rope)
    hanging_coil(stock, 74, 12, 18, rope)
    block(stock, 34, 16, beam)
    block(stock, 43, 19, beam)
    art.blit(outline(stock), (0, 0))

    # The chandler behind his counter, in the port's colours, and the counter with its wares.
    figure = pygame.Surface((width, height), pygame.SRCALPHA)
    counter = pygame.Rect(48, floor + 2, width - 52, 22)
    if look == "levant":
        style = market_art.STALLS.get(port, market_art.DEFAULT_STALL)
        person(figure, width - 34, counter.y + 4, style["robe"][0], style["robe"][1], style["turban"], arm=(-8, 2))
    else:
        style, gown, hood = gown_and_hood(port)
        northerner(figure, width - 34, counter.y + 4, gown, hood, arm=(-8, 4), beard=True, apron=north_art.PAPER[0])
    art.blit(outline(figure), (0, 0))
    pygame.draw.rect(art, beam[1], counter)
    for board in range(counter.x + 8, counter.right, 12):
        pygame.draw.line(art, beam[0], (board, counter.y + 3), (board, counter.bottom - 1))
    pygame.draw.rect(art, beam[3] if len(beam) > 3 else beam[2], (counter.x - 2, counter.y - 3, counter.width + 4, 3))
    pygame.draw.rect(art, INK, (counter.x - 2, counter.y - 4, counter.width + 4, counter.height + 4), 1)
    wares = pygame.Surface((width, height), pygame.SRCALPHA)
    coil(wares, counter.x + 14, counter.y - 6, 18, 8, rope, rings=3)
    cask(wares, counter.x + 28, counter.y - 12, 16, 10)
    flask(wares, counter.x + 48, counter.y - 14, AQUA_VITAE)
    pygame.draw.rect(wares, CLAY[1] if look == "levant" else PEWTER[1], (counter.x + 60, counter.y - 7, 5, 6))  # a measure
    art.blit(outline(wares), (0, 0))

    # On the floor: the anchor against the wall, a great coil of cable, tar, and casks of ale and wine.
    ground = pygame.Surface((width, height), pygame.SRCALPHA)
    anchor(ground, 22, floor - 22, 42)
    coil(ground, 26, height - 34, 40, 16, rope, rings=5)
    tar_barrel(ground, 32, floor + 4)
    cask(ground, 50, height - 26, 26, 15)
    cask(ground, 78, height - 24, 26, 15)
    cask(ground, 64, height - 38, 24, 14)
    if look == "levant":
        jar(ground, width - 22, height - 40, 24)
        jar(ground, width - 40, height - 34, 20)
    else:
        cask(ground, width - 36, height - 30, 14, 20, standing=True, filling=(VINEGAR[0], VINEGAR[1]))
        cask(ground, width - 20, height - 34, 14, 22, standing=True)
    art.blit(outline(ground), (0, 0))

    # The light from the quay, and the lantern's glow.
    glow = pygame.Surface((width, height), pygame.SRCALPHA)
    for radius, alpha in ((50, 16), (30, 20)):
        pygame.draw.circle(glow, (255, 236, 190, alpha), opening.center, radius)
    for x in range(shelf_x + 6, shelf_x + 48, 24):  # the lit lanterns on the shelf
        pygame.draw.circle(glow, (255, 190, 100, 26), (x, 34), 9)
    art.blit(glow, (0, 0))
    pygame.draw.rect(art, INK, art.get_rect(), 1)
    return pygame.transform.scale(art, (width * PIXEL, height * PIXEL))
