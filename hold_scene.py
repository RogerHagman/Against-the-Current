"""The ship's hold as Roger painted it: a cutaway that fills with cargo, opened from the sidebar's row of rooms.

Three paintings by how full she is (empty: two hands at dice; half: the quartermaster at his tally; full: a crate
going up through the hatch). Three props answer a click: the hatch takes you back on deck, the bread chest and
water keg open the rations, and the open ledger on the table opens the goods aboard."""

from pathlib import Path

import pygame

import ui

ART = Path(__file__).resolve().parent / "assets" / "hold"
ART_SIZE = (800, 480)
HOTSPOTS = (  # Roger's hitboxes, in pixels of his 800 x 480 paintings
    ("deck", "Go up on deck", pygame.Rect(588, 84, 112, 52)),
    ("rations", "Food and rations", pygame.Rect(621, 248, 113, 92)),
    ("goods", "The goods ledger", pygame.Rect(111, 208, 118, 121)),
)
_ART = {}


def fullness(hold):
    """Which painting her hold shows: empty, half-full or full."""
    if hold.cargo <= 0:
        return "empty"
    return "half-full" if hold.cargo < hold.cargo_limit * 0.6 else "full"


def painting(name, size=None):
    key = (name, size)
    if key not in _ART:
        if (name, None) not in _ART:
            image = pygame.image.load(str(ART / f"hold-{name}.png"))
            _ART[name, None] = image.convert_alpha() if pygame.display.get_surface() else image
        if size is not None:
            _ART[key] = pygame.transform.smoothscale(_ART[name, None], size)
    return _ART[key]


def present():
    return all((ART / f"hold-{name}.png").exists() for name in ("empty", "half-full", "full"))


def thumbnail(hold, size):
    """The hold as it stands, cropped to the sidebar's room frame."""
    key = ("thumb", fullness(hold), size)
    if key not in _ART:
        image = painting(fullness(hold))
        crop = pygame.Rect(0, 0, 640, 640 * size[1] // size[0])
        crop.center = (400, 240)
        crop = crop.clip(image.get_rect())
        _ART[key] = pygame.transform.smoothscale(image.subsurface(crop), size)
    return _ART[key]


class HoldScene:
    def __init__(self, desk):
        self.desk = desk
        self.open = False

    def area(self):
        """Where the painting sits: as large as fits the chart, centred."""
        rect = self.desk.chart_rect
        scale = min(rect.width / ART_SIZE[0], (rect.height - 60) / ART_SIZE[1])
        area = pygame.Rect(0, 0, round(ART_SIZE[0] * scale), round(ART_SIZE[1] * scale))
        area.center = rect.center
        return area, scale

    def spots(self):
        area, scale = self.area()
        for key, label, box in HOTSPOTS:
            yield key, label, pygame.Rect(area.x + round(box.x * scale), area.y + round(box.y * scale),
                                          round(box.width * scale), round(box.height * scale))

    def click(self, point):
        """The prop under the click (deck, rations, goods), or None."""
        for key, _, box in self.spots():
            if box.collidepoint(point):
                return key
        return None

    def draw(self, canvas, voyage, fonts, cursor):
        rect = self.desk.chart_rect
        shade = pygame.Surface(rect.size, pygame.SRCALPHA)
        shade.fill((14, 9, 6, 236))
        canvas.blit(shade, rect)
        area, _ = self.area()
        canvas.blit(painting(fullness(voyage.hold), area.size), area)
        for key, label, box in self.spots():
            if cursor is not None and box.collidepoint(cursor):
                glow = pygame.Surface(box.size, pygame.SRCALPHA)
                pygame.draw.rect(glow, (255, 226, 160, 40), glow.get_rect(), border_radius=8)
                pygame.draw.rect(glow, (255, 226, 160, 150), glow.get_rect(), 2, border_radius=8)
                canvas.blit(glow, box)
                words = fonts["small"].render(label, True, ui.PARCHMENT)
                tag = words.get_rect(midbottom=(box.centerx, box.y - 8))
                pygame.draw.rect(canvas, (20, 12, 8), tag.inflate(20, 8), border_radius=4)
                canvas.blit(words, tag)
        hold = voyage.hold
        hint = fonts["small"].render(f"{hold.cargo} of {hold.cargo_limit} bales  ·  click the ledger for the goods, "
                                     "the bread chest for rations, the hatch to go on deck", True, ui.PARCHMENT)
        box = hint.get_rect(midbottom=(rect.centerx, rect.bottom - 14))
        pygame.draw.rect(canvas, (20, 12, 8), box.inflate(24, 8), border_radius=4)
        canvas.blit(hint, box)
