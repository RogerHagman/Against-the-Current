"""The weather: each sea's climate, spells of wind, gusts, what the wind asks of a ship's rig, and the sky and the air.

The numbers are data, in data/weather.toml, which explains them.
"""
from dataclasses import dataclass
from math import atan2, cos, degrees, exp, floor, pi, radians, sin, sqrt

from pygame import Vector2

from gamedata import load

WEATHER = load("weather")
SCALE = tuple((float(limit), name) for limit, name in WEATHER["scale"])
SPELLS = WEATHER["spells"]
SAIL = WEATHER["sail"]
WORN = WEATHER["worn"]
HARBOUR = WEATHER["harbour"]
GALE = SPELLS["gale"][0]  # from this strength the wind is a gale
STORM = SPELLS["storm"][0]  # and from this, a storm
STRONG = SPELLS["strongest"]  # the strongest ordinary wind
ZONES = WEATHER["zones"]


@dataclass(frozen=True)
class Climate:
    bearing: float  # compass bearing the prevailing wind blows from
    spread: float
    strength: float
    variability: float
    gusts: float
    gales: float
    storms: float
    temperature: float  # °C, the day through
    swing: float  # how much warmer the afternoon is than the small hours
    easterly: float = 0.0  # the chance a spell blows from the east instead (a hard northern winter)


CLIMATES = {key: Climate(float(sea["from"]), float(sea["spread"]), float(sea["strength"]), float(sea["variability"]),
                         float(sea["gusts"]), float(sea["gales"]), float(sea["storms"]), float(sea["temperature"]),
                         float(sea["swing"]))
            for key, sea in WEATHER["seas"].items()}


def climate_for(key, day, nao=0.0):
    """A sea's climate on a voyage's day, turned by the season and bent by the year's North Atlantic
    Oscillation index (almanac.py)."""
    import almanac  # almanac reads this module's WEATHER
    base = CLIMATES[key]
    felt = almanac.nao_felt(nao, day)
    bent = almanac.NAO["seas"].get(key, {})
    least = almanac.NAO["least"]
    share = lambda what: max(least, 1 + bent.get(what, 0.0) * felt)
    return Climate(base.bearing, base.spread,
                   base.strength * almanac.seasonal(key, day, "strength") * (1 + bent.get("strength", 0.0) * felt),
                   base.variability, base.gusts, base.gales * almanac.seasonal(key, day, "gales") * share("gales"),
                   base.storms * almanac.seasonal(key, day, "storms") * share("storms"),
                   base.temperature + almanac.seasonal(key, day, "warmth") + bent.get("warmth", 0.0) * felt,
                   base.swing, max(0.0, -felt) * bent.get("easterly", 0.0))


SKY = WEATHER["sky"]
WARMTH = WEATHER["warmth"]


def ramp(low, high, value):
    """0 below low, 1 above high, easing between."""
    if value <= low:
        return 0.0
    if value >= high:
        return 1.0
    share = (value - low) / (high - low)
    return share * share * (3 - 2 * share)


@dataclass(frozen=True)
class Sky:
    name: str  # "Fair", "Squalls of rain"
    icon: str  # its icon in ui.ICON_ROWS
    rain: float  # 0 dry to 1 a downpour
    gloom: float  # how far the light is darkened, 0 to SKY["gloom"]
    dust: bool = False  # a warm sea's gale blows dust, not rain
    snow: bool = False  # freezing air: what falls is snow
    lightning: bool = False
    fog: float = 0.0  # how thick the fog lies, 0 clear to 1 (waters.fog_at)


def sky(strength, warm, hour, freezing=False):
    """The sky over a sea, warm or not, in a wind of this strength at this hour of the day. Its rain follows
    the same rule as the rain the ship's audio plays: squalls in a cold sea's gale, a downpour in any storm.
    In freezing air it falls as snow, and an overcast sky lets fall a light snow too."""
    night = hour >= SKY["night"][0] or hour < SKY["night"][1]
    if freezing and not warm:
        return snowy(strength, night)
    downpour = ramp(STORM - 0.25, STORM, strength)
    squalls = 0.0 if warm else ramp(GALE - 0.2, GALE, strength) * (1 - downpour)
    gale = ramp(GALE - 0.2, GALE, strength)
    gloom = SKY["gloom"] * max(downpour, gale * 0.5)
    if strength >= STORM - 0.25:
        return Sky("Storm", "storm", downpour, gloom, lightning=True)
    if strength >= GALE - 0.2:
        if warm:
            return Sky("Blowing dust", "haze", 0.0, gloom, dust=True)
        return Sky("Squalls of rain", "rain", squalls, gloom)
    if strength >= SKY["overcast"]:
        return Sky("Overcast", "cloud", 0.0, 0.0)
    if strength >= SKY["cloudy"]:
        return Sky("Fair, some cloud", "moon_cloud" if night else "sun_cloud", 0.0, 0.0)
    return Sky("Clear" if night else "Fair", "moon" if night else "sun", 0.0, 0.0)


def snowy(strength, night):
    """The sky in freezing air: a blizzard in a storm, snow squalls in a gale, light snow under an overcast."""
    downpour = ramp(STORM - 0.25, STORM, strength)
    gale = ramp(GALE - 0.2, GALE, strength)
    gloom = SKY["gloom"] * max(downpour, gale * 0.5)
    if strength >= STORM - 0.25:
        return Sky("Blizzard", "snow", max(0.6, downpour), gloom, snow=True)
    if strength >= GALE - 0.2:
        return Sky("Snow squalls", "snow", max(0.4, gale * (1 - downpour)), gloom, snow=True)
    if strength >= SKY["overcast"]:
        return Sky("Light snow", "snow", SKY["light_snow"], 0.0, snow=True)
    if strength >= SKY["cloudy"]:
        return Sky("Fair, some cloud", "moon_cloud" if night else "sun_cloud", 0.0, 0.0)
    return Sky("Clear" if night else "Fair", "moon" if night else "sun", 0.0, 0.0)


def air(climate, hour, strength, rain=0.0):
    """The air in °C: the sea's warmth, warmest in the afternoon and coolest in the small hours, cooled by a
    strong wind and by rain."""
    daily = cos((hour - SKY["warmest"]) / 24 * 2 * pi) * climate.swing / 2
    chill = SKY["wind_chill"] * max(0.0, strength - 1.0) + SKY["rain_chill"] * rain
    return climate.temperature + daily - chill


def temperature(climate, hour, strength, rain=0.0):
    """The air in whole °C, as the title bar shows it."""
    return round(air(climate, hour, strength, rain))


def exposure(celsius):
    """How far the air lies beyond the comfortable range: (degrees of heat, degrees of cold), one of them 0."""
    low, high = WARMTH["comfortable"]
    return max(0.0, celsius - high), max(0.0, low - celsius)


def severity(degrees):
    """How hard the air bites at so many degrees past the comfortable range: worse with each degree than the
    last, so the far ends are far worse than the near ones."""
    return degrees * (1 + degrees / WARMTH["bite"])


CARDINALS = ("E", "SE", "S", "SW", "W", "NW", "N", "NE")


def compass(vector):
    """The point of the compass a chart vector points to (the chart is north-up, y down)."""
    return CARDINALS[round(degrees(atan2(vector.y, vector.x)) / 45) % len(CARDINALS)]


def name_for(strength):
    return next(name for limit, name in SCALE if strength < limit)


def blowing_from(bearing, strength):
    """The wind vector, pointing the way it blows, for a wind from this compass bearing.
    The chart is north-up with y down, so bearing b blows toward game angle b + 90."""
    return Vector2(1, 0).rotate(bearing + 90) * strength


def new_spell(random, climate):
    """The wind a new spell brings, and how many hours it holds."""
    roll = random.random()
    if roll < climate.storms:
        strength, hours = random.uniform(*SPELLS["storm"]), random.uniform(*SPELLS["storm_hours"])
    elif roll < climate.storms + climate.gales:
        strength, hours = random.uniform(*SPELLS["gale"]), random.uniform(*SPELLS["gale_hours"])
    else:
        strength = climate.strength * exp(random.gauss(0, climate.variability))
        strength = min(STRONG, max(SPELLS["lightest"], strength))
        hours = random.uniform(*SPELLS["hours"])
    off = random.gauss(0, 1)
    bearing = climate.bearing + off * climate.spread
    # In a hard northern winter some spells blow from the east, off the blocking high. The choice is read from
    # the roll already made (its far digits), so a winter's weather draws no more chances than any other's.
    if climate.easterly and (roll * 1000) % 1 < climate.easterly:
        bearing = SPELLS["easterly"] + off * SPELLS["easterly_spread"]
    return blowing_from(bearing, strength), hours


def ease(wind, goal, hours):
    """The wind after veering or backing and freshening or easing toward the spell's for some hours."""
    share = 1 - (1 - SPELLS["ease"]) ** hours
    strength = wind.length() + (goal.length() - wind.length()) * share
    if not wind.length_squared():
        return goal.normalize() * strength if goal.length_squared() else Vector2()
    if not goal.length_squared():
        return wind.normalize() * strength
    turn = wind.angle_to(goal)
    turn = (turn + 180) % 360 - 180
    step = max(-SPELLS["turn"] * hours, min(SPELLS["turn"] * hours, turn * share))
    return wind.normalize().rotate(step) * strength


def gust(random, gust, climate, hours):
    """The gust, a share of the wind's strength, wandering round nothing (an Ornstein-Uhlenbeck walk)."""
    pace = SPELLS["gust_hours"]
    decay = exp(-hours / pace)
    return gust * decay + random.gauss(0, climate.gusts * sqrt(1 - decay * decay))


def heel(point):
    """How hard the wind heels her on this point of sail: 1 abeam, 0.5 running."""
    return 0.5 + 0.5 * sin(radians(min(180.0, point)))


def press(wind, carries, spread, point, drawing, handling):
    """How hard the wind leans on her rig, against what she can carry (see data/weather.toml)."""
    if not carries or not spread:
        return 0.0
    luff = 0.3 + 0.7 * min(1.0, drawing / 0.2)
    return (wind / carries) ** 2 * spread * heel(point) * luff / max(0.05, handling)


def overpressed_drive(pressure):
    """Share of her drive an overpressed ship keeps."""
    return 1.0 if pressure <= 1 else pressure ** -SAIL["overpressed_drive"]


def windage(wind, spread):
    """The wind's bodily shove on hull and rigging, per unit of wind vector."""
    share = SAIL["windage_bare"] + (1 - SAIL["windage_bare"]) * spread
    beyond = max(0.0, wind - STRONG)
    return SAIL["windage"] * share * (1 + SAIL["storm_windage"] * beyond)


def keel_grip(wind, grip):
    """How hard her keel holds against leeway: storm seas knock her off it."""
    return grip / (1 + SAIL["storm_leeway"] * max(0.0, wind - STRONG))


def windward(point, drawing):
    """How hard working to windward is, from 0 off the wind to 1 hard on it (only while her sails draw)."""
    if drawing <= 0:
        return 0.0
    return max(0.0, min(1.0, (point - SAIL["windward_from"]) / 20))


def strength_band(strength):
    """Which of the bands the log speaks of the wind is in: 0 easy, 1 fresh, 2 strong, 3 gale, 4 storm."""
    return sum(strength >= limit for limit in BANDS)


# Where the log's bands begin: past a moderate breeze, past a fresh one, a gale, a storm.
BANDS = (dict((name, limit) for limit, name in SCALE)["Moderate breeze"],
         dict((name, limit) for limit, name in SCALE)["Fresh breeze"], GALE, STORM)


# --- zones: the wind of each part of the sea (data/weather.toml [zones])
@dataclass
class Zone:
    """One zone's weather: its spell's wind, the wind easing toward it, the hours the spell holds, and the
    next spell once it is settled."""
    goal: Vector2
    mean: Vector2
    time: float
    next: tuple | None = None

    def saved(self):
        return [self.goal.x, self.goal.y, self.mean.x, self.mean.y, self.time,
                None if self.next is None else [self.next[0].x, self.next[0].y, self.next[1]]]

    @staticmethod
    def restored(data):
        after = data[5]
        return Zone(Vector2(data[0], data[1]), Vector2(data[2], data[3]), data[4],
                    None if after is None else (Vector2(after[0], after[1]), after[2]))


def zone_of(lon, lat):
    """The zone a point lies in, as (column, row) of the world's grid of zones."""
    return floor(lon / ZONES["lon"]), floor(lat / ZONES["lat"])


def zone_centre(key):
    """A zone's centre, in degrees of longitude and latitude."""
    return (key[0] + 0.5) * ZONES["lon"], (key[1] + 0.5) * ZONES["lat"]


def corners(lon, lat):
    """The four zones whose centres surround a point, each with its share of the point's wind."""
    x, y = lon / ZONES["lon"] - 0.5, lat / ZONES["lat"] - 0.5
    column, row = floor(x), floor(y)
    across, up = x - column, y - row
    return [((column, row), (1 - across) * (1 - up)), ((column + 1, row), across * (1 - up)),
            ((column, row + 1), (1 - across) * up), ((column + 1, row + 1), across * up)]


def blend(winds):
    """The wind where zones meet, from (wind, share) pairs: their directions averaged by share, at the
    shares' average strength, so two zones meeting don't cancel to a calm."""
    direction = sum((wind * share for wind, share in winds), Vector2())
    strength = sum(wind.length() * share for wind, share in winds)
    if not direction.length_squared():
        direction = max(winds, key=lambda pair: pair[1])[0]
    return direction.normalize() * strength if direction.length_squared() else Vector2()


def cohere(wind, near):
    """A new spell's wind, leaning toward its neighbours' winds as they blow now."""
    if not near:
        return wind
    around = sum(near, Vector2()) / len(near)
    return wind * (1 - ZONES["cohesion"]) + around * ZONES["cohesion"]


def neighbours(key, reach=1):
    column, row = key
    return [(column + dx, row + dy) for dx in range(-reach, reach + 1) for dy in range(-reach, reach + 1)
            if dx or dy]
