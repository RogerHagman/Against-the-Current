"""Sound: beds of sea, shore, port and weather that rise and fall with the voyage, and one-shot cues for
what the ship and crew do. The recordings and where each belongs are in assets/audio (README.txt in each
folder).

Two parts. A Soundscape listens to the voyage frame by frame and decides what should be heard: how loud
each bed should be, and which cues to play now. It touches no audio device, so the tests can check it. A
Soundboard plays what the soundscape decides through pygame's mixer, easing each bed toward its level,
and stays silent where there is no sound card.

V cycles the volume: full, half, off. The choice is kept beside the saved voyage (save.folder()).
"""
import json
from dataclasses import dataclass
from math import floor
from pathlib import Path
from random import Random

import pygame

from weather import GALE, STORM

AUDIO = Path(__file__).resolve().parent / "assets" / "audio"

# The beds: long loops, mixed by level. Each plays on a channel of its own.
BEDS = {
    "sea": "sea-bed.ogg",
    "shore": "shore-lapping.ogg",
    "market": "market-murmur.ogg",
    "tavern": "tavern-murmur.ogg",
    "breeze": "weather/gentle-breeze.ogg",
    "dry_air": "weather/dry-air.ogg",  # the breeze of warm, dry seas: the Red Sea
    "storm_wind": "weather/storm-wind.ogg",
    "light_rain": "weather/light-rain.ogg",
    "heavy_rain": "weather/heavy-rain.ogg",
}
# How loud each bed is at full level: the recordings are quiet already; these balance them.
BED_GAIN = {"sea": 0.75, "shore": 0.7, "market": 0.55, "tavern": 0.6, "breeze": 0.6, "dry_air": 0.5,
            "storm_wind": 0.85, "light_rain": 0.55, "heavy_rain": 0.7}
FADE = 1.6  # seconds for a bed to come most of the way to its new level

# The cues: one-shots, each a set of recordings played in turn, at a volume.
CUES = {
    "oar": (("oar-stroke-01.ogg", "oar-stroke-02.ogg"), 0.55),
    "creak": (("timber-creak-01.ogg", "timber-creak-02.ogg"), 0.5),
    "impact": (("timber-creak-01.ogg", "timber-creak-02.ogg"), 1.0),
    "gull": (("distant-gull-01.ogg", "distant-gull-02.ogg"), 0.45),
    "coins": (("coin-trade-01.ogg",), 0.7),
    "cargo": (("rigging-and-docks/cargo-set-down-01.ogg", "rigging-and-docks/cargo-set-down-02.ogg"), 0.6),
    "mooring": (("rigging-and-docks/mooring-line-01.ogg", "rigging-and-docks/mooring-line-02.ogg"), 0.8),
    "anchor": (("rigging-and-docks/mooring-line-02.ogg", "rigging-and-docks/mooring-line-01.ogg"), 0.7),
    "steps": (("rigging-and-docks/pier-steps-01.ogg", "rigging-and-docks/pier-steps-02.ogg"), 0.4),
    "strain": (("rigging-and-docks/rigging-strain-01.ogg", "rigging-and-docks/rigging-strain-02.ogg"), 0.8),
    "luff": (("rigging-and-docks/sail-luff-01.ogg", "rigging-and-docks/sail-luff-02.ogg"), 0.6),
    "split": (("rigging-and-docks/sail-split-01.ogg",), 1.0),
    "gust": (("weather/wind-gust-01.ogg", "weather/wind-gust-02.ogg"), 0.6),
    "thunder": (("weather/distant-thunder-01.ogg", "weather/distant-thunder-02.ogg"), 0.8),
}
# The mast going by the board has no recording of its own yet: the cloth tearing, the timbers and the rig
# all at once.
MAST = ("split", "impact", "strain")

VOLUMES = ((1.0, "Sound: full volume."), (0.5, "Sound: half volume."), (0.0, "Sound off. V turns it on."))
SETTINGS = "settings.json"

SHORE_REACH = 5.0  # tiles: the lapping of the shore fades in from this far off the coast
PORT_REACH = 7.0  # tiles: the murmur of a port's market reaches this far out over the water
STROKE = 0.85  # seconds between strokes of the paddle
# Docked, by the port screen showing: how much of the sea and the shore you still hear, and of the wind
# (the town breaks it). None is the pier itself, with the port screen closed.
IN_PORT = {None: (0.3, 0.45, 0.4), "market": (0.15, 0.25, 0.4), "shipwright": (0.2, 0.35, 0.4),
           "bank": (0.1, 0.1, 0.25), "inn": (0.06, 0.06, 0.2)}


@dataclass
class Scene:
    """What the voyage alone doesn't say: which port screen is open, if any, and whether the player is
    paddling."""
    port_tab: str | None = None
    paddling: bool = False


def smooth(low, high, value):
    """0 below low, 1 above high, easing between."""
    if value <= low:
        return 0.0
    if value >= high:
        return 1.0
    share = (value - low) / (high - low)
    return share * share * (3 - 2 * share)


def shore_distance(chart, position, reach=SHORE_REACH):
    """Tiles from the position to the nearest land, up to reach."""
    best = reach
    span = int(reach) + 1
    for y in range(floor(position.y) - span, floor(position.y) + span + 1):
        for x in range(floor(position.x) - span, floor(position.x) + span + 1):
            if chart.is_land(x, y):
                dx = max(x - position.x, 0, position.x - (x + 1))
                dy = max(y - position.y, 0, position.y - (y + 1))
                best = min(best, (dx * dx + dy * dy) ** 0.5)
    return best


class Soundscape:
    """Decides, frame by frame, how loud each bed should be and which cues to play."""

    def __init__(self, random=None):
        self.random = random or Random()
        self.last = None  # what the voyage was like last frame, to hear what changed
        self.timers = {}  # seconds until each occasional cue may sound again
        self.shore = SHORE_REACH  # distance to the coast, measured a few times a second
        self.shore_age = 99.0
        self.stroke = 0.0
        self.levels = dict.fromkeys(BEDS, 0.0)

    def due(self, name, seconds, low, high):
        """True when an occasional cue's wait has run out, and starts the next wait (low to high seconds)."""
        left = self.timers.get(name)
        if left is None:  # the first wait starts part-way, so the cue doesn't sound the moment it's possible
            left = self.random.uniform(low, high) * self.random.uniform(0.2, 1.0)
        left -= seconds
        if left > 0:
            self.timers[name] = left
            return False
        self.timers[name] = self.random.uniform(low, high)
        return True

    def hold(self, name):
        """Forget an occasional cue's wait: it starts afresh the next time it's possible."""
        self.timers.pop(name, None)

    def snapshot(self, voyage):
        return {"voyage": voyage, "docked": voyage.docked, "anchored": voyage.anchored, "sail": voyage.sail,
                "dismasted": voyage.dismasted, "hull": voyage.hull, "strain": voyage.strain,
                "coins": voyage.hold.coins, "cargo": voyage.hold.cargo, "notice": voyage.notice,
                "gust": voyage.gust, "chart": voyage.chart, "failed": voyage.failed, "vessel": voyage.vessel}

    def update(self, voyage, seconds, scene=None):
        """Returns this frame's cues; self.levels holds the beds' levels, 0 to 1."""
        scene = scene or Scene()
        now = self.snapshot(voyage)
        last, self.last = self.last, now
        cues = []
        # Only the same voyage, on the same chart, in the same ship: a loaded save, a fresh start, a new sea or
        # a new ship is not something the crew did.
        if last is not None and all(last[key] is now[key] for key in ("voyage", "chart", "vessel")):
            cues += self.changes(last, now, voyage)
        cues += self.occasional(voyage, seconds, scene)
        self.levels = self.beds(voyage, seconds, scene)
        return cues

    # --- what the player and the voyage did
    def changes(self, last, now, voyage):
        cues = []
        if now["docked"] is not last["docked"]:
            cues.append("mooring")  # making fast at a pier, or casting off
        elif now["anchored"] != last["anchored"] and not now["docked"]:
            cues.append("anchor")
        if now["dismasted"] and not last["dismasted"]:
            cues += MAST
        elif now["notice"] != last["notice"] and now["notice"].startswith("A sail splits"):
            cues.append("split")
        elif now["sail"] != last["sail"] and voyage.vessel.sails:
            cues.append("luff")  # the crew going aloft to reef or shake out
        if last["strain"] < 30 <= now["strain"]:
            cues.append("strain")
        if now["hull"] < last["hull"] and not (now["dismasted"] and not last["dismasted"]):
            cues.append("impact")
        if now["docked"] and last["docked"]:
            if now["coins"] != last["coins"]:
                cues.append("coins")
            if now["cargo"] != last["cargo"]:
                cues.append("cargo")
        if now["gust"] - last["gust"] > 0.025 and now["gust"] > 0.12 and voyage.wind.length() > 0.9:
            if self.timers.get("gust", 0) <= 0:
                cues.append("gust")
                self.timers["gust"] = self.random.uniform(8, 16)
        return cues

    # --- what comes and goes on its own
    def occasional(self, voyage, seconds, scene):
        cues = []
        for name in ("gust",):
            if self.timers.get(name, 0) > 0:
                self.timers[name] -= seconds
        if voyage.failed:
            return cues
        afloat = not voyage.docked
        strength = voyage.wind_mean.length()
        # The paddle, stroke by stroke.
        if (voyage.rowing or (scene.paddling and not voyage.vessel.sails)) and afloat and not voyage.anchored:
            self.stroke -= seconds
            if self.stroke <= 0:
                cues.append("oar")
                self.stroke = (STROKE, 1.2, .75)[voyage.rowing]
        else:
            self.stroke = 0.0
        # A working wooden ship creaks, more as it blows and when she's pressed.
        if voyage.vessel.sails and afloat:
            busy = max(strength, voyage.pressure())
            if self.due("creak", seconds * (0.5 + busy), 14, 34):
                cues.append("creak")
        # The rig groans on while it strains.
        if voyage.strain >= 30 and self.due("strain", seconds, 4, 7):
            cues.append("strain")
        elif voyage.strain < 30:
            self.hold("strain")
        # Sails flogging when she's head to wind.
        set_sail = voyage.vessel.sails and afloat and not voyage.anchored and voyage.spread > 0 and not voyage.dismasted
        if set_sail and voyage.drawing() < 0.12 and strength > 0.3:
            if self.due("luff", seconds, 3, 6):
                cues.append("luff")
        else:
            self.hold("luff")
        # Thunder in a storm, with long quiet between.
        if strength >= STORM * 0.95:
            if self.due("thunder", seconds, 14, 40):
                cues.append("thunder")
        else:
            self.hold("thunder")
        # Gulls near a shore or a pier, rarer the farther off.
        near = 1.0 if voyage.docked else max(1 - self.shore / SHORE_REACH, 1 - self.port_distance(voyage) / PORT_REACH)
        if near > 0.15 and strength < GALE:
            if self.due("gull", seconds * near, 25, 55):
                cues.append("gull")
        # Footsteps on the pier while you're in port.
        if voyage.docked:
            if self.due("steps", seconds, 9, 22):
                cues.append("steps")
        else:
            self.hold("steps")
        return cues

    def port_distance(self, voyage):
        return min(voyage.position.distance_to(port.position) for port in voyage.chart.ports)

    # --- the beds
    def beds(self, voyage, seconds, scene):
        self.shore_age += seconds
        if self.shore_age > 0.25:
            self.shore, self.shore_age = shore_distance(voyage.chart, voyage.position), 0.0
        levels = dict.fromkeys(BEDS, 0.0)
        if voyage.failed:
            levels["sea"] = 0.5
            return levels
        docked = voyage.docked is not None
        strength = voyage.wind_mean.length()
        shelter = 1.0
        levels["sea"] = 1.0
        levels["shore"] = 1 - self.shore / SHORE_REACH
        if docked:
            # In port the sea makes way for the town: the water at the pier stays faint under the market
            # and the inn, fainter still indoors, where the walls shut out the wind too.
            levels["sea"], levels["shore"], shelter = IN_PORT.get(scene.port_tab, IN_PORT[None])
            levels["market"] = {"market": 1.0, "inn": 0.15}.get(scene.port_tab, 0.45)
            levels["tavern"] = 1.0 if scene.port_tab == "inn" else 0.0
        else:
            levels["market"] = 0.35 * max(0.0, 1 - self.port_distance(voyage) / PORT_REACH)
        breeze = smooth(0.25, 1.1, strength) * (1 - 0.6 * smooth(1.5, 2.3, strength))
        levels["dry_air" if voyage.sea.warm else "breeze"] = breeze * shelter
        levels["storm_wind"] = smooth(1.25, 2.6, strength) * shelter
        # Squalls bring rain to cold seas in a gale; any storm brings a downpour.
        if not voyage.sea.warm:
            levels["light_rain"] = smooth(GALE - 0.2, GALE, strength) * (1 - smooth(STORM - 0.25, STORM, strength))
        levels["heavy_rain"] = smooth(STORM - 0.25, STORM, strength)
        if voyage.sky().snow:  # snow falls without a sound; the wind still howls
            levels["light_rain"] = levels["heavy_rain"] = 0.0
        return levels


def saved_volume(folder):
    try:
        return float(json.loads((folder / SETTINGS).read_text(encoding="utf-8"))["volume"])
    except (TypeError, OSError, ValueError, KeyError):
        return 1.0


class Soundboard:
    """Plays a Soundscape through pygame's mixer. Without a sound card, or with sound turned off, it keeps
    quiet and costs next to nothing."""

    def __init__(self, folder=None, random=None):
        self.scape = Soundscape(random)
        self.folder = Path(folder) if folder else None  # where the volume setting is kept
        self.volume = self.read_volume()
        self.beds, self.cues, self.turn = {}, {}, {}
        self.mixed = dict.fromkeys(BEDS, 0.0)
        self.playing = False
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(44100, -16, 2, 1024)
            pygame.mixer.set_num_channels(len(BEDS) + 16)
            pygame.mixer.set_reserved(len(BEDS))
            self.channels = {name: pygame.mixer.Channel(index) for index, name in enumerate(BEDS)}
            self.beds = {name: pygame.mixer.Sound(AUDIO / file) for name, file in BEDS.items()}
            self.cues = {name: [pygame.mixer.Sound(AUDIO / file) for file in files]
                         for name, (files, _) in CUES.items()}
            self.playing = True
        except (pygame.error, FileNotFoundError, OSError):
            self.beds, self.cues = {}, {}

    # --- the volume setting
    def read_volume(self):
        return saved_volume(self.folder)

    def cycle_volume(self):
        """Full, half, off, and round again. Returns the notice to show."""
        levels = [level for level, _ in VOLUMES]
        index = (levels.index(self.volume) + 1) % len(VOLUMES) if self.volume in levels else 0
        self.volume, notice = VOLUMES[index]
        if self.folder is not None:
            try:
                self.folder.mkdir(parents=True, exist_ok=True)
                (self.folder / SETTINGS).write_text(json.dumps({"volume": self.volume}), encoding="utf-8")
            except OSError:
                pass
        return notice

    # --- playing
    def update(self, voyage, seconds, scene=None):
        cues = self.scape.update(voyage, seconds, scene)
        if not self.playing:
            return cues
        ease = 1.0 if seconds <= 0 else 1 - pow(0.1, seconds / FADE)
        for name, target in self.scape.levels.items():
            level = self.mixed[name] + (target - self.mixed[name]) * ease
            if abs(level - target) < 0.002:
                level = target
            self.mixed[name] = level
            channel, volume = self.channels[name], level * BED_GAIN[name] * self.volume
            if volume > 0.001:
                if not channel.get_busy():
                    channel.play(self.beds[name], loops=-1)
                channel.set_volume(volume)
            elif channel.get_busy():
                channel.stop()
        if self.volume > 0:
            for name in cues:
                self.play(name)
        return cues

    def play(self, name):
        sounds = self.cues.get(name)
        if not sounds:
            return
        turn = self.turn.get(name, 0)
        self.turn[name] = turn + 1
        channel = pygame.mixer.find_channel()
        if channel is not None:
            channel.set_volume(CUES[name][1] * self.volume)
            channel.play(sounds[turn % len(sounds)])

    def silence(self):
        if self.playing:
            for channel in self.channels.values():
                channel.stop()
            self.mixed = dict.fromkeys(BEDS, 0.0)
