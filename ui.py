"""The navigator's desk: chart frame, instruments, ledger sidebar and key footer.

Frames, icons and dials are drawn as pixel art at one third of screen
resolution and enlarged 3x, so they share the chart's pixel grid. Text is
set in EB Garamond at full resolution, like ink on parchment.
"""
from random import Random

import pygame
from pygame import Vector2

from market import SUPPLIES, WARES
from sailing import CALM_CURRENT_SPEED, MAX_FATIGUE, MAX_HEALTH, MAX_HULL, current_at
from ship_fx import trim_of
from terrain import FONT_DIR, TILE
from vessels import SAIL_SETTINGS, SAIL_SPREAD
from weather import compass, name_for

PIXEL = 3
CANVAS_SIZE = (2560, 1440)
FRAME = 42  # chart border: wood, brass and the degree scale
CHART_ORIGIN = (30 + FRAME, 30 + FRAME)
CHART_VIEW = (90 * TILE, 59 * TILE)  # the window onto the chart; the world beyond scrolls into it
SIDEBAR_GAP = 24

NIGHT = (13, 22, 32)
NIGHT_WAVE = (22, 36, 50)
WOOD_DARK = (34, 21, 15)
WOOD = (78, 49, 31)
WOOD_GRAIN = (62, 38, 24)
WOOD_LIGHT = (116, 76, 47)
BRASS_DARK = (118, 82, 38)
BRASS = (196, 152, 78)
BRASS_LIGHT = (240, 208, 132)
PARCHMENT = (234, 216, 176)
PARCHMENT_SHADE = (214, 190, 142)
PARCHMENT_EDGE = (186, 152, 102)
INK = (52, 34, 24)
INK_SOFT = (112, 84, 60)
INK_FAINT = (150, 124, 94)
RUBRIC = (150, 42, 30)
SEA_INK = (36, 82, 104)
GREEN_INK = (56, 104, 62)
LIGHT_TEXT = (232, 216, 180)
WIND_BLUE = (52, 112, 150)
CURRENT_TEAL = (40, 132, 120)


def clock(hours):
    return f"Day {int(hours // 24) + 1}", f"{int(hours % 24):02}:00"


ICON_ADVANCE = 36  # from an icon's left edge to the figure beside it


# The footer's shorter words, tried one at a time in this order when its keys crowd the screen (the reef's
# instructions last); then the keys it can go without.
FOOTER_SHORT = (("Full screen", "Full"), ("Read the water", "Read water"), ("Whole chart", "Chart"),
                ("Close view", "Zoom"), ("Raise anchor", "Anchor"), ("Drop anchor", "Anchor"),
                ("Shake out / take in a reef", "Reef"))
FOOTER_SPARE = ("F11", "V", "R")


def fit_footer(font, keys, room):
    """The footer's keys, as many and as fully worded as fit room pixels: long words go short one by one,
    then the keys it can spare drop out, and last a dock line stops naming its port."""
    def width(keys):
        return sum(font.size(key)[0] + 24 + 12 + font.size(action)[0] + 26 for key, action in keys)

    for long, short in FOOTER_SHORT:
        if width(keys) <= room:
            return keys
        keys = tuple((key, short if action == long else action) for key, action in keys)
    for spare in FOOTER_SPARE:
        if width(keys) <= room:
            return keys
        keys = tuple(entry for entry in keys if entry[0] != spare)
    if width(keys) > room:
        keys = tuple((key, "Dock" if action.startswith("Dock at") else action) for key, action in keys)
    return keys


def short_coins(value):
    """A sum of coins in a few characters, for where the full figure won't fit: 12.3K, 456K, 1.23M."""
    size = abs(value)
    sign = "-" if value < 0 else ""
    if size < 1000:
        return f"{sign}{size}"
    for limit, letter in ((1_000_000_000, "B"), (1_000_000, "M"), (1000, "K")):
        if size >= limit:
            figure = size / limit
            digits = 0 if figure >= 100 else 1 if figure >= 10 else 2
            figure = f"{figure:.{digits}f}".rstrip("0").rstrip(".") if digits else f"{figure:.0f}"
            if figure == "1000" and letter != "B":  # 999,999 rounds up into the next letter
                return short_coins(value // abs(value) * limit * 1000)
            return f"{sign}{figure}{letter}"


def fit_row(font, values, extras, room):
    """Figures for a row of sums sharing room pixels (extras: the width each one's icon and label take).
    Each is written in full while the row fits; past that, the widest are shortened one by one, where the
    short form is narrower (12.3K is, 8.64K isn't), until it does."""
    figures = [f"{value:,}" for value in values]
    while sum(font.size(figure)[0] for figure in figures) + sum(extras) > room:
        narrower = [index for index, value in enumerate(values)
                    if font.size(short_coins(value))[0] < font.size(figures[index])[0]]
        if not narrower:
            break
        widest = max(narrower, key=lambda index: font.size(figures[index])[0])
        figures[widest] = short_coins(values[widest])
    return figures


class Face(pygame.font.Font):
    """A font that borrows any letter it lacks from a fallback cut. The bundled EB Garamond bold has no
    accented letters (Lübeck, Málaga, al-Mubāraka), so they come from the regular cut, drawn twice a
    pixel apart to stand as heavy as the bold beside them."""

    CACHED = 4000  # rendered lines kept for reuse: most of the desk's text is the same from frame to frame

    def __init__(self, path, size):
        super().__init__(path, size)
        self.fallback = None
        self.rendered = {}  # (text, antialias, colour, background) -> image; images are never drawn on
        self.box = pygame.image.tobytes(super().render("\ue000", False, (0, 0, 0)), "RGB")
        self.missing = {}

    def lacks(self, char):
        if char not in self.missing:
            drawn = pygame.image.tobytes(super().render(char, False, (0, 0, 0)), "RGB")
            self.missing[char] = ord(char) > 127 and drawn == self.box
        return self.missing[char]

    def runs(self, text):
        """The text in runs of letters this font has (True) and letters it borrows (False)."""
        runs = []
        for char in text:
            own = self.fallback is None or not self.lacks(char)
            if runs and runs[-1][1] == own:
                runs[-1][0] += char
            else:
                runs.append([char, own])
        return runs

    def size(self, text):
        runs = self.runs(text)
        if len(runs) <= 1 and (not runs or runs[0][1]):
            return super().size(text)
        width = sum(super(Face, self).size(run)[0] if own else self.fallback.size(run)[0] + 1 for run, own in runs)
        return width, self.get_height()

    def render(self, text, antialias, color, bgcolor=None):
        key = text, antialias, tuple(color), bgcolor and tuple(bgcolor)
        image = self.rendered.pop(key, None)
        if image is None:
            image = self.render_runs(text, antialias, color, bgcolor)
            if len(self.rendered) >= self.CACHED:
                del self.rendered[next(iter(self.rendered))]  # the line least recently drawn
        self.rendered[key] = image  # last in, as the most recently drawn
        return image

    def render_runs(self, text, antialias, color, bgcolor=None):
        runs = self.runs(text)
        if len(runs) <= 1 and (not runs or runs[0][1]):
            return super().render(text, antialias, color, bgcolor)
        surface = pygame.Surface(self.size(text), pygame.SRCALPHA)
        if bgcolor is not None:
            surface.fill(bgcolor)
        x, drop = 0, self.get_ascent() - self.fallback.get_ascent()
        for run, own in runs:
            if own:
                image = super().render(run, antialias, color)
                surface.blit(image, (x, 0))
            else:
                image = self.fallback.render(run, antialias, color)
                surface.blit(image, (x, drop))
                surface.blit(image, (x + 1, drop))
            x += image.get_width() + (0 if own else 1)
        return surface


def load_fonts():
    def face(name, size):
        font = Face(FONT_DIR / name, size)
        if "Bold" in name:
            font.fallback = pygame.font.Font(FONT_DIR / name.replace("Bold", "Regular"), size)
        return font

    return {
        "title": face("EBGaramond12-Bold.ttf", 50),
        "heading": face("EBGaramondSC12-Regular.ttf", 30),
        "body": face("EBGaramond12-Regular.ttf", 31),
        "bold": face("EBGaramond12-Bold.ttf", 31),
        "italic": face("EBGaramond12-Italic.ttf", 27),
        "small": face("EBGaramond12-Regular.ttf", 25),
        "tiny": face("EBGaramond12-Regular.ttf", 20),
        "market_title": face("EBGaramond12-Bold.ttf", 64),
        # Chart lettering.
        "sea": face("EBGaramond12-Italic.ttf", 46),
        "land": face("EBGaramond12-Italic.ttf", 36),
        "label_small": face("EBGaramond12-Italic.ttf", 27),
    }


def chart_fonts(fonts):
    return {"sea": fonts["sea"], "land": fonts["land"], "small": fonts["label_small"]}


def text(surface, font, value, position, color=INK, anchor="topleft"):
    image = font.render(value, True, color)
    rect = image.get_rect(**{anchor: position})
    surface.blit(image, rect)
    return rect


def enlarge(art):
    return pygame.transform.scale(art, (art.get_width() * PIXEL, art.get_height() * PIXEL))


# ---------------------------------------------------------------- icons

ICON_ROWS = {
    "hull": ("........M.", "........M.", "....SSS.M.", "...SSSS.M.", "..SSSSS.M.", "HHHHHHHHHH", ".HhhhhhhH.",
             "..HHHHHH.."),
    "health": (".RR..RR.", "RrRRRRRR", "RrRRRRRR", "RRRRRRRR", ".RRRRRR.", "..RRRR..", "...RR..."),
    "fatigue": ("......BB", ".....BbB", "....BBB.", "...BB...", "..BB....", ".BB.....", "BB......"),
    "food": ("...kk...", "..k..k..", "..SSSS..", ".SSsSSS.", "SSSsSSSS", "SSSSSSSS", "SSSSSSSS", ".SSSSSS."),
    "water": ("..JJJJ..", "...JJ...", "..JJJJ..", ".JjJJJJ.", ".JjJJJJ.", ".JJJJJJ.", "..JJJJ..", "...JJ..."),
    "lumber": ("PPPPPPPP", "pppppppp", "........", ".PPPPPPP", ".ppppppp", "........", "PPPPPPP.", "ppppppp."),
    "coins": ("..GGGG..", ".GgGGGG.", "GgGGGGGG", "GGGgGGGG", "GGGgGGGG", "GGGGGGGG", ".GGGGGG.", "..GGGG.."),
    "salt": ("........", "...WW...", "..WwWW..", "..WWWW..", ".WwWWWW.", ".WWWWWW.", "WWWWWWWW", "kkkkkkkk"),
    "cloth": ("..IIII..", ".IiIIII.", "IIiIIIIO", "IIIIIIIO", "IIIIIIIO", "IIIIIIIO", ".IIIIII.", "..IIII.."),
    "spices": ("...kk...", "..k..k..", "..CCCC..", ".CCcCCC.", "CCCcCCCC", "CCCCCCCC", "CCCCCCCC", ".CCCCCC."),
    # The regional goods (data/goods.toml).
    "grain": ("..y.y.y.", "..YyYyY.", "...YYY..", "....k...", "...kkk..", "..k.k.k.", ".k..k..k", "....k..."),
    "dates": ("....k...", "...k.k..", "..k...k.", ".Dd.Dd.D", "DdDDdDDd", ".DdDDdD.", "..DDdD..", "...DD..."),
    "frankincense": ("........", "..aA....", ".aAAa.aA", "..AAaAAa", ".aAaAAA.", "HHHHHHHH", ".HhhhhH.",
                     "..HHHH.."),
    "ivory": ("......O.", ".....OO.", "....OOs.", "...OOs..", "..OOs...", ".sOs....", "sOs.....", "Os......"),
    "wool": (".WsWsW..", "WsWWsWs.", "kkkkkkkk", "sWsWWsWs", "WWsWsWWs", "kkkkkkkk", "WsWWsWsW", ".sWsWWs."),
    "wine": (".MHHHHM.", "MhHhHHhM", "MMMMMMMM", "HhHHhHHH", "HhHHhHHH", "MMMMMMMM", "MhHhHHhM", ".MHHHHM."),
    "herring": (".FFF..F.", "FkffFFF.", ".FFF..F.", "........", "..FFF..F", ".FkffFFF", "..FFF..F", "........"),
    "iron": ("........", "..nnnn..", ".nNNNNn.", "NNNNNNNN", ".nnnnnn.", "nNNNNNNn", "NNNNNNNN", "........"),
    "furs": ("d......d", "DdDDDDdD", ".DDdDDD.", ".DdDDdD.", ".DDDdDD.", "DdD..DdD", "D......D", "........"),
    "wax": ("........", ".eeeeee.", "eEEEEEEe", "EEeEEEEE", "EEEEeEEE", "EEEEEEEE", ".EEEEEE.", "........"),
    "timber": ("...PP...", "..PbbP..", "..PbbP..", ".PPPPPP.", "PbbPPbbP", "PbbPPbbP", ".PP..PP.", "........"),
    "oil": ("..LLLL..", "...ll...", "..LlLL..", ".LlLLLL.", ".LlLLLL.", "..LLLL..", "...LL...", "....L..."),
    "fruit": ("....QQ..", "...QkQ..", "..vVvV..", ".VvVvVv.", "..VvVvV.", "...VvV..", "....V...", "........"),
    "silk": ("..RRRR..", ".RrRRRR.", "RRrRRRRw", "RRRrRRRw", "RRRRrRRw", "RRRRRrRw", ".RRRRRR.", "..RRRR.."),
    "leather": ("B......B", "BbBBBBbB", ".BbbbbB.", ".BbBBbB.", ".BbbbbB.", ".BBBBBB.", "B.B..B.B", "........"),
    # The captain's ledger (ledger_ui.py): its book, and a venture gone wrong.
    "ledger": (".RRRRRR.", "RSSSSSSR", "RSkkkkSR", "RSSSSSSR", "RSkkkkSR", "RSSSSSSR", "RRRRRRRR", ".RRRRRR."),
    "wreck": (".M........", "..M.......", "...M......", "..HHHHHHH.", "...HhhhhH.", "IiIiHHHiIi", "iIiIiIiIiI",
              ".........."),
}
ICON_COLORS = {
    "M": (96, 64, 38), "S": (236, 226, 200), "H": (120, 76, 44), "h": (164, 112, 66), "R": (176, 46, 38),
    "r": (232, 128, 104), "B": (138, 96, 56), "b": (186, 140, 86), "k": (110, 80, 50), "s": (214, 196, 160),
    "J": (170, 98, 58), "j": (222, 150, 104), "P": (176, 124, 72), "p": (122, 82, 46), "G": (214, 170, 70),
    "g": (250, 226, 150), "W": (240, 238, 230), "w": (255, 255, 255), "I": (60, 74, 132), "i": (112, 132, 190),
    "O": (230, 220, 200), "C": (182, 74, 40), "c": (232, 138, 70),
    "Y": (200, 160, 70), "y": (236, 206, 122), "D": (104, 56, 30), "d": (150, 92, 50), "A": (206, 168, 96),
    "a": (240, 214, 156), "F": (128, 150, 164), "f": (196, 212, 220), "N": (66, 68, 78), "n": (124, 128, 140),
    "E": (224, 190, 84), "e": (246, 226, 150), "L": (132, 140, 52), "l": (186, 192, 96), "V": (96, 46, 86),
    "v": (150, 92, 136), "Q": (70, 112, 52),
}


def make_icon(name):
    rows = ICON_ROWS[name]
    art = pygame.Surface((max(len(row) for row in rows) + 2, len(rows) + 2), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, key in enumerate(row):
            if key != ".":
                art.set_at((x + 1, y + 1), ICON_COLORS[key])
    mask = pygame.mask.from_surface(art)
    ring = pygame.Mask(art.get_size())
    for step in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ring.draw(mask, step)
    ring.erase(mask, (0, 0))
    outlined = ring.to_surface(setcolor=(*INK, 255), unsetcolor=(0, 0, 0, 0))
    outlined.blit(art, (0, 0))
    return enlarge(outlined)


# ---------------------------------------------------------------- frames

def parchment(size, seed):
    width, height = size[0] // PIXEL, size[1] // PIXEL
    art = pygame.Surface((width, height))
    art.fill(PARCHMENT)
    random = Random(seed)
    for _ in range(width * height // 7):
        x, y = random.randrange(width), random.randrange(height)
        art.set_at((x, y), PARCHMENT_SHADE if random.random() < 0.7 else (242, 228, 194))
    # Darken toward the edges, as old paper browns where hands hold it.
    for inset, color in ((0, PARCHMENT_EDGE), (1, (198, 168, 120)), (2, PARCHMENT_SHADE), (3, (222, 200, 156))):
        pygame.draw.rect(art, color, (inset, inset, width - inset * 2, height - inset * 2), 1)
    return art


def wood_frame(art, rect, thickness, seed):
    random = Random(seed)
    x, y, w, h = rect
    pygame.draw.rect(art, WOOD, rect)
    for row in range(y, y + h):
        for column in range(x, x + w, 6):
            if random.random() < 0.18:
                art.fill(WOOD_GRAIN, (column + random.randint(0, 5), row, random.randint(2, 5), 1))
    pygame.draw.rect(art, WOOD_DARK, rect, 1)
    pygame.draw.line(art, WOOD_LIGHT, (x + 1, y + 1), (x + w - 2, y + 1))
    pygame.draw.line(art, WOOD_LIGHT, (x + 1, y + 1), (x + 1, y + h - 2))
    inner = pygame.Rect(x + thickness - 1, y + thickness - 1, w - 2 * thickness + 2, h - 2 * thickness + 2)
    pygame.draw.rect(art, BRASS_DARK, inner, 1)
    pygame.draw.rect(art, BRASS, inner.inflate(-2, -2), 1)
    pygame.draw.line(art, BRASS_LIGHT, (inner.x + 1, inner.y + 1), (inner.right - 2, inner.y + 1))
    # Brass corner plates with rivets.
    for cx, cy in ((x, y), (x + w - 9, y), (x, y + h - 9), (x + w - 9, y + h - 9)):
        pygame.draw.rect(art, BRASS_DARK, (cx, cy, 9, 9))
        pygame.draw.rect(art, BRASS, (cx + 1, cy + 1, 7, 7))
        pygame.draw.line(art, BRASS_LIGHT, (cx + 1, cy + 1), (cx + 7, cy + 1))
        for rx, ry in ((2, 2), (6, 2), (2, 6), (6, 6)):
            art.set_at((cx + rx, cy + ry), BRASS_DARK)
    return inner.inflate(-2, -2)


def framed_panel(size, seed, border=5):
    width, height = size[0] // PIXEL, size[1] // PIXEL
    art = pygame.Surface((width, height))
    inner = wood_frame(art, pygame.Rect(0, 0, width, height), border, seed)
    paper = parchment((inner.width * PIXEL, inner.height * PIXEL), seed + 1)
    art.blit(paper, inner.topleft)
    return enlarge(art), pygame.Rect(inner.x * PIXEL, inner.y * PIXEL, inner.width * PIXEL, inner.height * PIXEL)


def rope_divider(width):
    # A twisted rope: alternating light and dark strands on a 3-pixel lay.
    art = pygame.Surface((width // PIXEL, 3), pygame.SRCALPHA)
    for x in range(art.get_width()):
        phase = x % 4
        art.set_at((x, 0), (150, 114, 70) if phase in (0, 1) else (100, 72, 44))
        art.set_at((x, 1), (196, 158, 104) if phase in (1, 2) else (126, 92, 56))
        art.set_at((x, 2), (150, 114, 70) if phase in (2, 3) else (88, 62, 38))
    return enlarge(art)


def night_backdrop():
    art = pygame.Surface((CANVAS_SIZE[0] // PIXEL, CANVAS_SIZE[1] // PIXEL))
    art.fill(NIGHT)
    random = Random(7)
    for y in range(1, art.get_height(), 5):
        for x in range(random.randint(0, 9), art.get_width(), 11):
            art.fill(NIGHT_WAVE, (x + (y // 5 % 2) * 5, y, 3, 1))
    return enlarge(art)


def chart_frame(chart_size):
    """The wood and brass frame round the chart, with a paper margin for the degree scale."""
    width, height = chart_size[0] + FRAME * 2, chart_size[1] + FRAME * 2
    art = pygame.Surface((width // PIXEL, height // PIXEL), pygame.SRCALPHA)
    inner = wood_frame(art, pygame.Rect(0, 0, art.get_width(), art.get_height()), 6, 3)
    pygame.draw.rect(art, PARCHMENT, inner)
    chart_art = pygame.Rect(FRAME // PIXEL, FRAME // PIXEL, chart_size[0] // PIXEL, chart_size[1] // PIXEL)
    pygame.draw.rect(art, INK, chart_art.inflate(2, 2), 1)
    art.fill((0, 0, 0, 0), chart_art)
    return enlarge(art)


class DegreeScale:
    """The neatline's alternating half-degree bars and whole-degree labels, for whatever is in view."""

    def __init__(self, chart_rect, fonts):
        self.rect = chart_rect
        self.font = fonts["tiny"]
        self.labels = {}

    def label(self, value, turned):
        if (value, turned) not in self.labels:
            image = self.font.render(value, True, INK)
            self.labels[value, turned] = pygame.transform.rotate(image, 90) if turned else image
        return self.labels[value, turned]

    def draw(self, canvas, bounds):
        west, south, east, north = bounds
        rect = self.rect
        # The static frame under this is plain paper, so only the ink needs drawing.
        lon_x = lambda lon: rect.x + (lon - west) / (east - west) * rect.width
        lat_y = lambda lat: rect.y + (north - lat) / (north - south) * rect.height
        half = int(west * 2)
        while half / 2 < east:
            x0, x1 = max(rect.x, lon_x(half / 2)), min(rect.right, lon_x((half + 1) / 2))
            if x1 > x0 and half % 2 == 0:
                for y in (rect.y - 9, rect.bottom + 3):
                    canvas.fill(INK, (round(x0), y, round(x1 - x0), 6))
            half += 1
        half = int(south * 2)
        while half / 2 < north:
            y0, y1 = max(rect.y, lat_y((half + 1) / 2)), min(rect.bottom, lat_y(half / 2))
            if y1 > y0 and half % 2 == 0:
                for x in (rect.x - 9, rect.right + 3):
                    canvas.fill(INK, (x, round(y0), 6, round(y1 - y0)))
            half += 1
        for longitude in range(int(west) + 1, int(east) + 1):
            x = lon_x(longitude)
            if rect.x + 30 < x < rect.right - 30:
                image = self.label(f"{longitude}°E", False)
                for y in (rect.y - 21, rect.bottom + 21):
                    canvas.blit(image, image.get_rect(center=(x, y)))
        for latitude in range(int(south) + 1, int(north) + 1):
            y = lat_y(latitude)
            if rect.y + 30 < y < rect.bottom - 30:
                image = self.label(f"{latitude}°N", True)
                for x in (rect.x - 21, rect.right + 21):
                    canvas.blit(image, image.get_rect(center=(x, y)))


# ---------------------------------------------------------------- the helm dial

class Dial:
    SIZE = 66  # art pixels; 198 on screen

    def __init__(self, fonts):
        s = self.SIZE
        c = s // 2
        art = pygame.Surface((s, s), pygame.SRCALPHA)
        pygame.draw.circle(art, INK, (c, c), c - 1)
        pygame.draw.circle(art, BRASS_DARK, (c, c), c - 2)
        pygame.draw.circle(art, BRASS, (c, c), c - 3)
        pygame.draw.circle(art, BRASS_LIGHT, (c - 1, c - 1), c - 4, 1)
        pygame.draw.circle(art, BRASS_DARK, (c, c), c - 6)
        pygame.draw.circle(art, PARCHMENT, (c, c), c - 7)
        # A sixteen-point rose: cardinal points long, alternating ink and red.
        for index in range(16):
            direction = Vector2(0, -1).rotate(index * 22.5)
            across = Vector2(-direction.y, direction.x)
            reach = (c - 11) if index % 4 == 0 else (c - 17) if index % 2 == 0 else (c - 21)
            width = 3.2 if index % 4 == 0 else 2.4 if index % 2 == 0 else 1.6
            tip = Vector2(c, c) + direction * reach
            dark = RUBRIC if index == 0 else INK if index % 4 == 0 else INK_SOFT
            pygame.draw.polygon(art, dark, (Vector2(c, c) + across * width, tip, Vector2(c, c)))
            pygame.draw.polygon(art, PARCHMENT_EDGE if index % 4 else (206, 176, 126),
                                (Vector2(c, c) - across * width, tip, Vector2(c, c)))
        for index in range(32):
            direction = Vector2(0, -1).rotate(index * 11.25)
            inner = c - 9 if index % 2 else c - 10
            pygame.draw.line(art, INK_SOFT, Vector2(c, c) + direction * inner, Vector2(c, c) + direction * (c - 8))
        pygame.draw.circle(art, BRASS, (c, c), 2)
        self.face = art
        self.letters = [(letter, fonts["small"].render(letter, True, RUBRIC if letter == "N" else INK))
                        for letter in "NESW"]

    def draw(self, surface, center, heading, wind, current):
        s, c = self.SIZE, self.SIZE // 2
        art = self.face.copy()
        mid = Vector2(c, c)
        # Wind: a blue arrow on the rim, pointing the way the wind blows.
        if wind.length_squared():
            direction = wind.normalize()
            tail, head = mid - direction * (c - 4), mid + direction * (c - 4)
            pygame.draw.line(art, WIND_BLUE, tail, head)
            across = Vector2(-direction.y, direction.x)
            pygame.draw.polygon(art, WIND_BLUE, (head, head - direction * 5 + across * 3, head - direction * 5 - across * 3))
        if current is not None and current.length_squared():
            direction = current.normalize()
            head = mid + direction * (c - 16)
            across = Vector2(-direction.y, direction.x)
            pygame.draw.line(art, CURRENT_TEAL, mid, head, 2)
            pygame.draw.polygon(art, CURRENT_TEAL, (head + direction * 2, head - direction * 3 + across * 3,
                                                    head - direction * 3 - across * 3))
        # The heading needle: a gilt pointer with a dark tail.
        direction = Vector2(1, 0).rotate(heading)
        across = Vector2(-direction.y, direction.x)
        tip, tail = mid + direction * (c - 13), mid - direction * 12
        pygame.draw.polygon(art, INK, (tip + direction, mid + across * 4.4, tail, mid - across * 4.4))
        pygame.draw.polygon(art, BRASS_LIGHT, (tip, mid + across * 3.2, mid, mid - across * 3.2))
        pygame.draw.polygon(art, BRASS_DARK, (tail, mid + across * 3.2, mid, mid - across * 3.2))
        pygame.draw.circle(art, INK, mid, 2)
        image = enlarge(art)
        rect = image.get_rect(center=center)
        surface.blit(image, rect)
        for (letter, rendered), offset in zip(self.letters, ((0, -1), (1, 0), (0, 1), (-1, 0))):
            spot = Vector2(center) + Vector2(offset) * (rect.width / 2 + 16)
            surface.blit(rendered, rendered.get_rect(center=spot))


# ---------------------------------------------------------------- gauges

def gauge(surface, rect, ratio, fill, empty=(206, 184, 140)):
    art = pygame.Surface((rect.width // PIXEL, rect.height // PIXEL))
    art.fill(INK)
    inner = pygame.Rect(1, 1, art.get_width() - 2, art.get_height() - 2)
    art.fill(empty, inner)
    filled = round(inner.width * max(0.0, min(1.0, ratio)))
    if filled:
        art.fill(fill, (1, 1, filled, inner.height))
        light = tuple(min(255, channel + 40) for channel in fill)
        art.fill(light, (1, 1, filled, 1))
    for x in range(1 + inner.width // 4, inner.right, inner.width // 4):
        art.set_at((x, inner.bottom - 1), INK_SOFT)
    surface.blit(enlarge(art), rect)


# ---------------------------------------------------------------- the ship's log

LOG_SIZE = 400  # entries the log keeps, newest first: the sidebar shows the latest, the ledger them all


def clipped(font, words, width):
    """Words cut short with an ellipsis to fit a width, on one line."""
    if font.size(words)[0] <= width:
        return words
    low, high = 0, len(words)  # the longest start that fits with its ellipsis, found by halving
    while low < high:
        middle = (low + high + 1) // 2
        if font.size(words[:middle].rstrip(" ,.;:") + "…")[0] <= width:
            low = middle
        else:
            high = middle - 1
    return words[:low].rstrip(" ,.;:") + "…"


class ShipLog:
    def __init__(self, size=LOG_SIZE):
        self.entries = []
        self.size = size
        self.last = None

    def watch(self, voyage):
        """Write down a new notice: only what concerns your own ship. News of the world, your ventures,
        rumours and trade secrets (voyage.news) are left out, even when they share a notice with it."""
        if voyage.notice != self.last:
            self.last = voyage.notice
            words = voyage.notice
            for _, _, news in getattr(voyage, "news", ())[:12]:
                words = words.replace(news, "")
            words = " ".join(words.split())
            if words:
                self.entries.insert(0, (voyage.hours, words))
                del self.entries[self.size:]

    def clear(self):
        self.entries.clear()
        self.last = None


# ---------------------------------------------------------------- the desk

def wrap(font, value, width):
    words, lines, line = value.split(), [], ""
    for word in words:
        trial = f"{line} {word}".strip()
        if font.size(trial)[0] <= width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


SIDEBAR_PORTRAIT = (224, 164)  # the frame round your ship's portrait in the sidebar
PORTRAIT_HEADING = 15  # a portrait shows her bow to the right, turned a little toward you
PORTRAIT_WINDS = 16  # the directions the wind may take in the sidebar portrait
PORTRAIT_WATER = ((50, 96, 126), (66, 116, 146), (140, 186, 198))
_portrait_seas = {}


def portrait_sea(size):
    """Open water to frame a ship's portrait: deep blue, with swells in dithered dashes catching the light."""
    if size not in _portrait_seas:
        deep, swell, glint = PORTRAIT_WATER
        sea = pygame.Surface(size)
        sea.fill(deep)
        random = Random(size[0] * 7919 + size[1])
        for _ in range(size[0] * size[1] // 70):
            x, y, length = random.randrange(size[0]), random.randrange(size[1]), random.randrange(4, 14)
            colour = glint if random.random() < 0.18 else swell
            for step in range(0, length, 2 if colour == glint else 1):
                if (x + step + y) % 2 == 0 or colour == swell:
                    sea.set_at(((x + step) % size[0], y), colour)
        _portrait_seas[size] = sea
    return _portrait_seas[size]


def draw_portrait(canvas, art, box, wind, trim, frame, flag=None):
    """A ship's portrait (ships.ShipArt.portrait) centred in a framed box of sea."""
    canvas.blit(portrait_sea(box.size), box)
    image, _ = art.portrait(PORTRAIT_HEADING, wind, trim, frame, flag, room=(box.width - 12, box.height - 10))
    shown = image.get_bounding_rect()
    clip = canvas.get_clip()
    canvas.set_clip(box.inflate(-6, -6).clip(clip))
    canvas.blit(image, (box.centerx - shown.centerx, box.centery - shown.centery + 2))
    canvas.set_clip(clip)
    pygame.draw.rect(canvas, INK, box, 3, border_radius=3)


class Desk:
    """Everything around the chart: frame, sidebar and footer. The port screen sits over it (port_ui.py)."""

    def __init__(self, chart_size=CHART_VIEW):
        self.fonts = load_fonts()
        self.fleet = None  # ship art by vessel key (main.Fleet), for the portrait of your ship
        self.chart_rect = pygame.Rect(CHART_ORIGIN, chart_size)
        self.backdrop = night_backdrop()
        self.frame = chart_frame(chart_size)
        self.scale = DegreeScale(self.chart_rect, self.fonts)
        left = self.chart_rect.right + FRAME + SIDEBAR_GAP
        left -= left % PIXEL
        self.sidebar_rect = pygame.Rect(left, 30, CANVAS_SIZE[0] - 30 - left, chart_size[1] + FRAME * 2)
        self.sidebar_rect.width -= self.sidebar_rect.width % PIXEL
        self.sidebar, self.paper = framed_panel(self.sidebar_rect.size, 11)
        self.paper.move_ip(self.sidebar_rect.topleft)
        self.rope = rope_divider(self.paper.width - 48)
        self.icons = {name: make_icon(name) for name in ICON_ROWS}
        self.dial = Dial(self.fonts)
        self.shade = pygame.Surface(chart_size, pygame.SRCALPHA)
        self.shade.fill((8, 14, 20, 150))
        self.banner, self.banner_paper = framed_panel((1110, 234), 23, border=5)
        self.static = pygame.Surface(CANVAS_SIZE)
        self.static.blit(self.backdrop, (0, 0))
        self.static.blit(self.frame, (self.chart_rect.x - FRAME, self.chart_rect.y - FRAME))
        self.static.blit(self.sidebar, self.sidebar_rect)
        self.hold_rect = pygame.Rect(0, 0, 0, 0)  # the sidebar's Hold section, which opens the hold panel

    # --- drawing
    def draw(self, canvas, voyage, log, port_open, fullscreen, bounds, close=False, hold_open=False,
             ledger_open=False):
        """bounds: the west, south, east and north edges of the chart in view, for the degree scale.
        close: whether the close view is showing."""
        canvas.blit(self.static, (0, 0))
        self.scale.draw(canvas, bounds)
        self.draw_sidebar(canvas, voyage, log)
        self.draw_footer(canvas, voyage, port_open, fullscreen, close, hold_open, ledger_open)

    def section(self, canvas, y, title, aside=None):
        x, right = self.paper.x + 30, self.paper.right - 30
        canvas.blit(self.rope, (self.paper.x + 24, y))
        text(canvas, self.fonts["heading"], title, (x, y + 18), RUBRIC)
        if aside:
            text(canvas, self.fonts["small"], aside, (right, y + 22), INK_SOFT, "topright")
        return y + 50

    def draw_sidebar(self, canvas, voyage, log):
        fonts = self.fonts
        x, right = self.paper.x + 30, self.paper.right - 30
        y = self.paper.y + 22
        text(canvas, fonts["title"], "Against the Current", (x, y))
        day, hour = clock(voyage.hours)
        where = f"Docked at {voyage.docked.name}" if voyage.docked else "At anchor" if voyage.anchored else "At sea"
        text(canvas, fonts["italic"], f"{day}, {hour}  ·  {where}", (x + 2, y + 60), INK_SOFT)

        # Navigation
        y = self.section(canvas, y + 104, "Navigation")
        current = current_at(voyage.position, voyage.sea.currents) if voyage.water_read_time > 0 else None
        self.dial.draw(canvas, (x + 112, y + 120), voyage.heading, voyage.wind, current)
        column = x + 250
        bearing = round(voyage.heading + 90) % 360
        heading = Vector2(1, 0).rotate(voyage.heading)
        breeze = name_for(voyage.wind_mean.length())
        change = voyage.wind_goal.length() - voyage.wind_mean.length()
        if change > 0.2:
            breeze += ", rising"
        elif change < -0.2:
            breeze += ", easing"
        if current is None:
            current_text, current_color = "Unread  (C)", INK_FAINT
        elif current.length() < CALM_CURRENT_SPEED:
            current_text, current_color = "Slack water", CURRENT_TEAL
        else:
            current_text, current_color = f"Sets {compass(current)}, {current.length() * 1.5:.1f} kn", CURRENT_TEAL
        rows = (("Heading", f"{bearing:03}°  {compass(heading)}", INK),
                (f"Wind from {compass(-voyage.wind)}", breeze, WIND_BLUE),
                ("Current", current_text, current_color),
                ("Speed", f"{voyage.speed_knots:.1f} knots", INK))
        for index, (name, value, color) in enumerate(rows):
            row_y = y + index * 60
            text(canvas, fonts["small"], name, (column, row_y), INK_SOFT)
            fits = fonts["body"].size(value)[0] <= right - column
            text(canvas, fonts["body"] if fits else fonts["small"], value, (column, row_y + (22 if fits else 26)), color)
        y += 244

        # Condition
        y = self.section(canvas, y, "Condition")
        leak = voyage.leaking
        bars = (("hull", "Hull", voyage.hull / MAX_HULL, f"{voyage.hull}%", RUBRIC if leak else (136, 90, 52),
                 "leaking" if leak else "", voyage.hull / MAX_HULL < 0.36),
                ("health", "Health", voyage.health / MAX_HEALTH, f"{round(voyage.health)}%", (172, 52, 40), "",
                 voyage.health / MAX_HEALTH < 0.36),
                ("fatigue", "Fatigue", voyage.fatigue / MAX_FATIGUE, f"{round(voyage.fatigue)}%", (70, 80, 132),
                 "weary" if voyage.fatigue >= 55 else "", voyage.fatigue >= 55))
        # The hull across the page; health and fatigue side by side beneath it, where a note ("weary")
        # stands in for the name.
        half = (right - x - 20) // 2
        places = ((x, y, right), (x, y + 50, x + half), (x + half + 20, y + 50, right))
        for (left, row, end), (icon, name, ratio, value, color, note, warn) in zip(places, bars):
            canvas.blit(self.icons[icon], (left, row + 4))
            if row == y:  # the hull, across the page
                named = text(canvas, fonts["body"], name, (left + 48, row), INK)
                if note:
                    text(canvas, fonts["italic"], note, (named.right + 14, row + 3), RUBRIC)
            elif note:
                text(canvas, fonts["italic"], note.capitalize(), (left + 44, row + 3), RUBRIC)
            else:
                text(canvas, fonts["small"], name, (left + 44, row + 5), INK)
            text(canvas, fonts["bold"], value, (end, row), RUBRIC if warn else INK, "topright")
            gauge(canvas, pygame.Rect(left + 48, row + 38, (end - left - 48) // PIXEL * PIXEL, 12), ratio, color)
        y += 104

        # Provisions
        y = self.section(canvas, y, "Provisions", f"up to {voyage.hold.supply_limit} each")
        half = (right - x) // 2
        for index, product in enumerate(SUPPLIES):
            cx = x + index * (half + 12)
            units = voyage.hold.owned(product)
            interval = voyage.ration_hours(product)
            canvas.blit(self.icons[product.icon], (cx, y + 2))
            text(canvas, fonts["body"], product.name, (cx + 40, y - 2), INK)
            text(canvas, fonts["bold"], f"{units}", (cx + half - 12, y - 2), RUBRIC if not units else INK, "topright")
            ratio = 1 - voyage.supply_time[product] / interval if units else 0
            gauge(canvas, pygame.Rect(cx, y + 40, (half - 24) // PIXEL * PIXEL, 9), ratio, GREEN_INK)
            text(canvas, fonts["tiny"], f"one every {interval:.3g} h at sea" if units else "none left",
                 (cx, y + 54), INK_SOFT if units else RUBRIC)
        y += 86
        account = voyage.account
        bank = round(account.deposit - account.debt)
        items = [("lumber", voyage.lumber, "lumber", INK), ("coins", voyage.hold.coins, "purse", INK),
                 ("coins", bank, "bank", RUBRIC if bank < 0 else INK)]
        values = [amount for _, amount, _, _ in items]
        room = right - x - 12 * (len(items) - 1)  # at least this much between each
        labels = [label for _, _, label, _ in items]

        def widths(figures):
            return [ICON_ADVANCE + fonts["bold"].size(figure)[0] + (6 + fonts["tiny"].size(label)[0] if label else 0)
                    for figure, label in zip(figures, labels)]

        figures = [f"{value:,}" for value in values]
        if sum(widths(figures)) > room:  # crowded: the lumber's icon says what it is, then shorten the sums
            labels[0] = ""
            figures = fit_row(fonts["bold"], values, [width - fonts["bold"].size(figure)[0] for figure, width
                                                      in zip(figures, widths(figures))], room)
        gap = (right - x - sum(widths(figures))) / (len(items) - 1)
        cx = x
        for figure, label, width, (icon, _, _, colour) in zip(figures, labels, widths(figures), items):
            canvas.blit(self.icons[icon], (round(cx), y + 2))
            drawn = text(canvas, fonts["bold"], figure, (round(cx) + ICON_ADVANCE, y - 2), colour)
            if label:
                text(canvas, fonts["tiny"], label, (drawn.right + 6, y + 8), INK_SOFT)
            cx += width + gap
        y += 46

        # Hold: how full, and what kinds are aboard. The hold panel (H, or a click here) shows the rest.
        hold = voyage.hold
        top = y
        y = self.section(canvas, y, "Hold", f"{hold.cargo} of {hold.cargo_limit} bales")
        aboard = [product for product in WARES if hold.owned(product)]
        cx = x
        for product in aboard[:5]:
            canvas.blit(self.icons[product.icon], (cx, y))
            cx += 40
        if len(aboard) > 5:
            text(canvas, fonts["small"], f"+{len(aboard) - 5}", (cx, y + 2), INK_SOFT)
        elif not aboard:
            text(canvas, fonts["italic"], "Empty", (x, y - 2), INK_SOFT)
        text(canvas, fonts["small"], "H  open the hold", (right, y + 2), INK_SOFT, "topright")
        y += 46
        self.hold_rect = pygame.Rect(self.paper.x, top, self.paper.width, y - top)

        # The ship and her crew: her portrait as she is now, and beside it her crew and how her sails stand.
        vessel = voyage.vessel
        y = self.section(canvas, y, vessel.name, f"{vessel.rig} rig" if vessel.sails else "paddle and mat sail")
        box = pygame.Rect(x, y - 4, *SIDEBAR_PORTRAIT)
        self.draw_portrait(canvas, voyage, box)
        column = box.right + 16
        if vessel.sails:
            short = voyage.crew < vessel.crew_min
            crew = f"Crew {voyage.crew} of {vessel.crew_min}-{vessel.crew_max}"
            crew_font = fonts["body"] if fonts["body"].size(crew)[0] <= right - column else fonts["small"]
            text(canvas, crew_font, crew, (column, y - 2), RUBRIC if short else INK)
            goal = SAIL_SPREAD[voyage.sail]
            setting = (SAIL_SETTINGS[voyage.sail] if abs(voyage.spread - goal) < 0.01
                       else "Reefing..." if voyage.spread > goal else "Shaking out...")
            if voyage.dismasted:
                setting = "Dismasted"
            text(canvas, fonts["bold"], setting, (column, y + 32), RUBRIC if voyage.dismasted else INK)
            under_way = not (voyage.docked or voyage.anchored)
            drive = voyage.sail_drive() if under_way else 0.0
            pressure = voyage.pressure() if under_way else 0.0
            gauge(canvas, pygame.Rect(column, y + 76, (right - column) // PIXEL * PIXEL, 9), drive, WIND_BLUE)
            note = "short-handed" if short else f"wages {voyage.wages} a day" if voyage.crew else ""
            text(canvas, fonts["tiny"], f"sails drawing {round(drive * 100)}%", (column, y + 90), INK_SOFT)
            if under_way:  # the press on her rig: over 100%, reef
                warn = ", straining!" if voyage.strain >= 30 else ", overpressed" if pressure > 1 else ""
                note, short = f"press {round(pressure * 100)}%{warn}", pressure > 1
            text(canvas, fonts["tiny"], note, (column, y + 114), RUBRIC if short else INK_SOFT)
        else:
            for index, line in enumerate(wrap(fonts["body"], "You alone, at the paddle.", right - column)):
                text(canvas, fonts["body"], line, (column, y - 2 + index * 34), INK_SOFT)
        y = box.bottom + 14

        # Ship's log: the newest entry in full, the ones before a line each. The ledger (L) keeps it all.
        y = self.section(canvas, y, "Ship's log", "L  the whole log")
        width = right - x - 92
        for index, (hours, entry) in enumerate(log.entries):
            day, hour = clock(hours)
            stamp = f"D{day[4:]} {hour}"
            color = INK if index == 0 else INK_SOFT if index < 3 else INK_FAINT
            font = fonts["small"] if index else fonts["body"]
            lines = wrap(font, entry, width) if index == 0 else [clipped(font, entry, width)]
            if y + font.get_linesize() > self.paper.bottom - 24:
                return
            text(canvas, fonts["tiny"], stamp, (x, y + (5 if index else 8)), INK_FAINT)
            for line in lines:
                if y + font.get_linesize() > self.paper.bottom - 24:
                    return
                text(canvas, font, line, (x + 92, y), color)
                y += font.get_linesize() - 4
            y += 4

    def draw_portrait(self, canvas, voyage, box):
        """Your ship as she is now, in a frame of sea: her sails set, reefed or furled as they stand, heeling as
        she heels, under her colours. She is turned bow to the right, with the wind turned along with her."""
        if self.fleet is None:
            return
        trim = trim_of(voyage)
        wind = Vector2(voyage.wind).rotate(PORTRAIT_HEADING - voyage.heading)
        if wind.length() > 0:  # her sails swing round in coarser steps here than on the chart
            step = 360 / PORTRAIT_WINDS
            wind.from_polar((wind.length(), round(wind.as_polar()[1] / step) * step))
        # Her pennant streams still; only sails shaking or straining flutter, so a steady ship is one drawing.
        frame = pygame.time.get_ticks() * 11 // 1000 if trim.luffing or trim.strained else 0
        draw_portrait(canvas, self.fleet[voyage.vessel.key], box, wind, trim, frame, voyage.flag)

    def draw_footer(self, canvas, voyage, port_open, fullscreen, close=False, hold_open=False, ledger_open=False):
        y = self.chart_rect.bottom + FRAME + 22
        if voyage.failed:
            keys = (("Enter", "Set out again"), ("F9", "Last save"), ("Esc", "Quit"))
        elif ledger_open:
            keys = (("Up / Down", "Choose a mark"), ("Tab", "Turn the page"), ("L / Esc", "Close"))
        elif hold_open:
            keys = (("Up / Down", "Choose"), ("S", "Sell one"), ("Shift S", "Sell all"), ("H / Esc", "Close"))
            if not voyage.docked:
                keys = (("H / Esc", "Close"),)
        elif port_open:
            keys = (("Left / Right", "Place"), ("Up / Down", "Choose"), ("1-4", "Lot"), ("B / S", "Buy, sell"),
                    ("Shift", "All"), ("T / Esc", "Leave"), ("E", "Cast off"), ("H", "Hold"))
        else:
            port = voyage.nearby_port()
            dock = "Cast off" if voyage.docked else f"Dock at {port.name}" if port else "Dock at a pier"
            if voyage.vessel.sails:
                helm = (("Up / Down", "Shake out / take in a reef"), ("Left / Right", "Steer"))
            else:
                helm = (("Up", "Paddle"), ("Down", "Brake"), ("Left / Right", "Steer"))
            keys = helm + (("Space", "Raise anchor" if voyage.anchored else "Drop anchor"), ("C", "Read the water"),
                           ("E", dock), ("R", "Repair"))
            keys += (("Z", "Chart" if close else "Close view"), ("M", "Whole chart"), ("H", "Hold"), ("L", "Ledger"))
            if voyage.docked:
                keys += (("T", "Port"),)
            keys += (("V", "Sound"), ("F5", "Save"))
        keys += (("F11", "Windowed" if fullscreen else "Full screen"),)
        x = self.chart_rect.x - FRAME
        small = self.fonts["small"]
        keys = fit_footer(small, keys, CANVAS_SIZE[0] - 20 - x)
        for key, action in keys:
            image = small.render(key, True, INK)
            chip = image.get_rect(topleft=(x, y)).inflate(24, 12)
            chip.topleft = (x, y)
            highlight = key == "C" and voyage.water_read_time > 0
            pygame.draw.rect(canvas, BRASS_LIGHT if highlight else PARCHMENT, chip, border_radius=3)
            pygame.draw.rect(canvas, BRASS_DARK, chip, 3, border_radius=3)
            canvas.blit(image, image.get_rect(center=chip.center))
            label = text(canvas, small, action, (chip.right + 12, chip.centery), LIGHT_TEXT, "midleft")
            x = label.right + 26

    def draw_failed(self, canvas, voyage):
        canvas.blit(self.shade, self.chart_rect)
        rect = self.banner.get_rect(center=self.chart_rect.center)
        canvas.blit(self.banner, rect)
        text(canvas, self.fonts["heading"], "The voyage has ended", (rect.centerx, rect.y + 56), RUBRIC, "center")
        text(canvas, self.fonts["title"], voyage.notice, (rect.centerx, rect.y + 112), INK, "center")
        text(canvas, self.fonts["italic"], "Press Enter to set out again, or F9 to go back to your last save.", (rect.centerx, rect.y + 172), INK_SOFT,
             "center")
