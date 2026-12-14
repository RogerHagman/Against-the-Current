"""Static desk furniture, with the live text drawn by the game."""
from functools import lru_cache
from pathlib import Path

import pygame

ROOT = Path(__file__).parent / "assets" / "desk"
CREAM = (255, 242, 207)
GOLD = (230, 179, 93)
BRONZE = (130, 79, 31)
WINE = (130, 41, 23)


@lru_cache(None)
def image(name):
    return pygame.image.load(ROOT / name)


@lru_cache(None)
def corner(left, top):
    return pygame.transform.flip(image("corner.png"), not left, not top)


def corners(canvas, box):
    for left in (True, False):
        for top in (True, False):
            piece = corner(left, top)
            canvas.blit(piece, (box.x if left else box.right - piece.get_width(),
                                box.y if top else box.bottom - piece.get_height()))


@lru_cache(maxsize=32)
def key_plate(size):
    w, h = size
    plate = pygame.Surface(size)
    for i in range(h):
        plate.fill(tuple(round(a + (b - a) * i / h) for a, b in zip((255, 226, 160), (185, 121, 49))),
                   (0, i, w, 1))
    for inset, colour in enumerate(((32, 15, 8), BRONZE, CREAM, BRONZE)):
        pygame.draw.rect(plate, colour, plate.get_rect().inflate(-2 * inset, -2 * inset), 1)
    return plate


def fitted(canvas, font, words, point, width, colour, anchor="midleft"):
    """Keep long port names and exceptional sums within their own column."""
    label = font.render(words, True, colour)
    if label.get_width() > width:
        label = pygame.transform.smoothscale(label, (width, label.get_height()))
    box = label.get_rect(**{anchor: point})
    canvas.blit(label, box)
    return box
