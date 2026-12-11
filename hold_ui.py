"""The ship's hold: what is aboard, what each ware cost you, and what it fetches where you are docked.

Open it with H, or by clicking the Hold in the sidebar. H, Esc, the Close button or a click outside it
shuts it. Docked at a market, you can sell from it: every ware aboard, including ones the market doesn't
list, which it buys as rarities (see rare_stock in data/economy.toml). Up and Down choose a ware; S sells
one, Shift+S all of it; or click the Sell buttons. More kinds than a page holds turn over with the ◀ ▶ arrows
at the foot, or Page Up and Page Down.
"""
from dataclasses import dataclass

import pygame

from market import SUPPLIES, WARES
from ui import (BRASS_LIGHT, GREEN_INK, INK, INK_FAINT, INK_SOFT, PARCHMENT, PARCHMENT_EDGE, PARCHMENT_SHADE, PIXEL,
                RUBRIC, framed_panel, gauge, text)

SIZE = (1320, 1080)
PITCH = 56  # from one ware's row to the next
COLUMNS = (("Ware", 70), ("Aboard", 330), ("Cost each", 450), ("Sells here", 600), ("Gain each", 760))
SELL_BUTTONS = ((900, 120, "Sell 1"), (1032, 140, "Sell all"))  # offset, width, label


@dataclass
class Line:
    """One kind of ware aboard, and what the market where you are docked makes of it."""
    product: object
    units: int
    cost: int  # what each cost you, on average
    sell: int | None = None  # what the market here pays for one; None at sea or where it won't buy
    rare: bool = False  # the market doesn't list it, and buys it only as a rarity
    refused: bool = False  # no one here will buy it at all (wine in a Muslim port)

    @property
    def gain(self):
        return None if self.sell is None else self.sell - self.cost


class HoldPanel:
    def __init__(self, desk):
        self.desk = desk
        self.fonts = desk.fonts
        self.open = False
        self.selected = 0
        self.page = 0  # the page of the hold shown, when it carries more kinds than one page holds
        self.art, _ = framed_panel(self.rect().size, 31, border=6)

    # --- layout, shared by drawing and the mouse
    def rect(self):
        rect = pygame.Rect((0, 0), SIZE)
        rect.center = self.desk.chart_rect.center
        rect.x -= rect.x % PIXEL
        rect.y -= rect.y % PIXEL
        return rect

    def close_rect(self):
        panel = self.rect()
        return pygame.Rect(panel.right - 230, panel.top + 52, 160, 57)

    def row_rects(self, count):
        """The rows of the page shown, a ware's or a freight's each."""
        panel = self.rect()
        top = panel.y + 302
        return [pygame.Rect(panel.x + 60, top + index * PITCH, panel.width - 120, PITCH) for index in range(count)]

    def per_page(self, total):
        """How many rows a page holds: all that fit, less one for the pager when they don't all."""
        panel = self.rect()
        fit = (panel.bottom - 110 - (panel.y + 302)) // PITCH
        return fit if total <= fit else fit - 1

    def entries(self, voyage):
        """The page shown, as (kind, index or job, rect): your wares by their index among lines(), then the
        freight carried for others; and the number of pages."""
        rows = self.lines(voyage)
        everything = [("ware", index) for index in range(len(rows))] + \
                     [("freight", job) for job in voyage.jobs if job.kind == "freight"]
        per = self.per_page(len(everything))
        pages = max(1, -(-len(everything) // per))
        self.page = max(0, min(self.page, pages - 1))
        shown = everything[self.page * per:(self.page + 1) * per]
        return [(kind, what, rect) for (kind, what), rect in zip(shown, self.row_rects(len(shown)))], pages

    def pager_rects(self):
        panel = self.rect()
        y = panel.y + 302 + self.per_page(10 ** 6) * PITCH + 10
        ahead = pygame.Rect(panel.right - 60 - 40, y, 40, 32)
        middle = pygame.Rect(ahead.x - 84, y, 84, 32)
        return pygame.Rect(middle.x - 40, y, 40, 32), middle, ahead

    def follow(self, voyage):
        """Turn to the page that holds the chosen ware."""
        total = len(self.lines(voyage)) + sum(job.kind == "freight" for job in voyage.jobs)
        self.page = self.selected // self.per_page(total)

    @staticmethod
    def sell_rects(row):
        height = min(44, row.height - 8)
        return [pygame.Rect(row.x + offset, row.centery - height // 2, width, height)
                for offset, width, _ in SELL_BUTTONS]

    # --- what is aboard
    @staticmethod
    def selling(voyage):
        """The port whose market you can sell to from the hold, or None at sea."""
        port = voyage.docked.name if voyage.docked and not voyage.failed else None
        return port if port and "market" in voyage.sea.port(port).amenities else None

    @staticmethod
    def lines(voyage):
        """A Line for each kind of ware aboard."""
        port = HoldPanel.selling(voyage)
        rows = []
        for product in WARES:
            units = voyage.hold.owned(product)
            if not units:
                continue
            line = Line(product, units, voyage.hold.average_cost(product))
            if port:
                listing = voyage.buyer(port, product)
                line.rare = voyage.is_rare(port, product)
                line.refused = not listing.worth
                line.sell = None if line.refused else voyage.prices(port, product, listing)[1]
            rows.append(line)
        return rows

    # --- input
    def sell(self, voyage, index, every):
        rows = self.lines(voyage)
        if self.selling(voyage) and 0 <= index < len(rows):
            voyage.trade(rows[index].product, False, None if every else 1)

    def handle_key(self, event, voyage):
        """Returns True when the key was the hold's to handle."""
        count = len(self.lines(voyage))
        if event.key in (pygame.K_UP, pygame.K_DOWN) and count:
            step = 1 if event.key == pygame.K_DOWN else -1
            self.selected = (min(self.selected, count - 1) + step) % count
            self.follow(voyage)
        elif event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            self.page += 1 if event.key == pygame.K_PAGEDOWN else -1
            self.entries(voyage)
        elif event.key == pygame.K_s and count:
            self.sell(voyage, min(self.selected, count - 1), bool(event.mod & pygame.KMOD_SHIFT))
        else:
            return False
        return True

    def handle_click(self, position, voyage):
        if self.close_rect().collidepoint(position) or not self.rect().collidepoint(position):
            self.open = False
            return
        shown, pages = self.entries(voyage)
        if pages > 1:
            back, _, ahead = self.pager_rects()
            if back.collidepoint(position) or ahead.collidepoint(position):
                self.page += 1 if ahead.collidepoint(position) else -1
                self.entries(voyage)
                return
        for kind, index, row in shown:
            if kind == "ware" and row.collidepoint(position):
                self.selected = index
                for which, button in enumerate(self.sell_rects(row)):
                    if button.collidepoint(position):
                        self.sell(voyage, index, every=which == 1)

    # --- drawing
    def draw(self, canvas, voyage, cursor):
        fonts, desk = self.fonts, self.desk
        canvas.blit(desk.shade, desk.chart_rect)
        panel = self.rect()
        canvas.blit(self.art, panel)
        hold = voyage.hold
        left, right = panel.x + 60, panel.right - 60
        port = self.selling(voyage)

        text(canvas, fonts["heading"], "The hold of your", (left + 4, panel.y + 52), RUBRIC)
        text(canvas, fonts["market_title"], voyage.vessel.name, (left, panel.y + 80))
        close = self.close_rect()
        pygame.draw.rect(canvas, PARCHMENT_SHADE if close.collidepoint(cursor) else PARCHMENT, close, border_radius=3)
        pygame.draw.rect(canvas, INK, close, 3, border_radius=3)
        text(canvas, fonts["body"], "Close", close.center, INK, "center")

        y = panel.y + 176
        text(canvas, fonts["bold"], f"{hold.cargo} of {hold.cargo_limit} bales", (left, y), INK)
        bar = pygame.Rect(left + 300, y + 14, (right - left - 300) // PIXEL * PIXEL, 12)
        full = hold.cargo / hold.cargo_limit if hold.cargo_limit else 0
        gauge(canvas, bar, full, RUBRIC if full >= 1 else GREEN_INK)
        y += 70

        for title, offset in COLUMNS:
            text(canvas, fonts["small"], title, (left + offset, y), INK_SOFT)
        if port:
            text(canvas, fonts["small"], f"Sell in {port}", (left + SELL_BUTTONS[0][0], y), INK_SOFT)
        y += 40
        pygame.draw.line(canvas, PARCHMENT_EDGE, (left, y), (right, y), 2)
        rows = self.lines(voyage)
        freight = [job for job in voyage.jobs if job.kind == "freight"]
        if not rows and not freight:
            text(canvas, fonts["italic"], "The hold is empty. Wares bought at a market are stowed here.",
                 (left + 4, y + 20), INK_SOFT)
        shown, pages = self.entries(voyage)
        # Freight carried for others, under your own wares: it takes room, but isn't yours to sell.
        for job, rect in ((job, rect) for kind, job, rect in shown if kind == "freight"):
            middle = rect.centery
            icon = desk.icons[job.product.icon]
            canvas.blit(icon, icon.get_rect(midleft=(left + 12, middle)))
            text(canvas, fonts["bold"], job.product.name, (left + COLUMNS[0][1], middle), INK_SOFT, "midleft")
            text(canvas, fonts["body"], str(job.bales), (left + COLUMNS[1][1], middle), INK_SOFT, "midleft")
            left_days = job.days_left(voyage.day)
            due = f"{job.late(voyage.day)} days late" if job.late(voyage.day) else f"{left_days} day{'s' * (left_days != 1)} left"
            text(canvas, fonts["italic"], f"Freight for {job.destination}, not yours to sell  ·  {due}",
                 (left + COLUMNS[2][1], middle), RUBRIC, "midleft")
            pygame.draw.line(canvas, PARCHMENT_EDGE, (left, rect.bottom), (right, rect.bottom), 2)
        self.selected = min(self.selected, max(0, len(rows) - 1))
        for index, rect in ((index, rect) for kind, index, rect in shown if kind == "ware"):
            line = rows[index]
            product, sell, gain = line.product, line.sell, line.gain
            middle = rect.centery
            if index == self.selected and port:
                pygame.draw.rect(canvas, PARCHMENT_SHADE, rect.inflate(16, -4), border_radius=3)
                pygame.draw.rect(canvas, RUBRIC, (rect.x - 22, rect.y + 10, 9, rect.height - 20))
            icon = desk.icons[product.icon]
            canvas.blit(icon, icon.get_rect(midleft=(left + 12, middle)))
            text(canvas, fonts["bold"], product.name, (left + COLUMNS[0][1], middle), INK, "midleft")
            text(canvas, fonts["body"], str(line.units), (left + COLUMNS[1][1], middle), INK, "midleft")
            text(canvas, fonts["body"], f"{line.cost:,}", (left + COLUMNS[2][1], middle), INK, "midleft")
            if line.refused:
                text(canvas, fonts["italic"], "no one here will buy it", (left + COLUMNS[3][1], middle), RUBRIC,
                     "midleft")
            elif sell is None:
                text(canvas, fonts["italic"], "at sea", (left + COLUMNS[3][1], middle), INK_FAINT, "midleft")
            else:
                price = text(canvas, fonts["body"], f"{sell:,}", (left + COLUMNS[3][1], middle), INK, "midleft")
                if line.rare:
                    text(canvas, fonts["tiny"], "rare here", (price.right + 8, middle), RUBRIC, "midleft")
                colour = GREEN_INK if gain > 0 else RUBRIC if gain < 0 else INK_SOFT
                text(canvas, fonts["bold"], f"{gain:+,}", (left + COLUMNS[4][1], middle), colour, "midleft")
                for button, (_, _, label) in zip(self.sell_rects(rect), SELL_BUTTONS):
                    hover = button.collidepoint(cursor)
                    pygame.draw.rect(canvas, BRASS_LIGHT if hover else PARCHMENT, button, border_radius=3)
                    pygame.draw.rect(canvas, INK, button, 3, border_radius=3)
                    text(canvas, fonts["small"], label, button.center, INK, "center")
            pygame.draw.line(canvas, PARCHMENT_EDGE, (left, rect.bottom), (right, rect.bottom), 2)

        if pages > 1:
            back, middle, ahead = self.pager_rects()
            for rect, enabled, way in ((back, self.page > 0, -1), (ahead, self.page < pages - 1, 1)):
                lit = enabled and rect.collidepoint(cursor)
                pygame.draw.rect(canvas, BRASS_LIGHT if lit else PARCHMENT, rect, border_radius=4)
                pygame.draw.rect(canvas, INK_SOFT if enabled else INK_FAINT, rect, 2, border_radius=4)
                cx, cy = rect.center
                pygame.draw.polygon(canvas, INK if enabled else INK_FAINT,
                                    ((cx + 7 * way, cy), (cx - 5 * way, cy - 8), (cx - 5 * way, cy + 8)))
            text(canvas, fonts["small"], f"{self.page + 1} / {pages}", middle.center, INK, "center")
            total = len(rows) + len(freight)
            per = self.per_page(total)
            first = self.page * per + 1
            text(canvas, fonts["italic"], f"Kinds {first}–{min(total, first + per - 1)} of {total}",
                 (left + 4, middle.y + 2), INK_SOFT)
        if port:
            footer = "Up and Down choose a ware; S sells one, Shift+S all of it. Rare wares fetch a premium, " \
                     "but few here want them."
        else:
            footer = "Dock at a market to sell from the hold."
        text(canvas, fonts["italic"], footer, (left + 4, panel.bottom - 116), INK_SOFT)
        stores = "  ·  ".join(f"{product.name} {hold.owned(product)} of {hold.supply_limit}" for product in SUPPLIES)
        text(canvas, fonts["italic"], f"Provisions: {stores}  ·  Lumber {voyage.lumber}  ·  Purse {hold.coins:,} coins",
             (left + 4, panel.bottom - 76), INK_SOFT)
