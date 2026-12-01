"""Pixel-art vessels rendered from small 3D models in a fixed three-quarter view.

Each vessel is a list of flat-shaded faces in its own frame: x points to the bow,
y to starboard and z up, measured in art pixels. Sprites are drawn at art
resolution with a short colour ramp per material, outlined, then enlarged with
nearest-neighbour scaling so they share the chart's pixel grid.

Like hand-drawn ship sprites, the rig is shown a little turned toward the
viewer so a sail never vanishes edge-on, and a pennant at the masthead streams
downwind. Sprites are cached by heading and by the wind's angle to the hull,
so each pose is rendered only the first time it appears.
"""
from math import atan2, cos, degrees, pi, radians, sin

import pygame
from pygame import Vector2, Vector3

PIXEL = 3
HEADING_STEPS = 64
WIND_STEPS = 32
# The camera looks north from the south, raised this far above the horizon.
ELEVATION = radians(44)
SIN_E, COS_E = sin(ELEVATION), cos(ELEVATION)
TOWARD_CAMERA = Vector3(0, COS_E, SIN_E)
# Sunlight from the north-west, high in the sky.
LIGHT = Vector3(-0.55, -0.5, 0.75).normalize()
OUTLINE = (24, 16, 14)
FOAM = (198, 228, 222, 130)
# How strongly a sail is turned toward the viewer (0 keeps true geometry).
RIG_FACING = 0.45

RAMPS = {
    "teak": ((52, 29, 21), (84, 48, 31), (116, 70, 42), (148, 95, 56), (178, 124, 74)),
    "teak_inner": ((40, 24, 19), (62, 38, 27), (86, 55, 36), (108, 72, 46)),
    "lime": ((128, 120, 102), (172, 164, 142), (210, 202, 180), (236, 229, 207)),
    "wale": ((34, 20, 16), (52, 31, 22), (70, 44, 30)),
    "rail": ((110, 72, 44), (150, 104, 64), (190, 140, 90), (214, 170, 116)),
    "planks": ((70, 46, 30), (102, 70, 44), (134, 96, 60), (160, 120, 78)),
    "sail": ((150, 132, 104), (190, 174, 140), (222, 208, 174), (240, 230, 202), (252, 247, 228)),
    "sail_seam": ((136, 118, 92), (176, 158, 124), (208, 192, 156), (228, 216, 186), (242, 234, 210)),
    "mat": ((118, 90, 50), (160, 126, 72), (196, 162, 98), (222, 192, 126), (238, 214, 154)),
    "mat_seam": ((100, 76, 42), (140, 108, 60), (176, 142, 84), (204, 172, 110), (224, 196, 136)),
    "log": ((58, 38, 26), (92, 62, 38), (126, 88, 52), (160, 118, 72), (190, 150, 98)),
    "spar": ((60, 38, 24), (96, 64, 38), (134, 94, 56)),
    "bale": ((96, 78, 52), (136, 114, 80), (176, 152, 110), (206, 186, 142)),
    "indigo": ((30, 36, 66), (46, 56, 98), (66, 82, 132), (92, 110, 160)),
    "madder": ((84, 30, 26), (124, 46, 34), (162, 70, 46), (192, 100, 66)),
    "jar": ((92, 50, 32), (136, 78, 48), (176, 112, 70), (204, 146, 98)),
    "skin": ((74, 44, 30), (112, 70, 46), (148, 98, 66)),
    "robe": ((132, 122, 106), (182, 172, 152), (222, 214, 194), (240, 234, 218)),
    "headcloth": ((120, 30, 26), (172, 52, 36), (214, 84, 54)),
    "pennant": ((110, 28, 24), (160, 44, 32), (206, 70, 44)),
    "rope": ((96, 76, 48), (146, 120, 80)),
}
RIG_LAYERS = ("sail", "yard", "pennant")


class Model:
    def __init__(self):
        self.faces = []
        self.lines = []
        self.waterline = []
        self.mast = Vector3()

    def face(self, points, ramp, layer):
        self.faces.append((tuple(Vector3(point) for point in points), ramp, layer))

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
        # An upper half-cylinder, enough for logs, spars and jars seen from above.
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

    def person(self, x, y, z, headcloth="robe", kneeling=False, size=1.0):
        height = (1.8 if kneeling else 2.8) * size
        self.box((x, y, z), (1.5 * size, 1.4 * size, height), "robe", "crew")
        self.box((x, y, z + height), (1.15 * size, 1.15 * size, 1.1 * size), "skin", "crew", top_ramp=headcloth)


def sail_grid(model, top_start, top_end, bottom_start, bottom_end, belly, cloth, columns=6, rows=4):
    grid = [[None] * (columns + 1) for _ in range(rows + 1)]
    for row in range(rows + 1):
        v = row / rows
        for column in range(columns + 1):
            u = column / columns
            point = top_start.lerp(top_end, u).lerp(bottom_start.lerp(bottom_end, u), v)
            grid[row][column] = point + belly * (4 * u * (1 - u)) * (0.35 + v * (1.3 - v))
    for row in range(rows):
        for column in range(columns):
            # Alternate cloth panels read as sewn strips of canvas or matting.
            ramp = cloth if column % 2 == 0 else f"{cloth}_seam"
            model.face((grid[row][column], grid[row][column + 1], grid[row + 1][column + 1], grid[row + 1][column]),
                       ramp, "sail")


def pennant(model, head, wind_angle, length):
    # Wind angle is measured from the bow toward starboard, in the direction the air moves.
    stream = Vector3(cos(radians(wind_angle)), sin(radians(wind_angle)), 0)
    root = head + Vector3(0, 0, 0.6)
    tip = root + stream * length + Vector3(0, 0, 0.8)
    model.face((root, root + Vector3(0, 0, 2.6), root + stream * (length * 0.5) + Vector3(0, 0, 2.0), tip),
               "pennant", "pennant")


def trim_for(wind_angle):
    """Angle of the sail from the centreline, positive swinging it to starboard."""
    off_wind = abs((wind_angle + 180) % 360 - 180)  # 0 running before the wind, 180 into it
    swing = 80 * (1 - off_wind / 180) + 8
    return swing if sin(radians(wind_angle)) >= 0 else -swing


# ---------------------------------------------------------------- the models

def build_dhow(wind_angle):
    """A sewn-plank Red Sea trader with a forward-raked mast and a lateen-settee sail."""
    model = Model()
    length, beam, freeboard = 36, 11, 5.6
    stations = 12
    gunwale, waterline = [], []
    for index in range(stations + 1):
        t = index / stations * 2 - 1  # stern -1, bow +1
        fullness = max(0.0, 1 - abs(t) ** 2.1) ** 0.55
        # Stem and stern rake out above the waterline; the stern also rises.
        rise = freeboard * (1 + 0.22 * t * t + (0.40 * t * t if t < 0 else 0))
        gunwale.append(Vector3(t * length * 0.5, beam * 0.5 * fullness, rise))
        waterline.append(Vector3(t * length * 0.38, beam * 0.42 * fullness ** 1.2, 0.0))
    # Lime-coated bottom, teak planking, a dark wale and a pale capping rail.
    bands = ((0.0, 0.26, "lime"), (0.26, 0.74, "teak"), (0.74, 0.86, "wale"), (0.86, 1.0, "rail"))
    for side in (-1, 1):
        for i in range(stations):
            for low, high, ramp in bands:
                a0 = waterline[i].lerp(gunwale[i], low)
                a1 = waterline[i + 1].lerp(gunwale[i + 1], low)
                b1 = waterline[i + 1].lerp(gunwale[i + 1], high)
                b0 = waterline[i].lerp(gunwale[i], high)
                quad = [Vector3(p.x, side * p.y, p.z) for p in (a0, a1, b1, b0)]
                model.face(quad if side == -1 else quad[::-1], ramp, "hull")
    floor = [Vector3(p.x * 0.92, p.y * 0.80, p.z * 0.40) for p in gunwale]
    model.face(floor + [Vector3(p.x, -p.y, p.z) for p in reversed(floor)], "planks", "floor")
    model.waterline = waterline

    # Cargo amidships: cotton bales, indigo and madder cloth, and water jars.
    for x, y, ramp in ((-4.2, -2.3, "bale"), (-4.2, 2.3, "indigo"), (0.3, -2.1, "madder"), (0.3, 2.2, "bale"),
                       (-8.8, 0.0, "bale")):
        model.box((x, y, 2.1), (4, 3.6, 2.6), ramp, "cargo")
    for x in (7.0, 9.2):
        model.prism((x, -1.8, 2.8), (x, 1.8, 2.8), 1.25, "jar", "cargo")
    # Raised steering deck at the stern with the helmsman, and a hand forward.
    deck = freeboard * 1.32
    model.box((-13.6, 0, deck - 0.8), (5.4, beam * 0.52, 0.8), "planks", "cargo")
    model.person(-14.2, 0.6, deck, headcloth="robe")
    model.person(3.2, -2.9, 2.2, headcloth="indigo")

    # A quarter rudder on the starboard quarter: the sternpost rudder came later.
    quarter = gunwale[2]
    model.face((quarter + (0.4, 0.5, 0.2), quarter + (-6.5, 2.4, -2.4), quarter + (-6.5, 3.4, -2.4),
                quarter + (0.4, 1.5, 0.2)), "spar", "detail")
    model.face((Vector3(length * 0.5, 0, gunwale[-1].z), Vector3(length * 0.5 + 1.4, 0, gunwale[-1].z + 2.6),
                Vector3(length * 0.5 + 0.4, 0, gunwale[-1].z + 2.6), Vector3(length * 0.5 - 0.8, 0, gunwale[-1].z)),
               "spar", "detail")

    # The mast rakes forward, as on Red Sea and Indian Ocean traders.
    mast_x, mast_height, yard_length = 3.6, 31, 40
    foot = Vector3(mast_x, 0, 2)
    head = Vector3(mast_x + mast_height * 0.15, 0, mast_height)
    model.mast = foot
    model.face((foot, head, head + (1.0, 0, 0), foot + (1.0, 0, 0)), "spar", "mast")
    trim = radians(trim_for(wind_angle))
    pitch = radians(26)
    aft = Vector3(-cos(trim) * cos(pitch), sin(trim) * cos(pitch), sin(pitch))
    pivot = head - Vector3(0, 0, 2.5)
    tack = pivot - aft * yard_length * 0.40
    peak = pivot + aft * yard_length * 0.60
    sideways = Vector3(-cos(trim), sin(trim), 0)
    luff = tack - Vector3(0, 0, 6.5)
    clew = luff + sideways * yard_length * 0.62 + Vector3(0, 0, -1.5)
    clew.z = max(clew.z, freeboard * 1.4)
    normal = (peak - tack).cross(luff - tack).normalize()
    # The cloth bellies to leeward, the side the yard swings toward.
    leeward = 1 if trim >= 0 else -1
    belly = normal * (1 if normal.y * leeward > 0 else -1) * 3.2
    sail_grid(model, tack, peak, luff, clew, belly, "sail")
    model.face((tack, peak, peak + (0, 0, 1.0), tack + (0, 0, 1.0)), "spar", "yard")
    pennant(model, head, wind_angle, 10)
    model.lines = [(head, Vector3(-length * 0.47, 0, freeboard * 1.8)),
                   (head, Vector3(length * 0.48, 0, freeboard * 1.3)),
                   (clew, Vector3(-length * 0.30, leeward * beam * 0.45, freeboard * 1.4))]
    return model


def build_raft(wind_angle):
    """Lashed logs with a palm-mat sail, a water jar, and the castaway at the paddle."""
    model = Model()
    length, count, spacing, radius = 23, 6, 2.6, 1.05
    for index in range(count):
        offset = index - (count - 1) / 2
        y = offset * spacing
        stern = -length * 0.5 + abs(offset) * 0.35
        bow = length * 0.5 - abs(offset) ** 1.7 * 0.6
        # Each log is a ridge: a lit north-west face and a shaded far face read as round timber.
        for side in (-1, 1):
            model.face(((stern, y, 1.0), (bow, y, 1.0), (bow, y + side * radius, 0.25), (stern, y + side * radius, 0.25)),
                       "log", "floor")
        model.face(((bow, y - radius, 0.25), (bow, y + radius, 0.25), (bow + 0.5, y, 1.0)), "log", "floor")
    half_width = (count - 1) / 2 * spacing + radius
    for x in (-7.0, 0.0, 7.0):
        model.box((x, 0, 1.0), (1.1, half_width * 2 + 0.8, 0.5), "spar", "cargo")
    model.waterline = [Vector3(x, half_width * f, 0) for x, f in
                       ((-length * 0.5, 0.9), (-length * 0.2, 1.0), (length * 0.2, 1.0), (length * 0.5, 0.55))]

    # Stores lashed amidships: a water jar and a wrapped bundle of food.
    model.box((-2.6, -3.6, 1.0), (2.8, 2.8, 3.2), "jar", "cargo", top_ramp="spar")
    model.box((-2.8, 3.4, 1.0), (3.8, 3.2, 2.2), "bale", "cargo")
    # The castaway kneels aft with a paddle; the red headcloth marks the player.
    model.person(-8.0, 0.4, 1.0, headcloth="headcloth", kneeling=True, size=1.45)
    model.face(((-7.4, 1.4, 3.2), (-13.0, 4.6, 0.1), (-12.5, 5.3, 0.1), (-7.0, 1.9, 3.2)), "spar", "detail")

    mast_x, height = 3.6, 15
    foot, head = Vector3(mast_x, 0, 1.0), Vector3(mast_x, 0, height)
    model.mast = foot
    model.face((foot, head, head + (0.9, 0, 0), foot + (0.9, 0, 0)), "spar", "mast")
    # A square sail braced around so it stands across the wind.
    trim = trim_for(wind_angle)
    brace = radians(90 - abs(trim) * 0.75) * (1 if trim >= 0 else -1)
    across = Vector3(sin(brace), cos(brace), 0)
    top, bottom = head - Vector3(0, 0, 1.0), foot + Vector3(0, 0, 5.0)
    half = 4.6
    downwind = Vector3(cos(radians(wind_angle)), sin(radians(wind_angle)), 0)
    sail_grid(model, top - across * half, top + across * half, bottom - across * half, bottom + across * half,
              downwind * 1.6, "mat", columns=4, rows=3)
    for end in (top, bottom):
        model.face((end - across * (half + 0.7), end + across * (half + 0.7),
                    end + across * (half + 0.7) + (0, 0, 0.8), end - across * (half + 0.7) + (0, 0, 0.8)),
                   "spar", "yard")
    pennant(model, head, wind_angle, 6)
    model.lines = [(head, Vector3(length * 0.45, 0, 1.0)), (head, Vector3(-length * 0.40, 0, 1.0))]
    return model


# ---------------------------------------------------------------- rendering

def to_world(point, heading):
    h = radians(heading)
    return Vector3(point.x * cos(h) - point.y * sin(h), point.x * sin(h) + point.y * cos(h), point.z)


def face_viewer(point, pivot):
    # Turn the rig partway toward the picture plane so a sail never shows edge-on.
    offset = Vector2(point.x - pivot.x, point.y - pivot.y)
    if offset.length_squared() < 1e-6:
        return point
    angle = atan2(offset.y, offset.x)
    target = 0.0 if cos(angle) >= 0 else (pi if angle > 0 else -pi)
    angle = target + (angle - target) * (1 - RIG_FACING)
    turned = Vector2(cos(angle), sin(angle)) * offset.length()
    return Vector3(pivot.x + turned.x, pivot.y + turned.y, point.z)


def project(point):
    return Vector2(point.x, point.y * SIN_E - point.z * COS_E)


def depth(points):
    return sum(point.y * COS_E + point.z * SIN_E for point in points) / len(points)


def normal_of(points):
    normal = (points[1] - points[0]).cross(points[2] - points[0])
    return normal.normalize() if normal.length_squared() else Vector3(0, 0, 1)


def shade(points, ramp, two_sided=True):
    normal = normal_of(points)
    if two_sided and normal.dot(TOWARD_CAMERA) < 0:
        normal = -normal
    light = 0.22 + 0.78 * max(0.0, normal.dot(LIGHT))
    if ramp.startswith(("sail", "mat")):
        # Sunlit cloth glows through, so keep even the shaded side fairly bright.
        light = 0.45 + 0.55 * abs(normal.dot(LIGHT))
    colors = RAMPS[ramp]
    return colors[min(len(colors) - 1, int(light * len(colors)))]


def render(model, heading):
    pivot = to_world(model.mast, heading)
    faces = []
    for points, ramp, layer in model.faces:
        world = [to_world(point, heading) for point in points]
        if layer in RIG_LAYERS:
            world = [face_viewer(point, pivot) for point in world]
        faces.append((world, ramp, layer))
    lines = [tuple(face_viewer(to_world(point, heading), pivot) if index == 0 else to_world(point, heading)
                   for index, point in enumerate(pair)) for pair in model.lines]

    every = [project(point) for points, _, _ in faces for point in points]
    left = min(point.x for point in every) - 4
    top = min(point.y for point in every) - 4
    width = int(max(point.x for point in every) - left) + 6
    height = int(max(point.y for point in every) - top) + 6
    offset = Vector2(-left, -top)
    body = pygame.Surface((width, height), pygame.SRCALPHA)

    def fill(points, color):
        pygame.draw.polygon(body, color, [project(point) + offset for point in points])

    hull = sorted((face for face in faces if face[2] == "hull"), key=lambda face: depth(face[0]))
    # Back-facing planks are the inside of the far wall, seen over the near gunwale.
    for points, ramp, _ in hull:
        if normal_of(points).dot(TOWARD_CAMERA) <= 0:
            inner = "teak_inner" if ramp in ("teak", "wale", "lime") else ramp
            fill(points, shade(points, inner))
    standing = [face for face in faces if face[2] in ("floor", "cargo", "crew", "mast", "detail")]
    for points, ramp, _ in sorted(standing, key=lambda face: (face[2] != "floor", depth(face[0]))):
        fill(points, shade(points, ramp))
    for points, ramp, _ in hull:
        if normal_of(points).dot(TOWARD_CAMERA) > 0:
            fill(points, shade(points, ramp, two_sided=False))
    for start, end in lines:
        pygame.draw.line(body, RAMPS["rope"][0], project(start) + offset, project(end) + offset)
    rig = sorted((face for face in faces if face[2] in RIG_LAYERS), key=lambda face: depth(face[0]))
    for points, ramp, _ in rig:
        fill(points, shade(points, ramp))

    mask = pygame.mask.from_surface(body, 60)
    ring = pygame.Mask((width, height))
    for step in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        ring.draw(mask, step)
    ring.erase(mask, (0, 0))
    sprite = pygame.Surface((width, height), pygame.SRCALPHA)
    if model.waterline:
        outline = [Vector3(p.x * 1.08, p.y * 1.25 + (0.6 if p.y else 0), 0) for p in model.waterline]
        outline += [Vector3(p.x, -p.y, 0) for p in reversed(outline)]
        pygame.draw.polygon(sprite, FOAM, [project(to_world(point, heading)) + offset for point in outline])
    sprite.blit(ring.to_surface(setcolor=OUTLINE, unsetcolor=(0, 0, 0, 0)), (0, 0))
    sprite.blit(body, (0, 0))
    return pygame.transform.scale(sprite, (width * PIXEL, height * PIXEL)), offset * PIXEL


class ShipArt:
    """Builds and caches the sprite for each heading and apparent wind."""

    def __init__(self, builder):
        self.builder = builder
        self.cache = {}

    def sprite(self, heading, wind):
        heading_step = round(heading / 360 * HEADING_STEPS) % HEADING_STEPS
        snapped = heading_step * 360 / HEADING_STEPS
        relative = (degrees(atan2(wind.y, wind.x)) - snapped) if wind.length_squared() else 180.0
        wind_step = round(relative / 360 * WIND_STEPS) % WIND_STEPS
        key = heading_step, wind_step
        if key not in self.cache:
            self.cache[key] = render(self.builder(wind_step * 360 / WIND_STEPS), snapped)
        return self.cache[key]

    def draw(self, surface, point, heading, wind):
        image, anchor = self.sprite(heading, wind)
        surface.blit(image, (round(point[0] - anchor.x), round(point[1] - anchor.y)))


def dhow_art():
    return ShipArt(build_dhow)


def raft_art():
    return ShipArt(build_raft)
