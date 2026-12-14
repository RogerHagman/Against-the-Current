"""Book portraits at the shops and text-free spreads under the live ledger."""
from functools import lru_cache
from pathlib import Path

import pygame

ROOT = Path(__file__).parent / "assets" / "books"


@lru_cache(maxsize=24)
def cover(key, size=(208, 242)):
    return pygame.transform.smoothscale(pygame.image.load(ROOT / "covers" / f"{key}.png"), size)


@lru_cache(maxsize=3)
def spread(key):
    return pygame.image.load(ROOT / "spreads" / f"{key}.webp").convert()
