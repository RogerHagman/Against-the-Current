"""The old seadog's tale: when an old seadog sits at the back room's table (Voyage.at_table), a round brings
his tale, shown on a card with his face over whatever is on screen. His tales are the inn's best talk: true, and
useful to a captain. A click, Enter, Space or Esc puts it away.

His face is cut from his back room painting (assets/scenes/backroom-north-<seadog>.png).
"""
from pathlib import Path

import pygame

from ui import INK, INK_FAINT, INK_SOFT, PARCHMENT_EDGE, PIXEL, RUBRIC, framed_panel, text, wrap

WIDTH = 1000
BORDER = 60
PORTRAIT = 240  # drawn at this size
FACE = (164, 222, 172, 172)  # where his head and shoulders are, in the painting's scene pixels
ROOM = Path(__file__).parent / "assets" / "scenes"


def who(voyage):
    """The painting of the seadog telling the tale on the card."""
    return f"backroom-north-{voyage.seadog[2] if len(voyage.seadog) > 2 else 'seadog'}.png"


def portrait(name):
    """His face, cut from his painting at PORTRAIT pixels square."""
    painting = pygame.image.load(ROOM / name)
    return pygame.transform.smoothscale(painting.subsurface(FACE), (PORTRAIT, PORTRAIT))


class SeadogCard:
    def __init__(self, desk):
        self.desk = desk
        self.fonts = desk.fonts
        self.frames = {}
        self.faces = {}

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
        name = who(voyage)
        if name not in self.faces:
            self.faces[name] = portrait(name)
        shade = pygame.Surface(canvas.get_size(), pygame.SRCALPHA)
        shade.fill((8, 14, 20, 140))
        canvas.blit(shade, (0, 0))
        panel = self.rect(voyage)
        canvas.blit(self.frames[size], panel)
        left, right = panel.x + BORDER, panel.right - BORDER
        top = panel.y + 48
        text(canvas, fonts["heading"], "In the back room, an old seadog's tale", (left + 4, top), RUBRIC)
        text(canvas, fonts["market_title"], voyage.seadog[0], (left, top + 26))
        y = top + 122
        pygame.draw.line(canvas, PARCHMENT_EDGE, (left, y - 12), (right, y - 12), 2)
        canvas.blit(self.faces[name], (left, y + 4))
        pygame.draw.rect(canvas, INK, (left - 2, y + 2, PORTRAIT + 4, PORTRAIT + 4), 2)
        column = left + PORTRAIT + 30
        text(canvas, fonts["small"], "He sets down his cup and leans in:", (column, y), INK_SOFT)
        line_y = y + 36
        for line in self.lines(voyage):
            text(canvas, fonts["italic"], line, (column, line_y), INK)
            line_y += fonts["italic"].get_linesize() - 4
        text(canvas, fonts["tiny"], "Click, or press Enter, to go on", (panel.centerx, panel.bottom - 40), INK_FAINT,
             "midbottom")
