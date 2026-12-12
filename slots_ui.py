"""The save slots panel: F5 writes the voyage into one of the numbered slots (asking before it writes over
one), the opening menu's Continue and F9's panel take one up. The autosave sits first, written on docking
and quitting; it can be loaded but not chosen to save into. A slot can be renamed (R over it, or click its
name while saving): type, Enter keeps it, Escape leaves it as it was."""
from datetime import datetime

import pygame

import save
import ui

SIZE = (1200, 840)
ROW = 104
TOP = 132


def when_saved(stamp):
    """ "12 Dec, 00:52" from a save's ISO time."""
    try:
        moment = datetime.fromisoformat(stamp)
    except (TypeError, ValueError):
        return ""
    return moment.strftime("%d %b, %H:%M").lstrip("0")


class SlotPanel:
    def __init__(self):
        self.art, self.paper = ui.framed_panel(SIZE, 57, border=6)
        self.open = False
        self.mode = "load"  # or "save"
        self.listed = []
        self.chosen = 0
        self.confirming = None  # a slot that holds a voyage, clicked once to write over
        self.renaming = None  # (number, text so far)
        self.notice = ""

    def show(self, mode):
        self.mode, self.open = mode, True
        self.confirming = self.renaming = None
        self.notice = ""
        self.refresh()
        self.chosen = 1 if mode == "save" else next(
            (number for number, _, name, *_ in self.listed if name), 0)

    def refresh(self):
        self.listed = save.slots()

    def shut(self):
        self.open = False
        self.renaming = None

    def rect(self):
        return pygame.Rect(0, 0, *SIZE).move((ui.CANVAS_SIZE[0] - SIZE[0]) // 2, (ui.CANVAS_SIZE[1] - SIZE[1]) // 2)

    def row_rects(self):
        box = self.rect()
        return [pygame.Rect(box.x + 60, box.y + TOP + index * ROW, SIZE[0] - 120, ROW - 10)
                for index in range(len(self.listed))]

    def usable(self, number):
        """Whether a row can be picked: any filled slot to load; any numbered slot to save into."""
        name = self.listed[number][2]
        return number > 0 if self.mode == "save" else name is not None

    def handle(self, event, position=None):
        """Returns ("save", number), ("load", path) or ("rename", number, name) when the player picks, "close"
        when the panel is shut, or None to keep waiting."""
        if not self.open:
            return None
        if self.renaming:
            return self.type_name(event)
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_ESCAPE:
                self.shut()
                return "close"
            if event.key in (pygame.K_UP, pygame.K_DOWN):
                step = 1 if event.key == pygame.K_DOWN else -1
                self.chosen = (self.chosen + step) % len(self.listed)
                self.confirming = None
            elif event.key == pygame.K_r and self.chosen > 0 and self.listed[self.chosen][2]:
                self.renaming = (self.chosen, self.listed[self.chosen][2])
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                return self.pick(self.chosen)
        elif event.type == pygame.MOUSEMOTION and position:
            for number, rect in enumerate(self.row_rects()):
                if rect.collidepoint(position) and number != self.chosen:
                    self.chosen, self.confirming = number, None
        elif event.type == pygame.MOUSEBUTTONDOWN and position:
            if not self.rect().collidepoint(position) and event.button == 1:
                self.shut()
                return "close"
            for number, rect in enumerate(self.row_rects()):
                if rect.collidepoint(position):
                    self.chosen = number
                    if event.button == 3 and number > 0 and self.listed[number][2]:
                        self.renaming = (number, self.listed[number][2])
                        return None
                    if event.button == 1:
                        return self.pick(number)
        return None

    def pick(self, number):
        if not self.usable(number):
            return None
        if self.mode == "load":
            return ("load", self.listed[number][1])
        if self.listed[number][2] and self.confirming != number:
            self.confirming = number  # a voyage is there: click again to write over it
            return None
        self.confirming = None
        return ("save", number)

    def type_name(self, event):
        number, typed = self.renaming
        if event.type != pygame.KEYDOWN:
            return None
        if event.key == pygame.K_ESCAPE:
            self.renaming = None
        elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
            self.renaming = None
            return ("rename", number, typed)
        elif event.key == pygame.K_BACKSPACE:
            self.renaming = (number, typed[:-1])
        elif event.unicode and event.unicode.isprintable() and len(typed) < 40:
            self.renaming = (number, typed + event.unicode)
        return None

    def draw(self, canvas, fonts):
        if not self.open:
            return
        veil = pygame.Surface(ui.CANVAS_SIZE, pygame.SRCALPHA)
        veil.fill((20, 12, 6, 150))
        canvas.blit(veil, (0, 0))
        box = self.rect()
        canvas.blit(self.art, box)
        title = "Save the voyage" if self.mode == "save" else "Take up a voyage"
        ui.text(canvas, fonts["title"], title, (box.centerx, box.y + 70), ui.INK, "center")
        for (number, _, name, summary, saved), rect in zip(self.listed, self.row_rects()):
            chosen = number == self.chosen
            if chosen:
                pygame.draw.rect(canvas, (226, 204, 156), rect)
                pygame.draw.rect(canvas, ui.INK_SOFT, rect, 2)
            label = "Autosave" if number == 0 else f"Slot {number}"
            ui.text(canvas, fonts["heading"], label, (rect.x + 20, rect.y + 14), ui.RUBRIC)
            if self.renaming and self.renaming[0] == number:
                shown = self.renaming[1] + "|"
                ui.text(canvas, fonts["bold"], shown, (rect.x + 200, rect.y + 8), ui.SEA_INK)
            elif name:
                ui.text(canvas, fonts["bold"], name, (rect.x + 200, rect.y + 8), ui.INK)
            else:
                ui.text(canvas, fonts["italic"], "Empty", (rect.x + 200, rect.y + 12), ui.INK_FAINT)
            if summary:
                ui.text(canvas, fonts["small"], summary, (rect.x + 200, rect.y + 52), ui.INK_SOFT)
            if saved:
                ui.text(canvas, fonts["small"], when_saved(saved), (rect.right - 20, rect.y + 14), ui.INK_SOFT,
                        "topright")
            if self.confirming == number:
                ui.text(canvas, fonts["italic"], "Click again to write over it", (rect.right - 20, rect.y + 52),
                        ui.RUBRIC, "topright")
        if self.renaming:
            hint = "Type a name · Enter keeps it · Escape leaves it as it was"
        elif self.mode == "save":
            hint = "Click a slot to save into it · R or right-click renames · Escape closes"
        else:
            hint = "Click a voyage to take it up · R or right-click renames · Escape closes"
        ui.text(canvas, fonts["small"], self.notice or hint, (box.centerx, box.bottom - 60), ui.INK_SOFT, "center")
