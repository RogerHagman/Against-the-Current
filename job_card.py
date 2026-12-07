"""A job done: when you finish a guildhall job, a card says so over whatever is on screen, so it can't be missed.

The one receiving speaks: the merchant's factor taking the freight at the market, the guild taking its bales,
the envoy stepping ashore, the survivors home. The card names each job finished (several can end in one port),
what it paid and whether you were late, and that your name with the realm grew. A click, Enter, Space or Esc puts it away.
"""
import pygame

from ui import (BRASS_DARK, INK, INK_FAINT, INK_SOFT, PARCHMENT_EDGE, PIXEL, RUBRIC, framed_panel, text, wrap)

WIDTH = 900
BORDER = 60
ROW = 170  # height given to each job
DONE = {"freight": "Freight delivered", "supply": "Guild order complete", "envoy": "Envoy landed",
        "rescue": "Rescue complete"}  # the card's title, by the kind of job


class JobCard:
    def __init__(self, desk):
        self.desk = desk
        self.fonts = desk.fonts
        self.frames = {}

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
        height = 250 + ROW * shown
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
        market = any(job.get("kind") in ("freight", "supply") for job in jobs)
        text(canvas, fonts["heading"], f"At the market of {port}" if market else f"At {port}", (left + 4, panel.y + 48),
             RUBRIC)
        kinds = {job.get("kind") for job in jobs}
        title = DONE.get(next(iter(kinds)), "Job complete") if len(kinds) == 1 else f"{len(jobs)} jobs complete"
        if len(jobs) > 1 and len(kinds) == 1:
            title = f"{title} ({len(jobs)})"
        text(canvas, fonts["market_title"], title, (left, panel.y + 74))
        y = panel.y + 170
        for job in jobs[:4]:
            pygame.draw.line(canvas, PARCHMENT_EDGE, (left, y - 12), (right, y - 12), 2)
            text(canvas, fonts["bold"], job["what"][:1].upper() + job["what"][1:], (left, y))
            paid = text(canvas, fonts["bold"], f"+{job['pay']:,} coins", (right, y), BRASS_DARK, "topright")
            if job["late"]:
                text(canvas, fonts["tiny"], f"{job['late']} day{'s' * (job['late'] != 1)} late, the fee cut",
                     (right, paid.bottom + 2), RUBRIC, "topright")
            else:
                text(canvas, fonts["tiny"], "on time", (right, paid.bottom + 2), INK_FAINT, "topright")
            text(canvas, fonts["small"], f"{job.get('speaker', '')} says:", (left, y + 40), INK_SOFT)
            line_y = y + 70
            for line in wrap(fonts["italic"], f"\u201c{job.get('said', job['done'])}\u201d", right - left)[:3]:
                text(canvas, fonts["italic"], line, (left + 16, line_y), INK)
                line_y += fonts["italic"].get_linesize() - 3
            if job["realm"]:
                text(canvas, fonts["tiny"], f"Your name with {job['realm']} grows.", (left, line_y + 4), INK_FAINT)
            y += ROW
        if len(jobs) > 4:
            text(canvas, fonts["small"], f"and {len(jobs) - 4} more: see the log", (left, y - 20), INK_SOFT)
        total = sum(job["pay"] for job in jobs)
        if len(jobs) > 1:
            text(canvas, fonts["bold"], f"In all +{total:,} coins", (right, panel.bottom - 70), BRASS_DARK,
                 "bottomright")
        text(canvas, fonts["tiny"], "Click, or press Enter, to go on", (panel.centerx, panel.bottom - 40), INK_FAINT,
             "midbottom")
