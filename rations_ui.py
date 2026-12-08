"""The rations: what the crew is given of their food and water, and of the stores the chandler sells.

Open it with P. P, Esc, the Close button or a click outside it shuts it. Up and Down choose a row; Left and
Right (or the - and + buttons) move its ration a step down or up.

Food and water go from half to half again a full ration. Short of a full ration they last longer, but the
crew's health suffers a little, more the shorter they go: the toll grows with the shortfall's square, so
four-fifths rations cost far less than going without at the end of a voyage. Generous rations rest the crew.
Ale, wine, aqua vitae and vinegar are issued only while the cold or the heat bites, each at its own ration
(none at all, up to half again); remedies are used when the crew's health runs low.
"""
from math import inf

import pygame

from market import SUPPLIES
from sailing import MORALE, RATIONS, STORES
from vessels import GOING_RATE, PAY_RANGE
from ui import (BRASS_LIGHT, GREEN_INK, INK, INK_FAINT, INK_SOFT, PARCHMENT, PARCHMENT_EDGE, PARCHMENT_SHADE,
                PIXEL, RUBRIC, framed_panel, text)

SIZE = (1440, 1020)
PITCH = 76
COLUMNS = (("Ration", 70), ("Aboard", 330), ("Given", 470), ("Lasts at sea", 740), ("", 900))
STEPPERS = ((0, "-"), (190, "+"))  # offsets from the Given column of the - and + buttons
STEPPER = (54, 46)
# What short rations do to the crew's health, in words, by the toll against going without: up to each bound.
SHORT_WORDS = ((0.05, "Barely short: they hardly feel it"), (0.12, "Short rations: health wears a little"),
               (0.25, "Thin rations: health wears"), (0.4, "Meagre rations: health wears fast"),
               (inf, "Starvation rations: health wears very fast"))
WORRYING = 0.25  # from here the words are in red
# What a store or the awning does against the heat or the cold, in words, by the share of its bite it spares
# the crew: up to each bound.
EASING_WORDS = ((0.2, "takes the edge off the {}"), (0.4, "eases the {}"), (0.6, "keeps much of the {} off them"),
                (inf, "keeps the worst of the {} off them"))


def pay_note(pay):
    """What the sailors make of their pay, in words, and its colour."""
    if pay <= MORALE["robbed_at"]:
        return "Paltry: disloyal, deserters rob you", RUBRIC
    if pay < GOING_RATE:
        return "Below the going rate: less loyal", INK_SOFT
    if pay == GOING_RATE:
        return "The going rate", INK_SOFT
    if pay < MORALE["honest_from"]:
        return "Above the going rate: they hold heart", GREEN_INK
    return "Handsome: loyal, deserters never rob", GREEN_INK


def easing(spared, against):
    """What sparing the crew this share of the heat's or the cold's bite does, in words."""
    return next(words for bound, words in EASING_WORDS if spared < bound).format(against)


def lasting(hours):
    """How long something lasts, in days and hours."""
    if hours == inf:
        return "not issued"
    hours = int(hours)
    days, hours = divmod(hours, 24)
    if not days:
        return f"{hours} h"
    return f"{days} d {hours} h" if hours else f"{days} d"


class RationsPanel:
    def __init__(self, desk):
        self.desk = desk
        self.fonts = desk.fonts
        self.open = False
        self.selected = 0
        self.art, _ = framed_panel(self.rect().size, 37, border=6)

    # --- what the menu lists
    @staticmethod
    def keys():
        """The sailors' pay, food and water, then the stores in the chandler's order."""
        return ["pay"] + [product.key for product in SUPPLIES] + list(STORES)

    @staticmethod
    def adjustable(key):
        """Whether a ration can be set: remedies are used when needed, not given out."""
        return key not in STORES or STORES[key]["against"] != "hurt"

    @staticmethod
    def row(voyage, key):
        """(icon, name, aboard, how long it lasts at sea, a note and its colour) for one row. The pay row
        has the sailors aboard, and the week's wages where the others say how long they last."""
        if key == "pay":
            return "coins", "Pay", voyage.crew, f"{voyage.wages:,} a week", pay_note(voyage.pay)
        product = next((product for product in SUPPLIES if product.key == key), None)
        if product is not None:
            units = voyage.hold.owned(product)
            interval = voyage.ration_hours(product)
            hours = max(0.0, units * interval - voyage.supply_time[product]) if units else 0.0
            shortfall = max(0.0, 1 - voyage.ration(key))
            if shortfall:
                toll = RATIONS["short_health"] * shortfall ** 2
                words = next(words for bound, words in SHORT_WORDS if toll < bound)
                note = words, RUBRIC if toll >= WORRYING else INK_SOFT
            elif voyage.ration(key) > 1:
                note = "generous: the crew rests better", GREEN_INK
            else:
                note = "a full ration", INK_SOFT
            return product.icon, product.name, units, lasting(hours) if units else "none left", note
        store = STORES[key]
        units = voyage.stores.get(key, 0)
        if store["against"] == "hurt":
            note = f"used when health falls below {store['below']}", INK_SOFT
            return store["icon"], store["name"], units, f"{units} dressings" if units else "none left", note
        ration = voyage.ration(key)
        heat, cold = voyage.exposure()
        felt = heat if store["against"] == "heat" else cold
        if not ration:
            note = f"not given, even in the {store['against']}", INK_FAINT
        else:
            does = easing(min(0.9, store["eases"] * ration), store["against"])
            issued = felt and units
            note = (f"Given now: {does}" if issued else does[0].upper() + does[1:]), GREEN_INK if issued else INK_SOFT
        hours = units * voyage.store_hours(key) if units else 0
        return store["icon"], store["name"], units, lasting(hours) if units else "none left", note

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

    def row_rects(self):
        panel = self.rect()
        top = panel.y + 236
        return [pygame.Rect(panel.x + 60, top + index * PITCH, panel.width - 120, PITCH)
                for index in range(len(self.keys()))]

    @staticmethod
    def stepper_rects(row):
        x = row.x + COLUMNS[2][1]
        return [pygame.Rect(x + offset, row.centery - STEPPER[1] // 2, *STEPPER) for offset, _ in STEPPERS]

    # --- input
    def step(self, voyage, index, step):
        key = self.keys()[index]
        if key == "pay":
            voyage.set_pay(step)
        elif self.adjustable(key):
            voyage.set_ration(key, step)

    def handle_key(self, event, voyage):
        """Returns True when the key was the menu's to handle."""
        count = len(self.keys())
        if event.key in (pygame.K_UP, pygame.K_DOWN):
            self.selected = (self.selected + (1 if event.key == pygame.K_DOWN else -1)) % count
        elif event.key in (pygame.K_LEFT, pygame.K_RIGHT, pygame.K_MINUS, pygame.K_PLUS, pygame.K_EQUALS,
                           pygame.K_KP_MINUS, pygame.K_KP_PLUS):
            down = event.key in (pygame.K_LEFT, pygame.K_MINUS, pygame.K_KP_MINUS)
            self.step(voyage, self.selected, -1 if down else 1)
        else:
            return False
        return True

    def handle_click(self, position, voyage):
        if self.close_rect().collidepoint(position) or not self.rect().collidepoint(position):
            self.open = False
            return
        for index, row in enumerate(self.row_rects()):
            if row.collidepoint(position):
                self.selected = index
                for which, button in enumerate(self.stepper_rects(row)):
                    if button.collidepoint(position):
                        self.step(voyage, index, 1 if which else -1)

    # --- drawing
    def draw(self, canvas, voyage, cursor):
        fonts, desk = self.fonts, self.desk
        canvas.blit(desk.shade, desk.chart_rect)
        panel = self.rect()
        canvas.blit(self.art, panel)
        left, right = panel.x + 60, panel.right - 60

        text(canvas, fonts["heading"], "The rations aboard your", (left + 4, panel.y + 52), RUBRIC)
        text(canvas, fonts["market_title"], voyage.vessel.name, (left, panel.y + 80))
        close = self.close_rect()
        pygame.draw.rect(canvas, PARCHMENT_SHADE if close.collidepoint(cursor) else PARCHMENT, close, border_radius=3)
        pygame.draw.rect(canvas, INK, close, 3, border_radius=3)
        text(canvas, fonts["body"], "Close", close.center, INK, "center")

        y = panel.y + 180
        for title, offset in COLUMNS:
            text(canvas, fonts["small"], title, (left + offset, y), INK_SOFT)
        y += 48
        pygame.draw.line(canvas, PARCHMENT_EDGE, (left, y), (right, y), 2)
        for index, (key, rect) in enumerate(zip(self.keys(), self.row_rects())):
            icon, name, units, lasts, (note, colour) = self.row(voyage, key)
            middle = rect.centery
            if index == self.selected:
                pygame.draw.rect(canvas, PARCHMENT_SHADE, rect.inflate(16, -4), border_radius=3)
                pygame.draw.rect(canvas, RUBRIC, (rect.x - 22, rect.y + 10, 9, rect.height - 20))
            image = desk.icons[icon]
            canvas.blit(image, image.get_rect(midleft=(left + 12, middle)))
            text(canvas, fonts["bold"], name, (left + COLUMNS[0][1], middle), INK, "midleft")
            # Food and water running out is trouble; a store you never bought is only missing.
            missing = INK if units else RUBRIC if key in ("food", "water") else INK_FAINT
            text(canvas, fonts["body"], str(units), (left + COLUMNS[1][1], middle), missing, "midleft")
            if self.adjustable(key):
                if key == "pay":
                    ration, steps = voyage.pay, PAY_RANGE
                else:
                    ration = voyage.ration(key)
                    steps = RATIONS["provisions"] if key in ("food", "water") else RATIONS["extras"]
                buttons = self.stepper_rects(rect)
                for button, (_, label), live in zip(buttons, STEPPERS, (ration > steps[0], ration < steps[-1])):
                    hover = live and button.collidepoint(cursor)
                    pygame.draw.rect(canvas, BRASS_LIGHT if hover else PARCHMENT, button, border_radius=3)
                    pygame.draw.rect(canvas, INK if live else INK_FAINT, button, 3, border_radius=3)
                    text(canvas, fonts["bold"], label, button.center, INK if live else INK_FAINT, "center")
                short = key in ("food", "water") and ration < 1 or key == "pay" and ration < GOING_RATE
                text(canvas, fonts["bold"], f"{ration} a day" if key == "pay" else f"{ration:.0%}", ((buttons[0].right + buttons[1].left) // 2, middle),
                     RUBRIC if short else INK, "center")
            else:
                text(canvas, fonts["italic"], "as needed", (left + COLUMNS[2][1], middle), INK_SOFT, "midleft")
            text(canvas, fonts["body"], lasts, (left + COLUMNS[3][1], middle), missing, "midleft")
            text(canvas, fonts["italic"], note, (left + COLUMNS[4][1], middle), colour, "midleft")
            pygame.draw.line(canvas, PARCHMENT_EDGE, (left, rect.bottom), (right, rect.bottom), 2)

        footer = ("Up and Down choose; Left and Right give less or more. Four-fifths rations wear the crew far less "
                  "than running out")
        text(canvas, fonts["italic"], footer, (left + 4, panel.bottom - 116), INK_SOFT)
        text(canvas, fonts["italic"], "before the voyage's end. The chandler sells the stores; drink is given only in "
             "the cold, vinegar in the heat.", (left + 4, panel.bottom - 80), INK_SOFT)
