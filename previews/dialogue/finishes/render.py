"""Render the paper study with the game's own LedgerPanel. Run from the project root."""
from pathlib import Path
import math
import os
import sys
import json
import subprocess

os.environ["SDL_VIDEODRIVER"] = "dummy"
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root.parents[2]))

import pygame
import numpy as np
from tests.test_economy import docked
from sailing import LORE
import ui
import ledger_ui as ledger


def surface(size, seed, style):
    w, h = size
    rng = np.random.default_rng(seed)
    y, x = np.indices((h, w), dtype=np.float32)

    def noise(dx, dy):
        low = rng.normal(size=(h // dy + 2, w // dx + 2))
        u, v = x / dx, y / dy
        i, j = u.astype(int), v.astype(int)
        a, b = u - i, v - j
        return ((1 - b) * ((1 - a) * low[j, i] + a * low[j, i+1])
                + b * ((1 - a) * low[j+1, i] + a * low[j+1, i+1]))

    edge = np.minimum(np.minimum(x, w-1-x), np.minimum(y, h-1-y))
    grain = rng.normal(size=x.shape)
    if style == 'linen':
        colour = (248, 239, 216)
        tone = 2 * grain + 1.4 * noise(80, 110) + 1.7 * noise(64, 2)
        tone -= 26 * np.exp(-edge / 26) + 3 * (x % 97 < 2)
    elif style == 'vellum':
        colour = (240, 216, 170)
        cloud = noise(110, 120) * 5 + noise(44, 37) * 3 + noise(12, 12) * 2
        tide = np.maximum(0, edge + 1.9 * cloud + 2 * noise(3, 5))
        tone = cloud * .68 + grain * 2.6 + noise(3, 4) * 2
        tone -= (53 + cloud * 2) * np.exp(-tide / 48) + 13 * np.exp(-abs(tide - 29) / 4)
        tone -= 15 * (grain < -2.35) * np.exp(-edge / 120)
    else:
        colour = (23, 47, 55)
        tone = 1.9 * grain + 1.8 * np.cos((x + y) * math.pi / 2) + 1.4 * noise(1, 21)
        tone += 4 * noise(170, 170) - 16 * np.exp(-edge / 65)
    pixels = (np.array(colour) + tone[..., None] * (.85, 1, 1.06)).clip(0,255).astype('uint8')
    art = pygame.image.frombytes(pixels.tobytes(), size, "RGB")
    if style == 'linen':
        for dx in (35, 40):
            pygame.draw.line(art, (196, 132, 108), (dx, 0), (dx, h))
    if style == 'cloth':
        for inset, colour in [(16, (177, 137, 79)), (22, (113, 101, 69))]:
            pygame.draw.rect(art, colour, art.get_rect().inflate(-2*inset,-2*inset), 2)
        for i in [31, w-32]:
            for j in [31, h-32]:
                pygame.draw.polygon(art, (216, 175, 101), [(i-9,j),(i,j-9),(i+9,j),(i,j+9)])
    return art


def export(surface, name):
    subprocess.run(["convert", "-size", "%dx%d" % surface.get_size(), "-depth", "8",
                    "rgb:-", "-quality", "93", str(root / f"{name}.webp")],
                   input=pygame.image.tobytes(surface, "RGB"), check=True)


def render():
    pygame.display.init()
    pygame.font.init()
    pygame.display.set_mode((1,1))
    v = docked("London", 992)
    d = ui.Desk()
    b = ledger.LedgerPanel(d)
    b.open, b.page = True, "News"
    v.hours = 82
    v.news = [(68, 'rumour', "An old seadog's tale, The Alderney Race: " + LORE["tales"][0]["words"]),
              (44, 'rumour', "A merchant from Brugge says ale sells there for 18, 6 more than it costs in London."),
              (19, 'news', 'A sailor at the inn brings word: Fire swept through Visby, and 300 died.')]
    canvas = pygame.Surface(ui.CANVAS_SIZE)
    links = {}
    for style in ('current', 'linen', 'vellum', 'cloth'):
        if style == 'cloth':
            ledger.INK = (250, 239, 211)
            def light_text(canvas, font, value, position, color=ledger.INK, anchor="topleft"):
                return ui.text(canvas, font, value, position, color, anchor)
            ledger.text = light_text
            ledger.INK_SOFT = (223, 208, 178)
            ledger.INK_FAINT = (189, 181, 159)
            ledger.RUBRIC = (246, 198, 122)
            ledger.PARCHMENT_EDGE = (150, 128, 83)
            ledger.PARCHMENT_SHADE = (42, 69, 74)
            ledger.PARCHMENT = (24, 48, 57)
            ledger.GREEN_INK = (139, 221, 164)
            ledger.TAG_COLOURS.update(news=ledger.INK, rumour=(153, 215, 235), ventures=ledger.GREEN_INK, secret=ledger.RUBRIC)
        for index in range(3):
            reader = ledger.NewsReader(d, v.news, index)
            box = reader.box
            if style != 'current':
                reader.frame.blit(surface(box.inflate(-36,-36).size, 62, style), (18,18))
            canvas.fill(ui.NIGHT)
            reader.draw(canvas, (-1,-1))
            export(canvas.subsurface(box), f"{style}-{index}")
            links[index] = [(action, list(r.move(-box.x, -box.y))) for r, _, action in reader.buttons()]
        original = ui.parchment
        if style != 'current':
            def paper(size, seed):
                return pygame.transform.smoothscale(surface(size, seed, style), (size[0]//3,size[1]//3))
            ui.parchment = paper
        canvas.fill(ui.WOOD_DARK)
        b.draw(canvas,v,(-1,-1))
        ui.parchment = original
        box = b.rect().clip(canvas.get_rect())
        export(canvas.subsurface(box), f"{style}-list")
        links['list'] = [(str(i), list(r.move(-box.x,-box.y))) for r,i in b.news_rows]
    (root / "controls.js").write_text("const controls=" + json.dumps(links) + "\n")


if __name__ == '__main__':
    render()
