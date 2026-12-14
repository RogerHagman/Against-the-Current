"""The port screen: market, shipwright, inn and counting house, as tabs over the chart.

Every tab is the same table: a scene on the left with a word from whoever keeps the place,
then rows with up to two actions each. Up and Down choose a row, B and S take its two actions,
1-4 pick the lot size and Shift takes all; Left and Right (or Tab) change tabs.
"""
from dataclasses import dataclass, field
from functools import partial
from pathlib import Path

from math import sqrt

import pygame
from pygame import Vector2

import book_art
import inn_dialogue
import charthouse_ui
import desk_art
import market_art
import market_ui
from chandler_art import chandlery
import north_art
import port_art
import scene_life
from market import GLUTTED, SPECIALS, WANTED, WARES
from nations import ALIEN, NATIONS, RULES as NATION_RULES, flag_image, percent
from officers import JOBS, SKILL_INFO
import contracts
import goods_art
from sailing import AWNING, BINDINGS, BOOK, RUTTER, GOSSIP_PRICE, WAREHOUSE, MORALE, PORT_TIME, INDUSTRY_RULES, STORES
from rations_ui import easing
from trades import TRADES
from seas import NATION_OF
from ui import (BRASS_LIGHT, GREEN_INK, INK, INK_FAINT, INK_SOFT, PARCHMENT, PARCHMENT_EDGE,
                PARCHMENT_SHADE, PORTRAIT_HEADING, RUBRIC, WOOD, WOOD_DARK, draw_portrait, text,
                wrap)
from ship_fx import trim_of
from ships import FULL_SAIL
from vessels import CANNONBALL_PRICE, LUMBER_PRICE, RAFT, SAILOR_WAGE, trade_in

SCENE_SIZE = (420, 576)
TRADE_ORDER = {key: index for index, key in enumerate(TRADES)}  # the trades in the board's order
ROWS = 9  # rows a tab shows: a market's wares (up to nine), or its provisions
PITCH = 74  # from one row to the next
# Detailed paintings, put onto the game's 3-pixel grid by tools/paint_scene.py at a third of the scene's size (or
# kept at the scene's full size, with all their own detail, by its --full), by
# tab and sea style, or by tab, sea style and the town's prosperity level ("ruined" to "rich"), which wins.
# They take the drawn scene's place; where there is none, the scene is drawn.
PAINTINGS = Path(__file__).resolve().parent / "assets" / "scenes"
PAINTED = {("shipwright", "north"): "shipyard-north.png",
           # the market in every sea, at three standings
           **{("market", style, level): f"market-{style}-{painting}.png" for style in ("north", "south", "levant", "mediterranean")
              for level, painting in (("ruined", "poor"), ("poor", "poor"), ("steady", "steady"),
                                      ("thriving", "prosperous"), ("rich", "prosperous"))},
           # the guildhall in every sea, at three standings: poor, steady and prosperous
           **{("guildhall", style, level): f"guildhall-{style}-{painting}.png" for style in ("north", "south", "levant", "mediterranean")
              for level, painting in (("ruined", "poor"), ("poor", "poor"), ("steady", "steady"),
                                      ("thriving", "prosperous"), ("rich", "prosperous"))},
           # the chandler's loft in every sea, at the same three standings
           **{("chandler", style, level): f"chandler-{style}-{painting}.png" for style in ("north", "south", "levant", "mediterranean")
              for level, painting in (("ruined", "poor"), ("poor", "poor"), ("steady", "steady"),
                                      ("thriving", "prosperous"), ("rich", "prosperous"))},
           # the shipwright's yard in every sea, at the same three standings
           **{("shipwright", style, level): f"shipwright-{style}-{painting}.png" for style in ("north", "south", "levant", "mediterranean")
              for level, painting in (("ruined", "poor"), ("poor", "poor"), ("steady", "steady"),
                                      ("thriving", "prosperous"), ("rich", "prosperous"))},
           # the chancery in every sea, at the same three standings
           **{("chancery", style, level): f"chancery-{style}-{painting}.png" for style in ("north", "south", "levant", "mediterranean")
              for level, painting in (("ruined", "poor"), ("poor", "poor"), ("steady", "steady"),
                                      ("thriving", "prosperous"), ("rich", "prosperous"))},
           # the chart house in every sea, at the same three standings
           **{("charthouse", style, level): f"charthouse-{style}-{painting}.png" for style in ("north", "south", "levant", "mediterranean")
              for level, painting in (("ruined", "poor"), ("poor", "poor"), ("steady", "steady"),
                                      ("thriving", "prosperous"), ("rich", "prosperous"))},
           ("inn", "north"): "inn-north.png",  # alive: see scene_life
           # the Mediterranean's inn and counting house (Genoa, Pisa, Marseille, Barcelona: ports.toml, paintings)
           **{(key, "mediterranean", level): f"{key}-mediterranean-{painting}.png" for key in ("inn", "bank")
              for level, painting in (("ruined", "poor"), ("poor", "poor"), ("steady", "steady"),
                                      ("thriving", "prosperous"), ("rich", "prosperous"))},
           # the counting house of the north, at the same three standings
           **{("bank", "north", level): f"bank-north-{painting}.png"
              for level, painting in (("ruined", "poor"), ("poor", "poor"), ("steady", "steady"),
                                      ("thriving", "prosperous"), ("rich", "prosperous"))}}
TABS = (("market", "Market"), ("chandler", "Chandler"), ("shipwright", "Shipwright"), ("inn", "Inn"),
        ("bank", "Counting house"), ("chancery", "Chancery"), ("charthouse", "Chart house"),
        ("guildhall", "Guildhall"))
TITLES = {"market": "The market of", "chandler": "The ship chandler of", "shipwright": "The shipwrights of",
          "chancery": "The chancery of", "guildhall": "The guildhall of"}  # the inn and bank are named by the sea
GUILDHALL_TITLES = {"levant": "The wakala of"}  # the merchants' agency house of the Red Sea's ports
# The chart house goes by its town's own word: the casa de cartas of Iberia, the warrāq (stationer and copyist)
# of the Red Sea. The tab carries the same name.
CHART_HOUSE_TABS = {"north": "Chart house", "south": "Casa de cartas", "levant": "Warrāq"}
CHART_HOUSE_TITLES = {"north": "The chart house of", "south": "The casa de cartas of", "levant": "The warrāq of"}
# Lot sizes: what each chip moves, per tab. None takes as much as possible.
LOTS = {"market": ((1, "1"), (5, "5"), (10, "10"), (None, "All")),
        "chandler:ledgers": (),
        "chandler": ((1, "1"), (5, "5"), (10, "10"), (None, "All")),
        "shipwright": ((1, "1"), (5, "5"), (10, "10"), (None, "All")),
        "inn": ((1, "1"), (5, "5"), (10, "10"), (None, "All")),
        "bank": ((100, "100"), (500, "500"), (1000, "1,000"), (None, "All")),
        "bank:warehouse": ((1, "1"), (5, "5"), (10, "10"), (None, "All")),  # bales stored or taken
        "chancery": (),  # the report is bought whole
        "charthouse": (),  # a book is bought whole
        "market:rates": (),  # the bookkeeper's ledger trades nothing
        "guildhall": (),  # a job is taken whole
        "bank:industry": ((100, "100"), (500, "500"), (1000, "1,000"), (None, "All")),
        "shipwright:ships": (),  # a ship is bought whole
        "inn:back": ()}  # a round is bought for the room, an officer signed on alone
# Sections: a tab with more than its rows hold splits them under a strip of section chips under the title, each a
# view of its own ("tab:section" in LOTS, when it trades in other lots). [ and ] or a click switch sections.
SECTIONS = {"chandler": (("stores", "Stores"), ("ledgers", "Ledgers")),
            "market": (("wares", "Wares"), ("provisions", "Provisions"), ("rates", "Market Rates")),
            "shipwright": (("ships", "Ships"), ("yard", "The yard")),
            "inn": (("crew", "Common room"), ("back", "Back room")),
            "bank": (("account", "Account"), ("industry", "Industry"), ("shares", "Shares"), ("warehouse", "Warehouse")),
            "guildhall": (("posted", "Posted"), ("yours", "Yours"))}
# Tabs whose sections are views of one list of rows, split by members(): the counting house instead builds each
# section's rows on its own.
SPLIT = {"market", "shipwright", "inn", "guildhall"}
EMPTY = {"guildhall:yours": "No jobs in hand", "guildhall:posted": "Nothing posted"}  # an empty section's one row
GUESTS = {"merchant": "for a merchant, with news of prices", "sailor": "for a sailor, home from the sea",
          "seadog": "for an old seadog, full of tales", "seadog-2": "for an old seadog, full of tales",
          None: "the near table stands empty"}  # who sits at the back room's table now (Voyage.at_table)
ROUNDS = {"merchant": "Wine", "sailor": "Ale", "seadog": "A cup", "seadog-2": "A cup",
          None: "No one"}  # the round's row, by who sits there
# The back room's paintings, by who sits at the table (the sailor's stands in for one that is missing).
BACK_ROOMS = {who: f"backroom-north-{who or 'empty'}.png" for who in GUESTS}
# The Mediterranean's own back room, for the ports that hang its paintings (ports.toml, paintings).
BACK_ROOM_LOOKS = {"mediterranean": {who: f"backroom-mediterranean-{who or 'empty'}.png" for who in GUESTS}}
# The inn's doors: a click on the main room's arch goes through to the back room, and back through its arch; in
# scene pixels of each painting, with the section the door leads to.
# The warehouse's paintings, by how full the house's warehouse at the port is (under a third, under two thirds,
# fuller), the same three for every sea's look.
STOCKS = ((1 / 3, "low-stock"), (2 / 3, "well-stocked"), (1.01, "fully-stocked"))
DOORS = {"inn-north.png": (pygame.Rect(332, 204, 82, 140), "back"),
         **{name: (pygame.Rect(14, 150, 98, 156), "crew") for name in BACK_ROOMS.values()},
         "backroom-north-sailor.png": (pygame.Rect(14, 150, 98, 156), "crew"),
         **{name: (pygame.Rect(10, 146, 108, 180), "crew") for name in BACK_ROOM_LOOKS["mediterranean"].values()}}
SECTION_CHIP = (200, 40)  # a section chip's size
LEDGER_PITCH = 34  # from one realm's line of the report to the next
BUTTON_X = (640, 836)  # the two action buttons' offsets within a row
# The scene painted beside each tab, by the sea's style.
SCENES = {"levant": {"market": market_art.stall, **port_art.SCENES, "chandler": partial(chandlery, look="levant")},
          "north": {**north_art.SCENES, "chandler": partial(chandlery, look="north")},
          "south": {**north_art.SOUTH_SCENES, "chandler": partial(chandlery, look="south")}}


@dataclass
class Button:
    label: str
    enabled: bool = True
    coins: bool = True  # show the coin icon (the label is a price)


@dataclass
class Row:
    icon: str | None
    name: str
    cells: list = field(default_factory=list)  # (offset, text, font, colour)
    buttons: tuple = (None, None)
    note: str = ""  # shown where a missing second button would be
    yours: str = ""  # the last column


def painted(key, looks, level=None):
    """The painting for a tab in the first of the looks that has one (a port's paintings' look, then its own), made
    for towns of the level's standing where there is one; None where the scene is drawn."""
    for look in looks:
        name = PAINTED.get((key, look, level)) or PAINTED.get((key, look))
        if name:
            return name
    return None


def warehouse_stock(voyage, port):
    """How stocked the house's warehouse at a port looks: low-stock, well-stocked or fully-stocked."""
    full = sum(voyage.kept(port).values()) / WAREHOUSE["room"]
    return next(stock for share, stock in STOCKS if full < share)


def lot_quantity(tab, lot, row_is_shares=False):
    lots = LOTS.get(tab, LOTS[tab.split(":")[0]])
    if not lots:
        return None
    quantity = lots[min(lot, len(lots) - 1)][0]
    if quantity is not None and row_is_shares:
        return max(1, quantity // 100)  # 100, 500, 1,000 coins' lots become 1, 5, 10 shares
    return quantity


def special_hint(voyage, port):
    """The merchant's word on the special good still kept back: what would bring it out."""
    from market import SPECIALS
    from town import INDUSTRY
    missing = voyage.unmet(port)
    if not missing:
        return []
    good = SPECIALS[port][0].called
    condition, wanted, have = missing[0]
    if condition == "sold":
        left = wanted - have
        return [f"Sell me {left} more bale{'s' * (left > 1)} and I'll show you where the {good} is kept."]
    if condition == "prosperity":
        return [f"When {port} is a richer town, there will be {good} to be had."]
    if condition == "season":
        seasons = [wanted] if isinstance(wanted, str) else list(wanted)
        return [f"Come back in {' or '.join(seasons)}: that is when the {good} comes in."]
    if condition == "level":
        return [f"Only a {wanted} {port} makes {good}. These are lean days for it."]
    return [f"Were there a {INDUSTRY[wanted].name.lower()} here, I'd have {good} to sell you."]


def rare_word(voyage, port):
    """What the merchant says of wares in your hold that his market doesn't list."""
    from market import WARES
    aboard = [product for product in WARES if voyage.hold.owned(product) and voyage.is_rare(port, product)]
    refused = [product for product in aboard if not voyage.buyer(port, product).worth]
    wanted = sorted((product for product in aboard if product not in refused),
                    key=lambda product: -voyage.buyer(port, product).prices(product)[1])  # the dearest first
    lines = []
    if wanted:
        lines.append(f"I don't deal in {wanted[0].called}, but I'll make you an offer for it. (H: your hold)")
    if refused:
        lines.append(f"And keep that {refused[0].called} out of sight. No one here will touch it.")
    return lines


class PortScreen:
    def __init__(self, desk):
        self.desk = desk
        self.fonts = desk.fonts
        self.panel_art = desk_art.image("town.webp")
        self.edition = None
        self.scenes = {}
        self.open = False
        self.tab = 0
        self.tabs = TABS  # the tabs this port offers: only the amenities it has
        self.selected = dict.fromkeys((key for key, _ in TABS), 0)  # the chosen row of each tab, or tab:section
        self.selected.update({f"{key}:{section}": 0 for key, sections in SECTIONS.items() for section, _ in sections})
        self.lot = 0
        self.flags = {}  # each nation's flag, drawn once
        self.ledger_focus = None  # the realm under the cursor in the chancery's report
        self.report_page = 0  # the page of the chancery's report shown: it holds more realms than one page
        self.report_pager = ()  # its back and next arrows, where they were last drawn
        self.book = None
        self.conversation = None
        self.talk = (None, [])  # the port, and what the last round you bought there brought you to hear
        self.sections = dict.fromkeys(SECTIONS, 0)  # the open section of each tab that has them
        self.category = None  # the trade Market Rates shows, or None for all

    # --- layout, shared by drawing and the mouse
    scene_rect = pygame.Rect(83, 243, 534, 732)

    def door_rect(self, rect):
        scale_x, scale_y = self.scene_rect.w / SCENE_SIZE[0], self.scene_rect.h / SCENE_SIZE[1]
        return pygame.Rect(rect.x * scale_x, rect.y * scale_y, rect.w * scale_x,
                           rect.h * scale_y).move(self.scene_rect.topleft)

    def rect(self):
        return pygame.Rect(40, 199, 1954, 1126)

    def layout_left(self):
        return 687

    def layout(self):
        """Panel, Leave button, tab rects, row rects and lot chips."""
        panel = self.rect()
        left = self.layout_left()
        close = pygame.Rect(1800, 120, 160, 75)
        widths = [self.fonts["body"].size(name)[0] + 59 for _, name in self.tabs]
        x, tabs = 62, []
        scale = min(1, (close.x - x) / max(1, sum(widths)))
        for width in widths:
            tabs.append(pygame.Rect(x, 119, int(width * scale), 84))
            x = tabs[-1].right
        # A tab with sections starts its rows lower, under its chips, and packs them closer to end where others do.
        sectioned = self.key in SECTIONS
        top, pitch = panel.y + 222 + (16 if sectioned else 0), PITCH - (2 if sectioned else 0)
        rows = [pygame.Rect(left, top + row * pitch, panel.right - 60 - left, pitch - 12) for row in range(ROWS)]
        lots = [pygame.Rect(panel.right - 70 - (4 - index) * 112, panel.y + 128, 100, 46) for index in range(4)]
        if self.key == "market":  # a table beside a panel on the chosen good, which holds the lots
            rows, lots = list(market_ui.row_rects(self, ROWS).values()), market_ui.lot_rects(self)
        return panel, close, tabs, rows, lots

    def section_rects(self):
        """The section chips of the open tab, left to right under the title."""
        _, _, _, rows, _ = self.layout()
        width, height = SECTION_CHIP
        count = len(SECTIONS.get(self.key, ()))
        if count > 3:  # four chips, narrower, so they stay clear of the lot chips
            width = 160
        return [pygame.Rect(rows[0].x + index * (width + 12), self.rect().y + 146, width, height)
                for index in range(count)]

    @staticmethod
    def buttons(row):
        return [pygame.Rect(row.x + offset, row.centery - 28, 170, 57) for offset in BUTTON_X]

    @property
    def key(self):
        return self.tabs[self.tab][0]

    @property
    def section(self):
        """The open section of the tab, or None when it has none."""
        if self.key not in SECTIONS:
            return None
        return SECTIONS[self.key][self.sections[self.key]][0]

    @property
    def view(self):
        """What the rows show: the tab's key, or "tab:section"."""
        return f"{self.key}:{self.section}" if self.section else self.key

    @property
    def lot_sizes(self):
        return LOTS.get(self.view, LOTS[self.key])

    def switch_section(self, step):
        self.conversation = None
        if self.key in SECTIONS:
            self.sections[self.key] = (self.sections[self.key] + step) % len(SECTIONS[self.key])
            self.selected[self.view] = 0
            if self.lot_sizes:  # a section without lots keeps the one chosen for the others
                self.lot = max(0, min(self.lot, len(self.lot_sizes) - 1))

    @staticmethod
    def market_goods(voyage):
        """The market tab's whole list, as (product, listing) pairs: what the market here offers, then each ware you
        have come across elsewhere that it doesn't trade, read by the price a rare buyer here would pay."""
        port = voyage.docked.name
        offered = list(voyage.on_offer(port).items())
        known = {product for product, _ in offered}
        others = sorted(voyage.discovered() - known, key=lambda product: (TRADE_ORDER.get(product.category, 99),
                                                                          product.name))
        return offered + [(product, voyage.rate_listing(port, product)) for product in others]

    def show_rates(self, voyage, ventures, product=None):
        """Open Market Rates on a good: from the Wares panel's link."""
        self.sections["market"] = [key for key, _ in SECTIONS["market"]].index("rates")
        self.category = None
        offered = [product for product, _ in self.market_goods(voyage)]
        members = self.members(voyage, ventures)
        whole = offered.index(product) if product in offered else -1
        self.selected[self.view] = members.index(whole) if whole in members else 0

    def visit(self, voyage):
        """Show only the tabs for what this port has: no counting house in Bristol, no yard at Calais."""
        if voyage.docked is None:
            return
        amenities = voyage.sea.port(voyage.docked.name).amenities
        # Every port with a market has a guildhall, where its merchants and guilds post their jobs.
        tabs = tuple(tab for tab in TABS if tab[0] in amenities or (tab[0] == "guildhall" and "market" in amenities))
        style = voyage.sea.look(voyage.docked.name)
        tabs = tuple((key, CHART_HOUSE_TABS.get(style, name)) if key == "charthouse" else (key, name)
                     for key, name in tabs)
        if tabs != self.tabs:
            key = self.key
            self.tabs = tabs
            keys = [name for name, _ in tabs]
            self.tab = keys.index(key) if key in keys else 0
            self.lot = max(0, min(self.lot, len(self.lot_sizes) - 1))
        if self.key == "market":  # freight and a guild's bales are handed over at the market
            voyage.hand_over_at_market(voyage.docked.name)

    def title(self, voyage):
        if self.key == "guildhall":
            return GUILDHALL_TITLES.get(voyage.sea.look(voyage.docked.name), TITLES["guildhall"])
        if self.key == "charthouse":
            return CHART_HOUSE_TITLES.get(voyage.sea.look(voyage.docked.name), CHART_HOUSE_TITLES["north"])
        return {"inn": voyage.sea.inn, "bank": voyage.sea.house}.get(self.key) or TITLES[self.key]

    # --- what each tab shows
    def rows(self, voyage, ventures):
        if self.key in SPLIT:
            whole = getattr(self, f"{self.key}_rows")(voyage, ventures)
            shown = [whole[index] for index in self.members(voyage, ventures) if index < len(whole)]
            return shown or [Row(None, EMPTY.get(self.view, "Nothing here"), [], (None, None))]
        return getattr(self, f"{self.view.replace(':', '_')}_rows")(voyage, ventures)

    def members(self, voyage, ventures):
        """Which of a split tab's rows its open section shows, as indexes into the tab's whole list."""
        section = self.section
        if self.key == "market":
            if section == "rates":  # every ware you know of, by trade and name, as far as the category chip picks
                goods = self.market_goods(voyage)
                return sorted((index for index, (product, _) in enumerate(goods)
                               if product in WARES and self.category in (None, product.category)),
                              key=lambda index: (TRADE_ORDER.get(goods[index][0].category, 99), goods[index][0].name))
            return [index for index, product in enumerate(voyage.on_offer(voyage.docked.name))
                    if (product in WARES) == (section == "wares")]
        if self.key == "shipwright":
            ships = len(voyage.shipwright())
            return list(range(ships)) if section == "ships" else list(range(ships, ships + 5))
        if self.key == "inn":
            if section == "back":  # the round at the near table, and the officers at the back table
                return [1, *range(4, 4 + len(self.inn_people(voyage)))]
            return [0, 2, 3]
        if self.key == "guildhall":
            want = "hand" if section == "yours" else "posted"
            return [index for index, (kind, _) in enumerate(self.guildhall_jobs(voyage)) if kind == want]
        return list(range(len(self.rows(voyage, ventures))))

    def whole_index(self, voyage, ventures, index):
        """A row's index in its tab's whole list, from its index in the open section: out of range when the
        section has no such row."""
        if self.key not in SPLIT:
            return index
        members = self.members(voyage, ventures)
        return members[index] if 0 <= index < len(members) else 10 ** 6

    @property
    def page_size(self):
        return charthouse_ui.PAGE_SIZE if self.key == "charthouse" else ROWS

    def page(self, count):
        """The page of the open view's rows shown, and how many pages there are: ROWS rows a page, the page
        that holds the chosen row. The market draws its own (market_ui)."""
        pages = max(1, -(-count // self.page_size))
        return min(self.selected[self.view] // self.page_size, pages - 1), pages

    def pager_rects(self):
        """The pager at the foot of a tab, right of the town's line: the back arrow, the page, the next arrow."""
        panel = self.rect()
        right, y = panel.right - 60, panel.bottom - 90
        if self.key == "charthouse":
            right, y = 1060, 375
        ahead = pygame.Rect(right - 44, y, 40, 32)
        middle = pygame.Rect(ahead.x - 84, y, 84, 32)
        return pygame.Rect(middle.x - 40, y, 40, 32), middle, ahead

    def turn_page(self, voyage, ventures, step):
        """Turn the open view a page on: the first row of the new page is chosen."""
        number, pages = self.page(len(self.rows(voyage, ventures)))
        number = max(0, min(pages - 1, number + step))
        self.selected[self.view] = number * self.page_size

    def draw_pager(self, canvas, count, cursor):
        number, pages = self.page(count)
        if pages < 2:
            return
        back, middle, ahead = self.pager_rects()
        for rect, enabled, way in ((back, number > 0, -1), (ahead, number < pages - 1, 1)):
            lit = enabled and rect.collidepoint(cursor)
            pygame.draw.rect(canvas, BRASS_LIGHT if lit else PARCHMENT, rect, border_radius=4)
            pygame.draw.rect(canvas, INK_SOFT if enabled else INK_FAINT, rect, 2, border_radius=4)
            x, mid = rect.center
            pygame.draw.polygon(canvas, INK if enabled else INK_FAINT,
                                ((x + 7 * way, mid), (x - 5 * way, mid - 8), (x - 5 * way, mid + 8)))
        text(canvas, self.fonts["small"], f"{number + 1} / {pages}", middle.center, INK, "center")

    def market_rows(self, voyage, ventures):
        fonts, rows = self.fonts, []
        port = voyage.docked.name
        hold = voyage.hold
        sold = voyage.on_offer(port)
        for product, listing in self.market_goods(voyage):
            demand = ("Wanted" if listing.stock < listing.demand * WANTED
                      else "Glutted" if listing.stock > listing.demand * GLUTTED else "Steady")
            mood = demand
            if voyage.reads_rates(product):
                mood = f"{demand} ({listing.rate(product)})"
            colour = RUBRIC if demand == "Wanted" else GREEN_INK if demand == "Glutted" else INK_SOFT
            buy, sell = voyage.prices(port, product, listing)
            if product not in sold:  # known from elsewhere: not sold here, but a rare buyer would take it
                buttons = (Button("—", False, False), Button(str(sell), not hold.sell_blocker(product)))
                note, yours = "", str(hold.owned(product))
            elif product in WARES:
                buttons = (Button(str(buy), not hold.buy_blocker(product, listing)),
                           Button(str(sell), not hold.sell_blocker(product)))
                note, yours = "", str(hold.owned(product))
            else:
                buttons = (Button(str(buy), not hold.buy_blocker(product, listing)), None)
                note, yours = "", f"{hold.owned(product)} / {hold.supply_limit}"
            icon = product.icon
            if SPECIALS.get(port, (None,))[0] is product and goods_art.special_icon(port) in self.desk.icons:
                icon = goods_art.special_icon(port)  # the port's own special, in its own picture
            rows.append(Row(icon, product.name,
                            [(262, mood, fonts["italic"], colour), (452, str(listing.stock), fonts["body"], INK_SOFT)],
                            buttons, note, yours))
        return rows

    def shipwright_rows(self, voyage, ventures):
        fonts, rows = self.fonts, []
        allowance = trade_in(voyage.vessel, voyage.hull)
        for vessel in voyage.shipwright():
            cost = vessel.price - allowance
            ours = vessel is voyage.vessel
            fits = voyage.hold.cargo <= vessel.cargo
            # A smaller ship can cost less than your trade-in brings; the yard pays you the difference.
            label = f"{cost:,}" if cost >= 0 else f"+{-cost:,}"
            button = Button("Yours", False, False) if ours else Button(label, fits and voyage.hold.coins >= cost)
            rows.append(Row("hull", vessel.name,
                            [(262, f"{vessel.cargo} bales", fonts["body"], INK),
                             (452, f"{vessel.crew_min}-{vessel.crew_max} crew", fonts["body"], INK_SOFT)],
                            (button, None), f"{vessel.rig} rig", f"{vessel.price:,}"))
        rows.append(Row("lumber", "Lumber", [(262, "for repairs at sea", fonts["italic"], INK_SOFT)],
                        (Button(str(LUMBER_PRICE), voyage.hold.coins >= LUMBER_PRICE), None),
                        f"{voyage.repair_lumber} per repair", str(voyage.lumber)))
        cost = voyage.yard_repair_cost()
        rows.append(Row("hull", "Repair", [(262, "the yard makes her good", fonts["italic"], INK_SOFT)],
                        (Button(f"{cost:,}" if cost else "Sound", bool(cost) and voyage.hold.coins >= cost,
                                bool(cost)), None), "", f"{voyage.hull}%"))
        nation = NATIONS[NATION_OF[voyage.docked.name]]
        fee = voyage.registry_fee()
        if voyage.flag == nation.key:
            button = Button("Yours", False, False)
        else:
            button = Button(f"{fee:,}", voyage.vessel is not RAFT and voyage.hold.coins >= fee)
        flying = NATIONS[voyage.flag].adjective if voyage.flag else "none"
        rows.append(Row("hull", "Registry", [(262, f"fly the {nation.adjective} flag", fonts["italic"], INK_SOFT)],
                        (button, None), "", flying))
        price = voyage.awning_price()
        button = (Button("Rigged", False, False) if voyage.awning else
                  Button(f"{price:,}", voyage.vessel is not RAFT and voyage.hold.coins >= price))
        rows.append(Row("awning", "Awning", [(262, "shade on deck against the heat", fonts["italic"], INK_SOFT)],
                        (button, None), "", "rigged" if voyage.awning else "none"))
        rows.append(Row("shot", "Cannonballs", [(262, "per ball", fonts["italic"], INK_SOFT)],
                        (Button(str(CANNONBALL_PRICE), voyage.hold.coins >= CANNONBALL_PRICE), None),
                        "", str(voyage.cannonballs)))
        return rows

    @staticmethod
    def binding_button(voyage, volume, key):
        if voyage.binding(volume) == key:
            return Button("In use", False, False)
        price = BINDINGS[volume][key]["price"]
        if not price or key in voyage.bought_bindings:
            return Button("Use", True, False)
        return Button(str(price), voyage.hold.coins >= price)

    def chandler_ledgers_rows(self, voyage, ventures):
        return [Row("ledger", edition["name"], [(262, edition["paper"], self.fonts["italic"], INK_SOFT)],
                    (self.binding_button(voyage, "ledger", key), None))
                for key, edition in BINDINGS["ledger"].items()]

    def chandler_stores_rows(self, voyage, ventures):
        """The ship's stores the chandler sells here: drink only in Christian ports."""
        fonts, rows = self.fonts, []
        for key in self.chandler_keys(voyage):
            store = STORES[key]
            have = voyage.stores.get(key, 0)
            room = have < voyage.hold.supply_limit
            rows.append(Row(store["icon"], store["name"], [(262, store["about"], fonts["italic"], INK_SOFT)],
                            (Button(str(store["price"]), room and voyage.hold.coins >= store["price"]), None),
                            f"up to {voyage.hold.supply_limit}", str(have)))
        return rows

    @staticmethod
    def chandler_keys(voyage):
        return [key for key in STORES if voyage.sells_store(key)]

    def inn_rows(self, voyage, ventures):
        fonts = self.fonts
        port = voyage.docked.name
        waiting = voyage.inns.get(port, 0)
        vessel = voyage.vessel
        room = vessel.crew_max - voyage.crew
        crew = f"{voyage.crew} of {vessel.crew_min}-{vessel.crew_max}" if vessel.crew_max else "just you"
        return [
            Row("health", "Sailors", [(262, f"{waiting} seeking a berth", fonts["italic"], INK_SOFT)],
                (Button(str(voyage.signing_fee), bool(room and waiting) and voyage.hold.coins >= voyage.signing_fee),
                 Button("Pay off", voyage.crew > 0, False)), "", crew),
            Row("water", ROUNDS[self.guest(voyage)], [(262, GUESTS[self.guest(voyage)], fonts["italic"], INK_SOFT)],
                (Button(str(GOSSIP_PRICE), voyage.hold.coins >= GOSSIP_PRICE and self.guest(voyage) is not None),
                 Button("Wait", not voyage.port_hours, False)), "", ""),
            Row("sun", "A night's rest", [(262, "{}, {}".format(voyage.lodging()["room"].lower(), voyage.lodging()["cheer"]),
                                              fonts["italic"], INK_SOFT)],
                (Button(str(voyage.bed_price()), voyage.hold.coins >= voyage.bed_price() and not voyage.port_hours),
                 None), "", ""),
            Row("coins", "Make amends", [(262, f"{voyage.owed:,} in wages owed" if voyage.owed else "no wages owed",
                                         fonts["italic"], INK_SOFT)],
                (Button(str(voyage.amends_price()) if voyage.owed else "-",
                        bool(voyage.owed) and voyage.hold.coins >= voyage.amends_price()),
                 Button(str(voyage.amends_price(True)) if voyage.owed else "-",
                        bool(voyage.owed) and voyage.hold.coins >= voyage.amends_price(True))), "", ""),
            *[self.officer_row(voyage, kind, person) for kind, person, _ in self.inn_people(voyage)],
        ]

    @staticmethod
    def inn_people(voyage):
        """The inn's rows after the sailors and the round: your officers aboard, then those seeking a berth here,
        as (kind, person, index among the inn's recruits); more than a page holds turn over (PortScreen.page)."""
        aboard = [("aboard", officer, None) for officer in voyage.officers]
        waiting = [("waiting", person, index) for index, person in voyage.recruits()]
        return aboard + waiting

    def officer_row(self, voyage, kind, person):
        fonts = self.fonts
        cells = [(262, f"{person.name}, level {person.overall}", fonts["italic"], INK if kind == "aboard" else INK_SOFT)]
        job = person.job.capitalize()
        if kind == "aboard":
            return Row(JOBS[person.job]["icon"], job, cells, (None, Button("Pay off", True, False)),
                       "", f"{person.wage} a day")
        free = len(voyage.officers) < voyage.vessel.officers
        taken = person.job != "cadet" and voyage.officer(person.job) is not None
        return Row(JOBS[person.job]["icon"], job, cells,
                   (Button(str(person.fee), free and not taken and voyage.hold.coins >= person.fee), None),
                   "", f"{person.wage} a day")

    def bank_account_rows(self, voyage, ventures):
        fonts = self.fonts
        account = voyage.account
        limit = voyage.credit_limit()
        owed = round(account.debt)
        deposit_rate, loan_rate = voyage.rates()
        rows = [
            Row("coins", "Deposit", [(262, f"{percent(deposit_rate)} a day", fonts["italic"], GREEN_INK)],
                (Button("Pay in", voyage.hold.coins > 0, False), Button("Draw", account.deposit >= 1, False)),
                "", f"{round(account.deposit):,}"),
            Row("coins", "Loan", [(262, f"{percent(loan_rate)} a day", fonts["italic"], RUBRIC),
                                  (452, f"up to {limit:,}", fonts["small"], INK_SOFT)],
                (Button("Borrow", owed < limit, False), Button("Repay", owed > 0 and voyage.hold.coins > 0, False)),
                "", f"-{owed:,}" if owed else "0"),
        ]
        return rows

    @staticmethod
    def warehouse_wares(voyage):
        """The wares the Warehouse section lists: those aboard or stored here, in the market's order."""
        kept = voyage.kept()
        return [product for product in WARES if voyage.hold.wares.get(product, 0) or kept.get(product, 0)]

    def bank_warehouse_rows(self, voyage, ventures):
        fonts = self.fonts
        kept = voyage.kept()
        room = voyage.warehouse_room()
        space = voyage.hold.cargo_limit - voyage.hold.cargo
        due = voyage.rent_due()
        rows = []
        for product in self.warehouse_wares(voyage):
            aboard = voyage.hold.wares.get(product, 0)
            free = aboard - voyage.hold.reserved.get(product, 0)
            stored = kept.get(product, 0)
            rows.append(Row(product.icon, product.name, [(262, f"{aboard} aboard", fonts["italic"], INK_SOFT)],
                            (Button("Store", free > 0 and room > 0, False),
                             Button("Take", stored > 0 and space > 0 and voyage.hold.coins >= due, False)),
                            "", str(stored)))
        return rows or [Row(None, "Nothing to store", [(262, "buy wares at the market, then leave them here",
                                                           fonts["italic"], INK_SOFT)], (None, None))]

    def bank_shares_rows(self, voyage, ventures):
        fonts, rows = self.fonts, []
        account = voyage.account
        for venture in ventures:
            buy, sell = venture.prices()
            held = account.held(venture)
            news = venture.last
            while fonts["italic"].size(news)[0] > 360:
                news = news.rsplit(" ", 1)[0]
            rows.append(Row("hull", venture.name, [(262, news, fonts["italic"], INK_SOFT)],
                            (Button(str(buy), held < venture.shares and voyage.hold.coins >= buy),
                             Button(str(sell), held > 0)), "", f"{held} / {venture.shares}"))
        if not rows:
            rows.append(Row("hull", "No ships", [(262, "none of this sea's merchants sells shares here",
                                                  fonts["italic"], INK_SOFT)], (None, None)))
        return rows

    def industry_list(self, voyage):
        """The counting house's Industry rows as (kind, industry, product, entry): the town's projects (kind
        "project", entry its [key, good, raised, yours, ready]), then the industries a new one could raise
        ("new", entry None)."""
        import town
        from market import GOODS
        port = voyage.docked.name
        projects = [("project", town.INDUSTRY[entry[0]], GOODS[entry[1]], entry) for entry in voyage.projects.get(port, [])]
        offered = [("new", industry, product, None) for industry, product in voyage.investable(port)]
        return projects + offered

    def bank_industry_rows(self, voyage, ventures):
        """The town's projects, each being funded, built or standing, then each a new project could raise."""
        fonts, rows = self.fonts, []
        port = voyage.docked.name
        begun = len(voyage.projects.get(port, []))
        most = INDUSTRY_RULES["most"]
        purse = voyage.hold.coins > 0
        for kind, industry, product, entry in self.industry_list(voyage):
            price = voyage.industry_price(industry)
            if kind == "new":
                rows.append(Row(product.icon, industry.name,
                                [(262, f"{product.called}: begin it, {price:,} to raise", fonts["italic"], INK_SOFT)],
                                (Button("Begin", purse, False), None), "", f"{begun} / {most}"))
                continue
            _, _, raised, yours, ready = entry
            share = f"{yours / price:.0%}"
            if ready is None:
                words, colour, button = f"{product.called}: {raised:,.0f} of {price:,} raised", INK, Button("Add", purse, False)
            elif voyage.day < ready:
                left = ready - voyage.day
                words, colour, button = f"{product.called}: building, {left} day{'s' * (left != 1)} more", INK, None
                share = f"{yours / price:.0%}"
            else:
                words, colour, button = f"{product.called}: standing", GREEN_INK, None
                share = f"{voyage.discount(port, product):.0%} off" if yours else "—"
            rows.append(Row(product.icon, industry.name, [(262, words, fonts["italic"], colour)], (button, None), "",
                            share))
        if not any(kind == "new" for kind, *_ in self.industry_list(voyage)):
            why = (f"{begun} projects are under way or standing here" if begun >= most else
                   "no free ground here makes what this market sells")
            rows.append(Row("coins", "Nothing new", [(262, why, fonts["italic"], INK_SOFT)], (None, None), "",
                            f"{begun} / {most}"))
        return rows

    @staticmethod
    def guildhall_jobs(voyage):
        """The guildhall's rows as (kind, job): your jobs in hand, then those posted here."""
        hand = [("hand", job) for job in voyage.jobs]
        posted = [("posted", job) for job in voyage.job_offers()]
        return hand + posted

    @staticmethod
    def when(voyage, job, kind):
        """How long a job allows, or has left."""
        if kind == "posted":
            return f"{job.days} day{'s' * (job.days != 1)}"
        late = job.late(voyage.day)
        if late:
            return f"{late} late"
        left = job.days_left(voyage.day)
        return "due today" if left == 1 else f"{left} left"

    @staticmethod
    def fitted(what, after, font, width):
        """A job's words and its days, the words cut short to fit the width."""
        while font.size(what + after)[0] > width and len(what) > 1:
            what = what[:-2].rstrip(" ,") + "…"
        return what + after

    def guildhall_rows(self, voyage, ventures):
        fonts, rows = self.fonts, []
        port = voyage.docked.name
        for kind, job in self.guildhall_jobs(voyage):
            words = self.fitted(job.brief(kind == "hand"), f"  ·  {self.when(voyage, job, kind)}", fonts["small"],
                                BUTTON_X[0] - 262 - 16)
            colour = RUBRIC if kind == "hand" and job.late(voyage.day) else INK if kind == "hand" else INK_SOFT
            cells = [(262, words, fonts["small"], colour)]
            if kind == "hand":
                here = job.destination == port and (job.kind != "rescue" or job.aboard)
                buttons = (Button("Hand over", here and (job.kind != "supply"
                                                         or voyage.hold.wares.get(job.product, 0) >= job.bales), False)
                           if job.destination == port else None, Button("Give up", True, False))
                rows.append(Row(job.icon, job.name, cells, buttons, "", f"{job.pay(voyage.day) + job.advance:,}"))
            else:
                rows.append(Row(job.icon, job.name, cells, (Button("Take", not voyage.job_blocker(job), False), None),
                                f"{job.advance:,} now", f"{job.fee:,}"))
        if not rows:
            rows.append(Row("ledger", "No work", [(262, "nothing posted for you here this week", fonts["italic"],
                                                   INK_SOFT)], (None, None)))
        return rows

    def chancery_rows(self, voyage, ventures):
        price = NATION_RULES["report_price"]
        report = voyage.report
        dated = f"day {report['day'] + 1}" if report else "none"
        fresh = bool(report) and report["day"] == voyage.day and report["port"] == voyage.docked.name
        rows = [Row("coins", "Report", [(262, "on every realm's standing", self.fonts["italic"], INK_SOFT)],
                    (Button("Bought", False, False) if fresh else Button(str(price), voyage.hold.coins >= price),
                     None), "", dated)]
        return rows

    def charthouse_rows(self, voyage, ventures):
        """The Books: Aristotle's Meteorologica, sold at one chart house a year, and the pilot's rutter, sold at
        the chart houses of the north and Iberia."""
        italic = self.fonts["italic"]
        rows = []
        for offer in charthouse_ui.catalogue(voyage):
            volume, name, about, price = offer.volume, offer.name, offer.topic, offer.price
            yours = ""
            if getattr(voyage, volume):
                buttons = tuple(self.binding_button(voyage, volume, key) for key in BINDINGS[volume])
                yours = "Read" if volume == "book" and voyage.forecaster() else "Aboard"
            elif volume == "book" and voyage.book_port() != voyage.docked.name:
                buttons = (None, None)
                about = "No copy here this year"
            else:
                buttons = (Button(f"{price:,}", voyage.hold.coins >= price), None)
            rows.append(Row("ledger", name, [(262, about, italic, INK_SOFT)], buttons, yours=yours))
        return rows

    def headers(self):
        return {"market:wares": ((70, "Ware"), (262, "Demand"), (452, "In stock"), (665, "Buy"), (861, "Sell"),
                                 (1070, "Aboard")),
                "market:provisions": ((70, "Provision"), (262, "Demand"), (452, "In stock"), (665, "Buy"),
                                      (1070, "Aboard")),
                "chandler:ledgers": ((70, "Ledger"), (262, "Paper"), (665, "Buy or use  (B)")),
                "chandler:stores": ((70, "Stores"), (262, "For the crew"), (665, "Buy"), (861, "Room"), (1070, "Aboard")),
                "shipwright:ships": ((70, "Vessel"), (262, "Hold"), (452, "Crew"), (665, "Your cost"), (861, "Rig"),
                                     (1070, "Price")),
                "shipwright:yard": ((70, "Work"), (262, "What it does"), (665, "Cost"), (1070, "Yours")),
                "inn:crew": ((70, "Hands"), (262, "Tonight"), (665, "Hire"), (861, "Pay off"), (1070, "Aboard")),
                "inn:back": ((70, "At the tables"), (262, "Who sits there"), (665, "Buy / Sign on"),
                             (861, "Wait / Pay off"), (1070, "Wage")),
                "bank:account": ((70, "Account"), (262, "Terms"), (665, "In"), (861, "Out"), (1070, "Yours")),
                "bank:industry": ((70, "Industry"), (262, "What it makes, and how far along"), (665, "Begin / Add"),
                                  (1070, "Yours")),
                "bank:warehouse": ((70, "Ware"), (262, "Aboard"), (665, "Store"), (861, "Take"), (1070, "Stored")),
                "bank:shares": ((70, "Ship"), (262, "Her latest news"), (665, "Buy"), (861, "Sell"),
                                (1070, "Yours")),
                "chancery": ((70, "Letters"), (262, "Covering"), (665, "Buy"), (1070, "Yours")),
                "charthouse": ((70, "Book"), (262, "Of what"), (665, "Working  (B)"), (861, "Deluxe  (S)"), (1070, "Yours")),
                "guildhall:posted": ((70, "Job"), (262, "What, where, and the days it allows"), (665, "Take"),
                                     (1070, "Pays")),
                "guildhall:yours": ((70, "Job"), (262, "What, where, and the days left"), (665, "Hand over"),
                                    (861, "Give up"), (1070, "Pays"))}[self.view]

    def greeting(self, voyage, ventures):
        port = voyage.docked.name
        if self.key in ("market", "guildhall") and voyage.banned(port):
            return [voyage.banned(port), "Fly another flag, or wait for the peace."]
        if self.key == "market":
            return market_art.greeting(port, voyage.on_offer(port)) + special_hint(voyage, port) + rare_word(voyage, port)
        if self.view == "chandler:ledgers":
            return ["A stout buckle for sea or fine gold tooling for the counting house.",
                    "I’ll carry every entry over to your new ledger."]
        if self.key == "chandler":
            dry = voyage.sea.port(port).faith == "islam"
            return ["Rope, tar and lanterns, and stores for your crew's mess.",
                    "Vinegar for the heat, remedies for their hurts." if dry else
                    "Ale, wine or aqua vitae against the cold; vinegar for the heat; remedies for their hurts.",
                    "Set what they're given in your rations (P)."]
        if self.key == "shipwright":
            allowance = trade_in(voyage.vessel, voyage.hull)
            return [voyage.sea.yard_talk,
                    f"For your {voyage.ship_name} as she floats, I'll allow {allowance:,} coins."
                    if allowance else "That raft? Keep it for firewood, friend."]
        if self.key == "inn" and self.section == "back":
            return [{"merchant": "Through the arch it's quieter. A merchant has the near table, his purse on it.",
                     "sailor": "Through the arch it's quieter. A sailor home from the sea has the near table.",
                     None: "Through the arch it's quieter. Alys is wiping down the near table; nobody sits there just "
                           "now."}.get(
                        self.guest(voyage), "Through the arch it's quieter. An old seadog has the near table."),
                    "They come and go all day: merchants and sailors, and of an evening, for an hour or two, one of "
                    "the old seadogs, who've a tale worth the hearing. Sit an hour and see who comes in.",
                    self.officers_word(voyage)]
        if self.key == "inn":
            waiting = voyage.inns.get(port, 0)
            return [f"Sit, eat. {waiting} sailors are looking for a berth tonight." if waiting
                    else "The yard's quiet tonight; every sailor in town has found a berth.",
                    f"Each signs for {voyage.signing_fee} coins and wants {voyage.weekly_pay} a week, paid Sunday at dawn"
                    f" ({voyage.days_to_payday} day{'s' * (voyage.days_to_payday > 1)} off).",
                    "Officers wanting a berth sit in the back room, through the arch."]
        if self.key == "guildhall":
            return self.guildhall_word(voyage)
        if self.key == "charthouse":
            return self.charthouse_word(voyage)
        if self.key == "chancery":
            return ["The clerks copy every letter that comes in from the courts of the world.",
                    f"For {NATION_RULES['report_price']} coins they'll read you how every realm's treasury "
                    "stands, what its customs take, its power, and the latest news of it."]
        return ["The house keeps your account in every port of the sea.",
                f"Shares pay out when a ship comes in. The house will lend you up to {voyage.credit_limit():,}.",
                "Or help the crown build the town a mill, a vineyard, a fishery: it remembers its friends."]

    @staticmethod
    def charthouse_word(voyage):
        """What the keeper of the chart house says, in the north, in Iberia and by the Red Sea."""
        style = voyage.sea.paintings(voyage.docked.name)[0]
        first = {"north": "Charts of every coast from here to the Sound, and the books the learned swear by.",
                 "south": "Cartas de marear, rutters of the Biscay shore, and books from Toledo and Salamanca.",
                 "mediterranean": "Portolan charts drawn in Majorca and Genoa, every harbour from here to Caffa.",
                 "levant": "Paper, copyists, and the books of the learned, bound in leather from Ta'if."}[style]
        if voyage.book:
            return [first, f"You already own {BOOK['title']}. There is little more I can teach your navigator."]
        if voyage.book_port() == voyage.docked.name:
            return [first, f"This year I have a copy of {BOOK['title']}, the learning of the winds and seasons.",
                    f"Only a navigator who knows the sea well (level {BOOK['study_level']}) can make sense of it."]
        return [first, f"No copy of {BOOK['title']} this year. Ask at the inns: a clerk somewhere will know."]

    @staticmethod
    def guildhall_word(voyage):
        """What the guildhall's clerk says: who posts work here, and what your name is worth with the realm."""
        port = voyage.docked.name
        nation = NATIONS[NATION_OF[port]]
        name = voyage.name_with(nation.key)
        levant = voyage.sea.look(port) == "levant"
        first = ("The brokers of the wakala match merchants' bales, the sultan's envoys and the harbour's errands "
                 "to ships." if levant else
                 "Merchants post their freight here, the guilds their orders, the crown its envoys, and the "
                 "harbour master his rescues.")
        if name <= contracts.RULES["shunned"]:
            return [first, f"Your name is mud with {nation.name}. No one here will trust you with a job."]
        record = voyage.job_record.get(nation.key, [0, 0])
        kept = f" You have kept {record[0]} and broken {record[1]} for its people." if any(record) else ""
        return [first, f"With {nation.name} your name is {contracts.standing_word(name)}.{kept}",
                "A job pays a share now and the rest when it's done. Late, it pays less; broken, you owe a forfeit."]

    @staticmethod
    def officers_word(voyage):
        """What the innkeeper says of the officers seeking a berth."""
        jobs = [person.job for _, person in voyage.recruits()]
        if not jobs:
            return "No officer seeks a berth here this week."
        listed = ", ".join(f"a {job}" for job in jobs[:-1]) + (" and " if len(jobs) > 1 else "") + f"a {jobs[-1]}"
        return f"At the back table, {listed} {'want' if len(jobs) > 1 else 'wants'} an officer's berth."

    def guest(self, voyage):
        # The clock can move the guest on before the player has finished reading.
        return self.conversation.guest if self.conversation else voyage.at_table(voyage.docked.name)

    def buy_round(self, voyage):
        guest = voyage.at_table(voyage.docked.name)
        lines = voyage.gossip()
        if lines is None:  # no one there or not enough coins
            return
        self.talk = (voyage.docked.name, [entry[2] for entry, _ in lines])
        if not lines and guest not in inn_dialogue.SEADOGS:
            return
        self.conversation = inn_dialogue.Conversation(guest, lines, voyage.seadog, voyage)
        voyage.seadog = None  # the back room takes over from the old tale card

    def dialogue_box(self):
        panel = self.rect()
        left = self.layout_left()
        top = panel.top + 238 + 4 * (PITCH - 2) + 10
        return pygame.Rect(left, top, panel.right - 60 - left, panel.bottom - 48 - top)

    def invitation(self, voyage, count, focus):
        return (self.view == "inn:back" and focus == 0 and count <= 4 and self.guest(voyage)
                and voyage.hold.coins >= GOSSIP_PRICE)

    def respond(self, action):
        if action == "read":
            talk = self.conversation
            if self.book and talk.current.entry:
                if talk.tale:
                    self.book.read([talk.current.entry])
                else:
                    self.book.read([page.entry for page in talk.pages], talk.index)
        elif action == "leave" or not self.conversation.move(-1 if action == "back" else 1):
            self.conversation = None

    def talk_tonight(self, voyage):
        """What the last round in this port brought you to hear, or nothing if you've bought none here."""
        port, told = self.talk
        return told if self.key == "inn" and port == voyage.docked.name else []

    def heard(self, voyage):
        """What the speech box tells under the keeper's words: in the inn, the talk over the round you stood;
        in the counting house, the house's letters; and anywhere, what you saw on the quay as you put in."""
        return [line for _, lines in self.bulletins(voyage) for line in lines]

    def bulletins(self, voyage):
        """The speech box's parts under the keeper's words, as (heading, lines newest first), leaving out the
        empty ones: the talk tonight or the house's letters, then what you saw on the quay."""
        parts = [("Tonight's talk", self.talk_tonight(voyage)[::-1]),
                 ("The house's letters", voyage.post[::-1] if self.key == "bank" else []),
                 ("On the quay", list(voyage.quay))]
        return [(heading, lines) for heading, lines in parts if lines]

    def draw_speech(self, canvas, speech, voyage, ventures):
        """The keeper's words, then each part of what you hear under its own heading, newest first, the latest
        line of all picked out on a lighter band with a red mark. What doesn't fit points to the ledger.
        Returns how far down the box the words reach."""
        fonts = self.fonts
        inner = speech.width - 32
        x, y = speech.x + 16, speech.y + 14
        bottom = speech.bottom - 10
        step = fonts["italic"].get_linesize() - 2
        bulletins = [] if self.view == "inn:back" else self.bulletins(voyage)

        def need(line):  # the room a heading and one line of what you hear take
            return 40 + len(wrap(fonts["italic"], line, inner - 18)) * step + 8

        # The keeper's first words always; the rest only while they leave room for the latest line of each part
        # of what you hear.
        keep = sum(need(lines[0]) for _, lines in bulletins) + (24 if bulletins else 0)
        for index, line in enumerate(self.greeting(voyage, ventures)):
            font = fonts["small"] if index == 0 else fonts["italic"]
            parts = wrap(font, line, inner)
            if index and y + len(parts) * (font.get_linesize() - 2) > bottom - keep:
                break
            for part in parts:
                if y + font.get_linesize() > bottom:
                    return y
                text(canvas, font, part, (x, y), INK if index == 0 else INK_SOFT)
                y += font.get_linesize() - 2
            y += 4
        latest, left_out = True, 0
        for heading, lines in bulletins:
            if y + need(lines[0]) > bottom - 24:
                left_out += len(lines)
                continue
            y += 6
            pygame.draw.line(canvas, PARCHMENT_EDGE, (x, y), (speech.right - 16, y), 2)
            text(canvas, fonts["tiny"], heading.upper(), (x, y + 6), RUBRIC)
            y += 34
            for count, line in enumerate(lines):
                parts = wrap(fonts["italic"], line, inner - 18)
                height = len(parts) * (fonts["italic"].get_linesize() - 2)
                if y + height > bottom - 24:  # room kept for the line that points to the ledger
                    left_out += len(lines) - count
                    break
                if latest:
                    band = pygame.Rect(x - 8, y - 4, inner + 16, height + 8)
                    pygame.draw.rect(canvas, PARCHMENT, band, border_radius=3)
                    pygame.draw.rect(canvas, RUBRIC, (band.x, band.y, 5, band.height))
                else:
                    pygame.draw.rect(canvas, INK_FAINT, (x, y + 12, 6, 6))
                for part in parts:
                    text(canvas, fonts["italic"], part, (x + 18, y), INK if latest else INK_SOFT)
                    y += fonts["italic"].get_linesize() - 2
                y += 8
                latest = False
        if left_out:
            text(canvas, fonts["tiny"], f"{left_out} more in the ledger's News (L)", (x, bottom - 22), INK_FAINT)
        return y

    def summary(self, voyage, ventures, focus, rows):
        """The line under the table: a quote, or what the chosen row means."""
        key = self.key
        focus = self.whole_index(voyage, ventures, focus)
        quantity, label = self.lot_sizes[self.lot] if self.lot_sizes else (None, "")
        if key == "market":
            offered = list(voyage.on_offer(voyage.docked.name).items())
            if focus >= len(offered):
                return ""
            product, listing = offered[focus]
            walk = voyage.price_walk(product)
            tax = voyage.customs(voyage.docked.name)
            units, cost = voyage.hold.quote(product, listing, quantity, buying=True, walk=walk, tax=tax,
                                            discount=voyage.discount(voyage.docked.name, product))
            name = product.name.lower()
            size = "all you can" if quantity is None else str(quantity)
            parts = [f"Buy {size} {name}: {units} for {cost:,} coins" if units else f"Buy {size} {name}: none to be had"]
            if product in WARES:
                units, gain = voyage.hold.quote(product, listing, quantity, buying=False, walk=walk, tax=tax)
                parts.append(f"sell: {units} for {gain:,} coins" if units else "sell: nothing aboard")
            return "  ·  ".join(parts)
        if self.view == "chandler:ledgers":
            return "Buy a ledger once. You can change back to any binding you own at any chandler."
        if key == "chandler":
            store = STORES[self.chandler_keys(voyage)[focus]]
            if store["against"] == "hurt":
                return (f"Used at sea when the crew's health falls below {store['below']}: each restores "
                        f"{store['heals']}. Not cargo: kept in the ship's stores.")
            return (f"Given at sea while the {store['against']} bites, at the ration you set (P). A full ration "
                    f"{easing(store['eases'], store['against'])}, and one lasts you alone {store['lasts']} hours.")
        if key == "shipwright":
            offered = voyage.shipwright()
            if focus < len(offered):
                vessel = offered[focus]
                return f"{vessel.name}: {vessel.blurb} Stores for {vessel.stores} of each provision."
            if focus == len(offered):
                return f"Repairs at sea take {voyage.repair_lumber} lumber in {voyage.vessel.with_article}."
            if focus == len(offered) + 4:
                return f"Cannonballs cost {CANNONBALL_PRICE} coins each. You have {voyage.cannonballs} aboard."
            if focus == len(offered) + 1:
                return "The yard's price rises with the damage and the size of the ship."
            if focus == len(offered) + 3:
                return (f"Shade on deck {easing(AWNING['eases'], 'heat')} at sea. It goes with "
                        "the ship when you trade her in." if voyage.vessel is not RAFT else
                        "A raft has no deck to rig an awning over.")
            nation = NATIONS[NATION_OF[voyage.docked.name]]
            rate = voyage.crowns[nation.key].customs
            if voyage.vessel is RAFT:
                return "Only a ship can be registered. Under a flag, that nation's ports charge you its own customs."
            return (f"Under the {nation.adjective} flag, {nation.adjective} ports take {rate:.0%} of your trade, "
                    f"not the {rate * ALIEN:.0%} a foreigner pays.")
        if key == "inn":
            if focus == 0:
                vessel = voyage.vessel
                if not vessel.crew_max:
                    return "A raft has no room for a crew. Buy a ship at the shipwright first."
                return (f"A {vessel.name.lower()} sails best with {vessel.crew_min} to {vessel.crew_max} hands. "
                        f"Each four sailors eat and drink as much as you do.")
            if focus == 1:
                return {"merchant": "Stand the merchant a cup of wine and he'll tell you what another port is paying.",
                        "sailor": "Stand the sailor an ale and he'll tell you of the sea round here.",
                        None: "Nobody sits at the near table just now. Wait an hour and see who comes in."}.get(
                    voyage.at_table(voyage.docked.name),
                    "Stand the old seadog a cup and he may tell you one of his tales, the best talk in the house. "
                    "One a visit.")
            if focus == 2:
                lodging = voyage.lodging()
                rest = ("sleeps off every ache" if lodging["rest"] >= 1
                        else f"sleeps off {lodging['rest']:.0%} of its weariness")
                cheer = f", and {lodging['cheer']} lifts their spirits" if lodging["morale"] else ""
                return (f"{lodging['room']} for you and hammocks for your hands, till {PORT_TIME['dawn']:02}:00: "
                        f"the crew {rest}{cheer}. Richer towns keep better inns, at a price. "
                        f"Business in port takes time too, but looking about takes none.")
            if focus == 3:
                if not voyage.owed:
                    return "Your crew is owed nothing. Wages left unpaid keep their heart from coming back."
                return (f"You owe the crew {voyage.owed:,} coins in wages. Pay them with "
                        f"{MORALE['amends_interest']:.0%} for the wait and their heart can come back again; pay "
                        f"{MORALE['amends_generous']:.0%} more and they take heart at once.")
            people = self.inn_people(voyage)
            if focus - 4 >= len(people):
                return ""
            kind, person, _ = people[focus - 4]
            skills = ", ".join(f"{SKILL_INFO[skill]['name']} {level}" for skill, level in person.strongest())
            knows = f"{skills}." if skills else "No skill yet: a learner, who learns from all the work aboard."
            if kind == "aboard":
                return f"{person.name}, your {person.job}: {knows} Paid {person.wage} coins at dawn."
            if not voyage.vessel.officers:
                return f"{person.name} wants an officer's berth, and a raft has none. Buy a ship first."
            if len(voyage.officers) >= voyage.vessel.officers:
                return f"{person.name}, {person.job}: {knows} Your {voyage.ship_name} has no officer's berth free."
            return f"{person.name}, {person.job}: {knows} Whoever knows a skill best aboard does that work."
        if key == "guildhall":
            jobs = self.guildhall_jobs(voyage)
            if focus >= len(jobs):
                return "Come back next week, when the guildhall posts new work."
            kind, job = jobs[focus]
            if kind == "posted":
                blocker = voyage.job_blocker(job)
                return (f"{job.terms()} {job.days} days; pays {job.fee:,}, {job.advance:,} of it now. "
                        f"Broken, it costs you {job.advance + job.forfeit:,}." + (f" {blocker}" if blocker else ""))
            late, left = job.late(voyage.day), job.days_left(voyage.day)
            when = (f"{late} day{'s' * (late != 1)} late" if late else "Due today" if left == 1
                    else f"{left} days left")
            return (f"{job.terms(True)} {when}; pays {job.pay(voyage.day):,} more "
                    f"if done today. Given up, it costs you {job.advance + job.forfeit:,}.")
        if key == "charthouse" and charthouse_ui.catalogue(voyage)[focus].volume == "rutter":
            return (f"{RUTTER['title']}, {RUTTER['glossator']}: the tides, the races of Alderney, Portland and the "
                    f"Raz, and the spring fogs. It marks races on deck, and races and shoals on the chart table.")
        if key == "charthouse":
            reader = voyage.forecaster()
            if reader:
                who = "You have" if reader.captain else f"{reader.name} has"
                return f"{who} read {BOOK['title']}, and can read the coming winter truly from the signs."
            if voyage.book:
                student = voyage.student()
                done = min(100, round(100 * voyage.studied / (BOOK["study_days"] * 24)))
                if student is None:
                    return f"Only a navigator of level {BOOK['study_level']} can make sense of {BOOK['title']}."
                return f"{'You are' if student.captain else student.name + ' is'} {done}% through {BOOK['title']}."
            return (f"{BOOK['title']}, the learning of the winds, rain and seasons. A navigator of level "
                    f"{BOOK['study_level']} studies it in {BOOK['study_days']} days and reads the coming "
                    f"winter truly. One copy is for sale each year, at one chart house.")
        if key == "chancery":
            report = voyage.report
            if report is None:
                return "Buy the report to read every realm's treasury, customs and news."
            entry = next((entry for entry in report["nations"] if entry[0] == self.ledger_focus), None)
            if entry is None:
                return f"The report as it stood on day {report['day'] + 1}, bought in {report['port']}. Point at a realm for its news."
            nation = NATIONS[entry[0]]
            strife = entry[7] if len(entry) > 7 else ""
            news = entry[6] or "no news of note."
            if len(entry) > 8:
                news += f" Power {entry[8]:,.1f}" + (f": its garrisons hold {entry[9]:,} soldiers." if len(entry) > 9 else ".")
            return f"{nation.called}, {strife}: {news}" if strife else f"{nation.called}: {news}"
        if self.section == "industry":
            listed = self.industry_list(voyage)
            if focus >= len(listed):
                return ("Begin an industry where the town's ground can take one that makes a good its market sells. "
                        f"Up to {INDUSTRY_RULES['most']} can be under way or standing in one port.")
            kind, industry, product, entry = listed[focus]
            realm = NATIONS[NATION_OF[voyage.docked.name]]
            most = INDUSTRY_RULES["discount"]
            days = voyage.build_days(industry)
            if kind == "new":
                return (f"Begin a {industry.name.lower()} for {realm.name} with a lot of your coins; the merchants of "
                        f"{voyage.docked.name} put in theirs each day. Paid for, it takes {days} days to build.")
            if entry[4] is None:
                return (f"It is {realm.name}'s. Your coins win its favour now, and once it stands, up to {most:.0%} off "
                        f"its {product.called} here, by your share of its price. You have put in {entry[3]:,}.")
            if voyage.standing(entry):
                return (f"{realm.called}'s {industry.name.lower()} stands. You put in {entry[3]:,} of its "
                        f"{voyage.industry_price(industry):,}, and {product.called} here is "
                        f"{voyage.discount(voyage.docked.name, product):.0%} cheaper to you for good.")
            return (f"{realm.called}'s {industry.name.lower()} is building, {entry[4] - voyage.day} days more. You "
                    f"put in {entry[3]:,} of its {voyage.industry_price(industry):,}: once it stands, "
                    f"{product.called} here is cheaper to you by that share of the most.")
        if self.section == "warehouse":
            due, room = voyage.rent_due(), voyage.warehouse_room()
            rent = f" {due} coins of rent owed, paid when you take anything out." if due else ""
            return (f"{WAREHOUSE['rent'] * 7:g} coins a bale a week; {room} of {WAREHOUSE['room']} bales of room "
                    f"left.{rent}")
        if self.section == "shares":
            if focus >= len(ventures):
                return "Each sea's merchant ships sell shares at its counting houses."
            venture = ventures[focus]
            return (f"The {venture.name} belongs to {venture.owner}. A share is valued at {venture.value:.0f}; "
                    f"70% of each passage's profit is paid out.")
        if focus == 2:
            return "What the industries you have funded, in every port, pay into your deposit each dawn."
        if focus < 2:
            return ("Deposits grow every dawn, wherever you are, at the rate of the flag you fly. "
                    "A crown moves its rates at most once a month." if focus == 0 else
                    "Debts grow every dawn at your flag's rate. Let one run far past your limit and the house "
                    "takes your deposits and shares.")
        return ""

    # --- input
    def act(self, voyage, ventures, index, which, every=False):
        """Do the business of a row's button; what changes hands takes its time ([port_time])."""
        before, bales = self.business(voyage), self.bales(voyage)
        self.do(voyage, ventures, index, which, every)
        if self.business(voyage) != before and not voyage.sleeping:
            hours = PORT_TIME.get(self.key, 0.0)
            if self.key == "market" or self.view == "bank:warehouse":  # a haul: longer for more, not in step
                hours += PORT_TIME["bales"] * sqrt(abs(self.bales(voyage) - bales))
            voyage.spend(hours)

    @staticmethod
    def bales(voyage):
        """Everything in the hold and the stores, counted in bales and casks."""
        return sum(voyage.hold.wares.values()) + sum(voyage.hold.supplies.values())

    @staticmethod
    def business(voyage):
        """What business in port changes: coins, hands, officers, the hull, jobs and the ship herself."""
        return (voyage.hold.coins, voyage.crew, len(voyage.officers), voyage.hull, voyage.lumber, len(voyage.jobs),
                voyage.vessel.key, voyage.account.deposit, voyage.account.debt, PortScreen.bales(voyage))

    def do(self, voyage, ventures, index, which, every=False):
        key = self.view
        if key == "market:rates":  # the ledger only reads
            return
        quantity = None if every else lot_quantity(key, self.lot, key == "bank:shares")
        if self.key in SPLIT:
            key, index = self.key, self.whole_index(voyage, ventures, index)
        if key == "market":
            sold = list(voyage.on_offer(voyage.docked.name))
            if index < len(sold):
                voyage.trade(sold[index], which == 0, quantity)
        elif key == "shipwright":
            offered = voyage.shipwright()
            if which:
                return
            if index < len(offered):
                voyage.buy_vessel(offered[index])
            elif index == len(offered):
                voyage.buy_lumber(quantity)
            elif index == len(offered) + 1:
                voyage.yard_repair()
            elif index == len(offered) + 2:
                voyage.register()
            elif index == len(offered) + 3:
                voyage.buy_awning()
            elif index == len(offered) + 4:
                voyage.buy_cannonballs(quantity)
        elif key == "chandler:ledgers":
            if not which:
                voyage.bind_book("ledger", tuple(BINDINGS["ledger"])[index])
        elif key == "chandler:stores":
            keys = self.chandler_keys(voyage)
            if index < len(keys) and not which:
                voyage.buy_store(keys[index], quantity)
        elif key == "inn":
            if index == 0:
                (voyage.dismiss if which else voyage.hire)(quantity)
            elif index == 1:
                voyage.wait_at_inn() if which else self.buy_round(voyage)
            elif index == 2 and not which:
                voyage.sleep_at_inn()
            elif index == 3:
                voyage.make_amends(generous=bool(which))
            elif index >= 4:
                people = self.inn_people(voyage)
                if index - 4 < len(people):
                    kind, person, recruit = people[index - 4]
                    if kind == "aboard" and which:
                        voyage.dismiss_officer(person)
                    elif kind == "waiting" and not which:
                        voyage.hire_officer(recruit)
        elif key == "chancery":
            if index == 0 and not which:
                voyage.buy_report()
        elif key == "charthouse":
            volume = charthouse_ui.catalogue(voyage)[index].volume
            if getattr(voyage, volume):
                voyage.bind_book(volume, tuple(BINDINGS[volume])[which])
            elif not which:
                getattr(voyage, "buy_" + volume)()
            self.edition = None
        elif key == "guildhall":
            jobs = self.guildhall_jobs(voyage)
            if index < len(jobs):
                kind, job = jobs[index]
                if kind == "posted" and not which:
                    voyage.take_job(job)
                elif kind == "hand" and which:
                    voyage.give_up_job(job)
                elif kind == "hand":
                    voyage.deliver(job)
        elif key == "bank:account":
            if index == 0:
                (voyage.withdraw if which else voyage.deposit)(quantity)
            elif index == 1:
                (voyage.repay if which else voyage.borrow)(quantity)
        elif key == "bank:industry":
            listed = self.industry_list(voyage)
            if index < len(listed) and not which:
                kind, industry = listed[index][:2]
                if kind == "new":  # a lot toward it to begin; All pays for the whole of it
                    voyage.invest(industry, voyage.industry_price(industry) if quantity is None else quantity)
                else:
                    voyage.add_to_industry(index, quantity)
        elif key == "bank:warehouse":
            listed = self.warehouse_wares(voyage)
            if index < len(listed):
                (voyage.take if which else voyage.store)(listed[index], quantity)
        elif key == "bank:shares":
            if index < len(ventures):
                (voyage.sell_shares if which else voyage.buy_shares)(ventures[index], quantity)

    def switch(self, step):
        self.conversation = None
        self.tab = (self.tab + step) % len(self.tabs)
        self.lot = max(0, min(self.lot, len(self.lot_sizes) - 1))

    def handle_key(self, event, voyage, ventures):
        """Returns True when the key was the port screen's to handle."""
        self.visit(voyage)
        count = len(self.rows(voyage, ventures))
        if self.conversation and event.key not in (pygame.K_TAB, pygame.K_RIGHT, pygame.K_LEFT,
                                                   pygame.K_LEFTBRACKET, pygame.K_RIGHTBRACKET):
            action = {pygame.K_1: "next", pygame.K_RETURN: "next", pygame.K_KP_ENTER: "next",
                      pygame.K_SPACE: "next", pygame.K_2: "back",
                      pygame.K_BACKSPACE: "back", pygame.K_l: "read", pygame.K_ESCAPE: "leave"}.get(event.key)
            if action:
                self.respond(action)
            return True
        if self.key == "charthouse" and charthouse_ui.handle_key(self, voyage, event.key):
            return True
        if event.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.switch(1 if event.key == pygame.K_RIGHT else -1)
        elif event.key == pygame.K_TAB:
            self.switch(-1 if event.mod & pygame.KMOD_SHIFT else 1)
        elif event.key in (pygame.K_UP, pygame.K_DOWN):
            step = 1 if event.key == pygame.K_DOWN else -1
            self.selected[self.view] = (self.selected[self.view] + step) % count
        elif event.key in (pygame.K_PAGEUP, pygame.K_PAGEDOWN) and self.key != "market":
            self.turn_page(voyage, ventures, 1 if event.key == pygame.K_PAGEDOWN else -1)
        elif event.key in (pygame.K_b, pygame.K_s):
            self.act(voyage, ventures, min(self.selected[self.view], count - 1), int(event.key == pygame.K_s),
                     bool(event.mod & pygame.KMOD_SHIFT))
        elif event.key in (pygame.K_LEFTBRACKET, pygame.K_RIGHTBRACKET) and self.key in SECTIONS:
            self.switch_section(1 if event.key == pygame.K_RIGHTBRACKET else -1)
        elif event.key in (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4):
            self.lot = min((pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4).index(event.key),
                           max(0, len(self.lot_sizes) - 1))
        else:
            return False
        return True

    def handle_click(self, position, every, voyage, ventures):
        self.visit(voyage)
        _, close, tabs, rows, lots = self.layout()
        if close.collidepoint(position):
            self.conversation = None
            self.open = False
            return
        for index, tab in enumerate(tabs):
            if tab.collidepoint(position):
                self.switch(index - self.tab)
                return
        for index, chip in enumerate(self.section_rects()):
            if chip.collidepoint(position):
                self.switch_section(index - self.sections[self.key])
                return
        if self.key == "market":
            market_ui.handle_click(self, position, every, voyage, ventures)
            return
        if self.key == "charthouse":
            charthouse_ui.handle_click(self, voyage, position)
            return
        if self.go_through(position, voyage):
            return
        if self.view == "inn:back":
            if self.conversation or self.invitation(voyage, len(self.members(voyage, ventures)), self.selected[self.view]):
                for rect, action, _ in inn_dialogue.choices(self.dialogue_box(), self.conversation, self.fonts):
                    if rect.collidepoint(position):
                        if action == "buy":
                            self.act(voyage, ventures, 0, 0)
                        else:
                            self.respond(action)
                        return
            if self.conversation:
                return
        if self.key == "chancery" and self.report_pager:
            back, ahead = self.report_pager
            if back.collidepoint(position) or ahead.collidepoint(position):
                self.report_page = max(0, self.report_page + (1 if ahead.collidepoint(position) else -1))
                return
        for index, chip in enumerate(lots[:len(self.lot_sizes)]):
            if chip.collidepoint(position):
                self.lot = index
                return
        listed = self.rows(voyage, ventures)
        back, _, ahead = self.pager_rects()
        if self.page(len(listed))[1] > 1 and (back.collidepoint(position) or ahead.collidepoint(position)):
            self.turn_page(voyage, ventures, 1 if ahead.collidepoint(position) else -1)
            return
        first = self.page(len(listed))[0] * ROWS
        for index, (row, _) in enumerate(zip(rows, listed[first:]), first):
            if row.collidepoint(position):
                self.selected[self.view] = index
                for which, button in enumerate(self.buttons(row)):
                    if button.collidepoint(position):
                        self.act(voyage, ventures, index, which, every)

    def painting_name(self, voyage, port):
        """The file of the painting beside the open tab, or None where the scene is drawn. The inn's back room
        shows who sits at its table now: the Mediterranean's in the ports that hang its paintings, the north's
        everywhere else."""
        if self.key == "inn" and self.section == "back":
            who = self.guest(voyage)
            rooms = [BACK_ROOM_LOOKS[look] for look in voyage.sea.paintings(port) if look in BACK_ROOM_LOOKS]
            return next((name for name in (room[who] for room in rooms + [BACK_ROOMS])
                         if (PAINTINGS / name).is_file()), BACK_ROOMS["sailor"])
        looks, level = voyage.sea.paintings(port), voyage.level(port)
        if self.key == "bank" and self.section == "warehouse":
            stock = warehouse_stock(voyage, port)
            return next((name for name in (f"warehouse-{look}-{stock}.png" for look in looks)
                         if (PAINTINGS / name).is_file()), f"warehouse-{looks[-1]}-{stock}.png")
        return painted(self.key, looks, level)

    def back_room(self, name):  # a section's own painting (the back room, the warehouse), loaded once
        if ("inn", "back", name) not in self.scenes:
            self.scenes["inn", "back", name] = pygame.image.load(PAINTINGS / name)
        return self.scenes["inn", "back", name]

    def go_through(self, position, voyage):
        """A click on a door in the painting (DOORS) opens the room behind it. Returns whether it did."""
        door = DOORS.get(self.painting_name(voyage, voyage.docked.name))
        if door is None or not self.door_rect(door[0]).collidepoint(position):
            return False
        self.switch_section([key for key, _ in SECTIONS[self.key]].index(door[1]) - self.sections[self.key])
        return True

    # --- drawing
    def scene(self, key, port, style="levant", banners=(), level=None, name=None):
        """The painted scene for a tab. The chancery is a counting house's room hung with the banners of the
        realms its letters come from: banners, nation keys. level, the town's prosperity, picks a painting
        made for towns of that standing where there is one; name, the painting chosen for the port (painting_name)."""
        name = name or painted(key, (style,), level)
        if (key, port, name) not in self.scenes:
            self.scenes[key, port, name] = self.painted_or_drawn(key, port, style, banners, name)
        return self.scenes[key, port, name]

    def painted_or_drawn(self, key, port, style, banners, name):
        painting = PAINTINGS / (name or "-")
        if painting.is_file():  # drawn three times larger with no smoothing, so it keeps the game's grid
            image = pygame.image.load(painting)
            return image if image.get_size() == SCENE_SIZE else pygame.transform.scale(image, SCENE_SIZE)
        if key == "chancery":
            image = SCENES[style]["bank"](SCENE_SIZE, port).copy()
            pygame.draw.rect(image, WOOD_DARK, (12, 18, SCENE_SIZE[0] - 24, 6))
            gap = (SCENE_SIZE[0] - 24) / max(1, len(banners))
            for index, nation in enumerate(banners):
                flag = pygame.transform.rotate(flag_image(NATIONS[nation], 4), -90)
                x = round(12 + gap * (index + 0.5) - flag.get_width() / 2)
                image.blit(flag, (x, 24))
                pygame.draw.rect(image, INK, (x - 2, 22, flag.get_width() + 4, flag.get_height() + 4), 2)
            return image
        if key == "guildhall":
            return self.notice_board(SCENES[style]["bank"](SCENE_SIZE, port).copy())
        if key == "charthouse":
            return self.chart_room(SCENES[style]["bank"](SCENE_SIZE, port).copy(), style)
        return SCENES[style][key](SCENE_SIZE, port)

    @staticmethod
    def chart_room(image, style):
        """The fallback chart house: the counting room's shelves of books, with a sea chart
        spread over the table under a compass rose's rhumb lines, and a basket of rolled charts on the floor."""
        table = pygame.Rect(40, 380, 340, 52) if style != "levant" else pygame.Rect(150, 372, 200, 40)
        chart = table.inflate(-24, -10)
        sheet = pygame.Surface(chart.size)
        sheet.fill(PARCHMENT)
        centre = (chart.width * 2 // 3, chart.height // 2)
        for spoke in range(16):  # the rhumb lines, every second one in red as on a portolan
            end = Vector2(chart.width, 0).rotate(spoke * 22.5) + centre
            pygame.draw.line(sheet, RUBRIC if spoke % 2 else INK_FAINT, centre, end, 1)
        image.blit(sheet, chart)
        pygame.draw.rect(image, PARCHMENT_EDGE, chart.inflate(6, 6), 3)
        rose = (chart.x + centre[0], chart.y + centre[1])
        coast = [(chart.x + 6, chart.y + 4)]
        for step in range(1, 9):  # a ragged coast down the sheet's left
            coast.append((chart.x + 12 + (step * 37) % 23 + step * 6, chart.y + 4 + step * (chart.height - 8) // 8))
        pygame.draw.lines(image, INK, False, coast, 2)
        pygame.draw.circle(image, RUBRIC, rose, 5)
        pygame.draw.circle(image, INK, rose, 5, 1)
        basket = pygame.Rect(SCENE_SIZE[0] - 140, 476, 96, 70) if style != "levant" else pygame.Rect(40, 450, 84, 62)
        for index in range(5):  # rolled charts standing in the basket
            x = basket.x + 10 + index * (basket.width - 20) // 4
            roll = pygame.Rect(x - 7, basket.y - 34 - (index * 13) % 20, 14, 60)
            pygame.draw.rect(image, PARCHMENT_SHADE if index % 2 else PARCHMENT, roll)
            pygame.draw.rect(image, PARCHMENT_EDGE, roll, 2)
            pygame.draw.line(image, RUBRIC, (roll.x, roll.y + 14), (roll.right - 1, roll.y + 14), 3)
        pygame.draw.rect(image, WOOD_DARK, basket)
        for y in range(basket.y + 8, basket.bottom, 12):
            pygame.draw.line(image, WOOD, (basket.x + 4, y), (basket.right - 5, y), 3)
        pygame.draw.rect(image, INK, basket, 2)
        return image

    @staticmethod
    def notice_board(image):
        """The guildhall: a counting room with a board of posted jobs on its wall, papers pinned askew."""
        board = pygame.Rect(SCENE_SIZE[0] - 188, 40, 160, 132)
        pygame.draw.rect(image, WOOD_DARK, board.inflate(12, 12))
        pygame.draw.rect(image, WOOD, board)
        papers = ((10, 10, 42, 52), (60, 6, 38, 46), (106, 14, 44, 40), (16, 70, 46, 50), (70, 60, 40, 56),
                  (114, 64, 36, 44))
        for x, y, width, height in papers:
            paper = pygame.Rect(board.x + x, board.y + y, width, height)
            pygame.draw.rect(image, PARCHMENT, paper)
            pygame.draw.rect(image, INK_SOFT, paper, 2)
            for line in range(paper.y + 10, paper.bottom - 6, 8):
                pygame.draw.line(image, INK_FAINT, (paper.x + 6, line), (paper.right - 6, line), 2)
            pygame.draw.rect(image, RUBRIC, (paper.centerx - 3, paper.y - 2, 6, 6))  # the seal or pin
        return image

    def draw(self, canvas, voyage, ventures, cursor):
        fonts, desk = self.fonts, self.desk
        canvas.blit(self.panel_art, (15, 90))
        self.visit(voyage)
        panel, close, tabs, row_rects, lots = self.layout()
        port = voyage.docked.name

        for index, (rect, (_, name)) in enumerate(zip(tabs, self.tabs)):
            chosen = index == self.tab
            if chosen:
                canvas.blit(pygame.transform.smoothscale(desk_art.image("tab.webp"), rect.size), rect)
                pygame.draw.rect(canvas, desk_art.BRONZE, rect, 3)
            tint = RUBRIC if chosen else desk_art.GOLD if rect.collidepoint(cursor) else desk_art.CREAM
            desk_art.fitted(canvas, fonts["body"], name, rect.center, rect.w - 18, tint, "center")
        text(canvas, fonts["body"], "Leave", close.center,
             desk_art.GOLD if close.collidepoint(cursor) else desk_art.CREAM, "center")

        scene = self.scene_rect
        banners = tuple(dict.fromkeys(place.nation for place in voyage.sea.ports))
        look, level = voyage.sea.look(port), voyage.level(port)
        name = self.painting_name(voyage, port)
        if (self.key == "inn" and self.section == "back") or (self.key == "bank" and self.section == "warehouse"):
            painting = self.back_room(name)
        else:
            painting = self.scene(self.key, port, look, banners, level, name)
        life = scene_life.LIVES.get(name)
        if life:
            still = painting
            painting = still.copy()
            life(painting, painting.get_rect(), pygame.time.get_ticks() // 100, still)
        canvas.blit(pygame.transform.smoothscale(painting, scene.size), scene)
        desk_art.corners(canvas, scene.inflate(18, 18))
        door = DOORS.get(name)
        if door and self.door_rect(door[0]).collidepoint(cursor):
            where = self.door_rect(door[0])
            label = dict(SECTIONS[self.key])[door[1]]
            width = fonts["small"].size(label)[0] + 20
            tag = pygame.Rect(where.centerx - width // 2, where.bottom - 38, width, 30).clamp(scene)
            pygame.draw.rect(canvas, PARCHMENT, tag, border_radius=3)
            pygame.draw.rect(canvas, INK, tag, 2, border_radius=3)
            text(canvas, fonts["small"], label, tag.center, INK, "center")
        speech = pygame.Rect(63, 998, 570, 142 if self.key == "shipwright" else 308)
        said = self.draw_speech(canvas, speech, voyage, ventures)
        left = row_rects[0].x
        text(canvas, fonts["heading"], f"{port}   ·   {voyage.sea.name}", (left, 246), RUBRIC, "midleft")
        title = "The shipwright" if self.key == "shipwright" else self.title(voyage).removesuffix(" of")
        box = desk_art.fitted(canvas, fonts["market_title"], title, (left - 3, 300), 680, INK)
        self.draw_nation(canvas, voyage, (box.right + 42, 275))
        if self.key == "charthouse":
            charthouse_ui.draw(self, canvas, voyage, cursor)
            return
        if self.lot_sizes and self.key != "market":  # the market's lots are in its panel
            text(canvas, fonts["small"], "Lot", (lots[0].x - 16, lots[0].centery), INK_SOFT, "midright")
        for index, (chip, (_, label)) in enumerate(zip(lots, self.lot_sizes if self.key != "market" else ())):
            chosen = index == self.lot
            fill = RUBRIC if chosen else BRASS_LIGHT if chip.collidepoint(cursor) else PARCHMENT
            pygame.draw.rect(canvas, fill, chip, border_radius=3)
            pygame.draw.rect(canvas, INK, chip, 3, border_radius=3)
            text(canvas, fonts["bold"], label, chip.center, PARCHMENT if chosen else INK, "center")

        for index, (chip, (_, label)) in enumerate(zip(self.section_rects(), SECTIONS.get(self.key, ()))):
            chosen = index == self.sections[self.key]
            tint = RUBRIC if chosen or chip.collidepoint(cursor) else INK_SOFT
            text(canvas, fonts["bold"] if chosen else fonts["body"], label, chip.center, tint, "center")
            if chosen:
                canvas.fill(RUBRIC, (chip.x + 4, chip.bottom - 3, chip.w - 8, 3))
        if self.key == "market":
            market_ui.draw(self, canvas, voyage, ventures, cursor)
            self.draw_footer(canvas, voyage, panel, left, market_ui.TABLE_WIDTH)
            return
        for offset, title in self.headers():
            text(canvas, fonts["small"], title, (left + offset, row_rects[0].y - 38), INK_SOFT)
        rows = self.rows(voyage, ventures)
        selected = min(self.selected[self.view], len(rows) - 1)
        self.selected[self.view] = selected
        focus = selected
        first = self.page(len(rows))[0] * ROWS
        if self.conversation and self.view == "inn:back":
            row_rects = row_rects[:4]  # the lower berths return when the story ends
        for index, (row, rect) in enumerate(zip(rows[first:], row_rects), first):
            if rect.collidepoint(cursor):
                focus = index
            if index == selected:
                pygame.draw.rect(canvas, (213, 192, 151), rect, border_radius=3)
                pygame.draw.rect(canvas, RUBRIC, (rect.x - 18, rect.y + 15, 9, rect.height - 30))
            pygame.draw.line(canvas, PARCHMENT_EDGE, (rect.x, rect.bottom + 5), (rect.right, rect.bottom + 5), 2)
            if row.icon:
                icon = desk.large_icons.get(row.icon) or desk.icons[row.icon]
                canvas.blit(icon, icon.get_rect(midleft=(rect.x + 18 + min(0, 30 - icon.get_width()) // 2, rect.centery)))
            name_font = fonts["bold"] if fonts["bold"].size(row.name)[0] < 172 else fonts["small"]
            text(canvas, name_font, row.name, (rect.x + 70, rect.centery), INK, "midleft")
            for offset, value, font, colour in row.cells:
                text(canvas, font, value, (rect.x + offset, rect.centery), colour, "midleft")
            for button, area in zip(row.buttons, self.buttons(rect)):
                if button is not None:
                    if self.conversation and self.view == "inn:back":
                        button = Button(button.label, False, button.coins)
                    self.button(canvas, area, button, cursor)
            if row.note:
                text(canvas, fonts["italic"], row.note, (rect.x + BUTTON_X[1] + 8, rect.centery), INK_FAINT, "midleft")
            if row.yours:
                text(canvas, fonts["bold"], row.yours, (rect.x + 1070, rect.centery), INK, "midleft")

        if self.view == "inn:back" and (self.conversation or (focus == 0 and self.invitation(voyage, len(rows), selected))):
            inn_dialogue.draw(canvas, self.dialogue_box(), fonts, self.guest(voyage), self.conversation,
                              cursor, voyage.hold.coins)
            return
        if self.key == "shipwright":
            outer = pygame.Rect(74, said + 11, 552, 1305 - said - 11)
            canvas.blit(pygame.transform.smoothscale(desk_art.image("portrait.webp"), outer.size), outer)
            self.draw_ship(canvas, voyage, self.whole_index(voyage, ventures, focus), outer.inflate(-30, -30))
            desk_art.corners(canvas, outer)
        if self.view == "chandler:ledgers":
            self.draw_covers(canvas, voyage, row_rects[4], "ledger", focus)
        y = row_rects[-1].bottom + 30
        if self.key == "chancery":
            y = self.draw_report(canvas, voyage, row_rects, cursor, self.report_bottom(panel)) or y
        self.draw_pager(canvas, len(rows), cursor)
        for line in wrap(fonts["bold"], self.summary(voyage, ventures, focus, rows), row_rects[0].width)[:2]:
            text(canvas, fonts["bold"], line, (left + 4, y), INK)
            y += fonts["bold"].get_linesize() - 2
        self.draw_footer(canvas, voyage, panel, left)

    def draw_covers(self, canvas, voyage, row, volume, focus=None):
        editions = BINDINGS[volume]
        for index, (key, edition) in enumerate(editions.items()):
            art = book_art.cover(key)
            x = row.centerx + (2 * index + 1 - len(editions)) * 144
            rect = art.get_rect(midtop=(x, row.y + 24))
            active = (volume == "ledger" or getattr(voyage, volume)) and voyage.binding(volume) == key
            colour = RUBRIC if index == focus or (focus is None and active) else INK_SOFT
            pygame.draw.rect(canvas, colour, rect.inflate(12, 12), 4, border_radius=4)
            canvas.blit(art, rect)
            text(canvas, self.fonts["bold"], edition["name"], (x, rect.bottom + 14), colour, "midtop")

    def draw_footer(self, canvas, voyage, panel, left, width=None):
        """One quiet line at the foot: the town, and the flag you fly (your purse and account are in the title
        bar). In the market it shares the width with the panel, so it takes the smaller hand where it must."""
        port = voyage.docked.name
        flag = f"You fly the {NATIONS[voyage.flag].adjective} flag." if voyage.flag else "You fly no flag."
        words = f"{port} is a {voyage.level(port)} town.  {flag}"
        font = self.fonts["italic"]
        if width and font.size(words)[0] > width:
            font = self.fonts["small"]
        text(canvas, font, words, (left + 4, panel.bottom - 76), INK_SOFT)

    def draw_ship(self, canvas, voyage, focus, box):
        """Under the shipwright's words, the ship you are looking at in the yard's list, under sail on a beam
        reach; on the other rows, your own ship as she lies at the quay."""
        fleet = self.desk.fleet
        if fleet is None or box.height < 100:
            return
        offered = voyage.shipwright()
        if focus < len(offered):
            vessel, trim = offered[focus], FULL_SAIL
            flag = voyage.flag if vessel is voyage.vessel else None
        else:
            vessel, trim, flag = voyage.vessel, trim_of(voyage), voyage.flag
        wind = Vector2(1, 0).rotate(PORTRAIT_HEADING + 100)  # a breeze on her quarter, sails full and drawing
        draw_portrait(canvas, fleet[vessel.key], box, wind, trim, pygame.time.get_ticks() * 5 // 1000, flag)

    def report_bottom(self, panel):
        """Where the chancery's report must end: above the two lines of the realm's news and the footer."""
        return panel.bottom - 76 - 2 * (self.fonts["bold"].get_linesize() - 2) - 16

    def draw_report(self, canvas, voyage, row_rects, cursor, bottom):
        """The chancery's report: a ledger of every realm, under the row that buys it, a page at a time when
        the realms are more than fit above the news line. Returns where the news line goes."""
        fonts = self.fonts
        top, left, right = row_rects[1].y, row_rects[0].x, row_rects[0].right
        report = voyage.report
        self.ledger_focus = None
        self.report_pager = ()
        if report is None:
            text(canvas, fonts["italic"], "You have bought no report yet.", (left + 70, top + 20), INK_SOFT)
            return None
        nations = report["nations"]
        room = max(1, (bottom - top) // LEDGER_PITCH - 1)  # the lines under the heading
        if len(nations) > room:
            room -= 1  # the last line holds the pager
        pages = max(1, -(-len(nations) // room))
        self.report_page = min(self.report_page, pages - 1)
        columns = ((60, "Realm"), (380, "Treasury"), (520, "Last month"), (670, "Customs"), (780, "Trade"),
                   (910, "Power"), (1060, "Purse"))
        for offset, title in columns:
            text(canvas, fonts["small"], title, (left + offset, top), INK_SOFT)
        y = top + LEDGER_PITCH
        shown = nations[self.report_page * room:(self.report_page + 1) * room]
        for key, treasury, trend, rate, squeeze, purse, *rest in shown:
            strife = rest[1] if len(rest) > 1 else ""  # a report from before the wars has none
            power = f"{rest[2]:,.1f}" if len(rest) > 2 else "—"  # nor one from before the garrisons
            if strife:
                purse = "at war" if strife.startswith("at war") else "troubled"
            line = pygame.Rect(left, y - 4, right - left, LEDGER_PITCH)
            if line.collidepoint(cursor):
                self.ledger_focus = key
                pygame.draw.rect(canvas, PARCHMENT_SHADE, line, border_radius=3)
            nation = NATIONS[key]
            flag = self.flag(key, 2)
            canvas.blit(flag, (left + 18, y + 4))
            pygame.draw.rect(canvas, INK, (left + 17, y + 3, flag.get_width() + 2, flag.get_height() + 2), 1)
            trade = "brisk" if squeeze <= 0 else "strangled" if squeeze >= 1 else "slowed"
            cells = ((60, nation.called, INK), (380, f"{treasury:,}", RUBRIC if treasury < 0 else INK),
                     (520, f"{'+' if trend >= 0 else '-'}{abs(trend):,}", GREEN_INK if trend >= 0 else RUBRIC),
                     (670, f"{rate:.0%}", INK), (780, trade, RUBRIC if squeeze >= 1 else INK_SOFT),
                     (910, power, INK),
                     (1060, purse, RUBRIC if purse in ("in debt", "straitened", "at war", "troubled") else INK_SOFT))
            for offset, value, colour in cells:
                text(canvas, fonts["small"], value, (left + offset, y), colour)
            y += LEDGER_PITCH
        if pages > 1:
            y = top + LEDGER_PITCH * (room + 1)
            ahead = pygame.Rect(right - 44, y - 2, 40, 30)
            middle = pygame.Rect(ahead.x - 84, y - 2, 84, 30)
            back = pygame.Rect(middle.x - 40, y - 2, 40, 30)
            self.report_pager = (back, ahead)
            for rect, enabled, way in ((back, self.report_page > 0, -1), (ahead, self.report_page < pages - 1, 1)):
                lit = enabled and rect.collidepoint(cursor)
                pygame.draw.rect(canvas, BRASS_LIGHT if lit else PARCHMENT, rect, border_radius=4)
                pygame.draw.rect(canvas, INK_SOFT if enabled else INK_FAINT, rect, 2, border_radius=4)
                x, mid = rect.center
                pygame.draw.polygon(canvas, INK if enabled else INK_FAINT,
                                    ((x + 7 * way, mid), (x - 5 * way, mid - 8), (x - 5 * way, mid + 8)))
            text(canvas, fonts["small"], f"{self.report_page + 1} / {pages}", middle.center, INK, "center")
            first = self.report_page * room + 1
            text(canvas, fonts["italic"], f"Realms {first}–{first + len(shown) - 1} of {len(nations)}",
                 (left + 60, y), INK_SOFT)
            y += LEDGER_PITCH
        return y + 6

    def flag(self, key, scale=5):
        if (key, scale) not in self.flags:
            self.flags[key, scale] = flag_image(NATIONS[key], scale)
        return self.flags[key, scale]

    def draw_nation(self, canvas, voyage, at):
        """The flag over the port, who holds it, and what its customs take from you."""
        port = voyage.docked.name
        nation = NATIONS[NATION_OF[port]]
        image = self.flag(nation.key)
        rect = image.get_rect(topleft=at)
        canvas.blit(image, rect)
        pygame.draw.rect(canvas, INK, rect.inflate(6, 6), 3)
        customs = voyage.customs(port)
        own = "under its flag" if voyage.flag == nation.key else "as a foreigner"
        text(canvas, self.fonts["small"], nation.called, (rect.right + 18, rect.y - 6), INK)
        words = f"Customs {customs:.0%} {own}"
        text(canvas, self.fonts["italic"], words, (rect.right + 18, rect.y + 22),
             RUBRIC if customs > nation.tax else INK_SOFT)
        # From a recent chancery report: the port's garrison and its people.
        found = voyage.port_report(port)
        if found:
            men, people, day = found
            x = rect.right + 18 + max(self.fonts["small"].size(nation.called)[0], self.fonts["italic"].size(words)[0]) + 36
            words = f"Garrison {men:,} · Population {people:,}"
            close = self.layout()[1]
            font = self.fonts["small"] if x + self.fonts["small"].size(words)[0] < close.x - 16 else self.fonts["tiny"]
            text(canvas, font, words, (x, rect.y - 6), INK)
            if not self.lot_sizes:  # where the lots don't sit beneath it
                text(canvas, self.fonts["italic"], f"by the report of day {day + 1}", (x, rect.y + 22), INK_SOFT)

    def button(self, canvas, rect, button, cursor):
        enabled = button.enabled
        hover = enabled and rect.collidepoint(cursor)
        if enabled:
            pygame.draw.rect(canvas, BRASS_LIGHT if hover else (239, 222, 184), rect, border_radius=4)
        pygame.draw.rect(canvas, desk_art.BRONZE if enabled else PARCHMENT_EDGE, rect, 2, border_radius=4)
        colour = INK if enabled else INK_FAINT
        if button.coins:
            canvas.blit(self.desk.icons["coin_single"], (rect.x + 12, rect.y + 15))
            text(canvas, self.fonts["bold"], button.label, (rect.right - 18, rect.centery), colour, "midright")
        else:
            text(canvas, self.fonts["bold"], button.label, rect.center, colour, "center")
