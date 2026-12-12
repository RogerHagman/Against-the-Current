"""The seas you can set out on: each one's chart, ports, currents, traders and look.

A sea is plain data. Its ports are in data/ports.toml, and what their markets sell in data/goods.toml. Seas of one world (Europe) are windows on a single grid of tiles, 0.11 degrees of
longitude by 0.10 of latitude, so a ship that sails off one chart's edge comes out on the next: see
neighbour() and tools/europe.py. Ports list what they offer (their amenities: each is a tab in the port
screen and a building on the quay in the close view) and their landmarks (scenery only, such
as a minaret, a church spire or a harbour crane). Add a new amenity or landmark key here and
give it a painter in close.py; a key without one is still drawn, as a plain building with a sign.
"""
import os
from dataclasses import dataclass
from pathlib import Path

from pygame import Vector2

from gamedata import load
from vessels import BALINGER, CARAVEL, COG, HULK, JALBA, MARKAB, NEF, SUNBUQ, VESSELS

ROOT = Path(__file__).parent
# The port screen's tabs, in order, and what each place is called on the quay.
AMENITIES = ("market", "chandler", "shipwright", "inn", "bank", "chancery", "charthouse")
EVERYTHING = AMENITIES[:6]  # a port that lists none has all but a chart house, which only a few towns keep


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
    shipwright: tuple  # the vessels its yards build
    town: Town
    amenities: tuple = EVERYTHING
    landmarks: tuple = ()
    label_offset: tuple = (0, 48)  # where its name sits relative to the pier, in chart pixels
    look: str | None = None  # how its scenes and buildings are drawn, when not in its sea's style
    faith: str = "christian"  # what its people will and won't buy (data/goods.toml, by_faith)
    nation: str = ""  # the realm that holds it (data/nations.toml)
    population: int = 0  # its people, each paying the crown a head tax
    paintings: str | None = None  # the look of the paintings in its buildings, when not its own ("mediterranean")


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
    merchants: tuple  # name, owner, vessel, speed and bales lifted of each trading ship; each sets out
    # from the sea's ports in turn (the first from the first port), so six ships in five ports share one
    opening: str  # the first notice of a voyage
    labels: tuple  # longitude, latitude, text and style of each name written on the chart
    water: dict  # the painted sea: deep bands, shoal flats, flat detail, surf and beach colours
    warm: bool  # coral grows on the coasts
    house: str  # the counting house, as its tab's heading names it
    inn: str
    yard_talk: str  # what the shipwright says first
    style: str  # how buildings are drawn up close: "levant", "north" or "south"
    world: str = ""  # seas of the same world join at their edges

    @property
    def called(self):
        """The sea's name as it reads mid-sentence: "the Baltic", "Iberia and the Strait"."""
        return "the " + self.name[4:] if self.name.startswith("The ") else self.name

    def look(self, port_name):
        return self.port(port_name).look or self.style

    def paintings(self, port_name):
        """The looks of the paintings hung in a port's buildings, the first that has one for a room winning:
        its own paintings' look, where it has one, then its look."""
        return tuple(dict.fromkeys((self.port(port_name).paintings or self.look(port_name), self.look(port_name))))

    def lonlat(self, position, size):
        """The longitude and latitude of a point on this sea's chart, in tiles; size is the chart's in tiles."""
        west, south, east, north = self.bounds
        return west + position[0] * (east - west) / size[0], north - position[1] * (north - south) / size[1]

    def tile(self, lon, lat, size):
        west, south, east, north = self.bounds
        return Vector2((lon - west) * size[0] / (east - west), (north - lat) * size[1] / (north - south))

    def contains(self, lon, lat):
        west, south, east, north = self.bounds
        return west <= lon <= east and south <= lat <= north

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


def read_ports():
    """Every sea's ports from data/ports.toml, by sea key."""
    data = load("ports")
    palettes = data.pop("palettes")
    seas = {}
    test_4x = bool(os.environ.get("AGAINST_THE_CURRENT_TEST_4X"))
    for sea, ports in data.items():
        if sea.endswith("_4x"):  # ports on the 4x test's chart only, added to their sea's
            if test_4x:
                seas[sea[:-3]] += read_port_list(ports, palettes)
            continue
        seas[sea] = read_port_list(ports, palettes)
    return seas


def read_port_list(ports, palettes):
    return tuple(
        PortInfo(port["name"], port["marker"], port["sailors"],
                 tuple(VESSELS[key] for key in port.get("shipwright", ())),
                 Town(port["town"]["radius"], colours(port["town"]["colours"], palettes),
                      port["town"].get("tower"), port["town"]["houses"]),
                 tuple(port.get("amenities", EVERYTHING)) + ("charthouse",) * port.get("chart_house", False),
                 tuple(port.get("landmarks", ())),
                 tuple(port.get("label_offset", (0, 48))), port.get("look"), port.get("faith", "christian"),
                 port["nation"], port["population"], port.get("paintings"))
        for port in ports)


def colours(given, palettes):
    """A town's roof, wall and timber colours: a palette's name, or the three colours themselves."""
    return tuple(tuple(colour) for colour in (palettes[given] if isinstance(given, str) else given))


PORTS = read_ports()
NATION_OF = {port.name: port.nation for ports in PORTS.values() for port in ports}  # port names are unique


# ---------------------------------------------------------------- the Red Sea, c. 1300

def tiles_of(currents, bounds, chart_file, stretch=1.0):
    """Currents given in degrees (centre longitude and latitude, length and width in degrees of longitude) as
    the game uses them, in tiles of the chart as drawn. Directions are on the chart, whose tiles keep their
    shape at any scale. stretch scales a direction's north-south part, for a chart drawn at another aspect
    from the one its currents were read off (the traced 4x Red Sea is true to shape; map.txt is squashed)."""
    west, south, east, north = bounds
    rows = [row for row in Path(chart_file).read_text(encoding="utf-8").splitlines() if row]
    cols, count = len(rows[0]), len(rows)
    across = cols / (east - west)
    return tuple((Vector2((lon - west) * across, (north - lat) * count / (north - south)),
                  Vector2(direction.x, direction.y * stretch).normalize(),
                  length * across, width * across, speed)
                 for lon, lat, direction, length, width, speed in currents)


# The 4x test (main.py --test-4x): the Red Sea on tiles a quarter the size, from maps/red_sea_4x.txt.
TEST_4X = bool(os.environ.get("AGAINST_THE_CURRENT_TEST_4X"))
RED_SEA_CHART = ROOT / "maps" / "red_sea_4x.txt" if TEST_4X else ROOT / "map.txt"
RED_SEA_BOUNDS = (31.998, 11.080, 46.013, 29.947)

RED_SEA = Sea(
    key="red_sea",
    name="The Red Sea (4x test)" if TEST_4X else "The Red Sea",
    era="c. 1300 · the Karimi spice trade",
    blurb="Coral reefs, sewn ships and the pilgrim road. Start castaway off the Hijaz and trade pepper "
          "from Aden up to Quseir.",
    chart_file=RED_SEA_CHART,
    bounds=RED_SEA_BOUNDS,
    ports=PORTS["red_sea"],
    currents=tiles_of((
        (38.24, 21.6414, Vector2(-1.04, -1).normalize(), 1.4722, 0.8009, 0.52),
        (39.6533, 18.6678, Vector2(1, -0.24).normalize(), 1.2955, 0.5889, 0.43),
        (41.4198, 15.2841, Vector2(1.13, 1).normalize(), 1.5311, 0.6478, 0.51),
        # The northern sea sets south-east down the middle; the Gulf of Aden flows in through the strait.
        (36.9445, 25.4353, Vector2(0.62, 1).normalize(), 1.4133, 0.53, 0.38),
        (44.4819, 12.3105, Vector2(-1, -0.3).normalize(), 1.1777, 0.4122, 0.46),
    ), RED_SEA_BOUNDS, RED_SEA_CHART, 1.86 if TEST_4X else 1.0),
    merchants=(
        ("Mubaraka", "a Jeddah pilgrim broker", JALBA, 2.7, 14),
        ("Fath al-Khayr", "the Karimi house of Ibn Kuwayk", MARKAB, 2.4, 24),
        ("Nasim", "a Suakin fishing family", SUNBUQ, 3.1, 8),
        ("Salama", "a Quseir grain merchant", JALBA, 2.8, 12),
        ("Fayruz", "an Aden pepper broker", SUNBUQ, 3.0, 10),
        ("Yaqut", "the Karimi house of al-Kharrubi", MARKAB, 2.5, 22),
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
        (43.0, 11.25, "Bilād al-Barbar", "land"),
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


NARROW_SEAS = Sea(
    key="narrow_seas",
    name="The Narrow Seas",
    era="c. 1350 · wool, wine and the Hanse",
    blurb="Tides, sandbanks and grey water between England and Flanders. Start castaway off the "
          "North Foreland and work up from a raft to a Hanse hulk.",
    chart_file=ROOT / "maps" / "narrow_seas.txt",
    bounds=(-6.5, 47.6, 9.56, 55.6),
    ports=PORTS["narrow_seas"],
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
        ("Margaret", "a Calais Staple merchant", COG, 2.5, 16),
        ("Saint-Jacques", "a Rouen wine merchant", COG, 2.6, 13),
        ("Sankt Marien", "a Bremen grain shipper", HULK, 2.3, 22),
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
    world="europe",
)


def grid_tile(west, north):
    """A point on a European chart, in tiles, from its longitude and latitude, for the chart whose
    north-west corner is at (west, north)."""
    return lambda lon, lat: Vector2((lon - west) / NS_LON, (north - lat) / NS_LAT)


# ---------------------------------------------------------------- the Baltic, c. 1350

bt = grid_tile(6.26, 61.6)
BALTIC = Sea(
    key="baltic",
    name="The Baltic",
    era="c. 1350 · the Hanse at its height",
    blurb="Grain, herring, furs and wax round the East Sea's Hanse towns. Start castaway in the Bay of "
          "Lübeck; sail north round the Skaw into the Narrow Seas.",
    chart_file=ROOT / "maps" / "baltic.txt",
    bounds=(6.26, 53.6, 24.96, 61.6),
    ports=PORTS["baltic"],
    currents=(
        # The Baltic's surplus water runs out north through the Sound and the Kattegat...
        (bt(12.7, 55.9), Vector2(0.1, -1).normalize(), 4, 1.5, 0.45),
        (bt(11.6, 57.0), Vector2(0.15, -1).normalize(), 14, 4, 0.30),
        # ...while the Jutland current sets north up the west coast, and the Skagerrak's turns west by Norway.
        (bt(7.6, 56.4), Vector2(0.1, -1).normalize(), 12, 3, 0.30),
        (bt(8.6, 58.0), Vector2(-1, 0.15).normalize(), 12, 3, 0.34),
    ),
    merchants=(
        ("Marienknecht", "a Danzig grain shipper", COG, 2.6, 14),
        ("Sankt Peter", "the Gotland company at Visby", HULK, 2.3, 24),
        ("Snäckan", "a Stockholm iron dealer", BALINGER, 3.0, 8),
        ("Sankt Georg", "the Teutonic Order's trading office", COG, 2.5, 16),
        ("Sankt Nikolaus", "a Riga fur and wax trader", COG, 2.6, 14),
        ("Sankt Erik", "a Stockholm butter and hide merchant", BALINGER, 2.9, 9),
    ),
    opening="Raise anchor with Space. Lübeck lies up the Trave to the south-west.",
    labels=(
        (19.4, 56.1, "Mare Balticum", "sea"),
        (7.1, 57.2, "Mare Germanicum", "small"),
        (9.0, 57.85, "Skagerrak", "small"),
        (11.45, 56.85, "Kattegat", "small"),
        (23.1, 59.72, "Sinus Finnicus", "small"),
        (23.4, 57.55, "Sinus Livonicus", "small"),
        (9.3, 56.35, "Dania", "land"),
        (8.6, 60.3, "Norvegia", "land"),
        (15.6, 60.2, "Svecia", "land"),
        (13.6, 55.85, "Scania", "land"),
        (23.0, 61.0, "Finlandia", "land"),
        (24.5, 58.75, "Livonia", "land"),
        (22.3, 56.8, "Curonia", "land"),
        (20.6, 54.15, "Prussia", "land"),
        (16.0, 53.95, "Pomerania", "land"),
        (10.0, 54.1, "Holsatia", "land"),
        (18.7, 57.45, "Gotlandia", "small"),
    ),
    water={"deep": ((22, 46, 60), (30, 62, 76), (40, 80, 92), (54, 100, 108)),
           "flat": ((146, 150, 120), (162, 164, 132)), "detail": (120, 124, 98), "surf": (198, 214, 210),
           "beach": ((210, 200, 166), (224, 216, 188))},
    warm=False,
    house="The Kontor at",
    inn="The alehouse of",
    yard_talk="Prussian oak, clinker-laid and riveted. A cog by Michaelmas, if your silver is good.",
    style="north",
    world="europe",
)


# ---------------------------------------------------------------- the Bay of Biscay, c. 1350

bb = grid_tile(-11.67, 47.6)
BISCAY = Sea(
    key="biscay",
    name="The Bay of Biscay",
    era="c. 1350 · Gascon wine and bay salt",
    blurb="The English king's wine at Bordeaux, the salt pans of the Bay, Basque yards and the pilgrim "
          "road to Santiago. Start castaway off Belle-Île; the Narrow Seas lie north.",
    chart_file=ROOT / "maps" / "biscay.txt",
    bounds=(-11.67, 39.6, -0.23, 47.6),
    ports=PORTS["biscay"],
    currents=(
        # The Portugal current sets south down the Atlantic coast; the Gironde and Loire run out on the ebb.
        (bb(-9.6, 41.2), Vector2(0, 1), 20, 4, 0.28),
        (bb(-1.25, 45.62), Vector2(-1, 0.1).normalize(), 3, 1.5, 0.30),
        (bb(-2.3, 47.24), Vector2(-1, 0), 2.5, 1.5, 0.26),
        # A slow counter-clockwise drift round the Bay itself.
        (bb(-5.0, 44.2), Vector2(1, -0.2).normalize(), 22, 5, 0.12),
    ),
    merchants=(
        ("La Margarete", "the Bordeaux wine fleet", COG, 2.6, 14),
        ("Sainte-Anne", "a Nantes salt dealer", BALINGER, 3.0, 8),
        ("San Juan", "a Bilbao iron shipper", COG, 2.5, 16),
        ("Sainte-Marie", "a Bayonne shipowner", COG, 2.6, 15),
        ("Santa María", "a Bermeo fishing family", BALINGER, 3.0, 8),
        ("Santiago", "a Coruña pilgrim shipper", COG, 2.5, 14),
    ),
    opening="Raise anchor with Space. Nantes is up the Loire to the east.",
    labels=(
        (-5.6, 45.2, "Sinus Aquitanicus", "sea"),
        (-10.6, 43.0, "Oceanus", "sea"),
        (-0.8, 46.55, "Pictavia", "land"),
        (-0.75, 44.3, "Aquitania", "land"),
        (-2.5, 43.0, "Vasconia", "small"),
        (-7.9, 42.55, "Gallaecia", "land"),
        (-5.8, 43.28, "Asturias", "small"),
        (-4.0, 41.8, "Castella", "land"),
        (-8.1, 40.55, "Portugallia", "land"),
        (-1.5, 42.75, "Navarra", "small"),
        (-0.7, 42.6, "Pyrenaei", "small"),
    ),
    water={"deep": ((20, 48, 74), (28, 66, 94), (40, 88, 112), (58, 112, 128)),
           "flat": ((168, 164, 126), (182, 178, 140)), "detail": (130, 128, 100), "surf": (214, 228, 226),
           "beach": ((222, 206, 160), (236, 222, 184))},
    warm=False,
    house="The money-changers at",
    inn="The inn of",
    yard_talk="Basque oak and Basque hands. Our balingers go after the whale and come home.",
    style="north",
    world="europe",
)


# ---------------------------------------------------------------- Iberia and the Strait, c. 1350

ib = grid_tile(-11.67, 39.6)
IBERIA = Sea(
    key="iberia",
    name="Iberia and the Strait",
    era="c. 1350 · Castile, Granada and the Marinids",
    blurb="Genoese bankers at Seville, Nasrid silk at Málaga, Marinid Ceuta across the Strait, whose "
          "current runs ever into the Middle Sea. Start castaway off the Algarve; Biscay lies north.",
    chart_file=ROOT / "maps" / "iberia.txt",
    bounds=(-11.67, 31.6, 4.39, 39.6),
    ports=PORTS["iberia"],
    currents=(
        # The Atlantic pours into the Middle Sea through the Strait, and runs on along the Spanish shore.
        (ib(-5.6, 35.97), Vector2(1, 0), 8, 2.5, 0.65),
        (ib(-4.0, 36.25), Vector2(1, 0.1).normalize(), 16, 4, 0.34),
        # The Portugal current sets south, and the Canary current south-west down the Moroccan coast.
        (ib(-9.7, 38.3), Vector2(0, 1), 18, 4, 0.28),
        (ib(-8.5, 33.4), Vector2(-0.55, 1).normalize(), 18, 5, 0.30),
    ),
    merchants=(
        ("Santa Clara", "a Genoese house at Seville", NEF, 2.3, 22),
        ("São Vicente", "a Lisbon shipper", CARAVEL, 3.1, 9),
        ("al-Mubāraka", "a Málaga silk merchant", CARAVEL, 3.0, 9),
        ("al-Zahra", "a Ceuta coral merchant", CARAVEL, 3.0, 9),
        ("Santa Eulàlia", "a Barcelona cloth house", NEF, 2.4, 20),
        ("San Ginés", "a Murcian wool merchant", CARAVEL, 3.1, 10),
    ),
    opening="Raise anchor with Space. Lagos is just to the north-west.",
    labels=(
        (-11.0, 35.9, "Oceanus", "sea"),
        (-1.4, 36.55, "Mare Mediterraneum", "sea"),
        (-6.75, 35.98, "Fretum Herculeum", "small"),
        (-8.25, 38.85, "Portugallia", "land"),
        (-5.3, 37.75, "Andalusia", "land"),
        (-3.4, 37.4, "Granata", "small"),
        (-3.0, 39.0, "Castella", "land"),
        (-1.5, 38.1, "Murcia", "small"),
        (-5.4, 33.2, "Mauretania", "land"),
        (1.5, 34.8, "Barbaria", "land"),
        (2.0, 39.15, "Baleares", "small"),
    ),
    water={"deep": ((18, 50, 86), (26, 70, 108), (38, 94, 128), (56, 122, 146)),
           "flat": ((190, 176, 128), (204, 192, 146)), "detail": (150, 138, 104), "surf": (224, 236, 236),
           "beach": ((230, 210, 160), (242, 226, 186))},
    warm=False,
    house="The Genoese bank at",
    inn="The inn of",
    yard_talk="Two lateens on a light hull: she'll beat up the coast against wind and current both.",
    style="south",
    world="europe",
)

# ---------------------------------------------------------------- the North Sea, c. 1350

nt = grid_tile(-6.5, 62.6)
NORTH_SEA = Sea(
    key="north_sea",
    name="The North Sea",
    era="c. 1350 · Scots wool, Bergen fish and the Hanse",
    blurb="Grey seas between Scotland and Norway; the Hanse ships Bergen's stockfish south. Start castaway "
          "off the Forth.",
    chart_file=ROOT / "maps" / "north_sea.txt",
    bounds=(-6.5, 55.6, 6.7, 62.6),
    ports=PORTS["north_sea"],
    currents=(
        # Atlantic water comes in round Orkney and Shetland and sets south down Scotland's east coast...
        (nt(-1.8, 59.5), Vector2(0.3, 1).normalize(), 16, 5, 0.32),
        (nt(-1.6, 57.0), Vector2(0.1, 1).normalize(), 14, 4, 0.26),
        # ...and the Norwegian coastal current runs north up the coast past Bergen.
        (nt(4.6, 59.6), Vector2(-0.1, -1).normalize(), 22, 4, 0.36),
        # The tides race through the Pentland Firth.
        (nt(-3.1, 58.72), Vector2(1, 0.1).normalize(), 6, 1.5, 0.5),
    ),
    merchants=(
        ("Sankt Olav", "the Hanse Kontor at Bergen", COG, 2.6, 15),
        ("Mary of Leith", "an Edinburgh wool merchant", BALINGER, 3.0, 8),
        ("Sankt Jakob", "a Lübeck stockfish shipper", HULK, 2.3, 24),
        ("Bonaventure", "an Aberdeen salmon dealer", BALINGER, 2.9, 8),
        ("Magnus", "a Kirkwall trader", COG, 2.5, 13),
        ("Christofer", "a Bremen beer shipper", COG, 2.6, 14),
    ),
    opening="Raise anchor with Space. Leith lies up the Forth to the south-west.",
    labels=(
        (1.5, 58.6, "Mare Germanicum", "sea"),
        (-4.3, 57.1, "Scotia", "land"),
        (6.0, 61.4, "Norvegia", "land"),
        (-3.1, 59.3, "Orcades", "small"),
        (-1.2, 60.75, "Hetland", "small"),
        (-6.0, 57.9, "Insulae", "small"),
        (-3.3, 57.85, "Moravia", "small"),
    ),
    water={"deep": ((20, 42, 56), (28, 58, 72), (38, 76, 88), (52, 96, 104)),
           "flat": ((142, 148, 122), (158, 162, 134)), "detail": (118, 122, 98), "surf": (196, 214, 212),
           "beach": ((206, 198, 166), (220, 214, 188))},
    warm=False,
    house="The Kontor at",
    inn="The alehouse of",
    yard_talk="Clinker pine, rivets and tarred moss in every seam. She'll ride the Atlantic's swell.",
    style="north",
    world="europe",
)


# ---------------------------------------------------------------- Ireland, c. 1350

ir = grid_tile(-16.4, 56.6)
IRELAND = Sea(
    key="ireland",
    name="Ireland",
    era="c. 1350 · the English lordship and the Gaelic west",
    blurb="Hides, salmon and frieze from the English towns on Ireland's coast, Spanish wine into Galway. "
          "Start castaway off Cork.",
    chart_file=ROOT / "maps" / "ireland.txt",
    bounds=(-16.4, 49.6, -6.5, 56.6),
    ports=PORTS["ireland"],
    currents=(
        # The Atlantic drift sets north-east past Ireland's west coast...
        (ir(-11.0, 53.0), Vector2(0.4, -1).normalize(), 24, 8, 0.24),
        # ...and east along the south coast toward St George's Channel.
        (ir(-8.5, 51.3), Vector2(1, -0.15).normalize(), 18, 4, 0.22),
        (ir(-8.0, 55.6), Vector2(1, 0.1).normalize(), 14, 4, 0.24),
    ),
    merchants=(
        ("Trinity", "a Waterford wine merchant", COG, 2.5, 14),
        ("Notre-Dame", "a Bordeaux wine shipper", COG, 2.6, 15),
        ("Michael", "a Bristol hide dealer", BALINGER, 3.0, 8),
        ("San Telmo", "a Galicia fish merchant", CARAVEL, 3.0, 9),
        ("Saint Patrick", "a Galway tribe's ship", BALINGER, 2.9, 9),
        ("George", "a Cork butter and hide trader", COG, 2.5, 13),
    ),
    opening="Raise anchor with Space. Cork harbour lies just to the north.",
    labels=(
        (-13.5, 53.0, "Oceanus Hibernicus", "sea"),
        (-8.0, 53.3, "Hibernia", "land"),
        (-9.4, 51.9, "Momonia", "small"),
        (-8.8, 54.1, "Connacia", "small"),
        (-7.6, 54.8, "Ultonia", "small"),
    ),
    water={"deep": ((20, 46, 62), (28, 64, 80), (40, 84, 98), (56, 106, 114)),
           "flat": ((148, 152, 120), (164, 166, 132)), "detail": (122, 124, 98), "surf": (202, 220, 214),
           "beach": ((210, 200, 164), (224, 216, 186))},
    warm=False,
    house="The Lombards' house at",
    inn="The inn of",
    yard_talk="Oak and Irish elm, clinker-built. She'll take the western swell and come home.",
    style="north",
    world="europe",
)


# ---------------------------------------------------------------- the Gulf of Finland, c. 1350

gf = grid_tile(23.2, 62.6)
GULF = Sea(
    key="gulf",
    name="The Gulf of Finland",
    era="c. 1350 · the road to Novgorod",
    blurb="Furs, wax and walrus ivory come down from Novgorod to the Hanse's ships at the Neva. Start "
          "castaway off Hogland.",
    chart_file=ROOT / "maps" / "gulf.txt",
    bounds=(23.2, 57.0, 33.76, 62.6),
    ports=PORTS["gulf"],
    currents=(
        # Water comes in along the Estonian shore and goes out along the Finnish: a slow anticlockwise turn.
        (gf(26.0, 59.75), Vector2(1, 0.05).normalize(), 20, 3, 0.18),
        (gf(26.5, 60.2), Vector2(-1, 0.05).normalize(), 20, 3, 0.2),
        # The Neva pours out into its bay.
        (gf(29.6, 59.96), Vector2(-1, 0), 6, 1.5, 0.3),
    ),
    merchants=(
        ("Sankt Petri", "the Peterhof at Novgorod", COG, 2.6, 14),
        ("Sankt Olai", "a Reval wax merchant", COG, 2.5, 13),
        ("Sankt Gertrud", "a Lübeck fur trader", HULK, 2.3, 22),
        ("Sankt Hans", "a Narva flax dealer", BALINGER, 2.9, 8),
        ("Sankt Henrik", "the Viborg castle's ship", BALINGER, 2.9, 8),
        ("Sankt Laurentius", "a Visby company", COG, 2.6, 14),
    ),
    opening="Raise anchor with Space. Reval lies to the south-west.",
    labels=(
        (27.0, 59.85, "Sinus Finnicus", "sea"),
        (27.5, 61.4, "Carelia", "land"),
        (26.0, 58.6, "Estonia", "land"),
        (30.5, 58.6, "Novgardia", "land"),
        (31.5, 60.85, "Ladoga", "small"),
        (27.65, 58.5, "Peipus", "small"),
        (24.2, 57.55, "Livonia", "small"),
    ),
    water={"deep": ((22, 44, 58), (30, 60, 72), (40, 78, 88), (54, 98, 104)),
           "flat": ((144, 148, 120), (160, 162, 132)), "detail": (118, 122, 98), "surf": (196, 212, 210),
           "beach": ((208, 198, 166), (222, 214, 188))},
    warm=False,
    house="The Kontor at",
    inn="The alehouse of",
    yard_talk="Pine planks on oak frames, clinker-laid. The Russians build their own boats for the river.",
    style="north",
    world="europe",
)


# ---------------------------------------------------------------- the Western Mediterranean, c. 1350

wm = grid_tile(-0.89, 44.8)
WESTERN_MED = Sea(
    key="western_med",
    name="The Western Mediterranean",
    era="c. 1350 · Genoa, Barcelona and Tunis",
    blurb="Genoese and Catalan carracks, Provençal soap, Carrara marble and Saharan gold at Tunis. Start "
          "castaway in the Gulf of Lion.",
    chart_file=ROOT / "maps" / "western_med.txt",
    bounds=(-0.89, 35.8, 11.65, 44.8),
    ports=PORTS["western_med"],
    currents=(
        # Atlantic water from the Strait runs east along the Barbary shore...
        (wm(4.0, 37.2), Vector2(1, 0.05).normalize(), 30, 4, 0.30),
        # ...and the Northern current turns west and south-west along the Riviera and the Gulf of Lion.
        (wm(8.0, 43.7), Vector2(-1, 0.3).normalize(), 18, 3, 0.26),
        (wm(4.0, 42.8), Vector2(-0.6, 1).normalize(), 18, 4, 0.22),
        (wm(1.2, 40.6), Vector2(-0.5, 1).normalize(), 14, 3, 0.2),
        # The Bonifacio strait between Corsica and Sardinia.
        (wm(9.2, 41.3), Vector2(1, 0), 4, 1.2, 0.4),
    ),
    merchants=(
        ("San Giorgio", "a Genoese company", NEF, 2.3, 22),
        ("Santa Creu", "a Barcelona coral house", NEF, 2.4, 20),
        ("Sainte-Madeleine", "a Marseille soap merchant", CARAVEL, 3.0, 9),
        ("San Ranieri", "a Pisan marble shipper", NEF, 2.3, 18),
        ("al-Mansūra", "a Tunis gold merchant", CARAVEL, 3.0, 9),
        ("Sant Jordi", "a Valencia paper dealer", CARAVEL, 3.1, 10),
    ),
    opening="Raise anchor with Space. Marseille lies to the north-east.",
    labels=(
        (5.0, 40.2, "Mare Mediterraneum", "sea"),
        (3.9, 42.9, "Sinus Gallicus", "small"),
        (9.5, 43.6, "Mare Ligusticum", "small"),
        (0.6, 41.6, "Aragonia", "land"),
        (4.8, 44.2, "Provincia", "land"),
        (11.0, 43.4, "Tuscia", "land"),
        (9.05, 42.2, "Corsica", "small"),
        (9.0, 40.2, "Sardinia", "small"),
        (6.0, 36.4, "Africa", "land"),
        (2.7, 39.75, "Baleares", "small"),
    ),
    water={"deep": ((16, 56, 96), (24, 78, 120), (36, 104, 140), (54, 132, 158)),
           "flat": ((188, 180, 136), (202, 196, 154)), "detail": (148, 142, 110), "surf": (226, 238, 238),
           "beach": ((232, 214, 166), (244, 230, 192))},
    warm=False,
    house="The Genoese bank at",
    inn="The inn of",
    yard_talk="Carvel-built on Ligurian oak, lateen or square-rigged as you please. A nef by Easter.",
    style="south",
    world="europe",
)

def traced(sea):
    """On the 4x test, a European sea whose chart has been traced at 4x (tools/trace_sea.py, data/traces.toml)
    sails on it: the same bounds and ports on tiles a quarter the size, its currents scaled to match. A sea not
    yet traced stays as it is, so the world can be traced a sea at a time."""
    import tomllib
    from dataclasses import replace
    if not TEST_4X or sea is RED_SEA:
        return sea
    with open(ROOT / "data" / "traces.toml", "rb") as file:
        entry = tomllib.load(file).get(sea.key)
    if not entry or entry.get("grid") != "europe" or not (ROOT / entry["output"]).exists():
        return sea
    scale = entry.get("scale", 4)
    currents = tuple((Vector2(centre) * scale, direction, length * scale, width * scale, speed)
                     for centre, direction, length, width, speed in sea.currents)
    return replace(sea, chart_file=ROOT / entry["output"], currents=currents, name=f"{sea.name} (4x test)")


NARROW_SEAS, BALTIC, BISCAY, IBERIA, NORTH_SEA, IRELAND, GULF, WESTERN_MED = (
    traced(sea) for sea in (NARROW_SEAS, BALTIC, BISCAY, IBERIA, NORTH_SEA, IRELAND, GULF, WESTERN_MED))
SEAS = (RED_SEA, NARROW_SEAS, BALTIC, BISCAY, IBERIA, NORTH_SEA, IRELAND, GULF, WESTERN_MED)


def joined(sea):
    """The other seas of the same world whose charts touch or overlap this one's."""
    west, south, east, north = sea.bounds
    return [other for other in SEAS if other is not sea and sea.world and other.world == sea.world
            and other.bounds[0] <= east + 1e-6 and west <= other.bounds[2] + 1e-6
            and other.bounds[1] <= north + 1e-6 and south <= other.bounds[3] + 1e-6]


def neighbour(sea, lon, lat):
    """The other sea of the same world whose chart covers this point, if any."""
    if not sea.world:
        return None
    return next((other for other in SEAS if other is not sea and other.world == sea.world
                 and other.contains(lon, lat)), None)
