"""Wars and crises: what befalls the realms besides their budgets.

Rival realms (data/economy.toml, [wars] rivals) go to war now and then, and any realm may meet a crisis: a
failed harvest, a disputed succession, a revolt of its lords. Both are kept on the voyage: its wars as
[realm, realm, days left], its crises as {realm: [crisis index, days left]}.

While a war or crisis lasts, the realm's customs carry a levy on top of what its treasury sets, a war costs it
part of its upkeep again every day, and its ports' trades rest higher or lower than in peace (trades.py). At
the outbreak they jump. A ship flying an enemy's flag may not trade in the realm's markets or take its jobs.
The rules are under [wars] in data/economy.toml.
"""
from gamedata import ECONOMY
from seas import NATION_OF, PORTS

RULES = ECONOMY["wars"]
GARRISONS = ECONOMY["garrisons"]
PLACES = {port.name: port for ports in PORTS.values() for port in ports}
RIVALS = tuple(tuple(pair) for pair in RULES["rivals"])
CRISES = tuple(RULES["crises"])


def at_war(wars, a, b):
    """Whether two realms are at war."""
    return any({a, b} == {x, y} for x, y, _ in wars)


def enemies(wars, key):
    """The realms a realm is at war with."""
    return [y if x == key else x for x, y, _ in wars if key in (x, y)]


def levy(wars, crises, key):
    """What a realm adds to its customs while it is at war or in a crisis."""
    rate = RULES["levy"] if enemies(wars, key) else 0.0
    if key in crises:
        rate += CRISES[crises[key][0]]["levy"]
    return rate


def cost(wars, key):
    """What its wars cost a realm a day, as a share of its upkeep."""
    return RULES["cost"] * len(enemies(wars, key))


def lift(wars, crises, key):
    """How much higher (or lower) each trade rests in a realm's ports while its wars and crisis last."""
    lifted = {}
    for _ in enemies(wars, key):
        for trade, change in RULES["rest"].items():
            lifted[trade] = lifted.get(trade, 0.0) + change
    if key in crises:
        for trade, change in CRISES[crises[key][0]]["rest"].items():
            lifted[trade] = lifted.get(trade, 0.0) + change
    return lifted


def crisis_words(crises, key):
    """What the realm's crisis is, or ''."""
    return CRISES[crises[key][0]]["what"] if key in crises else ""


def new_day(wars, crises, random, realms):
    """A day of the realms' fortunes: wars and crises run down and end, and new ones break out. realms: every
    realm that has a crown. Returns what happened, as (kind, realms, crisis index or None) with kind "war",
    "peace", "crisis" or "over"; the wars and crises are changed in place."""
    events = []
    for war in list(wars):
        war[2] -= 1
        if war[2] <= 0:
            wars.remove(war)
            events.append(("peace", (war[0], war[1]), None))
    for key in list(crises):
        crises[key][1] -= 1
        if crises[key][1] <= 0:
            index = crises.pop(key)[0]
            events.append(("over", (key,), index))
    low, high = RULES["days"]
    for a, b in RIVALS:
        if a in realms and b in realms and not at_war(wars, a, b) and random.random() < RULES["chance"]:
            wars.append([a, b, random.randint(low, high)])
            events.append(("war", (a, b), None))
    for key in realms:
        if key not in crises and random.random() < RULES["crisis_chance"]:
            index = random.randrange(len(CRISES))
            low, high = CRISES[index]["days"]
            crises[key] = [index, random.randint(low, high)]
            events.append(("crisis", (key,), index))
    return events


def outbreak(kind, index=None):
    """How the trades jump at a war's outbreak or a crisis's start: {trade: change}."""
    return dict(RULES["trades"]) if kind == "war" else dict(CRISES[index]["trades"])


def outlay(index, random):
    """A crisis's one-off cost, in days of the realm's upkeep."""
    low, high = CRISES[index]["outlay"]
    return random.uniform(low, high)


# --- garrisons and power ([garrisons] in data/economy.toml)
# Every port's garrison is kept on the voyage as {port: men}. A realm's power is a point for every hundred of its
# soldiers (warships will add to it later).

def usual_garrison(port):
    """A port's garrison in ordinary times: by its people, and how martial its realm is."""
    place = PLACES[port]
    martial = GARRISONS["martial"].get(NATION_OF.get(port), 1.0)
    return max(GARRISONS["least"], round(place.population * GARRISONS["share"] * martial))


def garrisons():
    """Every port's garrison as it stands in ordinary times."""
    return {port: usual_garrison(port) for port in PLACES if NATION_OF.get(port)}


def soldiers(garrisoned, key):
    """The men of all a realm's garrisons."""
    return sum(men for port, men in garrisoned.items() if NATION_OF.get(port) == key)


def power(garrisoned, key):
    """A realm's power, in points: for now its soldiers, a point for every `per_point` of them. Its warships
    will add to it in a later version."""
    return soldiers(garrisoned, key) / GARRISONS["per_point"]


def wanted(wars, crises, key, short, port):
    """What a realm wants of a port's garrison today: more at war, fewer when its coin or its lords fail it."""
    want = usual_garrison(port)
    if enemies(wars, key):
        want *= GARRISONS["war"]
    if short:
        want *= GARRISONS["short"]
    if key in crises:
        want *= GARRISONS["revolt"]
    return want


def muster(garrisoned, wars, crises, short):
    """A dawn of the garrisons: each moves toward what its realm wants of it, and at war it loses men, fewer
    the stronger its realm stands against its enemies. short: the realms short of coin. Changed in place."""
    strength = {key: soldiers(garrisoned, key) for key in {NATION_OF[port] for port in garrisoned}}
    for port, men in garrisoned.items():
        key = NATION_OF[port]
        want = wanted(wars, crises, key, key in short, port)
        men += (want - men) * GARRISONS["pace"]
        for foe in enemies(wars, key):
            odds = min(GARRISONS["most_attrition"], strength.get(foe, 0) / max(1, strength.get(key, 0)))
            men -= men * GARRISONS["attrition"] * odds
        garrisoned[port] = max(1, round(men))


def terms(garrisoned, a, b):
    """At peace, who prevailed: (stronger, weaker) by their power, the first named when they're even."""
    return (a, b) if power(garrisoned, a) >= power(garrisoned, b) else (b, a)
