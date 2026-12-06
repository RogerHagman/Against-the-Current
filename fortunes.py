"""Towns' fortunes: prosperity and its levels, people, and the disasters that strike poor towns hardest.

Every port in the world has a prosperity and a population on each voyage, reached or not. Prosperity
rises and falls with the voyages of the town's ships (sailing.PortTraffic.arrive, and your own trade
while your ship is registered there), and drifts slowly back toward the ordinary. Its level, named in
data/economy.toml under [towns], decides how fast the town's people grow or dwindle, whether its
special good comes to market on its own, and how likely plague, famine and fire are to strike.
The rules are under [towns] in data/economy.toml.
"""
from gamedata import ECONOMY
from seas import PORTS

TOWNS = ECONOMY["towns"]
LEVELS = tuple((name, share) for name, share in TOWNS["levels"])
LEVEL_NAMES = tuple(name for name, _ in LEVELS)
DISASTERS = tuple(TOWNS["disasters"])
PLACES = {port.name: port for ports in PORTS.values() for port in ports}


def level(port, prosperity):
    """A town's level: the name of the highest level its prosperity reaches."""
    share = prosperity / max(1, PLACES[port].sailors)
    return next(name for name, least in reversed(LEVELS) if share >= least)


def flourishing(port, prosperity):
    """Whether a town is prosperous enough to bring its special good to market on its own."""
    return LEVEL_NAMES.index(level(port, prosperity)) >= LEVEL_NAMES.index(TOWNS["special_at"])


def prosper(towns, port, points):
    """Move a town's prosperity by some points, within its bounds."""
    place = PLACES.get(port)
    if not points or place is None:
        return
    usual = place.sailors
    towns[port] = max(round(usual * TOWNS["least"]), min(round(usual * TOWNS["most"]), towns.get(port, usual) + points))


def voyage_made(towns, port, profit, lost=False):
    """A voyage's profit (or loss) for its home town. towns: the voyage, whose prosperity and ledgers it
    moves. The profit adds to the town's ledger, and each profit_per_point coins there, either way,
    is a point of prosperity, at most most_per_voyage at once. A lost cargo costs lost_cargo points
    besides."""
    ledger = towns.ledgers.get(port, 0.0) + profit
    points = max(-TOWNS["most_per_voyage"], min(TOWNS["most_per_voyage"], int(ledger / TOWNS["profit_per_point"])))
    towns.ledgers[port] = ledger - points * TOWNS["profit_per_point"]
    prosper(towns.prosperity, port, points - (TOWNS["lost_cargo"] if lost else 0))


def new_day(prosperity, population, day, random, raised=None):
    """A day in every town of the world: people grow or dwindle, prosperity settles toward the ordinary (raised
    by the industries you helped build there: raised, points by port), and disasters strike. Returns (port, news, dead, disaster) for each disaster, the last its [[towns.disasters]]
    table: what it does to the town's trades is the voyage's to apply (trades.py)."""
    struck = []
    for name, place in PLACES.items():
        prosperity.setdefault(name, place.sailors)
        population.setdefault(name, place.population)
        rank = level(name, prosperity[name])
        # Kept as a fraction, so a slow growth adds up; shown and taxed whole.
        population[name] = max(1.0, min(place.population * TOWNS["crowded"],
                                        population[name] * (1 + TOWNS["growth"][rank])))
        ordinary = place.sailors + (raised or {}).get(name, 0)
        if day % TOWNS["settle"] == 0 and prosperity[name] != ordinary:
            prosperity[name] += 1 if prosperity[name] < ordinary else -1
        for disaster in DISASTERS:
            if random.random() < disaster["chance"] * TOWNS["risk"][rank]:
                dead = round(population[name] * random.uniform(*disaster["people"]))
                population[name] = max(1.0, population[name] - dead)
                prosper(prosperity, name, -disaster["prosperity"])
                struck.append((name, disaster["news"].format(port=name, dead=f"{dead:,}"), dead, disaster))
                break
    return struck
