"""Saving and resuming a voyage.

One voyage is kept at a time, as a JSON file in the player's own data folder (see folder() below; the
AGAINST_THE_CURRENT_SAVES environment variable points it elsewhere). The game saves it when you dock, when
you press F5, and when you quit; F9 or Continue in the opening menu takes it up again. The save before
the last is kept beside it, in case the last one is somehow spoiled. Setting out on a new voyage never
writes over the saved one: it is set aside first, into the Earlier voyages folder. On the 4x test, the load panel can
resume an earlier voyage while keeping the archived copy.

Safeguards, so a player never loses a voyage to a bug, a stray tool or an update:
- Every save first copies the file it replaces into the Backups folder, stamped with the time. The newest
  BACKUPS_RECENT are kept, then one a day for BACKUPS_DAILY days (prune_backups).
- Each voyage carries an id. The autosave never replaces another voyage's save: if the file holds a
  different voyage (or, for saves from before ids, one further along), it is set aside into Earlier
  voyages first, whatever code path asked to save.
- Taking up a save written by another version of the game keeps a copy named "before <version>" in
  Backups, so an update that changes a save's layout can always be undone.
- The new file is flushed to disk before it is swapped in.

What is saved is the voyage itself (sailing.Voyage: the ship, crew, hold, books, weather, and every port's
market, inn and prosperity), the merchant traffic of every sea the voyage has reached (where each ship is
bound, with what, and how her venture stands), and the ship's log. Charts, art and the close view are
rebuilt from the game's own files, so a save is small and stays good when the art changes.

Each Voyage field has a codec below; tests/test_save.py fails when a field is added without one, so a
new piece of the game is never quietly left out of the save. FORMAT goes up when a save's layout
changes in a way older games can't read; loading a newer format than this game knows is refused with a
notice rather than misread.
"""
import json
import os
import re
import shutil
import sys
import uuid
from collections import deque
from dataclasses import fields
from datetime import datetime
from pathlib import Path
from random import Random

from pygame import Vector2

import contracts
import fortunes
import trades
import wars
import weather
from __version__ import __version__
from bank import Account, Venture
from market import PRODUCTS, Hold, Listing, base_price, new_markets, rarity
from nations import NATIONS, Crown
import officers
from sailing import HOURS_PER_DAY, PortTraffic, Voyage, chart_for
from seas import SEAS
from vessels import VESSELS

FORMAT = 2  # 2: places on the charts are kept in degrees of longitude and latitude, not tiles
FILE_NAME = "voyage.json"  # the autosave: written on docking, on quitting, and where F9 goes back to
SLOTS = 5  # numbered saves the player writes and names (slot 1..SLOTS), beside the autosave
PREVIOUS = "voyage.previous.json"
EARLIER = "Earlier voyages"  # where a voyage is set aside when a new one begins
BACKUPS = "Backups"  # a stamped copy of every save file before it is written over
BACKUPS_RECENT = 12  # the newest copies of each save file kept whole
BACKUPS_DAILY = 30  # and after those, one copy a day for this many days
STAMP = "%Y-%m-%d %H.%M.%S"

PRODUCT = {product.key: product for product in PRODUCTS}
SEA = {sea.key: sea for sea in SEAS}


class SaveError(Exception):
    """A save that can't be read: missing, spoiled, or from a newer game."""


def folder():
    """Where saves live: the platform's place for an application's own data."""
    if os.environ.get("AGAINST_THE_CURRENT_SAVES"):
        return Path(os.environ["AGAINST_THE_CURRENT_SAVES"])
    if sys.platform == "win32":
        base = Path(os.environ.get("APPDATA") or Path.home() / "AppData" / "Roaming")
    elif sys.platform == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / "Against the Current"


def path():
    return folder() / FILE_NAME


def slot_path(number):
    """Where a numbered save lives; 0 is the autosave."""
    return path() if number == 0 else folder() / f"slot {number}.json"


def default_name(state):
    """A slot's name until the player renames it: "Cog off Jeddah, 14 Apr"."""
    import almanac
    ship = "Raft" if not state.vessel.sails else state.vessel.name
    if state.docked:
        where = f"at {state.docked.name}"
    else:
        near = min(state.chart.ports, key=lambda port: state.position.distance_to(Vector2(port.x, port.y)),
                   default=None)
        where = f"off {near.name}" if near else f"in {state.sea.called}"
    return f"{ship} {where}, {almanac.date(int(state.hours // HOURS_PER_DAY), short=True)}"


def slots():
    """Every save there is room for, autosave first: (number, path, name, summary, saved) with None for an
    empty slot's name, summary and time."""
    listed = []
    for number in range(SLOTS + 1):
        where = slot_path(number)
        name = summary = saved = None
        try:
            data = read(where)
        except SaveError:
            data = None
        if isinstance(data, dict):
            name = data.get("name") or ("Autosave" if number == 0 else f"Slot {number}")
            summary = data.get("summary") if data.get("format", 0) <= FORMAT else "From a newer game"
            saved = data.get("saved")
        listed.append((number, where, name, summary, saved))
    return listed


def rename(where, name):
    """Give a save a name of the player's own, leaving the voyage in it untouched."""
    data = read(where)
    if not isinstance(data, dict) or "voyage" not in data:
        raise SaveError("The save is not a voyage.")
    data["name"] = name.strip()[:40] or None
    target = Path(where)
    temporary = target.with_suffix(".tmp")
    temporary.write_text(json.dumps(data, separators=(",", ":")), encoding="utf-8")
    os.replace(temporary, target)


# ---------------------------------------------------------------- small codecs

def vector(value):
    return [value.x, value.y]


def to_vector(value):
    return Vector2(value)


def place(value, sea):
    """A point on a sea's chart as [longitude, latitude, x, y, columns, rows]: the place in degrees, which
    holds whatever the chart's grid, and the exact tiles on the grid it was saved on, so a voyage resumed on
    the same grid goes on to the last bit as it would have."""
    size = chart_for(sea).size
    lon, lat = sea.lonlat(value, size)
    return [lon, lat, value[0], value[1], size[0], size[1]]


def to_place(value, sea):
    """A saved place back to tiles on the sea's chart as it is drawn now."""
    size = chart_for(sea).size
    if len(value) == 6 and tuple(value[4:]) == tuple(size):
        return [value[2], value[3]]
    return list(sea.tile(value[0], value[1], size))


def in_degrees(data, sea, write):
    """The voyage's places (where she is, her course and route, the wrecks of rescue jobs) turned by write:
    place to save them in degrees, to_place to read them back as tiles."""
    data = dict(data)
    for name in ("position", "course"):
        if data.get(name) is not None:
            data[name] = write(data[name], sea)
    data["route"] = [write(mark, sea) for mark in data.get("route", [])]
    jobs = []
    for job in data.get("jobs", []):
        job = dict(job)
        if job.get("spot") is not None and job.get("sea") in SEA:
            job["spot"] = write(job["spot"], SEA[job["sea"]])
        jobs.append(job)
    data["jobs"] = jobs
    return data


def port_ref(port, sea):
    return None if port is None else [sea.key, port.name]


def find_port(ref):
    """A port from its [sea key, name], on that sea's chart."""
    if ref is None:
        return None
    sea_key, name = ref
    chart = chart_for(SEA[sea_key])
    for port in chart.ports:
        if port.name == name:
            return port
    raise SaveError(f"The save names a port, {name}, that {SEA[sea_key].name} no longer has.")


def by_product(values, convert=lambda value: value):
    return {product.key: convert(value) for product, value in values.items()}


def to_products(values, convert=lambda value: value):
    return {PRODUCT[key]: convert(value) for key, value in values.items() if key in PRODUCT}


def listing(value):
    return {"stock": value.stock, "demand": value.demand, "usual": value.usual, "worth": value.worth,
            "level": value.level}


def listings(markets):
    return {port: by_product(goods, listing) for port, goods in markets.items()}


def terms_read(listed):
    """Read a port's listings back. A good's base price and rarity in a port are data, not state: they are
    worked out afresh, so a save follows goods.toml when it changes."""
    def read(markets):
        return {port: {PRODUCT[key]: Listing(**value, base=base_price(PRODUCT[key], port),
                                             rarity=rarity(PRODUCT[key], port, listed))
                       for key, value in goods.items() if key in PRODUCT}
                for port, goods in markets.items()}
    return read


def random_state(random):
    version, state, gauss = random.getstate()
    return [version, list(state), gauss]


def to_random(value):
    random = Random()
    version, state, gauss = value
    random.setstate((version, tuple(state), gauss))
    return random


def hold(value):
    return {"coins": value.coins, "supplies": by_product(value.supplies), "wares": by_product(value.wares),
            "cargo_limit": value.cargo_limit, "supply_limit": value.supply_limit, "paid": by_product(value.paid)}


def to_hold(value):
    restored = Hold()  # anything a newer hold has that this save lacks keeps its starting value
    restored.coins, restored.cargo_limit, restored.supply_limit = (value["coins"], value["cargo_limit"],
                                                                   value["supply_limit"])
    restored.supplies.update(to_products(value["supplies"]))
    restored.wares.update(to_products(value["wares"]))
    restored.paid.update(to_products(value["paid"]))
    return restored


def account(value):
    return {"deposit": value.deposit, "debt": value.debt, "shares": dict(value.shares)}


def to_account(value):
    return Account(value["deposit"], value["debt"], dict(value["shares"]))


def same(value):
    return value


def crowns(value):
    return {key: [crown.rate, crown.treasury, crown.burden, crown.history, crown.news, crown.days,
                  crown.loan, crown.deposit, crown.rate_days]
            for key, crown in value.items()}


def to_crowns(value):
    crowns = {key: Crown(*state) for key, state in value.items() if key in NATIONS}
    for key, crown in crowns.items():
        if not crown.loan:  # a save from before the nations set their rates: their usual ones
            crown.loan, crown.deposit = NATIONS[key].loan_rate, NATIONS[key].deposit_rate
    return crowns


# Each Voyage field: how to write it, and how to read it back. chart, visited and docked need the sea and
# are handled in voyage() and to_voyage(); ventures are the traffic's own, rejoined after loading.
CODECS = {
    "random": (random_state, to_random),
    "position": (vector, to_vector),
    "velocity": (vector, to_vector),
    "wind": (vector, to_vector),
    "wind_goal": (vector, to_vector),
    "wind_next": (lambda spell: [*vector(spell[0]), spell[1]] if spell else None,
                  lambda data: (to_vector(data[:2]), data[2])),
    "wind_mean": (vector, to_vector),
    "wind_own": (lambda wind: vector(wind) if wind is not None else None,
                 lambda data: to_vector(data) if data is not None else None),
    "wind_zone": (lambda key: list(key) if key is not None else None,
                  lambda data: tuple(data) if data is not None else None),
    "zones": (lambda zones: {f"{key[0]},{key[1]}": zone.saved() for key, zone in zones.items()},
              lambda data: {tuple(int(part) for part in key.split(",")): weather.Zone.restored(zone)
                            for key, zone in data.items()}),
    "nao": (lambda years: {str(year): index for year, index in years.items()},
            lambda data: {int(year): index for year, index in data.items()}),
    "atlantic": (lambda chance: random_state(chance) if chance is not None else None,
                 lambda data: to_random(data) if data is not None else None),
    "skies": (lambda skies: random_state(skies) if skies is not None else None,
              lambda data: to_random(data) if data is not None else None),
    "course": (lambda mark: vector(mark) if mark is not None else None, to_vector),
    "route": (lambda marks: [vector(mark) for mark in marks], lambda marks: [to_vector(mark) for mark in marks]),
    "hold": (hold, to_hold),
    "markets": (listings, terms_read(True)),
    "rare": (listings, terms_read(False)),
    "supply_time": (by_product, to_products),
    "vessel": (lambda vessel: vessel.key, lambda key: VESSELS[key]),
    "account": (account, to_account),
    "opened": (sorted, set),
    "crowns": (crowns, to_crowns),
    "inns": (dict, dict), "sold": (dict, dict), "prosperity": (dict, dict),
    "population": (dict, dict), "ledgers": (dict, dict),
    "captain": (lambda person: person.saved(), officers.Person.restored),
    "officers": (lambda aboard: [person.saved() for person in aboard], lambda saved: [
        officers.Person.restored(entry) if isinstance(entry, dict) else officers.standard(entry)
        for entry in saved if isinstance(entry, dict) or entry in officers.JOBS]),
    "engaged": (list, list),
    "worth_days": (lambda days: [list(entry) for entry in days], lambda days: [tuple(entry) for entry in days]),
    "ledger_marks": (lambda marks: [dict(entry) for entry in marks], lambda marks: [dict(entry) for entry in marks]),
    "news": (lambda news: [list(entry) for entry in news], lambda news: [tuple(entry) for entry in news]),
    "quay": (list, list), "post": (list, list),
    "letters": (lambda letters: [list(entry) for entry in letters], lambda letters: [tuple(entry) for entry in letters]),
    "unheard": (lambda unheard: [list(entry) for entry in unheard], lambda unheard: [tuple(entry) for entry in unheard]),
    "hailed": (dict, dict),
    "jobs": (lambda jobs: [job.saved() for job in jobs], lambda saved: [contracts.Job.restored(entry) for entry in saved]),
    "jobs_taken": (list, list), "names": (dict, dict), "tales": (list, list),
    "tale_told": (lambda told: list(told) if told else None, lambda saved: tuple(saved) if saved else None),
    "wars": (lambda value: [list(war) for war in value], lambda value: [list(war) for war in value]),
    "crises": (lambda value: {key: list(crisis) for key, crisis in value.items()},
               lambda value: {key: list(crisis) for key, crisis in value.items() if key in NATIONS}),
    "projects": (lambda value: {port: [list(entry) for entry in entries] for port, entries in value.items()},
                 lambda value: {port: [list(entry) for entry in entries] for port, entries in value.items()}),
    "garrisons": (dict, lambda value: {port: int(men) for port, men in value.items() if port in wars.PLACES}),
    "job_record": (lambda record: {realm: list(tally) for realm, tally in record.items()},
                   lambda record: {realm: list(tally) for realm, tally in record.items()}),
    "stored": (lambda value: {port: dict(kept) for port, kept in value.items()},
               lambda value: {port: dict(kept) for port, kept in value.items()}),
    "stored_paid": (lambda value: {port: dict(kept) for port, kept in value.items()},
                    lambda value: {port: dict(kept) for port, kept in value.items()}),
    "rent": (dict, dict),
    "charted": (sorted, set), "heard": (sorted, set),
    "signs": (lambda value: {name: list(place) for name, place in value.items()},
              lambda value: {name: list(place) for name, place in value.items()}),
    "bindings": (dict, dict), "bought_bindings": (sorted, set),
    "stores": (dict, dict), "store_time": (dict, dict), "rations": (dict, dict), "tots": (dict, dict),
    "trades": (lambda value: {port: dict(levels) for port, levels in value.items()},
               lambda value: {port: dict(levels) for port, levels in value.items()}),
    **{name: (same, same) for name in (
        "heading", "wind_time", "gust", "steady", "strain", "dismasted", "press_warned", "anchored", "hull",
        "health", "fatigue", "worn", "oars_spent", "lumber", "cannonballs", "notice", "speed", "collision_cooldown", "begun", "water_read_time", "bowline_time", "beating", "beat_tacked",
        "tack_to", "tack_crisp", "tack_time", "hands_time", "mending", "mend_left", "mend_hours", "mend_from",
        "skill_recovery", "hours", "bound_for", "crew", "sail", "spread", "flag", "home", "report", "last_market", "awning",
        "recruit_seed", "foretold", "morale", "short_hours", "short_day", "owed", "pay", "book", "rutter", "meteorologist", "studied", "port_hours", "sleeping", "aground", "afloat")},
}
SPECIAL = {"rowing", "chart", "visited", "docked", "ventures",
           "_notice", "said", "jobs_done", "seadog", "race", "race_harm", "sea_harm", "sea_warned"}  # the notice is saved by its property's name; what was said waits for the log,
# and the jobs just done for their card


def voyage(state):
    data = {name: write(getattr(state, name)) for name, (write, _) in CODECS.items()}
    data = in_degrees(data, state.sea, place)
    data["places"] = "degrees"
    data["sea"] = state.sea.key
    data["day"] = state.day
    data["docked"] = port_ref(state.docked, state.sea)
    data["visited"] = sorted([port_ref(port, sea) for port, sea in visited_ports(state)])
    return data


def visited_ports(state):
    """Each visited port with its sea: the one that lists a port of that name (no two seas share one)."""
    for port in state.visited:
        sea = next((sea for sea in SEAS if port.name in sea.port_names.values()), None)
        if sea is not None:
            yield port, sea


def to_voyage(data):
    chart = chart_for(SEA[data["sea"]])
    if data.get("places") == "degrees":  # older saves kept places in tiles
        data = in_degrees(data, chart.sea, to_place)
    restored = Voyage(chart, random=to_random(data["random"]))
    for name, (_, read) in CODECS.items():
        if name in data and data[name] is not None:
            setattr(restored, name, read(data[name]))
    # Earlier carracks saved the smaller hold limits alongside their cargo.
    if restored.vessel.key == "carrack":
        restored.hold.cargo_limit = max(restored.hold.cargo_limit, restored.vessel.cargo)
        restored.hold.supply_limit = max(restored.hold.supply_limit, restored.vessel.stores)
    # A save from before the nations, or from before a nation was added: every realm has its crown.
    for key, nation in NATIONS.items():
        restored.crowns.setdefault(key, Crown.of(nation))
    if restored.flag not in NATIONS:
        restored.flag = None
    # A save from before the trades: every port's trades start ordinary.
    for name in fortunes.PLACES:
        for trade in trades.TRADES:
            restored.trades.setdefault(name, trades.fresh())
            restored.trades[name].setdefault(trade, 1.0)
    # A save from before the officers had names: each became an officer of his job at its usual level, and
    # your merchant skill in the trades became your skill in trade.
    restored.officers = restored.officers[:restored.vessel.officers]
    if "captain" not in data and data.get("skills"):
        restored.captain.set_level("trade", max(data["skills"].values()))
    # A save from before a good was added to a port's market (goods.toml): it comes to that market fresh, in the
    # market's own order, beside the listings the save kept.
    for port, fresh in new_markets(restored.sea).items():
        kept = restored.markets.setdefault(port, {})
        for product, listing in fresh.items():
            kept.setdefault(product, listing)
    restored.sync_hold()  # the freight aboard and the bales promised follow from the jobs in hand
    restored.wars = [war for war in restored.wars if war[0] in NATIONS and war[1] in NATIONS]
    restored.set_levies()  # the crowns' levies follow from their wars and crises
    for port, men in wars.garrisons().items():  # a save from before the garrisons: they stand ordinary
        restored.garrisons.setdefault(port, men)
    restored.day = data.get("day", int(restored.hours // HOURS_PER_DAY))
    restored.docked = find_port(data["docked"])
    restored.visited = {find_port(ref) for ref in data["visited"]}
    if "charted" not in data:  # a save from before the port fog (Roger): nothing you knew of goes dark
        restored.charted = ({name for name, listings in restored.markets.items() if listings}
                          | {port.name for port in restored.visited if port is not None}
                          | {port.name for port in restored.sea.ports})
    return restored


# ---------------------------------------------------------------- the merchant traffic

def traffic(state, sea):
    return {"places": "degrees", "random": random_state(state.random), "ships": [{
        "name": ship.name, "port": ship.port.name, "wait": ship.wait, "position": place(ship.position, sea),
        "heading": ship.heading, "destination": ship.destination.name if ship.destination else None,
        "waypoints": [place(point, sea) for point in ship.waypoints],
        "cargo": [ship.cargo[0].key, ship.cargo[1], ship.cargo[2]] if ship.cargo else None,
        "venture": {"shares": ship.venture.shares, "value": ship.venture.value, "last": ship.venture.last},
    } for ship in state.ships]}


def to_traffic(chart, data):
    """The sea's traffic as it was: built afresh from the chart (routes, ships, ventures), then each ship
    put back where the save left her."""
    restored = PortTraffic(chart)
    restored.random = to_random(data["random"])  # after building: building draws from it
    ports = {port.name: port for port in chart.ports}
    where = (lambda value: Vector2(to_place(value, chart.sea))) if data.get("places") == "degrees" else to_vector
    for ship, saved in zip(restored.ships, data["ships"]):
        if saved["name"] != ship.name:
            continue  # the sea's merchants have changed since: let this one start afresh
        ship.port = ports.get(saved["port"], ship.port)
        ship.wait, ship.heading = saved["wait"], saved["heading"]
        ship.position = where(saved["position"])
        ship.destination = ports.get(saved["destination"]) if saved["destination"] else None
        ship.waypoints = deque(where(point) for point in saved["waypoints"])
        if ship.destination is None or not ship.waypoints:
            ship.destination, ship.waypoints = None, deque()
        cargo = saved["cargo"]
        ship.cargo = (PRODUCT[cargo[0]], cargo[1], cargo[2]) if cargo and cargo[0] in PRODUCT else None
        venture = saved["venture"]
        ship.venture.shares, ship.venture.value, ship.venture.last = (venture["shares"], venture["value"],
                                                                      venture["last"])
    return restored


# ---------------------------------------------------------------- the whole save

class Saved:
    """A voyage taken up again: the voyage, the home sea a fresh start goes back to, the merchant traffic
    of every sea reached, and the ship's log entries."""

    def __init__(self, voyage, home, traffics, log):
        self.voyage, self.home, self.traffics, self.log = voyage, home, traffics, log


def snapshot(state, home, traffics, log=(), name=None):
    """Everything to save, as plain data. traffics maps each reached sea's key to its PortTraffic."""
    return {
        "name": name,
        "id": voyage_id(state),
        "format": FORMAT,
        "game": __version__,
        "saved": datetime.now().isoformat(timespec="seconds"),
        "summary": summary_of(state),
        "home": home.key,
        "voyage": voyage(state),
        "traffic": {key: traffic(value, SEA[key]) for key, value in traffics.items()},
        "log": [[hours, notice] for hours, notice in log],
    }


def voyage_id(state):
    """The voyage's own id, made when it is first saved and kept for good, so a save of one voyage is never
    mistaken for another's."""
    if not getattr(state, "voyage_id", None):
        state.voyage_id = uuid.uuid4().hex
    return state.voyage_id


def summary_of(state):
    """A line for the opening menu: where and how the voyage stands."""
    where = f"docked at {state.docked.name}" if state.docked else f"at sea in {state.sea.called}"
    ship = state.vessel.with_article
    return (f"Day {int(state.hours // HOURS_PER_DAY) + 1}, {ship}, {where}, "
            f"{state.hold.coins:,} coins")


def restore(data):
    if not isinstance(data, dict) or "voyage" not in data:
        raise SaveError("The save is not a voyage.")
    if not isinstance(data.get("format", 0), int):
        raise SaveError("The save format could not be read.")
    if data.get("format", 0) > FORMAT:
        raise SaveError(f"The save is from a newer game ({data.get('game', '?')}). Update the game to continue it.")
    try:
        state = to_voyage(data["voyage"])
        traffics = {key: to_traffic(chart_for(SEA[key]), value) for key, value in data["traffic"].items()
                    if key in SEA}
        # Shares are held in the traffic's own ventures: rejoin them.
        state.ventures = [ship.venture for value in traffics.values() for ship in value.ships]
        for key in traffics:
            state.meet(SEA[key])
        log = [(hours, notice) for hours, notice in data.get("log", [])]
        state.voyage_id = data.get("id") or None
        return Saved(state, SEA.get(data.get("home"), state.sea), traffics, log)
    except SaveError:
        raise
    except (AttributeError, KeyError, TypeError, ValueError, IndexError) as error:
        raise SaveError(f"The save could not be read ({type(error).__name__}: {error}).") from error


def save(state, home, traffics, log=(), where=None, name=None):
    """Write the voyage, keeping the save before it beside it and a stamped copy in Backups. Writes to a
    temporary file first, flushed to disk, and swaps it in, so a crash mid-save never leaves a
    half-written voyage. The autosave never replaces another voyage: that one is set aside first.
    Returns the path."""
    target = Path(where) if where else path()
    target.parent.mkdir(parents=True, exist_ok=True)
    data = snapshot(state, home, traffics, log, name)
    if target.exists() and target.name == FILE_NAME and another_voyage(target, data):
        set_aside(target)
    text = json.dumps(data, separators=(",", ":"))
    temporary = target.with_suffix(".tmp")
    with open(temporary, "w", encoding="utf-8") as out:
        out.write(text)
        out.flush()
        os.fsync(out.fileno())
    if target.exists():
        back_up(target)
        os.replace(target, target.with_name(f"{target.stem}.previous.json"))
    os.replace(temporary, target)
    return target


def another_voyage(target, data):
    """Whether the save at target holds a different voyage from data. A save that can't be read counts
    as another, so it is set aside rather than lost. Saves from before ids count as another when they
    are a day or more further along."""
    try:
        there = json.loads(target.read_text(encoding="utf-8"))
        theirs, ours = there.get("id"), data.get("id")
        if theirs and ours:
            return theirs != ours
        return float(there["voyage"]["hours"]) > float(data["voyage"]["hours"]) + 24
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return True


def backups(where=None):
    return (Path(where).parent if where else folder()) / BACKUPS


def back_up(source, label=None, now=None):
    """Copy a save file into Backups: stamped with the time, or named for label. Returns the copy."""
    shelf = source.parent / BACKUPS
    shelf.mkdir(parents=True, exist_ok=True)
    if label:
        copy = shelf / f"{source.stem} {label}.json"
        if not copy.exists():
            shutil.copy2(source, copy)
        return copy
    stamp = (now or datetime.now()).strftime(STAMP)
    copy, count = shelf / f"{source.stem} {stamp}.json", 1
    while copy.exists():
        count += 1
        copy = shelf / f"{source.stem} {stamp} ({count}).json"
    shutil.copy2(source, copy)
    prune_backups(shelf, source.stem)
    return copy


def prune_backups(shelf, stem):
    """Keep the newest BACKUPS_RECENT stamped copies of one save file, then the newest copy of each day
    for BACKUPS_DAILY more days. Named copies ("before 0.53.0") are never pruned."""
    pattern = re.compile(re.escape(stem) + r" (\d{4}-\d{2}-\d{2}) \d{2}\.\d{2}\.\d{2}( \(\d+\))?\.json")
    stamped = sorted((file for file in shelf.iterdir() if pattern.fullmatch(file.name)),
                     key=lambda file: file.name, reverse=True)
    days = set()
    for file in stamped[BACKUPS_RECENT:]:
        day = pattern.fullmatch(file.name).group(1)
        if day in days or len(days) >= BACKUPS_DAILY:
            file.unlink()
        else:
            days.add(day)


def read(where=None):
    """The saved voyage as plain data, or raise SaveError."""
    source = Path(where) if where else path()
    try:
        return json.loads(source.read_text(encoding="utf-8"))
    except FileNotFoundError as error:
        raise SaveError("There is no saved voyage.") from error
    except (OSError, ValueError) as error:
        raise SaveError(f"The save could not be read ({error}).") from error


def load(where=None):
    """Take up the saved voyage. Raises SaveError when there is none or it can't be read. A save written
    by another version of the game is first copied into Backups as "before <this version>"."""
    source = Path(where) if where else path()
    data = read(source)
    saved = restore(data)
    if isinstance(data, dict) and data.get("game") != __version__:
        try:
            back_up(source, f"before {__version__}")
        except OSError:
            pass
    return saved


def summary(where=None):
    """The opening menu's line for the saved voyage, or None when there's nothing to continue."""
    try:
        data = read(where)
    except SaveError:
        return None
    return data.get("summary") if isinstance(data, dict) and data.get("format", 0) <= FORMAT else None


def exists(where=None):
    return (Path(where) if where else path()).exists()


def set_aside(where=None, now=None):
    """A new voyage is beginning: move the saved one (and the save before it) into the Earlier voyages
    folder, named for when it was set aside, so the new voyage's saves never write over it. Returns where
    it went, or None when there was nothing saved."""
    source = Path(where) if where else path()
    before = source.with_name(PREVIOUS)
    if not source.exists():
        if not before.exists():
            return None
        source = before  # the only surviving save can still be taken up
    shelf = source.parent / EARLIER
    shelf.mkdir(parents=True, exist_ok=True)
    stamp = (now or datetime.now()).strftime("%Y-%m-%d %H.%M.%S")
    name, count = f"voyage {stamp}", 1
    while (shelf / f"{name}.json").exists() or (shelf / f"{name}.previous.json").exists():
        count += 1
        name = f"voyage {stamp} ({count})"
    target = shelf / f"{name}.json"
    os.replace(source, target)
    if before.exists():
        try:
            os.replace(before, shelf / f"{name}.previous.json")
        except OSError:
            os.replace(target, source)
            raise
    return target


def earlier(where=None):
    """The voyages set aside, newest first."""
    shelf = (Path(where).parent if where else folder()) / EARLIER
    if not shelf.is_dir():
        return []

    def shelf_order(file):
        stamp, _, suffix = file.stem.partition(" (")
        try:
            return stamp, int(suffix.removesuffix(")"))
        except ValueError:
            return stamp, 1

    return sorted((file for file in shelf.glob("voyage *.json") if not file.name.endswith(".previous.json")),
                  key=shelf_order, reverse=True)


def _shelf_row(file, data):
    stamp = file.stem.removeprefix("voyage ").split(" (")[0]
    try:
        moment = datetime.strptime(stamp, STAMP)
        label = "Set aside " + moment.strftime("%d %b, %H:%M").lstrip("0")
    except ValueError:
        label = file.stem
    name, summary, saved = None, "Can't be read", None
    if (isinstance(data, dict) and isinstance(data.get("voyage"), dict)
            and isinstance(data.get("format", 0), int)
            and all(isinstance(data.get(key), (str, type(None))) for key in ("name", "summary", "saved"))):
        name = data.get("name")
        summary = data.get("summary") if data.get("format", 0) <= FORMAT else "From a newer game"
        saved = data.get("saved")
    return file, name or label, summary, saved, name


_shelf_rows = {}


def shelved(where=None):
    """Return (path, display label, summary, saved time, saved name) for each earlier voyage."""
    current = {}
    listed = []
    for file in earlier(where):
        try:
            stat = file.stat()
        except OSError:
            listed.append(_shelf_row(file, None))
            continue
        key = (file, stat.st_mtime_ns, stat.st_size)
        row = _shelf_rows.get(key)
        if row is None:
            try:
                data = read(file)
            except SaveError as error:
                if isinstance(error.__cause__, OSError):
                    listed.append(_shelf_row(file, None))
                    continue
                data = None
            row = _shelf_row(file, data)
        current[key] = row
        listed.append(row)
    _shelf_rows.clear()
    _shelf_rows.update(current)
    return listed


def load_from_panel(file):
    """Finish reading and protecting the current autosave before changing the live voyage."""
    saved = load(file)
    try:
        description = summary_of(saved.voyage)
    except (ValueError, TypeError, AttributeError) as error:
        raise SaveError(f"The voyage summary could not be read ({error}).") from error
    if file.parent == folder() / EARLIER:
        try:
            set_aside()
        except OSError as error:
            raise SaveError(f"Couldn't set aside your last autosave ({error.strerror or error}).") from error
        label = "an earlier voyage"
    else:
        label = "your saved voyage"
    saved.voyage.notice = f"Back to {label}: {description}."
    return saved
