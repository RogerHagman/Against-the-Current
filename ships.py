"""Pixel-art vessels rendered from small 3D models, seen low and nearly in profile.

This module is the kit: materials, hull, rig and fitting builders, and the renderer.
The vessel types themselves live in shipyard.py, each assembled from these parts,
so a new ship from any century or coast is a short recipe rather than new drawing code.

A model is a list of flat-shaded faces in the vessel's own frame: x points to the bow,
y to starboard and z up, measured in units of two screen pixels on the chart. The renderer draws them at art
resolution with a short colour ramp per material, adds hand-placed pixel touches
(sewn stitching, clinker laps and their rivets, plank butts, sail cloths and hems, a glint on the
rail) and outlines the result. Each strake of planking and each plank along it takes its own
shade of the material, and the deck is laid in boards. On the chart a unit of the model is two
screen pixels, drawn as two art pixels (DETAIL), so ships stay small on the map and still carry
dense detail; a portrait (the sidebar's picture of your ship, the yard's of a ship for sale) draws
more art pixels to the unit and is shown pixel for pixel.

Every vessel is drawn at her true heading (PROFILE_PULL can turn her partway toward a side-on view, the
way ship artists draw them). Each rig turns as one piece toward the viewer, passing smoothly through edge-on views.
Images are cached by heading and by the wind's angle to the hull.

The art also shows how her rig is set (a Trim): reefed or furled, heeling to leeward as the wind
presses her, a sail bellying under strain or shivering head to wind, or a stump where the mast went
by the board. The rig builders read the trim being drawn (trimmed()), so every vessel shows it
without a recipe of its own. ship_fx.py keeps the player's trim and what happens to the rig.
"""
from collections import deque
from contextlib import contextmanager
from dataclasses import dataclass
from math import atan2, cos, degrees, pi, radians, sin

import numpy
import pygame
from pygame import Vector2, Vector3

PIXEL = 2  # screen pixels a unit of the model, on the chart
DETAIL = 2  # art pixels a unit on the chart: an art pixel is one screen pixel
HEADING_STEPS = 64
WIND_STEPS = 32
# The camera looks north from the south, raised this far above the horizon.
ELEVATION = radians(22)
SIN_E, COS_E = sin(ELEVATION), cos(ELEVATION)
TOWARD_CAMERA = Vector3(0, COS_E, SIN_E)
# Sunlight from high on the viewer's left, so the side of the hull facing us is lit.
LIGHT = Vector3(-0.5, 0.42, 0.76).normalize()
OUTLINE = (24, 16, 14)
FOAM = (198, 228, 222, 130)
SPRAY = (232, 244, 240)
# How strongly each rig is turned toward the viewer (0 keeps true geometry).
RIG_FACING = 0.6
# How far each drawn heading is pulled toward the nearest side-on view. None: a ship heading north shows her
# stern and one heading south her bow, so you can see her go up and down the chart.
PROFILE_PULL = 0.0

# Materials. Each is a ramp from shadow to highlight; faces pick a step by their lighting.
RAMPS = {
    # Timber
    "teak": ((52, 29, 21), (84, 48, 31), (116, 70, 42), (148, 95, 56), (178, 124, 74)),
    "teak_b": ((60, 35, 24), (94, 56, 35), (128, 80, 48), (160, 106, 64), (190, 136, 84)),
    "oak": ((42, 30, 22), (70, 52, 36), (100, 76, 52), (130, 102, 70), (160, 130, 92)),
    "oak_b": ((48, 34, 25), (78, 58, 40), (110, 84, 58), (140, 110, 76), (170, 140, 100)),
    "inner": ((40, 24, 19), (62, 38, 27), (86, 55, 36), (108, 72, 46)),
    "planks": ((70, 46, 30), (102, 70, 44), (134, 96, 60), (160, 120, 78)),
    "rail": ((110, 72, 44), (150, 104, 64), (190, 140, 90), (214, 170, 116)),
    "spar": ((60, 38, 24), (96, 64, 38), (134, 94, 56)),
    "log": ((58, 38, 26), (92, 62, 38), (126, 88, 52), (160, 118, 72), (190, 150, 98)),
    "log_b": ((44, 30, 22), (72, 48, 32), (100, 70, 44), (130, 94, 60), (158, 122, 80)),
    # Coatings: oiled and pitched hulls show black in 13th-century paintings, limed below the waterline.
    "pitch": ((20, 17, 17), (34, 28, 26), (50, 41, 36), (70, 57, 46), (94, 76, 58)),
    "pitch_b": ((24, 20, 19), (40, 33, 29), (58, 47, 40), (80, 65, 52), (104, 86, 66)),
    "seam": ((30, 18, 14), (44, 27, 19), (60, 38, 26)),
    "lime": ((128, 120, 102), (172, 164, 142), (210, 202, 180), (236, 229, 207)),
    "vermilion": ((96, 26, 20), (146, 40, 28), (188, 62, 38), (216, 96, 60)),
    "ochre": ((104, 70, 28), (150, 106, 44), (190, 146, 66), (218, 180, 96)),
    "iron": ((30, 30, 34), (58, 58, 62), (92, 92, 96)),
    # Sails: linen and cotton cloth, palm-leaf matting, and the tanned matting of Chinese junks.
    "sail": ((150, 132, 104), (190, 174, 140), (222, 208, 174), (240, 230, 202), (252, 247, 228)),
    "sail_seam": ((136, 118, 92), (176, 158, 124), (208, 192, 156), (228, 216, 186), (242, 234, 210)),
    "mat": ((118, 90, 50), (160, 126, 72), (196, 162, 98), (222, 192, 126), (238, 214, 154)),
    "mat_seam": ((100, 76, 42), (140, 108, 60), (176, 142, 84), (204, 172, 110), (224, 196, 136)),
    "junk": ((86, 42, 28), (124, 64, 40), (158, 90, 56), (186, 118, 76), (208, 146, 100)),
    "junk_seam": ((72, 36, 24), (106, 54, 34), (138, 78, 48), (166, 104, 66), (190, 130, 88)),
    "thatch": ((112, 86, 46), (150, 118, 64), (186, 152, 88), (212, 182, 114), (230, 206, 140)),
    # Cargo and people
    "bale": ((96, 78, 52), (136, 114, 80), (176, 152, 110), (206, 186, 142)),
    "indigo": ((30, 36, 66), (46, 56, 98), (66, 82, 132), (92, 110, 160)),
    "madder": ((84, 30, 26), (124, 46, 34), (162, 70, 46), (192, 100, 66)),
    "jar": ((92, 50, 32), (136, 78, 48), (176, 112, 70), (204, 146, 98)),
    "cask": ((70, 46, 28), (108, 74, 44), (142, 102, 62), (170, 128, 82)),
    "skin": ((74, 44, 30), (112, 70, 46), (148, 98, 66)),
    "robe": ((132, 122, 106), (182, 172, 152), (222, 214, 194), (240, 234, 218)),
    "tunic": ((52, 60, 44), (78, 88, 62), (104, 116, 82)),
    "headcloth": ((120, 30, 26), (172, 52, 36), (214, 84, 54)),
    "pennant": ((110, 28, 24), (160, 44, 32), (206, 70, 44)),
    "rope": ((96, 76, 48), (146, 120, 80)),
}
# Planking whose inside shows as bare timber when the far wall is seen over the near gunwale.
COATED = frozenset(("teak", "teak_b", "oak", "oak_b", "pitch", "pitch_b", "seam", "lime", "vermilion", "ochre"))
RIG_LAYERS = ("sail", "yard", "pennant")
# Crew are hand-pixelled figures rather than tiny boxes: at this size a few placed pixels read
# far better than shaded geometry. Rows run top to bottom and the figure faces the bow (right).
# H headgear, S skin, s skin in shadow, R clothing, r clothing in shadow.
FIGURES = {
    "stand": (".H.", ".S.", "RRr", "SRr", "RRr", ".Rr", ".Rr", ".r."),
    "steer": (".H..", ".S..", "RRrS", "RRr.", ".Rr.", ".Rr.", ".Rr.", ".r.."),
    "haul": ("..S", ".HS", ".Sr", "RRr", "RRr", ".Rr", ".Rr", ".r."),
    "pull": (".H..", ".S.S", "RRrR", "RRr.", "RRr.", ".Rr.", ".Rr.", ".r.."),
    "brace": ("....", "H...", "S...", "RRrS", "RRr.", ".Rr.", ".Rr.", ".r.."),
    "sit": (".H.", ".S.", "RRr", "SRr", "RRr"),
    "row": (".H", "RS", "Rr"),
}
# The same at two art pixels a unit, for the finer grid: a hood or hair over the head, a face in
# light and shade, sleeves, a belt of shadow, and legs apart.
FINE_FIGURES = {
    "stand": ("..HHH..", ".HHHHH.", ".HSSSs.", "..SSs..", "..RRr..", ".RRRRr.", "RRRRRrr", "SRRRRrS",
              "SRRRRrS", ".RRRRr.", ".rrrrr.", ".RRRrr.", ".RR.rr.", ".RR.rr.", ".RR.rr.", ".ss.ss."),
    "steer": ("..HHH...", ".HHHHH..", ".HSSSs..", "..SSs...", "..RRr...", ".RRRRrRR", "RRRRRrrS", "RRRRRr..",
              ".RRRRr..", ".rrrrr..", ".RRRrr..", ".RRRrr..", ".RR.rr..", ".RR.rr..", ".RR.rr..", ".ss.ss.."),
    "haul": ("......SS", "..HHH.Ss", ".HHHHHS.", ".HSSSsR.", "..SSsRR.", "..RRrR..", ".RRRRr..", "RRRRRr..",
             "RRRRRr..", ".RRRRr..", ".rrrrr..", ".RRRrr..", ".RR.rr..", ".RR.rr..", ".RR.rr..", ".ss.ss.."),
    "pull": (".HHH....", "HHHHH...", "HSSSs...", ".SSs..SS", ".RRr.RSs", "RRRRRRR.", "RRRRrr..", "RRRRRr..",
             "RRRRRr..", ".RRRRr..", ".rrrrr..", ".RRRrr..", ".RR.rr..", ".RR.rr..", ".RR.rr..", ".ss.ss.."),
    "brace": ("........", "........", "HHH.....", "HHHH....", "SSSs....", ".SSs....", "RRRRRRSS", "RRRRrrSs",
              "RRRRr...", ".RRRrr..", ".rrrrr..", ".RRRrr..", ".RR.rr..", ".RR.rr..", ".RR.rr..", ".ss.ss.."),
    "sit": ("..HHH..", ".HHHHH.", ".HSSSs.", "..SSs..", "..RRr..", ".RRRRr.", "RRRRRrr", "SRRRRrS", "RRRRRRr",
            "RRRRRRr"),
    "row": ("..HH.", ".HHHH", ".HSSs", "..SsS", ".RRrS", "RRRr.", "RRRr."),
}
HAIR = (44, 30, 24)
STANDING_LAYERS = ("floor", "cargo", "crew", "mast", "detail")


# ---------------------------------------------------------------- the trim

@dataclass(frozen=True)
class Trim:
    """How a vessel's rig is set, as her art shows it."""
    spread: float = 1.0  # share of her sail set; 0 is furled on the yards
    dismasted: bool = False  # a stump, with a scrap of sail on a jury yard
    strained: bool = False  # overpressed and straining: the sail bellies hard and trembles
    luffing: bool = False  # too near the wind to draw: the sail shivers
    heel: int = 0  # degrees she leans to leeward
    bowlines: bool = False
    hauling: bool = False
    rowing: int = 0


FULL_SAIL = Trim()
FURLED = Trim(spread=0.0)
_drawing = [FULL_SAIL, 0]  # the trim and flutter frame the rig builders are drawing


@contextmanager
def trimmed(trim, frame=0):
    """Build a model's rig as this trim sets it."""
    before = _drawing[:]
    _drawing[:] = [trim, frame]
    try:
        yield
    finally:
        _drawing[:] = before


def roll(point, angle, axis_z=0.0):
    """A point turned about the fore-and-aft line at height axis_z: positive angles lay her over to starboard."""
    if not angle:
        return point
    turn = radians(angle)
    y, z = point.y, point.z - axis_z
    return Vector3(point.x, y * cos(turn) + z * sin(turn), axis_z - y * sin(turn) + z * cos(turn))


# ---------------------------------------------------------------- the model

class Rig:
    """A mast and its yard. The whole rig turns as one piece toward the viewer."""

    def __init__(self, pivot, span):
        self.pivot, self.span = Vector3(pivot), Vector3(span)


class Model:
    def __init__(self):
        self.faces = []
        self.steering = []  # Face groups that move together about a steering pivot in the viewer.
        # Rigging lines: (start, end, rig). The start turns with the rig when one is given.
        self.lines = []
        self.gunwale = []
        self.lead = None  # deck block from which the working line returns to the crew
        # Hand-placed pixel touches: (points, side, colour). One point sets a pixel and
        # several draw a line. side is +1 or -1 for marks on that side of the hull, drawn
        # only when that side faces the viewer, or 0 for marks that always show.
        self.marks = []
        # Lines on a rig (hems, battens, yard), turned with it and drawn over the sail.
        self.trims = []
        self.waterline = []
        # The rig that new sail, yard and pennant faces belong to, set by each rig builder.
        self.rig = None
        # Hand-pixelled people: (foot point, pose, clothing ramp, headgear ramp or None).
        self.figures = []
        # Each mast as (foot, head), in the order they were stepped.
        self.masts = []

    def face(self, points, ramp, layer):
        rig = self.rig if layer in RIG_LAYERS else None
        self.faces.append((tuple(Vector3(point) for point in points), ramp, layer, rig))

    def box(self, center, size, ramp, layer, top_ramp=None):
        cx, cy, cz = center
        sx, sy, sz = (value / 2 for value in size)
        corner = {(dx, dy, dz): (cx + dx * sx, cy + dy * sy, cz + sz + dz * sz)
                  for dx in (-1, 1) for dy in (-1, 1) for dz in (-1, 1)}
        self.face([corner[c] for c in ((-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1))], top_ramp or ramp, layer)
        for quad in (((-1, -1, -1), (1, -1, -1), (1, -1, 1), (-1, -1, 1)),
                     ((-1, 1, -1), (1, 1, -1), (1, 1, 1), (-1, 1, 1)),
                     ((1, -1, -1), (1, 1, -1), (1, 1, 1), (1, -1, 1)),
                     ((-1, -1, -1), (-1, 1, -1), (-1, 1, 1), (-1, -1, 1))):
            self.face([corner[c] for c in quad], ramp, layer)

    def prism(self, start, end, radius, ramp, layer, sides=6):
        # An upper half-cylinder, enough for logs, spars, casks and jars.
        start, end = Vector3(start), Vector3(end)
        axis = (end - start).normalize()
        across = axis.cross(Vector3(0, 0, 1))
        across = across.normalize() if across.length_squared() else Vector3(0, 1, 0)
        up = across.cross(axis)
        ring = [across * cos(pi * i / sides) * radius + up * sin(pi * i / sides) * radius for i in range(sides + 1)]
        for a, b in zip(ring, ring[1:]):
            self.face((start + a, end + a, end + b, start + b), ramp, layer)
        self.face([end + point for point in ring], ramp, layer)
        self.face([start + point for point in ring], ramp, layer)

    def person(self, x, y, z, headcloth="robe", pose="stand", body="robe"):
        """A crew member or passenger standing on (x, y, z), drawn as a small hand-pixelled figure."""
        trim, frame = _drawing
        if pose == "haul":
            if trim.hauling:
                pose = ("haul", "haul", "pull", "brace", "brace", "pull")[frame % FLUTTER_FRAMES]
            else:
                pose = "brace" if trim.bowlines else "stand"
        self.figures.append((Vector3(x, y, z), pose, body, headcloth))


# ---------------------------------------------------------------- hulls

class Hull:
    """The shape a hull builder made, for placing posts, castles and fittings on it."""

    def __init__(self, gunwale, waterline):
        self.gunwale, self.waterline = gunwale, waterline

    @property
    def bow(self):
        return self.gunwale[-1]

    @property
    def stern(self):
        return self.gunwale[0]

    def at(self, x):
        """The starboard gunwale point nearest to x along the hull."""
        return min(self.gunwale, key=lambda point: abs(point.x - x))


STRAKE = 0.9  # height of a strake of planking, in units
PLANK_RUN = 3  # stations a plank runs before it butts against the next
DECK_BOARDS = 6
PLANK_SHADES = (1.0, 1.07, 0.93)  # a plank's own shade of its material: as it is, a touch lighter, a touch darker


def plank_tone(ramp, strake, plank):
    """The ramp for one plank: its material in one of PLANK_SHADES, picked by strake and plank so neighbours
    differ without a pattern showing. The shades are kept in RAMPS as "material~n"."""
    return shaded(ramp, ((strake * 73856093) ^ (plank * 19349663)) % len(PLANK_SHADES))


def shaded(ramp, shade):
    if shade == 0:
        return ramp
    name = f"{ramp}~{shade}"
    if name not in RAMPS:
        factor = PLANK_SHADES[shade]
        RAMPS[name] = tuple(tuple(min(255, round(channel * factor)) for channel in colour) for colour in RAMPS[ramp])
    return name


def material(ramp):
    """The material a ramp shades: "oak~2" is oak."""
    return ramp.split("~")[0]


def inside_of(ramp):
    """The bare timber seen inside a coated plank, in the plank's own shade."""
    if material(ramp) not in COATED:
        return ramp
    return shaded("inner", int(ramp.split("~")[1]) if "~" in ramp else 0)


def hull(model, length, beam, freeboard, bands, sheer=0.25, stations=14, bow=0.0, stern=0.0,
         seams=(), stern_sheer=0.0, flare=1.0, bilge=0.84):
    """A planked hull from waterline to gunwale.

    bands are (low, high, material) as fractions of the height of the side. bow and stern
    are transom widths as a fraction of the beam, 0 for a pointed end. seams are
    (fraction, style) lines: "stitch" for sewn planking, "lap" for clinker overlaps.
    bilge is the waterline beam against the gunwale's: near 1 for a wall-sided hull.
    """
    gunwale, waterline = [], []
    for index in range(stations + 1):
        t = index / stations * 2 - 1  # stern -1, bow +1
        fullness = max(0.0, 1 - abs(t) ** 2.2) ** 0.55
        end = bow if t > 0 else stern
        fullness = max(fullness, end)
        rise = freeboard * (1 + sheer * t * t + (stern_sheer * t * t if t < 0 else 0))
        # Pointed ends rake out above the waterline; a transom stands nearly upright.
        reach = 0.5 if end == 0 else 0.44
        gunwale.append(Vector3(t * length * reach, beam * 0.5 * fullness * flare, rise))
        waterline.append(Vector3(t * length * (0.39 if end == 0 else 0.41), beam * 0.5 * bilge * fullness ** 1.2, 0.0))

    def strip(i, low, high, side):
        a0 = waterline[i].lerp(gunwale[i], low)
        a1 = waterline[i + 1].lerp(gunwale[i + 1], low)
        b1 = waterline[i + 1].lerp(gunwale[i + 1], high)
        b0 = waterline[i].lerp(gunwale[i], high)
        return [Vector3(p.x, side * p.y, p.z) for p in (a0, a1, b1, b0)]

    # Each band of material is laid in strakes about STRAKE high, and each strake in planks PLANK_RUN stations
    # long, their butts staggered from strake to strake. Every plank takes its own shade of the material.
    strakes = []
    for low, high, ramp in bands:
        count = max(1, round((high - low) * freeboard / STRAKE))
        strakes += [(low + (high - low) * s / count, low + (high - low) * (s + 1) / count, ramp) for s in range(count)]
    for side in (-1, 1):
        for i in range(stations):
            for k, (low, high, ramp) in enumerate(strakes):
                quad = strip(i, low, high, side)
                model.face(quad if side == -1 else quad[::-1], plank_tone(ramp, k, (i + k * 2) // PLANK_RUN), "hull")
    # Transoms close square ends across the hull.
    for index, width, facing in ((0, stern, -1), (stations, bow, 1)):
        if width:
            for k, (low, high, ramp) in enumerate(strakes):
                low_point = waterline[index].lerp(gunwale[index], low)
                high_point = waterline[index].lerp(gunwale[index], high)
                quad = [Vector3(low_point.x, -low_point.y, low_point.z), Vector3(low_point),
                        Vector3(high_point), Vector3(high_point.x, -high_point.y, high_point.z)]
                model.face(quad if facing == 1 else quad[::-1], plank_tone(ramp, k, index), "hull")

    styles = {style for _, style in seams}
    stitch, glint, iron = RAMPS["rope"][1], RAMPS["rail"][-1], RAMPS["iron"][2]
    lift = 0.45 / freeboard  # half a unit, as a share of the side's height

    def along(fraction, side, first=1, last=None):
        last = stations if last is None else last
        return [Vector3(p.x, side * p.y, p.z) for p in
                (waterline[i].lerp(gunwale[i], fraction) for i in range(first, last))]

    for side in (-1, 1):
        for k, (low, high, ramp) in enumerate(strakes):
            if k:
                below = strakes[k - 1][2]
                line = along(low, side)
                if "lap" in styles:
                    # A clinker lap: the strake's lower edge stands proud of the one below, dark beneath and lit
                    # along its face, riveted through every half station.
                    model.marks.append((line, side, tuple(max(0, channel - 12) for channel in RAMPS[below][0])))
                    model.marks.append((along(min(1.0, low + lift), side), side, RAMPS[ramp][-2]))
                    for i in range(1, stations):
                        for half in (0.0, 0.5):
                            point = waterline[i].lerp(waterline[i + 1], half).lerp(
                                gunwale[i].lerp(gunwale[i + 1], half), min(1.0, low + lift * 1.8))
                            if (i + half + k * 0.5) % 1 == 0:
                                model.marks.append(([Vector3(point.x, side * point.y, point.z)], side, iron))
                elif "stitch" in styles:
                    model.marks.append((line, side, RAMPS[below][0]))
                    for point in line:
                        model.marks.append(([point + Vector3(0, 0, 0.5)], side, stitch))
                else:
                    model.marks.append((line, side, RAMPS[below][0]))  # a caulked carvel seam
            # The butts where one plank ends against the next.
            for i in range(1, stations):
                if (i + k * 2) % PLANK_RUN == 0:
                    foot, head = (waterline[i].lerp(gunwale[i], fraction) for fraction in (low, high))
                    model.marks.append(([Vector3(foot.x, side * foot.y, foot.z), Vector3(head.x, side * head.y, head.z)],
                                        side, RAMPS[ramp][0]))
        rail = [Vector3(p.x, side * p.y * 0.98, p.z - 0.3) for p in gunwale[2:-2]]
        model.marks.append((rail, side, glint))
    # The deck, laid in boards that taper toward the ends as the hull narrows.
    floor = [Vector3(p.x * 0.92, p.y * 0.80, p.z * 0.40) for p in gunwale]
    for board in range(DECK_BOARDS):
        inner, outer = (-1 + 2 * edge / DECK_BOARDS for edge in (board, board + 1))
        model.face([Vector3(p.x, p.y * inner, p.z) for p in floor] + [Vector3(p.x, p.y * outer, p.z) for p in reversed(floor)],
                   plank_tone("planks", board, board), "floor")
    model.gunwale = gunwale
    model.waterline = waterline
    return Hull(gunwale, waterline)


def post(model, low, high, width, ramp):
    """A straight raked stem or sternpost rising above the gunwale."""
    model.face((low, high, high + (width, 0, 0), low + (width, 0, 0)), ramp, "detail")


def castle(model, x0, x1, deck, height, half_beam, ramp, rail="rail"):
    """A raised fighting platform: walls of planking with a light rail along the top."""
    centre = Vector3((x0 + x1) / 2, 0, deck)
    model.box(centre, (x1 - x0, half_beam * 2, height), ramp, "detail", top_ramp="planks")
    top = deck + height
    for side in (-1, 1):
        model.marks.append(([Vector3(x0, side * half_beam, top - 0.3), Vector3(x1, side * half_beam, top - 0.3)],
                            side, RAMPS[rail][-1]))
        model.marks.append(([Vector3(x0, side * half_beam, deck + 0.4), Vector3(x1, side * half_beam, deck + 0.4)],
                            side, OUTLINE))


def beam_ends(model, shape, xs, fraction, ramp="oak"):
    """The ends of the deck beams, pushed through the planking as on a northern cog."""
    for x in xs:
        index = min(range(len(shape.gunwale)), key=lambda i: abs(shape.gunwale[i].x - x))
        point = shape.waterline[index].lerp(shape.gunwale[index], fraction)
        for side in (-1, 1):
            spot = Vector3(point.x, side * (point.y + 0.4), point.z)
            model.marks.append(([spot, spot + (1.2, 0, 0)], side, RAMPS[ramp][-1]))
            model.marks.append(([spot + (0, 0, -0.9), spot + (1.2, 0, -0.9)], side, OUTLINE))


def stern_rudder(model, foot, height, chord, ramp):
    """A rudder hung on the sternpost, with a tiller reaching inboard."""
    # Only the part above the water shows.
    model.face((foot + (-0.4, 0, -0.6), foot + (-0.6, 0, height), foot + (-0.6 - chord * 0.4, 0, height),
                foot + (-0.4 - chord, 0, -0.6)), ramp, "detail")
    model.steering.append(model.faces[-1:])
    return foot + (-0.8, 0, height)


def steering_oar(model, mount, side, length, ramp="spar"):
    """A steering oar slung over the quarter, its blade trailing in the water."""
    # The loom angles down past the quarter; only the top of the blade shows above the water.
    first = len(model.faces)
    blade = mount + Vector3(-length * 0.75, side * 2.2, -mount.z + 0.2)
    model.face((mount + (0.4, side * 0.4, 0.8), blade + (0, side * 0.2, 0), blade + (0, side * 1.6, 0),
                mount + (0.4, side * 1.4, 0.8)), ramp, "outboard")
    model.box(blade + (0.6, side * 0.8, -0.4), (length * 0.28, 0.7, 1.4), ramp, "outboard")
    model.steering.append(model.faces[first:])


def oars(model, shape, count, x0, x1, reach, ramp="spar", rowers=True):
    """A bank of oars along each side, raked aft and dipping into the water, with the rowers' heads."""
    for index in range(count):
        x = x0 + (x1 - x0) * index / max(1, count - 1)
        port = shape.at(x)
        for side in (-1, 1):
            loom = Vector3(port.x, side * port.y, port.z - 0.4)
            blade = Vector3(x - reach * 0.35, side * (port.y + reach), -0.2)
            model.face((loom, blade, blade + (1.0, 0, 0), loom + (0.7, 0, 0)), ramp, "outboard")
        if rowers:
            model.marks.append(([Vector3(x, 0, port.z + 0.9), Vector3(x, 0, port.z + 1.5)], 0, RAMPS["skin"][2]))


def bowsprit(model, root, length, lift=0.25):
    tip = root + Vector3(length, 0, length * lift)
    model.face((root, tip, tip + (0, 0, 0.8), root + (0, 0, 0.8)), "spar", "detail")
    return tip


# ---------------------------------------------------------------- rigs

def sail_fill(trim, frame, offset=0.0):
    """How full the cloth stands at each point of the sail, against its ordinary belly: a strained sail
    bellies hard and trembles from frame to frame; a luffing one shivers in waves running aft."""
    phase = 2 * pi * frame / FLUTTER_FRAMES + offset
    if trim.luffing:
        return lambda u, v: 0.25 + 0.75 * sin(2 * pi * (u * 1.5 + v * 0.4) + phase)
    if trim.strained:
        return lambda u, v: 1.5 + 0.18 * sin(phase + v * 2)
    # A gust fills the belly first, then travels down and out to the free edge.
    return lambda u, v: 1 + 0.19 * sin(phase - 2.4 * v) + 0.09 * v * sin(2 * phase - 4 * u - 3 * v)


def sail_grid(model, top_start, top_end, bottom_start, bottom_end, belly, cloth, columns=6, rows=7,
              strips="rows", battens=False, bonnet=False):
    """A sail as a grid of panels between its head (top) and foot (bottom), bellied out to leeward.

    Linen ("sail") is sewn from narrow cloths running head to foot, so it is drawn plain with a seam
    between each cloth; matting and junk cloth alternate their strips. bonnet laces a bonnet along the
    foot of a square course, the extra strip a northern ship added in light airs."""
    grid = [[None] * (columns + 1) for _ in range(rows + 1)]
    trim, frame = _drawing
    offset = model.rig.pivot.x * 0.11 + top_end.z * 0.045
    fill = sail_fill(trim, frame, offset)
    # Less loose cloth between reef points. Battened matting flexes much less than linen.
    fullness = (0.4 + 0.6 * trim.spread) * (0.78 if trim.bowlines else 1)
    phase = 2 * pi * frame / FLUTTER_FRAMES + offset
    ripple = min(0.85, belly.length() * 0.21) * trim.spread
    for row in range(rows + 1):
        v = row / rows
        for column in range(columns + 1):
            u = column / columns
            point = top_start.lerp(top_end, u).lerp(bottom_start.lerp(bottom_end, u), v)
            span = 4 * u * (1 - u)
            # Pin the head to the spar and both corners to the sheets.
            depth = span * v * (2.35 - 1.7 * v) * fullness * fill(u, v)
            if not battens:
                point.z += ripple * span * v ** 3 * (0.7 + sin(phase - 4 * u))
            grid[row][column] = point + belly * depth
    linen = cloth == "sail"
    for row in range(rows):
        for column in range(columns):
            # Alternate panels read as woven strips of matting.
            stripe = row if strips == "rows" else column
            ramp = cloth if linen or stripe % 2 == 0 else f"{cloth}_seam"
            model.face((grid[row][column], grid[row][column + 1], grid[row + 1][column + 1], grid[row + 1][column]),
                       ramp, "sail")

    def at(u, v):
        r, c = min(rows - 1e-6, v * rows), min(columns - 1e-6, u * columns)
        r0, c0 = int(r), int(c)
        top = grid[r0][c0].lerp(grid[r0][c0 + 1], c - c0)
        return top.lerp(grid[r0 + 1][c0].lerp(grid[r0 + 1][c0 + 1], c - c0), r - r0)

    if (trim.bowlines or trim.hauling) and not trim.dismasted and model.lead is None and model.gunwale:
        # A bridle on the weather leech of a square sail, or the sheet of a fore-and-aft sail.
        if top_start == bottom_start or battens:
            lead = bottom_end
            block = model.gunwale[2]
        elif not trim.bowlines:
            # Gather the clew toward the yard while taking in a reef.
            lead = bottom_start
            block = model.gunwale[len(model.gunwale) // 2]
        else:
            block = model.gunwale[-3]
            edge = 0 if belly.y >= 0 else 1
            lead = at(edge, 0.68) + Vector3(1.6, 0, -0.5)
            model.trims.append(((at(edge, 0.48), lead, at(edge, 0.88)), RAMPS["rope"][0], model.rig))
        model.lead = Vector3(block.x, block.y if lead.y > 0 else -block.y, block.z + 0.4)
        model.lines.append((lead, model.lead, model.rig))
    if linen:
        seam = RAMPS["sail_seam"][2]
        for line in range(1, columns):
            model.trims.append(([at(line / columns, row / rows) for row in range(rows + 1)], seam, model.rig))
    if bonnet and rows >= 3:
        lacing = columns * 4
        model.trims.append(([at(column / columns, 0.8) for column in range(columns + 1)], RAMPS["sail_seam"][0],
                            model.rig))
        model.trims.append(([at(step / lacing, 0.8 + (0.025 if step % 2 else -0.025)) for step in range(lacing + 1)],
                            RAMPS["rope"][0], model.rig))
    # A darker hem round the edges, as a pixel artist shades a sail; battens cross a junk's sail.
    hem = RAMPS[f"{cloth}_seam"][0]
    model.trims.append(([grid[rows][column] for column in range(columns + 1)], hem, model.rig))
    model.trims.append(([grid[row][columns] for row in range(rows + 1)], hem, model.rig))
    model.trims.append(([grid[row][0] for row in range(rows + 1)], hem, model.rig))
    if battens:
        for row in range(1, rows):
            model.trims.append(([grid[row][column] for column in range(columns + 1)], RAMPS["spar"][0], model.rig))
    return grid


def pennant(model, head, wind_angle, length):
    # Wind angle is measured from the bow toward starboard, in the direction the air moves.
    stream = Vector3(cos(radians(wind_angle)), sin(radians(wind_angle)), 0)
    root = head + Vector3(0, 0, 0.6)
    tip = root + stream * length + Vector3(0, 0, 0.8)
    model.face((root, root + Vector3(0, 0, 2.6), root + stream * (length * 0.5) + Vector3(0, 0, 2.0), tip),
               "pennant", "pennant")


def off_wind(wind_angle):
    """The wind's direction relative to the stern: 0 dead astern, ±180 dead ahead."""
    return (wind_angle + 180) % 360 - 180


def brace_for(wind_angle):
    """How far a square yard is braced round from square, in degrees, to catch the wind."""
    # The sail faces halfway between the bow and the wind; the shrouds stop the yard near 55 degrees.
    angle = off_wind(wind_angle)
    # Bring the yard square as she goes through the eye of the wind.
    return max(-55.0, min(55.0, angle / 2)) * min(1, (180 - abs(angle)) / 30)


def swing_for(wind_angle):
    """How far a fore-and-aft sail swings out from the centreline, to leeward."""
    away = abs(off_wind(wind_angle))
    swing = 52 * (1 - away / 180) + 8
    # Carry the yard through the centreline over several wind steps on either tack.
    swing *= min(1, away / 30, (180 - away) / 15)
    return swing if off_wind(wind_angle) >= 0 else -swing


def mast(model, x, deck, height, rake=0.0, width=0.9):
    head = Vector3(x + height * rake, 0, height)
    model.face(((x, 0, deck), head, head + (width, 0, 0), (x + width, 0, deck)), "spar", "mast")
    model.masts.append((Vector3(x, 0, deck), head))
    return head


def furl(model, a, b, cloth, drop=1.6):
    """Sail gathered up and lashed along a yard from a to b: a fat roll of cloth under the spar."""
    down = Vector3(0, 0, drop)
    model.face((a, b, b - down, a - down), f"{cloth}_seam", "yard")
    # Gaskets: the ties that hold the roll, every few feet along it.
    for step in range(1, 5):
        tie = a.lerp(b, step / 5)
        model.trims.append(((tie + Vector3(0, 0, 0.2), tie - down), RAMPS["rope"][0], model.rig))


def jury_rig(model, x, deck, height, wind_angle, cloth):
    """What is left when the mast has gone by the board: a splintered stump, and a scrap of sail on a
    spar lashed to it. Returns (head, clew a, clew b, rig), as square_rig does."""
    stump = deck + (height - deck) * 0.34
    head = mast(model, x, deck, stump)
    # The break: a jagged spike of the mast left standing.
    model.face(((x, 0, stump), (x + 0.35, 0, stump + 2.2), (x + 0.6, 0, stump + 0.6), (x + 0.9, 0, stump)),
               "spar", "mast")
    brace = radians(brace_for(wind_angle))
    across = Vector3(-sin(brace), cos(brace), 0)
    facing = Vector3(cos(brace), sin(brace), 0)
    model.rig = Rig((x, 0, deck), across)
    half = max(2.0, (height - deck) * 0.13)
    yard = Vector3(x + 0.6, 0, stump - 0.6)
    foot = Vector3(x + 0.6, 0, deck + (stump - deck) * 0.3)
    yard_a, yard_b = yard - across * half, yard + across * half
    foot_a, foot_b = foot - across * half * 1.1, foot + across * half * 1.1
    sail_grid(model, yard_a, yard_b, foot_a, foot_b, facing * half * 0.3, cloth, columns=3, rows=2)
    model.face((yard_a, yard_b, yard_b + (0, 0, 0.7), yard_a + (0, 0, 0.7)), "spar", "yard")
    rig, model.rig = model.rig, None
    return head, foot_a, foot_b, rig


def emblem_cross(model, centre, across, size, color=(176, 40, 30)):
    """A red cross painted on a sail, as on Portuguese and Spanish sails of the 15th century."""
    up = Vector3(0, 0, 1)
    model.trims.append(((centre - up * size, centre + up * size), color, model.rig))
    model.trims.append(((centre - up * size + Vector3(0, 0, 0.6), centre + up * size + Vector3(0, 0, 0.6)), color,
                        model.rig))
    model.trims.append(((centre - across * size * 0.8, centre + across * size * 0.8), color, model.rig))
    model.trims.append(((centre - across * size * 0.8 + Vector3(0, 0, -0.6),
                         centre + across * size * 0.8 + Vector3(0, 0, -0.6)), color, model.rig))


def square_rig(model, x, deck, height, yard_z, foot_z, yard_half, foot_half, wind_angle, cloth, rows=None,
               topsail=None, cross=False, flag=True, bonnet=True):
    """A pole mast with a square sail on a yard, braced round to the wind.

    topsail is (yard_z, foot_z, yard_half, foot_half) for a second, smaller sail above, set over a top
    (the fighting platform at the masthead). cross paints a red cross on the course. bonnet laces a bonnet
    to the foot of a linen course at full sail: shortening sail, it is the first thing taken off.
    """
    trim = _drawing[0]
    if trim.dismasted:
        return jury_rig(model, x, deck, height, wind_angle, cloth)
    brace = radians(brace_for(wind_angle))
    across = Vector3(-sin(brace), cos(brace), 0)  # along the yard
    facing = Vector3(cos(brace), sin(brace), 0)  # the way the wind pushes the sail
    model.rig = Rig((x, 0, deck), across)
    head = mast(model, x, deck, height)
    yard = Vector3(x + 0.6, 0, yard_z)
    yard_a, yard_b = yard - across * yard_half, yard + across * yard_half
    # Reefed, the foot of the sail is gathered up toward the yard and tied in; furled, all of it.
    spread = trim.spread
    full_rows = rows or max(3, round((yard_z - foot_z) / 3))
    foot_z = yard_z - (yard_z - foot_z) * max(spread, 0.08)
    foot_half = yard_half + (foot_half - yard_half) * spread
    foot = Vector3(x + 0.6, 0, foot_z)
    foot_a, foot_b = foot - across * foot_half, foot + across * foot_half
    if spread > 0:
        sail_grid(model, yard_a, yard_b, foot_a, foot_b, facing * foot_half * 0.3, cloth,
                  rows=max(2, round(full_rows * spread)), bonnet=bonnet and spread >= 1)
        if spread < 1:
            furl(model, yard_a, yard_b, cloth, drop=0.55 + 1.3 * (1 - trim.spread))
    else:
        furl(model, yard_a, yard_b, cloth)
    if cross and spread >= 0.75:
        emblem_cross(model, yard.lerp(foot, 0.48) + facing * foot_half * 0.25, across, (yard_z - foot_z) * 0.26)

    def yard_spar(a, b, half):
        ends = across * (half * 0.12)
        model.face((a - ends, b + ends, b + ends + (0, 0, 0.9), a - ends + (0, 0, 0.9)), "spar", "yard")
        model.trims.append(((a - ends + (0, 0, 0.5), b + ends + (0, 0, 0.5)), RAMPS["spar"][0], model.rig))

    yard_spar(yard_a, yard_b, yard_half)
    if topsail:
        top_yard, top_foot, top_half, top_foot_half = topsail
        model.box((x + 0.4, 0, top_foot - 2.2), (3.4, 3.4, 2.2), "spar", "mast")
        upper, lower = Vector3(x + 0.6, 0, top_yard), Vector3(x + 0.6, 0, top_foot)
        if spread > 0.5:  # the topsail is the first taken in
            upper_spread = min(1.0, (spread - 0.5) * 4)
            lower = upper.lerp(lower, upper_spread)
            top_foot_half = top_half + (top_foot_half - top_half) * upper_spread
            sail_grid(model, upper - across * top_half, upper + across * top_half, lower - across * top_foot_half,
                      lower + across * top_foot_half, facing * top_foot_half * 0.3, cloth, columns=4,
                      rows=max(2, round((top_yard - top_foot) / 3)))
        else:
            furl(model, upper - across * top_half, upper + across * top_half, cloth, drop=1.2)
        yard_spar(upper - across * top_half, upper + across * top_half, top_half)
    if flag:
        pennant(model, head, wind_angle, yard_half * 0.7)
    rig, model.rig = model.rig, None
    return head, foot_a, foot_b, rig


def lateen_rig(model, x, deck, height, yard_length, wind_angle, cloth, rake=0.12, tack_drop=0.1, flag=True,
               cross=False):
    """A Mediterranean lateen: a long raked yard with a triangular sail, its tack down by the bow."""
    trim = _drawing[0]
    swing = radians(swing_for(wind_angle))
    if trim.dismasted:
        head, _, clew, rig = jury_rig(model, x, deck, height, wind_angle, cloth)
        return head, clew, 1 if swing >= 0 else -1, rig
    aft = Vector3(-cos(swing), sin(swing), 0)
    pitch = radians(30)
    head = mast(model, x, deck, height, rake)
    model.rig = Rig((x, 0, deck), aft)
    pivot = head - Vector3(0, 0, height * 0.1)
    along = aft * cos(pitch) + Vector3(0, 0, sin(pitch))
    tack = pivot - along * yard_length * 0.42
    tack.z = max(tack.z, deck + height * tack_drop)
    peak = pivot + along * yard_length * 0.58
    clew = tack + aft * yard_length * 0.62
    clew.z = deck + height * 0.14
    leeward = 1 if swing >= 0 else -1
    normal = (peak - tack).cross(clew - tack).normalize()
    belly = normal * (1 if normal.y * leeward > 0 else -1) * yard_length * 0.07
    # The yard is the sail's head; the foot runs from the tack aft to the clew. Reefed, the foot is
    # bundled up toward the yard; furled, the whole sail is lashed along it.
    if trim.spread > 0:
        clew = clew.lerp(tack.lerp(peak, 0.5), (1 - trim.spread) * 0.95)
        sail_grid(model, tack, peak, tack, clew, belly, cloth, columns=7, rows=max(2, round(5 * trim.spread)),
                  strips="columns")
        if trim.spread < 1:
            furl(model, tack, peak, cloth, drop=0.55 + 1.3 * (1 - trim.spread))
    else:
        clew = tack.lerp(peak, 0.5) - Vector3(0, 0, 1.6)
        furl(model, tack, peak, cloth)
    if cross and trim.spread >= 0.75:
        centre = (tack + peak + clew) / 3 + belly * 0.8
        emblem_cross(model, centre, aft, (peak.z - clew.z) * 0.14)
    model.face((tack, peak, peak + (0, 0, 0.9), tack + (0, 0, 0.9)), "spar", "yard")
    model.trims.append(((tack + (0, 0, 0.5), peak + (0, 0, 0.5)), RAMPS["spar"][0], model.rig))
    if flag:
        pennant(model, head, wind_angle, yard_length * 0.2)
    rig, model.rig = model.rig, None
    return head, clew, leeward, rig


def lug_rig(model, x, deck, height, width, foot_z, wind_angle, cloth, battens=6, flag=True):
    """A Chinese battened lug sail: matting stiffened by bamboo battens, most of it abaft the mast."""
    trim = _drawing[0]
    swing = radians(swing_for(wind_angle) * 0.8)
    if trim.dismasted:
        head, _, clew, rig = jury_rig(model, x, deck, height, wind_angle, cloth)
        return head, clew, 1 if swing >= 0 else -1, rig
    aft = Vector3(-cos(swing), sin(swing), 0)
    head = mast(model, x, deck, height)
    model.rig = Rig((x, 0, deck), aft)
    fore, after = -0.22 * width, 0.78 * width
    top_fore = Vector3(x, 0, height * 0.88) + aft * fore
    top_aft = Vector3(x, 0, height * 0.97) + aft * after
    foot_fore = Vector3(x, 0, foot_z) + aft * fore
    foot_aft = Vector3(x, 0, foot_z + 0.6) + aft * (after * 1.04)
    leeward = 1 if swing >= 0 else -1
    belly = Vector3(-aft.y, aft.x, 0) * leeward * width * 0.03
    # A junk reefs by lowering her yard: the battened panels fold down on one another at the foot.
    lowered = Vector3(0, 0, (top_fore.z - foot_fore.z) * (1 - max(trim.spread, 0.12)))
    top_fore, top_aft = top_fore - lowered, top_aft - lowered
    panels = max(1, round(battens * trim.spread)) if trim.spread > 0 else 0
    folded = battens - panels
    if panels:
        sail_grid(model, top_fore, top_aft, foot_fore, foot_aft, belly, cloth, columns=5, rows=panels, battens=True)
    for fold in range(folded):  # the stack of lowered battens
        lift = Vector3(0, 0, 0.5 * fold)
        model.trims.append(((foot_fore + lift, foot_aft + lift), RAMPS["spar"][0], model.rig))
    model.face((top_fore, top_aft, top_aft + (0, 0, 0.8), top_fore + (0, 0, 0.8)), "spar", "yard")
    if flag:
        pennant(model, head, wind_angle, width * 0.35)
    rig, model.rig = model.rig, None
    return head, foot_aft, leeward, rig


# ---------------------------------------------------------------- rendering

def to_world(point, heading):
    h = radians(heading)
    return Vector3(point.x * cos(h) - point.y * sin(h), point.x * sin(h) + point.y * cos(h), point.z)


def rig_turn(rig, heading):
    """Where a rig pivots and how far it turns so its yard swings toward the picture plane."""
    span = to_world(rig.span, heading)
    angle = (atan2(span.y, span.x) + pi / 2) % pi - pi / 2  # the yard's angle off the picture plane
    # Fade the correction at the edge instead of flipping the yard from +54° to -54°.
    return to_world(rig.pivot, heading), -0.5 * sin(2 * angle) * RIG_FACING


def face_viewer(point, turn):
    # Turn the rig as one piece about its mast so the yard stays straight.
    if turn is None:
        return point
    pivot, angle = turn
    offset = Vector2(point.x - pivot.x, point.y - pivot.y).rotate_rad(angle)
    return Vector3(pivot.x + offset.x, pivot.y + offset.y, point.z)


def project(point):
    return Vector2(point.x, point.y * SIN_E - point.z * COS_E)


def depth(points):
    return sum(point.y * COS_E + point.z * SIN_E for point in points) / len(points)


def normal_of(points):
    normal = (points[1] - points[0]).cross(points[2] - points[0])
    return normal.normalize() if normal.length_squared() else Vector3(0, 0, 1)


def shade(points, ramp, two_sided=True, axis=None, dither=True, normal=None):
    """normal: the face's normal_of(), when already worked out."""
    normal = normal_of(points) if normal is None else normal
    if axis is not None:
        # Damp the turn of the bilge along the hull, so a side shades in clean horizontal
        # bands as a pixel artist paints it, with only the ends falling into shadow.
        normal = (normal - axis * normal.dot(axis) * 0.7).normalize()
    if two_sided and normal.dot(TOWARD_CAMERA) < 0:
        normal = -normal
    light = 0.22 + 0.78 * max(0.0, normal.dot(LIGHT))
    if ramp.startswith(("sail", "mat", "junk")):
        # Sunlit cloth glows through, so keep even the shaded side fairly bright.
        light = 0.45 + 0.55 * abs(normal.dot(LIGHT))
    colors = RAMPS[ramp]
    level = min(len(colors) - 1e-6, light * len(colors))
    index = int(level)
    low, high = colors[index], colors[min(len(colors) - 1, index + 1)]
    # Between two steps of the ramp, a checkerboard of both: the dithered gradients of 16-bit art.
    fraction = level - index
    if not dither:
        return (high, high) if fraction > 0.55 else (low, low)
    if fraction < 0.35:
        return low, low
    if fraction > 0.75:
        return high, high
    return low, high


_checkers = {}


def checkerboard(size):
    """Opaque white on every other pixel, transparent between, for merging dithered pairs."""
    if size not in _checkers:
        board = pygame.Surface(size, pygame.SRCALPHA)
        for y in range(size[1]):
            for x in range(y % 2, size[0], 2):
                board.set_at((x, y), (255, 255, 255, 255))
        _checkers[size] = board
    return _checkers[size]


FLUTTER_FRAMES = 6


def stroke_angle():
    trim, frame = _drawing
    return 2 * pi * frame / FLUTTER_FRAMES if trim.rowing else None


def rig_frame(elapsed, trim, phase=0.0):
    rate = 16 if trim.luffing or trim.strained else 8 if trim.hauling else 5
    if trim.rowing:
        rate = 8 if trim.rowing == 2 else 5
    return int(elapsed * rate + phase * 7) % FLUTTER_FRAMES


def figure_height(detail):
    """How many art pixels tall a standing figure is drawn at this detail."""
    return len(FINE_FIGURES["stand"]) * max(1, int(detail // 2)) if detail >= 2 else len(FIGURES["stand"])


def draw_figure(surfaces, foot, pose, body, headgear, mirror, hidden=None, detail=1):
    """A crew member standing on foot (art pixels). From two art pixels a unit up the figure is the finer one,
    each of its pixels drawn detail // 2 art pixels square."""
    rows = FINE_FIGURES[pose] if detail >= 2 else FIGURES[pose]
    size = max(1, int(detail // 2))
    width = len(rows[0])
    clothing, skin = RAMPS[body], RAMPS["skin"]
    palette = {"H": RAMPS[headgear][1] if headgear else HAIR, "S": skin[2], "s": skin[1],
               "R": clothing[-2], "r": clothing[max(0, len(clothing) - 4)]}
    left = int(foot.x) - width * size // 2
    top = int(foot.y) - len(rows) * size + 1
    bounds = hidden.get_size() if hidden else None
    for dy, row in enumerate(rows):
        for dx, key in enumerate(row[::-1] if mirror else row):
            if key == ".":
                continue
            for sy in range(size):
                for sx in range(size):
                    spot = (left + dx * size + sx, top + dy * size + sy)
                    if hidden and 0 <= spot[0] < bounds[0] and 0 <= spot[1] < bounds[1] and hidden.get_at(spot):
                        continue
                    for surface in surfaces:
                        surface.set_at(spot, palette[key])


def render(model, heading, frame=0, heel=0.0, fall=0.0, rig_only=False, detail=DETAIL):
    """The model's image at this heading, and where its origin falls in it, in screen pixels.

    heel lays her over (degrees, positive to starboard). fall lays the masts and rig over further, about
    the deck, as when the mast goes by the board; with rig_only, only the masts and rig are drawn, in an
    image the same size as the whole ship's, to be laid over a dismasted hull. detail is art pixels a unit:
    below PIXEL the image is enlarged to PIXEL screen pixels a unit, at or above it shown as drawn."""
    turns = {}

    def turn_for(rig):
        if rig is None or fall:
            return None
        if rig not in turns:
            turns[rig] = rig_turn(rig, heading)
        return turns[rig]

    deck = model.masts[0][0].z if model.masts else 0.0

    ch, sh = cos(radians(heading)), sin(radians(heading))
    hc, hs = cos(radians(heel)), sin(radians(heel))

    def place(point, rigged=False, turn=None):
        # The rig is laid over (falling) in her own frame, turned toward the viewer about its mast, and
        # then the whole ship heels, so a turned rig stays on its mast.
        if rigged and fall:
            point = roll(point, fall, deck)
        world = Vector3(point.x * ch - point.y * sh, point.x * sh + point.y * ch, point.z)
        if turn is not None:
            world = face_viewer(world, turn)
        if not heel:
            return world
        # Heeling is a roll about her own fore-and-aft line: back into her frame, roll, and out again.
        along, across = world.x * ch + world.y * sh, world.y * ch - world.x * sh
        across, up = across * hc + world.z * hs, world.z * hc - across * hs
        return Vector3(along * ch - across * sh, along * sh + across * ch, up)

    axis = to_world(Vector3(1, 0, 0), heading)
    # The pennant's free end lifts and falls through a few frames, so flags flutter on the chart.
    wave = [0.0, 0.0, 0.9 * sin(2 * pi * frame / FLUTTER_FRAMES), 1.2 * sin(2 * pi * frame / FLUTTER_FRAMES + 2.0)]
    facing = cos(radians(heading))  # how squarely the starboard side faces the viewer
    # Every point to place, in runs of (points, rigged, turn): the faces, the lines' two ends, the marks on
    # the side facing the viewer, the trims and the crew's feet. They are placed all at once (place_all).
    runs = []
    for points, ramp, layer, rig in model.faces:
        if layer == "pennant":
            points = [point + Vector3(0, 0, lift) for point, lift in zip(points, wave)]
        runs.append((points, layer in RIG_LAYERS or layer == "mast", turn_for(rig)))
    for start, end, rig in model.lines:
        runs.append(((start,), False, turn_for(rig)))
        runs.append(((end,), False, None))
    shown_marks = [(points, color) for points, side, color in model.marks if side == 0 or side * facing > 0.15]
    runs += [(points, False, None) for points, _ in shown_marks]
    runs += [(points, True, turn_for(rig)) for points, _, rig in model.trims]
    runs.append(([foot for foot, *_ in model.figures], False, None))
    placed, counts, x, y, z = place_all(runs, place, heading, heel, fall)
    starts = numpy.cumsum([0] + counts).tolist()
    faces = [(placed[index], ramp, layer) for index, (_, ramp, layer, _) in enumerate(model.faces)]
    at = len(model.faces)
    line_runs = [(placed[at + index * 2], placed[at + index * 2 + 1]) for index in range(len(model.lines))]
    at += len(model.lines) * 2
    marks = [(placed[at + index], color) for index, (_, color) in enumerate(shown_marks)]
    at += len(shown_marks)
    trims = [(placed[at + index], color) for index, (_, color, _) in enumerate(model.trims)]
    feet = placed[-1]

    lift_y, lift_z = SIN_E * detail, COS_E * detail

    def flat(point):
        return Vector2(point.x * detail, point.y * lift_y - point.z * lift_z)

    # Every point on the picture plane (flat(), all at once). The bounds take every face's outline, and room
    # over each figure's head.
    fx, fy = x * detail, y * lift_y - z * lift_z
    shown, last = starts[len(model.faces)], starts[-2]
    xs = numpy.concatenate((fx[:shown], fx[last:]))
    ys = numpy.concatenate((fy[:shown], fy[last:] + float(-figure_height(detail) - 2)))
    left = float(xs.min()) - 4
    top = float(ys.min()) - 4
    width = int(float(xs.max()) - left) + 6
    height = int(float(ys.max()) - top) + 6
    offset = Vector2(-left, -top)
    # Each run's outline in the image, by the id of its placed points: the faces' for the fill, the rest's
    # for strokes.
    sx, sy = (fx + offset.x).tolist(), (fy + offset.y).tolist()
    screen = {id(run): list(zip(sx[begin:end], sy[begin:end])) for run, begin, end in zip(placed, starts, starts[1:])}
    # How deep each run lies (depth()), and each face's normal (normal_of()), worked out alike at once.
    terms = (y * COS_E + z * SIN_E).tolist()
    depths = {id(run): sum(terms[begin:end]) / (end - begin)
              for run, begin, end in zip(placed[:len(model.faces)], starts, starts[1:])}
    normals = face_normals(faces, starts, x, y, z)
    line_ends = [(screen[id(start)], screen[id(end)]) for start, end in line_runs]
    # Everything is painted twice, once in each colour of a dithered pair, then merged through a checkerboard.
    body = pygame.Surface((width, height), pygame.SRCALPHA)
    alternate = pygame.Surface((width, height), pygame.SRCALPHA)

    def fill(points, colors):
        outline = screen[id(points)]
        pygame.draw.polygon(body, colors[0], outline)
        pygame.draw.polygon(alternate, colors[1], outline)

    dot = max(1, int(detail // 2))

    def stroke(outline, color, width=1):
        """A line along an outline in the image (screen's), or a dot where it is a single point."""
        for surface in (body, alternate):
            if len(outline) == 1:
                spot = outline[0]
                if dot == 1:
                    surface.set_at((int(spot[0]), int(spot[1])), color)
                else:
                    surface.fill(color, (int(spot[0]), int(spot[1]), dot, dot))
            else:
                pygame.draw.lines(surface, color, False, outline, width)

    def shaded(points, ramp, **how):
        return shade(points, ramp, normal=normals[id(points)], **how)

    def deep(face):
        return depths[id(face[0])]

    hem = max(1, round(detail * 0.6))  # sail hems, battens and painted crosses
    rope = max(1, int(detail // 4))
    blow = max(1, int(PIXEL // detail))

    def finished(image):
        if blow == 1:
            return image, offset
        return pygame.transform.scale(image, (width * blow, height * blow)), offset * blow

    if rig_only:
        for points, ramp, layer in sorted((face for face in faces if face[2] in RIG_LAYERS or face[2] == "mast"),
                                          key=deep):
            fill(points, shaded(points, ramp, dither=layer == "sail"))
        for points, color in trims:
            stroke(screen[id(points)], color, hem)
        return finished(outlined(body, alternate, width, height))

    hull_faces = sorted((face for face in faces if face[2] == "hull"), key=deep)
    # Outboard fittings on the far side hide behind the hull; those on the near side hang in front of it.
    outboard = sorted((face for face in faces if face[2] == "outboard"), key=deep)
    near = [face for face in outboard if sum(point.y for point in face[0]) > 0]
    far = [face for face in outboard if sum(point.y for point in face[0]) <= 0]
    for points, ramp, _ in far:
        fill(points, shaded(points, ramp, dither=False))
    # Back-facing planks are the inside of the far wall, seen over the near gunwale.
    for points, ramp, _ in hull_faces:
        if normals[id(points)].dot(TOWARD_CAMERA) <= 0:
            fill(points, shaded(points, inside_of(ramp), axis=axis))
    standing = [(layer != "floor", depths[id(points)], "face", (points, ramp, layer))
                for points, ramp, layer in faces if layer in STANDING_LAYERS]
    mirror = cos(radians(heading)) < 0  # figures face the bow
    # Crew on the far side of the masts stand behind the sails; those on the near side are drawn
    # after the rig, in front of it, but still hidden where the near side of the hull covers them.
    in_front = []
    for world, (_, pose, clothing, headgear) in zip(feet, model.figures):
        if world.y > -1.0:
            in_front.append((depth([world]), world, pose, clothing, headgear))
        else:
            standing.append((True, depth([world]) + 0.5, "figure", (world, pose, clothing, headgear)))
    # Dithering suits broad hulls and sails; figures and cargo stay in flat colour.
    for _, _, kind, item in sorted(standing, key=lambda entry: entry[:2]):
        if kind == "face":
            points, ramp, layer = item
            fill(points, shaded(points, ramp, dither=layer == "floor"))
        else:
            world, pose, clothing, headgear = item
            draw_figure((body, alternate), flat(world) + offset, pose, clothing, headgear, mirror, detail=detail)
    cover = pygame.Surface((width, height), pygame.SRCALPHA)
    for points, ramp, _ in hull_faces:
        if normals[id(points)].dot(TOWARD_CAMERA) > 0:
            fill(points, shaded(points, ramp, two_sided=False, axis=axis))
            pygame.draw.polygon(cover, (255, 255, 255), screen[id(points)])
    for points, color in marks:
        stroke(screen[id(points)], color)
    for points, ramp, _ in near:
        fill(points, shaded(points, ramp, dither=False))
    for start, end in line_ends:
        stroke(start + end, RAMPS["rope"][0], rope)
    if model.lead is not None:
        block = flat(place(model.lead)) + offset
        for world, (_, pose, _, _) in zip(feet, model.figures):
            if pose in ("haul", "pull", "brace"):
                grip = {"haul": 15, "pull": 12, "brace": 9}[pose]
                reach = Vector2(-3 if mirror else 3, -grip) * max(1, int(detail // 2))
                hand = flat(world) + offset + (reach if detail >= 2 else reach * 0.5)
                stroke([block, hand], OUTLINE, rope + 2)
                stroke([block, hand], (227, 188, 118), rope)
    rig_faces = sorted((face for face in faces if face[2] in RIG_LAYERS), key=deep)
    for points, ramp, layer in rig_faces:
        fill(points, shaded(points, ramp, dither=layer == "sail"))
    for points, color in trims:
        stroke(screen[id(points)], color, hem)
    hull_cover = pygame.mask.from_surface(cover, 60)
    for _, world, pose, clothing, headgear in sorted(in_front, key=lambda entry: entry[0]):
        draw_figure((body, alternate), flat(world) + offset, pose, clothing, headgear, mirror, hull_cover,
                    detail=detail)

    sprite = pygame.Surface((width, height), pygame.SRCALPHA)
    if model.waterline:
        outline = [Vector3(p.x * 1.08, p.y * 1.25 + (0.6 if p.y else 0), 0) for p in model.waterline]
        outline += [Vector3(p.x, -p.y, 0) for p in reversed(outline)]
        pygame.draw.polygon(sprite, FOAM, [flat(to_world(point, heading)) + offset for point in outline])
        # A bright curl of spray where the bow meets the water.
        bow = model.waterline[-1]
        for side in (-1, 1):
            spray = [flat(to_world(Vector3(bow.x + 1.5 - step * 2.2, side * (0.8 + step * 1.3), 0), heading))
                     + offset for step in range(4)]
            pygame.draw.lines(sprite, SPRAY, False, spray)
    sprite.blit(outlined(body, alternate, width, height), (0, 0))
    return finished(sprite)


def face_normals(faces, starts, x, y, z):
    """normal_of() each face, all at once, by the id of its placed points: from the face's first three points,
    by Vector3.cross and normalize's arithmetic step for step (normalize divides by the length)."""
    first = numpy.array(starts[:len(faces)], dtype=int)
    counted = numpy.array([len(points) for points, _, _ in faces], dtype=int)
    whole = first[counted >= 3]
    ax, ay, az = x[whole + 1] - x[whole], y[whole + 1] - y[whole], z[whole + 1] - z[whole]
    bx, by, bz = x[whole + 2] - x[whole], y[whole + 2] - y[whole], z[whole + 2] - z[whole]
    nx, ny, nz = ay * bz - az * by, az * bx - ax * bz, ax * by - ay * bx
    squared = nx * nx + ny * ny + nz * nz
    length = numpy.sqrt(squared)
    flat = squared == 0
    length[flat] = 1.0
    nx, ny, nz = nx / length, ny / length, nz / length
    nx[flat], ny[flat], nz[flat] = 0.0, 0.0, 1.0
    made = iter(map(Vector3, nx.tolist(), ny.tolist(), nz.tolist()))
    return {id(points): next(made) if len(points) >= 3 else None for points, _, _ in faces}


def place_all(runs, place, heading, heel, fall):
    """render's place() for every point of the runs of (points, rigged, turn) at once, in numpy. Returns each
    run's points placed (as lists of Vector3), the runs' lengths, and every placed point's x, y and z as numpy
    columns. The arithmetic is place()'s step for step, so every float comes out the same. A falling rig is
    rare, and placed point by point."""
    counts = [len(points) for points, _, _ in runs]
    if fall:
        placed = [[place(point, rigged, turn) for point in points] for points, rigged, turn in runs]
        array = numpy.array([(point.x, point.y, point.z) for run in placed for point in run], dtype=float)
    else:
        array = numpy.array([(point.x, point.y, point.z) for points, _, _ in runs for point in points], dtype=float)
    array = array.reshape(-1, 3)
    x, y, z = array[:, 0].copy(), array[:, 1].copy(), array[:, 2].copy()
    if not fall:
        ch, sh = cos(radians(heading)), sin(radians(heading))
        x, y = x * ch - y * sh, x * sh + y * ch
        # Each rig turned toward the viewer about its mast (face_viewer), with Vector2.rotate_rad's cosine and
        # sine, taken from a unit vector so turned (pygame turns right angles exactly).
        index = numpy.repeat(numpy.arange(len(runs)), counts)
        turns = {}
        for number, (_, _, turn) in enumerate(runs):
            if turn is not None:
                turns.setdefault(id(turn), (turn, []))[1].append(number)
        for (pivot, angle), numbers in turns.values():
            mask = numpy.isin(index, numbers)
            c, s = Vector2(1, 0).rotate_rad(angle)
            ox, oy = x[mask] - pivot.x, y[mask] - pivot.y
            x[mask], y[mask] = pivot.x + (c * ox - s * oy), pivot.y + (s * ox + c * oy)
        if heel:  # a roll about her own fore-and-aft line
            hc, hs = cos(radians(heel)), sin(radians(heel))
            along, across = x * ch + y * sh, y * ch - x * sh
            across, z = across * hc + z * hs, z * hc - across * hs
            x, y = along * ch - across * sh, along * sh + across * ch
        every = list(map(Vector3, x.tolist(), y.tolist(), z.tolist()))
        placed, start = [], 0
        for count in counts:
            placed.append(every[start:start + count])
            start += count
    return placed, counts, x, y, z


SEL_OUT = (82, 72, 76)  # an edge pixel takes the colour inside it, darkened this far (out of 255)


def outlined(body, alternate, width, height):
    """The two dithered paintings merged through a checkerboard, ringed with an outline one art pixel wide.
    The outline is selective, as pixel artists draw it: each edge pixel a deep shade of the colour it
    borders, so a pale sail is rimmed in dark umber and a pitched hull in black."""
    alternate.blit(checkerboard((width, height)), (0, 0), special_flags=pygame.BLEND_RGBA_MULT)
    body.blit(alternate, (0, 0))
    mask = pygame.mask.from_surface(body, 60)
    ring = pygame.Mask((width, height))
    for step in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ring.draw(mask, step)
    ring.erase(mask, (0, 0))
    dark = body.copy()
    dark.fill((*SEL_OUT, 255), special_flags=pygame.BLEND_RGBA_MULT)
    image = pygame.Surface((width, height), pygame.SRCALPHA)
    for step in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        image.blit(dark, step)
    image.blit(ring.to_surface(setcolor=(255, 255, 255, 255), unsetcolor=(0, 0, 0, 0)), (0, 0),
               special_flags=pygame.BLEND_RGBA_MULT)
    image.blit(body, (0, 0))
    return image


def profile_heading(heading):
    """Pull a heading partway toward due east or due west, as ship artists draw them."""
    heading %= 360
    target = 0.0 if cos(radians(heading)) >= 0 else 180.0
    offset = (heading - target + 180) % 360 - 180
    return target + offset * (1 - PROFILE_PULL)


def drawn_heading(heading):
    """The heading a ship is actually drawn at: pulled toward profile, then snapped to a cached step."""
    return round(profile_heading(heading) / 360 * HEADING_STEPS) % HEADING_STEPS * 360 / HEADING_STEPS


def leeward(heading, wind):
    """Which side is to leeward as the ship is drawn: 1 starboard, -1 port."""
    if not wind.length_squared():
        return 1
    return 1 if sin(radians(degrees(atan2(wind.y, wind.x)) - drawn_heading(heading))) >= 0 else -1


def screen_offset(point, heading):
    """Where a point in a ship's own frame falls on screen, from where her origin is drawn."""
    return project(to_world(Vector3(point), drawn_heading(heading))) * PIXEL


WAKE_DOT = {}
# The wake is painted on the water, so it keeps the chart's coarser pixel grid.
WATER_PIXEL = 3


def wake_dot(alpha):
    if alpha not in WAKE_DOT:
        dot = pygame.Surface((WATER_PIXEL, WATER_PIXEL), pygame.SRCALPHA)
        dot.fill((*SPRAY, alpha))
        WAKE_DOT[alpha] = dot
    return WAKE_DOT[alpha]


# Drawing a ship image takes a few milliseconds, and a turning ship asks for a new one every few
# degrees. At most this many are drawn in one frame; until a missing image's turn comes, the nearest
# one already drawn stands in for it.
RENDERS_PER_FRAME = 1
renders_left = RENDERS_PER_FRAME
# The sidebar's portrait is drawn before the chart, so it can't know whether the chart will draw a ship this
# frame. It waits instead for a frame after one where the chart drew none, but never more than this many
# frames, so a ship turning without pause still has her portrait kept up.
PORTRAIT_PATIENCE = 6
charted = 0  # ship images the chart has drawn this frame
charted_last = 0  # and in the frame before


# Keep the original three full-sail frames per heading and wind. Extra animation frames
# share the bounded cache with reefs and heel angles, evicting the oldest first.
MOST_TRIMMED = 400
MOST_FALLS = 48
MOST_PORTRAITS = 24
PORTRAIT_DETAILS = (5, 4, 3.5, 3, 2.5, 2)  # art pixels a unit a portrait may take, finest first
PORTRAIT_SLACK = 6  # pixels kept spare when guessing her portrait's size from her chart image's

# The nearby images that may stand in for a missing one, nearest first.
STAND_IN_STEPS = sorted(((dh, dw) for dh in range(-3, 4) for dw in range(-3, 4)), key=lambda d: abs(d[0]) + abs(d[1]))


def next_frame():
    """A new frame: ship images may be drawn again (main.py calls this once a frame)."""
    global renders_left, charted, charted_last
    renders_left = RENDERS_PER_FRAME
    charted_last, charted = charted, 0


class ShipArt:
    """Builds and caches the image for each heading, apparent wind and pennant frame,
    and draws the vessel afloat: rising and falling on the swell, with a wake when under way."""

    def __init__(self, builder):
        self.builder = builder
        self.cache = {}
        self.flown = {}  # images recoloured to a nation's pennant, by (plain image's id, nation key)
        self.falls = {}  # the rig going by the board, by (heading, wind, trim, angle) steps
        self.trims = {FULL_SAIL}  # every trim drawn so far, for stand-ins
        self.trimmed = deque()  # the cache keys of images in other trims than full sail, oldest first
        self.portraits = {}  # her picture drawn finer, by (heading, wind, frame, trim, room)
        self.portrait_details = {}  # the detail her portrait takes in each room
        self.portrait_shown = {}  # the key of the portrait last shown in each room
        self.portrait_waited = {}  # frames a new portrait in each room has waited for a quiet frame
        shape = builder(0.0)
        self.stern = -min(point.x for point in shape.waterline) if shape.waterline else 8.0
        self.beam = max(abs(point.y) for point in shape.waterline) if shape.waterline else 4.0
        self.bow = max(point.x for point in shape.waterline) if shape.waterline else 8.0
        # Her tallest mast: where it is stepped, and how high it stands above the deck.
        foot, head = max(shape.masts, key=lambda mast: mast[1].z) if shape.masts else (Vector3(), Vector3(0, 0, 12))
        self.mast, self.mast_height = foot, head.z - foot.z
        self.cloth = next((ramp for _, ramp, layer, _ in shape.faces if layer == "sail"), "sail").removesuffix("_seam")

    def steps(self, heading, wind):
        """The cached heading step, the heading drawn, and the wind's step off the bow."""
        heading_step = round(profile_heading(heading) / 360 * HEADING_STEPS) % HEADING_STEPS
        snapped = heading_step * 360 / HEADING_STEPS
        relative = (degrees(atan2(wind.y, wind.x)) - snapped) if wind.length_squared() else 180.0
        return heading_step, snapped, round(relative / 360 * WIND_STEPS) % WIND_STEPS

    def build(self, wind_step, trim, frame):
        with trimmed(trim, frame):
            return self.builder(wind_step * 360 / WIND_STEPS)

    @staticmethod
    def heel(trim, wind_step):
        """Her heel in degrees, to leeward of the wind's step off the bow."""
        return trim.heel * (1 if sin(2 * pi * wind_step / WIND_STEPS) >= 0 else -1)

    def sprite(self, heading, wind, frame=0, flag=None, trim=FULL_SAIL):
        """flag: a nation's key, to fly its colours at the masthead instead of the plain red pennant.
        trim: how her rig is set (FULL_SAIL for every ship but yours)."""
        if flag:
            image, anchor = self.sprite(heading, wind, frame, trim=trim)
            key = id(image), flag
            if key not in self.flown:
                self.flown[key] = self.colours(image, flag)
            return self.flown[key], anchor
        heading_step, snapped, wind_step = self.steps(heading, wind)
        key = heading_step, wind_step, frame % FLUTTER_FRAMES, trim
        image = self.cache.get(key)
        if image is None:
            image = self.stand_in(key)
        if image is None:
            global renders_left, charted
            renders_left -= 1
            charted += 1
            self.trims.add(trim)
            image = self.cache[key] = render(self.build(wind_step, trim, frame % FLUTTER_FRAMES), snapped,
                                             frame % FLUTTER_FRAMES, heel=self.heel(trim, wind_step))
            if trim != FULL_SAIL or key[2] >= FLUTTER_FRAMES // 2:
                self.trimmed.append(key)
                while len(self.trimmed) > MOST_TRIMMED:
                    self.forget(self.trimmed.popleft())
        return image

    def portrait(self, heading, wind, trim=FULL_SAIL, frame=0, flag=None, room=(400, 260)):
        """Her picture drawn finer than on the chart, to be shown pixel for pixel: the sidebar's picture of your
        ship, and the yard's of a ship for sale. It takes the finest of PORTRAIT_DETAILS at which she fits room
        (width, height) under full sail. A new one takes this frame's drawing; when that is spent the last one
        shown in this room stands in, unless there is none yet."""
        room = tuple(room)
        heading_step, snapped, wind_step = self.steps(heading, wind)
        if room not in self.portrait_details:
            # Her size grows with the detail, so one drawing at the chart's tells how fine she fits.
            size = render(self.build(WIND_STEPS // 4, FULL_SAIL, 0), snapped)[0].get_size()
            self.portrait_details[room] = next(
                (detail for detail in PORTRAIT_DETAILS
                 if all(side * detail / DETAIL + PORTRAIT_SLACK <= most for side, most in zip(size, room))),
                PORTRAIT_DETAILS[-1])
        key = heading_step, wind_step, frame % FLUTTER_FRAMES, trim, room
        global renders_left
        if key not in self.portraits and self.portrait_shown.get(room) in self.portraits:
            # This frame's drawing is spent, or the chart is busy drawing ships: the last one shown stands in.
            busy = charted_last and self.portrait_waited.get(room, 0) < PORTRAIT_PATIENCE
            if renders_left <= 0 or busy:
                self.portrait_waited[room] = self.portrait_waited.get(room, 0) + 1
                key = self.portrait_shown[room]
        if key not in self.portraits:
            renders_left -= 1
            self.portrait_waited[room] = 0
            while len(self.portraits) >= MOST_PORTRAITS:  # let the oldest go
                image, _ = self.portraits.pop(next(iter(self.portraits)))
                for flown in [flown for flown in self.flown if flown[0] == id(image)]:
                    del self.flown[flown]
            self.portraits[key] = render(self.build(wind_step, trim, frame % FLUTTER_FRAMES), snapped,
                                         frame % FLUTTER_FRAMES, heel=self.heel(trim, wind_step),
                                         detail=self.portrait_details[room])
        self.portrait_shown[room] = key
        image, anchor = self.portraits[key]
        if flag:
            if (id(image), flag) not in self.flown:
                self.flown[id(image), flag] = self.colours(image, flag)
            image = self.flown[id(image), flag]
        return image, anchor

    def forget(self, key):
        """Let a cached image go, with its recolourings (keyed by the image's id, which may be reused)."""
        image = self.cache.pop(key, None)
        if image is not None:
            for flown in [flown for flown in self.flown if flown[0] == id(image[0])]:
                del self.flown[flown]

    def falling(self, heading, wind, trim, angle):
        """Her masts and rig alone, laid over angle degrees to leeward about the deck, as the mast goes by
        the board: drawn at once whatever the frame's budget, since it is wanted only for a moment."""
        heading_step, snapped, wind_step = self.steps(heading, wind)
        key = heading_step, wind_step, trim, angle
        if key not in self.falls:
            if len(self.falls) >= MOST_FALLS:
                self.falls.clear()
            lean = self.heel(trim, wind_step)
            side = 1 if lean > 0 or (not lean and sin(2 * pi * wind_step / WIND_STEPS) >= 0) else -1
            self.falls[key] = render(self.build(wind_step, trim, 0), snapped, heel=lean, fall=angle * side,
                                     rig_only=True)
        return self.falls[key]

    @staticmethod
    def bob(elapsed, phase):
        """The rise and fall on the swell, in whole art pixels so the hull stays crisp."""
        return round(sin(elapsed * 1.7 + phase * 2.3)) * PIXEL

    @staticmethod
    def colours(image, flag):
        """The image with its pennant in a nation's colours. The pennant is painted in its ramp's exact
        shades, undithered, so swapping those three colours swaps the pennant and nothing else."""
        from nations import NATIONS, pennant
        recoloured = image.copy()
        pixels = pygame.PixelArray(recoloured)
        for plain, flown in zip(RAMPS["pennant"], pennant(NATIONS[flag])):
            pixels.replace(plain, flown)
        del pixels
        return recoloured

    def stand_in(self, key):
        """When this frame's drawing is spent, the nearest image already drawn: the same heading and wind
        in another pennant frame, else the nearest wind, else the nearest heading. None when there is
        budget left, or nothing near enough."""
        if renders_left > 0:
            return None
        heading_step, wind_step, frame, trim = key
        # The same trim first, then any other drawn: a sail being reefed may show its last setting a moment.
        for shown in [trim] + [other for other in self.trims if other != trim]:
            # Turning moves both steps at once, since the wind is reckoned from the bow.
            for dh, dw in STAND_IN_STEPS:
                near = (heading_step + dh) % HEADING_STEPS, (wind_step + dw) % WIND_STEPS
                for other in range(FLUTTER_FRAMES):
                    if (*near, other, shown) in self.cache:
                        return self.cache[(*near, other, shown)]
        return None

    def draw_wake(self, surface, point, heading, way, elapsed):
        """Foam trailing from the stern in a widening V, with churned water between, flowing aft."""
        drawn = radians(round(profile_heading(heading) / 360 * HEADING_STEPS) * 360 / HEADING_STEPS)
        back = Vector2(-cos(drawn), -sin(drawn) * SIN_E)
        across = Vector2(-sin(drawn), cos(drawn) * SIN_E)
        length = 12 + 30 * way
        flow = (elapsed * (5 + 9 * way)) % 2
        steps = int(length / 2)

        def dab(spot, alpha):
            if alpha >= 16:
                surface.blit(wake_dot(min(240, alpha) // 16 * 16),
                             (round(spot.x / WATER_PIXEL) * WATER_PIXEL, round(spot.y / WATER_PIXEL) * WATER_PIXEL))

        for step in range(steps):
            distance = self.stern + step * 2 + flow
            fade = (1 - step / steps) ** 1.3
            alpha = int(255 * fade * (0.5 + 0.5 * way))
            spread = self.beam * 0.7 + (distance - self.stern) * 0.34
            for side in (-1, 1):
                arm = Vector2(point) + (back * distance + across * side * spread) * PIXEL
                dab(arm, alpha)
                dab(arm + across * side * WATER_PIXEL, alpha // 2)
            # Churned water straight astern, flickering as it rolls away.
            if (step + int(elapsed * 8)) % 3:
                dab(Vector2(point) + (back * distance + across * ((step * 7) % 3 - 1)) * PIXEL, int(alpha * 0.7))

    def draw(self, surface, point, heading, wind, elapsed=0.0, way=0.0, phase=0.0, flag=None, trim=FULL_SAIL,
             shake=0, motion=None):
        """way is how hard the vessel is moving, 0 at rest to 1 at a good clip; phase keeps ships out of step;
        flag, a nation's key, colours the pennant; trim, how her rig is set; shake, screen pixels she is
        jolted sideways this frame."""
        if way > 0.04:
            self.draw_wake(surface, point, heading, min(1.0, way), elapsed)
        # A shivering or straining sail flaps quicker than a pennant streams.
        frame = rig_frame(elapsed, trim, phase)
        image, anchor = self.sprite(heading, wind, frame, flag, trim)
        bob, pitch = motion if motion is not None else (self.bob(elapsed, phase), 0)
        if pitch:
            centre = (Vector2(image.get_size()) / 2 - anchor).rotate(-pitch)
            image = pygame.transform.rotate(image, pitch)
            anchor = Vector2(image.get_size()) / 2 - centre
        surface.blit(image, (round(point[0] - anchor.x) + shake, round(point[1] - anchor.y) + bob))
