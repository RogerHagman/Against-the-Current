"""The navigator's desk: chart frame, instruments, ledger sidebar and market.

Frames, icons and dials are drawn as pixel art at one third of screen
resolution and enlarged 3x, so they share the chart's pixel grid. Text is
set in EB Garamond at full resolution, like ink on parchment.
"""
from math import atan2, degrees
from random import Random

import pygame
from pygame import Vector2

import market_art
from market import CARGO_LIMIT, CLOTH, FOOD, PRODUCTS, SALT, SPICES, SUPPLIES, SUPPLY_LIMIT, WARES, WATER
from sailing import CALM_CURRENT_SPEED, MAX_FATIGUE, MAX_HEALTH, MAX_HULL, SUPPLY_RULES, current_at
from terrain import FONT_DIR, RED_SEA_BOUNDS

PIXEL = 3
CANVAS_SIZE = (2560, 1440)
FRAME = 42  # chart border: wood, brass and the degree scale
CHART_ORIGIN = (30 + FRAME, 30 + FRAME)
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
CARDINALS = ("E", "SE", "S", "SW", "W", "NW", "N", "NE")
# Lot sizes for trading in bulk: units per order, None for as many as possible.
LOTS = ((1, "1"), (5, "5"), (10, "10"), (None, "All"))
STALL_SIZE = (420, 576)
BREEZES = ((0.85, "Light breeze"), (1.1, "Gentle breeze"), (1.35, "Moderate breeze"), (99, "Fresh breeze"))


def compass(vector):
    return CARDINALS[round(degrees(atan2(vector.y, vector.x)) / 45) % len(CARDINALS)]


def clock(hours):
    return f"Day {int(hours // 24) + 1}", f"{int(hours % 24):02}:00"


def load_fonts():
    def face(name, size):
        return pygame.font.Font(FONT_DIR / name, size)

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
}
ICON_COLORS = {
    "M": (96, 64, 38), "S": (236, 226, 200), "H": (120, 76, 44), "h": (164, 112, 66), "R": (176, 46, 38),
    "r": (232, 128, 104), "B": (138, 96, 56), "b": (186, 140, 86), "k": (110, 80, 50), "s": (214, 196, 160),
    "J": (170, 98, 58), "j": (222, 150, 104), "P": (176, 124, 72), "p": (122, 82, 46), "G": (214, 170, 70),
    "g": (250, 226, 150), "W": (240, 238, 230), "w": (255, 255, 255), "I": (60, 74, 132), "i": (112, 132, 190),
    "O": (230, 220, 200), "C": (182, 74, 40), "c": (232, 138, 70),
}
ICON_FOR = {FOOD: "food", WATER: "water", SALT: "salt", CLOTH: "cloth", SPICES: "spices"}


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


def chart_frame(chart_size, fonts):
    width, height = chart_size[0] + FRAME * 2, chart_size[1] + FRAME * 2
    art = pygame.Surface((width // PIXEL, height // PIXEL), pygame.SRCALPHA)
    inner = wood_frame(art, pygame.Rect(0, 0, art.get_width(), art.get_height()), 6, 3)
    pygame.draw.rect(art, PARCHMENT, inner)
    chart_art = pygame.Rect(FRAME // PIXEL, FRAME // PIXEL, chart_size[0] // PIXEL, chart_size[1] // PIXEL)
    # The degree scale: alternating ink and paper every half degree along the neatline.
    west, south, east, north = RED_SEA_BOUNDS
    for side in ("top", "bottom"):
        y = chart_art.y - 3 if side == "top" else chart_art.bottom + 1
        for index in range(int((east - west) * 2) + 1):
            x0 = chart_art.x + round(index / ((east - west) * 2) * chart_art.width)
            x1 = chart_art.x + round((index + 1) / ((east - west) * 2) * chart_art.width)
            art.fill(INK if index % 2 == 0 else PARCHMENT, (x0, y, max(1, min(x1, chart_art.right) - x0), 2))
    for side in ("left", "right"):
        x = chart_art.x - 3 if side == "left" else chart_art.right + 1
        for index in range(int((north - south) * 2) + 1):
            y0 = chart_art.y + round(index / ((north - south) * 2) * chart_art.height)
            y1 = chart_art.y + round((index + 1) / ((north - south) * 2) * chart_art.height)
            art.fill(INK if index % 2 == 0 else PARCHMENT, (x, y0, 2, max(1, min(y1, chart_art.bottom) - y0)))
    pygame.draw.rect(art, INK, chart_art.inflate(2, 2), 1)
    art.fill((0, 0, 0, 0), chart_art)
    frame = enlarge(art)
    font = fonts["tiny"]
    origin = Vector2(FRAME, FRAME)
    for longitude in range(int(west) + 1, int(east) + 1):
        x = origin.x + (longitude - west) / (east - west) * chart_size[0]
        text(frame, font, f"{longitude}°E", (x, FRAME - 21), INK, "center")
        text(frame, font, f"{longitude}°E", (x, FRAME + chart_size[1] + 21), INK, "center")
    for latitude in range(int(south) + 1, int(north) + 1):
        y = origin.y + (north - latitude) / (north - south) * chart_size[1]
        label = font.render(f"{latitude}°N", True, INK)
        for x in (FRAME - 21, FRAME + chart_size[0] + 21):
            turned = pygame.transform.rotate(label, 90)
            frame.blit(turned, turned.get_rect(center=(x, y)))
    return frame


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

class ShipLog:
    def __init__(self, size=6):
        self.entries = []
        self.size = size
        self.last = None

    def watch(self, voyage):
        if voyage.notice != self.last:
            self.last = voyage.notice
            self.entries.insert(0, (voyage.hours, voyage.notice))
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


class Desk:
    """Everything around the chart: frame, sidebar, footer and market."""

    def __init__(self, chart_size):
        self.fonts = load_fonts()
        self.chart_rect = pygame.Rect(CHART_ORIGIN, chart_size)
        self.backdrop = night_backdrop()
        self.frame = chart_frame(chart_size, self.fonts)
        left = self.chart_rect.right + FRAME + SIDEBAR_GAP
        left -= left % PIXEL
        self.sidebar_rect = pygame.Rect(left, 30, CANVAS_SIZE[0] - 30 - left, chart_size[1] + FRAME * 2)
        self.sidebar_rect.width -= self.sidebar_rect.width % PIXEL
        self.sidebar, self.paper = framed_panel(self.sidebar_rect.size, 11)
        self.paper.move_ip(self.sidebar_rect.topleft)
        self.rope = rope_divider(self.paper.width - 48)
        self.icons = {name: make_icon(name) for name in ICON_ROWS}
        self.dial = Dial(self.fonts)
        self.market_panel, self.market_paper = framed_panel(self.market_rect().size, 19, border=6)
        self.stalls = {}
        self.shade = pygame.Surface(chart_size, pygame.SRCALPHA)
        self.shade.fill((8, 14, 20, 150))
        self.banner, self.banner_paper = framed_panel((1110, 234), 23, border=5)
        self.static = pygame.Surface(CANVAS_SIZE)
        self.static.blit(self.backdrop, (0, 0))
        self.static.blit(self.frame, (self.chart_rect.x - FRAME, self.chart_rect.y - FRAME))
        self.static.blit(self.sidebar, self.sidebar_rect)

    # --- layout of the market, shared with mouse handling in main.py
    def market_rect(self):
        rect = pygame.Rect(0, 0, 1800, 420 + 96 * len(PRODUCTS))
        rect.center = self.chart_rect.center
        rect.x -= rect.x % PIXEL
        rect.y -= rect.y % PIXEL
        return rect

    def market_layout(self):
        """Panel, Leave button, one rect per good, and the lot-size chips."""
        panel = self.market_rect()
        left = panel.x + 48 + STALL_SIZE[0] + 42
        close = pygame.Rect(panel.right - 230, panel.top + 52, 160, 57)
        rows = [pygame.Rect(left, panel.y + 222 + row * 96, panel.right - 60 - left, 81) for row in range(len(PRODUCTS))]
        lots = [pygame.Rect(panel.right - 70 - (len(LOTS) - index) * 96, panel.y + 128, 84, 46)
                for index in range(len(LOTS))]
        return panel, close, rows, lots

    @staticmethod
    def market_buttons(row):
        return pygame.Rect(row.x + 640, row.y + 12, 150, 57), pygame.Rect(row.x + 836, row.y + 12, 150, 57)

    # --- drawing
    def draw(self, canvas, voyage, log, market_open, selected, cursor, fullscreen):
        canvas.blit(self.static, (0, 0))
        self.draw_sidebar(canvas, voyage, log)
        self.draw_footer(canvas, voyage, market_open, fullscreen)

    def draw_overlay(self, canvas, voyage, market_open, selected, cursor, lot=0):
        # Drawn after the chart, over it.
        if market_open and voyage.docked:
            self.draw_market(canvas, voyage, selected, cursor, lot)
        elif voyage.failed:
            self.draw_failed(canvas, voyage)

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
        current = current_at(voyage.position) if voyage.water_read_time > 0 else None
        self.dial.draw(canvas, (x + 112, y + 120), voyage.heading, voyage.wind, current)
        column = x + 262
        bearing = round(voyage.heading + 90) % 360
        heading = Vector2(1, 0).rotate(voyage.heading)
        strength = voyage.wind.length()
        breeze = next(name for limit, name in BREEZES if strength < limit)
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
            text(canvas, fonts["body"], value, (column, row_y + 22), color)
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
        for index, (icon, name, ratio, value, color, note, warn) in enumerate(bars):
            row = y + index * 50
            canvas.blit(self.icons[icon], (x, row + 4))
            text(canvas, fonts["body"], name, (x + 48, row), INK)
            if note:
                text(canvas, fonts["italic"], note, (x + 160, row + 3), RUBRIC)
            text(canvas, fonts["bold"], value, (right, row), RUBRIC if warn else INK, "topright")
            gauge(canvas, pygame.Rect(x + 48, row + 38, (right - x - 48) // PIXEL * PIXEL, 12), ratio, color)
        y += 154

        # Provisions
        y = self.section(canvas, y, "Provisions", "used at sea")
        half = (right - x) // 2
        for index, product in enumerate(SUPPLIES):
            cx = x + index * (half + 12)
            units = voyage.hold.owned(product)
            interval, _ = SUPPLY_RULES[product]
            canvas.blit(self.icons[ICON_FOR[product]], (cx, y + 2))
            text(canvas, fonts["body"], product.name, (cx + 40, y - 2), INK)
            text(canvas, fonts["bold"], f"{units}", (cx + half - 12, y - 2), RUBRIC if not units else INK, "topright")
            ratio = 1 - voyage.supply_time[product] / interval if units else 0
            gauge(canvas, pygame.Rect(cx, y + 40, (half - 24) // PIXEL * PIXEL, 9), ratio, GREEN_INK)
            text(canvas, fonts["tiny"], f"one every {interval} h" if units else "none left",
                 (cx, y + 54), INK_SOFT if units else RUBRIC)
        y += 86
        for index, (icon, name, value) in enumerate((("lumber", "Lumber", str(voyage.lumber)),
                                                     ("coins", "Coins", f"{voyage.hold.coins:,}"))):
            cx = x + index * (half + 12)
            canvas.blit(self.icons[icon], (cx, y + 2))
            text(canvas, fonts["body"], name, (cx + 40, y - 2), INK)
            text(canvas, fonts["bold"], value, (cx + half - 12, y - 2), INK, "topright")
        y += 46

        # Hold
        y = self.section(canvas, y, "Hold", f"{voyage.hold.cargo} of {CARGO_LIMIT} bales")
        third = (right - x) // 3
        for index, product in enumerate(WARES):
            cx = x + index * third
            canvas.blit(self.icons[ICON_FOR[product]], (cx, y + 2))
            name = text(canvas, fonts["small"], product.name, (cx + 38, y + 2), INK)
            text(canvas, fonts["bold"], str(voyage.hold.owned(product)), (name.right + 10, y - 2), INK)
        y += 46

        # Port calls
        y = self.section(canvas, y, "Port calls", f"{len(voyage.visited)} of {len(voyage.chart.ports)}")
        for index, port in enumerate(voyage.chart.ports):
            cx = x + index * third
            visited = port in voyage.visited
            mark = pygame.Rect(cx, y + 6, 21, 21)
            pygame.draw.rect(canvas, INK, mark, 3)
            if visited:
                pygame.draw.lines(canvas, GREEN_INK, False, ((cx + 3, y + 15), (cx + 9, y + 22), (cx + 24, y + 1)), 5)
            text(canvas, fonts["body"], port.name, (cx + 30, y - 1),
                 RUBRIC if voyage.docked == port else INK if visited else INK_SOFT)
        y += 48

        # Ship's log
        y = self.section(canvas, y, "Ship's log")
        width = right - x
        for index, (hours, entry) in enumerate(log.entries):
            day, hour = clock(hours)
            stamp = f"D{day[4:]} {hour}"
            color = INK if index == 0 else INK_SOFT if index < 3 else INK_FAINT
            font = fonts["small"] if index else fonts["body"]
            text(canvas, fonts["tiny"], stamp, (x, y + (5 if index else 8)), INK_FAINT)
            for line in wrap(font, entry, width - 92):
                if y > self.paper.bottom - 40:
                    return
                text(canvas, font, line, (x + 92, y), color)
                y += font.get_linesize() - 4
            y += 6

    def draw_footer(self, canvas, voyage, market_open, fullscreen):
        y = self.chart_rect.bottom + FRAME + 22
        if voyage.failed:
            keys = (("Enter", "Set out again"), ("Esc", "Quit"))
        elif market_open:
            keys = (("Up / Down", "Choose a good"), ("1-4", "Lot size"), ("B", "Buy"), ("S", "Sell"),
                    ("Shift", "All"), ("T / Esc", "Leave market"), ("E", "Cast off"))
        else:
            port = voyage.nearby_port()
            dock = "Cast off" if voyage.docked else f"Dock at {port.name}" if port else "Dock at a pier"
            keys = (("Up", "Paddle"), ("Down", "Brake"), ("Left / Right", "Steer"),
                    ("Space", "Raise anchor" if voyage.anchored else "Drop anchor"), ("C", "Read the water"),
                    ("E", dock), ("R", "Repair"))
            if voyage.docked:
                keys += (("T", "Market"),)
        keys += (("F11", "Windowed" if fullscreen else "Full screen"),)
        x = self.chart_rect.x - FRAME
        font, small = self.fonts["bold"], self.fonts["small"]
        for key, action in keys:
            image = small.render(key, True, INK)
            chip = image.get_rect(topleft=(x, y)).inflate(24, 12)
            chip.topleft = (x, y)
            highlight = key == "C" and voyage.water_read_time > 0
            pygame.draw.rect(canvas, BRASS_LIGHT if highlight else PARCHMENT, chip, border_radius=3)
            pygame.draw.rect(canvas, BRASS_DARK, chip, 3, border_radius=3)
            canvas.blit(image, image.get_rect(center=chip.center))
            label = text(canvas, small, action, (chip.right + 12, chip.centery), LIGHT_TEXT, "midleft")
            x = label.right + 34

    def stall(self, port):
        if port not in self.stalls:
            self.stalls[port] = market_art.stall(STALL_SIZE, port)
        return self.stalls[port]

    def draw_market(self, canvas, voyage, selected, cursor, lot=0):
        fonts = self.fonts
        canvas.blit(self.shade, self.chart_rect)
        panel, close, rows, lots = self.market_layout()
        canvas.blit(self.market_panel, panel)
        port = voyage.docked.name
        listings = voyage.markets[port]

        # The merchant's stall, and what he has to say about the market today.
        scene = pygame.Rect((panel.x + 48, panel.y + 48), STALL_SIZE)
        canvas.blit(self.stall(port), scene)
        speech = pygame.Rect(scene.x, scene.bottom + 12, scene.width, panel.bottom - 48 - scene.bottom - 12)
        pygame.draw.rect(canvas, PARCHMENT_SHADE, speech, border_radius=3)
        pygame.draw.rect(canvas, INK, speech, 3, border_radius=3)
        y = speech.y + 14
        for index, line in enumerate(market_art.greeting(port, listings)):
            font = fonts["small"] if index == 0 else fonts["italic"]
            for part in wrap(font, line, speech.width - 32):
                if y + font.get_linesize() > speech.bottom - 8:
                    break
                text(canvas, font, part, (speech.x + 16, y), INK if index == 0 else INK_SOFT)
                y += font.get_linesize() - 3
            y += 6

        left = rows[0].x
        text(canvas, fonts["heading"], "The market of", (left + 4, panel.y + 52), RUBRIC)
        text(canvas, fonts["market_title"], port, (left, panel.y + 80))
        hover = close.collidepoint(cursor)
        pygame.draw.rect(canvas, PARCHMENT_SHADE if hover else PARCHMENT, close, border_radius=3)
        pygame.draw.rect(canvas, INK, close, 3, border_radius=3)
        text(canvas, fonts["body"], "Leave", close.center, INK, "center")
        # Lot size: how many units each Buy or Sell moves.
        text(canvas, fonts["small"], "Lot", (lots[0].x - 16, lots[0].centery), INK_SOFT, "midright")
        for index, (chip, (_, label)) in enumerate(zip(lots, LOTS)):
            chosen = index == lot
            fill = RUBRIC if chosen else BRASS_LIGHT if chip.collidepoint(cursor) else PARCHMENT
            pygame.draw.rect(canvas, fill, chip, border_radius=3)
            pygame.draw.rect(canvas, INK, chip, 3, border_radius=3)
            text(canvas, fonts["bold"], label, chip.center, PARCHMENT if chosen else INK, "center")

        columns = ((70, "Good"), (262, "Demand"), (452, "In stock"), (665, "Buy"), (861, "Sell"), (1050, "Aboard"))
        for offset, title in columns:
            text(canvas, fonts["small"], title, (left + offset, panel.y + 184), INK_SOFT)
        focus = selected
        for index, (product, row) in enumerate(zip(PRODUCTS, rows)):
            listing = listings[product]
            if row.collidepoint(cursor):
                focus = index
            if index == selected:
                pygame.draw.rect(canvas, PARCHMENT_SHADE, row, border_radius=3)
                pygame.draw.rect(canvas, RUBRIC, (row.x - 18, row.y + 18, 9, row.height - 36))
            pygame.draw.line(canvas, PARCHMENT_EDGE, (row.x, row.bottom + 7), (row.right, row.bottom + 7), 2)
            canvas.blit(self.icons[ICON_FOR[product]], (row.x + 18, row.y + 24))
            text(canvas, fonts["bold"], product.name, (row.x + 70, row.y + 20))
            demand = ("Wanted" if listing.stock < listing.demand * 0.8
                      else "Glutted" if listing.stock > listing.demand * 1.2 else "Steady")
            text(canvas, fonts["italic"], demand, (row.x + 262, row.y + 24),
                 RUBRIC if demand == "Wanted" else GREEN_INK if demand == "Glutted" else INK_SOFT)
            text(canvas, fonts["body"], str(listing.stock), (row.x + 452, row.y + 20), INK_SOFT)
            buy, sell = listing.prices(product)
            buy_button, sell_button = self.market_buttons(row)
            self.price_button(canvas, buy_button, str(buy), not voyage.hold.buy_blocker(product, listing), cursor)
            if product in WARES:
                self.price_button(canvas, sell_button, str(sell), not voyage.hold.sell_blocker(product), cursor)
                aboard = str(voyage.hold.owned(product))
            else:
                text(canvas, fonts["italic"], "for the voyage", (sell_button.x + 8, row.y + 24), INK_FAINT)
                aboard = f"{voyage.hold.owned(product)} / {SUPPLY_LIMIT}"
            text(canvas, fonts["bold"], aboard, (row.x + 1050, row.y + 20))

        # What the chosen lot would cost or bring for the good under the cursor (or the selected one).
        product = PRODUCTS[focus]
        quantity, label = LOTS[lot]
        listing = listings[product]
        units, cost = voyage.hold.quote(product, listing, quantity, buying=True)
        name = product.name.lower()
        size = "all you can" if quantity is None else str(quantity)
        parts = [f"Buy {size} {name}: {units} for {cost:,} coins" if units else f"Buy {size} {name}: none to be had"]
        if product in WARES:
            units, gain = voyage.hold.quote(product, listing, quantity, buying=False)
            parts.append(f"sell: {units} for {gain:,} coins" if units else "sell: nothing aboard")
        y = rows[-1].bottom + 30
        text(canvas, fonts["bold"], "  ·  ".join(parts), (left + 4, y), INK)
        text(canvas, fonts["italic"], f"Prices are per unit and move with each one traded. Your purse holds "
             f"{voyage.hold.coins:,} coins.", (left + 4, panel.bottom - 76), INK_SOFT)

    def price_button(self, canvas, rect, value, enabled, cursor):
        hover = enabled and rect.collidepoint(cursor)
        pygame.draw.rect(canvas, BRASS_LIGHT if hover else PARCHMENT if enabled else PARCHMENT_SHADE, rect,
                         border_radius=3)
        pygame.draw.rect(canvas, INK if enabled else PARCHMENT_EDGE, rect, 3, border_radius=3)
        canvas.blit(self.icons["coins"], (rect.x + 12, rect.y + 15))
        text(canvas, self.fonts["bold"], value, (rect.right - 18, rect.centery), INK if enabled else INK_FAINT,
             "midright")

    def draw_failed(self, canvas, voyage):
        canvas.blit(self.shade, self.chart_rect)
        rect = self.banner.get_rect(center=self.chart_rect.center)
        canvas.blit(self.banner, rect)
        text(canvas, self.fonts["heading"], "The voyage has ended", (rect.centerx, rect.y + 56), RUBRIC, "center")
        text(canvas, self.fonts["title"], voyage.notice, (rect.centerx, rect.y + 112), INK, "center")
        text(canvas, self.fonts["italic"], "Press Enter to set out again.", (rect.centerx, rect.y + 172), INK_SOFT,
             "center")
