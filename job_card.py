"""A job done: when you finish a guildhall job, a card says so over whatever is on screen, so it can't be missed.

The one receiving speaks: the merchant's factor taking the freight at the market, the guild taking its bales,
the envoy stepping ashore, the survivors home. The card names each job finished (several can end in one port),
what it paid and whether you were late, and that your name with the realm grew. A click, Enter, Space or Esc puts it away.

Each kind of job has a banner across the top of the card and a portrait of the one receiving beside their words
(assets/jobs/<kind>-banner.png and <kind>-portrait.png).
"""
from pathlib import Path

import pygame

from ui import (BRASS_DARK, INK, INK_FAINT, INK_SOFT, PARCHMENT_EDGE, PIXEL, RUBRIC, framed_panel, text, wrap)

WIDTH = 900
BORDER = 60
ROW = 160  # height given to each job
ART = Path(__file__).parent / "assets" / "jobs"
PORTRAIT = 108  # drawn at its own size
BANNER_H = round((WIDTH - 2 * BORDER) * 130 / 838)
DONE = {"freight": "Freight delivered", "supply": "Guild order complete", "envoy": "Envoy landed",
        "rescue": "Rescue complete"}  # the card's title, by the kind of job


class JobCard:
    def __init__(self, desk):
        self.desk = desk
        self.fonts = desk.fonts
        self.frames = {}
        self.art = {}

    def picture(self, kind, part):
        """A job kind's banner, scaled to the card, or its portrait; None if there is none."""
        if (kind, part) not in self.art:
            path = ART / f"{kind}-{part}.png"
            image = pygame.image.load(path) if path.is_file() else None
            if image is not None and part == "banner":
                image = pygame.transform.smoothscale(image, (WIDTH - 2 * BORDER, BANNER_H))
            self.art[kind, part] = image
        return self.art[kind, part]

    @staticmethod
    def open(voyage):
        return bool(voyage.jobs_done)

    @staticmethod
    def shut(voyage):
        voyage.jobs_done.clear()

    def handle_click(self, voyage):
        self.shut(voyage)

    def handle_key(self, event, voyage):
        """Enter, Space or Esc puts the card away. Returns whether the key was the card's."""
        if event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE, pygame.K_ESCAPE):
            self.shut(voyage)
            return True
        return False

    def size(self, voyage):
        shown = len(voyage.jobs_done[:4])
        height = 270 + BANNER_H + ROW * shown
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
            self.frames[size] = framed_panel(size, 53, border=6)[0]
        shade = pygame.Surface(canvas.get_size(), pygame.SRCALPHA)
        shade.fill((8, 14, 20, 140))
        canvas.blit(shade, (0, 0))
        panel = self.rect(voyage)
        canvas.blit(self.frames[size], panel)
        left, right = panel.x + BORDER, panel.right - BORDER
        jobs = voyage.jobs_done
        port = jobs[0]["port"]
        kinds = {job.get("kind") for job in jobs}
        top = panel.y + 44
        banner = self.picture(jobs[0].get("kind"), "banner")
        if banner is not None:
            canvas.blit(banner, (left, top))
            pygame.draw.rect(canvas, BRASS_DARK, (left - 3, top - 3, banner.get_width() + 6, BANNER_H + 6), 3)
        top += BANNER_H + 18
        market = any(job.get("kind") in ("freight", "supply") for job in jobs)
        text(canvas, fonts["heading"], f"At the market of {port}" if market else f"At {port}", (left + 4, top), RUBRIC)
        title = DONE.get(next(iter(kinds)), "Job complete") if len(kinds) == 1 else f"{len(jobs)} jobs complete"
        if len(jobs) > 1 and len(kinds) == 1:
            title = f"{title} ({len(jobs)})"
        text(canvas, fonts["market_title"], title, (left, top + 26))
        y = top + 122
        for job in jobs[:4]:
            pygame.draw.line(canvas, PARCHMENT_EDGE, (left, y - 12), (right, y - 12), 2)
            portrait = self.picture(job.get("kind"), "portrait")
            column = left
            if portrait is not None:
                canvas.blit(portrait, (left, y))
                pygame.draw.rect(canvas, INK, (left - 2, y - 2, PORTRAIT + 4, PORTRAIT + 4), 2)
                column = left + PORTRAIT + 22
            text(canvas, fonts["bold"], job["what"][:1].upper() + job["what"][1:], (column, y - 4))
            paid = text(canvas, fonts["bold"], f"+{job['pay']:,} coins", (right, y - 4), BRASS_DARK, "topright")
            if job["late"]:
                text(canvas, fonts["tiny"], f"{job['late']} day{'s' * (job['late'] != 1)} late, the fee cut",
                     (right, paid.bottom + 2), RUBRIC, "topright")
            else:
                text(canvas, fonts["tiny"], "on time", (right, paid.bottom + 2), INK_FAINT, "topright")
            text(canvas, fonts["small"], f"{job.get('speaker', '')} says:", (column, y + 34), INK_SOFT)
            line_y = y + 62
            for line in wrap(fonts["italic"], f"\u201c{job.get('said', job['done'])}\u201d", right - column - 8)[:3]:
                text(canvas, fonts["italic"], line, (column + 8, line_y), INK)
                line_y += fonts["italic"].get_linesize() - 4
            if job["realm"]:
                text(canvas, fonts["tiny"], f"Your name with {job['realm']} grows.", (column, line_y + 2), INK_FAINT)
            y += ROW
        if len(jobs) > 4:
            text(canvas, fonts["small"], f"and {len(jobs) - 4} more: see the log", (left, y - 20), INK_SOFT)
        total = sum(job["pay"] for job in jobs)
        if len(jobs) > 1:
            text(canvas, fonts["bold"], f"In all +{total:,} coins", (right, panel.bottom - 70), BRASS_DARK,
                 "bottomright")
        text(canvas, fonts["tiny"], "Click, or press Enter, to go on", (panel.centerx, panel.bottom - 40), INK_FAINT,
             "midbottom")
