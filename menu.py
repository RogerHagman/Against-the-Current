"""The opening menu: pick which sea to start in. The seas are not joined yet, so each is its own voyage."""
from pathlib import Path

import pygame

import ui
from seas import SEAS
from terrain import TERRAIN

CARD = (1060, 880)
PREVIEW = (960, 560)


def preview(sea):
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
    scale = min(PREVIEW[0] / small.get_width(), PREVIEW[1] / small.get_height())
    return pygame.transform.scale(small, (round(small.get_width() * scale), round(small.get_height() * scale)))


class Menu:
    def __init__(self, fonts):
        self.fonts = fonts
        self.backdrop = ui.night_backdrop()
        self.card_art, _ = ui.framed_panel(CARD, 23, border=6)
        self.previews = [preview(sea) for sea in SEAS]
        self.chosen = 0

    def cards(self):
        width, height = ui.CANVAS_SIZE
        gap = 80
        left = (width - CARD[0] * len(SEAS) - gap * (len(SEAS) - 1)) // 2
        return [pygame.Rect(left + index * (CARD[0] + gap), 300, *CARD) for index in range(len(SEAS))]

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
        ui.text(canvas, fonts["italic"], "Choose your waters. Each sea is its own voyage, for now.",
                (width // 2, 200), ui.BRASS_LIGHT, "midtop")
        for index, (card, sea, image) in enumerate(zip(self.cards(), SEAS, self.previews)):
            canvas.blit(self.card_art, card)
            if index == self.chosen:
                pygame.draw.rect(canvas, ui.RUBRIC, card.inflate(18, 18), 9, border_radius=6)
            area = image.get_rect(midtop=(card.centerx, card.y + 54))
            canvas.blit(image, area)
            pygame.draw.rect(canvas, ui.INK, area.inflate(6, 6), 3)
            y = area.bottom + 26
            ui.text(canvas, fonts["market_title"], sea.name, (card.x + 56, y), ui.INK)
            y += 78
            ui.text(canvas, fonts["heading"], sea.era, (card.x + 60, y), ui.RUBRIC)
            y += 50
            for line in ui.wrap(fonts["body"], sea.blurb, card.width - 120):
                ui.text(canvas, fonts["body"], line, (card.x + 60, y), ui.INK)
                y += fonts["body"].get_linesize() - 2
            ports = "Ports: " + ", ".join(sea.port_names.values())
            for line in ui.wrap(fonts["small"], ports, card.width - 120):
                ui.text(canvas, fonts["small"], line, (card.x + 60, y + 10), ui.INK_SOFT)
                y += fonts["small"].get_linesize() - 2
        hint = "Painting the chart..." if painting else "Left / Right to choose  ·  Enter to set out  ·  Esc to quit"
        ui.text(canvas, fonts["heading"], hint, (width // 2, ui.CANVAS_SIZE[1] - 90), ui.PARCHMENT, "midtop")
