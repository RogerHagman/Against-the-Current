"""A building in the close view, close to: click one of a town's buildings or industries to read its card.

The card shows the place as a painting (assets/closeups, one for each building and industry, northern and
southern where they differ; the chandler and the guildhall show their painted rooms), with its name, the port
and the realm it belongs to, the town's standing, and what the place is for: what an amenity lets you do, what
an industry makes and whether you paid to raise it. Esc, Close, or a click outside shuts it.
"""
from pathlib import Path

import pygame

import fortunes
from nations import NATIONS, flag_image
from town import AMENITY_LABELS, BUILDINGS, INDUSTRY
from ui import (BRASS, BRASS_DARK, INK, INK_FAINT, INK_SOFT, PARCHMENT, PARCHMENT_EDGE, PARCHMENT_SHADE, PIXEL,
                RUBRIC, framed_panel, text, wrap)

SIZE = (1240, 760)
PICTURE = (600, 450)  # the frame round the painting, 4:3 like the close-ups
CLOSEUPS = Path(__file__).parent / "assets" / "closeups"

# Buildings that have no card: the ground under the town and its houses.
PLAIN = {"lot", "pier", "house"}

LANDMARKS = {"church": "Church", "mosque": "Mosque", "crane": "Harbour crane", "castle": "Castle"}

# What each amenity is for, as a stranger would be told it.
ABOUT = {
    "market": "The town's market, where its goods are bought and sold. Prices rise for what the town lacks and "
              "fall for what it has in plenty.",
    "shipyard": "The shipwrights' yard. They build ships to order here, and take your old one in part payment.",
    "bank": "The counting house. Keep coin on account, borrow against your name, fund the town's industry, and "
            "buy shares in the merchant ships of the sea.",
    "inn": "The inn, where sailors wait to sign on, travellers bring the news, and a bed is had for the night.",
    "chandler": "The ship chandler's, for rope, canvas, tar and the stores to fit out a ship.",
    "guildhall": "Where the merchants, the guilds and the crown post their jobs: cargoes to carry, ships to "
                 "rescue, and contracts that build your name.",
    "chancery": "The realm's chancery. Its clerks sell reports on every nation's standing, its garrisons and "
                "its people.",
    "charthouse": "Where charts, rutters and the books of the learned are copied and sold, and where one "
                  "town a year has Aristotle's Meteorologica on its shelves.",
    "church": "The town's church, its tower the first thing a ship sees from the sea.",
    "mosque": "The town's mosque, its minaret the first thing a ship sees from the sea.",
    "crane": "A treadwheel crane on the quay, for lifting heavy cargo in and out of ships' holds.",
    "castle": "The castle that holds the town for its realm and keeps its garrison.",
}
LEVANT_NAMES = {"inn": "Funduq", "guildhall": "Wakala", "chancery": "Dīwān"}

# A word on each industry, after what it makes.
WORK = {
    "windmill": "A post mill on the open fields, grinding the farms' grain to flour.",
    "sheepfold": "A dry-stone fold on the downs, where the flocks are penned and shorn.",
    "salt_pans": "Shallow pans by the shore where the sea is let in and dried by the sun to salt.",
    "lumber_camp": "Woodcutters fell and saw timber, and burn charcoal in clamps under turf.",
    "mine": "Miners drive an adit into the rock for iron, tin and lead, and haul the ore up in buckets.",
    "quarry": "Masons cut the hillside back in terraces and lift the squared blocks with shear-legs.",
    "vineyard": "Vines in rows on the slope, with the press house where the grapes are trodden.",
    "tenter_yard": "Fullers and dyers stretch the woven broadcloth on tenter frames to dry.",
    "palm_grove": "Date palms watered by a channel, their fruit dried for the long voyages.",
    "incense_grove": "Frankincense trees, their bark cut so the resin weeps and hardens to be gathered.",
    "kiln": "A potter's beehive kiln, firing jars and amphorae for the oil, the wine and the grain.",
    "fishery": "A fisherman's hut on stilts, and racks where the catch is dried and salted.",
}


def name_of(building, style):
    kind = building.kind
    if kind in INDUSTRY:
        return INDUSTRY[kind].name
    if kind in LANDMARKS:
        return LANDMARKS[kind]
    if style == "levant" and kind in LEVANT_NAMES:
        return LEVANT_NAMES[kind]
    return building.label or AMENITY_LABELS.get({"shipyard": "shipwright"}.get(kind, kind), kind.title())


def closeup_file(kind, style):
    """The close-up painting for a kind of building in a sea style, or None."""
    for name in (f"{kind}-{'north' if style == 'north' else 'south'}", kind):
        path = CLOSEUPS / f"{name}.png"
        if path.is_file():
            return path
    return None


def drawn(building):
    """The building as the close view draws it, enlarged, for those with no painting."""
    from town import STYLES, Building
    size = 72
    art = pygame.Surface((size, size * 3 // 4))
    art.fill(STYLES[building.style]["ground"])
    copy = Building(building.kind, size / 2, art.get_height() * 0.78, building.style, building.label,
                    building.colours, dict(building.extra))
    BUILDINGS[building.kind][0](art, copy, 0, 0)
    return pygame.transform.scale(art, PICTURE)


class PlaceCard:
    def __init__(self, desk):
        self.desk = desk
        self.fonts = desk.fonts
        self.place = None  # (port name, Building) shown, or None when shut
        self.art, _ = framed_panel(SIZE, 41, border=6)
        self.pictures = {}
        self.flags = {}

    @property
    def open(self):
        return self.place is not None

    def show(self, port, building):
        self.place = (port, building)

    def shut(self):
        self.place = None

    # --- layout, as the ship's card
    def rect(self):
        rect = pygame.Rect((0, 0), SIZE)
        rect.center = self.desk.chart_rect.center
        rect.x -= rect.x % PIXEL
        rect.y -= rect.y % PIXEL
        return rect

    def close_rect(self):
        panel = self.rect()
        return pygame.Rect(panel.right - 220, panel.top + 52, 150, 57)

    def handle_click(self, position):
        if self.close_rect().collidepoint(position) or not self.rect().collidepoint(position):
            self.shut()

    # --- pictures
    def picture(self, building, voyage, port):
        style = building.style
        key = building.kind
        path = None
        if key in ("chandler", "guildhall", "chancery", "charthouse"):  # their painted rooms, where there are some
            from port_ui import PAINTINGS, painted
            looks = (*voyage.sea.paintings(port), style) if port in voyage.sea.port_names.values() else (style,)
            name = painted(key, tuple(dict.fromkeys(looks)), voyage.level(port))
            path = PAINTINGS / name if name and (PAINTINGS / name).is_file() else None
        if path is None and key not in ("chandler", "guildhall", "chancery", "charthouse"):
            path = closeup_file(key, style)
        cache = (str(path), key, style)
        if cache not in self.pictures:
            if path is None:
                self.pictures[cache] = drawn(building)
            else:
                image = pygame.image.load(path).convert() if pygame.display.get_surface() else pygame.image.load(path)
                scale = min(PICTURE[0] / image.get_width(), PICTURE[1] / image.get_height())
                size = (round(image.get_width() * scale), round(image.get_height() * scale))
                self.pictures[cache] = pygame.transform.smoothscale(image, size)
        return self.pictures[cache]

    def flag(self, key):
        if key not in self.flags:
            self.flags[key] = flag_image(NATIONS[key], 5)
        return self.flags[key]

    # --- what it says
    def facts(self, voyage, port, building):
        """(label, value, note) rows for the side of the card."""
        info = fortunes.PLACES.get(port)
        nation = NATIONS.get(info.nation) if info and info.nation else None
        people = round(voyage.population.get(port, info.population if info else 0))
        level = voyage.level(port)
        rows = [("Port", port, f"A {level} town of {people:,} people" if people else f"A {level} town"),
                ("Realm", nation.name[:1].upper() + nation.name[1:] if nation else "No realm holds it", None)]
        kind = building.kind
        if kind in INDUSTRY:
            industry = INDUSTRY[kind]
            rows.append(("It makes", industry.produces.capitalize(), None))
            if kind in voyage.funded(port):
                rows.append(("Raised by", "Your investment", "The market here sells you its goods for less"))
            else:
                rows.append(("Raised by", "The town", None))
        elif kind == "shipyard" and info and info.shipwright:
            from vessels import VESSELS
            built = [VESSELS[key].name for key in info.shipwright if key in VESSELS]
            if built:
                rows.append(("Builds", ", ".join(built), None))
        if kind in ABOUT and kind not in LANDMARKS and (voyage.docked is None or voyage.docked.name != port):
            rows.append(("To go in", "Make port here, then press T", None))
        return rows, nation

    def about(self, building):
        kind = building.kind
        if kind in INDUSTRY:
            return WORK.get(kind, "")
        return ABOUT.get(kind, "")

    # --- drawing
    def draw(self, canvas, voyage, cursor):
        port, building = self.place
        fonts, desk = self.fonts, self.desk
        canvas.blit(desk.shade, desk.chart_rect)
        panel = self.rect()
        canvas.blit(self.art, panel)
        left, right = panel.x + 60, panel.right - 60
        style = building.style
        kind = building.kind
        what = "Industry" if kind in INDUSTRY else "Landmark" if kind in LANDMARKS else "Amenity"
        text(canvas, fonts["heading"], f"{what} of {port}", (left + 4, panel.y + 52), RUBRIC)
        named = text(canvas, fonts["market_title"], name_of(building, style), (left, panel.y + 80))
        rows, nation = self.facts(voyage, port, building)
        if nation:
            flag = self.flag(nation.key)
            canvas.blit(flag, flag.get_rect(midleft=(named.right + 24, named.centery + 4)))
        close = self.close_rect()
        pygame.draw.rect(canvas, PARCHMENT_SHADE if close.collidepoint(cursor) else PARCHMENT, close, border_radius=3)
        pygame.draw.rect(canvas, INK, close, 3, border_radius=3)
        text(canvas, fonts["body"], "Close", close.center, INK, "center")

        # The painting in a brass-edged frame.
        box = pygame.Rect(left, panel.y + 186, *PICTURE)
        picture = self.picture(building, voyage, port)
        shown = picture.get_rect(center=box.center)
        canvas.blit(picture, shown)
        pygame.draw.rect(canvas, BRASS, shown.inflate(12, 12), 6)
        pygame.draw.rect(canvas, BRASS_DARK, shown.inflate(14, 14), 2)
        pygame.draw.rect(canvas, INK, shown.inflate(2, 2), 2)

        # Beside it, where it stands and what it is.
        column = box.right + 50
        width = right - column
        y = box.y - 6
        for label, value, note in rows:
            text(canvas, fonts["small"], label, (column, y), INK_SOFT)
            lines = wrap(fonts["body"], value, width)
            for index, line in enumerate(lines):
                text(canvas, fonts["body"], line, (column, y + 26 + index * 32), INK)
            y += 26 + 32 * len(lines)
            if note:
                for line in wrap(fonts["tiny"], note, width):
                    text(canvas, fonts["tiny"], line, (column, y - 2), INK_FAINT)
                    y += 22
            y += 12
        about = self.about(building)
        if about:
            y += 4
            pygame.draw.line(canvas, PARCHMENT_EDGE, (column, y), (right, y), 2)
            y += 14
            for line in wrap(fonts["italic"], about, width):
                if y + fonts["italic"].get_linesize() > panel.bottom - 40:
                    break
                text(canvas, fonts["italic"], line, (column, y), INK)
                y += fonts["italic"].get_linesize() - 3


def building_at(view, point):
    """The (port, building) drawn under a point in the close view's scene, or None."""
    spot = view.position_at(point)
    if spot is None:
        return None
    from town import CELL
    art = spot * CELL
    best, nearest = None, None
    for port, town in view.towns.items():
        for building in town.buildings:
            if building.ground or building.kind in PLAIN:
                continue
            reach = BUILDINGS[building.kind][1]
            hit = pygame.Rect(building.x - reach * 0.8, building.y - reach * 1.6, reach * 1.6, reach * 1.6 + 4)
            if not hit.collidepoint(art):
                continue
            distance = art.distance_to((building.x, building.y - reach * 0.6))
            if nearest is None or distance < nearest:
                best, nearest = (port, building), distance
    return best
