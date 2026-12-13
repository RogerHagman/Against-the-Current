"""The market tab, as Roger drew it: a table of the market's goods on the left, and on the right a panel on the
chosen one, with its painting, the lot and the Buy and Sell buttons. Its third section, Market Rates, is the
bookkeeper's: the same goods by trade with their market rate, and his ledger of how the chosen good's price is
made. Without a bookkeeper the ledger's figures stay blank.

PortScreen (port_ui) keeps the selection, the lot and the sections; this module lays the tab out and draws it.
"""
import pygame

import goods_art
from market import SPECIALS, WARES
from trades import TRADES
from ui import (BRASS, BRASS_DARK, BRASS_LIGHT, GREEN_INK, INK, INK_FAINT, INK_SOFT, PARCHMENT, PARCHMENT_EDGE,
                PARCHMENT_SHADE, RUBRIC, text, wrap)

TABLE_WIDTH = 640
PITCH = 72  # from one row of the table to the next: ten wares fit
HEADER = 50  # the table's heading band
RATES_PITCH = 56  # Market Rates' rows: no pictures, so closer
PAGE = 12  # Market Rates' rows a page; the pager beside the category chip turns them
TOP = {"rates": 282}  # where each section's table starts below the panel's top; the others at 220
DETAIL_TOP = 212
SELL_RED = (128, 40, 30)
BUY_GREEN = (52, 92, 52)
CARD = (240, 226, 192)
BAND = (226, 206, 160)
# What the merchant says of each good, under its picture.
WORDS = {
    "food": "Biscuit, salt pork and dried peas: what keeps a crew on its feet between ports.",
    "water": "Sweet water in good casks. It turns at sea, so take what you need and no more.",
    "salt": "White salt from the pans. Every herring in the north is packed in it.",
    "cloth": "Good broadcloth, fulled and dyed. Tailors from here to the Levant ask for it by name.",
    "spices": "Pepper, cloves and nutmeg, carried halfway round the world. Worth more than their weight in silver.",
    "grain": "Wheat and rye, threshed this season. Where the harvest fails, it is gold.",
    "dates": "Sweet dates from the palm groves, packed in their own syrup. They keep for months.",
    "frankincense": "Resin from the trees of Arabia. Every church and temple burns it.",
    "ivory": "Tusks from beyond the desert. The carvers of Europe pay dearly for it.",
    "wool": "The finest fleeces in England, washed and sorted at the Staple.",
    "wine": "Casks of red and white from the south. The northern towns cannot grow their own.",
    "herring": "Salted herring, barrelled at the shore. The north lives on it through Lent.",
    "iron": "Bar iron from the forges, ready for the smith. No town builds without it.",
    "furs": "Sable, marten and squirrel from the eastern forests. Princes line their robes with them.",
    "wax": "Beeswax in cakes. Every church in Christendom needs candles.",
    "timber": "Straight oak and pine for keels and masts. The shipwrights are always short of it.",
    "oil": "Pressed from the olive groves of the south. For the lamp, the kitchen and the soap-boiler.",
    "fruit": "Figs, raisins and oranges, dried or packed in straw. They fetch a good price where the sun is weak.",
    "silk": "Woven silk from the east, light as air. One bale is worth a hold of grain.",
    "leather": "Tanned hides, ready for the saddler and the shoemaker.",
    "ale": "Brewed this week. It won't keep long, so sell it near home.",
    "aqua_vitae": "Burnt wine, strong enough to warm a crew through a northern winter.",
    "stockfish": "Cod dried on the racks till it's hard as a board. Keeps for years, and the south eats it all Lent.",
    "honey": "Wild honey from the forests of the east. Every mead-hall and kitchen wants it.",
    "cheese": "Round cheeses and casks of salt butter from the meadows. A ship's cook will take all you have.",
    "rice": "Rice from the irrigated fields, dry and sound. It keeps, and it feeds a town when the wheat fails.",
    "linen": "Bleached linen, fine and strong. Shirts, sheets and sailcloth, wherever you sell it.",
    "cotton": "Soft cotton from the south. The looms that know it pay well for it.",
    "copper": "Plates of copper from the great mine. For bells, brass and the coin of half the north.",
    "tin": "Tin from the stannaries, coined and stamped. Mix it with copper and you have bronze.",
    "lead": "Pigs of lead from the mines. Every church roof and every glazier needs it.",
    "alum": "Alum, to fix a dye in the cloth. Without it, the dyers' blue washes out in the first rain.",
    "woad": "Balls of woad from the fields. The weavers of Flanders want nothing else for their blues.",
    "tar": "Pine tar and pitch, black and thick. No hull is caulked and no rope is laid without it.",
    "hemp": "Hemp, spun and laid into rope. A ship needs miles of it.",
    "cork": "Cork bark from the oak woods. Floats, stoppers, soles: it is light, and it is cheap.",
    "sugar": "Sugar in loaves, white as snow. The apothecaries call it a medicine and charge accordingly.",
    "saffron": "Saffron, picked thread by thread. Dearer than pepper, ounce for ounce.",
    "amber": "Amber from the Baltic shore. Every rosary bead in Christendom started on that beach.",
    "indigo": "Indigo from the Indies. A bluer blue than any woad, and the dyers know it.",
    "pearls": "Pearls from the divers of the islands, matched by the string. A lady's ransom in a purse.",
    "tapestry": "Woven at Arras, with gold in the thread. There is not another like it this side of Paris.",
    "insect_amber": "Look close: a fly, caught in the resin before the Flood. The storms brought it in last week.",
    "ambergris": "From the belly of the great whale. Smell it: the perfumers of Paris would sell their mothers for it.",
    "cordovan": "Cordovan, tanned the old Moorish way. Kings walk in it, and no one else can make it.",
    "balm_of_mecca": "Balm from the gardens of the Hejaz. A few phials a year, and the Sultan takes most of them.",
    "bowstaves": "Yew from the mountains, split and seasoned. An English bowyer will pay well for every stave.",
    "armour": "Mail and plate from the shops of Rouen. Wars come and go, and armour always sells.",
    "blades": "Basque steel, the best edge you will find. Test it on your thumb, carefully.",
    "crossbows": "Crossbows with their windlasses, and bolts by the chest. A castle wall is only as good as these.",
    "naphtha": "Black naphtha, the sultan's fire. Keep it far from the lantern, captain.",
    "sea_coal": "Sea coal off the Tyne. Black, cheap and heavy, and every smith in London burns it.",
    "beer": "Hopped beer from Hamburg. It keeps at sea where ale turns sour.",
    "train_oil": "Train oil, whale and seal. It stinks, but it lights every lamp in Flanders.",
    "whetstones": "Bergen hones. A man can't cut his hay without one.",
    "salmon": "Salmon from the rivers, split and salted in the barrel. Lent's finest fish.",
    "frieze": "Irish frieze, thick and shaggy. A mantle of it turns the rain like a roof.",
    "hides": "Green hides, hair and all. The tanners will pay once they've stopped holding their noses.",
    "slate": "Welsh slate, split thin as a book's page. A slate roof doesn't burn.",
    "flax": "Livonian flax, retted and combed. The linen weavers of Flanders wait on it.",
    "potash": "Potash from the Karelian woods. The glassmakers and soap-boilers can't work without it.",
    "walrus_ivory": "Fish teeth, the Russians call them. Walrus tusk, white as any elephant's.",
    "caviar": "Sturgeon roe, salted black. One keg of it feeds a bishop's whole Lent.",
    "coral": "Red coral from the Sardinian banks. They prize it in India above pearls.",
    "paper": "Xàtiva paper, smooth and white. Every notary in Christendom writes on it now.",
    "gold_dust": "Gold of the Sudan, come over the desert by camel. Weigh it yourself, captain.",
    "soap": "Marseille soap, hard and white, boiled from olive oil. The wool towns wash with it.",
    "gyrfalcons": "A white gyrfalcon, fit for a king's fist. Bergen sends them out only in spring.",
    "wolfhounds": "A wolfhound of the west, bred for kings. There's no finer gift for a prince.",
    "sables": "First sables from the winter forests. Novgorod sells these only to friends.",
    "statuary": "A saint in Carrara marble from a Pisan workshop. A cathedral would be proud of it.",
    "myrrh": "Myrrh, the bitter sister of frankincense. Physicians and priests both ask for it.",
}


# --- layout
def table_top(screen):
    return screen.rect().y + TOP.get(screen.section, 220)


def pitch(screen):
    return RATES_PITCH if screen.section == "rates" else PITCH


def page(screen, rows):
    """The page of the table shown, and how many there are: Market Rates turns its rows a page of PAGE at a time,
    the page that holds the chosen row."""
    if screen.section != "rates":
        return 0, 1
    pages = max(1, -(-rows // PAGE))
    return min(screen.selected[screen.view] // PAGE, pages - 1), pages


def shown(screen, rows):
    """The indexes of the rows on the page shown."""
    if screen.section != "rates":
        return range(rows)
    number, _ = page(screen, rows)
    return range(number * PAGE, min(rows, (number + 1) * PAGE))


def row_rects(screen, rows):
    """The rows on the page shown, below the table's heading band, as {row index: rect}."""
    left = screen.layout_left()
    top = table_top(screen) + HEADER
    return {index: pygame.Rect(left, top + place * pitch(screen), TABLE_WIDTH, pitch(screen))
            for place, index in enumerate(shown(screen, rows))}


def pager_rects(screen):
    """Market Rates' pager, right of the category chip: the back arrow, the page's number, the next arrow."""
    chip = category_rect(screen)
    right = screen.layout_left() + TABLE_WIDTH
    back = pygame.Rect(right - 172, chip.y, 48, chip.height)
    ahead = pygame.Rect(right - 48, chip.y, 48, chip.height)
    return back, pygame.Rect(back.right, chip.y, ahead.x - back.right, chip.height), ahead


def detail_rect(screen):
    panel = screen.rect()
    x = screen.layout_left() + TABLE_WIDTH + 28
    return pygame.Rect(x, panel.y + DETAIL_TOP, panel.right - 60 - x, panel.height - DETAIL_TOP - 60)


def lot_rects(screen):
    detail = detail_rect(screen)
    width = 104
    x = detail.right - 34 - 4 * width - 3 * 10
    return [pygame.Rect(x + index * (width + 10), detail.y + 456, width, 54) for index in range(4)]


def trade_rects(screen, provisions=False):
    """The Buy and Sell buttons in the panel; provisions are only bought, so Buy has the width alone."""
    detail = detail_rect(screen)
    y, height = detail.y + 538, 74
    if provisions:
        return [pygame.Rect(detail.x + 34, y, detail.width - 68, height), None]
    half = (detail.width - 68 - 16) // 2
    return [pygame.Rect(detail.x + 34, y, half, height), pygame.Rect(detail.right - 34 - half, y, half, height)]


def link_rect(screen):
    detail = detail_rect(screen)
    return pygame.Rect(detail.x + 60, detail.y + 652, detail.width - 120, 40)


def category_rect(screen):
    return pygame.Rect(screen.layout_left() + 130, screen.rect().y + 214, 320, 48)


def categories(voyage):
    """The trades of the wares on offer here, in the board's order: what the category chip steps through."""
    present = {product.category for product in voyage.discovered()}
    return [None, *[key for key in TRADES if key in present]]


# --- what is shown
def chosen(screen, voyage, ventures):
    """The good the panel shows: (product, listing, row), or None."""
    rows = screen.rows(voyage, ventures)
    index = screen.selected[screen.view]
    offered = screen.market_goods(voyage)
    whole = screen.whole_index(voyage, ventures, index)
    if whole >= len(offered) or not rows:
        return None
    return (*offered[whole], rows[min(index, len(rows) - 1)])


def demand(row):
    word, colour = row.cells[0][1].split(" (")[0], row.cells[0][3]
    return word, colour


def trade_label(screen, voyage, product, listing, buying):
    """What a press of Buy or Sell would do at the chosen lot: ("Buy 5 · 130", enabled)."""
    quantity = screen.lot_sizes[screen.lot][0] if screen.lot_sizes else 1
    port = voyage.docked.name
    walk, tax = voyage.price_walk(product), voyage.customs(port)
    discount = voyage.discount(port, product) if buying else 0.0
    units, coins = voyage.hold.quote(product, listing, quantity, buying=buying, walk=walk, tax=tax,
                                     discount=discount)
    verb = "Buy" if buying else "Sell"
    if not units:
        return ("None to buy" if buying else "None aboard"), False
    return f"{verb} {units} · {coins:,}", True


# --- drawing
def draw(screen, canvas, voyage, ventures, cursor):
    fonts = screen.fonts
    rows = screen.rows(voyage, ventures)
    rates = screen.section == "rates"
    rects = row_rects(screen, len(rows))
    selected = min(screen.selected[screen.view], max(0, len(rows) - 1))
    screen.selected[screen.view] = selected
    offered = screen.market_goods(voyage)
    sold = voyage.on_offer(voyage.docked.name)
    if rates:
        draw_category(screen, canvas, voyage, cursor)
        draw_pager(screen, canvas, len(rows), cursor)

    # The table.
    left = screen.layout_left()
    table = pygame.Rect(left, table_top(screen), TABLE_WIDTH, HEADER + pitch(screen) * max(1, len(rects)) + 8)
    pygame.draw.rect(canvas, CARD, table, border_radius=4)
    pygame.draw.rect(canvas, PARCHMENT_EDGE, table, 2, border_radius=4)
    band = pygame.Rect(table.x, table.y, table.width, HEADER)
    pygame.draw.rect(canvas, BAND, band, border_top_left_radius=4, border_top_right_radius=4)
    if rates:
        columns = ((20, "Ware", "midleft"), (250, "Category", "midleft"), (470, "Market rate", "midright"),
                   (552, "Buy", "midright"), (622, "Sell", "midright"))
    elif screen.section == "provisions":
        columns = ((90, "Provision", "midleft"), (270, "Demand", "midleft"), (470, "Buy", "midright"),
                   (622, "Aboard", "midright"))
    else:
        columns = ((90, "Ware", "midleft"), (270, "Demand", "midleft"), (500, "Buy", "midright"),
                   (612, "Sell", "midright"))
    for offset, title, anchor in columns:
        text(canvas, fonts["small"], title, (table.x + offset, band.centery), INK_SOFT, anchor)
    last = max(rects, default=0)
    for index, rect in rects.items():
        row = rows[index]
        whole = screen.whole_index(voyage, ventures, index)
        if whole >= len(offered):  # an empty section's one row
            text(canvas, fonts["italic"], row.name, (rect.x + 24, rect.centery), INK_FAINT, "midleft")
            continue
        product, listing = offered[whole]
        if index == selected:
            pygame.draw.rect(canvas, BRASS_LIGHT, rect.inflate(-4, -4), border_radius=3)
        elif rect.collidepoint(cursor):
            pygame.draw.rect(canvas, PARCHMENT_SHADE, rect.inflate(-4, -4), border_radius=3)
        if index < last:
            pygame.draw.line(canvas, PARCHMENT_EDGE, (rect.x + 10, rect.bottom), (rect.right - 10, rect.bottom), 2)
        buy, sell = row.buttons
        if rates:
            book = voyage.reading(voyage.docked.name, product, listing)
            name_font = fonts["bold"] if fonts["bold"].size(row.name)[0] < 225 else fonts["body"]
            text(canvas, name_font, row.name, (rect.x + 20, rect.centery), INK, "midleft")
            text(canvas, fonts["body"], TRADES.get(product.category, ""), (rect.x + 250, rect.centery), INK,
                 "midleft")
            rate = str(listing.rate(product)) if book else "—"
            text(canvas, fonts["bold"], rate, (rect.x + 470, rect.centery), INK if book else INK_FAINT, "midright")
            text(canvas, fonts["bold"], buy.label, (rect.x + 552, rect.centery), INK, "midright")
            text(canvas, fonts["bold"], sell.label if sell else "", (rect.x + 622, rect.centery), INK, "midright")
            continue
        picture = goods_art.picture(row.icon, 70) or screen.desk.icons.get(row.icon)
        if picture:
            canvas.blit(picture, picture.get_rect(center=(rect.x + 48, rect.centery)))
        lines = [row.name] if fonts["bold"].size(row.name)[0] < 175 else wrap(fonts["bold"], row.name, 175)[:2]
        for n, line in enumerate(lines):  # a long name in two lines
            text(canvas, fonts["bold"], line, (rect.x + 90, rect.centery + (n * 2 - len(lines) + 1) * 16), INK,
                 "midleft")
        word, colour = demand(row)
        text(canvas, fonts["body"], word, (rect.x + 270, rect.centery), colour, "midleft")
        if screen.section == "provisions":
            text(canvas, fonts["bold"], buy.label, (rect.x + 470, rect.centery), INK, "midright")
            text(canvas, fonts["body"], row.yours, (rect.x + 622, rect.centery), INK, "midright")
        else:
            text(canvas, fonts["bold"], buy.label, (rect.x + 500, rect.centery), INK, "midright")
            text(canvas, fonts["bold"], sell.label, (rect.x + 612, rect.centery), INK, "midright")

    picked = chosen(screen, voyage, ventures)
    detail = detail_rect(screen)
    pygame.draw.rect(canvas, CARD, detail, border_radius=8)
    pygame.draw.rect(canvas, BRASS_DARK, detail, 3, border_radius=8)
    if picked is None:
        return
    if rates:
        draw_ledger(screen, canvas, voyage, detail, *picked)
    else:
        draw_detail(screen, canvas, voyage, detail, cursor, *picked)


def heading(canvas, font, words, centre, width):
    """A small-capitals heading in red between two thin rules."""
    shown = text(canvas, font, words, centre, RUBRIC, "center")
    for start, end in ((centre[0] - width // 2, shown.left - 14), (shown.right + 14, centre[0] + width // 2)):
        pygame.draw.line(canvas, RUBRIC, (start, centre[1]), (end, centre[1]), 2)


def is_own(screen, voyage, row):
    return row.icon.startswith("special:")


def draw_detail(screen, canvas, voyage, detail, cursor, product, listing, row):
    fonts = screen.fonts
    port = voyage.docked.name
    special = is_own(screen, voyage, row)
    ware = product in WARES
    title = f"{port}'s own" if special else TRADES.get(product.category, "") if ware else "For the crew"
    heading(canvas, fonts["heading"], title, (detail.centerx, detail.y + 32), 300)
    picture = goods_art.picture(row.icon, 220)
    if picture:
        canvas.blit(picture, picture.get_rect(midtop=(detail.centerx, detail.y + 56)))
    text(canvas, fonts["market_title"], product.name, (detail.centerx, detail.y + 278), INK, "midtop")
    if ware:
        text(canvas, fonts["italic"], TRADES.get(product.category, ""), (detail.centerx, detail.y + 350), INK_SOFT,
             "midtop")
    held = f"{listing.stock} in store \u00b7 {row.yours} aboard"
    text(canvas, fonts["italic"], held, (detail.centerx, detail.y + (386 if ware else 360)), INK, "midtop")

    lots = lot_rects(screen)
    text(canvas, fonts["body"], "Lot", (lots[0].x - 18, lots[0].centery), INK_SOFT, "midright")
    for index, (chip, (_, label)) in enumerate(zip(lots, screen.lot_sizes)):
        on = index == screen.lot
        fill = RUBRIC if on else BRASS_LIGHT if chip.collidepoint(cursor) else PARCHMENT
        pygame.draw.rect(canvas, fill, chip, border_radius=3)
        pygame.draw.rect(canvas, INK, chip, 3, border_radius=3)
        text(canvas, fonts["bold"], label, chip.center, PARCHMENT if on else INK, "center")

    for buying, rect, colour in zip((True, False), trade_rects(screen, not ware), (BUY_GREEN, SELL_RED)):
        if rect is None:
            continue
        label, enabled = trade_label(screen, voyage, product, listing, buying)
        hover = enabled and rect.collidepoint(cursor)
        fill = tuple(min(255, value + 24) for value in colour) if hover else colour if enabled else PARCHMENT_SHADE
        pygame.draw.rect(canvas, fill, rect, border_radius=6)
        pygame.draw.rect(canvas, INK if enabled else PARCHMENT_EDGE, rect, 3, border_radius=6)
        if not enabled:  # no coin to show, in the smaller hand if it must, so the words stay on the button
            font = fonts["bold"] if fonts["bold"].size(label)[0] <= rect.width - 24 else fonts["small"]
            text(canvas, font, label, rect.center, INK_FAINT, "center")
            continue
        coin = screen.desk.icons["coin_single"]
        font = fonts["bold"] if fonts["bold"].size(label)[0] + coin.get_width() + 14 <= rect.width - 24 else fonts["small"]
        shown = font.size(label)[0] + coin.get_width() + 14
        x = rect.centerx - shown // 2
        canvas.blit(coin, coin.get_rect(midleft=(x, rect.centery)))
        text(canvas, font, label, (x + coin.get_width() + 14, rect.centery), PARCHMENT, "midleft")
    keys = "B buy  ·  S sell  ·  Shift for all" if ware else "B buy  ·  Shift for all"
    text(canvas, fonts["tiny"], keys, (detail.centerx, detail.y + 618), INK_FAINT, "midtop")
    y = detail.y + 650
    if ware:
        link = link_rect(screen)
        colour = RUBRIC if link.collidepoint(cursor) else INK_SOFT
        shown = text(canvas, fonts["italic"], "See the breakdown in Market Rates", link.center, colour, "center")
        pygame.draw.line(canvas, colour, (shown.left, shown.bottom - 2), (shown.right, shown.bottom - 2), 2)
        y = link.bottom + 10
    pygame.draw.line(canvas, PARCHMENT_EDGE, (detail.x + 30, y), (detail.right - 30, y), 2)
    words = WORDS.get(product.key)
    if words:
        for n, line in enumerate(wrap(fonts["italic"], f"“{words}”", detail.width - 60)[:3]):
            text(canvas, fonts["italic"], line, (detail.x + 30, y + 14 + n * 30), INK)


def draw_category(screen, canvas, voyage, cursor):
    fonts = screen.fonts
    chip = category_rect(screen)
    text(canvas, fonts["body"], "Category:", (chip.x - 14, chip.centery), INK, "midright")
    pygame.draw.rect(canvas, BRASS_LIGHT if chip.collidepoint(cursor) else PARCHMENT, chip, border_radius=4)
    pygame.draw.rect(canvas, INK_SOFT, chip, 2, border_radius=4)
    name = TRADES.get(screen.category, "All categories") if screen.category else "All categories"
    text(canvas, fonts["body"], name, (chip.x + 16, chip.centery), INK, "midleft")
    x, y = chip.right - 28, chip.centery
    pygame.draw.polygon(canvas, INK, ((x - 9, y - 5), (x + 9, y - 5), (x, y + 6)))


def draw_pager(screen, canvas, rows, cursor):
    number, pages = page(screen, rows)
    if pages < 2:
        return
    fonts = screen.fonts
    back, middle, ahead = pager_rects(screen)
    for rect, enabled, way in ((back, number > 0, -1), (ahead, number < pages - 1, 1)):
        lit = enabled and rect.collidepoint(cursor)
        pygame.draw.rect(canvas, BRASS_LIGHT if lit else PARCHMENT, rect, border_radius=4)
        pygame.draw.rect(canvas, INK_SOFT if enabled else INK_FAINT, rect, 2, border_radius=4)
        x, y = rect.center
        pygame.draw.polygon(canvas, INK if enabled else INK_FAINT,
                            ((x + 8 * way, y), (x - 6 * way, y - 10), (x - 6 * way, y + 10)))
    text(canvas, fonts["body"], f"{number + 1} / {pages}", middle.center, INK, "center")


def draw_ledger(screen, canvas, voyage, detail, product, listing, row):
    fonts = screen.fonts
    port = voyage.docked.name
    book = voyage.reading(port, product, listing)
    heading(canvas, fonts["heading"], "Bookkeeper's ledger", (detail.centerx, detail.y + 32), 420)
    picture = goods_art.picture(row.icon, 140)
    if picture:
        canvas.blit(picture, (detail.x + 26, detail.y + 60))
    room = detail.right - 30 - (detail.x + 186)
    lines = [product.name] if fonts["market_title"].size(product.name)[0] <= room else wrap(fonts["title"], product.name, room)[:2]
    if len(lines) == 1:
        title = fonts["market_title"] if fonts["market_title"].size(product.name)[0] <= room else fonts["title"]
        text(canvas, title, product.name, (detail.x + 186, detail.y + 66), INK)
        below = detail.y + 140
    else:  # a long name in two lines of the smaller title
        for n, line in enumerate(lines):
            text(canvas, fonts["title"], line, (detail.x + 186, detail.y + 44 + n * 46), INK)
        below = detail.y + 150
    about = TRADES.get(product.category, "") + (f" · {port}'s own" if is_own(screen, voyage, row) else "")
    text(canvas, fonts["italic"], about, (detail.x + 190, below), INK_SOFT)
    traded = product in voyage.on_offer(port)
    text(canvas, fonts["small"], f"Traded in {port}" if traded else f"Not traded in {port}",
         (detail.x + 190, below + 32), GREEN_INK if traded else RUBRIC)
    pygame.draw.line(canvas, INK_SOFT, (detail.x + 30, detail.y + 214), (detail.right - 30, detail.y + 214), 2)
    lines = [("Base price", book and str(book["base"])),
             ("Local supply", book and f"×{book['multiplier']:g}  ({book['rarity']})"),
             ("Price level", book and f"{book['level']:.0%}"),
             (TRADES.get(product.category, "Its trade"), book and f"{book['trade_level']:.0%}"),
             ("Customs", f"{voyage.customs(port):.0%}")]
    y = detail.y + 232
    for label, value in lines:
        text(canvas, fonts["body"], label, (detail.x + 34, y), INK)
        text(canvas, fonts["body"], value or "—", (detail.right - 34, y), INK if value else INK_FAINT,
             "topright")
        y += 46
    pygame.draw.line(canvas, INK_SOFT, (detail.x + 30, y + 6), (detail.right - 30, y + 6), 2)
    text(canvas, fonts["bold"], "Market rate", (detail.x + 34, y + 20), INK)
    text(canvas, fonts["bold"], str(listing.rate(product)) if book else "—", (detail.right - 34, y + 20),
         INK if book else INK_FAINT, "topright")
    pygame.draw.line(canvas, INK_SOFT, (detail.x + 30, y + 70), (detail.right - 30, y + 70), 2)
    box = pygame.Rect(detail.x + 30, y + 96, detail.width - 60, 136)
    pygame.draw.rect(canvas, PARCHMENT, box, border_radius=4)
    pygame.draw.rect(canvas, INK_SOFT, box, 2, border_radius=4)
    buy, sell = voyage.prices(port, product, listing)
    if product not in voyage.on_offer(port):  # known from elsewhere: only a rare buyer here
        text(canvas, fonts["title"], f"Sell {sell}", (box.centerx, box.y + 52), INK, "center")
        text(canvas, fonts["italic"], "A rare buyer here takes a few bales", (box.centerx, box.y + 100),
             INK_SOFT, "center")
        note = ("Bookkeeper's figures are available while hired." if book else
                "Hire a bookkeeper at the inn to read these figures.")
        text(canvas, fonts["italic"], note, (detail.centerx, box.bottom + 24), INK_SOFT, "midtop")
        return
    if product in WARES:
        text(canvas, fonts["title"], f"Buy {buy}", (box.x + box.width // 4 + 10, box.y + 52), INK, "center")
        text(canvas, fonts["title"], f"Sell {sell}", (box.right - box.width // 4 - 10, box.y + 52), INK, "center")
    else:
        text(canvas, fonts["title"], f"Buy {buy}", (box.centerx, box.y + 52), INK, "center")
    text(canvas, fonts["italic"], "Prices per bale", (box.centerx, box.y + 100), INK_SOFT, "center")
    note = ("Bookkeeper's figures are available while hired." if book else
            "Hire a bookkeeper at the inn to read these figures.")
    text(canvas, fonts["italic"], note, (detail.centerx, box.bottom + 24), INK_SOFT, "midtop")


# --- the mouse
def handle_click(screen, position, every, voyage, ventures):
    """A click on the market tab's own parts. True when it was one of them."""
    rows = screen.rows(voyage, ventures)
    if screen.section == "rates":
        number, pages = page(screen, len(rows))
        back, _, ahead = pager_rects(screen)
        for rect, step in ((back, -1), (ahead, 1)):
            if pages > 1 and rect.collidepoint(position):
                if 0 <= number + step < pages:
                    screen.selected[screen.view] = (number + step) * PAGE
                return True
    if screen.section == "rates" and category_rect(screen).collidepoint(position):
        steps = categories(voyage)
        screen.category = steps[(steps.index(screen.category) + 1) % len(steps)] if screen.category in steps else None
        screen.selected[screen.view] = 0
        return True
    for index, rect in row_rects(screen, len(rows)).items():
        if rect.collidepoint(position):
            screen.selected[screen.view] = index
            return True
    if screen.section == "rates":
        return False
    for index, chip in enumerate(lot_rects(screen)[:len(screen.lot_sizes)]):
        if chip.collidepoint(position):
            screen.lot = index
            return True
    index = screen.selected[screen.view]
    for which, rect in enumerate(trade_rects(screen, screen.section == "provisions")):
        if rect is not None and rect.collidepoint(position):
            screen.act(voyage, ventures, index, which, every)
            return True
    if screen.section == "wares" and link_rect(screen).collidepoint(position):
        picked = chosen(screen, voyage, ventures)
        screen.show_rates(voyage, ventures, picked[0] if picked else None)
        return True
    return False
