"""A ship at sea, close to: click a merchant ship on the chart or in the close view to read her card.

Every merchant ship is a venture you can buy into, so the card is her prospectus as well as her portrait: her
name, flag and owner, her home port, where she lies or is bound and with what, her shares at the counting
house and yours, and her latest news. Tab steps to the next ship of the sea; Esc, or a click outside, shuts it.
Shares are bought and sold at any counting house of her sea, as before.

Within hail (sailing.HAIL_RANGE), Hail or Enter speaks her: her master tells what she carries and what it
fetches where she's bound, and her crew any word of the towns you haven't heard, filed in the ledger's News
and shown on her card.
"""
from pathlib import Path

import pygame
from pygame import Vector2

from nations import NATIONS, flag_image
from sailing import HAIL_RANGE
from ships import FULL_SAIL
from ui import (BRASS_LIGHT, INK, INK_FAINT, INK_SOFT, PARCHMENT, PARCHMENT_EDGE, PARCHMENT_SHADE, PIXEL, PORTRAIT_HEADING,
                RUBRIC, draw_portrait, framed_panel, text, wrap)

SHIPS = Path(__file__).resolve().parent / "assets" / "ships"  # Roger's painted portraits, by vessel key
PAINTINGS = {}  # loaded once: vessel key -> Surface, or None where she has none
SIZE = (1240, 760)
PORTRAIT = (500, 360)  # the frame round her picture
PICK = 46  # how near her drawn place, in screen pixels, a click picks a ship


def painted(key):
    """A vessel's painted portrait for the card (assets/ships/<key>.png), or None."""
    if key not in PAINTINGS:
        found = SHIPS / f"{key}.png"
        PAINTINGS[key] = pygame.image.load(found).convert() if found.is_file() else None
    return PAINTINGS[key]


def picked(ships, places, point):
    """The ship drawn nearest point, within PICK of where she floats; places gives each ship's screen point."""
    best, nearest = None, PICK
    for ship in ships:
        place = places(ship)
        if place is None:
            continue
        # She is drawn standing up from her waterline, so her middle is a little above the point she floats at.
        distance = Vector2(point).distance_to((place[0], place[1] - 18))
        if distance < nearest:
            best, nearest = ship, distance
    return best


def course(ship):
    """Where she is and where she's going, in a line."""
    if ship.destination is None:
        hours = max(0.0, ship.wait)
        sailing = "sailing within the hour" if hours < 1 else f"sailing in about {round(hours)} hours"
        return f"Lying at {ship.port.name}, {sailing}"
    if ship.cargo:
        product, bales, _ = ship.cargo
        return f"Bound for {ship.destination.name} with {bales} bales of {product.name.lower()}"
    return f"Bound for {ship.destination.name} in ballast"


class ShipCard:
    def __init__(self, desk):
        self.desk = desk
        self.fonts = desk.fonts
        self.ship = None  # the MerchantShip shown, or None when shut
        self.art, _ = framed_panel(SIZE, 37, border=6)
        self.flags = {}
        self.talk = (None, [])  # the ship last hailed, and what her master and crew called across

    @property
    def open(self):
        return self.ship is not None

    def show(self, ship):
        self.ship = ship

    def shut(self):
        self.ship = None

    # --- layout
    def rect(self):
        rect = pygame.Rect((0, 0), SIZE)
        rect.center = self.desk.chart_rect.center
        rect.x -= rect.x % PIXEL
        rect.y -= rect.y % PIXEL
        return rect

    def close_rect(self):
        panel = self.rect()
        return pygame.Rect(panel.right - 220, panel.top + 52, 150, 57)

    def hail_rect(self):
        close = self.close_rect()
        return pygame.Rect(close.x - 170, close.y, 150, close.height)

    @staticmethod
    def in_hail(ship, voyage):
        """Whether she is near enough to speak: in your sea, and you under way within HAIL_RANGE of her."""
        return (not voyage.docked and ship.port.name in voyage.sea.port_names.values()
                and ship.position.distance_to(voyage.position) <= HAIL_RANGE)

    # --- input
    def handle_click(self, position, voyage=None):
        if voyage is not None and self.hail_rect().collidepoint(position) and self.in_hail(self.ship, voyage):
            self.hail(voyage)
        elif self.close_rect().collidepoint(position) or not self.rect().collidepoint(position):
            self.shut()

    def handle_key(self, event, traffic, voyage=None):
        """Tab (or Right / Left) steps to the next (or last) ship of the sea; Enter hails her."""
        if event.key == pygame.K_RETURN and voyage is not None and self.in_hail(self.ship, voyage):
            self.hail(voyage)
        elif event.key in (pygame.K_TAB, pygame.K_RIGHT, pygame.K_LEFT) and self.ship in traffic.ships:
            step = -1 if event.key == pygame.K_LEFT else 1
            ships = traffic.ships
            self.ship = ships[(ships.index(self.ship) + step) % len(ships)]

    def hail(self, voyage):
        """Hail her, and keep what was called across to show on her card: it is filed in the ledger's news,
        which the ship's log leaves out."""
        before = voyage.news[0] if voyage.news else None
        voyage.hail(self.ship)
        told = []
        for entry in voyage.news:
            if entry is before:
                break
            told.append(entry[2])
        if told:
            self.talk = (self.ship, told[::-1])

    def flag(self, key):
        if key not in self.flags:
            self.flags[key] = flag_image(NATIONS[key], 5)
        return self.flags[key]

    # --- drawing
    def draw(self, canvas, voyage, fleet, cursor):
        ship, fonts, desk = self.ship, self.fonts, self.desk
        canvas.blit(desk.shade, desk.chart_rect)
        panel = self.rect()
        canvas.blit(self.art, panel)
        left, right = panel.x + 60, panel.right - 60
        venture = ship.venture

        nation = NATIONS.get(ship.flag)
        text(canvas, fonts["heading"], f"The {ship.vessel.name.lower()}", (left + 4, panel.y + 52), RUBRIC)
        named = text(canvas, fonts["market_title"], ship.name, (left, panel.y + 80))
        if nation:
            flag = self.flag(nation.key)
            canvas.blit(flag, flag.get_rect(midleft=(named.right + 24, named.centery + 4)))
        close = self.close_rect()
        pygame.draw.rect(canvas, PARCHMENT_SHADE if close.collidepoint(cursor) else PARCHMENT, close, border_radius=3)
        pygame.draw.rect(canvas, INK, close, 3, border_radius=3)
        text(canvas, fonts["body"], "Close", close.center, INK, "center")
        if self.in_hail(ship, voyage):
            hail = self.hail_rect()
            pygame.draw.rect(canvas, PARCHMENT_SHADE if hail.collidepoint(cursor) else PARCHMENT, hail,
                             border_radius=3)
            pygame.draw.rect(canvas, INK, hail, 3, border_radius=3)
            text(canvas, fonts["body"], "Hail", hail.center, INK, "center")

        # Her picture, under full sail with the wind on her quarter, flying her colours.
        box = pygame.Rect(left, panel.y + 186, *PORTRAIT)
        wind = Vector2(1, 0).rotate(PORTRAIT_HEADING + 100)
        painting = painted(ship.vessel.key)
        if painting is not None:  # her painted portrait, where there is one
            canvas.blit(pygame.transform.smoothscale(painting, box.size) if painting.get_size() != box.size
                        else painting, box)
            pygame.draw.rect(canvas, INK, box, 3, border_radius=3)
        else:
            draw_portrait(canvas, fleet[ship.vessel.key], box, wind, FULL_SAIL, 0, ship.flag or None)
        text(canvas, fonts["italic"], course(ship), (left, box.bottom + 18), INK_SOFT)

        # Beside it, her particulars and her shares.
        column = box.right + 50
        width = right - column
        y = box.y - 6

        def row(label, value, colour=INK, note=None):
            nonlocal y
            text(canvas, fonts["small"], label, (column, y), INK_SOFT)
            lines = wrap(fonts["body"], value, width)
            for index, line in enumerate(lines):
                text(canvas, fonts["body"], line, (column, y + 26 + index * 32), colour)
            y += 26 + 32 * len(lines)
            if note:
                text(canvas, fonts["tiny"], note, (column, y - 2), INK_FAINT)
                y += 22
            y += 12

        row("Under the flag of", nation.name if nation else "no realm")
        row("Owned by", venture.owner if venture else "her master", note=f"Home port: {ship.home}")
        row("She lifts", f"{ship.capacity} bales")
        if venture:
            ask, bid = venture.prices()
            held = voyage.account.held(venture)
            row("Her shares at the counting house", f"Buy {ask:,}  ·  sell {bid:,}",
                note=f"{venture.shares} shares in all")
            if held:
                row("Your shares", f"{held}, worth {held * bid:,} to sell", RUBRIC)
            else:
                row("Your shares", "None yet", INK_SOFT, note="Buy at any counting house of this sea")

        # Her latest news, across the foot of the card.
        y = box.bottom + 70
        pygame.draw.line(canvas, PARCHMENT_EDGE, (left, y), (right, y), 2)
        hailed, told = self.talk
        if hailed is ship and told:  # what her master and crew called across when you hailed her
            text(canvas, fonts["small"], "Hailed", (left, y + 14), INK_SOFT)
            y += 40
            for line in (part for words in told for part in wrap(fonts["italic"], words, right - left)):
                if y + fonts["italic"].get_linesize() > panel.bottom - 30:
                    break
                text(canvas, fonts["italic"], line, (left, y), INK)
                y += fonts["italic"].get_linesize() - 3
        else:
            text(canvas, fonts["small"], "Latest news", (left, y + 14), INK_SOFT)
            text(canvas, fonts["bold"], venture.last if venture else "None", (left, y + 42), INK)
        hint = ("Enter hails her   ·   " if self.in_hail(ship, voyage) else "") + (
            "Tab or Right: the next ship   ·   Left: the one before   ·   Esc or a click outside closes")
        text(canvas, fonts["small"], hint, (panel.centerx, panel.bottom + 6), BRASS_LIGHT, "midtop")
