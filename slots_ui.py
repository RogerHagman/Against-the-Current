"""The save slots panel: F5 writes the voyage into one of the numbered slots (asking before it writes over
one), the opening menu's Continue and F9's panel take one up. The autosave sits first, written on docking
and quitting; it can be loaded but not chosen to save into. A slot can be renamed (R over it, or click its
name with the right button). Earlier voyages follow the slots on the load panel. Enter keeps a typed name, Escape
leaves it as it was."""
from datetime import datetime

import pygame

import save
import ui

SIZE = (1200, 840)
ROW = 104
TOP = 132
HEADING = 60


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
        self.scroll = 0
        self.listed = []
        self.chosen = 0
        self.confirming = None  # a slot that holds a voyage, clicked once to write over
        self.renaming = None  # (row index, text so far)
        self.notice = ""

    def show(self, mode):
        self.mode, self.open = mode, True
        self.confirming = self.renaming = None
        self.notice = ""
        self.scroll = 0
        self.refresh()
        self.chosen = 1 if mode == "save" else next(
            (i for i, row in enumerate(self.listed) if row[2]), 0)
        self.reveal()

    def refresh(self):
        self.listed = [(*row, row[2]) for row in save.slots()]
        if self.mode == "load":
            self.listed.extend((None, *row) for row in save.shelved())
        self.chosen = min(self.chosen, len(self.listed) - 1)
        self.scroll_by(0)

    def shut(self):
        self.open = False
        self.renaming = None

    def rect(self):
        return pygame.Rect(0, 0, *SIZE).move((ui.CANVAS_SIZE[0] - SIZE[0]) // 2, (ui.CANVAS_SIZE[1] - SIZE[1]) // 2)

    def list_area(self):
        box = self.rect()
        return pygame.Rect(box.x + 60, box.y + TOP, box.width - 120, ROW * (save.SLOTS + 1))

    def row_rect(self, index):
        area = self.list_area()
        top = area.y + index * ROW - self.scroll
        if index > save.SLOTS:
            top += HEADING
        return pygame.Rect(area.x, top, area.width, ROW - 10)

    def row_rects(self):
        area = self.list_area()
        first = max(0, (self.scroll - HEADING) // ROW)
        for index in range(first, len(self.listed)):
            rect = self.row_rect(index)
            if rect.top >= area.bottom:
                break
            if rect.bottom > area.top:
                yield index, rect

    def scroll_by(self, pixels):
        height = len(self.listed) * ROW - 10
        if len(self.listed) > save.SLOTS + 1:
            height += HEADING
        limit = height - self.list_area().height
        self.scroll = max(0, min(self.scroll + pixels, limit))

    def reveal(self):
        area, row = self.list_area(), self.row_rect(self.chosen)
        self.scroll_by(min(0, row.top - area.top) + max(0, row.bottom - area.bottom))

    def usable(self, number):
        """Whether a row can be picked: any filled slot to load; any numbered slot to save into."""
        name = self.listed[number][2]
        return number > 0 if self.mode == "save" else name is not None

    def handle(self, event, position=None):
        """Returns ("save", number), ("load", path) or ("rename", path, name) when the player picks, "close"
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
                self.reveal()
                self.confirming = None
            elif event.key == pygame.K_r and self.chosen > 0 and self.listed[self.chosen][2]:
                self.renaming = (self.chosen, self.listed[self.chosen][5] or "")
            elif event.key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
                return self.pick(self.chosen)
        elif event.type == pygame.MOUSEWHEEL:
            self.scroll_by(-event.y * ROW)
        elif event.type == pygame.MOUSEMOTION and position and self.list_area().collidepoint(position):
            for number, rect in self.row_rects():
                if rect.collidepoint(position) and number != self.chosen:
                    self.chosen, self.confirming = number, None
        elif event.type == pygame.MOUSEBUTTONDOWN and position:
            if not self.rect().collidepoint(position) and event.button == 1:
                self.shut()
                return "close"
            if not self.list_area().collidepoint(position):
                return None
            for number, rect in self.row_rects():
                if rect.collidepoint(position):
                    self.chosen = number
                    if event.button == 3 and number > 0 and self.listed[number][2]:
                        self.renaming = (number, self.listed[number][5] or "")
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
            return ("rename", self.listed[number][1], typed)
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
        area = self.list_area()
        previous_clip = canvas.get_clip()
        canvas.set_clip(previous_clip.clip(area))
        if len(self.listed) > save.SLOTS + 1:
            first = self.row_rect(save.SLOTS + 1)
            if first.top - HEADING < area.bottom and first.top > area.top:
                ui.text(canvas, fonts["heading"], "Earlier voyages", (first.x + 20, first.y - HEADING), ui.RUBRIC)
        for index, rect in self.row_rects():
            number, _, name, summary, saved, _ = self.listed[index]
            chosen = index == self.chosen
            if chosen:
                pygame.draw.rect(canvas, (226, 204, 156), rect)
                pygame.draw.rect(canvas, ui.INK_SOFT, rect, 2)
            if number is not None:
                label = "Autosave" if number == 0 else f"Slot {number}"
                ui.text(canvas, fonts["heading"], label, (rect.x + 20, rect.y + 14), ui.RUBRIC)
            left = rect.x + (20 if number is None else 200)
            if self.renaming and self.renaming[0] == index:
                shown = self.renaming[1] + "|"
                ui.text(canvas, fonts["bold"], shown, (left, rect.y + 8), ui.SEA_INK)
            elif name:
                ui.text(canvas, fonts["bold"], name, (left, rect.y + 8), ui.INK)
            else:
                ui.text(canvas, fonts["italic"], "Empty", (left, rect.y + 12), ui.INK_FAINT)
            if summary:
                ui.text(canvas, fonts["small"], summary, (left, rect.y + 52), ui.INK_SOFT)
            if saved:
                ui.text(canvas, fonts["small"], when_saved(saved), (rect.right - 20, rect.y + 14), ui.INK_SOFT,
                        "topright")
            if self.confirming == index:
                ui.text(canvas, fonts["italic"], "Click again to write over it", (rect.right - 20, rect.y + 52),
                        ui.RUBRIC, "topright")
        canvas.set_clip(previous_clip)
        if self.renaming:
            hint = "Type a name · Enter keeps it · Escape leaves it as it was"
        elif self.mode == "save":
            hint = "Click a slot to save into it · R or right-click renames · Escape closes"
        elif len(self.listed) > save.SLOTS + 1:
            hint = "Earlier voyages below · Wheel or arrows scroll · Enter takes up · R renames · Esc closes"
        else:
            hint = "Click a voyage to take it up · R or right-click renames · Escape closes"
        ui.text(canvas, fonts["small"], self.notice or hint, (box.centerx, box.bottom - 60), ui.INK_SOFT, "center")
