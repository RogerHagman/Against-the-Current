"""Chart house catalogue, selected first leaf and binding preview."""
from dataclasses import dataclass

import pygame as pg
from pygame import Rect

import book_art
import desk_art
import market_ui
import ui
from ledger_ui import LedgerPanel, METEOROLOGICA, RUTTER
from sailing import BINDINGS, BOOK

PAGE_SIZE = 3
EDITIONS = [Rect(1350 + i * 280, 955, 270, 54) for i in range(2)]
COVER = Rect(1424, 504, 368, 428)
ACTION = Rect(1333, 1179, 550, 62)


@dataclass(frozen=True)
class Book:
    volume: str
    name: str
    topic: str
    subject: str
    data: dict
    price: int
    description: str


BOOKS = (
    Book("book", "Meteorologica", "Weather and seasons", "Weather", METEOROLOGICA, BOOK["price"],
         f"A level {BOOK['study_level']} navigator can study this book for {BOOK['study_days']} days "
         "to read the signs of the coming winter."),
    Book("rutter", "Pilot’s rutter", "Tides and shoals", "Pilotage", RUTTER, RUTTER["book"]["price"],
         "A Breton pilot’s guide to the Narrow Seas. Marks tidal races on deck and both races and "
         "shoals on the chart table."),
)


def catalogue(voyage):
    return [book for book in BOOKS if book.volume != "rutter" or voyage.rutter
            or voyage.sells_rutter(voyage.docked.name)]


def shelf_rows(screen, count):
    first = screen.page(count)[0] * PAGE_SIZE
    height = 108 if count <= 2 else 78
    return [(first + i, Rect(687, 418 + i * height, 590, height))
            for i in range(min(count - first, PAGE_SIZE))]


def selection(screen, voyage):
    books = catalogue(voyage)
    index = min(screen.selected["charthouse"], len(books) - 1)
    screen.selected["charthouse"] = index
    volume = books[index].volume
    edition = screen.edition
    if edition is None:
        edition = tuple(BINDINGS[volume]).index(voyage.binding(volume))
    return index, edition


def purchase(screen, voyage):
    index, edition = selection(screen, voyage)
    action = screen.charthouse_rows(voyage, ())[index].buttons[edition]
    if action and action.enabled:
        screen.act(voyage, (), index, edition)


def handle_key(screen, voyage, key):
    if key in (pg.K_LEFTBRACKET, pg.K_RIGHTBRACKET):
        screen.edition = 1 - selection(screen, voyage)[1]
    elif key in (pg.K_RETURN, pg.K_KP_ENTER):
        purchase(screen, voyage)
    else:
        return False
    return True


def handle_click(screen, voyage, position):
    count = len(catalogue(voyage))
    if count > PAGE_SIZE:
        back, _, ahead = screen.pager_rects()
        if back.collidepoint(position) or ahead.collidepoint(position):
            screen.turn_page(voyage, (), 1 if ahead.collidepoint(position) else -1)
            return
    for index, box in shelf_rows(screen, count):
        if box.collidepoint(position):
            screen.selected["charthouse"] = index
            return
    for i, box in enumerate(EDITIONS):
        if box.collidepoint(position):
            screen.edition = i
            return
    if COVER.collidepoint(position):
        screen.edition = 1 - selection(screen, voyage)[1]
    elif ACTION.collidepoint(position):
        purchase(screen, voyage)


def draw_rose(canvas, fonts):
    centre = pg.Vector2(982, 1074)
    for radius in (94, 99):
        pg.draw.circle(canvas, desk_art.BRONZE, centre, radius, 1)
    for i, name in enumerate(LedgerPanel.WINDS):
        direction = pg.Vector2(0, -1).rotate(30 * i)
        end = centre + direction * (98 if i % 3 == 0 else 89)
        ink = ui.RUBRIC if i % 3 == 0 else ui.INK_SOFT
        for sign, tint in ((1, ink), (-1, desk_art.GOLD)):
            pg.draw.polygon(canvas, tint, [centre, end, centre + direction.rotate(90 * sign) * 10])
        anchor = "center" if i in (0, 6) else "midleft" if direction.x > 0 else "midright"
        pos = centre + direction * (128 if anchor == "center" else 119)
        ui.text(canvas, fonts["small"], name, pos, ink, anchor)
    pg.draw.circle(canvas, desk_art.BRONZE, centre, 9)
    pg.draw.circle(canvas, desk_art.GOLD, centre, 6)


def draw_leaf(screen, canvas, leaf):
    fonts = screen.fonts
    ui.text(canvas, fonts["heading"], "From the first leaf", (688, 696), ui.RUBRIC, "midleft")
    canvas.fill(ui.PARCHMENT_EDGE, (688, 728, 588, 2))
    desk_art.fitted(canvas, fonts["speech"], leaf["heading"], (688, 769), 585, ui.INK)
    rose = leaf.get("figure") == "rose"
    excerpt = leaf["text"].split(". ")[0] + "." if rose else leaf["text"]
    lines = ui.wrap(fonts["italic"], "“" + excerpt + "”", 585)
    limit = 3 if rose else 6
    if len(lines) > limit:
        lines = lines[:limit]
        lines[-1] = lines[-1].rsplit(" ", 1)[0] + "…”"
    y = 823
    for line in lines:
        ui.text(canvas, fonts["italic"], line, (688, y), ui.INK_SOFT, "midleft")
        y += 34
    if rose:
        draw_rose(canvas, fonts)
    elif leaf.get("figure"):
        (screen.book or LedgerPanel(screen.desk)).draw_figure(canvas, leaf["figure"], Rect(707, y + 2, 550, 1218 - y))


def draw(screen, canvas, voyage, cursor):
    fonts = screen.fonts
    books = catalogue(voyage)
    index, edition = selection(screen, voyage)
    rows = screen.charthouse_rows(voyage, ())
    boxes = shelf_rows(screen, len(books))
    shelf = Rect(687, 364, 590, boxes[-1][1].bottom - 364)
    pg.draw.rect(canvas, market_ui.CARD, shelf, border_radius=5)
    canvas.fill(market_ui.BAND, (687, 364, 590, 54))
    ui.text(canvas, fonts["small"], "Book", (708, 391), ui.INK_SOFT, "midleft")
    ui.text(canvas, fonts["small"], "Book price", (1252, 391), ui.INK_SOFT, "midright")
    screen.draw_pager(canvas, len(books), cursor)
    for i, box in boxes:
        book = books[i]
        if i == index:
            canvas.fill((244, 215, 149), box)
            canvas.fill(ui.RUBRIC, (box.x, box.y, 7, box.h))
        elif box.collidepoint(cursor):
            canvas.fill(market_ui.BAND, box)
        canvas.fill(ui.PARCHMENT_EDGE, (box.x, box.y, box.w, 2))
        key = tuple(BINDINGS[book.volume])[edition]
        image = book_art.cover(key, (70, 82) if box.h == 108 else (54, 64))
        canvas.blit(image, image.get_rect(midleft=(708, box.centery)))
        desk_art.fitted(canvas, fonts["bold"], book.name, (800, box.centery - 18), 335, ui.INK)
        desk_art.fitted(canvas, fonts["italic"], book.topic, (800, box.centery + 18), 335, ui.INK_SOFT)
        status = rows[i].yours
        if status or not rows[i].buttons[0]:
            ui.text(canvas, fonts["italic"], status or "No copy", (1250, box.centery),
                    ui.GREEN_INK if status else ui.RUBRIC, "midright")
        else:
            canvas.blit(screen.desk.icons["coin_single"], (1148, box.centery - 15))
            ui.text(canvas, fonts["bold"], str(book.price), (1250, box.centery), ui.INK, "midright")
    pg.draw.rect(canvas, ui.PARCHMENT_EDGE, shelf, 2, border_radius=4)
    book = books[index]
    draw_leaf(screen, canvas, book.data["pages"][0])
    screen.draw_footer(canvas, voyage, screen.rect(), 687, 588)
    panel = Rect(1306, 364, 604, 901)
    pg.draw.rect(canvas, market_ui.CARD, panel, border_radius=8)
    pg.draw.rect(canvas, ui.BRASS_DARK, panel, 3, border_radius=8)
    cx = panel.centerx
    desk_art.fitted(canvas, fonts["heading"], book.subject, (cx, 408), 182, ui.RUBRIC, "center")
    for start in (cx - 182, cx + 95):
        canvas.fill(ui.PARCHMENT_EDGE, (start, 408, 87, 2))
    desk_art.fitted(canvas, fonts["speech"], book.data["title"], (cx, 459), 576, ui.INK, "center")
    covers = BINDINGS[book.volume]
    binding = tuple(covers)[edition]
    pg.draw.rect(canvas, ui.INK_SOFT, COVER.move(4, 5).inflate(9, 9))
    canvas.blit(book_art.cover(binding, COVER.size), COVER)
    for inset, tint in enumerate((ui.INK, desk_art.BRONZE, desk_art.GOLD, desk_art.CREAM, ui.INK)):
        pg.draw.rect(canvas, tint, COVER.inflate(10 - inset * 2, 10 - inset * 2), 1)
    for i, (style, box) in enumerate(zip(covers.values(), EDITIONS)):
        tint = ui.RUBRIC if i == edition or box.collidepoint(cursor) else ui.INK_SOFT
        ui.text(canvas, fonts["bold" if i == edition else "body"], style["name"], box.center, tint, "center")
        if i == edition:
            canvas.fill(ui.RUBRIC, (box.x + 12, box.bottom - 2, box.w - 24, 3))
    description = book.description
    if book.volume == "book" and voyage.book:
        description = screen.summary(voyage, (), index, rows)
    for i, line in enumerate(ui.wrap(fonts["body"], description, 540)[:4]):
        ui.text(canvas, fonts["body"], line, (cx, 1044 + i * 34), ui.INK, "center")
    button = rows[index].buttons[edition]
    enabled = button and button.enabled
    if button:
        note = f"Buy  ·  {button.label} coins" if button.coins else button.label
    elif edition:
        note = f"Deluxe binding · {covers[binding]['price']} coins once you own the book"
    else:
        note = f"No copy in {voyage.docked.name} this year"
    fill = (59, 104, 64) if ACTION.collidepoint(cursor) else ui.GREEN_INK
    pg.draw.rect(canvas, fill if enabled else market_ui.BAND, ACTION, border_radius=5)
    pg.draw.rect(canvas, desk_art.BRONZE, ACTION, 2, border_radius=5)
    desk_art.fitted(canvas, fonts["small" if len(note) > 32 else "bold"], note, ACTION.center,
                    ACTION.w - 16, desk_art.CREAM if enabled else ui.INK_SOFT, "center")
