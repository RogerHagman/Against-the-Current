"""The seas you can set out on: each one's chart, ports, currents, traders and look.

A sea is plain data. Ports list what they offer (their amenities: each is a tab in the port
screen and a building on the quay in the close view) and their landmarks (scenery only, such
as a minaret, a church spire or a harbour crane). Add a new amenity or landmark key here and
give it a painter in close.py; a key without one is still drawn, as a plain building with a sign.
"""
from dataclasses import dataclass
from pathlib import Path

from pygame import Vector2

from vessels import BALINGER, COG, HULK, JALBA, MARKAB, SUNBUQ

ROOT = Path(__file__).parent
# The port screen's tabs, in order, and what each place is called on the quay.
AMENITIES = ("market", "shipwright", "inn", "bank")
EVERYTHING = AMENITIES


@dataclass(frozen=True)
class Town:
    """How a port town looks: its size in art pixels on the chart, roof, wall and timber colours, its
    tallest building, and how houses are built ("flat" coral-stone roofs or "gabled" northern ones)."""
    radius: int
    colours: tuple
    tower: str | None
    houses: str


@dataclass(frozen=True)
class PortInfo:
    name: str
    marker: str  # the character that marks the anchorage on the chart
    sailors: int  # sailors idling at the inn on an ordinary day
    stocks: tuple  # (starting stock, comfortable stock) for food, water, salt, cloth and spices
    shipwright: tuple  # the vessels its yards build
    town: Town
    amenities: tuple = EVERYTHING
    landmarks: tuple = ()
    label_offset: tuple = (0, 48)  # where its name sits relative to the pier, in chart pixels


@dataclass(frozen=True)
class Sea:
    key: str
    name: str
    era: str
    blurb: str
    chart_file: Path
    bounds: tuple  # west, south, east and north edges of the chart, in degrees
    ports: tuple
    currents: tuple  # centre, direction, length, width and peak speed of each local flow, in tiles
    merchants: tuple  # name, owner, vessel, speed and bales lifted of each trading ship
    opening: str  # the first notice of a voyage
    labels: tuple  # longitude, latitude, text and style of each name written on the chart
    water: dict  # the painted sea: deep bands, shoal flats, flat detail, surf and beach colours
    warm: bool  # coral grows on the coasts
    house: str  # the counting house, as its tab's heading names it
    inn: str
    yard_talk: str  # what the shipwright says first
    style: str  # how buildings are drawn up close: "levant" or "north"

    @property
    def port_names(self):
        return {port.marker: port.name for port in self.ports}

    def port(self, name):
        return next(port for port in self.ports if port.name == name)

    @property
    def fleet(self):
        seen = []
        for port in self.ports:
            for vessel in port.shipwright:
                if vessel not in seen:
                    seen.append(vessel)
        return sorted(seen, key=lambda vessel: vessel.price)


# ---------------------------------------------------------------- the Red Sea, c. 1300

CORAL_TOWN = ((236, 226, 202), (206, 190, 158), (120, 84, 56))
RED_SEA = Sea(
    key="red_sea",
    name="The Red Sea",
    era="c. 1300 · the Karimi spice trade",
    blurb="Coral reefs, sewn ships and the pilgrim road. Start castaway off the Hijaz and trade pepper "
          "from Aden up to Quseir.",
    chart_file=ROOT / "map.txt",
    bounds=(31.998, 11.080, 46.013, 29.947),
    ports=(
        PortInfo("Jeddah", "1", 30, ((30, 24), (32, 24), (7, 15), (21, 14), (14, 12)), (SUNBUQ, JALBA, MARKAB),
                 Town(15, CORAL_TOWN, "minaret", "flat"), landmarks=("mosque",), label_offset=(150, 42)),
        PortInfo("Suakin", "2", 16, ((24, 25), (20, 24), (23, 15), (7, 15), (5, 15)), (SUNBUQ, JALBA),
                 Town(11, ((242, 236, 220), (214, 204, 182), (104, 80, 60)), "minaret", "flat"),
                 landmarks=("mosque",), label_offset=(-96, 66)),
        PortInfo("Massawa", "3", 22, ((28, 21), (25, 21), (16, 15), (8, 16), (20, 13)), (SUNBUQ, MARKAB),
                 Town(11, ((232, 220, 196), (200, 184, 152), (128, 92, 62)), "minaret", "flat"),
                 landmarks=("mosque",), label_offset=(-60, 84)),
        # Quseir sends Egypt's grain and linen down the sea and wants the Indies' pepper in return.
        PortInfo("Quseir", "4", 14, ((34, 20), (22, 22), (12, 15), (24, 14), (4, 16)), (SUNBUQ, JALBA),
                 Town(9, ((236, 228, 210), (210, 196, 168), (116, 84, 58)), None, "flat"),
                 label_offset=(-120, 40)),
        # Aden is where the India ships unload: spice and cotton cheap, food and water dear.
        PortInfo("Aden", "5", 36, ((8, 20), (8, 22), (6, 15), (22, 14), (30, 12)), (SUNBUQ, JALBA, MARKAB),
                 Town(14, ((226, 214, 190), (196, 178, 146), (110, 80, 56)), "minaret", "flat"),
                 landmarks=("mosque",), label_offset=(0, -60)),
    ),
    currents=(
        (Vector2(53, 40.5), Vector2(-1.04, -1).normalize(), 12.5, 6.8, 0.52),
        (Vector2(65, 55), Vector2(1, -0.24).normalize(), 11, 5, 0.43),
        (Vector2(80, 71.5), Vector2(1.13, 1).normalize(), 13, 5.5, 0.51),
        # The northern sea sets south-east down the middle; the Gulf of Aden flows in through the strait.
        (Vector2(42, 22), Vector2(0.62, 1).normalize(), 12, 4.5, 0.38),
        (Vector2(106, 86), Vector2(-1, -0.3).normalize(), 10, 3.5, 0.46),
    ),
    merchants=(
        ("Mubaraka", "a Jeddah pilgrim broker", JALBA, 2.7, 14),
        ("Fath al-Khayr", "the Karimi house of Ibn Kuwayk", MARKAB, 2.4, 24),
        ("Nasim", "a Suakin fishing family", SUNBUQ, 3.1, 8),
    ),
    opening="Raise anchor with Space. Jeddah is to the east.",
    labels=(
        (40.0, 18.55, "Baḥr al-Qulzum", "sea"),
        (41.3, 22.9, "al-Ḥijāz", "land"),
        (42.4, 18.0, "Tihāma", "land"),
        (35.2, 21.4, "Bilād al-Bujja", "land"),
        (36.0, 14.0, "al-Ḥabasha", "land"),
        (40.55, 15.45, "Dahlak", "small"),
        (41.6, 16.55, "Farasān", "small"),
        (33.95, 28.55, "Ṭūr Sīnāʾ", "land"),
        (33.2, 25.2, "al-Ṣaʿīd", "land"),
        (36.9, 28.0, "Madyan", "land"),
        (42.0, 27.2, "Najd", "land"),
        (45.3, 14.2, "al-Yaman", "land"),
        (45.3, 11.55, "Bilād al-Barbar", "land"),
    ),
    water={"deep": ((20, 58, 92), (26, 78, 114), (33, 101, 132), (44, 128, 146)),
           "flat": ((80, 178, 168), (100, 194, 178)), "detail": (58, 138, 138), "surf": (178, 226, 210),
           "beach": ((236, 216, 168), (246, 232, 196))},
    warm=True,
    house="The Karimi house at",
    inn="The funduq of",
    yard_talk="Every plank sewn with coir, and not an iron nail in her.",
    style="levant",
)


# ---------------------------------------------------------------- the Narrow Seas, c. 1350

NS_WEST, NS_NORTH, NS_LON, NS_LAT = -6.5, 55.6, 0.11, 0.10


def ns_tile(lon, lat):
    """A point on the Narrow Seas chart, in tiles, from its longitude and latitude."""
    return Vector2((lon - NS_WEST) / NS_LON, (NS_NORTH - lat) / NS_LAT)


BRICK_TOWN = ((150, 66, 48), (196, 170, 132), (92, 64, 44))
NARROW_SEAS = Sea(
    key="narrow_seas",
    name="The Narrow Seas",
    era="c. 1350 · wool, wine and the Hanse",
    blurb="Tides, sandbanks and grey water between England and Flanders. Start castaway off the "
          "North Foreland and work up from a raft to a Hanse hulk.",
    chart_file=ROOT / "maps" / "narrow_seas.txt",
    bounds=(-6.5, 47.6, 9.56, 55.6),
    ports=(
        # London ships wool and buys what Flanders and the south send: salt and spice dear.
        PortInfo("London", "1", 34, ((26, 24), (28, 24), (8, 15), (14, 14), (6, 14)), (BALINGER, COG),
                 Town(15, BRICK_TOWN, "spire", "gabled"), landmarks=("church", "crane"), label_offset=(-40, -56)),
        # Bruges, through its outport at Sluis on the Zwin, is the great market of the north.
        PortInfo("Brugge", "2", 26, ((22, 24), (24, 24), (16, 15), (28, 14), (24, 12)), (COG, HULK),
                 Town(14, ((132, 58, 42), (204, 176, 136), (84, 58, 40)), "spire", "gabled"),
                 landmarks=("church", "crane"), label_offset=(70, 46)),
        # Southampton, where the Venetian and Genoese galleys call with spice.
        PortInfo("Southampton", "3", 20, ((26, 22), (26, 22), (10, 15), (12, 14), (18, 13)), (BALINGER, COG),
                 Town(11, BRICK_TOWN, "spire", "gabled"), landmarks=("church",), label_offset=(-130, 30)),
        # Calais, the English wool staple: a garrison town that eats more than it grows, and builds no ships.
        PortInfo("Calais", "4", 18, ((14, 22), (18, 22), (14, 15), (12, 14), (8, 14)), (),
                 Town(10, ((126, 70, 52), (190, 168, 132), (86, 60, 42)), "spire", "gabled"),
                 amenities=("market", "inn", "bank"), landmarks=("castle",), label_offset=(70, 50)),
        # Harfleur at the Seine mouth: Norman grain and Biscay bay salt.
        PortInfo("Harfleur", "5", 16, ((34, 20), (24, 22), (26, 15), (10, 14), (6, 15)), (BALINGER, COG),
                 Town(10, ((96, 84, 72), (206, 184, 146), (90, 62, 44)), "spire", "gabled"),
                 landmarks=("church",), label_offset=(0, 52)),
        # Bremen up the Weser: Hanse grain, herring and Lüneburg salt; dear cloth and spice.
        PortInfo("Bremen", "6", 24, ((32, 20), (26, 22), (28, 15), (6, 15), (4, 16)), (COG, HULK),
                 Town(13, ((140, 56, 40), (186, 150, 112), (80, 54, 38)), "spire", "gabled"),
                 landmarks=("church", "crane"), label_offset=(-110, 20)),
        # Bristol on the Avon: West Country cloth and Gascon wine. No counting house; it trusts its own.
        PortInfo("Bristol", "7", 18, ((24, 22), (28, 22), (12, 15), (26, 14), (4, 16)), (BALINGER, COG),
                 Town(11, BRICK_TOWN, "spire", "gabled"), amenities=("market", "shipwright", "inn"),
                 landmarks=("church",), label_offset=(-20, -56)),
    ),
    currents=(
        # The flood runs harder than the ebb through the Dover Strait: a net set to the north-east.
        (ns_tile(1.5, 51.0), Vector2(1, -0.75).normalize(), 10, 4.5, 0.46),
        (ns_tile(-2.5, 50.1), Vector2(1, -0.12).normalize(), 22, 6.5, 0.30),
        # The Continental coastal current runs north up the Dutch coast and east along Frisia.
        (ns_tile(4.15, 52.4), Vector2(0.45, -1).normalize(), 12, 3.5, 0.34),
        (ns_tile(6.6, 53.75), Vector2(1, -0.12).normalize(), 14, 3.0, 0.30),
        (ns_tile(-5.0, 52.6), Vector2(0.25, -1).normalize(), 14, 5.0, 0.28),
    ),
    merchants=(
        ("Sankt Jürgen", "a Lübeck Hanse merchant", COG, 2.6, 14),
        ("Christopher", "the London wool staplers", HULK, 2.3, 24),
        ("La Nicolas", "a Harfleur salt dealer", BALINGER, 3.0, 8),
    ),
    opening="Raise anchor with Space. London lies up the Thames to the west.",
    labels=(
        (2.9, 53.55, "Mare Germanicum", "sea"),
        (-2.4, 50.05, "Mare Britannicum", "sea"),
        (-5.4, 48.9, "Oceanus", "sea"),
        (-1.3, 52.35, "Anglia", "land"),
        (-3.65, 52.25, "Wallia", "land"),
        (-3.3, 55.25, "Scotia", "land"),
        (0.2, 48.9, "Normannia", "land"),
        (-3.0, 48.25, "Britannia Minor", "land"),
        (2.4, 49.85, "Picardia", "land"),
        (3.6, 50.75, "Flandria", "land"),
        (5.6, 51.95, "Hollandia", "land"),
        (6.7, 53.05, "Frisia", "land"),
        (8.4, 52.3, "Saxonia", "land"),
        (6.6, 50.6, "Lotharingia", "land"),
        (6.8, 53.56, "Waddenzee", "small"),
        (5.45, 52.62, "Zuiderzee", "small"),
        (-4.55, 54.24, "Man", "small"),
    ),
    water={"deep": ((24, 52, 66), (32, 70, 84), (44, 90, 100), (60, 112, 116)),
           "flat": ((150, 152, 118), (166, 164, 128)), "detail": (124, 126, 98), "surf": (204, 220, 212),
           "beach": ((212, 200, 162), (226, 216, 184))},
    warm=False,
    house="The Bardi house at",
    inn="The inn of",
    yard_talk="Clinker oak, every strake riveted to the one below. She'll take a North Sea gale.",
    style="north",
)

SEAS = (RED_SEA, NARROW_SEAS)
