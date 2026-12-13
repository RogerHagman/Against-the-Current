"""The navigator's desk: a title bar, the chart frame, instruments, ledger sidebar and key footer, set in a desk
of dark oak planks with a brass rail along its foot.

Frames, icons and dials are drawn as pixel art at one third of screen
resolution and enlarged 3x, so they share the chart's pixel grid. Text is
set in EB Garamond at full resolution, like ink on parchment.
"""
from math import ceil, cos, pi, sin
from pathlib import Path
from random import Random

import pygame
from pygame import Vector2

import almanac
import seaway

from market import SUPPLIES, WARES
from nations import NATIONS, flag_image, percent
from sailing import CALM_CURRENT_SPEED, MAX_FATIGUE, MAX_HEALTH, MAX_HULL, MORALE, current_at
from ship_fx import trim_of
from ships import rig_frame
from terrain import FONT_DIR, TILE
from vessels import SAIL_SETTINGS, SAIL_SPREAD, WEEKDAYS
from weather import GALE, STORM, compass, name_for

PIXEL = 3
CANVAS_SIZE = (2560, 1440)
FRAME = 42  # chart border: wood, brass and the degree scale
TITLE_BAR = (30, 15, CANVAS_SIZE[0] - 60, 63)  # the strip across the top: the game, the sea or port, the day
TOP = 90  # where the chart frame and sidebar begin, under the title bar
CHART_ORIGIN = (30 + FRAME, TOP + FRAME)
CHART_VIEW = (90 * TILE, 56 * TILE)  # the window onto the chart; the world beyond scrolls into it
SIDEBAR_GAP = 24

NIGHT = (13, 22, 32)
NIGHT_WAVE = (22, 36, 50)
WOOD_DARK = (34, 21, 15)
WOOD = (78, 49, 31)
WOOD_GRAIN = (62, 38, 24)
WOOD_LIGHT = (116, 76, 47)
DESK = ((22, 13, 9), (34, 21, 14), (44, 28, 19), (56, 36, 24), (70, 46, 30))  # the desk's planks, dark to light
BRASS_DARK = (118, 82, 38)
BRASS = (196, 152, 78)
BRASS_LIGHT = (240, 208, 132)
PARCHMENT = (234, 216, 176)
PARCHMENT_SHADE = (214, 190, 142)
PARCHMENT_EDGE = (186, 152, 102)
INK = (52, 34, 24)
INK_SOFT = (112, 84, 60)
INK_FAINT = (150, 124, 94)
RUBRIC = (150, 42, 30)
SEA_INK = (36, 82, 104)
GREEN_INK = (56, 104, 62)
LIGHT_TEXT = (232, 216, 180)
WIND_BLUE = (52, 112, 150)
PREDICTED_BLUE = (104, 156, 192)  # the wind a navigator reads ahead, dotted in the compass
CURRENT_TEAL = (40, 132, 120)
DEBT = (232, 112, 88)  # a loan outstanding, and what it costs, on the title bar's dark wood
HOT = (250, 124, 60)  # the temperature on the title bar, past the comfortable range...
COLD = (150, 198, 236)  # ...and below it
GAIN = (138, 204, 124)  # what a deposit earns, on the dark wood: the counting house's green, lit
KEY_PLATE = (214, 172, 96)  # the footer's brass key plates
KEY_RIM = (70, 46, 20)


CLOCK_STEP = 10  # minutes the clock moves by: with a day lasting a minute, single minutes would blur


def clock(hours):
    """The day, and the time of day to the last CLOCK_STEP minutes, of a time in voyage hours."""
    total = int(round(hours * 60, 6))  # whole minutes, so 23:59.9999 isn't shown as 24:00
    day, minutes = divmod(total, 24 * 60)
    minutes -= minutes % CLOCK_STEP
    return f"{WEEKDAYS[day % 7][:3]}, day {day + 1}", f"{minutes // 60:02}:{minutes % 60:02}"


ICON_ADVANCE = 36  # from an icon's left edge to the figure beside it


# The footer's shorter words, tried one at a time in this order when its keys crowd the screen (the reef's
# instructions last); then the keys it can go without.
FOOTER_SHORT = (("Full screen", "Full"), ("Read the water", "Read water"), ("Whole chart", "Chart"),
                ("Close view", "Zoom"), ("Raise anchor", "Anchor"), ("Drop anchor", "Anchor"),
                ("Shake out / take in a reef", "Reef"))
FOOTER_SPARE = ("F11", "V", "R")


MOST_FOOTER_FITS = 256  # footers fitted, kept per font: the footer changes only when the keys or the room do


def fit_footer(font, keys, room):
    """The footer's keys, as many and as fully worded as fit room pixels: long words go short one by one,
    then the keys it can spare drop out, and last a dock line stops naming its port. Kept on the font (a Face)
    by keys and room, since measuring every label each frame costs half a millisecond."""
    fits = getattr(font, "footer_fits", None)
    if fits is None:
        return fitted_footer(font, keys, room)
    keys = tuple(keys)
    if (keys, room) not in fits:
        if len(fits) >= MOST_FOOTER_FITS:
            fits.clear()
        fits[keys, room] = fitted_footer(font, keys, room)
    return fits[keys, room]


def fitted_footer(font, keys, room):
    """fit_footer's measuring, uncached."""
    def width(keys):
        return sum(font.size(key)[0] + 24 + 12 + font.size(action)[0] + 26 for key, action in keys)

    for long, short in FOOTER_SHORT:
        if width(keys) <= room:
            return keys
        keys = tuple((key, short if action == long else action) for key, action in keys)
    for spare in FOOTER_SPARE:
        if width(keys) <= room:
            return keys
        keys = tuple(entry for entry in keys if entry[0] != spare)
    if width(keys) > room:
        keys = tuple((key, "Dock" if action.startswith("Dock at") else action) for key, action in keys)
    return keys


def dock_key(voyage):
    if voyage.docked:
        return (("E", "Cast off"),)
    port = voyage.nearby_port()
    return (("E", f"Dock at {port.name}"),) if port else ()


def orders_key(voyage):
    """The footer's chip for the officers' orders someone aboard knows how to give (B, Q, K), or none."""
    if not voyage.vessel.sails:
        return ()
    keys = [key for key, skill in (("B", "navigation"), ("Q", "command"), ("K", "seamanship"))
            if voyage.knows(skill) and (key != "Q" or voyage.crew)]
    return ((" ".join(keys), "Orders"),) if keys else ()


def short_coins(value):
    """A sum of coins in a few characters, for where the full figure won't fit: 12.3K, 456K, 1.23M."""
    size = abs(value)
    sign = "-" if value < 0 else ""
    if size < 1000:
        return f"{sign}{size}"
    for limit, letter in ((1_000_000_000, "B"), (1_000_000, "M"), (1000, "K")):
        if size >= limit:
            figure = size / limit
            digits = 0 if figure >= 100 else 1 if figure >= 10 else 2
            figure = f"{figure:.{digits}f}".rstrip("0").rstrip(".") if digits else f"{figure:.0f}"
            if figure == "1000" and letter != "B":  # 999,999 rounds up into the next letter
                return short_coins(value // abs(value) * limit * 1000)
            return f"{sign}{figure}{letter}"


def weather_words(voyage):
    """What the air is doing to the crew now: the heat's or cold's bite, and what is easing it."""
    from sailing import AWNING, STORES
    from weather import WARMTH
    heat, cold = voyage.exposure()
    if not heat and not cold:
        low, high = WARMTH["comfortable"]
        return f"A comfortable warmth ({low}-{high}°C): no bite on the crew."
    against = "heat" if heat else "cold"
    bite = voyage.bite()[0 if heat else 1]
    eased = voyage.eased(against)
    words = [f"Too {'hot' if heat else 'cold'}, by {round(heat or cold)}° past comfortable."]
    if bite > 0:
        if heat:
            words.append(f"Water goes {WARMTH['heat_water'] * bite:.0%} faster.")
        else:
            words.append(f"Food goes {WARMTH['cold_food'] * bite:.0%} faster.")
        words.append(f"The crew tires {WARMTH['exposure_fatigue'] * bite:.0%} faster at sea.")
    helps = [STORES[key]["name"].lower() for key in voyage.issuing(against)]
    if heat and voyage.awning:
        helps.insert(0, "the awning")
    if helps:
        words.append(f"Eased {eased:.0%} by {', '.join(helps)}.")
    else:
        remedy = "vinegar or an awning" if heat else "ale, wine or aqua vitae"
        words.append(f"Nothing eases it: {remedy} would (P sets their rations).")
    return " ".join(words)


def money_words(name, deposit_rate, loan_rate):
    if name == "purse":
        return "Purse", "Coin aboard, to trade, pay wages and buy stores."
    if name == "account":
        return "Account", (f"What the counting house holds for you, safe from wrecks and thieves. It earns "
                           f"{percent(deposit_rate)} a day.")
    return "Loan", (f"What you owe the counting house. It costs {percent(loan_rate)} a day until it is paid back "
                    "at any counting house.")


def fit_row(font, values, extras, room):
    """Figures for a row of sums sharing room pixels (extras: the width each one's icon and label take).
    Each is written in full while the row fits; past that, the widest are shortened one by one, where the
    short form is narrower (12.3K is, 8.64K isn't), until it does."""
    figures = [f"{value:,}" for value in values]
    while sum(font.size(figure)[0] for figure in figures) + sum(extras) > room:
        narrower = [index for index, value in enumerate(values)
                    if font.size(short_coins(value))[0] < font.size(figures[index])[0]]
        if not narrower:
            break
        widest = max(narrower, key=lambda index: font.size(figures[index])[0])
        figures[widest] = short_coins(values[widest])
    return figures


class Face(pygame.font.Font):
    """A font that borrows any letter it lacks from a fallback cut. The bundled EB Garamond bold has no
    accented letters (Lübeck, Málaga, al-Mubāraka), so they come from the regular cut, drawn twice a
    pixel apart to stand as heavy as the bold beside them."""

    CACHED = 4000  # rendered lines kept for reuse: most of the desk's text is the same from frame to frame

    def __init__(self, path, size):
        super().__init__(path, size)
        self.fallback = None
        self.rendered = {}  # (text, antialias, colour, background) -> image; images are never drawn on
        self.box = pygame.image.tobytes(super().render("\ue000", False, (0, 0, 0)), "RGB")
        self.missing = {}
        self.footer_fits = {}  # fit_footer's results with this font, by (keys, room)

    def lacks(self, char):
        if char not in self.missing:
            drawn = pygame.image.tobytes(super().render(char, False, (0, 0, 0)), "RGB")
            self.missing[char] = ord(char) > 127 and drawn == self.box
        return self.missing[char]

    def runs(self, text):
        """The text in runs of letters this font has (True) and letters it borrows (False)."""
        runs = []
        for char in text:
            own = self.fallback is None or not self.lacks(char)
            if runs and runs[-1][1] == own:
                runs[-1][0] += char
            else:
                runs.append([char, own])
        return runs

    def size(self, text):
        runs = self.runs(text)
        if len(runs) <= 1 and (not runs or runs[0][1]):
            return super().size(text)
        width = sum(super(Face, self).size(run)[0] if own else self.fallback.size(run)[0] + 1 for run, own in runs)
        return width, self.get_height()

    def render(self, text, antialias, color, bgcolor=None):
        key = text, antialias, tuple(color), bgcolor and tuple(bgcolor)
        image = self.rendered.pop(key, None)
        if image is None:
            image = self.render_runs(text, antialias, color, bgcolor)
            if len(self.rendered) >= self.CACHED:
                del self.rendered[next(iter(self.rendered))]  # the line least recently drawn
        self.rendered[key] = image  # last in, as the most recently drawn
        return image

    def render_runs(self, text, antialias, color, bgcolor=None):
        runs = self.runs(text)
        if len(runs) <= 1 and (not runs or runs[0][1]):
            return super().render(text, antialias, color, bgcolor)
        surface = pygame.Surface(self.size(text), pygame.SRCALPHA)
        if bgcolor is not None:
            surface.fill(bgcolor)
        x, drop = 0, self.get_ascent() - self.fallback.get_ascent()
        for run, own in runs:
            if own:
                image = super().render(run, antialias, color)
                surface.blit(image, (x, 0))
            else:
                image = self.fallback.render(run, antialias, color)
                surface.blit(image, (x, drop))
                surface.blit(image, (x + 1, drop))
            x += image.get_width() + (0 if own else 1)
        return surface


def load_fonts():
    def face(name, size):
        font = Face(FONT_DIR / name, size)
        if "Bold" in name and (FONT_DIR / name.replace("Bold", "Regular")).exists():
            font.fallback = pygame.font.Font(FONT_DIR / name.replace("Bold", "Regular"), size)
        return font

    return {
        "title": face("EBGaramond12-Bold.ttf", 50),
        "heading": face("EBGaramondSC12-Regular.ttf", 30),
        "body": face("EBGaramond12-Regular.ttf", 31),
        "bold": face("EBGaramond12-Bold.ttf", 31),
        "italic": face("EBGaramond12-Italic.ttf", 27),
        "small": face("EBGaramond12-Regular.ttf", 25),
        "tiny": face("EBGaramond12-Regular.ttf", 20),
        "skill": face("EBGaramond12-Regular.ttf", 14),  # the words under the sidebar's skill tiles
        "skill_bold": face("EBGaramond12-Bold.ttf", 14),
        "market_title": face("EBGaramond12-Bold.ttf", 64),
        # The painted helm plate: its state in Source Serif capitals, what to do in its italic (Roger's choice).
        "plate": face("SourceSerif4Display-Bold.ttf", 32),
        "plate_small": face("SourceSerif4Display-Bold.ttf", 25),
        "plate_tiny": face("SourceSerif4Display-Bold.ttf", 20),
        "plate_italic": face("SourceSerif4-SemiboldItalic.ttf", 25),
        "plate_italic_small": face("SourceSerif4-SemiboldItalic.ttf", 19),
        # Chart lettering.
        "sea": face("EBGaramond12-Italic.ttf", 46),
        "land": face("EBGaramond12-Italic.ttf", 36),
        "label_small": face("EBGaramond12-Italic.ttf", 27),
    }


def chart_fonts(fonts):
    return {"sea": fonts["sea"], "land": fonts["land"], "small": fonts["label_small"]}


def text(surface, font, value, position, color=INK, anchor="topleft"):
    image = font.render(value, True, color)
    rect = image.get_rect(**{anchor: position})
    surface.blit(image, rect)
    return rect


SIDEBAR_ART = Path(__file__).resolve().parent / "assets" / "sidebar"  # Roger's painted sidebar, where present
SIDEBAR_ICONS = ("hull", "lumber", "health", "fatigue", "food", "water", "hold", "crew", "sails", "morale")
_SIDEBAR = {}


def sidebar_art(name):
    """One of the sidebar's paintings, or None if it isn't there (the sidebar is then drawn as before)."""
    if name not in _SIDEBAR:
        path = SIDEBAR_ART / name
        _SIDEBAR[name] = pygame.image.load(str(path)) if path.exists() else None
    return _SIDEBAR[name]


def painted(name, size):
    image = sidebar_art(name)
    if image is None:
        return None
    if pygame.display.get_surface() is not None:
        image = image.convert_alpha() if name.endswith(".png") else image.convert()
    return pygame.transform.smoothscale(image, (round(size[0]), round(size[1])))


SKILL_WORDS = {  # each skill in the sidebar's row: its name, its key, and what it does
    "read_water": ("Read the water", "C", "A seaman reads the current from the water's colour and ripple; the "
                   "compass shows it while the reading holds."),
    "bowlines": ("Haul the bowlines", "W", "The bowlines hauled taut let her point closer to the wind for a "
                 "few hours."),
    "ready_about": ("Ready about", "K", "Put her about smartly onto the other tack, the same angle off the wind."),
    "plot_beat": ("Plot the beat", "B", "The navigator plots the tacks to reach a mark that lies into the wind."),
    "all_hands": ("All hands", "Q", "Every hand on deck: sails are handled faster, but the crew tires."),
    "reef": ("Reef", "Up / Down", "Reefs taken in to spare her in a blow; shake them out in fair weather."),
    "anchor": ("Anchor", "Space", "Riding at anchor: she holds her place, and the crew can rest."),
    "repair": ("Repair", "R", "The carpenter mends the hull over a few hours, even under way; a new mast takes "
               "most of a day, and only at anchor."),
}
SKILLS = ("read_water", "bowlines", "ready_about", "plot_beat", "all_hands", "reef", "anchor", "repair")


SKILL_LABELS = {  # the word under each skill's tile in the sidebar's row (Roger's mock-up)
    "read_water": "Current", "bowlines": "Bowlines", "ready_about": "Tack", "plot_beat": "Beat",
    "all_hands": "All hands", "reef": "Reef", "anchor": "Anchor", "repair": "Repair",
}
SKILL_TILE = (96, 68, 40)  # an idle skill's tile: dark oak
SKILL_ACTIVE = (23, 43, 69)  # a skill at work: Roger's navy, #172B45


def load_skill_art(size):
    """Roger's skill paintings (256 px, transparent) at size, shrunk in halves so their lines survive, or {} if
    any is missing."""
    import goods_art
    art = {}
    for key in SKILLS:
        image = sidebar_art(f"skills/{key}.png")
        if image is None:
            return {}
        if pygame.display.get_surface() is not None:
            image = image.convert_alpha()
        art[key] = goods_art.sized(image, size)
    return art


def enlarge(art):
    return pygame.transform.scale(art, (art.get_width() * PIXEL, art.get_height() * PIXEL))


# ---------------------------------------------------------------- icons

ICON_ROWS = {
    "hull": ("........M.", "........M.", "....SSS.M.", "...SSSS.M.", "..SSSSS.M.", "HHHHHHHHHH", ".HhhhhhhH.",
             "..HHHHHH.."),
    "health": (".RR..RR.", "RrRRRRRR", "RrRRRRRR", "RRRRRRRR", ".RRRRRR.", "..RRRR..", "...RR..."),
    "fatigue": ("......BB", ".....BbB", "....BBB.", "...BB...", "..BB....", ".BB.....", "BB......"),
    "food": ("...kk...", "..k..k..", "..SSSS..", ".SSsSSS.", "SSSsSSSS", "SSSSSSSS", "SSSSSSSS", ".SSSSSS."),
    "water": ("..JJJJ..", "...JJ...", "..JJJJ..", ".JjJJJJ.", ".JjJJJJ.", ".JJJJJJ.", "..JJJJ..", "...JJ..."),
    "lumber": ("PPPPPPPP", "pppppppp", "........", ".PPPPPPP", ".ppppppp", "........", "PPPPPPP.", "ppppppp."),
    "coins": ("..GGGG..", ".GgGGGG.", "GgGGGGGG", "GGGgGGGG", "GGGgGGGG", "GGGGGGGG", ".GGGGGG.", "..GGGG.."),
    "salt": ("........", "...WW...", "..WwWW..", "..WWWW..", ".WwWWWW.", ".WWWWWW.", "WWWWWWWW", "kkkkkkkk"),
    "cloth": ("..IIII..", ".IiIIII.", "IIiIIIIO", "IIIIIIIO", "IIIIIIIO", "IIIIIIIO", ".IIIIII.", "..IIII.."),
    "spices": ("...kk...", "..k..k..", "..CCCC..", ".CCcCCC.", "CCCcCCCC", "CCCCCCCC", "CCCCCCCC", ".CCCCCC."),
    # The regional goods (data/goods.toml).
    "grain": ("..y.y.y.", "..YyYyY.", "...YYY..", "....k...", "...kkk..", "..k.k.k.", ".k..k..k", "....k..."),
    "dates": ("....k...", "...k.k..", "..k...k.", ".Dd.Dd.D", "DdDDdDDd", ".DdDDdD.", "..DDdD..", "...DD..."),
    "frankincense": ("........", "..aA....", ".aAAa.aA", "..AAaAAa", ".aAaAAA.", "HHHHHHHH", ".HhhhhH.",
                     "..HHHH.."),
    "ivory": ("......O.", ".....OO.", "....OOs.", "...OOs..", "..OOs...", ".sOs....", "sOs.....", "Os......"),
    "wool": (".WsWsW..", "WsWWsWs.", "kkkkkkkk", "sWsWWsWs", "WWsWsWWs", "kkkkkkkk", "WsWWsWsW", ".sWsWWs."),
    "wine": (".MHHHHM.", "MhHhHHhM", "MMMMMMMM", "HhHHhHHH", "HhHHhHHH", "MMMMMMMM", "MhHhHHhM", ".MHHHHM."),
    "herring": (".FFF..F.", "FkffFFF.", ".FFF..F.", "........", "..FFF..F", ".FkffFFF", "..FFF..F", "........"),
    "iron": ("........", "..nnnn..", ".nNNNNn.", "NNNNNNNN", ".nnnnnn.", "nNNNNNNn", "NNNNNNNN", "........"),
    "furs": ("d......d", "DdDDDDdD", ".DDdDDD.", ".DdDDdD.", ".DDDdDD.", "DdD..DdD", "D......D", "........"),
    "wax": ("........", ".eeeeee.", "eEEEEEEe", "EEeEEEEE", "EEEEeEEE", "EEEEEEEE", ".EEEEEE.", "........"),
    "timber": ("...PP...", "..PbbP..", "..PbbP..", ".PPPPPP.", "PbbPPbbP", "PbbPPbbP", ".PP..PP.", "........"),
    "oil": ("..LLLL..", "...ll...", "..LlLL..", ".LlLLLL.", ".LlLLLL.", "..LLLL..", "...LL...", "....L..."),
    "fruit": ("....QQ..", "...QkQ..", "..vVvV..", ".VvVvVv.", "..VvVvV.", "...VvV..", "....V...", "........"),
    "silk": ("..RRRR..", ".RrRRRR.", "RRrRRRRw", "RRRrRRRw", "RRRRrRRw", "RRRRRrRw", ".RRRRRR.", "..RRRR.."),
    "leather": ("B......B", "BbBBBBbB", ".BbbbbB.", ".BbBBbB.", ".BbbbbB.", ".BBBBBB.", "B.B..B.B", "........"),
    # The captain's ledger (ledger_ui.py): its book, and a venture gone wrong.
    "ledger": (".RRRRRR.", "RSSSSSSR", "RSkkkkSR", "RSSSSSSR", "RSkkkkSR", "RSSSSSSR", "RRRRRRRR", ".RRRRRR."),
    "wreck": (".M........", "..M.......", "...M......", "..HHHHHHH.", "...HhhhhH.", "IiIiHHHiIi", "iIiIiIiIiI",
              ".........."),
    # The drinks that warm a crew in the cold (weather.toml, [comforts]), and the chandler's stores.
    "ale": ("........", ".ssss...", "BBBBBb..", "BbBBBB.B", "BbBBBB.B", "BbBBBBBB", "BBBBBB..", ".BBBB..."),
    "aqua_vitae": ("...kk...", "...ff...", "...FF...", "..FffF..", ".FfffFF.", ".FfFFFF.", ".FFFFFF.", "..FFFF.."),
    "vinegar": ("...kk...", "..LLLL..", ".LlLLLL.", "LlLLLLLL", "LlLLLLLL", "LLLLLLLL", ".LLLLLL.", "..kkkk.."),
    "remedies": ("..kkkk..", ".kSSSSk.", ".SSRRSS.", ".SRRRRS.", ".SSRRSS.", ".SSSSSS.", ".kkkkkk.", "........"),
    "awning": ("SSSSSSSSSS", "sSsSsSsSsS", "k........k", "k........k", "k........k", "HHHHHHHHHH", ".HhhhhhhH."),
    # The sky, in the title bar (weather.sky): sun and moon, cloud, squalls of rain, a storm, blowing dust.
    "sun": ("....g....", ".g..G..g.", "...GGG...", "..GGgGG..", "gGGgGGGGg", "..GGGGG..", "...GGG...", ".g..G..g.",
            "....g...."),
    "moon": ("..SSS....", ".SSs.....", "SSs......", "SSs......", "SSs......", ".SSs.....", "..SSSss.."),
    "sun_cloud": ("..g.g......", ".gGGGg.....", "gGGgGGWWW..", ".gGGWWwwwW.", "..gWwwwwwwW", "..WwwwwwwwW", "...nnnnnnn."),
    "moon_cloud": ("..SS.......", ".Ss........", "Ss....WWW..", "Ss..WWwwwW.", ".SsWwwwwwwW", "..WwwwwwwwW", "...nnnnnnn."),
    "cloud": ("....WWW....", "..WWwwwWW..", ".WwwwwwwwW.", "WwwwwwwwwwW", "WWWWWWWWWWW", ".nnnnnnnnn."),
    "rain": ("...nnnn....", ".nnNNNNnn..", "nNNNNNNNNn.", "NNNNNNNNNNN", ".NNNNNNNNN.", "..i..i..i..", ".i..i..i...",
             "i..i..i...."),
    "snow": ("...nnnn....", ".nnNNNNnn..", "nNNNNNNNNn.", "NNNNNNNNNNN", ".NNNNNNNNN.", "..w...w..w.", "w...w...w..",
             "..w...w...w"),
    "storm": ("...NNNN....", ".NNnnnnNN..", "NnnnnnnnnN.", "NNNNNNNNNNN", ".NNNEENNNN.", "...EE..i...", "..EEEE..i..",
              "....EE.....", "....E......"),
    "fog": ("...........", ".fffffff...", "...ffffffff", "Fffffff....", "....fffffff", ".FFFFFFFF..", "...ffffff..",
            "FFFFFFF...."),
    "haze": ("..aaaaaa...", "AAAAAAAAA..", "...aaaaaaaa", ".AAAAAAAAA.", "aaaaaa.....", "..AAAAAAAAA"),
    # The plate under the compass: lying at anchor, and moored to a bollard on the quay.
    "anchored": ("....nnn....", "....n.n....", "....nnn....", ".NnNNNNNnN.", ".....nN....", ".....nN....",
                 ".....nN....", "n....nN...n", "Nn...nN..nN", ".Nn..nN.nN.", "..NNNnNNN..", "....NNN...."),
    # The bowlines hauled taut (W): a square sail, its weather edge hauled down to the bow.
    "bowlines": ("..M........", "..MSSSS....", "..MSsSSSy..", "..MSSsSS.y.", "..MSSSSS..y", "..MSSSS...y",
                 "..M.......y", "HHHHHHHHHHH", ".HhhhhhhhH."),
    # The officers' orders: the beat plotted for a mark (B), and all hands on deck (Q).
    "beat": (".....kRR.", ".....kRr.", ".....k...", "....S....", "...S.....", "....S....", ".....S...", "....S....",
             "...S.....", "..S......"),
    "all_hands": (".kk...kk.", ".ss...ss.", "IIII.IIII", ".II...II.", ".II...II.", ".k.k.k.k."),
    "docked": ("..NNNN......", ".NnnnnN.....", "..NnNN......", "..NnNNsk....", "..NnNN.sk...", "..NnNN..sk..",
               "..NnNN...sk.", "..NnNN....sk", "PPPPPPPPPPPP", "pPPpPPPpPPPp"),
}
ICON_COLORS = {
    "M": (96, 64, 38), "S": (236, 226, 200), "H": (120, 76, 44), "h": (164, 112, 66), "R": (176, 46, 38),
    "r": (232, 128, 104), "B": (138, 96, 56), "b": (186, 140, 86), "k": (110, 80, 50), "s": (214, 196, 160),
    "J": (170, 98, 58), "j": (222, 150, 104), "P": (176, 124, 72), "p": (122, 82, 46), "G": (214, 170, 70),
    "g": (250, 226, 150), "W": (240, 238, 230), "w": (255, 255, 255), "I": (60, 74, 132), "i": (112, 132, 190),
    "O": (230, 220, 200), "C": (182, 74, 40), "c": (232, 138, 70),
    "Y": (200, 160, 70), "y": (236, 206, 122), "D": (104, 56, 30), "d": (150, 92, 50), "A": (206, 168, 96),
    "a": (240, 214, 156), "F": (128, 150, 164), "f": (196, 212, 220), "N": (66, 68, 78), "n": (124, 128, 140),
    "E": (224, 190, 84), "e": (246, 226, 150), "L": (132, 140, 52), "l": (186, 192, 96), "V": (96, 46, 86),
    "v": (150, 92, 136), "Q": (70, 112, 52),
}


def make_icon(name):
    rows = ICON_ROWS[name]
    art = pygame.Surface((max(len(row) for row in rows) + 2, len(rows) + 2), pygame.SRCALPHA)
    for y, row in enumerate(rows):
        for x, key in enumerate(row):
            if key != ".":
                art.set_at((x + 1, y + 1), ICON_COLORS[key])
    mask = pygame.mask.from_surface(art)
    ring = pygame.Mask(art.get_size())
    for step in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ring.draw(mask, step)
    ring.erase(mask, (0, 0))
    outlined = ring.to_surface(setcolor=(*INK, 255), unsetcolor=(0, 0, 0, 0))
    outlined.blit(art, (0, 0))
    return enlarge(outlined)


# ---------------------------------------------------------------- frames

def parchment(size, seed):
    width, height = size[0] // PIXEL, size[1] // PIXEL
    art = pygame.Surface((width, height))
    art.fill(PARCHMENT)
    random = Random(seed)
    for _ in range(width * height // 7):
        x, y = random.randrange(width), random.randrange(height)
        art.set_at((x, y), PARCHMENT_SHADE if random.random() < 0.7 else (242, 228, 194))
    # Darken toward the edges, as old paper browns where hands hold it.
    for inset, color in ((0, PARCHMENT_EDGE), (1, (198, 168, 120)), (2, PARCHMENT_SHADE), (3, (222, 200, 156))):
        pygame.draw.rect(art, color, (inset, inset, width - inset * 2, height - inset * 2), 1)
    return art


def wood_frame(art, rect, thickness, seed):
    random = Random(seed)
    x, y, w, h = rect
    pygame.draw.rect(art, WOOD, rect)
    for row in range(y, y + h):
        for column in range(x, x + w, 6):
            if random.random() < 0.18:
                art.fill(WOOD_GRAIN, (column + random.randint(0, 5), row, random.randint(2, 5), 1))
    pygame.draw.rect(art, WOOD_DARK, rect, 1)
    pygame.draw.line(art, WOOD_LIGHT, (x + 1, y + 1), (x + w - 2, y + 1))
    pygame.draw.line(art, WOOD_LIGHT, (x + 1, y + 1), (x + 1, y + h - 2))
    inner = pygame.Rect(x + thickness - 1, y + thickness - 1, w - 2 * thickness + 2, h - 2 * thickness + 2)
    pygame.draw.rect(art, BRASS_DARK, inner, 1)
    pygame.draw.rect(art, BRASS, inner.inflate(-2, -2), 1)
    pygame.draw.line(art, BRASS_LIGHT, (inner.x + 1, inner.y + 1), (inner.right - 2, inner.y + 1))
    # Brass corner plates with rivets.
    for cx, cy in ((x, y), (x + w - 9, y), (x, y + h - 9), (x + w - 9, y + h - 9)):
        pygame.draw.rect(art, BRASS_DARK, (cx, cy, 9, 9))
        pygame.draw.rect(art, BRASS, (cx + 1, cy + 1, 7, 7))
        pygame.draw.line(art, BRASS_LIGHT, (cx + 1, cy + 1), (cx + 7, cy + 1))
        for rx, ry in ((2, 2), (6, 2), (2, 6), (6, 6)):
            art.set_at((cx + rx, cy + ry), BRASS_DARK)
    return inner.inflate(-2, -2)


def framed_panel(size, seed, border=5):
    width, height = size[0] // PIXEL, size[1] // PIXEL
    art = pygame.Surface((width, height))
    inner = wood_frame(art, pygame.Rect(0, 0, width, height), border, seed)
    paper = parchment((inner.width * PIXEL, inner.height * PIXEL), seed + 1)
    art.blit(paper, inner.topleft)
    return enlarge(art), pygame.Rect(inner.x * PIXEL, inner.y * PIXEL, inner.width * PIXEL, inner.height * PIXEL)


def rope_divider(width):
    # A twisted rope: alternating light and dark strands on a 3-pixel lay.
    art = pygame.Surface((width // PIXEL, 3), pygame.SRCALPHA)
    for x in range(art.get_width()):
        phase = x % 4
        art.set_at((x, 0), (150, 114, 70) if phase in (0, 1) else (100, 72, 44))
        art.set_at((x, 1), (196, 158, 104) if phase in (1, 2) else (126, 92, 56))
        art.set_at((x, 2), (150, 114, 70) if phase in (2, 3) else (88, 62, 38))
    return enlarge(art)


def desk_backdrop(footer_y=None):
    """The desk everything is set in: dark oak planks with long grain, a knot here and there, butts nailed
    with brass, and a studded brass rail just above footer_y (screen pixels), where the keys are listed."""
    width, height = CANVAS_SIZE[0] // PIXEL, CANVAS_SIZE[1] // PIXEL
    art = pygame.Surface((width, height))
    random = Random(11)
    y = 0
    while y < height:
        plank = random.randint(26, 34)
        art.fill(DESK[2], (0, y, width, plank))
        for _ in range(width * plank // 16):
            length = random.randint(6, 40)
            art.fill(DESK[1] if random.random() < 0.6 else DESK[3],
                     (random.randrange(width), y + random.randrange(1, plank - 1), length, 1))
        for _ in range(random.randint(0, 2)):
            kx, ky = random.randrange(width), y + random.randrange(6, plank - 6)
            pygame.draw.ellipse(art, DESK[1], (kx - 5, ky - 2, 10, 5))
            pygame.draw.ellipse(art, DESK[0], (kx - 2, ky - 1, 4, 2))
        art.fill(DESK[4], (0, y, width, 1))  # the plank's lit edge
        art.fill(DESK[0], (0, y + plank - 1, width, 1))  # the seam
        butt = random.randrange(80, width - 80)
        art.fill(DESK[0], (butt, y, 1, plank))
        for nx in (butt - 3, butt + 3):
            for ny in (y + 4, y + plank - 5):
                art.set_at((nx, ny), BRASS)
                art.set_at((nx + 1, ny + 1), BRASS_DARK)
        y += plank
    if footer_y is None:
        return enlarge(art)
    rail = footer_y // PIXEL - 6
    art.fill(BRASS_DARK, (0, rail, width, 4))
    art.fill(BRASS, (0, rail + 1, width, 2))
    art.fill(BRASS_LIGHT, (0, rail, width, 1))
    for x in range(6, width, 24):
        art.set_at((x, rail + 1), BRASS_LIGHT)
        art.set_at((x + 1, rail + 2), BRASS_DARK)
    return enlarge(art)


def title_bar(size):
    """The strip across the top of the desk: a wood frame with brass beading round a darker inset panel."""
    width, height = size[0] // PIXEL, size[1] // PIXEL
    art = pygame.Surface((width, height))
    inner = wood_frame(art, pygame.Rect(0, 0, width, height), 4, 5)
    random = Random(5)
    art.fill(DESK[1], inner)
    for _ in range(inner.width * inner.height // 10):
        art.fill(DESK[0] if random.random() < 0.5 else DESK[2],
                 (inner.x + random.randrange(inner.width), inner.y + random.randrange(inner.height),
                  random.randint(3, 14), 1))
    art.fill(DESK[0], (inner.x, inner.y, inner.width, 1))
    return enlarge(art)


# How the plate under the compass reads: how she sails, a caution (yellow) of what is coming or wearing on
# her, or trouble (red) to act on now.
FINE, CAUTION, TROUBLE = 0, 1, 2
LACQUER = {CAUTION: ((198, 150, 40), (230, 190, 84), (146, 104, 22)),  # body, its lit top edge, its shadowed foot
           TROUBLE: ((122, 30, 22), (164, 52, 36), (84, 18, 14))}


def helm_plate(size, level):
    """The plate under the compass: lacquer in a brass rim, yellow for a caution and red for trouble, or worn
    parchment when all is well."""
    width, height = size[0] // PIXEL, size[1] // PIXEL
    art = pygame.Surface((width, height), pygame.SRCALPHA)
    rect = art.get_rect()
    if level in LACQUER:
        body, lit, shadow = LACQUER[level]
        pygame.draw.rect(art, BRASS_DARK, rect)
        pygame.draw.rect(art, BRASS, rect.inflate(-2, -2))
        pygame.draw.line(art, BRASS_LIGHT, (1, 1), (width - 2, 1))
        lacquer = rect.inflate(-6, -6)
        pygame.draw.rect(art, body, lacquer)
        pygame.draw.line(art, lit, lacquer.topleft, (lacquer.right - 1, lacquer.top))
        pygame.draw.line(art, shadow, (lacquer.left, lacquer.bottom - 1), (lacquer.right - 1, lacquer.bottom - 1))
    else:
        pygame.draw.rect(art, PARCHMENT_EDGE, rect)
        pygame.draw.rect(art, PARCHMENT_SHADE, rect.inflate(-2, -2))
        pygame.draw.line(art, (226, 206, 164), (1, 1), (width - 2, 1))
    return enlarge(art)


POINTS_OF_SAIL = ((25, "Running before the wind"), (70, "Broad reach"), (110, "Beam reach"), (150, "Close-hauled"),
                  (181, "Head to wind"))
WEARY = 55  # fatigue at which the crew are called weary
TIRING = 35  # and at which the plate cautions that they are tiring
DAMAGED = 70  # a hull below this (but not yet leaking) is a caution
MUTINOUS = 10  # morale at or below which the plate warns of mutiny
LOW_STORES = 24  # hours of food or water left at which the plate cautions
WORKING_STRAIN = 15  # strain at which the rig is working hard, short of straining (30)
NEAR_PRESS = 0.95  # press at the edge of her limit, short of overpressed (1); a fresh beam reach runs about 0.9
PLATE_LINE = 32  # a line of the plate's words; the plate adds 12 above and below


def helm_note(voyage):
    """What the plate under the compass says, and how grave it is (FINE, CAUTION or TROUBLE): the worst thing
    wrong with her and what to do about it, else what is coming or wearing on her, else how she lies or sails."""
    words = trouble_note(voyage)
    if words:
        return words, TROUBLE
    words = caution_note(voyage)
    if words:
        return words, CAUTION
    return state_note(voyage), FINE


def trouble_note(voyage):
    """Trouble to act on now, as the plate's words, or ''."""
    vessel = voyage.vessel
    if voyage.leaking or voyage.dismasted:
        need = voyage.repair_lumber if voyage.hull < MAX_HULL else voyage.mast_lumber
        what = "Leaking" if voyage.leaking else "Dismasted"
        return f"{what}  ·  {'Repair her (R)' if voyage.lumber >= need else 'Make port for lumber'}"
    empty = [product.name.lower() for product in SUPPLIES if not voyage.hold.owned(product)]
    if empty:
        return f"No {' or '.join(empty)} aboard  ·  {'Buy at the market (T)' if voyage.docked else 'Make port'}"
    if voyage.company and voyage.morale <= MUTINOUS:
        return "Mutiny brewing  ·  Pay them, feed them"
    if voyage.docked or voyage.anchored:
        return ""
    if voyage.aground:
        return f"Aground, {ceil(voyage.aground)} h  ·  Kedge off (Space)"
    if warning := heavy_weather(voyage):
        return warning
    if voyage.alone() and vessel.sails and not voyage.docked:  # the canvas comes in by itself
        if trim_of(voyage).luffing:  # too close to the wind to draw: alone, she needs telling most of all
            return "No crew, luffing  ·  Bear away, then tack"
        return "No crew  ·  Creep to port close-reefed"
    if vessel.sails:
        if voyage.strain >= 30:
            return "Straining  ·  Take in a reef (Down)"
        if voyage.pressure() > 1:
            return "Overpressed  ·  Take in a reef (Down)"
        if trim_of(voyage).luffing:
            return "Luffing  ·  Bear away"
    if voyage.crew < vessel.crew_min and vessel.sails:
        return "Short-handed  ·  Sign on hands at an inn"
    if voyage.fatigue >= WEARY:
        return "Crew weary  ·  Rest them in port"
    return ""


def caution_note(voyage):
    """What is coming, or wearing on her, before it is trouble, as the plate's words, or ''. A gale or storm
    shows here only once a navigator aboard (or you) has read it in the sky, hours before it comes."""
    from ledger import stores_hours  # the ledger reckons the stores; it draws on nothing of the desk's
    vessel = voyage.vessel
    coming = voyage.foreseen()
    if coming is not None and coming.length() >= GALE and not voyage.anchored:
        what, where = "Storm" if coming.length() >= STORM else "Gale", compass(-coming)
        if voyage.docked:
            return f"{what} foreseen from the {where}  ·  Bide in port"
        if not ready_for(voyage, coming.length()):
            advice = "Make for an anchorage" if what == "Storm" else "Close-reef in good time"
            return f"{what} foreseen from the {where}  ·  {advice}"
    if stores_hours(voyage) < LOW_STORES:
        return f"Stores for under a day  ·  {'Buy at the market (T)' if voyage.docked else 'Make port'}"
    if voyage.hold.coins < voyage.wages_to_payday:
        when = "dawn's" if voyage.hold.coins < voyage.dawn_wages else "Sunday's"
        return f"Can't pay {when} wages  ·  {'Sell, or draw coin' if voyage.docked else 'Unpaid, they lose heart'}"
    if voyage.owed and voyage.company:
        return f"Wages owed  ·  {'Make amends at the inn' if voyage.docked else 'Their heart won' + chr(39) + 't mend'}"
    if voyage.company and voyage.morale <= MORALE["steal"]:
        return "Crew sullen  ·  Deserters will rob you"
    if voyage.company and voyage.morale <= MORALE["desert"]:
        return f"Crew discontent  ·  {'Pay and feed them well' if voyage.docked else 'Hands may desert ashore'}"
    if voyage.hull < DAMAGED:
        if voyage.docked:
            return "Hull damaged  ·  Repair at the shipyard (T)"
        return f"Hull damaged  ·  {'Repair her (R)' if voyage.lumber >= voyage.repair_lumber else 'Make port'}"
    if voyage.docked or voyage.anchored:
        return ""
    if seaway.excess(voyage.sea_state(), vessel):
        return f"Sea {seaway.NAMES[voyage.sea_state()]} for her  ·  Keep under the land"
    if vessel.sails and (voyage.strain >= WORKING_STRAIN or voyage.pressure() > NEAR_PRESS):
        return "Rig working hard  ·  Ready to reef"
    if voyage.fatigue >= TIRING:
        return "Crew tiring  ·  Rest them soon"
    return ""


def state_note(voyage):
    """How she lies or sails, when nothing is amiss."""
    vessel = voyage.vessel
    if voyage.docked:
        return "Alongside the quay  ·  T opens the port"
    if voyage.anchored:
        return "At anchor  ·  Space weighs it"
    if not vessel.sails:
        return "Under paddle"
    if voyage.wind.length() < 0.3:
        return "Becalmed"
    point = voyage.point_of_sail()
    name = next(name for limit, name in POINTS_OF_SAIL if point < limit)
    if voyage.course is not None:
        return f"{name}  ·  {'Beating for your mark' if voyage.beating and voyage.beating_up() else 'For your mark'}"
    return f"{name}  ·  {SAIL_SETTINGS[voyage.sail]}"


def ready_for(voyage, strength):
    """Whether she is ready for a wind of this strength: at anchor; close-reefed for a gale; for a storm,
    close-reefed and running before it."""
    if voyage.anchored:
        return True
    if not voyage.vessel.sails or voyage.sail != 0:
        return False
    return strength < STORM or voyage.point_of_sail() < POINTS_OF_SAIL[0][0]


def heavy_weather(voyage):
    """A gale or a storm coming or blowing while she is unready for it, as the plate's words, or ''. The log
    names a spell as it begins; the wind takes hours to build toward it, and the plate warns all that while.
    Close-reefed she is ready for a gale; a storm she rides out at anchor, or runs before close-reefed."""
    # The steady wind, not its gusts, so the plate and the sidebar's words name the same wind.
    wind = voyage.wind_mean if voyage.wind_mean is not None else voyage.wind
    goal = voyage.wind_goal if voyage.wind_goal is not None else wind
    strength = max(wind.length(), goal.length())
    if strength < GALE or ready_for(voyage, strength):
        return ""
    storm = strength >= STORM
    blowing = wind.length() >= (STORM if storm else GALE)
    where = compass(-(wind if blowing else goal))
    if not voyage.vessel.sails:
        advice = "Anchor (Space)"
    elif not storm:
        advice = "Close-reef (Down) or anchor (Space)"
    else:
        advice = "Anchor (Space) or run before it" if voyage.sail == 0 else "Anchor (Space) or run close-reefed"
    what = "Storm" if storm else "Gale"
    coming = "" if blowing else " coming" if storm else " making up"
    return f"{what}{coming} from the {where}  ·  {advice}"


def plate_lines(fonts, words, room):
    """The plate's words as (font, line) pairs: one line if it fits room pixels, else the trouble above and
    what to do below, each in the smaller face if it still runs too wide."""
    lines = [words] if fonts["italic"].size(words)[0] <= room else words.split("  ·  ")
    return [(fonts["italic"] if fonts["italic"].size(line)[0] <= room else fonts["small"], line) for line in lines]


def chart_frame(chart_size):
    """The wood and brass frame round the chart, with a paper margin for the degree scale."""
    width, height = chart_size[0] + FRAME * 2, chart_size[1] + FRAME * 2
    art = pygame.Surface((width // PIXEL, height // PIXEL), pygame.SRCALPHA)
    inner = wood_frame(art, pygame.Rect(0, 0, art.get_width(), art.get_height()), 6, 3)
    pygame.draw.rect(art, PARCHMENT, inner)
    chart_art = pygame.Rect(FRAME // PIXEL, FRAME // PIXEL, chart_size[0] // PIXEL, chart_size[1] // PIXEL)
    pygame.draw.rect(art, INK, chart_art.inflate(2, 2), 1)
    art.fill((0, 0, 0, 0), chart_art)
    return enlarge(art)


class DegreeScale:
    """The neatline's alternating half-degree bars and whole-degree labels, for whatever is in view."""

    def __init__(self, chart_rect, fonts):
        self.rect = chart_rect
        self.font = fonts["tiny"]
        self.labels = {}

    def label(self, value, turned):
        if (value, turned) not in self.labels:
            image = self.font.render(value, True, INK)
            self.labels[value, turned] = pygame.transform.rotate(image, 90) if turned else image
        return self.labels[value, turned]

    def draw(self, canvas, bounds):
        west, south, east, north = bounds
        rect = self.rect
        # The static frame under this is plain paper, so only the ink needs drawing.
        lon_x = lambda lon: rect.x + (lon - west) / (east - west) * rect.width
        lat_y = lambda lat: rect.y + (north - lat) / (north - south) * rect.height
        half = int(west * 2)
        while half / 2 < east:
            x0, x1 = max(rect.x, lon_x(half / 2)), min(rect.right, lon_x((half + 1) / 2))
            if x1 > x0 and half % 2 == 0:
                for y in (rect.y - 9, rect.bottom + 3):
                    canvas.fill(INK, (round(x0), y, round(x1 - x0), 6))
            half += 1
        half = int(south * 2)
        while half / 2 < north:
            y0, y1 = max(rect.y, lat_y((half + 1) / 2)), min(rect.bottom, lat_y(half / 2))
            if y1 > y0 and half % 2 == 0:
                for x in (rect.x - 9, rect.right + 3):
                    canvas.fill(INK, (x, round(y0), 6, round(y1 - y0)))
            half += 1
        for longitude in range(int(west) + 1, int(east) + 1):
            x = lon_x(longitude)
            if rect.x + 30 < x < rect.right - 30:
                image = self.label(f"{longitude}°E", False)
                for y in (rect.y - 21, rect.bottom + 21):
                    canvas.blit(image, image.get_rect(center=(x, y)))
        for latitude in range(int(south) + 1, int(north) + 1):
            y = lat_y(latitude)
            if rect.y + 30 < y < rect.bottom - 30:
                image = self.label(f"{latitude}°N", True)
                for x in (rect.x - 21, rect.right + 21):
                    canvas.blit(image, image.get_rect(center=(x, y)))


# ---------------------------------------------------------------- the helm dial

class PaintedDials:
    """Roger's compass with cardinal windows: the course needle turns over a fixed face, and two insets near its
    foot show the wind now and the wind the navigator reads ahead, relative to the ship (a still silhouette, bow
    up), so you see which part of the hull it strikes. The current, when read, is a teal arrow across the face."""

    SIZE = 240  # screen pixels across
    ART = 800  # Roger's layout, in pixels of his 800 canvas
    INSETS = {"wind": (195, 625), "ahead": (605, 625)}
    INSET = 154

    def __init__(self):
        k = self.SIZE / self.ART
        load = lambda name, size: painted(f"gauges/inset/{name}.png", (size, size))
        self.face = load("compass-with-insets", self.SIZE)
        self.needle = load("course-needle", self.SIZE)
        small = round(self.INSET * k)
        self.markers = {"wind": load("current-wind-marker", small), "ahead": load("projected-wind-marker", small)}
        self.ship = load("wind-ship", small)
        self.turns = {}  # turned overlays by (image's id, whole degrees), least recently shown first

    @staticmethod
    def present():
        return all(sidebar_art(f"gauges/inset/{name}.png") is not None for name in
                   ("compass-with-insets", "course-needle", "current-wind-marker", "projected-wind-marker",
                    "wind-ship"))

    TURNS_KEPT = 96  # turned overlays kept, the least recently shown let go first

    def turned(self, image, bearing, center):
        """An overlay turned clockwise by a compass bearing, to the nearest degree, about its own centre. The
        turned images are kept, since a smooth turn costs a fifth of a millisecond and the bearing seldom moves
        a whole degree between frames."""
        key = id(image), round(bearing) % 360
        turned = self.turns.pop(key, None)
        if turned is None:
            turned = pygame.transform.rotozoom(image, -key[1], 1)
            if len(self.turns) >= self.TURNS_KEPT:
                del self.turns[next(iter(self.turns))]
        self.turns[key] = turned  # last shown, last let go
        return turned, turned.get_rect(center=center)

    def inset(self, centre, key):
        k = self.SIZE / self.ART
        x, y = self.INSETS[key]
        return (round(centre[0] + (x - self.ART / 2) * k), round(centre[1] + (y - self.ART / 2) * k))

    def draw(self, surface, centre, heading, wind, current, predicted, mean=None, goal=None):
        surface.blit(self.face, self.face.get_rect(center=centre))
        if mean is not None:
            self.draw_window(surface, centre, mean, goal)
        if current is not None and current.length_squared():
            direction = current.normalize()
            across = Vector2(-direction.y, direction.x)
            mid = Vector2(centre)
            head = mid + direction * (self.SIZE * 0.22)
            pygame.draw.line(surface, CURRENT_TEAL, mid, head, 4)
            pygame.draw.polygon(surface, CURRENT_TEAL, (head + direction * 8, head - direction * 6 + across * 7,
                                                        head - direction * 6 - across * 7))
        bearing = (heading + 90) % 360
        surface.blit(*self.turned(self.needle, bearing, centre))
        for key, vector in (("wind", wind), ("ahead", predicted)):
            at = self.inset(centre, key)
            if vector is not None and vector.length_squared():
                # Wind-from bearing less the ship's heading: 0 on the bow, 90 starboard, 270 port (Roger's notes).
                source = (degrees_of(-vector) + 90) % 360
                surface.blit(*self.turned(self.markers[key], (source - bearing) % 360, at))
            surface.blit(self.ship, self.ship.get_rect(center=at))


    WINDOW_SPAN = 48  # degrees across the wind window
    WINDOW_RADII = (0.42, 0.70)  # its inner and outer edge, as parts of the dial's half width
    BLINK_MS = 1100  # one blink of the border, bright to dark and back

    def window_points(self, centre, bearing):
        """The wedge of the wind window round a compass bearing, on the dial at centre."""
        half = self.SIZE / 2
        inner, outer = (radius * half for radius in self.WINDOW_RADII)
        steps = [bearing - self.WINDOW_SPAN / 2 + self.WINDOW_SPAN * i / 8 for i in range(9)]
        at = lambda angle, radius: Vector2(centre) + Vector2(0, -radius).rotate(angle)
        return [at(angle, outer) for angle in steps] + [at(angle, inner) for angle in reversed(steps)]

    def draw_window(self, surface, centre, mean, goal):
        """Roger's wind window: a wedge on the dial at the bearing the wind blows from, filled with the colour of
        the steady wind's band (near-calm to storm). While the wind is on its way into another band, the wedge's
        border blinks slowly in that band's colour; only the thin border blinks, never the fill."""
        if not mean.length_squared():
            return
        bearing = (degrees_of(-mean) + 90) % 360
        points = self.window_points(centre, bearing)
        now = wind_band(mean.length())
        shade = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
        pygame.draw.polygon(shade, (*WIND_BANDS[now][1], 215), points)
        pygame.draw.polygon(shade, (*darker(WIND_BANDS[now][1]), 230), points, 2)
        coming = wind_band(goal.length()) if goal is not None else now
        if coming != now:
            phase = pygame.time.get_ticks() % self.BLINK_MS / self.BLINK_MS
            glow = round(255 * (0.5 - 0.5 * cos(2 * pi * phase)))
            pygame.draw.polygon(shade, (*WIND_BANDS[coming][1], glow), points, 4)
        k = self.SIZE / self.ART
        for key in self.INSETS:  # the two insets' brass discs lie over the window
            pygame.draw.circle(shade, (0, 0, 0, 0), self.inset(centre, key), round(self.INSET * k / 2) + 3)
        surface.blit(shade, (0, 0))


WIND_BANDS = (  # Roger's five wind bands on the compass window: the scale's names in each, and its colour
    ("Near-calm", (242, 239, 228), ("Calm", "Light airs")),
    ("Light breeze", (150, 192, 218), ("Light breeze", "Gentle breeze", "Moderate breeze")),
    ("Strong breeze", (58, 96, 152), ("Fresh breeze", "Strong breeze")),
    ("Gale", (188, 152, 204), ("Gale",)),
    ("Storm", (96, 64, 124), ("Storm",)),
)


def wind_band(strength):
    """Which of the compass window's five bands a wind of this strength falls in, from 0 (near-calm)."""
    name = name_for(strength)
    return next(index for index, (_band, _colour, names) in enumerate(WIND_BANDS) if name in names)


def darker(colour, by=0.6):
    return tuple(round(part * by) for part in colour)


def degrees_of(vector):
    from math import atan2, degrees
    return degrees(atan2(vector.y, vector.x))


class Dial:
    SIZE = 66  # art pixels; 198 on screen

    def __init__(self, fonts):
        s = self.SIZE
        c = s // 2
        art = pygame.Surface((s, s), pygame.SRCALPHA)
        pygame.draw.circle(art, INK, (c, c), c - 1)
        pygame.draw.circle(art, BRASS_DARK, (c, c), c - 2)
        pygame.draw.circle(art, BRASS, (c, c), c - 3)
        pygame.draw.circle(art, BRASS_LIGHT, (c - 1, c - 1), c - 4, 1)
        pygame.draw.circle(art, BRASS_DARK, (c, c), c - 6)
        pygame.draw.circle(art, PARCHMENT, (c, c), c - 7)
        # A sixteen-point rose: cardinal points long, alternating ink and red.
        for index in range(16):
            direction = Vector2(0, -1).rotate(index * 22.5)
            across = Vector2(-direction.y, direction.x)
            reach = (c - 11) if index % 4 == 0 else (c - 17) if index % 2 == 0 else (c - 21)
            width = 3.2 if index % 4 == 0 else 2.4 if index % 2 == 0 else 1.6
            tip = Vector2(c, c) + direction * reach
            dark = RUBRIC if index == 0 else INK if index % 4 == 0 else INK_SOFT
            pygame.draw.polygon(art, dark, (Vector2(c, c) + across * width, tip, Vector2(c, c)))
            pygame.draw.polygon(art, PARCHMENT_EDGE if index % 4 else (206, 176, 126),
                                (Vector2(c, c) - across * width, tip, Vector2(c, c)))
        for index in range(32):
            direction = Vector2(0, -1).rotate(index * 11.25)
            inner = c - 9 if index % 2 else c - 10
            pygame.draw.line(art, INK_SOFT, Vector2(c, c) + direction * inner, Vector2(c, c) + direction * (c - 8))
        pygame.draw.circle(art, BRASS, (c, c), 2)
        self.face = art
        self.painted_face = painted("compass-dial.png", (s * PIXEL, s * PIXEL))  # Roger's dial, if present
        if self.painted_face is not None:
            self.face = pygame.Surface((s, s), pygame.SRCALPHA)  # the arrows and needle only, over the painting
        self.letters = [(letter, fonts["small"].render(letter, True, RUBRIC if letter == "N" else INK))
                        for letter in "NESW"]

    def draw(self, surface, center, heading, wind, current, predicted=None):
        s, c = self.SIZE, self.SIZE // 2
        art = self.face.copy()
        mid = Vector2(c, c)
        # The predicted wind, as the navigator reads it ahead: a pale dotted arrow under the wind's own.
        if predicted is not None and predicted.length_squared():
            direction = predicted.normalize()
            across = Vector2(-direction.y, direction.x)
            head = mid + direction * (c - 4)
            for step in range(-(c - 6), c - 9, 4):
                spot = mid + direction * step
                pygame.draw.line(art, PREDICTED_BLUE, spot, spot + direction * 2)
            pygame.draw.polygon(art, PREDICTED_BLUE, (head, head - direction * 5 + across * 3,
                                                     head - direction * 5 - across * 3), 1)
        # Wind: a blue arrow on the rim, pointing the way the wind blows.
        if wind.length_squared():
            direction = wind.normalize()
            tail, head = mid - direction * (c - 4), mid + direction * (c - 4)
            pygame.draw.line(art, WIND_BLUE, tail, head)
            across = Vector2(-direction.y, direction.x)
            pygame.draw.polygon(art, WIND_BLUE, (head, head - direction * 5 + across * 3, head - direction * 5 - across * 3))
        if current is not None and current.length_squared():
            direction = current.normalize()
            head = mid + direction * (c - 16)
            across = Vector2(-direction.y, direction.x)
            pygame.draw.line(art, CURRENT_TEAL, mid, head, 2)
            pygame.draw.polygon(art, CURRENT_TEAL, (head + direction * 2, head - direction * 3 + across * 3,
                                                    head - direction * 3 - across * 3))
        # The heading needle: a gilt pointer with a dark tail.
        direction = Vector2(1, 0).rotate(heading)
        across = Vector2(-direction.y, direction.x)
        tip, tail = mid + direction * (c - 13), mid - direction * 12
        pygame.draw.polygon(art, INK, (tip + direction, mid + across * 4.4, tail, mid - across * 4.4))
        pygame.draw.polygon(art, BRASS_LIGHT, (tip, mid + across * 3.2, mid, mid - across * 3.2))
        pygame.draw.polygon(art, BRASS_DARK, (tail, mid + across * 3.2, mid, mid - across * 3.2))
        pygame.draw.circle(art, INK, mid, 2)
        image = enlarge(art)
        rect = image.get_rect(center=center)
        if self.painted_face is not None:
            surface.blit(self.painted_face, rect)
        surface.blit(image, rect)
        for (letter, rendered), offset in zip(self.letters, ((0, -1), (1, 0), (0, 1), (-1, 0))):
            spot = Vector2(center) + Vector2(offset) * (rect.width / 2 + 16)
            surface.blit(rendered, rendered.get_rect(center=spot))


# ---------------------------------------------------------------- gauges

WORN_PURPLE = (120, 56, 138)  # long-term fatigue, at the base of the fatigue bar (Roger)


def gauge(surface, rect, ratio, fill, empty=(206, 184, 140), base=None):
    """A gauge filled to ratio; base, if given, is (ratio, colour) of a part laid from the gauge's start over the
    fill, such as the long-term fatigue at the base of the fatigue bar."""
    if sidebar_art("panel-backing.jpg") is not None:
        return smooth_gauge(surface, rect, ratio, fill, empty, base)
    return pixel_gauge(surface, rect, ratio, fill, empty, base)


def smooth_gauge(surface, rect, ratio, fill, empty, base=None):
    """A gauge to sit with the painted sidebar: a rounded inked tube, filled with a lit top edge, and four ticks."""
    radius = rect.height // 2
    pygame.draw.rect(surface, empty, rect, border_radius=radius)
    for share, colour in ((ratio, fill), base or (0, fill)):
        filled = round(rect.width * max(0.0, min(1.0, share)))
        if filled:
            bar = pygame.Rect(rect.x, rect.y, max(filled, rect.height), rect.height)
            pygame.draw.rect(surface, colour, bar, border_radius=radius)
            light = tuple(min(255, channel + 50) for channel in colour)
            pygame.draw.line(surface, light, (bar.x + radius, bar.y + 2), (bar.right - radius, bar.y + 2), 2)
    for x in range(rect.x + rect.width // 4, rect.right - 2, rect.width // 4):
        pygame.draw.line(surface, INK_SOFT, (x, rect.bottom - 4), (x, rect.bottom - 2), 1)
    pygame.draw.rect(surface, INK, rect, 2, border_radius=radius)


def pixel_gauge(surface, rect, ratio, fill, empty=(206, 184, 140), base=None):
    art = pygame.Surface((rect.width // PIXEL, rect.height // PIXEL))
    art.fill(INK)
    inner = pygame.Rect(1, 1, art.get_width() - 2, art.get_height() - 2)
    art.fill(empty, inner)
    for share, colour in ((ratio, fill), base or (0, fill)):
        filled = round(inner.width * max(0.0, min(1.0, share)))
        if filled:
            art.fill(colour, (1, 1, filled, inner.height))
            light = tuple(min(255, channel + 40) for channel in colour)
            art.fill(light, (1, 1, filled, 1))
    for x in range(1 + inner.width // 4, inner.right, inner.width // 4):
        art.set_at((x, inner.bottom - 1), INK_SOFT)
    surface.blit(enlarge(art), rect)


# ---------------------------------------------------------------- the ship's log

LOG_SIZE = 400  # entries the log keeps, newest first: the sidebar shows the latest, the ledger them all


def clipped(font, words, width):
    """Words cut short with an ellipsis to fit a width, on one line."""
    if font.size(words)[0] <= width:
        return words
    low, high = 0, len(words)  # the longest start that fits with its ellipsis, found by halving
    while low < high:
        middle = (low + high + 1) // 2
        if font.size(words[:middle].rstrip(" ,.;:") + "…")[0] <= width:
            low = middle
        else:
            high = middle - 1
    return words[:low].rstrip(" ,.;:") + "…"


class ShipLog:
    def __init__(self, size=LOG_SIZE):
        self.entries = []
        self.size = size
        self.last = None

    def watch(self, voyage):
        """Write down every notice given since the last look (voyage.said), not only the last, so two given in
        one step both reach the log; the same words twice running are written once. Only what concerns your
        own ship: news of the world, your ventures, rumours and trade secrets (voyage.news) are left out, even
        when they share a notice with it."""
        said = getattr(voyage, "said", None)
        given = list(said) if said is not None else [voyage.notice]
        if said is not None:
            said.clear()
        for notice in given:
            if notice == self.last:
                continue
            self.last = notice
            words = notice
            for _, _, news in getattr(voyage, "news", ())[:12]:
                words = words.replace(news, "")
            words = " ".join(words.split())
            if words:
                self.entries.insert(0, (voyage.hours, words))
                del self.entries[self.size:]

    def clear(self):
        self.entries.clear()
        self.last = None


# ---------------------------------------------------------------- the desk

def wrap(font, value, width):
    words, lines, line = value.split(), [], ""
    for word in words:
        trial = f"{line} {word}".strip()
        if font.size(trial)[0] <= width or not line:
            line = trial
        else:
            lines.append(line)
            line = word
    if line:
        lines.append(line)
    return lines


SIDEBAR_PORTRAIT = (224, 164)  # the frame round your ship's portrait in the sidebar
PORTRAIT_HEADING = 15  # a portrait shows her bow to the right, turned a little toward you
PORTRAIT_WINDS = 16  # the directions the wind may take in the sidebar portrait
PORTRAIT_WATER = ((50, 96, 126), (66, 116, 146), (140, 186, 198))
_portrait_seas = {}


def portrait_sea(size):
    """Open water to frame a ship's portrait: deep blue, with swells in dithered dashes catching the light."""
    if size not in _portrait_seas:
        deep, swell, glint = PORTRAIT_WATER
        sea = pygame.Surface(size)
        sea.fill(deep)
        random = Random(size[0] * 7919 + size[1])
        for _ in range(size[0] * size[1] // 70):
            x, y, length = random.randrange(size[0]), random.randrange(size[1]), random.randrange(4, 14)
            colour = glint if random.random() < 0.18 else swell
            for step in range(0, length, 2 if colour == glint else 1):
                if (x + step + y) % 2 == 0 or colour == swell:
                    sea.set_at(((x + step) % size[0], y), colour)
        _portrait_seas[size] = sea
    return _portrait_seas[size]


_MARK_FONT = []


def mark_font():
    """The figures in a route's marks, loaded the first time they're drawn."""
    if not _MARK_FONT:
        _MARK_FONT.append(Face(FONT_DIR / "EBGaramond12-Bold.ttf", 18))
    return _MARK_FONT[0]


def draw_course(surface, ship, *marks):
    """The marks the helm steers for (Voyage.course, then Voyage.route), on the chart: a dotted line out from
    the ship through each in turn, the one she steers for a brass ring with a cross in it, those after it
    paler rings, numbered from the second."""
    points = [Vector2(ship), *(Vector2(mark) for mark in marks)]
    for index, (start, end) in enumerate(zip(points, points[1:])):
        gap = end - start
        length = gap.length()
        if length > 24:
            step = gap / length
            for along in range(18, int(length) - 14, 14):
                dot = start + step * along
                pygame.draw.circle(surface, INK, dot, 3)
                pygame.draw.circle(surface, PARCHMENT if index == 0 else PARCHMENT_SHADE, dot, 2)
    font = mark_font() if len(marks) > 1 else None
    for index, mark in reversed(list(enumerate(points[1:]))):
        centre = (round(mark.x), round(mark.y))
        ring = BRASS_LIGHT if index == 0 else PARCHMENT_SHADE
        pygame.draw.circle(surface, INK, centre, 12, 5)
        pygame.draw.circle(surface, ring, centre, 11, 3)
        if index == 0:
            for sign in (-1, 1):
                pygame.draw.line(surface, INK, (centre[0] - 6, centre[1] - 6 * sign), (centre[0] + 6, centre[1] + 6 * sign), 4)
                pygame.draw.line(surface, ring, (centre[0] - 5, centre[1] - 5 * sign), (centre[0] + 5, centre[1] + 5 * sign), 2)
        else:
            pygame.draw.circle(surface, PARCHMENT, centre, 8)
            number = font.render(str(index + 1), True, INK)
            surface.blit(number, number.get_rect(center=(centre[0], centre[1] + 1)))


# The wreck's flotsam, drifting away from her in a trail that thins as it spreads, as offsets from her centre
# in pixels: planks (dx, dy, length, slant in degrees), casks (dx, dy, radius), and white foam on the sea.
WRECK_PLANKS = ((-30, 24, 20, 25), (-48, 36, 16, -30), (-24, 44, 12, -55), (-64, 50, 18, 70), (-44, 60, 10, 5),
                (-84, 68, 14, 20), (-104, 84, 10, -40), (32, -18, 14, 40), (14, 36, 10, 80), (-70, 30, 8, -15))
WRECK_CASKS = ((-40, 12, 7), (-58, 62, 6), (-30, 64, 5), (34, 8, 5), (-92, 54, 4), (-78, 86, 5))
WRECK_FOAM = ((-34, 34), (-56, 48), (-76, 62), (-96, 76), (-18, 18), (20, 12))


def wreck_loop():
    """The red ring round a wreck as a chartmaker inks it by hand: a little lopsided and wobbling, and
    carried on past where it began, the end overlapping the start, as offsets in pixels."""
    points = []
    for step in range(49):
        turn = step / 44 * 2 * pi + 0.6  # a little over a full turn
        reach = 27 + 3 * sin(2 * turn + 1.1) + 1.5 * sin(5 * turn) + step * 0.12
        points.append((reach * 1.12 * cos(turn), reach * 0.94 * sin(turn)))
    return tuple(points)


WRECK_LOOP = wreck_loop()


# The churn of a running tidal race: flecks of foam on rings round its heart, each ring turning at its own pace.
RACE_FLECKS = tuple((ring / 5, Random(ring * 31 + spot).random() * 2 * pi, 0.6 + 0.8 * Random(ring * 17 + spot).random())
                    for ring in range(1, 6) for spot in range(4 + ring * 3))
SHOAL_EDGE = (226, 196, 128)
SHOAL_SAND = (214, 186, 122)
RACE_FOAM = (232, 244, 238)


def draw_race(surface, point, radius, power, turning, elapsed, marked=False, churn=True):
    """A tidal race on the chart at point, radius pixels across: running (power 0 to 1), foam wheels round it
    the way the tide turns it (turning +1 or -1) and breaks white in its overfalls; not running, a few ripples
    show it brewing (power 0). marked: the rutter has it, so a dotted ring shows it at all times; churn: whether
    its water shows at all (read, or close by)."""
    x, y = point
    radius = max(30, radius * 1.4)  # drawn a little past its reach, so the broken water round it shows too
    if marked:
        for step in range(24):
            if step % 2:
                continue
            start, end = step / 24 * 2 * pi, (step + 1) / 24 * 2 * pi
            pygame.draw.arc(surface, INK_SOFT, (x - radius, y - radius, radius * 2, radius * 2), start, end, 2)
    if not churn:
        return
    flecks = RACE_FLECKS if power > 0 else RACE_FLECKS[::4]
    for ring, angle, pace in flecks:
        turn = angle + turning * elapsed * pace * (0.6 + 1.6 * power)
        reach = radius * ring
        fx, fy = x + cos(turn) * reach, y + sin(turn) * reach * 0.8
        size = 6 if power > 0.4 and ring < 0.7 else 3
        colour = RACE_FOAM if power > 0 else (170, 200, 206)
        surface.fill(colour, (round(fx) - round(fx) % 3, round(fy) - round(fy) % 3, size, size))
    if power > 0:  # the overfalls at its heart, breaking in short white crests
        for crest in range(3 + round(power * 4)):
            turn = crest * 2.1 + turning * elapsed * 1.7
            cx, cy = x + cos(turn) * radius * 0.35, y + sin(turn) * radius * 0.28
            pygame.draw.arc(surface, RACE_FOAM, (cx - 9, cy - 4, 18, 8), 0.3, 2.8, 3)


def draw_shoal(surface, point, radius, name=None, font=None):
    """A shoal the reading shows, radius pixels across: sand stippled in rows within an ochre dotted edge, and its
    name beneath. The stipple lies in fixed places round its centre, so it never crawls."""
    x, y = point
    radius = max(18, radius)
    for step in range(0, 32, 2):
        start, end = step / 32 * 2 * pi, (step + 1) / 32 * 2 * pi
        pygame.draw.arc(surface, SHOAL_EDGE, (x - radius, y - radius, radius * 2, radius * 2), start, end, 3)
    gap = 12
    for row in range(-int(radius), int(radius) + 1, gap):
        for col in range(-int(radius), int(radius) + 1, gap):
            dx = col + (gap // 2 if (row // gap) % 2 else 0)
            if dx * dx + row * row < (radius - 6) ** 2:
                surface.fill(SHOAL_SAND, (round(x + dx) // 3 * 3, round(y + row) // 3 * 3, 3, 3))
    if name and font is not None:
        text(surface, font, name, (x, y + radius + 6), SHOAL_EDGE, "midtop")


def draw_sign(surface, point, radius, font):
    """A harbour read in the water but not yet sighted: a dashed ring where it roughly lies, with a query."""
    x, y = point
    radius = max(24, radius)
    for step in range(0, 20, 2):
        start, end = step / 20 * 2 * pi, (step + 1) / 20 * 2 * pi
        pygame.draw.arc(surface, PARCHMENT, (x - radius, y - radius, radius * 2, radius * 2), start, end, 3)
    pygame.draw.circle(surface, PARCHMENT, (x, y), 16)
    pygame.draw.circle(surface, INK, (x, y), 16, 3)
    text(surface, font, "?", (x, y - 1), INK, "center")


def draw_wreck(surface, point):
    """A wreck you've taken a rescue for, on the chart: her hull half sunk with a broken mast and a torn sail,
    in a red ring, with planks, casks and foam spread about her on the sea."""
    x, y = round(point[0]), round(point[1])
    for dx, dy in WRECK_FOAM:  # the sea breaking on what's left of her
        pygame.draw.arc(surface, PARCHMENT, (x + dx - 10, y + dy - 4, 20, 9), 0.3, 2.8, 3)
    for dx, dy, length, slant in WRECK_PLANKS:
        half = Vector2(length / 2, 0).rotate(slant)
        ends = (x + dx - half.x, y + dy - half.y), (x + dx + half.x, y + dy + half.y)
        pygame.draw.line(surface, INK, *ends, 7)
        pygame.draw.line(surface, WOOD_LIGHT, *ends, 3)
    for dx, dy, size in WRECK_CASKS:
        pygame.draw.circle(surface, INK, (x + dx, y + dy), size)
        pygame.draw.circle(surface, WOOD_LIGHT, (x + dx, y + dy), size - 2)
        pygame.draw.line(surface, INK, (x + dx - size + 2, y + dy), (x + dx + size - 2, y + dy), 2)  # its hoop
    loop = [(x + dx, y + dy) for dx, dy in WRECK_LOOP]
    for colour, width in ((INK, 7), (RUBRIC, 3)):  # each stroke's joints rounded, as a pen would leave them
        pygame.draw.lines(surface, colour, False, loop, width)
        for joint in loop:
            pygame.draw.circle(surface, colour, joint, width // 2)
    # Her hull, heeled over and down by the stern, the sea washing over her waist.
    hull = [(x - 18, y + 2), (x + 16, y - 6), (x + 19, y + 1), (x + 8, y + 11), (x - 12, y + 12)]
    pygame.draw.polygon(surface, INK, hull)
    pygame.draw.polygon(surface, WOOD, [(px + (1 if px < x else -1), py + (1 if py < y else -1)) for px, py in hull])
    pygame.draw.line(surface, WOOD_LIGHT, (x - 14, y + 4), (x + 14, y - 3), 2)  # her gunwale
    pygame.draw.line(surface, PARCHMENT, (x - 16, y + 12), (x + 6, y + 13), 3)  # foam along her side
    # The mast, snapped and leaning, with what's left of the sail.
    pygame.draw.line(surface, INK, (x - 2, y + 2), (x - 12, y - 20), 6)
    pygame.draw.line(surface, WOOD_LIGHT, (x - 2, y + 1), (x - 11, y - 18), 2)
    sail = [(x - 11, y - 18), (x + 6, y - 14), (x - 1, y - 6), (x + 3, y - 2), (x - 6, y - 4)]
    pygame.draw.polygon(surface, PARCHMENT, sail)
    pygame.draw.polygon(surface, INK, sail, 2)


def draw_portrait(canvas, art, box, wind, trim, frame, flag=None):
    """A ship's portrait (ships.ShipArt.portrait) centred in a framed box of sea."""
    canvas.blit(portrait_sea(box.size), box)
    image, _ = art.portrait(PORTRAIT_HEADING, wind, trim, frame, flag, room=(box.width - 12, box.height - 10))
    shown = image.get_bounding_rect()
    clip = canvas.get_clip()
    canvas.set_clip(box.inflate(-6, -6).clip(clip))
    canvas.blit(image, (box.centerx - shown.centerx, box.centery - shown.centery + 2))
    canvas.set_clip(clip)
    pygame.draw.rect(canvas, INK, box, 3, border_radius=3)


class Desk:
    """Everything around the chart: frame, sidebar and footer. The port screen sits over it (port_ui.py)."""

    def __init__(self, chart_size=CHART_VIEW):
        self.fonts = load_fonts()
        self.fleet = None  # ship art by vessel key (main.Fleet), for the portrait of your ship
        self.chart_rect = pygame.Rect(CHART_ORIGIN, chart_size)
        self.footer_y = self.chart_rect.bottom + FRAME + 22
        self.backdrop = desk_backdrop(self.footer_y)
        self.title_rect = pygame.Rect(TITLE_BAR)
        self.title_bar = title_bar(self.title_rect.size)
        self.frame = chart_frame(chart_size)
        self.scale = DegreeScale(self.chart_rect, self.fonts)
        left = self.chart_rect.right + FRAME + SIDEBAR_GAP
        left -= left % PIXEL
        self.sidebar_rect = pygame.Rect(left, TOP, CANVAS_SIZE[0] - 30 - left, chart_size[1] + FRAME * 2)
        self.sidebar_rect.width -= self.sidebar_rect.width % PIXEL
        self.sidebar, self.paper = framed_panel(self.sidebar_rect.size, 11)
        self.rope = rope_divider(self.paper.width - 48)
        backing = painted("panel-backing.jpg", self.sidebar_rect.size)
        if backing is not None:  # Roger's painted panel: its paper inside the oak frame and brass corners
            self.sidebar = backing
            inset = round(30 * self.sidebar_rect.width / 1002)
            self.paper = pygame.Rect(inset, inset, self.sidebar_rect.width - inset * 2,
                                     self.sidebar_rect.height - inset * 2)
            self.rope = painted("rope-divider.png", (self.paper.width - 48, 20)) or self.rope
        self.paper.move_ip(self.sidebar_rect.topleft)
        self.icons = {name: make_icon(name) for name in ICON_ROWS}
        self.large_icons = {}  # the goods' paintings, larger, for the market's rows
        import goods_art
        goods_art.install(self.icons, self.large_icons)
        goods_art.install_jobs(self.icons, self.large_icons)
        for name in SIDEBAR_ICONS:  # Roger's painted icons, at the size of the drawn ones they replace
            height = self.icons[name].get_height() if name in self.icons else 30
            if name not in self.large_icons:  # a good's icon keeps its size in the market's rows
                height += 9
            icon = painted(f"icons/{name}.png", (height, height))
            if icon is not None:
                self.icons[name] = icon
        # Roger's lone florin, for a price or a sum (Roger: both, situationally); the stack stays the purse's.
        single = goods_art.ART / "coin_single.png"
        self.icons["coin_single"] = (goods_art.sized(pygame.image.load(single), goods_art.ICON) if single.is_file()
                                     else self.icons["coins"])
        self.dial = Dial(self.fonts)
        self.dials = PaintedDials() if PaintedDials.present() else None  # Roger's course and wind dials
        self.shade = pygame.Surface(chart_size, pygame.SRCALPHA)
        self.shade.fill((8, 14, 20, 150))
        self.banner, self.banner_paper = framed_panel((1110, 234), 23, border=5)
        self.static = pygame.Surface(CANVAS_SIZE)
        self.static.blit(self.backdrop, (0, 0))
        self.static.blit(self.frame, (self.chart_rect.x - FRAME, self.chart_rect.y - FRAME))
        self.static.blit(self.sidebar, self.sidebar_rect)
        self.static.blit(self.title_bar, self.title_rect)
        # The plate under the compass, red or parchment, one line high or two.
        self.painted_plates = sidebar_art("helm-plate-tall.png") is not None
        self.plates = {(level, lines): helm_plate((self.paper.width - 48, PLATE_LINE * lines + 24), level)
                       for level in (FINE, CAUTION, TROUBLE) for lines in (1, 2)}
        for (level, lines) in list(self.plates):  # Roger's brass plate, and its rusted red one for trouble
            size = self.plates[level, lines].get_size()
            if lines == 2:  # the tall plate keeps its painted shape
                size = (size[0], round(size[0] * 220 / 940))
            name = "helm-plate-trouble" if level == TROUBLE else "helm-plate"
            plate = painted(f"{name}{'-tall' if lines == 2 else ''}.png", size)
            if plate is not None and level != CAUTION:
                self.plates[level, lines] = plate
        self.flags = {}
        self.hold_rect = pygame.Rect(0, 0, 0, 0)  # the sidebar's Hold section, which opens the hold panel
        self.cabin_rect = pygame.Rect(0, 0, 0, 0)  # the captain's cabin beside it (I)
        self.room_buttons = {}
        self.skill_spots = {}  # each skill's round picture in the sidebar, by key: a click uses it as its key does
        self.thumbnails = {}
        self.tips = []
        self.skill_art = load_skill_art(40)

    # --- drawing
    def draw(self, canvas, voyage, log, port_open, fullscreen, bounds, close=False, hold_open=False,
             ledger_open=False, rations_open=False):
        """bounds: the west, south, east and north edges of the chart in view, for the degree scale.
        close: whether the close view is showing."""
        canvas.blit(self.static, (0, 0))
        self.tips = []  # (area, title, words) for the header and sidebar, gathered as they are drawn
        self.scale.draw(canvas, bounds)
        self.draw_title(canvas, voyage)
        self.draw_sidebar(canvas, voyage, log)
        self.draw_footer(canvas, voyage, port_open, fullscreen, close, hold_open, ledger_open, rations_open)

    def draw_title(self, canvas, voyage):
        """Across the top: the game's name; where you are, under the port's flag when docked; the day and hour."""
        fonts, bar = self.fonts, self.title_rect
        middle = bar.centery
        named = text(canvas, fonts["title"], "Against the Current", (bar.x + 40, middle - 2), BRASS_LIGHT, "midleft")
        rule = pygame.Rect(named.right + 30, bar.y + 15, 3, bar.height - 30)
        canvas.fill(BRASS, rule)
        canvas.fill(BRASS_DARK, rule.move(3, 0))
        x = rule.right + 30
        if voyage.docked:
            nation = voyage.sea.port(voyage.docked.name).nation
            if nation not in self.flags:
                self.flags[nation] = flag_image(NATIONS[nation], 3)
            flag = self.flags[nation]
            canvas.blit(flag, flag.get_rect(midleft=(x, middle)))
            pygame.draw.rect(canvas, WOOD_DARK, flag.get_rect(midleft=(x, middle)).inflate(4, 4), 2)
            port = text(canvas, fonts["bold"], voyage.docked.name, (x + flag.get_width() + 16, middle - 2),
                        LIGHT_TEXT, "midleft")
            self.tip(flag.get_rect(midleft=(x, middle)).union(port), voyage.docked.name,
                     f"You are docked here, a port of {NATIONS[nation].name}. The clock stands still in port but "
                     "for the hours your business takes.")
            x = port.right + 22
        # The sea's name, unless the bar is too crowded for it in port: the port's name says where you are then.
        if not voyage.docked or x + fonts["italic"].size(voyage.sea.name)[0] + self.title_rest(voyage) <= bar.right:
            place = text(canvas, fonts["italic"], voyage.sea.name, (x, middle - 1), BRASS, "midleft")
            self.tip(place, voyage.sea.name, "The sea you are sailing. Its winds, currents and ports are its own.")
        else:
            place = pygame.Rect(x - 22, middle, 0, 0)
        # The sky overhead and the air's warmth, beside the sea's name.
        rule = pygame.Rect(place.right + 26, bar.y + 15, 3, bar.height - 30)
        canvas.fill(BRASS, rule)
        canvas.fill(BRASS_DARK, rule.move(3, 0))
        overhead = voyage.sky()
        icon = self.icons[overhead.icon]
        canvas.blit(icon, icon.get_rect(midleft=(rule.right + 24, middle)))
        named = text(canvas, fonts["italic"], f"{overhead.name}, ", (rule.right + 24 + icon.get_width() + 12, middle - 1),
                     LIGHT_TEXT, "midleft")
        heat, cold = voyage.exposure()  # past the comfortable range, the figure takes heat's or cold's colour
        place = text(canvas, fonts["italic"], f"{voyage.temperature()}°C", (named.right, middle - 1),
                     HOT if heat else COLD if cold else LIGHT_TEXT, "midleft")
        self.tip(icon.get_rect(midleft=(rule.right + 24, middle)).union(place), "The sky and the air",
                 f"{overhead.name}, {voyage.temperature()}°C. {weather_words(voyage)}")
        # The ship's stores, by icon and figure alone (Roger): lumber now, munitions with the pirates.
        rule = pygame.Rect(place.right + 26, bar.y + 15, 3, bar.height - 30)
        canvas.fill(BRASS, rule)
        canvas.fill(BRASS_DARK, rule.move(3, 0))
        stores = [("lumber", voyage.lumber, not voyage.lumber)]
        if self.dials is not None:  # with the painted sidebar, the provisions live up here too (Roger)
            for product in SUPPLIES:
                units = voyage.hold.owned(product)
                stores.append((product.icon, units, not units or voyage.ration(product.key) < 1))
        x = rule.right + 24
        for name, figure, short in stores:
            icon = self.icons[name]
            canvas.blit(icon, icon.get_rect(midleft=(x, middle)))
            place = text(canvas, fonts["bold"], f"{figure:,}", (x + icon.get_width() + 10, middle - 2),
                         DEBT if short else LIGHT_TEXT, "midleft")
            self.tip(icon.get_rect(midleft=(x, middle)).union(place), *self.store_words(voyage, name, figure))
            x = place.right + 26
        day, hour = clock(voyage.hours)
        day = f"{day.split(',')[0]} {almanac.date(int(voyage.hours // 24), short=True)}"
        where = "Docked" if voyage.docked else "At anchor" if voyage.anchored else "At sea"
        when = text(canvas, fonts["italic"], f"{day}, {hour}  ·  {where}", (bar.right - 40, middle - 1), LIGHT_TEXT,
                    "midright")
        self.tip(when, "The day and hour",
                 f"{where}. Sailors are paid weekly, at dawn on Sunday. "
                 + ("In port the clock runs only for the business you do." if voyage.docked else
                    "At sea the hours run on as you sail."))
        # Your money, before the day: coin in the purse, what the counting house holds for you, and what you owe it,
        # each of the last two with its daily rate under your flag in brackets.
        rule = pygame.Rect(when.x - 36, bar.y + 15, 3, bar.height - 30)
        canvas.fill(BRASS, rule)
        canvas.fill(BRASS_DARK, rule.move(3, 0))
        account = voyage.account
        loan = round(account.debt)
        deposit_rate, loan_rate = voyage.rates()
        labels = ("purse", "account", "loan")
        # The rates in the counting house's colours: green for what a deposit earns, red for what a loan costs.
        rates = ((None, None), (f"({percent(deposit_rate)})", GAIN), (f"({percent(loan_rate)})", DEBT))
        room = rule.x - 30 - place.right - 40
        values = [voyage.hold.coins, round(account.deposit), loan]
        # When the stores and the port's name crowd the bar, the words go first, then the rates: icons suffice.
        for words, shown_rates in ((True, True), (False, True), (False, False)):
            extras = [ICON_ADVANCE + (8 + fonts["small"].size(label)[0] if words else 0)
                      + (fonts["small"].size(rate)[0] + 6 if rate and shown_rates else 0) + 40
                      for label, (rate, _) in zip(labels, rates)]
            figures = fit_row(fonts["bold"], values, extras, room)
            if sum(fonts["bold"].size(figure)[0] for figure in figures) + sum(extras) <= room:
                break
        if not words:
            labels = ("",) * 3
        if not shown_rates:
            rates = ((None, None),) * 3
        x = rule.x - 30 - sum(fonts["bold"].size(figure)[0] for figure in figures) - sum(extras) + 40
        figure_names = ["purse", "account", "loan"]
        for figure, label, colour, (rate, shade) in zip(figures, labels, (LIGHT_TEXT, LIGHT_TEXT, DEBT if loan else LIGHT_TEXT),
                                                        rates):
            coin = self.icons["coins" if figure_names[0] == "purse" else "coin_single"]  # the hoard, then sums
            canvas.blit(coin, coin.get_rect(midleft=(x, middle)))
            drawn = text(canvas, fonts["bold"], figure, (x + ICON_ADVANCE, middle - 2), colour, "midleft")
            named = text(canvas, fonts["small"], label, (drawn.right + 8, middle), BRASS, "midleft") if label \
                else drawn
            if rate:
                named = text(canvas, fonts["small"], rate, (named.right + 6, middle), shade, "midleft")
            self.tip(coin.get_rect(midleft=(x, middle)).union(named), *money_words(figure_names.pop(0), deposit_rate,
                                                                                    loan_rate))
            x = named.right + 40

    def title_rest(self, voyage):
        """The least width the title bar needs after the sea's name: the sky, the stores, the money with neither
        words nor rates and its figures shortened, and the day, with their rules and gaps (as draw_title lays them)."""
        fonts = self.fonts
        overhead = voyage.sky()
        width = 26 + 3 + 24 + self.icons[overhead.icon].get_width() + 12
        width += fonts["italic"].size(f"{overhead.name}, ")[0] + fonts["italic"].size(f"{voyage.temperature()}°C")[0]
        stores = [("lumber", voyage.lumber)]
        if self.dials is not None:
            stores += [(product.icon, voyage.hold.owned(product)) for product in SUPPLIES]
        width += 26 + 3 + 24 + sum(self.icons[name].get_width() + 10 + fonts["bold"].size(f"{figure:,}")[0]
                                   for name, figure in stores) + 26 * (len(stores) - 1)
        values = [voyage.hold.coins, round(voyage.account.deposit), round(voyage.account.debt)]
        figures = fit_row(fonts["bold"], values, [0] * 3, 0)
        width += sum(fonts["bold"].size(figure)[0] for figure in figures) + 3 * (ICON_ADVANCE + 40) + 30 + 36
        day, hour = clock(voyage.hours)
        day = f"{day.split(',')[0]} {almanac.date(int(voyage.hours // 24), short=True)}"
        return width + fonts["italic"].size(f"{day}, {hour}  ·  Docked")[0] + 40

    def plate_room(self, mark=None):
        """How wide the plate's words may run: its width less its margins, and less the icon when one shows."""
        return self.paper.width - 48 - 76 - (self.icons[mark].get_width() + 14 if mark else 0)

    def draw_painted_plate(self, canvas, y, words, level, mark, indent):
        """Roger's plate: the state in capitals over a fine rule, and what to do in italics beneath it (light
        on the red trouble plate, ink on brass). Always the tall plate, so the sidebar never jumps."""
        fonts = self.fonts
        plate = self.plates[TROUBLE if level == TROUBLE else FINE, 2]
        left = self.paper.x + 24
        canvas.blit(plate, (left, y))
        if mark:
            icon = self.icons[mark]
            canvas.blit(icon, icon.get_rect(midleft=(left + 30, y + plate.get_height() // 2)))
        colour = (246, 214, 140) if level == TROUBLE else INK
        state, _, advice = words.partition("  ·  ")
        room = self.plate_room(mark)
        state = state.upper()
        title = next((font for font in (fonts["plate"], fonts["plate_small"]) if font.size(state)[0] <= room),
                     fonts["plate_tiny"])
        centre = left + (plate.get_width() + indent) // 2
        font = fonts["plate_italic"] if fonts["plate_italic"].size(advice)[0] <= room else fonts["plate_italic_small"]
        high = title.get_linesize() + (font.get_linesize() + 2 if advice else 0)
        top = y + (plate.get_height() - high) // 2 + 2
        named = text(canvas, title, state, (centre, top), colour, "midtop")
        if advice:
            rule = pygame.Rect(0, 0, min(room, named.width + 40), 1)
            rule.midtop = (centre, named.bottom + 1)
            line = pygame.Surface(rule.size, pygame.SRCALPHA)
            line.fill((*colour, 150))
            canvas.blit(line, rule)
            text(canvas, font, advice, (centre, rule.bottom + 2), colour, "midtop")
        return y + plate.get_height() + 14

    def section(self, canvas, y, title, aside=None, rope=True):
        x, right = self.paper.x + 30, self.paper.right - 30
        if rope:
            canvas.blit(self.rope, (self.paper.x + 24, y))
        text(canvas, self.fonts["heading"], title, (x, y + 18), RUBRIC)
        if aside:
            text(canvas, self.fonts["small"], aside, (right, y + 22), INK_SOFT, "topright")
        return y + 50

    def current_words(self, current):
        if current is None:
            return "Unread  (C)", INK_FAINT
        if current.length() < CALM_CURRENT_SPEED:
            return "Slack water", CURRENT_TEAL
        return f"Sets {compass(current)}, {current.length() * 1.5:.1f} kn", CURRENT_TEAL

    def breeze(self, voyage):
        mean, goal = voyage.wind_mean.length(), voyage.wind_goal.length()
        breeze = name_for(mean)
        change = goal - mean
        if change > 0.2:  # a gale or storm on its way is the plate's to tell (Roger), so the words stay short
            breeze += ", rising"
        elif change < -0.2:
            breeze += ", easing"
        return breeze

    def draw_dials(self, canvas, x, right, y, voyage, current, predicted):
        """Roger's compass at the left, its insets showing the wind on the hull now and ahead; at the right the
        heading and speed, the wind in words, and the current."""
        fonts, dials = self.fonts, self.dials
        centre = (x + dials.SIZE // 2 - 10, y + dials.SIZE // 2)
        if isinstance(dials, PaintedDials):
            dials.draw(canvas, centre, voyage.heading, voyage.wind, current, predicted, voyage.wind_mean,
                       voyage.wind_goal)
        else:
            dials.draw(canvas, centre, voyage.heading, voyage.wind, current, predicted)
        column = x + dials.SIZE + 2
        room = right - column
        fit = lambda words, *faces: next((fonts[f] for f in faces if fonts[f].size(words)[0] <= room), fonts[faces[-1]])
        bearing = round(voyage.heading + 90) % 360
        heading = Vector2(1, 0).rotate(voyage.heading)
        middle = (column + right) // 2
        row = y + 4
        text(canvas, fonts["body"], f"{bearing:03}°  {compass(heading)}", (middle, row), INK, "midtop")
        text(canvas, fonts["small"], f"{voyage.speed_knots:.1f} knots", (middle, row + 36), INK_SOFT, "midtop")
        row += 84
        words = f"Wind from {compass(-voyage.wind)}"
        text(canvas, fit(words, "small", "tiny"), words, (middle, row), WIND_BLUE, "midtop")
        breeze = self.breeze(voyage)
        text(canvas, fit(breeze, "small", "tiny"), breeze, (middle, row + 26), WIND_BLUE, "midtop")
        words = f"Ahead from {compass(-predicted)}" if predicted else "Ahead unread"
        text(canvas, fit(words, "small", "tiny"), words, (middle, row + 52), PREDICTED_BLUE if predicted else INK_FAINT,
             "midtop")
        sea = voyage.sea_state()
        name, how = seaway.words(sea, voyage.vessel)
        heavy = seaway.excess(sea, voyage.vessel) > 0
        place = text(canvas, fit(name, "small", "tiny"), name, (middle, row + 78), RUBRIC if heavy else INK_SOFT,
                     "midtop")
        self.tip(place, name, f"The waves the wind raises over the open water upwind of her: {how}. "
                 + (seaway.heavy_advice(voyage.vessel) if heavy else seaway.easy_words(voyage.vessel)))
        row += 108
        words, colour = self.current_words(current)
        text(canvas, fonts["tiny"], "Current", (middle, row), INK_SOFT, "midtop")
        text(canvas, fit(words, "small", "tiny"), words, (middle, row + 20), colour, "midtop")
        return y + dials.SIZE + 18

    def draw_compass(self, canvas, x, right, y, voyage, current, predicted):
        fonts = self.fonts
        self.dial.draw(canvas, (x + 112, y + 120), voyage.heading, voyage.wind, current, predicted)
        column = x + 250
        bearing = round(voyage.heading + 90) % 360
        heading = Vector2(1, 0).rotate(voyage.heading)
        breeze = self.breeze(voyage)
        current_text, current_color = self.current_words(current)
        rows = (("Heading", f"{bearing:03}°  {compass(heading)}", INK),
                (f"Wind {compass(-voyage.wind)}, ahead {compass(-predicted)}" if predicted
                 else f"Wind from {compass(-voyage.wind)}", breeze, WIND_BLUE),
                ("Current", current_text, current_color),
                ("Speed", f"{voyage.speed_knots:.1f} knots", INK))
        for index, (name, value, color) in enumerate(rows):
            row_y = y + index * 60
            label = fonts["small"] if fonts["small"].size(name)[0] <= right - column else fonts["tiny"]
            text(canvas, label, name, (column, row_y + (0 if label is fonts["small"] else 4)), INK_SOFT)
            fits = fonts["body"].size(value)[0] <= right - column
            text(canvas, fonts["body"] if fits else fonts["small"], value, (column, row_y + (22 if fits else 26)), color)
        return y + 262  # clear of the dial's S

    def draw_sidebar(self, canvas, voyage, log):
        fonts = self.fonts
        x, right = self.paper.x + 30, self.paper.right - 30
        # Navigation: the compass, her heading, the wind, the current and her speed; under them a plate saying
        # how she sails, or in red what's wrong and what to do.
        y = self.section(canvas, self.paper.y + 4, "Navigation", rope=False) + 10
        current = current_at(voyage.position, voyage.sea.currents) if voyage.water_read_time > 0 else None
        predicted = voyage.predicted_wind()
        if self.dials is not None:
            y = self.draw_dials(canvas, x, right, y, voyage, current, predicted)
        else:
            y = self.draw_compass(canvas, x, right, y, voyage, current, predicted)
        words, level = helm_note(voyage)
        mark = "docked" if voyage.docked else "anchored" if voyage.anchored else None
        indent = self.icons[mark].get_width() + 14 if mark else 0  # the words stand clear of the icon
        if self.painted_plates:
            y = self.draw_painted_plate(canvas, y, words, level, mark, indent)
        else:
            lines = plate_lines(fonts, words, self.plate_room(mark))
            plate = self.plates[level, len(lines)]
            left = self.paper.x + 24
            slot = self.plates[TROUBLE, 2].get_height()  # one slot for either, so the sidebar never jumps
            y += (slot - plate.get_height()) // 2
            canvas.blit(plate, (left, y))
            if mark:
                icon = self.icons[mark]
                canvas.blit(icon, icon.get_rect(midleft=(left + 26, y + plate.get_height() // 2)))
            top = y + (plate.get_height() - PLATE_LINE * len(lines)) // 2
            for index, (font, line) in enumerate(lines):
                text(canvas, font, line, (left + (plate.get_width() + indent) // 2,
                                          top + PLATE_LINE * index + PLATE_LINE // 2),
                     LIGHT_TEXT if level == TROUBLE else INK, "center")
            y += plate.get_height() + (slot - plate.get_height()) // 2 + 14

        # Condition
        y = self.section(canvas, y, "Condition")
        leak = voyage.leaking
        bars = (("hull", "Hull", voyage.hull / MAX_HULL, f"{voyage.hull}%", RUBRIC if leak else (136, 90, 52),
                 "leaking" if leak else "", voyage.hull / MAX_HULL < 0.36),
                ("health", "Health", voyage.health / MAX_HEALTH, f"{round(voyage.health)}%", (172, 52, 40), "",
                 voyage.health / MAX_HEALTH < 0.36),
                ("fatigue", "Fatigue", voyage.fatigue / MAX_FATIGUE, f"{round(voyage.fatigue)}%", (70, 80, 132),
                 ("sprint" if voyage.rowing == 2 else "rowing" if voyage.rowing else
                  "spent" if voyage.oars_spent and voyage.vessel.key == "galley" else
                  "weary" if voyage.fatigue >= WEARY else ""), voyage.fatigue >= WEARY))
        # The hull across the page; health and fatigue side by side beneath it, where a note ("weary")
        # stands in for the name.
        half = (right - x - 20) // 2
        places = ((x, y, right), (x, y + 50, x + half), (x + half + 20, y + 50, right))
        for (left, row, end), (icon, name, ratio, value, color, note, warn) in zip(places, bars):
            canvas.blit(self.icons[icon], (left, row + 4))
            if row == y:  # the hull, across the page
                named = text(canvas, fonts["body"], name, (left + 48, row), INK)
                if note:
                    named = text(canvas, fonts["italic"], note, (named.right + 14, row + 3), RUBRIC)
            elif note:
                text(canvas, fonts["italic"], note.capitalize(), (left + 44, row + 3), RUBRIC)
            else:
                text(canvas, fonts["small"], name, (left + 44, row + 5), INK)
            text(canvas, fonts["bold"], value, (end, row), RUBRIC if warn else INK, "topright")
            bar = pygame.Rect(left + 48, row + 38, (end - left - 48) // PIXEL * PIXEL, 12)
            if icon == "fatigue":  # Roger's purple base: the long-term fatigue that rest won't lift soon
                gauge(canvas, bar, ratio, color, base=(voyage.worn / MAX_FATIGUE, WORN_PURPLE))
                self.tip(pygame.Rect(left, row, end - left, 52), "Fatigue",
                         f"The crew's weariness: {round(voyage.fatigue)}%. Driven to 100%, they wear down for longer: "
                         f"the purple at the bar's base ({round(voyage.worn)}%) is long-term fatigue, which rest "
                         "won't lift below, and it makes them work her slower and less well. It eases very slowly at "
                         "sea, a little at anchor, faster in port, and most with a night at the inn.")
            else:
                gauge(canvas, bar, ratio, color)
        y += 104

        # Provisions (the drawn sidebar only: with Roger's painted one they sit in the header)
        if self.dials is None:
            y = self.draw_provisions(canvas, x, right, y, voyage)
        elif self.skill_art:
            y = self.draw_skills(canvas, x, right, y, voyage)

        # The ship's rooms (Roger): a row of framed pictures, each opening its part of the ship with a click.
        # The hold (H) and the captain's cabin (I) now; more rooms join the row later.
        hold = voyage.hold
        if self.dials is not None and "hold" in self.icons:
            canvas.blit(self.rope, (self.paper.x + 24, y))
            top = y + 28
            size = (104, 78)
            hatch = self.hold_hatch()
            rooms = []
            for picture in (None, self.cabin_thumbnail(voyage.vessel, size)):
                frame = pygame.Rect((x + len(rooms) * (size[0] + 18), top), size)
                pygame.draw.rect(canvas, BRASS_DARK, frame.inflate(10, 10), border_radius=4)
                pygame.draw.rect(canvas, BRASS, frame.inflate(6, 6), border_radius=3)
                if picture is None:  # the hold: the hatch on her dark planking (Roger's choice)
                    canvas.fill(WOOD_DARK, frame)
                    canvas.blit(hatch, hatch.get_rect(center=frame.center))
                else:
                    canvas.blit(picture, frame)
                pygame.draw.rect(canvas, WOOD_DARK, frame, 1)
                rooms.append(frame.inflate(10, 10))
            self.hold_rect, self.cabin_rect = rooms
            # What the hold carries, beside the rooms while there is room for it.
            text(canvas, fonts["small"], f"{hold.cargo} of {hold.cargo_limit} bales", (right, top + 2), INK_SOFT,
                 "topright")
            aboard = [product for product in WARES if hold.owned(product)]
            cx = right - 40 * min(len(aboard), 3)
            for product in aboard[:3]:
                canvas.blit(self.icons[product.icon], (cx, top + 40))
                cx += 40
            if not aboard:
                text(canvas, fonts["italic"], "Empty", (right, top + 36), INK_SOFT, "topright")
            y = top + size[1] + 16
        else:
            top = y
            y = self.section(canvas, y, "Hold", f"{hold.cargo} of {hold.cargo_limit} bales")
            aboard = [product for product in WARES if hold.owned(product)]
            cx = x
            for product in aboard[:5]:
                canvas.blit(self.icons[product.icon], (cx, y))
                cx += 40
            if len(aboard) > 5:
                text(canvas, fonts["small"], f"+{len(aboard) - 5}", (cx, y + 2), INK_SOFT)
            elif not aboard:
                text(canvas, fonts["italic"], "Empty", (cx, y - 2), INK_SOFT)
            text(canvas, fonts["small"], "H  open the hold", (right, y + 2), INK_SOFT, "topright")
            y += 46
            self.hold_rect = pygame.Rect(self.paper.x, top, self.paper.width, y - top)
            self.cabin_rect = pygame.Rect(0, 0, 0, 0)

        # The ship and her crew: her portrait as she is now, and beside it her crew and how her sails stand.
        vessel = voyage.vessel
        y = self.section(canvas, y, vessel.name, f"{vessel.rig} rig" if vessel.sails else "paddle and mat sail")
        box = pygame.Rect(x, y - 4, *SIDEBAR_PORTRAIT)
        self.draw_portrait(canvas, voyage, box)
        if not self.skill_art or self.dials is None:  # with the painted sidebar, the skills row shows these
            self.draw_badges(canvas, voyage, box)
        column = box.right + 16
        if vessel.sails:
            short = voyage.crew < vessel.crew_min
            crew = f"Crew {voyage.crew} of {vessel.crew_min}-{vessel.crew_max}"
            painted_icons = self.dials is not None and "crew" in self.icons
            inset = 34 if painted_icons else 0
            if painted_icons:
                for name, row in (("crew", y), ("sails", y + 34)):
                    icon = pygame.transform.smoothscale(self.icons[name], (28, 28))
                    canvas.blit(icon, (column, row + 2))
            crew_font = fonts["body"] if fonts["body"].size(crew)[0] <= right - column - inset else fonts["small"]
            text(canvas, crew_font, crew, (column + inset, y - 2), RUBRIC if short else INK)
            goal = SAIL_SPREAD[voyage.sail]
            setting = (SAIL_SETTINGS[voyage.sail] if abs(voyage.spread - goal) < 0.01
                       else "Reefing..." if voyage.spread > goal else "Shaking out...")
            if voyage.dismasted:
                setting = "Dismasted"
            text(canvas, fonts["bold"], setting, (column + inset, y + 32), RUBRIC if voyage.dismasted else INK)
            under_way = not (voyage.docked or voyage.anchored)
            drive = voyage.sail_drive() if under_way else 0.0
            pressure = voyage.pressure() if under_way else 0.0
            gauge(canvas, pygame.Rect(column, y + 76, (right - column) // PIXEL * PIXEL, 9), drive, WIND_BLUE)
            note = "short-handed" if short else f"wages {voyage.wages} a week" if voyage.crew else ""
            text(canvas, fonts["tiny"], f"sails drawing {round(drive * 100)}%", (column, y + 90), INK_SOFT)
            if under_way:  # the press on her rig: over 100%, reef
                warn = ", straining!" if voyage.strain >= 30 else ", overpressed" if pressure > 1 else ""
                note, short = f"press {round(pressure * 100)}%{warn}", pressure > 1
            text(canvas, fonts["tiny"], note, (column, y + 114), RUBRIC if short else INK_SOFT)
            if voyage.company:  # the crew's heart: at half or below, hands may desert
                low = voyage.morale <= MORALE["desert"]
                words = f"morale {round(voyage.morale)}%{', discontent' if low else ''}"
                if painted_icons:
                    canvas.blit(pygame.transform.smoothscale(self.icons["morale"], (20, 20)), (column, y + 139))
                text(canvas, fonts["tiny"], words, (column + (24 if painted_icons else 0), y + 138),
                     RUBRIC if low else INK_SOFT)
        else:
            for index, line in enumerate(wrap(fonts["body"], "You alone, at the paddle.", right - column)):
                text(canvas, fonts["body"], line, (column, y - 2 + index * 34), INK_SOFT)
        y = box.bottom + 14

        # Ship's log: the newest entry in full, the ones before a line each. The ledger (L) keeps it all.
        y = self.section(canvas, y, "Ship's log", "L  the whole log")
        width = right - x - 92
        for index, (hours, entry) in enumerate(log.entries):
            day, hour = clock(hours)
            stamp = f"D{day.split()[-1]} {hour}"
            color = INK if index == 0 else INK_SOFT if index < 3 else INK_FAINT
            font = fonts["small"] if index else fonts["body"]
            lines = wrap(font, entry, width) if index == 0 else [clipped(font, entry, width)]
            if y + font.get_linesize() > self.paper.bottom - 24:
                return
            if index == 0:  # the latest, picked out on a lighter band with a red mark
                tall = min(len(lines) * (font.get_linesize() - 4), self.paper.bottom - 24 - y)
                band = pygame.Rect(x - 12, y - 2, right - x + 20, tall + 8)
                pygame.draw.rect(canvas, PARCHMENT_SHADE, band, border_radius=3)
                pygame.draw.rect(canvas, RUBRIC, (band.x, band.y, 5, band.height))
            text(canvas, fonts["tiny"], stamp, (x, y + (5 if index else 8)), INK_SOFT if index == 0 else INK_FAINT)
            for line in lines:
                if y + font.get_linesize() > self.paper.bottom - 24:
                    return
                text(canvas, font, line, (x + 92, y), color)
                y += font.get_linesize() - 4
            y += 12 if index == 0 else 4

    def draw_provisions(self, canvas, x, right, y, voyage):
        fonts = self.fonts
        y = self.section(canvas, y, "Provisions", f"up to {voyage.hold.supply_limit} each")
        half = (right - x) // 2
        for index, product in enumerate(SUPPLIES):
            cx = x + index * (half + 12)
            units = voyage.hold.owned(product)
            interval = voyage.ration_hours(product)
            canvas.blit(self.icons[product.icon], (cx, y + 2))
            text(canvas, fonts["body"], product.name, (cx + 40, y - 2), INK)
            text(canvas, fonts["bold"], f"{units}", (cx + half - 12, y - 2), RUBRIC if not units else INK, "topright")
            ratio = 1 - voyage.supply_time[product] / interval if units else 0
            gauge(canvas, pygame.Rect(cx, y + 40, (half - 24) // PIXEL * PIXEL, 9), ratio, GREEN_INK)
            ration = voyage.ration(product.key)
            given = f"one every {interval:.3g} h" + (f" · {ration:.0%}" if ration != 1 else " at sea")
            text(canvas, fonts["tiny"], given if units else "none left", (cx, y + 54),
                 RUBRIC if not units or ration < 1 else INK_SOFT)
        y += 86
        return y

    def tip(self, area, title, words):
        """A tooltip for an area of the header or sidebar, shown while the pointer rests on it."""
        self.tips.append((pygame.Rect(area), title, words))

    def store_words(self, voyage, name, figure):
        if name == "lumber":
            return "Lumber", (f"{figure} aboard. Mends a leak or a sprung spar (R). Buy more at the chandler."
                              if figure else "None aboard: a leak can't be mended at sea. Buy some at the chandler.")
        product = next(product for product in SUPPLIES if product.icon == name)
        if not figure:
            return product.name, f"None left! Buy {product.name.lower()} at the market (T)."
        ration = voyage.ration(product.key)
        every = voyage.ration_hours(product)
        left = (figure - 1) * every + max(0.0, every - voyage.supply_time[product])
        cut = f" Rations are at {ration:.0%} (P)." if ration != 1 else " Full rations (P to change)."
        return product.name, (f"{figure} aboard, up to {voyage.hold.supply_limit}: about {left / 24:.1f} days at sea. "
                              f"One goes every {every:.3g} h.{cut}")

    def draw_tips(self, canvas, cursor):
        """The tooltip under the pointer, if it rests on something in the header or sidebar."""
        if cursor is None:
            return
        found = next(((title, words) for area, title, words in reversed(self.tips) if area.collidepoint(cursor)),
                     None)
        if found is None:
            return
        title, words = found
        fonts, width = self.fonts, 420
        lines = [fonts["bold"].render(title, True, INK)]
        line = ""
        for word in words.split():
            trial = f"{line} {word}".strip()
            if fonts["small"].size(trial)[0] > width and line:
                lines.append(fonts["small"].render(line, True, INK_SOFT))
                line = word
            else:
                line = trial
        if line:
            lines.append(fonts["small"].render(line, True, INK_SOFT))
        box = pygame.Rect(0, 0, max(surface.get_width() for surface in lines) + 28,
                          sum(surface.get_height() for surface in lines) + 22)
        box.topleft = (cursor[0] + 18, cursor[1] + 22)
        bounds = canvas.get_rect()
        if box.right > bounds.right - 8:
            box.right = cursor[0] - 12
        if box.bottom > bounds.bottom - 8:
            box.bottom = cursor[1] - 12
        box.clamp_ip(bounds)
        pygame.draw.rect(canvas, (28, 18, 10), box.move(3, 4), border_radius=6)
        pygame.draw.rect(canvas, PARCHMENT, box, border_radius=6)
        pygame.draw.rect(canvas, BRASS_DARK, box, 2, border_radius=6)
        y = box.y + 10
        for surface in lines:
            canvas.blit(surface, (box.x + 14, y))
            y += surface.get_height()

    def skill_at(self, point):
        """The skill whose round picture in the sidebar is under a point, or None."""
        return next((key for key, ring in self.skill_spots.items() if ring.collidepoint(point)), None)

    def active_skills(self, voyage):
        """Each crew skill in the sidebar's row, whether it's working now, and the hours it still holds."""
        return (("read_water", voyage.water_read_time > 0, voyage.water_read_time),
                ("bowlines", voyage.bowline_time > 0, voyage.bowline_time),
                ("ready_about", voyage.tack_to is not None and voyage.tack_crisp, 0),
                ("plot_beat", bool(voyage.beating and voyage.course is not None), 0),
                ("all_hands", voyage.hands_time > 0, voyage.hands_time),
                ("reef", bool(voyage.vessel.sails) and voyage.sail < len(SAIL_SETTINGS) - 1, 0),
                ("anchor", bool(voyage.anchored), 0),
                ("repair", bool(voyage.mending), voyage.mend_left))

    def draw_skills(self, canvas, x, right, y, voyage):
        """Roger's row of active skills: square tiles of his paintings, dark oak while idle and navy while at
        work, each named underneath, with the hours left (or Active) under those at work."""
        canvas.blit(self.rope, (self.paper.x + 24, y))
        top = y + 28
        skills = self.active_skills(voyage)
        step = (right - x) / len(skills)
        size = self.skill_art["bowlines"].get_width()
        label, bold = self.fonts["skill"], self.fonts["skill_bold"]
        for index, (key, active, hours) in enumerate(skills):
            centre = (round(x + step * index + step / 2), top + size // 2 + 2)
            tile = pygame.Rect(0, 0, size + 4, size + 4)
            tile.center = centre
            pygame.draw.rect(canvas, SKILL_ACTIVE if active else SKILL_TILE, tile)
            pygame.draw.rect(canvas, BRASS if active else BRASS_DARK, tile, 1)
            picture = self.skill_art[key]
            canvas.blit(picture, picture.get_rect(center=centre))
            name, keys, words = SKILL_WORDS[key]
            state = (f"At work now, {ceil(hours)} h left." if active and hours > 0 else
                     "At work now." if active else "Idle.")
            self.skill_spots[key] = tile
            how = "Click: reef in, right-click: shake out." if key == "reef" else "Click or press the key."
            self.tip(tile, f"{name}  ({keys})", f"{words} {state} {how}")
            text(canvas, label, SKILL_LABELS[key], (centre[0], tile.bottom + 3), INK, "midtop")
            if active:
                status = f"{ceil(hours)}h" if hours > 0 else "Active"
                text(canvas, bold, status, (centre[0], tile.bottom + 3 + label.get_linesize()), INK, "midtop")
        return tile.bottom + 3 + label.get_linesize() * 2 + 6

    def hold_hatch(self):
        """Roger's hold icon, large, for the sidebar's hold and cabin row."""
        if "hatch" not in self.thumbnails:
            self.thumbnails["hatch"] = painted("icons/hold.png", (64, 64))
        return self.thumbnails["hatch"]

    def cabin_thumbnail(self, vessel, size):
        """The cabin (or open boat's view) the I key opens, small, for the sidebar's row of rooms."""
        import chart_table  # imported here: the chart table imports this module
        name = chart_table.cabin_picture(vessel)
        if (name, size) not in self.thumbnails:
            image = chart_table.art(name)
            crop = pygame.Rect(0, 0, image.get_height() * size[0] // size[1], image.get_height())
            crop.centerx = image.get_width() // 2
            self.thumbnails[name, size] = pygame.transform.smoothscale(image.subsurface(crop.clip(image.get_rect())), size)
        return self.thumbnails[name, size]

    def draw_badges(self, canvas, voyage, box):
        """Badges down the portrait's left corner for what's working on her now: the bowlines taut (W) and all
        hands on deck (Q), with the hours each still holds, and the beat plotted for your mark (B)."""
        badges = []
        if voyage.bowline_time > 0:
            badges.append(("bowlines", f"{ceil(voyage.bowline_time)}h"))
        if voyage.hands_time > 0:
            badges.append(("all_hands", f"{ceil(voyage.hands_time)}h"))
        if voyage.beating and voyage.course is not None:
            badges.append(("beat", ""))
        y = box.y + 8
        for name, words in badges:
            icon = self.icons[name]
            hours = self.fonts["tiny"].render(words, True, INK) if words else None
            width = icon.get_width() + (hours.get_width() + 14 if hours else 8)
            badge = pygame.Rect(box.x + 8, y, width, icon.get_height() + 6)
            pygame.draw.rect(canvas, PARCHMENT, badge, border_radius=3)
            pygame.draw.rect(canvas, INK, badge, 2, border_radius=3)
            canvas.blit(icon, (badge.x + 4, badge.y + 3))
            if hours:
                canvas.blit(hours, hours.get_rect(midleft=(badge.x + icon.get_width() + 10, badge.centery + 1)))
            y = badge.bottom + 4

    def draw_portrait(self, canvas, voyage, box):
        """Your ship as she is now, in a frame of sea: her sails set, reefed or furled as they stand, heeling as
        she heels, under her colours. She is turned bow to the right, with the wind turned along with her."""
        if self.fleet is None:
            return
        trim = trim_of(voyage)
        wind = Vector2(voyage.wind).rotate(PORTRAIT_HEADING - voyage.heading)
        if wind.length() > 0:  # her sails swing round in coarser steps here than on the chart
            step = 360 / PORTRAIT_WINDS
            wind.from_polar((wind.length(), round(wind.as_polar()[1] / step) * step))
        frame = rig_frame(pygame.time.get_ticks() / 1000, trim)
        draw_portrait(canvas, self.fleet[voyage.vessel.key], box, wind, trim, frame, voyage.flag)

    def room_at(self, point):
        if self.cabin_rect.collidepoint(point):
            return "cabin"
        return next((room for room, box in self.room_buttons.items() if box.collidepoint(point)), None)

    def draw_footer(self, canvas, voyage, port_open, fullscreen, close=False, hold_open=False, ledger_open=False,
                    rations_open=False):
        y = self.footer_y
        from chart_table import open_boat
        self.room_buttons.clear()
        rooms = (("M", "Map"), ("I", "Boat" if open_boat(voyage.vessel) else "Cabin"))
        if voyage.failed:
            keys = (("Enter", "Set out again"), ("F9", "Last save"), ("Esc", "Quit"))
        elif rations_open:
            keys = (("Up / Down", "Choose"), ("Left / Right", "Less, more"), ("P / Esc", "Close"))
        elif ledger_open:
            keys = (("Up / Down", "Choose a mark"), ("Tab", "Turn the page"), ("L / Esc", "Close"))
        elif hold_open:
            keys = (("Up / Down", "Choose"), ("S", "Sell one"), ("Shift S", "Sell all"), ("H / Esc", "Close"))
            if not voyage.docked:
                keys = (("H / Esc", "Close"),)
        elif port_open:
            keys = (("Left / Right", "Place"), ("Up / Down", "Choose"), ("1-4", "Lot"), ("B / S", "Buy, sell"),
                    ("Shift", "All"), ("T / Esc", "Leave"), ("E", "Cast off"), *rooms, ("H", "Hold"), ("P", "Rations"))
        else:
            if voyage.vessel.sails:
                helm = (("Up / Down", "Shake out / take in a reef"), ("Left / Right", "Steer"))
            else:
                helm = (("Up", "Paddle"), ("Down", "Brake"), ("Left / Right", "Steer"))
            if voyage.vessel.key == "galley":
                helm += (("O", "Row"), ("Shift O", "Sprint"))
            keys = helm + (("Space", "Raise anchor" if voyage.anchored else "Drop anchor"), ("C", "Read the water"),
                           *((("W", "Bowlines"),) if voyage.vessel.sails else ()), *orders_key(voyage),
                           *dock_key(voyage), ("R", "Repair"))
            keys += (("Z", "Chart" if close else "Close view"), *rooms, ("H", "Hold"), ("P", "Rations"), ("L", "Ledger"))
            if voyage.docked:
                keys += (("T", "Port"),)
            keys += (("V", "Sound"), ("F5", "Save"))
        keys += (("F11", "Windowed" if fullscreen else "Full screen"),)
        x = self.chart_rect.x - FRAME
        small = self.fonts["small"]
        keys = fit_footer(small, keys, CANVAS_SIZE[0] - 20 - x)
        for key, action in keys:
            image = small.render(key, True, INK)
            chip = image.get_rect(topleft=(x, y)).inflate(24, 12)
            chip.topleft = (x, y)
            highlight = ((key == "C" and voyage.water_read_time > 0) or (key == "W" and voyage.bowline_time > 0)
                         or (action == "Orders" and (voyage.hands_time > 0 or voyage.tack_to is not None
                                                     or (voyage.beating and voyage.course is not None))))
            # A brass key plate on the rail, burnished bright while its key is working.
            pygame.draw.rect(canvas, BRASS_LIGHT if highlight else KEY_PLATE, chip, border_radius=3)
            pygame.draw.rect(canvas, KEY_RIM, chip, 3, border_radius=3)
            canvas.blit(image, image.get_rect(center=chip.center))
            label = text(canvas, small, action, (chip.right + 12, chip.centery), LIGHT_TEXT, "midleft")
            if key in ("M", "I"):
                self.room_buttons["table" if key == "M" else "cabin"] = chip.union(label).inflate(12, 6)
            x = label.right + 26

    def draw_failed(self, canvas, voyage):
        canvas.blit(self.shade, self.chart_rect)
        rect = self.banner.get_rect(center=self.chart_rect.center)
        canvas.blit(self.banner, rect)
        text(canvas, self.fonts["heading"], "The voyage has ended", (rect.centerx, rect.y + 56), RUBRIC, "center")
        text(canvas, self.fonts["title"], voyage.notice, (rect.centerx, rect.y + 112), INK, "center")
        text(canvas, self.fonts["italic"], "Press Enter to set out again, or F9 to go back to your last save.", (rect.centerx, rect.y + 172), INK_SOFT,
             "center")
