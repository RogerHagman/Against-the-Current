"""The old seadog's tale: now and then (data/lore.toml, `seadog_chance`) a round at the inn brings an old seadog
over from the corner table, and his tale shows on a card with his portrait, over whatever is on screen. His tales
are the inn's best talk: true, and useful to a captain. A click, Enter, Space or Esc puts it away.

His portrait is assets/people/seadog.png; without it, a drawn one (portrait()) stands in.
"""
from pathlib import Path

import pygame

from ui import INK, INK_FAINT, INK_SOFT, PARCHMENT_EDGE, PIXEL, RUBRIC, framed_panel, text, wrap

WIDTH = 1000
BORDER = 60
PORTRAIT = 216  # drawn at this size
PICTURE = Path(__file__).parent / "assets" / "people" / "seadog.png"

# A drawn stand-in, 36 by 36 on the game's grid: a weathered old sailor in a knitted cap, his beard grey, a gold
# ring in his ear and a scar over one eye, his jerkin's collar turned up against the wind.
PALETTE = {".": (58, 46, 40), "c": (122, 52, 42), "C": (92, 38, 32), "s": (206, 154, 116), "S": (172, 120, 88),
           "w": (214, 210, 200), "W": (168, 164, 156), "e": (40, 30, 26), "r": (150, 70, 58), "g": (226, 180, 72),
           "j": (70, 84, 96), "J": (48, 58, 68), "b": (238, 232, 220)}
FACE = (
    "....................................",
    "....................................",
    ".............cccccccccccc...........",
    "...........ccCcccCcccCcccCc.........",
    "..........cccccccccccccccccc........",
    ".........cCcccCcccCcccCcccCcc.......",
    ".........cccccccccccccccccccc.......",
    ".........CCCCCCCCCCCCCCCCCCCC.......",
    ".........WwsssssssssssssssswW.......",
    ".........WsssssssssssssssssssW......",
    "........wWsssSSsssssssSSsssssW......",
    "........wWssrrrrsssssrrrrsssW.......",
    "........WssseeesssssssreeessW.......",
    ".......gWsssssssssssssrsssssW.......",
    ".......gWssssssssSssssssssssW.......",
    "........WssssssssSSsssssssssW.......",
    "........WsssssssSSSSsssssssWw.......",
    ".........SssssssssssssssssSW........",
    ".........wwwwsssrrrrrssswwww........",
    ".........wWwwwwwwwwwwwwwwwWw........",
    "........wwWwwwWwwwwwwwWwwwwww.......",
    "........wwwwwwwwwwwwwwwwwwwWw.......",
    ".........wWwwwwwWwwwwwWwwwww........",
    "..........wwwwwwwwwwwwwwwww.........",
    "...........wwWwwwwwwwwWwww..........",
    "............wwwwwwwwwwww............",
    "........JJJJJwwwwwwwwwwJJJJJ........",
    "......JJjjjjJJwwwwwwwJJjjjjJJJ......",
    ".....JjjjjjjjjJJwwwJJjjjjjjjjjJ.....",
    "....JjjjjjjjjjjjJJJjjjjjjjjjjjjJ....",
    "...JjjjjjjjjjjjjjjjjjjjjjjjjjjjjJ...",
    "...JjjjjbjjjjjjjjjjjjjjjjjjbjjjjJ...",
    "..JjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjJ..",
    "..JjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjJ..",
    "..JjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjJ..",
    "..JjjjjjjjjjjjjjjjjjjjjjjjjjjjjjjJ..",
)


def portrait():
    """The seadog: his painted portrait if there is one, else the drawn stand-in, at PORTRAIT pixels square."""
    if PICTURE.is_file():
        image = pygame.image.load(PICTURE)
        return pygame.transform.smoothscale(image, (PORTRAIT, PORTRAIT))
    art = pygame.Surface((len(FACE[0]), len(FACE)))
    for y, row in enumerate(FACE):
        for x, mark in enumerate(row):
            art.set_at((x, y), PALETTE[mark])
    return pygame.transform.scale(art, (PORTRAIT, PORTRAIT))


class SeadogCard:
    def __init__(self, desk):
        self.desk = desk
        self.fonts = desk.fonts
        self.frames = {}
        self.picture = None

    @staticmethod
    def open(voyage):
        return voyage.seadog is not None

    @staticmethod
    def shut(voyage):
        voyage.seadog = None

    def handle_click(self, voyage):
        self.shut(voyage)

    def handle_key(self, event, voyage):
        """Enter, Space or Esc puts the card away. Returns whether the key was the card's."""
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_ESCAPE):
            self.shut(voyage)
            return True
        return False

    def lines(self, voyage):
        room = WIDTH - 2 * BORDER - PORTRAIT - 30
        return wrap(self.fonts["italic"], f"“{voyage.seadog[1]}”", room)

    def size(self, voyage):
        lines = self.lines(voyage)
        words = 150 + len(lines) * (self.fonts["italic"].get_linesize() - 4)
        height = 120 + max(PORTRAIT + 40, words) + 70
        return WIDTH, height - height % PIXEL

    def rect(self, voyage):
        rect = pygame.Rect((0, 0), self.size(voyage))
        rect.center = self.desk.chart_rect.center if hasattr(self.desk, "chart_rect") else (960, 540)
        rect.x -= rect.x % PIXEL
        rect.y -= rect.y % PIXEL
        return rect

    def draw(self, canvas, voyage):
        fonts = self.fonts
        size = self.size(voyage)
        if size not in self.frames:
            self.frames[size] = framed_panel(size, 61, border=6)[0]
        if self.picture is None:
            self.picture = portrait()
        shade = pygame.Surface(canvas.get_size(), pygame.SRCALPHA)
        shade.fill((8, 14, 20, 140))
        canvas.blit(shade, (0, 0))
        panel = self.rect(voyage)
        canvas.blit(self.frames[size], panel)
        left, right = panel.x + BORDER, panel.right - BORDER
        top = panel.y + 48
        text(canvas, fonts["heading"], "At the inn, an old seadog's tale", (left + 4, top), RUBRIC)
        text(canvas, fonts["market_title"], voyage.seadog[0], (left, top + 26))
        y = top + 122
        pygame.draw.line(canvas, PARCHMENT_EDGE, (left, y - 12), (right, y - 12), 2)
        canvas.blit(self.picture, (left, y + 4))
        pygame.draw.rect(canvas, INK, (left - 2, y + 2, PORTRAIT + 4, PORTRAIT + 4), 2)
        column = left + PORTRAIT + 30
        text(canvas, fonts["small"], "He sets down his cup and leans in:", (column, y), INK_SOFT)
        line_y = y + 36
        for line in self.lines(voyage):
            text(canvas, fonts["italic"], line, (column, line_y), INK)
            line_y += fonts["italic"].get_linesize() - 4
        text(canvas, fonts["tiny"], "Click, or press Enter, to go on", (panel.centerx, panel.bottom - 40), INK_FAINT,
             "midbottom")
