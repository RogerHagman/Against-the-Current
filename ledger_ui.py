"""The captain's ledger: a book laid over the chart, open at its Assets page.

Open it with L, at sea or in port; L, Esc or a click outside the book shuts it. The ship sails on while you
read, as she does with the hold open, but the helm waits.

The left page reckons what you own and owe (ledger.reckon): purse, cargo ware by ware, stores, the ship,
the counting house's books and your shares, down to your net worth. What the cargo would fetch is shown only
to a captain who can read its market (a bookkeeper aboard); anyone else sees what it cost.

The right page draws your net worth day by day, from the worth the voyage writes each dawn, with a mark on
the line for each thing that moved it (ledger.mark). Point at a mark, or step through them with Up and Down,
to read it in the strip under the line. Below that: what a day at sea costs, and how long the purse lasts.

Tab, Left or Right, or a click on its tab, turns to the Investments page: the counting house's books and
your shares sea by sea on the left, and every ship you hold shares in, in any sea, on the right. The Log
page keeps the ship's log across both pages, newest first, day by day: what befell your own ship. The News
page keeps the rest, each line tagged (news of towns and trades, your ventures, rumours, trade secrets),
with a filter for each tag on the keys 1 to 5 or a click. On both, Up and Down step back and forward an
entry, Page Up and Page Down a spread, Home back to the latest. Click a News entry or press Enter to
read it in full. Left and Right change notes within the filter, Page Up and Page Down turn a long note.

The Crew page shows you and your officers (officers.py): on the left, each of the nine skills with your level
and how near the next, and who aboard knows it best and so does that work; on the right, each officer with his
job, level, wage and skills, and the berths still free.

Once a book is aboard (the Meteorologica, bought at a chart house), a Books page follows: the book open across
the spread, two of its pages at a time (data/meteorologica.toml), each a passage after the author and a
navigator's gloss on how the weather works. Up and Down, or Page Up and Page Down, turn its leaves.
"""
import re

import pygame

import almanac
import book_art
import contracts
import goods_art
from inn_dialogue import passages
import ledger
import ui
from gamedata import load
from market import SUPPLIES, WARES
from nations import NATIONS, percent
from seas import NATION_OF
from officers import FIGHTING, JOBS, SKILL_INFO, SKILLS, TOP
from sailing import LEADERSHIP, MORALE, NEWS_TAGS
from ui import (BRASS_LIGHT, GREEN_INK, INK, INK_FAINT, INK_SOFT, PARCHMENT, PARCHMENT_EDGE,
                PARCHMENT_SHADE, RUBRIC, WIND_BLUE, WOOD, WOOD_DARK, text)

SIZE = (2040, 1220)
PAD = 70  # a page's margin
MOST_WARES, MOST_SHARES = 5, 3  # rows of each before the rest are summed in one, room allowing
FEWEST_WARES = 2  # a crowded page sums the wares down to this many rows before it sums the shares
ROW, NOTED, WARE_ROW = 52, 78, 44  # heights: a row, a row with a note under it, a ware's row
PAGES = ("Assets", "Investments", "Crew", "Jobs", "Log", "News")  # the ledger's tabs, in order
BOOKS = "Books"  # the last tab, once a book is aboard
METEOROLOGICA = load("meteorologica")
RUTTER = load("rutter")
VOLUMES = (("book", "Meteorologica", METEOROLOGICA), ("rutter", "Rutter", RUTTER))  # by the Voyage flag that has it
FILTERS = (None, "news", "ventures", "rumour", "secret")  # the News page's filters, on keys 1 to 5
FILTER_NAMES = {None: "All", "news": "News", "ventures": "Ventures", "rumour": "Rumours", "secret": "Trade secrets"}
TAG_COLOURS = {"news": INK, "ventures": GREEN_INK, "rumour": WIND_BLUE, "secret": RUBRIC}
SHARE_ROW, COLUMN_ROW = 70, 62  # a ship on the Investments page: in one column with her news, or in two
MEDALLION = 26
ICONS = {"coins": "coins", "ship": "hull", "ledger": "ledger", "wreck": "wreck"}
AMOUNT = re.compile(r"([+\-−])\d")  # a signed sum in a mark's words: + is green, - red


def signed_colour(words):
    found = AMOUNT.search(words)
    if not found:
        return INK
    return GREEN_INK if found.group(1) == "+" else RUBRIC


def nice_step(span):
    """A round step for about four grid lines over span: 1, 2 or 5 times a power of ten."""
    rough = max(span / 4, 1)
    power = 10 ** (len(str(int(rough))) - 1)
    return next(step * power for step in (1, 2, 5, 10) if step * power >= rough)


def listed(rows, most):
    """How many of a list's rows to show when at most `most` fit: all of them, if summing the rest would only
    sum one row (the line for the rest takes as much room as that row would)."""
    return len(rows) if len(rows) <= most + 1 else most


def assets_height(reckoning, wares, shares):
    """How tall the Assets page's rows run, from the purse to the line over the net worth, showing `wares`
    rows of wares and `shares` rows of shares (listed() of each)."""
    height = ROW + 3 * NOTED + NOTED * bool(reckoning.deposit) + 4  # purse; cargo, stores, ship; deposit
    if reckoning.wares:
        height += WARE_ROW * (wares + (wares < len(reckoning.wares))) + 10
    held = sorted(reckoning.shares, key=lambda entry: -entry[2])
    height += sum(NOTED if venture.last else ROW for venture, _, _ in held[:shares])
    height += NOTED * (shares < len(held))  # the line for the rest, with its note
    if reckoning.debt:
        height += 4 + 42 + 12 + NOTED
    return height


def fewer(shown, total):
    """One row fewer of a list showing `shown` of its `total` rows. Showing all but one would take as much
    room as all of them (the line summing the rest takes a row), so it skips to all but two."""
    shown -= 1
    return shown - 1 if shown == total - 1 else shown


def fit_assets(reckoning, room):
    """How many rows of wares and of shares the Assets page can show in `room`: as many as MOST_WARES and
    MOST_SHARES allow, then fewer wares (down to FEWEST_WARES), then fewer shares (down to one), then fewer
    wares still."""
    total_wares, total_shares = len(reckoning.wares), len(reckoning.shares)
    wares, shares = listed(reckoning.wares, MOST_WARES), listed(reckoning.shares, MOST_SHARES)
    while assets_height(reckoning, wares, shares) > room:
        if wares > FEWEST_WARES:
            wares = max(FEWEST_WARES, fewer(wares, total_wares))
        elif shares > 1:
            shares = max(1, fewer(shares, total_shares))
        elif wares > 0:
            wares = max(0, fewer(wares, total_wares))
        else:
            break
    return wares, shares


def shorten(font, words, width):
    """Words cut to fit a width: whole parts between dots dropped from the end first, then letters."""
    while font.size(words)[0] > width and "  ·  " in words:
        words = words.rsplit("  ·  ", 1)[0]
    while font.size(words)[0] > width and len(words) > 1:
        words = words[:-2] + "…"
    return words


def coins(value):
    return ui.short_coins(value) if abs(value) >= 100_000 else f"{value:,}"


# News is saved as prose. Only make a price table when the saved report gives all
# the figures. The market may have changed since then.
PRICE_REPORT = re.compile(r"A merchant from (.+?) says (.+?) sells there for (\d+), "
                          r"(\d+) more than it costs in (.+)\.")


class NewsReader:
    """Keep the filtered set in order while new reports come in at sea."""
    def __init__(self, desk, notes, index):
        self.desk = desk
        self.fonts = desk.fonts
        self.notes = tuple(notes)
        self.show(index)

    def show(self, index):
        if not 0 <= index < len(self.notes):
            return
        self.index = index
        hours, tag, words = self.notes[index]
        _, hour = ui.clock(hours)
        day = int(hours // 24)
        self.heard = f"Heard {almanac.date(day)}  ·  Day {day + 1}  ·  {hour}"
        self.title = NEWS_TAGS[tag]
        self.paragraphs = [words]
        prefix = "An old seadog's tale, "
        if words.startswith(prefix) and ": " in words:
            self.title, tale = words[len(prefix):].split(": ", 1)
            self.paragraphs = passages(self.title, tale)
        self.prices = []
        self.picture = None
        report = PRICE_REPORT.fullmatch(words)
        if report:
            destination, ware, sell, gap, origin = report.groups()
            self.title = f"{ware.capitalize()} to {destination}"
            product = next((p for p in WARES if p.name.lower() == ware), None)
            if product:
                self.picture = goods_art.picture(product.icon, 124)
            sell, gap = int(sell), int(gap)
            self.prices = [(f"Buy in {origin}", f"{sell - gap:,} coins", INK),
                           (f"Reported sale in {destination}", f"{sell:,} coins", INK),
                           ("Difference per bale", f"+{gap:,} coins", GREEN_INK if gap > 0 else INK)]
        self.lines = []
        font = self.fonts["speech"]
        for paragraph in self.paragraphs:
            if self.lines:
                self.lines.append("")
            self.lines.extend(ui.wrap(font, paragraph, 1120))
        self.page = 0
        self.size = 15
        self.last = max(0, (len(self.lines) - 1) // self.size)
        height = max(810, 384 + min(self.size, len(self.lines)) * font.get_linesize())
        self.box = pygame.Rect(0, 0, 1296, height - height % ui.PIXEL)
        self.box.center = self.desk.chart_rect.center
        if not hasattr(self, "frame") or self.frame.get_size() != self.box.size:
            self.frame = ui.framed_panel(self.box.size, 61, border=6)[0]

    def buttons(self):
        x, y = self.box.left + 88, self.box.bottom - 128
        yield pygame.Rect(x, y, 184, 60), "Close  ·  Esc", "close"
        if self.index:
            yield pygame.Rect(x + 206, y, 214, 60), "Previous note", "previous"
        if self.index + 1 < len(self.notes):
            yield pygame.Rect(x + 436, y, 196, 60), "Next note", "next"
        if self.page:
            yield pygame.Rect(x + 682, y, 65, 60), "<", "page_up"
        if self.page < self.last:
            yield pygame.Rect(x + 758, y, 65, 60), ">", "page_down"

    def navigate(self, action):
        if action in ("next", "previous"):
            self.show(self.index + (1 if action == "next" else -1))
        elif action in ("page_down", "page_up"):
            self.turn(1 if action == "page_down" else -1)

    def turn(self, step):
        self.page = max(0, min(self.last, self.page + step))

    def draw(self, canvas, cursor):
        shade = pygame.Surface(canvas.get_size(), pygame.SRCALPHA)
        shade.fill((12, 9, 6, 150))
        canvas.blit(shade, (0, 0))
        box, fonts = self.box, self.fonts
        canvas.blit(self.frame, box)
        x, y = box.left + 88, box.top + 68
        text(canvas, fonts["heading"], "Ledger  ·  News", (x, y), RUBRIC)
        text(canvas, fonts["italic"], self.heard, (box.right - 88, y), INK_SOFT, "topright")
        heading = fonts["market_title"] if fonts["market_title"].size(self.title)[0] <= 1120 else fonts["title"]
        text(canvas, heading, self.title, (x, y + 44))
        pygame.draw.line(canvas, PARCHMENT_EDGE, (x, y + 126), (box.right - 88, y + 126), 3)
        y += 156
        if self.prices:
            if self.picture:
                canvas.blit(self.picture, (x, y))
            text(canvas, fonts["narration"], "Heard from a visiting merchant",
                 (x + (150 if self.picture else 0), y + 42), INK_SOFT)
            y += 150
            for label, amount, colour in self.prices:
                text(canvas, fonts["speech"], label, (x, y), colour)
                text(canvas, fonts["speech"], amount, (box.right - 88, y), colour, "topright")
                y += 60
                pygame.draw.line(canvas, PARCHMENT_EDGE, (x, y), (box.right - 88, y), 2)
                y += 14
            text(canvas, fonts["italic"], "Before customs and voyage costs. Prices may change before you arrive.",
                 (x, y + 8), INK_SOFT)
        else:
            for line in self.lines[self.page * self.size:(self.page + 1) * self.size]:
                if line:
                    text(canvas, fonts["speech"], line, (x, y))
                y += fonts["speech"].get_linesize()
        for rect, label, _ in self.buttons():
            pygame.draw.rect(canvas, BRASS_LIGHT if rect.collidepoint(cursor) else PARCHMENT_SHADE, rect)
            pygame.draw.rect(canvas, INK, rect, 2)
            text(canvas, fonts["body"], label, rect.center, INK, "center")
        if len(self.notes) > 1:
            text(canvas, fonts["body"], f"Note {self.index + 1} of {len(self.notes)}",
                 (box.right - 88, box.bottom - (115 if self.last else 98)), INK_SOFT, "midright")
        if self.last:
            text(canvas, fonts["italic"], f"Page {self.page + 1} of {self.last + 1}",
                 (box.right - 88, box.bottom - 78), INK_SOFT, "midright")


class LedgerPanel:
    def __init__(self, desk):
        self.desk = desk
        self.fonts = desk.fonts
        self.open = False
        self.page = PAGES[0]
        self.tabs = []  # (rect, page) of each tab drawn, for the mouse
        self.chosen = None  # the mark read in the strip, by its place among the shown marks; None: the latest
        self.spots = []  # (centre, index) of each mark drawn, for the mouse
        self.icons = {kind: desk.icons[name] if name in desk.icons else ui.make_icon(name)
                      for kind, name in ICONS.items()}
        self.log = None  # the ship's log (ui.ShipLog), for the Log page; main.py sets it
        self.tops = {"Log": 0, "News": 0}  # the newest entry each page shows, counting back from the latest
        self.spans = {"Log": 1, "News": 1}  # how many entries each spread last held, for paging
        self.reader = None
        self.news_entries = []
        self.news_rows = []
        self.filter = None  # the News page's tag, or None for all
        self.chips = []  # (rect, tag) of each filter drawn, for the mouse
        self.leaf = 0  # the Books page's open spread: its left page's index, counted by two
        self.open_volume = 0  # which book aboard the Books page shows
        self.voyage = None  # the voyage last drawn, for a click on the Books page
        self.shares_page = 0  # the Investments page's page of ships, when they are more than two columns hold
        self.share_pager = ()  # its back and next arrows, where they were last drawn
        self.name_page = 0  # the Jobs page's page of realms, when you are known to more than it holds
        self.name_pager = ()

    # --- layout
    def rect(self):
        book = pygame.Rect((0, 0), SIZE)
        book.center = (self.desk.chart_rect.centerx, self.desk.chart_rect.centery + 30)
        return book

    def pages(self):
        inner = self.rect().inflate(-56, -56)
        half = inner.width // 2
        return (pygame.Rect(inner.x, inner.y, half - 6, inner.height),
                pygame.Rect(inner.centerx + 6, inner.y, half - 6, inner.height))

    # --- input
    def toggle(self):
        self.open = not self.open
        self.chosen = None

    @staticmethod
    def shown(voyage):
        """The ledger's tabs: Books only once there is a book aboard."""
        return PAGES + ((BOOKS,) if LedgerPanel.volumes(voyage) else ())

    @staticmethod
    def volumes(voyage):
        """The books aboard, as (short name, book) pairs."""
        if voyage is None:
            return []
        return [(name, book) for flag, name, book in VOLUMES if getattr(voyage, flag, False)]

    def volume(self, voyage):
        """The book open on the Books page."""
        aboard = self.volumes(voyage)
        self.open_volume = min(self.open_volume, len(aboard) - 1) if aboard else 0
        return aboard[self.open_volume][1] if aboard else METEOROLOGICA

    def turn(self, step=1, voyage=None):
        pages = self.shown(voyage)
        self.page = pages[(pages.index(self.page) + step) % len(pages) if self.page in pages else 0]

    def turn_leaf(self, step, voyage=None):
        """Turn the open book a spread forward or back."""
        last = (len(self.volume(voyage)["pages"]) - 1) // 2 * 2
        self.leaf = max(0, min(last, self.leaf + 2 * step))

    def read(self, notes, index=0):
        self.reader = NewsReader(self.desk, notes, index)

    def handle_key(self, event, voyage):
        if self.reader:
            if event.key in (pygame.K_ESCAPE, pygame.K_l, pygame.K_RETURN, pygame.K_KP_ENTER):
                self.reader = None
            else:
                action = {pygame.K_LEFT: "previous", pygame.K_RIGHT: "next", pygame.K_PAGEUP: "page_up",
                          pygame.K_PAGEDOWN: "page_down", pygame.K_SPACE: "page_down"}.get(event.key)
                self.reader.navigate(action)
            return
        if event.key in (pygame.K_TAB, pygame.K_RIGHT, pygame.K_LEFT):
            self.turn(-1 if event.key == pygame.K_LEFT else 1, voyage)
            return
        if self.page == BOOKS:
            step = {pygame.K_UP: -1, pygame.K_PAGEUP: -1, pygame.K_DOWN: 1, pygame.K_PAGEDOWN: 1}.get(event.key)
            chosen = event.key - pygame.K_1
            if step:
                self.turn_leaf(step, voyage)
            elif 0 <= chosen < len(self.volumes(voyage)):
                self.open_volume, self.leaf = chosen, 0
            elif event.key == pygame.K_HOME:
                self.leaf = 0
            return
        if self.page in self.tops:
            filters = {pygame.K_1 + index: tag for index, tag in enumerate(FILTERS)}
            if self.page == "News" and event.key in (pygame.K_RETURN, pygame.K_KP_ENTER):
                entries = self.entries(voyage)
                if entries:
                    self.read(entries, min(self.tops["News"], len(entries) - 1))
            elif self.page == "News" and event.key in filters:
                self.filter, self.tops["News"] = filters[event.key], 0
            else:
                self.scroll(event.key, len(self.entries(voyage)))
            return
        if self.page in ("Investments", "Jobs") and event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN):
            attribute = "shares_page" if self.page == "Investments" else "name_page"
            setattr(self, attribute, max(0, getattr(self, attribute) + (1 if event.key == pygame.K_PAGEDOWN else -1)))
            return
        marks = ledger.shown(voyage)
        if self.page != "Assets" or not marks or event.key not in (pygame.K_UP, pygame.K_DOWN):
            return
        current = len(marks) - 1 if self.chosen is None else min(self.chosen, len(marks) - 1)
        step = -1 if event.key == pygame.K_UP else 1
        self.chosen = max(0, min(len(marks) - 1, current + step))

    def entries(self, voyage):
        """The open page's entries as (hours, tag, words), newest first: the log's have no tag."""
        if self.page == "Log":
            return [(hours, None, words) for hours, words in (self.log.entries if self.log else [])]
        return [entry for entry in voyage.news if self.filter in (None, entry[1])]

    def scroll(self, key, count):
        span = self.spans[self.page]
        step = {pygame.K_UP: -1, pygame.K_DOWN: 1, pygame.K_PAGEUP: -span, pygame.K_PAGEDOWN: span}.get(key)
        if key == pygame.K_HOME:
            self.tops[self.page] = 0
        elif step:
            self.tops[self.page] = max(0, min(count - 1, self.tops[self.page] + step))

    def handle_click(self, position):
        """A click on a tab turns to its page, and on a mark chooses it; a click outside the book shuts it."""
        if self.reader:
            if not self.reader.box.collidepoint(position):
                self.reader = None
                return
            for rect, _, action in self.reader.buttons():
                if rect.collidepoint(position):
                    if action == "close":
                        self.reader = None
                    else:
                        self.reader.navigate(action)
                    return
            return
        for tab, page in self.tabs:
            if tab.collidepoint(position):
                self.page = page
                return
        if not self.rect().collidepoint(position):
            self.open = False
            return
        if self.page == BOOKS:  # a click on a book's chip opens it; on the right page turns forward, the left back
            for chip, index in self.chips:
                if chip.collidepoint(position):
                    self.open_volume, self.leaf = index, 0
                    return
            self.turn_leaf(1 if position[0] >= self.rect().centerx else -1, self.voyage)
            return
        for shown, pager, attribute in (("Investments", self.share_pager, "shares_page"),
                                        ("Jobs", self.name_pager, "name_page")):
            if self.page == shown and pager and any(arrow.collidepoint(position) for arrow in pager):
                step = 1 if pager[1].collidepoint(position) else -1
                setattr(self, attribute, max(0, getattr(self, attribute) + step))
                return
        if self.page == "News":
            for rect, index in self.news_rows:
                if rect.collidepoint(position):
                    self.read(self.news_entries, index)
                    return
            for chip, tag in self.chips:
                if chip.collidepoint(position):
                    self.filter, self.tops["News"] = tag, 0
                    return
        for centre, index in self.spots:
            if pygame.Vector2(centre).distance_to(position) <= MEDALLION + 4:
                self.chosen = index

    def hover(self, cursor):
        for centre, index in self.spots:
            if pygame.Vector2(centre).distance_to(cursor) <= MEDALLION + 4:
                self.chosen = index

    # --- drawing
    def draw(self, canvas, voyage, cursor):
        if self.reader and not self.open:  # opened directly from the inn
            self.reader.draw(canvas, cursor)
            return
        desk = self.desk
        canvas.blit(desk.shade, desk.chart_rect)
        book = self.rect()
        pygame.draw.rect(canvas, (20, 12, 8), book.move(10, 14), border_radius=22)
        left, right = self.pages()
        if self.page not in self.shown(voyage):
            self.page = PAGES[0]
        volume = "ledger"
        if self.page == BOOKS:
            volume = "rutter" if self.volume(voyage) is RUTTER else "book"
        canvas.blit(book_art.spread(voyage.binding(volume)), book)
        self.draw_tabs(canvas, book, voyage)

        reckoning = ledger.reckon(voyage)
        if self.page == "Assets":
            self.spots = []
            self.draw_assets(canvas, left, voyage, reckoning)
            self.draw_worth(canvas, right, voyage, reckoning, cursor)
            hint = "Up / Down choose a mark   ·   Tab turns the page   ·   L or Esc closes the ledger"
        elif self.page == "Investments":
            self.spots = []
            self.draw_investments(canvas, left, voyage, reckoning)
            self.draw_shares(canvas, right, voyage)
            hint = "Tab turns the page   ·   L or Esc closes the ledger"
        elif self.page == "Crew":
            self.spots = []
            self.draw_skills(canvas, left, voyage)
            self.draw_officers(canvas, right, voyage)
            hint = "Tab turns the page   ·   L or Esc closes the ledger"
        elif self.page == "Jobs":
            self.spots = []
            self.draw_jobs(canvas, left, voyage)
            self.draw_names(canvas, right, voyage)
            hint = "Tab turns the page   ·   L or Esc closes the ledger"
        elif self.page == BOOKS:
            self.spots = []
            self.voyage = voyage
            self.draw_book(canvas, left, right, voyage)
            hint = ("Up / Down or a click turn the leaves   ·   "
                    + ("1-2 choose the book   ·   " if len(self.volumes(voyage)) > 1 else "")
                    + "Tab turns the page   ·   L or Esc closes the ledger")
        else:
            self.spots = []
            self.draw_entries(canvas, left, right, voyage, cursor)
            hint = ("Up / Down older and newer   ·   Page Up / Down a spread   ·   Home the latest   ·   "
                    + ("1-5 filter   ·   Click or Enter to read   ·   " if self.page == "News" else "")
                    + "Tab turns the page   ·   L or Esc closes the ledger")
        text(canvas, self.fonts["small"], hint, (book.centerx, book.bottom - 2), BRASS_LIGHT, "midtop")

        if self.reader:
            self.reader.draw(canvas, cursor)

    def draw_entries(self, canvas, left, right, voyage, cursor):
        """The Log or News page: entries across the spread, newest first under a heading for each day. News
        lines carry their tag under the hour, and filters for each tag head the page."""
        fonts, page_name = self.fonts, self.page
        news = page_name == "News"
        fine = voyage.binding("ledger") == "ledger-fine"
        gap = 24 if fine else 12
        self.news_rows = []
        entries = self.entries(voyage)
        if news:
            self.news_entries = entries
        top = self.tops[page_name] = max(0, min(self.tops[page_name], len(entries) - 1))
        L = left.x + PAD
        y = left.y + 56
        where = f"in {voyage.docked.name}" if voyage.docked else "at sea"
        day, _ = ui.clock(voyage.hours)
        text(canvas, fonts["heading"], f"{day}  ·  {where}", (L, y), RUBRIC)
        text(canvas, fonts["market_title"], "News and rumour" if news else "The ship's log", (L - 4, y + 36))
        y += 128
        self.chips = []
        if news:
            x = L
            for number, tag in enumerate(FILTERS, 1):
                label = f"{number}  {FILTER_NAMES[tag]}"
                chip = pygame.Rect(x, y, fonts["small"].size(label)[0] + 28, 42)
                chosen = tag == self.filter
                if fine:
                    if chosen:
                        pygame.draw.line(canvas, RUBRIC, chip.bottomleft, chip.bottomright, 3)
                else:
                    pygame.draw.rect(canvas, PARCHMENT_SHADE if chosen else PARCHMENT, chip, border_radius=3)
                    pygame.draw.rect(canvas, INK if chosen else PARCHMENT_EDGE, chip, 2, border_radius=3)
                text(canvas, fonts["small"], label, chip.center, TAG_COLOURS.get(tag, INK) if chosen else INK_SOFT,
                     "center")
                self.chips.append((chip, tag))
                x = chip.right + 10
            y += 66
        if not entries:
            empty = ("Nothing heard yet." if self.filter is None else f"No {FILTER_NAMES[self.filter].lower()} yet."
                     ) if news else "Nothing written yet."
            text(canvas, fonts["italic"], empty, (L, y), INK_SOFT)
            return
        pages = [(left, y), (right, right.y + 56)]
        page, y = pages.pop(0)
        shown, last_day = 0, None
        line_height = fonts["body"].get_linesize() - 2
        for index in range(top, len(entries)):
            hours, tag, words = entries[index]
            day, hour = ui.clock(hours)
            if news:
                day = f"{day}  ·  {almanac.date(int(hours // 24))}"
            L, R = page.x + PAD, page.right - PAD
            lines = ui.wrap(fonts["body"], words, R - L - 130)
            if news and len(lines) > 2:
                lines = [lines[0], lines[1].rsplit(" ", 1)[0] + "…"]
            body = max(len(lines) * line_height, 56 if tag else 0)
            height = (64 if day != last_day else 0) + body + gap
            if y + height > page.bottom - 70:
                if not pages:
                    break
                page, y = pages.pop(0)
                last_day = None  # a new page names its day again
                L, R = page.x + PAD, page.right - PAD
            if day != last_day:
                y += 10 if last_day else 0  # a little air before each new day
                text(canvas, fonts["heading"], day, (L, y), INK_SOFT)
                pygame.draw.line(canvas, PARCHMENT_EDGE, (L, y + 42), (R, y + 42), 2)
                y += 54
                last_day = day
            band = pygame.Rect(L - 16, y - 6, R - L + 24, body + 8)
            if news:
                self.news_rows.append((band, index))
            hover = news and band.collidepoint(cursor)
            chosen = index == (top if news else 0)
            if hover or (chosen and not fine):
                pygame.draw.rect(canvas, BRASS_LIGHT if hover else PARCHMENT_SHADE, band, border_radius=3)
            if chosen:
                pygame.draw.rect(canvas, RUBRIC, (band.x, band.y, 6, band.height))
            text(canvas, fonts["small"], hour, (L, y + 4), INK_SOFT if chosen else INK_FAINT)
            if tag:
                text(canvas, fonts["tiny"], NEWS_TAGS[tag], (L, y + 32), TAG_COLOURS[tag])
            for row, line in enumerate(lines):
                text(canvas, fonts["body"], line, (L + 130, y + row * line_height), INK if chosen else INK_SOFT)
            y += body + gap
            shown += 1
        self.spans[page_name] = max(1, shown)
        text(canvas, fonts["small"], f"Entries {top + 1}–{top + shown} of {len(entries)}",
             (right.right - PAD, right.bottom - 60), INK_SOFT, "topright")

    def draw_tabs(self, canvas, book, voyage=None):
        """The tabs along the top of the book: the open page's red, the others brown."""
        self.tabs = []
        x = book.x + 90
        for page in self.shown(voyage):
            label = self.fonts["heading"].render(page, True, PARCHMENT if page == self.page else BRASS_LIGHT)
            tab = pygame.Rect(x, book.y - 52, label.get_width() + 48, 68)
            colour = RUBRIC if page == self.page else WOOD
            pygame.draw.rect(canvas, colour, tab, border_top_left_radius=8, border_top_right_radius=8)
            pygame.draw.rect(canvas, WOOD_DARK, tab, 3, border_top_left_radius=8, border_top_right_radius=8)
            canvas.blit(label, label.get_rect(center=(tab.centerx, tab.y + 30)))
            self.tabs.append((tab, page))
            x = tab.right + 12

    # --- the Books page
    def draw_book(self, canvas, left, right, voyage=None):
        """A book aboard open across the spread: on each page a heading, the passage in italic, and the
        gloss under a rule, with the leaf's number at its foot. With more than one book aboard, a chip for each
        heads the right page."""
        fonts = self.fonts
        book = self.volume(voyage)
        pages = book["pages"]
        self.chips = []
        aboard = self.volumes(voyage)
        if len(aboard) > 1:
            x = right.right - PAD
            for index in range(len(aboard) - 1, -1, -1):
                name = aboard[index][0]
                width = fonts["small"].size(name)[0] + 28
                chip = pygame.Rect(x - width, right.y + 16, width, 40)
                chosen = index == self.open_volume
                pygame.draw.rect(canvas, RUBRIC if chosen else PARCHMENT_SHADE, chip, border_radius=6)
                pygame.draw.rect(canvas, INK_SOFT, chip, 2, border_radius=6)
                text(canvas, fonts["small"], name, chip.center, PARCHMENT if chosen else INK, "center")
                self.chips.append((chip, index))
                x = chip.x - 10
        for side, (page, index) in enumerate(((left, self.leaf), (right, self.leaf + 1))):
            width = page.width - 2 * PAD
            y = page.y + PAD - 10
            if index == 0:
                text(canvas, fonts["heading"], book["title"], (page.x + PAD, y), RUBRIC)
                y += fonts["heading"].get_linesize()
                text(canvas, fonts["italic"], book["glossator"], (page.x + PAD, y), INK_SOFT)
                y += fonts["italic"].get_linesize() + 24
            if index >= len(pages):
                continue
            leaf = pages[index]
            text(canvas, fonts["heading"], leaf["heading"], (page.x + PAD, y), INK)
            y += fonts["heading"].get_linesize() + 12
            for line in ui.wrap(fonts["italic"], leaf["text"], width):
                text(canvas, fonts["italic"], line, (page.x + PAD, y), INK)
                y += fonts["italic"].get_linesize()
            y += 18
            pygame.draw.line(canvas, PARCHMENT_EDGE, (page.x + PAD, y), (page.x + PAD + 160, y), 2)
            y += 18
            for line in ui.wrap(fonts["body"], leaf["gloss"], width):
                text(canvas, fonts["body"], line, (page.x + PAD, y), INK_SOFT)
                y += fonts["body"].get_linesize()
            if leaf.get("figure"):
                self.draw_figure(canvas, leaf["figure"], pygame.Rect(page.x + PAD, y + 40, width, page.bottom - 140 - y))
            folio = f"{index + 1}"
            spot = (page.x + PAD, page.bottom - 60) if side == 0 else (page.right - PAD, page.bottom - 60)
            text(canvas, fonts["small"], folio, spot, INK_FAINT, "topleft" if side == 0 else "topright")

    # The twelve winds of Aristotle's rose, from the north round by the east.
    WINDS = ("Aparctias", "Meses", "Caecias", "Apeliotes", "Eurus", "Phoenicias", "Notus", "Leuconotus", "Lips",
             "Zephyrus", "Argestes", "Thrascias")

    def draw_figure(self, canvas, figure, box):
        """A pen drawing in the book, in its ink and red: the rose of the winds, a ship beating to windward, or
        the winters' swing over the years."""
        fonts = self.fonts
        if box.height < 160:
            return
        if figure == "rose":
            centre, radius = pygame.Vector2(box.centerx, box.y + box.height // 2), min(box.width, box.height) // 2 - 50
            pygame.draw.circle(canvas, INK_SOFT, centre, radius, 2)
            pygame.draw.circle(canvas, RUBRIC, centre, 8)
            for index, name in enumerate(self.WINDS):
                spoke = pygame.Vector2(0, -1).rotate(index * 30)
                pygame.draw.line(canvas, RUBRIC if index % 3 == 0 else INK_FAINT, centre, centre + spoke * radius, 2)
                anchor = "midbottom" if spoke.y < -0.5 else "midtop" if spoke.y > 0.5 else (
                    "midleft" if spoke.x > 0 else "midright")
                text(canvas, fonts["small"], name, centre + spoke * (radius + 10), INK if index % 3 == 0 else INK_SOFT,
                     anchor)
        elif figure == "beat":
            top, bottom = box.y + 40, box.bottom - 30
            wind = (box.centerx, top - 10)
            pygame.draw.line(canvas, RUBRIC, (box.centerx, top - 30), (box.centerx, top + 50), 3)
            pygame.draw.polygon(canvas, RUBRIC, ((box.centerx - 12, top + 40), (box.centerx + 12, top + 40),
                                                 (box.centerx, top + 60)))
            text(canvas, fonts["small"], "the wind", (wind[0] + 20, wind[1]), RUBRIC, "midleft")
            legs = 4
            points = [(box.centerx + (90 if leg % 2 else -90) * (leg not in (0, legs)),
                       bottom - leg * (bottom - top - 80) / legs) for leg in range(legs + 1)]
            pygame.draw.lines(canvas, INK, False, points, 3)
            for point in points[1:-1]:
                pygame.draw.circle(canvas, INK, point, 5)
            text(canvas, fonts["small"], "beating: tack by tack", (box.centerx, bottom + 8), INK_SOFT, "midtop")
        elif figure == "tides":  # the stream over a month: twice a day, swelling to springs and ebbing to neaps
            import waters
            middle = box.y + box.height // 2
            pygame.draw.line(canvas, INK_FAINT, (box.x, middle), (box.right, middle), 2)
            from math import cos, pi, sin
            neap = waters.RACES["neap"]
            reach = [neap + (1 - neap) * (0.5 + 0.5 * cos(2 * pi * step / 300)) for step in range(601)]
            for side in (1, -1):  # how hard it can run, swelling to springs and ebbing to neaps
                pygame.draw.lines(canvas, RUBRIC, False, [(box.x + step * box.width / 600,
                                                          middle - side * reach[step] * box.height * 0.4)
                                                         for step in range(601)], 2)
            # the tide itself, drawn slower than it runs, so its turns can be seen
            points = [(box.x + step * box.width / 600, middle - sin(2 * pi * step / 50) * reach[step] * box.height * 0.4)
                      for step in range(601)]
            pygame.draw.lines(canvas, INK, False, points, 2)
            text(canvas, fonts["small"], "springs", (box.x, box.y + 4), RUBRIC)
            text(canvas, fonts["small"], "neaps", (box.x + box.width // 4, box.y + 4), INK_SOFT, "midtop")
            text(canvas, fonts["small"], "the stream through a month", (box.centerx, box.bottom - 30), INK_SOFT,
                 "midtop")
        elif figure == "race":  # one tide's stream, and the hours the race runs, in red, around its strongest
            import waters
            middle = box.y + box.height // 2
            pygame.draw.line(canvas, INK_FAINT, (box.x, middle), (box.right, middle), 2)
            period = waters.RACES["period"]
            points = [(box.x + step * box.width / 240, waters.stream(step * period / 240)) for step in range(241)]
            for (x, flow), (x2, flow2) in zip(points, points[1:]):
                running = abs(flow) >= waters.RACES["runs"]
                pygame.draw.line(canvas, RUBRIC if running else INK, (x, middle - flow * box.height * 0.4),
                                 (x2, middle - flow2 * box.height * 0.4), 5 if running else 2)
            text(canvas, fonts["small"], "flood", (box.x, box.y + 4), INK_SOFT)
            text(canvas, fonts["small"], "ebb", (box.x, box.bottom - 30), INK_SOFT)
            text(canvas, fonts["small"], "the race runs (red) · slack water between", (box.centerx, box.bottom - 30),
                 RUBRIC, "midtop")
        elif figure == "years":
            middle = box.y + box.height // 2
            pygame.draw.line(canvas, INK_FAINT, (box.x, middle), (box.right, middle), 2)
            text(canvas, fonts["small"], "wild, westerly winters", (box.x, box.y + 4), INK_SOFT)
            text(canvas, fonts["small"], "hard, easterly winters", (box.x, box.bottom - 30), INK_SOFT)
            import math
            points = []
            for step in range(61):
                x = box.x + step * box.width / 60
                swing = 0.55 * math.sin(step / 60 * 2 * math.pi) + 0.35 * math.sin(step * 1.7) * math.cos(step * 0.6)
                points.append((x, middle - swing * box.height * 0.38))
            pygame.draw.lines(canvas, RUBRIC, False, points, 3)

    # --- the left page: what you own and owe
    def draw_assets(self, canvas, page, voyage, reckoning):
        fonts, icons = self.fonts, self.desk.icons
        L, R = page.x + PAD, page.right - PAD
        y = page.y + 56
        place = voyage.docked.name if voyage.docked else None
        where = f"in {place}" if place else "at sea"
        day, _ = ui.clock(voyage.hours)
        text(canvas, fonts["heading"], f"{day}  ·  {where}", (L, y), RUBRIC)
        y += 36
        text(canvas, fonts["market_title"], "Your worth", (L - 4, y))
        y += 92

        def rule(y, colour=PARCHMENT_EDGE, width=2):
            pygame.draw.line(canvas, colour, (L, y), (R, y), width)

        def row(y, label, value, note=None, colour=INK, icon=None, value_font="body"):
            x = L
            if icon:
                art = icons[icon]
                canvas.blit(art, art.get_rect(midleft=(L, y + 20)))
                x += 60
            text(canvas, fonts["bold"], label, (x, y), INK)
            text(canvas, fonts[value_font], value, (R, y), colour, "topright")
            if note:
                text(canvas, fonts["small"], note, (x, y + 36), INK_SOFT)
            return y + (NOTED if note else ROW)

        # Room for the rows: down to the rule over the net worth, which needs its line and a margin under it.
        bottom = page.bottom - 40 - fonts["market_title"].get_linesize() - 18
        room = bottom - (y + 42 + 12)
        most_wares, most_shares = fit_assets(reckoning, room)

        text(canvas, fonts["heading"], "What you own", (L, y), INK_SOFT)
        y += 42
        rule(y)
        y += 12
        y = row(y, "Purse", f"{reckoning.purse:,}", icon="coins")
        hold = voyage.hold
        if reckoning.wares:
            if not reckoning.priced:
                note = ("At what it cost you. What it fetches is for a bookkeeper to say."
                        if reckoning.market else "At what it cost you: you've seen no market yet.")
            else:
                note = f"Cost you {reckoning.cargo_cost:,}  ·  at {reckoning.market}'s prices"
                if any(ware.fetch is None for ware in reckoning.wares):
                    note += ", or at cost where you can't read it"
            y = row(y, f"Cargo, {hold.cargo} of {hold.cargo_limit} bales", f"{reckoning.cargo_value:,}", note)
            wares = sorted(reckoning.wares, key=lambda ware: -ware.value)
            for ware in wares[:most_wares]:
                y = self.ware_row(canvas, L, R, y, ware)
            rest = wares[most_wares:]
            if rest:
                bales = sum(ware.units for ware in rest)
                kinds = f"{len(rest)} {'more kinds' if len(rest) > 1 else 'more kind'}" if most_wares else (
                    f"{len(rest)} kinds")
                text(canvas, fonts["small"], f"{'and ' * bool(most_wares)}{kinds}, {bales} bale{'s' * (bales > 1)}",
                     (L + 90, y + 6), INK_SOFT)
                text(canvas, fonts["small"], f"{sum(ware.value for ware in rest):,}", (R, y + 6), INK, "topright")
                y += WARE_ROW
            y += 10
        else:
            y = row(y, f"Cargo, 0 of {hold.cargo_limit} bales", "—", "The hold is empty.", INK_SOFT)
        supplies = "  ·  ".join(f"{product.name} {hold.owned(product)}" for product in SUPPLIES)
        hours = ledger.stores_hours(voyage)
        lasting = f"enough for {hours:.0f} hours at sea" if hours else "nothing left to eat or drink"
        y = row(y, "Stores", "not for sale", f"{supplies}  ·  Lumber {voyage.lumber}  ·  {lasting}", INK_SOFT,
                value_font="italic")
        flag = (f"registered in {voyage.home}, under the {NATIONS[voyage.flag].adjective} flag" if voyage.flag
                else "under no flag")
        y = row(y, f"Your {voyage.vessel.name.lower()}", f"{reckoning.ship:,}",
                f"What a yard allows for her  ·  {flag}")
        if reckoning.deposit:
            y = row(y, "Deposit", f"{reckoning.deposit:,}", "At the counting house, earning by the day")
        shares = sorted(reckoning.shares, key=lambda entry: -entry[2])
        for venture, held, value in shares[:most_shares]:
            y = row(y, f"{held} share{'s' * (held > 1)} in the {venture.name}", f"{value:,}", venture.last)
        rest = shares[most_shares:]
        if rest:
            ships = f"{len(rest)} more ships" if most_shares else f"{len(rest)} ships"
            y = row(y, f"Shares in {ships}", f"{sum(value for _, _, value in rest):,}",
                    "Each one is on the Investments page (Tab)")
        if reckoning.debt:
            y += 4
            text(canvas, fonts["heading"], "What you owe", (L, y), INK_SOFT)
            y += 42
            rule(y)
            y += 12
            y = row(y, "Loan", f"−{reckoning.debt:,}", "To the counting house, growing by the day", RUBRIC)
        y += 4
        rule(y, INK, 3)
        y += 18
        label = "Net worth, cargo at cost" if reckoning.at_cost else "Net worth"
        worth = reckoning.worth
        text(canvas, fonts["market_title"], label, (L - 4, y))
        return text(canvas, fonts["market_title"], f"{worth:,}", (R, y), GREEN_INK if worth >= 0 else RUBRIC,
                    "topright")  # where the net worth is written

    def ware_row(self, canvas, L, R, y, ware):
        fonts = self.fonts
        middle = y + 18
        art = self.desk.icons[ware.product.icon]
        canvas.blit(art, art.get_rect(midleft=(L + 30, middle)))
        text(canvas, fonts["body"], f"{ware.product.name}, {ware.units}", (L + 90, middle), INK, "midleft")
        if ware.fetch is None:
            text(canvas, fonts["small"], f"cost {ware.cost:,}", (R, middle), INK, "midright")
        else:
            change = ware.fetch - ware.cost
            text(canvas, fonts["small"], f"cost {ware.cost:,}", (L + 520, middle), INK_SOFT, "midright")
            text(canvas, fonts["small"], f"{change:+,}", (L + 640, middle),
                 GREEN_INK if change > 0 else RUBRIC if change < 0 else INK_SOFT, "midright")
            text(canvas, fonts["small"], f"{ware.fetch:,}", (R, middle), INK, "midright")
        return y + 44

    # --- the Investments page: the house's books and your shares by sea on the left, ship by ship on the right
    def draw_investments(self, canvas, page, voyage, reckoning):
        fonts = self.fonts
        L, R = page.x + PAD, page.right - PAD
        y = page.y + 56
        where = f"in {voyage.docked.name}" if voyage.docked else "at sea"
        day, _ = ui.clock(voyage.hours)
        text(canvas, fonts["heading"], f"{day}  ·  {where}", (L, y), RUBRIC)
        y += 36
        text(canvas, fonts["market_title"], "Your investments", (L - 4, y))
        y += 92

        def heading(y, words):
            text(canvas, fonts["heading"], words, (L, y), INK_SOFT)
            pygame.draw.line(canvas, PARCHMENT_EDGE, (L, y + 42), (R, y + 42), 2)
            return y + 54

        def row(y, label, value, note=None, colour=INK):
            text(canvas, fonts["bold"], label, (L, y), INK)
            text(canvas, fonts["body"], value, (R, y), colour, "topright")
            if note:
                text(canvas, fonts["small"], note, (L, y + 36), INK_SOFT)
            return y + (NOTED if note else ROW)

        y = heading(y, "At the counting house")
        deposit_rate, loan_rate = voyage.rates()
        y = row(y, "Deposit", f"{reckoning.deposit:,}",
                f"Earning {percent(deposit_rate)} a day" if reckoning.deposit else "Nothing laid by")
        if reckoning.debt:
            y = row(y, "Loan", f"−{reckoning.debt:,}", f"Growing {percent(loan_rate)} a day", RUBRIC)
        holdings = ledger.holdings(voyage)
        shares_value = sum(holding.value for holding in holdings)
        y = row(y, "Your shares", f"{shares_value:,}",
                f"{sum(holding.held for holding in holdings)} shares in {len(holdings)} "
                f"ship{'s' * (len(holdings) != 1)}, at what the house would pay now" if holdings
                else "You hold no shares yet")
        funded = [entry for entries in voyage.projects.values() for entry in entries if entry[3]]
        towns = sum(any(entry[3] for entry in entries) for entries in voyage.projects.values())
        put = sum(entry[3] for entry in funded)
        y = row(y, "Industries you helped raise", f"{put:,}" if funded else "—",
                f"Put toward {len(funded)} in {towns} town{'s' * (towns != 1)}: the realms', for their favour and "
                "a discount" if funded else "None yet: any counting house can begin one for its realm",
                INK_SOFT)
        y += 18
        y = heading(y, "Sea by sea")
        seas = ledger.by_sea(voyage)
        tight = len(seas) * NOTED > page.bottom - 150 - y  # too many seas for a note under each: one line each
        for sea, ships, held, value in seas:
            if tight:
                text(canvas, fonts["small"], f"{held} of {ships} ships" if held else f"none of {ships}",
                     (L + 400, y + 6), INK_SOFT)
                y = row(y, sea.name, f"{value:,}" if held else "—", None, INK if held else INK_SOFT)
                continue
            note = (f"Shares in {held} of its {ships} ships" if held
                    else f"None of its {ships} ships: buy at one of its counting houses")
            y = row(y, sea.name, f"{value:,}" if held else "—", note, INK if held else INK_SOFT)
        y += 8
        pygame.draw.line(canvas, INK, (L, y), (R, y), 3)
        y += 18
        invested = reckoning.deposit + shares_value - reckoning.debt
        text(canvas, fonts["market_title"], "In all", (L - 4, y))
        text(canvas, fonts["market_title"], f"{invested:,}", (R, y), GREEN_INK if invested >= 0 else RUBRIC,
             "topright")

    def pips(self, canvas, x, centre, level, progress):
        """A skill's level as TOP squares, those reached filled, the next one filled as far as it's come."""
        size, gap = 26, 8
        for step in range(TOP):
            box = pygame.Rect(x + step * (size + gap), centre - size // 2, size, size)
            if step < level:
                pygame.draw.rect(canvas, INK, box)
            elif step == level and progress > 0:
                pygame.draw.rect(canvas, INK_FAINT, (box.x, box.y, round(size * progress), size))
            pygame.draw.rect(canvas, INK if step < level else INK_SOFT, box, 2)
        return x + TOP * (size + gap)

    def draw_skills(self, canvas, page, voyage):
        """You and the ship's skills: your level in each, and who aboard does that work."""
        fonts = self.fonts
        L, R = page.x + PAD, page.right - PAD
        y = page.y + 56
        captain = voyage.captain
        heading = f"The captain  ·  level {captain.overall}"
        if voyage.leadership():
            heading += f"  ·  leadership +{round(voyage.leadership() * 100)}%"
        text(canvas, fonts["heading"], heading, (L, y), RUBRIC)
        y += 36
        text(canvas, fonts["market_title"], "You and the ship's skills", (L - 4, y))
        y += 92
        text(canvas, fonts["small"], "Skill", (L, y), INK_SOFT)
        text(canvas, fonts["small"], "Yours", (L + 290, y), INK_SOFT)
        text(canvas, fonts["small"], "Done by", (R, y), INK_SOFT, "topright")
        y += 40
        pygame.draw.line(canvas, PARCHMENT_EDGE, (L, y), (R, y), 2)
        y += 14
        for skill in SKILLS:
            info = SKILL_INFO[skill]
            level = captain.level(skill)
            middle = y + 18
            text(canvas, fonts["bold"], info["name"], (L, middle), INK, "midleft")
            self.pips(canvas, L + 290, middle, level, captain.progress(skill))
            doer = voyage.doer(skill)
            best = doer.level(skill)
            if doer.captain:
                who, colour = ("you" if best else "no one yet"), INK if best else INK_FAINT
            else:
                who, colour = f"{doer.name}, {best}", GREEN_INK
            text(canvas, fonts["body"], who, (R, middle), colour, "midright")
            text(canvas, fonts["small"], info["does"], (L, y + 40), INK_FAINT if skill in FIGHTING else INK_SOFT)
            y += NOTED + 4
        y += 6
        text(canvas, fonts["italic"], "Skills grow by doing. Whoever knows one best does that work; you learn a",
             (L, y), INK_SOFT)
        text(canvas, fonts["italic"], "quarter of what an officer does, and a cadet learns from all of it.",
             (L, y + 34), INK_SOFT)
        rule = LEADERSHIP
        text(canvas, fonts["italic"], f"Level {rule['lead']} in a skill and {rule['total']} in all make you a leader: "
             f"every station {round(rule['per_level'] * 100)}% better a level.", (L, y + 68), INK_SOFT)

    def draw_officers(self, canvas, page, voyage):
        """Your officers: each one's job, level, wage and skills, and the berths still free."""
        fonts = self.fonts
        L, R = page.x + PAD, page.right - PAD
        y = page.y + 56
        berths = voyage.vessel.officers
        text(canvas, fonts["heading"], f"{len(voyage.officers)} of {berths} officers' berths filled" if berths
             else f"A {voyage.ship_name} has no officers' berths", (L, y), RUBRIC)
        y += 36
        text(canvas, fonts["market_title"], "Your officers", (L - 4, y))
        y += 92
        pygame.draw.line(canvas, PARCHMENT_EDGE, (L, y), (R, y), 2)
        y += 18
        for officer in voyage.officers:
            icon = self.desk.icons[JOBS[officer.job]["icon"]]
            canvas.blit(icon, icon.get_rect(midleft=(L, y + 22)))
            text(canvas, fonts["bold"], officer.name, (L + 64, y + 22), INK, "midleft")
            text(canvas, fonts["body"], f"Level {officer.overall}", (R, y + 22), INK, "midright")
            text(canvas, fonts["italic"], f"Your {officer.job}, paid {officer.wage} a day", (L + 64, y + 62),
                 INK_SOFT, "midleft")
            held = officer.strongest()
            words = "  ·  ".join(f"{SKILL_INFO[skill]['name']} {level}" for skill, level in held) or \
                "No skill yet: he learns from all the work aboard"
            text(canvas, fonts["small"], words, (L + 64, y + 100), INK if held else INK_FAINT, "midleft")
            y += 140
            pygame.draw.line(canvas, PARCHMENT_EDGE, (L, y), (R, y), 2)
            y += 18
        for _ in range(berths - len(voyage.officers)):
            text(canvas, fonts["italic"], "A berth free: sign on an officer at an inn.", (L, y + 22), INK_FAINT,
                 "midleft")
            y += 70
        if not berths:
            text(canvas, fonts["italic"], "Buy a ship at a shipwright to carry officers.", (L, y + 22), INK_FAINT,
                 "midleft")
        self.draw_morale(canvas, page, voyage)

    # --- the Jobs page: the jobs in hand on the left, your name with each realm on the right
    def draw_jobs(self, canvas, page, voyage):
        """Every job in hand: what it is and for whom, where it ends, the days left, and what it pays now."""
        fonts = self.fonts
        L, R = page.x + PAD, page.right - PAD
        y = page.y + 56
        most = contracts.RULES["most_in_hand"]
        text(canvas, fonts["heading"], f"{len(voyage.jobs)} of {most} jobs in hand", (L, y), RUBRIC)
        y += 36
        text(canvas, fonts["market_title"], "Your jobs", (L - 4, y))
        y += 92
        pygame.draw.line(canvas, PARCHMENT_EDGE, (L, y), (R, y), 2)
        y += 18
        for job in voyage.jobs:
            icon = self.desk.icons[job.icon]
            canvas.blit(icon, icon.get_rect(midleft=(L, y + 22)))
            late = job.late(voyage.day)
            left = job.days_left(voyage.day)
            when = (f"{late} day{'s' * (late != 1)} late" if late else "due today" if left == 1
                    else f"{left} days left")
            room = R - L - 64 - fonts["body"].size(when)[0] - 30
            text(canvas, fonts["bold"], shorten(fonts["bold"], f"{job.name}: {job.what()}", room), (L + 64, y + 22),
                 INK, "midleft")
            text(canvas, fonts["body"], when, (R, y + 22), RUBRIC if late or left == 1 else INK, "midright")
            where = (f"For {job.issuer}, posted at {job.origin}" if job.kind != "rescue" or job.aboard
                     else f"For {job.issuer}: sail to the wreck marked on the chart")
            text(canvas, fonts["italic"], where, (L + 64, y + 62), INK_SOFT, "midleft")
            text(canvas, fonts["small"], f"Pays {job.pay(voyage.day):,} more if done today  ·  "
                 f"{job.advance:,} paid in advance  ·  broken, {job.advance + job.forfeit:,}",
                 (L + 64, y + 100), INK, "midleft")
            y += 140
            pygame.draw.line(canvas, PARCHMENT_EDGE, (L, y), (R, y), 2)
            y += 18
        if not voyage.jobs:
            text(canvas, fonts["italic"], "No jobs in hand. Every port's guildhall posts work: freight, guild orders,",
                 (L, y + 22), INK_FAINT, "midleft")
            text(canvas, fonts["italic"], "envoys to carry and rescues at sea.", (L, y + 56), INK_FAINT, "midleft")
        rules = contracts.RULES
        y = page.bottom - 150
        pygame.draw.line(canvas, PARCHMENT_EDGE, (L, y), (R, y), 2)
        hint = (f"A job pays {round(rules['advance'] * 100)}% when you take it and the rest when it's done. Each day "
                f"late costs {round(rules['late_cut'] * 100)}% of the fee; {rules['give_up']} days late, or lost with "
                "the ship, it is broken, and you owe the advance back and a forfeit. Freight's forfeit is the goods' "
                "worth, and what is left of them is yours.")
        for index, line in enumerate(ui.wrap(fonts["small"], hint, R - L)[:4]):
            text(canvas, fonts["small"], line, (L, y + 16 + index * 30), INK_SOFT)

    def draw_names(self, canvas, page, voyage):
        """Your name with each realm whose guildhalls you have worked for, or that you lie in, with the jobs
        kept and broken for it."""
        fonts = self.fonts
        L, R = page.x + PAD, page.right - PAD
        y = page.y + 56
        text(canvas, fonts["heading"], "Kept, broken, and what they make of you", (L, y), RUBRIC)
        y += 36
        text(canvas, fonts["market_title"], "Your name", (L - 4, y))
        y += 92
        realms = list(dict.fromkeys([*voyage.job_record, *(realm for realm, points in voyage.names.items() if points),
                                     *([NATION_OF[voyage.docked.name]] if voyage.docked else [])]))
        realms = [realm for realm in realms if realm in NATIONS]
        text(canvas, fonts["small"], "Realm", (L, y), INK_SOFT)
        text(canvas, fonts["small"], "Kept", (L + 560, y), INK_SOFT, "topright")
        text(canvas, fonts["small"], "Broken", (L + 700, y), INK_SOFT, "topright")
        text(canvas, fonts["small"], "Your name", (R, y), INK_SOFT, "topright")
        y += 40
        pygame.draw.line(canvas, PARCHMENT_EDGE, (L, y), (R, y), 2)
        y += 14
        self.name_pager = ()
        fit = (page.bottom - 160 - y) // ROW
        listed = realms
        if len(realms) > fit:
            fit -= 1  # the last line holds the pager
            pages = -(-len(realms) // fit)
            self.name_page = min(self.name_page, pages - 1)
            listed = realms[self.name_page * fit:(self.name_page + 1) * fit]
            first = self.name_page * fit + 1
            self.name_pager = self.draw_pager(canvas, R, y + fit * ROW + 10, self.name_page, pages,
                                              f"Realms {first}–{first + len(listed) - 1} of {len(realms)}", L)
        for realm in listed:
            kept, broken = voyage.job_record.get(realm, [0, 0])
            points = voyage.name_with(realm)
            middle = y + 22
            text(canvas, fonts["bold"], NATIONS[realm].called, (L, middle), INK, "midleft")
            text(canvas, fonts["body"], str(kept), (L + 560, middle), INK, "midright")
            text(canvas, fonts["body"], str(broken), (L + 700, middle), RUBRIC if broken else INK, "midright")
            word = contracts.standing_word(points)
            text(canvas, fonts["body"], word, (R, middle),
                 RUBRIC if points < -0.5 else GREEN_INK if points > 1 else INK_SOFT, "midright")
            y += ROW
        if not realms:
            text(canvas, fonts["italic"], "No realm knows you yet.", (L, y + 22), INK_FAINT, "midleft")
        rules = contracts.RULES
        y = page.bottom - 150
        pygame.draw.line(canvas, PARCHMENT_EDGE, (L, y), (R, y), 2)
        hint = ("A job kept raises your name with the realm whose port posted it; one broken lowers it twice as "
                "far, and it eases back as the days pass. A good name shows you more jobs and better pay "
                f"({round(rules['name_pay'] * 100)}% a step); a realm that shuns you posts you nothing.")
        for index, line in enumerate(ui.wrap(fonts["small"], hint, R - L)[:4]):
            text(canvas, fonts["small"], line, (L, y + 16 + index * 30), INK_SOFT)

    def draw_morale(self, canvas, page, voyage):
        """The crew's heart, at the foot of the officers' page: how it stands, and what moves it."""
        fonts = self.fonts
        L, R = page.x + PAD, page.right - PAD
        y = page.bottom - 250
        pygame.draw.line(canvas, PARCHMENT_EDGE, (L, y), (R, y), 2)
        y += 18
        text(canvas, fonts["market_title"], "The crew's heart", (L - 4, y))
        if not voyage.company:
            text(canvas, fonts["italic"], "No crew aboard to lose heart.", (L, y + 76), INK_FAINT)
            return
        morale = voyage.morale
        low = morale <= MORALE["desert"]
        text(canvas, fonts["market_title"], f"{round(morale)}%", (R, y), RUBRIC if low else INK, "topright")
        ui.gauge(canvas, pygame.Rect(L, y + 64, (R - L) // ui.PIXEL * ui.PIXEL, 18), morale / 100,
                 RUBRIC if low else GREEN_INK)
        state = ("Near mutiny: pay them and feed them, or they'll take the ship." if morale <= ui.MUTINOUS
                 else "Sullen: hands who desert at a landfall will take cargo and coins." if morale <= MORALE["steal"]
                 else "Discontent: some may desert at the next landfall." if low
                 else "Content enough to stay aboard.")
        text(canvas, fonts["body"], state, (L, y + 96), RUBRIC if low else INK)
        hint = (f"On short rations {round(voyage.short_hours)} hours. " if voyage.short_hours else "") + (
            "Unpaid wages and long short rations wear it down; pay, generous rations, a tot of drink and shore "
            "leave bring it back.")
        for index, line in enumerate(ui.wrap(fonts["small"], hint, R - L)[:2]):
            text(canvas, fonts["small"], line, (L, y + 140 + index * 32), INK_SOFT)

    def draw_pager(self, canvas, right, y, number, pages, words, left):
        """◀ n / m ▶ at the foot of a list, right-aligned at `right`, with what the page holds at `left`.
        Returns the back and next arrows."""
        fonts = self.fonts
        ahead = pygame.Rect(right - 40, y, 40, 32)
        middle = pygame.Rect(ahead.x - 84, y, 84, 32)
        back = pygame.Rect(middle.x - 40, y, 40, 32)
        for rect, enabled, way in ((back, number > 0, -1), (ahead, number < pages - 1, 1)):
            pygame.draw.rect(canvas, PARCHMENT, rect, border_radius=4)
            pygame.draw.rect(canvas, INK_SOFT if enabled else INK_FAINT, rect, 2, border_radius=4)
            cx, cy = rect.center
            pygame.draw.polygon(canvas, INK if enabled else INK_FAINT,
                                ((cx + 7 * way, cy), (cx - 5 * way, cy - 8), (cx - 5 * way, cy + 8)))
        text(canvas, fonts["small"], f"{number + 1} / {pages}", middle.center, INK, "center")
        text(canvas, fonts["italic"], words, (left, y + 2), INK_SOFT)
        return back, ahead

    def draw_shares(self, canvas, page, voyage):
        """Every ship you hold shares in, in any sea: one column with each ship's news while they fit, two
        columns without it past that, and a page of two columns at a time, with arrows, if even those are full."""
        fonts = self.fonts
        L, R = page.x + PAD, page.right - PAD
        y = page.y + 56
        text(canvas, fonts["heading"], "Your shares, ship by ship", (L, y), RUBRIC)
        y += 54
        pygame.draw.line(canvas, PARCHMENT_EDGE, (L, y), (R, y), 2)
        y += 14
        holdings = ledger.holdings(voyage)
        self.share_pager = ()
        if not holdings:
            for line in ("Every sea's merchant ships sell shares in their",
                         "ventures at its counting houses. When one comes in,",
                         "most of her profit is paid into your account."):
                text(canvas, fonts["italic"], line, (L, y), INK_SOFT)
                y += 44
            return
        room = page.bottom - 40 - y
        if len(holdings) * SHARE_ROW <= room:  # one column, each ship with her news under her
            for holding in holdings:
                venture = holding.venture
                text(canvas, fonts["bold"], venture.name, (L, y), INK)
                text(canvas, fonts["small"], f"{holding.held} of {venture.shares} shares", (L + 560, y + 6), INK_SOFT,
                     "topright")
                text(canvas, fonts["body"], f"{holding.value:,}", (R, y), INK, "topright")
                note = f"{holding.sea.name if holding.sea else '?'}  ·  {venture.last}  ·  {venture.prices()[1]} a share"
                text(canvas, fonts["small"], shorten(fonts["small"], note, R - L), (L, y + 36), INK_SOFT)
                y += SHARE_ROW
            return
        # Two columns, each ship with her shares and sea under her; past that, a page of them at a time.
        width = (R - L - 48) // 2
        fit = room // COLUMN_ROW
        if len(holdings) > 2 * fit:
            fit = (room - 50) // COLUMN_ROW  # the foot holds the pager
        pages = max(1, -(-len(holdings) // (2 * fit)))
        self.shares_page = min(self.shares_page, pages - 1)
        shown = holdings[self.shares_page * 2 * fit:(self.shares_page + 1) * 2 * fit]
        for index, holding in enumerate(shown):
            x, top = L + (index // fit) * (width + 48), y + (index % fit) * COLUMN_ROW
            venture = holding.venture
            text(canvas, fonts["bold"], shorten(fonts["bold"], venture.name, width - 110), (x, top), INK)
            text(canvas, fonts["body"], f"{holding.value:,}", (x + width, top), INK, "topright")
            note = f"{holding.held} of {venture.shares} shares  ·  {holding.sea.name if holding.sea else '?'}"
            text(canvas, fonts["small"], shorten(fonts["small"], note, width), (x, top + 34), INK_SOFT)
        if pages > 1:
            first = self.shares_page * 2 * fit + 1
            self.share_pager = self.draw_pager(canvas, R, page.bottom - 76, self.shares_page, pages,
                                               f"Ships {first}–{first + len(shown) - 1} of {len(holdings)}", L)

    # --- the right page: worth day by day, its marks, and a day's costs
    def draw_worth(self, canvas, page, voyage, reckoning, cursor):
        fonts = self.fonts
        L, R = page.x + PAD, page.right - PAD
        y = page.y + 56
        text(canvas, fonts["heading"], "Net worth, day by day", (L, y), RUBRIC)
        y += 54
        plot = pygame.Rect(L + 92, y + 10, R - L - 100, 400)
        days = [entry for entry in voyage.worth_days if entry[0] < voyage.day] + [(voyage.day, reckoning.worth)]
        marks = ledger.shown(voyage)
        self.spots = []
        if len(days) < 2:
            text(canvas, fonts["italic"], "The ledger writes down your worth each dawn.", (L, plot.y + 140), INK_SOFT)
            text(canvas, fonts["italic"], "Come back in a day or two to see its line.", (L, plot.y + 184), INK_SOFT)
        else:
            self.draw_line(canvas, plot, days, marks, cursor)
        y = plot.bottom + 58
        y = self.draw_readout(canvas, pygame.Rect(L - 16, y, R - L + 32, 156), marks)
        y += 40
        text(canvas, fonts["heading"], "What a day costs", (L, y), INK_SOFT)
        y += 44
        pygame.draw.line(canvas, PARCHMENT_EDGE, (L, y), (R, y), 2)
        y += 14
        costs = ledger.daily_costs(voyage)
        if not costs:
            text(canvas, fonts["italic"], "Nothing to pay at sea: no crew, no officers, no debts.", (L, y), INK_SOFT)
            return
        for label, amount in costs:
            text(canvas, fonts["body"], label, (L, y), INK)
            text(canvas, fonts["body"], f"{amount:+,}".replace("-", "−"), (R, y), GREEN_INK if amount > 0 else RUBRIC,
                 "topright")
            y += 48
        pygame.draw.line(canvas, INK, (L, y + 4), (R, y + 4), 3)
        y += 18
        total = sum(amount for _, amount in costs)
        text(canvas, fonts["bold"], "Each day at sea", (L, y), INK)
        text(canvas, fonts["bold"], f"{total:+,}".replace("-", "−"), (R, y), GREEN_INK if total >= 0 else RUBRIC,
             "topright")
        y += 62
        if total < 0:
            lasts = reckoning.purse // -total
            words = (f"Your purse keeps the ship {lasts} day{'s' * (lasts != 1)} without a sale." if lasts
                     else "Your purse won't cover tomorrow's wages.")
            text(canvas, fonts["italic"], words, (L, y), INK_SOFT if lasts > 3 else RUBRIC)

    def draw_line(self, canvas, plot, days, marks, cursor):
        fonts = self.fonts
        first, last = days[0][0], days[-1][0]
        values = [worth for _, worth in days]
        low, high = min(0, min(values)), max(values)
        step = nice_step(high - low or 1)
        low = (low // step) * step
        high = (high // step + 1) * step

        def at(day, worth):
            return (plot.x + plot.width * (day - first) / max(1, last - first),
                    plot.bottom - plot.height * (worth - low) / (high - low))

        tick = low
        while tick <= high:
            gy = at(first, tick)[1]
            pygame.draw.line(canvas, PARCHMENT_SHADE, (plot.x, gy), (plot.right, gy), 2)
            text(canvas, fonts["tiny"], coins(tick), (plot.x - 14, gy), INK_SOFT, "midright")
            tick += step
        if low < 0:
            pygame.draw.line(canvas, INK_SOFT, at(first, 0), at(last, 0), 2)
        pygame.draw.line(canvas, INK_SOFT, plot.bottomleft, plot.bottomright, 2)
        points = [at(day, worth) for day, worth in days]
        pygame.draw.lines(canvas, INK, False, points, 4)
        labelled = sorted({first, last, *(first + (last - first) * share // 3 for share in (1, 2))})
        for day in labelled:
            text(canvas, fonts["tiny"], f"day {day + 1}", (at(day, 0)[0], plot.bottom + 12), INK_SOFT, "midtop")
        today = points[-1]
        pygame.draw.circle(canvas, PARCHMENT, today, 10)
        pygame.draw.circle(canvas, GREEN_INK if values[-1] >= 0 else RUBRIC, today, 8)

        worth_on = dict(days)
        placed = {-1: [], 1: []}
        drawn = []
        for index, entry in enumerate(marks):
            day = entry["day"]
            if not first <= day <= last:
                continue
            worth = worth_on[max(known for known in worth_on if known <= day)]
            px, py = at(day, worth)
            gain = entry.get("gain")
            side = -1 if entry["kind"] == "ledger" or (gain is not None and gain >= 0) else 1
            reach = 62
            while any(abs(px - other) < MEDALLION * 2 + 6 for other, out in placed[side] if out == reach):
                reach += 58
            if reach > 62 + 58 * 2:
                continue  # too crowded here to draw; Up and Down still reach it
            placed[side].append((px, reach))
            centre = (round(px), round(max(plot.y - 20, min(plot.bottom + 20, py + side * reach))))
            drawn.append((index, (px, py), centre, side))
            self.spots.append((centre, index))
        self.hover(cursor)
        chosen = self.current(marks)
        for index, point, centre, side in drawn:
            hot = index == chosen
            pygame.draw.line(canvas, RUBRIC if hot else INK_SOFT, point,
                             (centre[0], centre[1] - side * MEDALLION), 2)
            pygame.draw.circle(canvas, PARCHMENT, point, 7)
            pygame.draw.circle(canvas, INK, point, 7, 2)
            radius = MEDALLION + 4 if hot else MEDALLION
            pygame.draw.circle(canvas, PARCHMENT_SHADE if hot else PARCHMENT, centre, radius)
            pygame.draw.circle(canvas, RUBRIC if hot else INK, centre, radius, 4 if hot else 3)
            art = self.icons[marks[index]["kind"]]
            canvas.blit(art, art.get_rect(center=centre))

    def current(self, marks):
        if not marks:
            return None
        return len(marks) - 1 if self.chosen is None else min(self.chosen, len(marks) - 1)

    def draw_readout(self, canvas, strip, marks):
        """The strip under the line: the chosen mark, read in full."""
        fonts = self.fonts
        pygame.draw.rect(canvas, PARCHMENT_SHADE, strip, border_radius=4)
        pygame.draw.rect(canvas, RUBRIC, (strip.x, strip.y, 9, strip.height), border_top_left_radius=4,
                         border_bottom_left_radius=4)
        index = self.current(marks)
        if index is None:
            words = ("Marks go on the line as the voyage goes: a ship bought, a bookkeeper hired, a sale that "
                     "made or lost a good deal, a venture that miscarried.")
            y = strip.y + 30
            for line in ui.wrap(fonts["italic"], words, strip.width - 60):
                text(canvas, fonts["italic"], line, (strip.x + 34, y), INK_SOFT)
                y += 38
            return strip.bottom
        entry = marks[index]
        big = pygame.transform.scale_by(self.icons[entry["kind"]], 2)
        canvas.blit(big, big.get_rect(center=(strip.x + 74, strip.centery)))
        x = strip.x + 140
        text(canvas, fonts["heading"], f"Day {entry['day'] + 1}  ·  {entry['title']}", (x, strip.y + 16), RUBRIC)
        text(canvas, fonts["small"], f"{index + 1} of {len(marks)}", (strip.right - 22, strip.y + 20), INK_SOFT,
             "topright")
        lines = entry["lines"]
        if lines:
            text(canvas, fonts["bold"], lines[0], (x, strip.y + 56), signed_colour(lines[0]))
        cx = x
        for words in lines[1:]:
            drawn = text(canvas, fonts["body"], words, (cx, strip.y + 100), signed_colour(words))
            cx = drawn.right + 30
        return strip.bottom
