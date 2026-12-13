"""Your ship in motion: her rig as it is set, and what happens to it.

The art shows the trim (ships.Trim): sails reefed as far as the crew has taken them in, furled at anchor
and in port, a heel to leeward that grows as the wind presses her, a sail bellying and trembling under
strain or shivering when she points too high, and a stump once the mast has gone.

ShipFx watches the voyage each frame, as audio.Soundboard does, and plays what happens:
- a sail splits: torn cloth whirls away downwind;
- the mast goes by the board: the rig hangs a moment, then topples to leeward and falls into the sea
  with a splash, leaving wreckage astern;
- a shore strike: she jolts, and splinters fly from the bow;
- the anchor let go: a splash under the bow;
- pressed hard and moving well: spray bursts over the bow.

While the rig strains (the log's "the rig groans"), she shudders. The chart and the close view draw your
ship through ShipFx.draw; every other ship sails at full sail, as before.
"""
from dataclasses import dataclass, field, replace
from math import exp, sin
from random import Random

import pygame
from pygame import Vector2, Vector3

from vessels import SAIL_SPREAD
from ships import FULL_SAIL, PIXEL, RAMPS, SIN_E, SPRAY, Trim, drawn_heading, leeward, screen_offset, to_world

HEEL_STEP = 3  # degrees: the heel is drawn in steps of this...
MOST_HEEL = 18  # ...up to this
HEEL_PER_PRESS = 4  # steps of heel per point of press: fully pressed (1), she heels 12 degrees
PRESS_EASE = 1.2  # seconds over which the drawn heel follows the press, so a gust leans her over smoothly
LUFFING = 0.15  # drawing less than this share of her drive, head to wind, the sails shiver
TOPPLE = 1.3  # seconds the mast takes to fall and sink from sight
STRIKE = 0.85  # share of that at which the masthead strikes the water
TOPPLE_STEP = 8  # degrees between the drawings of the falling rig
SPRAY_PRESS = 0.85  # spray comes over the bow pressed this hard...
SPRAY_WAY = 0.35  # ...and moving at least this share of her full way


def trim_of(voyage, pressure=None):
    """How her rig is set now, as the art should show it. pressure: the press to heel her by, if not now's."""
    vessel = voyage.vessel
    if voyage.docked or voyage.anchored:
        return Trim(spread=0.0, dismasted=voyage.dismasted)  # sails furled in harbour and at anchor
    if not vessel.sails:
        return FULL_SAIL
    if pressure is None:
        pressure = voyage.pressure()
    luffing = (voyage.drawing() < LUFFING and voyage.wind.length() > 0.3
               and not voyage.dismasted)
    heel = 0 if luffing or voyage.dismasted else HEEL_STEP * min(MOST_HEEL // HEEL_STEP,
                                                                 round(pressure * HEEL_PER_PRESS))
    taut = voyage.bowline_time > 0 and not voyage.dismasted
    # The watch is already on the sheets. Follow the actual tack, including an early helm override.
    hauling = (voyage.tack_to is not None or voyage.spread != SAIL_SPREAD[voyage.sail]
               or (taut and voyage.bowline_hours() - voyage.bowline_time < 1.5))
    return Trim(round(voyage.spread * 16) / 16, voyage.dismasted, voyage.strain >= 30 and not luffing,
                luffing, heel, bowlines=taut, hauling=hauling and not voyage.dismasted, rowing=voyage.rowing)


@dataclass
class Bit:
    """A flying or floating bit: spray, cloth, a splinter, wreckage. Positions are screen pixels from the
    ship's drawn origin."""
    pos: Vector2
    vel: Vector2
    life: float
    colour: tuple
    size: tuple = (1, 1)  # in art pixels
    gravity: float = 0.0
    sea: float | None = None  # the water's height here: a falling bit sinks, or floats, when it reaches it
    floats: bool = False
    drift: Vector2 = field(default_factory=Vector2)  # how a floating bit drifts once on the water
    flutter: bool = False  # cloth tumbles, showing first its width and then its edge
    age: float = 0.0


class ShipFx:
    def __init__(self, seed=None):
        self.random = Random(seed)
        self.last = None
        self.trim = FULL_SAIL
        self.press = 0.0
        self.bits = []
        self.topple = None  # (the trim she had before, seconds since the mast went, struck the water yet)
        self.jolt = 0.0  # seconds of shaking left from a shore strike
        self.spray_wait = 0.0
        self.clock = 0.0
        self.dots = {}

    # --- watching the voyage
    def update(self, voyage, seconds, art):
        """Follow the voyage through one frame. art is her ShipArt, which says where her bow and mast are."""
        self.clock += seconds
        now = (voyage, voyage.chart, voyage.vessel, voyage.dismasted, voyage.hull, voyage.anchored, voyage.docked,
               voyage.notice)
        last, self.last = self.last, now
        self.press += (voyage.pressure() - self.press) * (1 - exp(-seconds / PRESS_EASE))
        before, self.trim = self.trim, trim_of(voyage, self.press)
        # Only the same voyage, on the same chart, in the same ship: a loaded save, a new sea or a new ship
        # is not something that happened to her rig.
        if last is None or any(a is not b for a, b in zip(last[:3], now[:3])):
            self.bits.clear()
            self.topple, self.jolt = None, 0.0
        else:
            self.changes(last, voyage, art, before)
        self.age(seconds, voyage, art)
        self.spray(voyage, art, seconds)

    def changes(self, last, voyage, art, before):
        _, _, _, dismasted, hull, anchored, docked, notice = last
        heading, wind = voyage.heading, voyage.wind
        lost_mast = voyage.dismasted and not dismasted
        if lost_mast:
            self.topple = (replace(before, dismasted=False), 0.0, False)
        elif voyage.notice != notice and voyage.notice.startswith("A sail splits"):
            self.tear(art, heading, wind)
        if voyage.hull < hull and not lost_mast:
            self.jolt = 0.45
            self.splinters(art, heading)
        if voyage.anchored and not anchored and not voyage.docked:
            self.splash(screen_offset((art.bow + 2, 0, 0), heading), 9, 90)

    @property
    def shake(self):
        """Screen pixels to jolt her sideways this frame: hard after a shore strike, a shudder while the rig strains."""
        if self.jolt > 0:
            return PIXEL if int(self.clock * 30) % 2 else -PIXEL
        if self.trim.strained:
            return PIXEL if int(self.clock * 12) % 2 else 0
        return 0

    # --- what happens
    def tear(self, art, heading, wind):
        """A sail splits: shreds of cloth whirl away downwind from the middle of the sail."""
        centre = screen_offset(art.mast + Vector3(0.6, 0, art.mast_height * 0.6), heading)
        away = downwind(wind)
        cloth = RAMPS[art.cloth]
        for _ in range(16):
            spread = Vector2(self.random.uniform(-16, 16), self.random.uniform(-18, 12))
            self.bits.append(Bit(centre + spread, away * self.random.uniform(50, 120) + spread * 2,
                                 self.random.uniform(1.4, 2.2), self.random.choice(cloth[-4:-1]),
                                 self.random.choice(((3, 2), (2, 2), (4, 2))), gravity=28, flutter=True))

    def splinters(self, art, heading):
        """A shore strike: splinters of planking fly up from the bow."""
        bow = screen_offset((art.bow, 0, 2), heading)
        wood = RAMPS["spar"]
        for _ in range(9):
            self.bits.append(Bit(bow + Vector2(self.random.uniform(-4, 4), 0),
                                 Vector2(self.random.uniform(-60, 60), self.random.uniform(-110, -50)),
                                 0.9, self.random.choice(wood[1:]), (1, 1), gravity=320, sea=bow.y + 6))

    def splash(self, at, count, height):
        """Water thrown up where something hits it, falling back in a ring of foam."""
        width = height / 10
        for _ in range(count):
            self.bits.append(Bit(at + Vector2(self.random.uniform(-width, width), 0),
                                 Vector2(self.random.uniform(-50, 50), -self.random.uniform(0.5, 1) * height * 1.6),
                                 1.4, SPRAY, self.random.choice(((1, 1), (1, 2), (2, 2))), gravity=380, sea=at.y))
        for step in range(-4, 5):
            self.bits.append(Bit(at + Vector2(step * width * 0.6, self.random.uniform(-2, 2)),
                                 Vector2(step * width * 0.5, 0), 1.6, SPRAY, (3, 1)))

    def wreckage(self, art, at, heading):
        """The fallen rig in the water: spars and torn cloth, drifting astern."""
        astern = -screen_offset((1, 0, 0), heading).normalize() * 8
        for _ in range(9):
            spar = self.random.random() < 0.55
            ramp = RAMPS["spar"] if spar else RAMPS[art.cloth]
            self.bits.append(Bit(at + Vector2(self.random.uniform(-24, 24), self.random.uniform(-4, 4)), Vector2(),
                                 self.random.uniform(5.0, 8.0), self.random.choice(ramp[1:-1]),
                                 self.random.choice(((6, 1), (5, 1), (8, 1))) if spar else (3, 2), floats=True,
                                 drift=astern + Vector2(self.random.uniform(-2, 2), 0)))

    def spray(self, voyage, art, seconds):
        """Pressed hard and moving well, she throws spray over her bow, more the harder she's pressed."""
        way = voyage.speed / voyage.vessel.full_way if voyage.vessel.full_way else 0.0
        if (voyage.docked or voyage.anchored or not voyage.vessel.sails or self.press < SPRAY_PRESS
                or way < SPRAY_WAY):
            self.spray_wait = 0.0
            return
        self.spray_wait -= seconds
        if self.spray_wait > 0:
            return
        self.spray_wait = self.random.uniform(0.5, 1.4) / min(2.5, self.press)
        bow = screen_offset((art.bow, 0, 1), heading := voyage.heading)
        aft = screen_offset((-1, 0, 0), heading)
        aft = aft.normalize() if aft.length_squared() else Vector2(-1, 0)
        for _ in range(self.random.randint(4, 8)):
            self.bits.append(Bit(bow + Vector2(self.random.uniform(-3, 3), 0),
                                 aft * self.random.uniform(10, 50) + Vector2(0, -self.random.uniform(60, 120)),
                                 0.8, SPRAY, (1, 1), gravity=330, sea=bow.y + 4))

    def age(self, seconds, voyage, art):
        for bit in self.bits:
            bit.age += seconds
            if bit.floats:
                bit.pos += bit.drift * seconds
                continue
            bit.vel.y += bit.gravity * seconds
            if bit.flutter:
                bit.vel *= exp(-0.9 * seconds)  # cloth catches the air
            bit.pos += bit.vel * seconds
            if bit.sea is not None and bit.pos.y >= bit.sea and bit.vel.y > 0:
                if bit.drift.length_squared():
                    bit.pos.y, bit.floats = bit.sea, True
                else:
                    bit.age = bit.life  # gone into the sea
        self.bits = [bit for bit in self.bits if bit.age < bit.life]
        self.jolt = max(0.0, self.jolt - seconds)
        if self.topple:
            trim, since, struck = self.topple
            since += seconds
            if not struck and since >= TOPPLE * STRIKE:
                struck = True
                lee = leeward(voyage.heading, voyage.wind)
                tip = screen_offset(art.mast + Vector3(0, lee * art.mast_height * 0.8, -art.mast.z), voyage.heading)
                self.splash(tip, 28, 150)
                self.wreckage(art, tip, voyage.heading)
            self.topple = (trim, since, struck) if since < TOPPLE else None

    # --- drawing
    def fall_angle(self):
        """How far the falling rig has gone over, in drawn steps: it hangs a moment, then goes faster."""
        share = min(1.0, self.topple[1] / (TOPPLE * STRIKE))
        return min(88, int(90 * share ** 2 / TOPPLE_STEP) * TOPPLE_STEP)

    def draw(self, surface, point, art, heading, wind, elapsed, way=0.0, flag=None, motion=None):
        """Your ship, her trim and whatever is happening to her rig, at point on surface."""
        near = None
        if self.topple:
            # The rig falls toward us in front of the hull, or away from us behind it.
            near = to_world(Vector3(0, leeward(heading, wind), 0), drawn_heading(heading)).y > 0
            if not near:
                self.draw_fall(surface, point, art, heading, wind, elapsed)
        art.draw(surface, point, heading, wind, elapsed, way, 0, flag, self.trim, self.shake, motion)
        if near:
            self.draw_fall(surface, point, art, heading, wind, elapsed)
        for bit in self.bits:
            fade = 1 - max(0.0, (bit.age / bit.life - 0.6) / 0.4)
            size = bit.size if not bit.flutter or int(bit.age * 12) % 2 else bit.size[::-1]
            dot = self.dot(bit.colour, size, min(255, int(fade * 8) * 32 + 31))
            surface.blit(dot, (point[0] + round(bit.pos.x / PIXEL) * PIXEL, point[1] + round(bit.pos.y / PIXEL) * PIXEL))

    def draw_fall(self, surface, point, art, heading, wind, elapsed):
        trim, since, struck = self.topple
        image, anchor = art.falling(heading, wind, trim, self.fall_angle())
        share = since / TOPPLE  # it sinks from sight once it has struck the water
        image.set_alpha(255 if share < STRIKE else int(255 * (1 - (share - STRIKE) / (1 - STRIKE))))
        surface.blit(image, (round(point[0] - anchor.x), round(point[1] - anchor.y) + art.bob(elapsed, 0)))
        image.set_alpha(None)

    def dot(self, colour, size, alpha):
        key = colour, size, alpha
        if key not in self.dots:
            dot = pygame.Surface((size[0] * PIXEL, size[1] * PIXEL), pygame.SRCALPHA)
            dot.fill((*colour[:3], alpha))
            self.dots[key] = dot
        return self.dots[key]


def downwind(wind):
    """The way the wind blows, on screen."""
    away = Vector2(wind.x, wind.y * SIN_E)
    return away.normalize() if away.length_squared() else Vector2(1, 0)
