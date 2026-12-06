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

RULES = ECONOMY["wars"]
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
