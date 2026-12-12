"""The merchant's stall shown beside each port's market, painted in pixel art.

Like the chart and the desk, the scene is drawn at one third of screen resolution
and enlarged 3x. Each port has its own awning, merchant and run of goods, and the
merchant greets you with what the market is short of and what it has too much of.
"""
from random import Random

import pygame

from market import GLUTTED, WANTED

PIXEL = 3
INK = (40, 26, 20)
BAYER = ((0, 8, 2, 10), (12, 4, 14, 6), (3, 11, 1, 9), (15, 7, 13, 5))

SKY = ((112, 164, 196), (150, 190, 206), (196, 212, 206), (236, 220, 184))
SEA = ((40, 92, 116), (56, 116, 138), (92, 150, 164))
STONE = ((206, 192, 166), (228, 216, 192), (172, 156, 130))  # coral-stone houses: lit, highlight, shade
GROUND = ((176, 146, 104), (196, 168, 124))
WOOD = ((70, 44, 28), (108, 72, 44), (146, 104, 64), (176, 134, 86))
BURLAP = ((120, 94, 60), (156, 126, 84), (188, 160, 112))
WICKER = ((112, 78, 40), (152, 112, 60), (186, 146, 86))
CLAY = ((112, 60, 38), (156, 90, 56), (196, 130, 86))
SKIN = ((96, 58, 38), (134, 86, 58), (164, 112, 78))
BEARD = (54, 40, 34)

# Each port's stall: awning stripes, the merchant's robe, sash and turban, and which goods are piled out front.
STALLS = {
    "Jeddah": {"awning": ((232, 222, 196), (58, 104, 80)), "robe": ((214, 206, 186), (176, 166, 146)),
               "sash": (58, 104, 80), "turban": ((238, 232, 214), (198, 188, 166))},
    "Suakin": {"awning": ((232, 214, 178), (150, 52, 36)), "robe": ((92, 110, 150), (62, 76, 112)),
               "sash": (196, 150, 70), "turban": ((232, 222, 196), (192, 180, 152))},
    "Massawa": {"awning": ((226, 196, 120), (52, 64, 108)), "robe": ((176, 92, 54), (132, 64, 38)),
                "sash": (232, 214, 170), "turban": ((242, 236, 220), (204, 194, 172))},
    "Quseir": {"awning": ((236, 230, 212), (120, 96, 150)), "robe": ((226, 220, 204), (188, 180, 160)),
               "sash": (120, 96, 150), "turban": ((150, 52, 36), (112, 38, 28))},
    "Aden": {"awning": ((214, 160, 60), (122, 40, 34)), "robe": ((60, 86, 70), (42, 62, 50)),
             "sash": (214, 160, 60), "turban": ((238, 232, 214), (198, 188, 166))},
    # The north: woollen gowns and chaperon hoods in dyed broadcloth.
    "London": {"awning": ((226, 214, 184), (150, 40, 36)), "robe": ((120, 44, 40), (88, 30, 28)),
               "sash": (60, 50, 42), "turban": ((40, 52, 88), (28, 38, 66))},
    "Brugge": {"awning": ((222, 208, 170), (40, 70, 120)), "robe": ((44, 60, 104), (30, 42, 76)),
               "sash": (190, 150, 70), "turban": ((120, 30, 40), (88, 22, 30))},
    "Southampton": {"awning": ((226, 216, 190), (70, 96, 60)), "robe": ((96, 110, 70), (70, 82, 50)),
                    "sash": (110, 76, 46), "turban": ((140, 110, 70), (108, 84, 52))},
    "Calais": {"awning": ((232, 224, 200), (52, 74, 120)), "robe": ((150, 130, 100), (116, 98, 74)),
               "sash": (52, 74, 120), "turban": ((150, 40, 36), (112, 30, 26))},
    "Harfleur": {"awning": ((226, 210, 160), (40, 60, 110)), "robe": ((60, 74, 120), (42, 54, 90)),
                 "sash": (214, 180, 90), "turban": ((80, 64, 50), (58, 46, 36))},
    "Bremen": {"awning": ((230, 222, 200), (150, 40, 36)), "robe": ((80, 72, 64), (58, 52, 46)),
               "sash": (150, 40, 36), "turban": ((40, 40, 44), (28, 28, 32))},
    "Bristol": {"awning": ((222, 212, 186), (110, 60, 90)), "robe": ((110, 62, 92), (80, 44, 66)),
                "sash": (60, 50, 42), "turban": ((92, 104, 64), (66, 76, 46))},
    # The Baltic's Hanse towns.
    "Lübeck": {"awning": ((226, 214, 184), (150, 40, 36)), "robe": ((150, 40, 36), (112, 30, 26)),
               "sash": (190, 150, 70), "turban": ((226, 214, 184), (190, 176, 146))},
    "Copenhagen": {"awning": ((230, 222, 200), (170, 40, 40)), "robe": ((60, 74, 120), (42, 54, 90)),
                   "sash": (170, 40, 40), "turban": ((170, 40, 40), (128, 30, 30))},
    "Visby": {"awning": ((226, 216, 190), (70, 90, 120)), "robe": ((96, 84, 70), (72, 62, 52)),
              "sash": (70, 90, 120), "turban": ((70, 90, 120), (50, 66, 90))},
    "Danzig": {"awning": ((228, 218, 196), (140, 36, 40)), "robe": ((140, 36, 40), (104, 26, 30)),
               "sash": (210, 180, 90), "turban": ((40, 40, 44), (28, 28, 32))},
    "Riga": {"awning": ((226, 214, 186), (120, 40, 50)), "robe": ((110, 96, 70), (84, 72, 52)),
             "sash": (120, 40, 50), "turban": ((150, 120, 80), (116, 92, 60))},
    "Stockholm": {"awning": ((222, 214, 190), (40, 80, 140)), "robe": ((40, 80, 140), (28, 58, 104)),
                  "sash": (214, 180, 70), "turban": ((96, 110, 70), (70, 82, 50))},
    "Kalmar": {"awning": ((226, 216, 190), (80, 100, 60)), "robe": ((80, 100, 60), (58, 74, 44)),
               "sash": (110, 76, 46), "turban": ((150, 40, 36), (112, 30, 26))},
    # The Bay of Biscay.
    "Nantes": {"awning": ((232, 226, 206), (30, 30, 34)), "robe": ((40, 40, 44), (28, 28, 32)),
               "sash": (232, 226, 206), "turban": ((232, 226, 206), (196, 188, 166))},
    "La Rochelle": {"awning": ((226, 216, 190), (40, 70, 120)), "robe": ((140, 110, 70), (108, 84, 52)),
                    "sash": (40, 70, 120), "turban": ((40, 70, 120), (28, 50, 90))},
    "Bordeaux": {"awning": ((230, 220, 196), (120, 30, 50)), "robe": ((120, 30, 50), (88, 22, 36)),
                 "sash": (210, 180, 90), "turban": ((60, 74, 120), (42, 54, 90))},
    "Bayonne": {"awning": ((226, 216, 190), (150, 40, 36)), "robe": ((60, 90, 60), (42, 66, 42)),
                "sash": (150, 40, 36), "turban": ((150, 40, 36), (112, 30, 26))},
    "Bilbao": {"awning": ((230, 222, 200), (60, 100, 70)), "robe": ((110, 80, 56), (82, 58, 40)),
               "sash": (60, 100, 70), "turban": ((40, 40, 44), (28, 28, 32))},
    "A Coruña": {"awning": ((232, 226, 206), (40, 70, 130)), "robe": ((96, 84, 70), (72, 62, 52)),
                 "sash": (214, 180, 90), "turban": ((140, 110, 70), (108, 84, 52))},
    "Porto": {"awning": ((230, 222, 200), (50, 90, 60)), "robe": ((50, 70, 110), (36, 50, 80)),
              "sash": (170, 40, 40), "turban": ((96, 84, 70), (72, 62, 52))},
    # Iberia and the Strait: Castilian and Portuguese hoods, Marinid and Nasrid turbans.
    "Lisbon": {"awning": ((234, 228, 210), (40, 80, 140)), "robe": ((40, 80, 140), (28, 58, 104)),
               "sash": (214, 180, 70), "turban": ((180, 60, 40), (136, 44, 30))},
    "Lagos": {"awning": ((236, 230, 214), (200, 140, 40)), "robe": ((200, 190, 160), (164, 154, 126)),
              "sash": (200, 140, 40), "turban": ((60, 90, 120), (42, 66, 90))},
    "Seville": {"awning": ((236, 226, 200), (170, 40, 40)), "robe": ((170, 40, 40), (128, 30, 30)),
                "sash": (220, 180, 70), "turban": ((40, 40, 44), (28, 28, 32))},
    "Ceuta": {"awning": ((232, 222, 196), (40, 110, 80)), "robe": ((226, 220, 204), (188, 180, 160)),
              "sash": (40, 110, 80), "turban": ((238, 232, 214), (198, 188, 166))},
    "Málaga": {"awning": ((232, 214, 170), (120, 40, 90)), "robe": ((120, 40, 90), (88, 30, 66)),
               "sash": (214, 170, 70), "turban": ((238, 232, 214), (198, 188, 166))},
    "Cartagena": {"awning": ((232, 224, 200), (150, 80, 40)), "robe": ((150, 130, 100), (116, 98, 74)),
                  "sash": (150, 80, 40), "turban": ((60, 74, 120), (42, 54, 90))},
    "Salé": {"awning": ((230, 222, 200), (30, 90, 120)), "robe": ((214, 206, 186), (176, 166, 146)),
             "sash": (30, 90, 120), "turban": ((200, 60, 50), (150, 44, 36))},
}
DEFAULT_STALL = STALLS["Jeddah"]

OPENINGS = {
    "Jeddah": "Peace be upon you, traveller. Pilgrims' gold flows through Jeddah.",
    "Suakin": "Welcome to Suakin, friend. The caravans from the Nile came in this week.",
    "Massawa": "Greetings from Massawa. The highland traders have been and gone.",
    "Quseir": "Welcome to Quseir. The camels from Qus bring the Nile's grain over the hills.",
    "Aydhab": "Welcome to Aydhab. The caravan for Aswan leaves when the pilgrims have landed.",
    "Yanbu": "Peace be upon you. Medina's dates are in, and the pilgrims are on the road.",
    "al-Tur": "Welcome, traveller. Fill your casks; the monks' wells are sweet.",
    "Zeila": "Greetings from Zeila. The highland ivory came down with the last caravan.",
    "Aden": "Welcome to Aden, the Indies' door. The monsoon ships are in from Calicut.",
    "London": "Good morrow. The wool fleet is loading at the Custom House quay.",
    "Brugge": "Welcome to Brugge. The Venetian galleys are in at Sluis with pepper and silk.",
    "Southampton": "Good day to you. The Genoese carracks will take every bale of wool we have.",
    "Calais": "Welcome to the Staple. Every sack of English wool is weighed and sealed here.",
    "Harfleur": "Bienvenue. Bay salt and Seine wine, as much as you can lift.",
    "Bremen": "Gott gruesse Euch. The cogs are in from Bergen with stockfish.",
    "Bristol": "Welcome to Bristol. Gascon wine in, Cotswold cloth out, as ever.",
    "Lübeck": "Welcome to Lübeck. Lüneburg salt by the barrel, and the Hanse diet sits next week.",
    "Copenhagen": "Good day. Pay the king's toll on the Sound and the Scania herring is yours.",
    "Visby": "Welcome to Visby. The Novgorod furs are in, and the new walls are finished.",
    "Danzig": "Welcome to Danzig. The Order's grain fills the lofts. Take as much as you can lift.",
    "Riga": "Welcome to Riga. Wax and furs down the Daugava, and precious little to eat.",
    "Stockholm": "Good day. Bergslagen iron and Falun copper here, and we are short of grain.",
    "Kalmar": "Welcome to Kalmar. Keep your coin close; the castle's men count everything.",
    "Nantes": "Bienvenue à Nantes. Bay salt from Bourgneuf, white as snow and cheap.",
    "La Rochelle": "Welcome to La Rochelle. Salt and Aunis wine, loaded under the two towers.",
    "Bordeaux": "Welcome to Bordeaux. The wine fleet sails for London on the first fair wind.",
    "Bayonne": "Agur. Bayonne's whalers came home rich last week; buy before they spend it.",
    "Bilbao": "Welcome to Bilbao. Biscay iron and Castilian wool, by the shipload.",
    "A Coruña": "Welcome, pilgrim or merchant. The road to Santiago starts here, and the walkers are hungry.",
    "Porto": "Bem-vindo. Douro wine and Minho linen, and a caravel on every slip.",
    "Lisbon": "Bem-vindo a Lisboa. Setúbal salt and Algarve figs; the Genoese buy everything.",
    "Lagos": "Welcome to Lagos. Tunny and salt from under the Cape.",
    "Seville": "Welcome to Seville. Oil and grain go down the river; the Genoese bring the rest.",
    "Ceuta": "Peace be upon you. The gold of the Sahara passes through Ceuta, and coral too.",
    "Málaga": "Peace be upon you. Málaga silk and figs, the finest in al-Andalus.",
    "Cartagena": "Welcome to Cartagena. Salt from the pans, and grain is dear.",
    "Salé": "Peace be upon you. Salé's grain is cheap this year, and the Genoese know it.",
}


def dither(art, rect, low, high, level):
    """Fill rect with a Bayer-dithered mix: level 0 is all low, 16 all high."""
    x0, y0, w, h = rect
    for y in range(y0, y0 + h):
        row = BAYER[y % 4]
        for x in range(x0, x0 + w):
            art.set_at((x, y), high if row[x % 4] < level else low)


def outline(layer):
    """Ink a one-pixel outline round everything drawn on layer."""
    mask = pygame.mask.from_surface(layer, 10)
    ring = pygame.Mask(layer.get_size())
    for step in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ring.draw(mask, step)
    ring.erase(mask, (0, 0))
    inked = ring.to_surface(setcolor=INK, unsetcolor=(0, 0, 0, 0))
    inked.blit(layer, (0, 0))
    return inked


# ---------------------------------------------------------------- the view behind the stall

def harbour(art, width, horizon, random):
    for y in range(horizon):
        t = y / horizon * (len(SKY) - 1)
        band = min(len(SKY) - 2, int(t))
        dither(art, (0, y, width, 1), SKY[band], SKY[band + 1], int((t - band) * 16))
    # Low hills across the water, then the sea with sun glints.
    for x in range(width):
        top = horizon - 6 - int(3 * abs(((x * 7 + 13) % 40) / 20 - 1))
        pygame.draw.line(art, (168, 150, 120), (x, top), (x, horizon - 1))
        art.set_at((x, top), (190, 172, 140))
    for y in range(horizon, horizon + 22):
        level = min(16, (y - horizon) * 16 // 22)
        dither(art, (0, y, width, 1), SEA[1], SEA[0], level)
    for _ in range(26):
        x, y = random.randrange(width - 3), random.randrange(horizon + 1, horizon + 18)
        pygame.draw.line(art, SEA[2], (x, y), (x + random.randint(1, 3), y))
    # A distant ship under a mat sail.
    sx, sy = int(width * 0.18), horizon + 7
    pygame.draw.polygon(art, (60, 44, 34), ((sx, sy), (sx + 13, sy), (sx + 11, sy + 3), (sx + 2, sy + 3)))
    pygame.draw.line(art, (60, 44, 34), (sx + 6, sy), (sx + 6, sy - 11))
    pygame.draw.rect(art, (206, 176, 118), (sx + 2, sy - 10, 9, 8))
    pygame.draw.line(art, (60, 44, 34), (sx + 1, sy - 10), (sx + 12, sy - 10))
    # Coral-stone houses of the town along the right-hand shore, and a minaret.
    x = int(width * 0.55)
    while x < width:
        w, h = random.randint(8, 14), random.randint(9, 18)
        top = horizon + 2 - h
        pygame.draw.rect(art, STONE[0], (x, top, w, h))
        pygame.draw.rect(art, STONE[2], (x + w - 2, top, 2, h))
        pygame.draw.line(art, STONE[1], (x, top), (x + w - 1, top))
        for wx in range(x + 2, x + w - 3, 4):
            pygame.draw.rect(art, (96, 70, 48), (wx, top + 4, 2, 3))
        x += w + random.randint(0, 2)
    mx = int(width * 0.78)
    pygame.draw.rect(art, STONE[0], (mx, horizon - 34, 5, 34))
    pygame.draw.rect(art, STONE[2], (mx + 4, horizon - 34, 1, 34))
    pygame.draw.rect(art, STONE[1], (mx - 1, horizon - 26, 7, 2))
    pygame.draw.polygon(art, STONE[0], ((mx, horizon - 34), (mx + 2, horizon - 39), (mx + 4, horizon - 34)))


def awning(art, width, colors, depth=18):
    stripe = 9
    for x in range(width):
        color = colors[(x // stripe) % 2]
        pygame.draw.line(art, color, (x, 0), (x, depth))
        # Scalloped hem: each stripe ends in a rounded tongue.
        phase = (x % stripe) - stripe / 2
        hang = depth + 3 - int(phase * phase / 7)
        pygame.draw.line(art, color, (x, depth), (x, hang))
        art.set_at((x, hang + 1), INK)
    for y in range(0, depth, 3):
        pygame.draw.line(art, tuple(max(0, c - 26) for c in colors[1]), (0, y + 2), (width, y + 2))
    pygame.draw.line(art, INK, (0, depth - 1), (width, depth - 1))
    # Shadow cast by the awning.
    shade = pygame.Surface((width, 6), pygame.SRCALPHA)
    shade.fill((20, 12, 8, 70))
    art.blit(shade, (0, depth + 4))


# ---------------------------------------------------------------- the merchant

def merchant(layer, cx, base, style):
    robe, shade = style["robe"]
    turban, turban_shade = style["turban"]
    # Robe: broad shoulders tapering to the counter, lit from the left.
    pygame.draw.polygon(layer, robe, ((cx - 18, base), (cx - 14, base - 30), (cx - 8, base - 36),
                                      (cx + 8, base - 36), (cx + 14, base - 30), (cx + 18, base)))
    pygame.draw.polygon(layer, shade, ((cx + 3, base - 36), (cx + 8, base - 36), (cx + 14, base - 30),
                                       (cx + 18, base), (cx + 6, base)))
    pygame.draw.line(layer, shade, (cx, base - 34), (cx, base))
    pygame.draw.rect(layer, style["sash"], (cx - 16, base - 14, 33, 4))
    # Raised right hand in greeting.
    pygame.draw.polygon(layer, robe, ((cx - 14, base - 30), (cx - 24, base - 40), (cx - 21, base - 44),
                                      (cx - 10, base - 34)))
    pygame.draw.rect(layer, SKIN[2], (cx - 25, base - 50, 5, 7))
    pygame.draw.line(layer, SKIN[1], (cx - 21, base - 50), (cx - 21, base - 44))
    # Head: face and beard.
    pygame.draw.rect(layer, SKIN[2], (cx - 6, base - 52, 12, 14))
    pygame.draw.rect(layer, SKIN[1], (cx + 3, base - 52, 3, 14))
    pygame.draw.polygon(layer, BEARD, ((cx - 6, base - 44), (cx + 6, base - 44), (cx + 5, base - 36),
                                       (cx, base - 33), (cx - 5, base - 36)))
    pygame.draw.line(layer, SKIN[2], (cx - 2, base - 42), (cx + 2, base - 42))  # mouth in the beard
    layer.set_at((cx - 3, base - 48), INK)
    layer.set_at((cx + 2, base - 48), INK)
    pygame.draw.line(layer, SKIN[0], (cx, base - 47), (cx, base - 45))
    # A wrapped turban, wider than the head, with its folds.
    pygame.draw.ellipse(layer, turban, (cx - 10, base - 63, 20, 13))
    pygame.draw.ellipse(layer, turban_shade, (cx - 2, base - 62, 12, 11))
    pygame.draw.ellipse(layer, turban, (cx - 9, base - 62, 14, 10))
    for fold in range(3):
        pygame.draw.line(layer, turban_shade, (cx - 8 + fold * 4, base - 54 - fold), (cx - 3 + fold * 4, base - 60))


# ---------------------------------------------------------------- goods

def sack(layer, x, y, w, h, content, content_shade):
    pygame.draw.polygon(layer, BURLAP[1], ((x, y + h), (x + 1, y + 4), (x + w - 1, y + 4), (x + w, y + h)))
    pygame.draw.polygon(layer, BURLAP[0], ((x + w * 2 // 3, y + 4), (x + w - 1, y + 4), (x + w, y + h),
                                           (x + w * 2 // 3 + 1, y + h)))
    pygame.draw.line(layer, BURLAP[2], (x + 1, y + 5), (x + w - 2, y + 5))  # rolled-down lip
    pygame.draw.ellipse(layer, content, (x + 1, y, w - 2, 7))
    pygame.draw.ellipse(layer, content_shade, (x + w // 2, y + 2, w // 2 - 1, 4))
    for stitch in range(y + 8, y + h - 1, 3):
        layer.set_at((x + 2, stitch), BURLAP[0])


def basket(layer, x, y, w, content, content_shade):
    h = 9
    pygame.draw.rect(layer, WICKER[1], (x, y + 4, w, h))
    for row in range(y + 5, y + 4 + h, 2):
        pygame.draw.line(layer, WICKER[0], (x, row), (x + w - 1, row))
    pygame.draw.line(layer, WICKER[2], (x, y + 4), (x + w - 1, y + 4))
    # A heaped cone of spice or dates.
    pygame.draw.polygon(layer, content, ((x + 1, y + 5), (x + w // 2, y - 2), (x + w - 2, y + 5)))
    pygame.draw.polygon(layer, content_shade, ((x + w // 2, y - 2), (x + w - 2, y + 5), (x + w // 2 + 1, y + 5)))


def jar(layer, x, y, h):
    w = h * 2 // 3
    pygame.draw.ellipse(layer, CLAY[1], (x, y + 3, w, h - 3))
    pygame.draw.ellipse(layer, CLAY[0], (x + w // 2, y + 5, w // 2, h - 7))
    pygame.draw.rect(layer, CLAY[1], (x + w // 2 - 2, y, 5, 4))
    pygame.draw.line(layer, CLAY[2], (x + w // 2 - 3, y), (x + w // 2 + 2, y))
    pygame.draw.line(layer, CLAY[2], (x + 2, y + 7), (x + 2, y + h - 6))


def bolt(layer, x, y, w, color, shade):
    pygame.draw.rect(layer, color, (x, y, w, 6))
    pygame.draw.line(layer, shade, (x, y + 4), (x + w - 1, y + 4))
    pygame.draw.line(layer, tuple(min(255, c + 30) for c in color), (x, y + 1), (x + w - 1, y + 1))
    pygame.draw.ellipse(layer, shade, (x + w - 3, y, 4, 6))


def stall(size, port):
    """The full painted scene for one port, at screen size."""
    width, height = size[0] // PIXEL, size[1] // PIXEL
    style = STALLS.get(port, DEFAULT_STALL)
    random = Random(port)
    art = pygame.Surface((width, height))
    horizon = int(height * 0.40)
    harbour(art, width, horizon, random)

    counter_top = int(height * 0.66)
    # The packed-sand ground of the souk in front of the counter.
    dither(art, (0, horizon + 22, width, height - horizon - 22), GROUND[0], GROUND[1], 6)

    figure = pygame.Surface((width, height), pygame.SRCALPHA)
    merchant(figure, width // 2 + 4, counter_top + 2, style)
    # A hanging balance from the awning, and stacked jars on a shelf behind.
    pygame.draw.line(figure, INK, (width // 2 + 30, 18), (width // 2 + 30, counter_top - 30))
    pygame.draw.line(figure, (176, 140, 70), (width // 2 + 22, counter_top - 30), (width // 2 + 38, counter_top - 30))
    for side in (22, 38):
        pygame.draw.line(figure, INK, (width // 2 + side, counter_top - 30), (width // 2 + side, counter_top - 24))
        pygame.draw.line(figure, (196, 160, 84), (width // 2 + side - 3, counter_top - 23),
                         (width // 2 + side + 3, counter_top - 23))
    art.blit(outline(figure), (0, 0))

    # The counter: a plank top over a front of boards.
    pygame.draw.rect(art, WOOD[1], (6, counter_top, width - 12, 18))
    for board in range(10, width - 12, 12):
        pygame.draw.line(art, WOOD[0], (board, counter_top + 3), (board, counter_top + 17))
    pygame.draw.rect(art, WOOD[3], (4, counter_top - 3, width - 8, 3))
    pygame.draw.line(art, WOOD[2], (4, counter_top), (width - 5, counter_top))
    pygame.draw.rect(art, INK, (4, counter_top - 4, width - 8, 23), 1)
    # Wares laid out on the counter: bolts of cloth and a little heap of salt.
    goods = pygame.Surface((width, height), pygame.SRCALPHA)
    bolt(goods, 12, counter_top - 9, 22, (52, 64, 112), (36, 44, 80))
    bolt(goods, 14, counter_top - 15, 20, (164, 62, 42), (118, 42, 30))
    bolt(goods, width - 40, counter_top - 9, 24, (214, 196, 150), (170, 150, 108))
    pygame.draw.polygon(goods, (236, 234, 226), ((width - 66, counter_top - 3), (width - 58, counter_top - 10),
                                                 (width - 50, counter_top - 3)))

    # Sacks, baskets and jars in front, set out a little differently in each port.
    floor = counter_top + 24
    spice = [((176, 52, 34), (126, 36, 26)), ((214, 160, 52), (168, 116, 34)), ((122, 74, 44), (88, 52, 32))]
    random.shuffle(spice)
    sack(goods, 6, floor + 4, 20, 22, (240, 238, 230), (204, 200, 190))  # salt
    basket(goods, 30, floor + 12, 16, *spice[0])
    basket(goods, 48, floor + 16, 14, *spice[1])
    jar(goods, 66, floor + 2, 24)
    jar(goods, 82, floor + 6, 20)
    basket(goods, 100, floor + 14, 16, (110, 64, 40), (82, 46, 30))  # dates
    sack(goods, width - 26, floor + 6, 20, 20, *spice[2])
    lower = height - floor - 22
    sack(goods, 14, floor + lower - 2, 22, 18, (226, 214, 180), (190, 176, 140))  # grain
    basket(goods, 42, floor + lower + 6, 18, *spice[0])
    jar(goods, width - 44, floor + lower - 4, 22)
    bolt(goods, 64, floor + lower + 12, 30, (52, 64, 112), (36, 44, 80))
    bolt(goods, 66, floor + lower + 6, 26, (164, 62, 42), (118, 42, 30))
    art.blit(outline(goods), (0, 0))

    # Awning poles and the awning across the top, framing the scene.
    for pole in (3, width - 6):
        pygame.draw.rect(art, WOOD[1], (pole, 14, 3, counter_top - 14))
        pygame.draw.line(art, WOOD[3], (pole, 14), (pole, counter_top - 4))
        pygame.draw.rect(art, INK, (pole - 1, 14, 5, counter_top - 14), 1)
    awning(art, width, style["awning"])
    pygame.draw.rect(art, INK, (0, 0, width, height), 1)
    return pygame.transform.scale(art, (width * PIXEL, height * PIXEL))


def greeting(port, listings):
    """What the merchant says: a port's welcome, then the good most wanted and the one in glut."""
    if not listings:  # a harbour with nothing on its market: the welcome alone
        return [OPENINGS.get(port, "Welcome, traveller.")]
    wanted = min(listings.items(), key=lambda item: item[1].stock / item[1].demand)
    glutted = max(listings.items(), key=lambda item: item[1].stock / item[1].demand)
    lines = [OPENINGS.get(port, "Welcome, traveller.")]
    if wanted[1].stock < wanted[1].demand * WANTED:
        lines.append(f"Bring me {wanted[0].called} and I pay well; there is little to be had.")
    if glutted[1].stock > glutted[1].demand * GLUTTED:
        lines.append(f"{glutted[0].called.capitalize()} is cheap this week. The storerooms are full of it.")
    return lines
