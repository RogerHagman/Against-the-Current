"""The seas you can set out on: each one's chart, ports, currents, traders and look.

A sea is plain data. Its ports are in data/ports.toml, and what their markets sell in data/goods.toml. Seas of one world (Europe) are windows on a single grid of tiles, 0.11 degrees of
longitude by 0.10 of latitude, so a ship that sails off one chart's edge comes out on the next: see
neighbour() and tools/europe.py. Ports list what they offer (their amenities: each is a tab in the port
screen and a building on the quay in the close view) and their landmarks (scenery only, such
as a minaret, a church spire or a harbour crane). Add a new amenity or landmark key here and
give it a painter in close.py; a key without one is still drawn, as a plain building with a sign.
"""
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
    for sea, ports in data.items():
        seas[sea] = tuple(
            PortInfo(port["name"], port["marker"], port["sailors"],
                     tuple(VESSELS[key] for key in port.get("shipwright", ())),
                     Town(port["town"]["radius"], colours(port["town"]["colours"], palettes),
                          port["town"].get("tower"), port["town"]["houses"]),
                     tuple(port.get("amenities", EVERYTHING)) + ("charthouse",) * port.get("chart_house", False), tuple(port.get("landmarks", ())),
                     tuple(port.get("label_offset", (0, 48))), port.get("look"), port.get("faith", "christian"),
                     port["nation"], port["population"])
            for port in ports)
    return seas


def colours(given, palettes):
    """A town's roof, wall and timber colours: a palette's name, or the three colours themselves."""
    return tuple(tuple(colour) for colour in (palettes[given] if isinstance(given, str) else given))


PORTS = read_ports()
NATION_OF = {port.name: port.nation for ports in PORTS.values() for port in ports}  # port names are unique


# ---------------------------------------------------------------- the Red Sea, c. 1300

RED_SEA = Sea(
    key="red_sea",
    name="The Red Sea",
    era="c. 1300 · the Karimi spice trade",
    blurb="Coral reefs, sewn ships and the pilgrim road. Start castaway off the Hijaz and trade pepper "
          "from Aden up to Quseir.",
    chart_file=ROOT / "map.txt",
    bounds=(31.998, 11.080, 46.013, 29.947),
    ports=PORTS["red_sea"],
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

SEAS = (RED_SEA, NARROW_SEAS, BALTIC, BISCAY, IBERIA)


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
