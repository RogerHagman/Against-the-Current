"""The opening menu: pick which sea to start in. The Red Sea is a voyage of its own; Europe's seas join at
their edges, so choosing one of them only chooses where the voyage begins."""
from pathlib import Path

import pygame

import ui
from seas import SEAS, joined
from terrain import TERRAIN

GAP, MARGIN, TOP = 36, 70, 320
CARD_HEIGHT = 820


def card_size(count):
    width = (ui.CANVAS_SIZE[0] - 2 * MARGIN - GAP * (count - 1)) // count
    return min(1060, width), CARD_HEIGHT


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
    def __init__(self, fonts):
        self.fonts = fonts
        self.backdrop = ui.night_backdrop()
        self.card = card_size(len(SEAS))
        self.card_art, _ = ui.framed_panel(self.card, 23, border=6)
        self.previews = [preview(sea, (self.card[0] - 80, 380)) for sea in SEAS]
        self.chosen = 0

    def cards(self):
        width = ui.CANVAS_SIZE[0]
        left = (width - self.card[0] * len(SEAS) - GAP * (len(SEAS) - 1)) // 2
        return [pygame.Rect(left + index * (self.card[0] + GAP), TOP, *self.card) for index in range(len(SEAS))]

    def handle(self, event, position=None):
        """Returns the chosen sea, False to quit, or None to keep waiting."""
        if event.type == pygame.QUIT:
            return False
        if event.type == pygame.MOUSEMOTION and position:
            for index, card in enumerate(self.cards()):
                if card.collidepoint(position):
                    self.chosen = index
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and position:
            for index, card in enumerate(self.cards()):
                if card.collidepoint(position):
                    return SEAS[index]
        if event.type != pygame.KEYDOWN:
            return None
        if event.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.chosen = (self.chosen + (1 if event.key == pygame.K_RIGHT else -1)) % len(SEAS)
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            return SEAS[self.chosen]
        elif event.key == pygame.K_ESCAPE:
            return False
        return None

    def draw(self, canvas, painting=False):
        fonts = self.fonts
        canvas.blit(self.backdrop, (0, 0))
        width = canvas.get_width()
        ui.text(canvas, fonts["market_title"], "Against the Current", (width // 2, 110), ui.PARCHMENT, "midtop")
        ui.text(canvas, fonts["italic"], "Choose your waters. The Red Sea stands alone; Europe's seas join at "
                "their edges, so sail on from one into the next.", (width // 2, 200), ui.BRASS_LIGHT, "midtop")
        for index, (card, sea, image) in enumerate(zip(self.cards(), SEAS, self.previews)):
            canvas.blit(self.card_art, card)
            if index == self.chosen:
                pygame.draw.rect(canvas, ui.RUBRIC, card.inflate(18, 18), 9, border_radius=6)
            area = image.get_rect(midtop=(card.centerx, card.y + 48))
            canvas.blit(image, area)
            pygame.draw.rect(canvas, ui.INK, area.inflate(6, 6), 3)
            y = area.bottom + 22
            text_width = card.width - 100
            for line in ui.wrap(fonts["market_title"], sea.name, text_width):
                ui.text(canvas, fonts["market_title"], line, (card.x + 46, y), ui.INK)
                y += fonts["market_title"].get_linesize() - 8
            y += 10
            for line in ui.wrap(fonts["heading"], sea.era, text_width):
                ui.text(canvas, fonts["heading"], line, (card.x + 50, y), ui.RUBRIC)
                y += fonts["heading"].get_linesize()
            y += 12
            for line in ui.wrap(fonts["body"], sea.blurb, text_width):
                ui.text(canvas, fonts["body"], line, (card.x + 50, y), ui.INK)
                y += fonts["body"].get_linesize() - 2
            y += 10
            neighbours = joined(sea)
            notes = ["Ports: " + ", ".join(sea.port_names.values())]
            if neighbours:
                notes.append("Sails on into " + " and ".join(other.called for other in neighbours) + ".")
            for note in notes:
                for line in ui.wrap(fonts["small"], note, text_width):
                    ui.text(canvas, fonts["small"], line, (card.x + 50, y), ui.INK_SOFT)
                    y += fonts["small"].get_linesize() - 2
                y += 6
        hint = "Painting the chart..." if painting else "Left / Right to choose  ·  Enter to set out  ·  Esc to quit"
        ui.text(canvas, fonts["heading"], hint, (width // 2, ui.CANVAS_SIZE[1] - 90), ui.PARCHMENT, "midtop")
