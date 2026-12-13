"""The opening menu: pick which sea to start in, or continue the saved voyage. The Red Sea is a voyage of
its own; Europe's seas join at their edges, so choosing one of them only chooses where the voyage begins."""
from pathlib import Path

import pygame

import ui
from seas import SEAS, joined
from ship_viewer import ShipViewer
from terrain import TERRAIN

GAP, MARGIN, TOP = 36, 70, 300
CARD_HEIGHT = 840  # all the cards' rows together
PER_ROW = 5  # more seas than this go on in a second row of smaller cards
CONTINUE_SIZE = (1500, 132)
CONTINUE = "continue"


def card_size(count):
    across = min(count, PER_ROW)
    rows = -(-count // PER_ROW)
    width = (ui.CANVAS_SIZE[0] - 2 * MARGIN - GAP * (across - 1)) // across
    return min(1060, width), (CARD_HEIGHT - GAP * (rows - 1)) // rows


def preview(sea, size):
    """A quick tile-by-tile picture of the sea's chart, coloured as the painter will colour it."""
    rows = Path(sea.chart_file).read_text(encoding="utf-8").splitlines()
    small = pygame.Surface((len(rows[0]), len(rows)))
    deep, flat = sea.water["deep"], sea.water["flat"]
    for y, row in enumerate(rows):
        for x, tile in enumerate(row):
            if tile in TERRAIN:
                color = TERRAIN[tile].ramp[2]
            elif tile == "%":
                color = flat[0]
            else:
                color = deep[1]
            small.set_at((x, y), color)
    scale = min(size[0] / small.get_width(), size[1] / small.get_height())
    return pygame.transform.scale(small, (round(small.get_width() * scale), round(small.get_height() * scale)))


class Menu:
    def __init__(self, fonts, saved=None):
        """saved: the saved voyage's summary line (save.summary()), offered first; None for none."""
        self.fonts = fonts
        self.viewer = None
        self.viewer_button = pygame.Rect(2080, 94, 400, 84)
        self.saved = saved
        self.refusal = ""
        self.confirming = None  # a sea picked while a voyage is saved, waiting for a second Enter
        self.backdrop = ui.desk_backdrop()
        self.card = card_size(len(SEAS))
        self.card_art, _ = ui.framed_panel(self.card, 23, border=6)
        self.continue_art, _ = ui.framed_panel(CONTINUE_SIZE, 31, border=5) if saved else (None, None)
        self.compact = len(SEAS) > PER_ROW  # two rows: a smaller chart, and the sea's ports left off
        self.previews = [preview(sea, (self.card[0] - 80, 150 if self.compact else 380)) for sea in SEAS]
        self.options = [CONTINUE, *SEAS] if saved else list(SEAS)
        self.chosen = 0

    def continue_rect(self):
        return pygame.Rect(0, 0, *CONTINUE_SIZE).move((ui.CANVAS_SIZE[0] - CONTINUE_SIZE[0]) // 2,
                                                       TOP + CARD_HEIGHT + 44)

    def refuse(self, reason):
        """The save couldn't be continued: say why, and offer only new voyages."""
        self.saved, self.refusal = None, reason
        self.options = list(SEAS)
        self.chosen = 0

    def cards(self):
        width = ui.CANVAS_SIZE[0]
        rects = []
        for index in range(len(SEAS)):
            row, column = divmod(index, PER_ROW)
            across = min(PER_ROW, len(SEAS) - row * PER_ROW)
            left = (width - self.card[0] * across - GAP * (across - 1)) // 2
            rects.append(pygame.Rect(left + column * (self.card[0] + GAP), TOP + row * (self.card[1] + GAP),
                                     *self.card))
        return rects

    def pick(self, option):
        """With a voyage saved, a new one is set out on only when picked twice; the first pick asks."""
        if option == CONTINUE or not self.saved or self.confirming is option:
            return option
        self.confirming = option
        self.chosen = self.options.index(option)
        return None

    def handle(self, event, position=None):
        """Returns the chosen sea, "continue" for the saved voyage, False to quit, or None to keep waiting."""
        if event.type == pygame.QUIT:
            return False
        if self.viewer:
            if self.viewer.handle(event):
                self.viewer = None
            return None
        if ((event.type == pygame.KEYDOWN and event.key == pygame.K_v)
                or (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and position
                    and self.viewer_button.collidepoint(position))):
            self.confirming = None
            self.viewer = ShipViewer(self.fonts, self.backdrop)
            return None
        targets = [(card, sea) for card, sea in zip(self.cards(), SEAS)]
        if self.saved:
            targets.append((self.continue_rect(), CONTINUE))
        if event.type == pygame.MOUSEMOTION and position:
            for rect, option in targets:
                if rect.collidepoint(position) and self.options.index(option) != self.chosen:
                    self.chosen = self.options.index(option)
                    self.confirming = None
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and position:
            for rect, option in targets:
                if rect.collidepoint(position):
                    return self.pick(option)
        if event.type != pygame.KEYDOWN:
            return None
        if event.key == pygame.K_ESCAPE and self.confirming:
            self.confirming = None
            return None
        if event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_UP, pygame.K_DOWN):
            self.confirming = None
        if event.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.chosen = (self.chosen + (1 if event.key == pygame.K_RIGHT else -1)) % len(self.options)
        elif event.key == pygame.K_DOWN and self.saved:
            self.chosen = 0
        elif event.key == pygame.K_UP and self.saved and self.chosen == 0:
            self.chosen = 1
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            return self.pick(self.options[self.chosen])
        elif event.key == pygame.K_ESCAPE:
            return False
        return None

    def draw(self, canvas, painting=False):
        if self.viewer:
            self.viewer.draw(canvas)
            return
        fonts = self.fonts
        canvas.blit(self.backdrop, (0, 0))
        width = canvas.get_width()
        ui.text(canvas, fonts["market_title"], "Against the Current", (width // 2, 110), ui.PARCHMENT, "midtop")
        ui.text(canvas, fonts["italic"], "Choose your waters. The Red Sea stands alone; Europe's seas join at "
                "their edges, so sail on from one into the next.", (width // 2, 200), ui.BRASS_LIGHT, "midtop")
        pygame.draw.rect(canvas, ui.BRASS_LIGHT, self.viewer_button, 3, border_radius=6)
        ui.text(canvas, fonts["plate"], "Ship viewer   [V]", self.viewer_button.center, ui.BRASS_LIGHT, "center")
        for index, (card, sea, image) in enumerate(zip(self.cards(), SEAS, self.previews)):
            canvas.blit(self.card_art, card)
            if self.options[self.chosen] is sea:
                pygame.draw.rect(canvas, ui.RUBRIC, card.inflate(18, 18), 9, border_radius=6)
            area = image.get_rect(midtop=(card.centerx, card.y + (34 if self.compact else 48)))
            canvas.blit(image, area)
            pygame.draw.rect(canvas, ui.INK, area.inflate(6, 6), 3)
            y = area.bottom + (14 if self.compact else 22)
            text_width = card.width - (70 if self.compact else 100)
            left = card.x + (34 if self.compact else 50)
            # Two rows of cards are smaller: the name in a heading's size, the rest in small print.
            title, era, body = (("heading", "small", "small") if self.compact else ("market_title", "heading", "body"))
            for line in ui.wrap(fonts[title], sea.name, text_width):
                ui.text(canvas, fonts[title], line, (left - 4, y), ui.INK)
                y += fonts[title].get_linesize() - (2 if self.compact else 8)
            y += 4 if self.compact else 10
            for line in ui.wrap(fonts[era], sea.era, text_width):
                ui.text(canvas, fonts[era], line, (left, y), ui.RUBRIC)
                y += fonts[era].get_linesize() - (4 if self.compact else 0)
            y += 6 if self.compact else 12
            lines = ui.wrap(fonts[body], sea.blurb, text_width)
            step = fonts[body].get_linesize() - (4 if self.compact else 2)
            room = max(1, (card.bottom - 24 - y) // step)
            if len(lines) > room:  # cut short where the card ends, and say so
                lines = lines[:room - 1] + [ui.wrap(fonts[body], lines[room - 1] + " ...", text_width)[0].rstrip(" .,;")
                                           + "..."]
            for line in lines:
                ui.text(canvas, fonts[body], line, (left, y), ui.INK)
                y += step
            y += 10
            if self.compact:
                continue
            neighbours = joined(sea)
            notes = ["Ports: " + ", ".join(sea.port_names.values())]
            if neighbours:
                notes.append("Sails on into " + " and ".join(other.called for other in neighbours) + ".")
            for note in notes:
                for line in ui.wrap(fonts["small"], note, text_width):
                    ui.text(canvas, fonts["small"], line, (left, y), ui.INK_SOFT)
                    y += fonts["small"].get_linesize() - 2
                y += 6
        if self.saved:
            rect = self.continue_rect()
            canvas.blit(self.continue_art, rect)
            if self.options[self.chosen] == CONTINUE:
                pygame.draw.rect(canvas, ui.RUBRIC, rect.inflate(18, 18), 9, border_radius=6)
            ui.text(canvas, fonts["market_title"], "Continue your voyage", (rect.x + 60, rect.centery), ui.INK,
                    "midleft")
            ui.text(canvas, fonts["heading"], self.saved, (rect.right - 60, rect.centery), ui.RUBRIC, "midright")
        elif self.refusal:
            ui.text(canvas, fonts["heading"], self.refusal, (width // 2, TOP + CARD_HEIGHT + 90), ui.BRASS_LIGHT,
                    "midtop")
        if painting:
            hint = "Painting the chart..."
        elif self.confirming:
            hint = (f"Set out anew in {self.confirming.called}? Your saved voyage is kept in Earlier voyages.  "
                    "Enter again to set out  ·  Esc to go back")
        elif self.saved:
            hint = "Left / Right to choose  ·  Down to continue  ·  Enter to set out  ·  Esc to quit"
        else:
            hint = "Left / Right to choose  ·  Enter to set out  ·  Esc to quit"
        ui.text(canvas, fonts["heading"], hint, (width // 2, ui.CANVAS_SIZE[1] - 90), ui.PARCHMENT, "midtop")
