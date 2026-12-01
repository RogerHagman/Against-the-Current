from collections import deque
from math import cos, sin
from random import Random

import pygame
from pygame import Vector2

from sailing import CALM_CURRENT_SPEED, current_at


TILE = 21
PAINT_PIXEL = 3
PIXELS_PER_TILE = TILE // PAINT_PIXEL
TERRAIN_DETAIL_SCALE = PIXELS_PER_TILE / 4
RED_SEA_BOUNDS = (34.0, 11.9, 44.6, 24.0)
INK = (14, 25, 30)
PANEL = (22, 38, 42)
LINE = (57, 78, 76)
TEXT = (240, 228, 199)
MUTED = (171, 192, 182)
GOLD = (238, 195, 119)
GREEN = (142, 203, 160)
RED = (226, 129, 111)
SHALLOW_WATER = (56, 128, 121)
DEEP_WATER = (22, 61, 87)
SAND = (229, 188, 125)
BUILDINGS = {
    "Jeddah": ((237, 201, 143), (177, 127, 89), (96, 70, 52)),
    "Suakin": ((208, 178, 128), (152, 108, 80), (88, 65, 53)),
    "Massawa": ((224, 172, 109), (176, 112, 78), (100, 64, 49)),
}


def chart_point(position):
    return round(position.x * TILE), round(position.y * TILE)


def draw_arrow(surface, position, direction, length, color):
    direction = direction.normalize()
    tip = position + direction * length
    pygame.draw.line(surface, color, position, tip)
    for rotation in (-140, 140):
        pygame.draw.line(surface, color, tip, tip + direction.rotate(rotation) * (length / 3))


def fine_land_mask(chart):
    width, height = chart.size
    fine = PIXELS_PER_TILE
    land = [[False] * (width * fine) for _ in range(height * fine)]
    for y, row in enumerate(land):
        tile_y, sub_y = divmod(y, fine)
        near_y = tile_y - 1 if sub_y < fine // 2 else tile_y + 1
        corner_y = min(sub_y, fine - sub_y - 1)
        for x in range(len(row)):
            tile_x, sub_x = divmod(x, fine)
            solid = chart.is_land(tile_x, tile_y)
            near_x = tile_x - 1 if sub_x < fine // 2 else tile_x + 1
            corner_x = min(sub_x, fine - sub_x - 1)
            # Bevel stair steps within the original tile, leaving the navigation grid intact.
            bevel = (corner_x + corner_y <= 1 and 0 <= near_x < width and 0 <= near_y < height
                     and chart.is_land(near_x, tile_y) != solid and chart.is_land(tile_x, near_y) != solid
                     and chart.is_land(near_x, near_y) != solid)
            row[x] = solid != bevel
    return land


def coast_distances(land):
    width, height = len(land[0]), len(land)
    distances = [[-1] * width for _ in range(height)]
    frontier = deque()

    def neighbors(x, y):
        return ((nx, ny) for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1))
                if 0 <= nx < width and 0 <= ny < height)

    for y in range(height):
        for x in range(width):
            if any(land[ny][nx] != land[y][x] for nx, ny in neighbors(x, y)):
                frontier.append((x, y))
                distances[y][x] = 0
    while frontier:
        x, y = frontier.popleft()
        for nx, ny in neighbors(x, y):
            if distances[ny][nx] < 0:
                distances[ny][nx] = distances[y][x] + 1
                frontier.append((nx, ny))
    return distances


def mix(first, second, amount):
    return tuple(round(a + (b - a) * amount) for a, b in zip(first, second))


def desert_color(x, y, distance, grain):
    if distance == 0:
        return mix(SAND, (247, 215, 159), grain)
    warp = 1.65 * sin(x * 0.051 + y * 0.047) + 1.1 * sin(y * 0.073)
    west_coast = x < 88 + 1.04 * y
    dunes = x * 0.31 + y * (0.20 if west_coast else 0.06) + warp
    field = 0.58 + 0.22 * sin(x * 0.043 + y * 0.028) + 0.20 * cos(y * 0.060 - x * 0.029)
    crest = max(0, cos(dunes)) ** 9
    relief = (8 * sin(dunes) + 15 * crest) * field
    hills = max(0, 1 - abs(distance - 26) / 23)
    hill_shape = abs(sin(x * 0.145 - y * 0.170 + 2.2 * sin(y * 0.084))) ** 3
    inland = mix((230, 177, 111), (176, 115, 73), hills * (0.25 + 0.56 * hill_shape))
    coast = mix(SAND, inland, min(1, distance / 7))
    shade = relief * min(1, distance / 8) + (grain - 0.5) * 4
    return tuple(round(channel + shade) for channel in coast)


def paint_grove(surface, land, longitude, latitude, spread, seed):
    # The source chart spans 34.0–44.6° E and 11.9–24.0° N.
    width, height = surface.get_size()
    west, south, east, north = RED_SEA_BOUNDS
    cx = round((longitude - west) / (east - west) * width)
    cy = round((north - latitude) / (north - south) * height)
    spread = round(spread * TERRAIN_DETAIL_SCALE)
    random = Random(seed)
    greens = ((102, 117, 65), (77, 104, 60), (129, 128, 71), (92, 111, 63))
    for dy in range(-spread, spread + 1):
        for dx in range(-spread * 2, spread * 2 + 1):
            x, y = cx + dx, cy + dy
            offset = dy - 1.4 * sin(dx * 0.57)
            d = (dx / (2 * spread)) ** 2 + (offset / spread) ** 2
            if 0 <= x < width and 0 <= y < height and land[y][x] and d < random.uniform(0.52, 1.18):
                surface.set_at((x, y), random.choice(greens))
                if abs(offset) < 0.8 and abs(dx) <= spread:
                    surface.set_at((x, y), (60, 117, 105))


def paint_buildings(surface, land, origin, inland, port_name):
    width, height = surface.get_size()
    across = Vector2(-inland.y, inland.x)
    wall, roof, shadow = BUILDINGS[port_name]
    # Massawa hugs the waterfront. Jeddah fills out farther inland.
    footprints = {
        "Jeddah": ((2, -3, 5, 5), (4, 3, 4, 4), (7, -1, 5, 5), (9, 5, 3, 3), (12, -4, 3, 3), (15, 2, 3, 3)),
        "Suakin": ((2, -3, 4, 3), (3, 2, 4, 4), (7, -2, 4, 3), (8, 3, 3, 3), (12, 0, 3, 3), (13, -5, 3, 3)),
        "Massawa": ((2, -4, 5, 3), (2, 4, 3, 4), (6, -2, 4, 4), (6, 5, 4, 3), (10, 0, 3, 3), (12, 5, 3, 3)),
    }
    for along, lateral, w, h in footprints[port_name]:
        point = origin + (inland * along + across * lateral) * TERRAIN_DETAIL_SCALE
        w, h = round(w * TERRAIN_DETAIL_SCALE), round(h * TERRAIN_DETAIL_SCALE)
        x, y = round(point.x - w / 2), round(point.y - h / 2)
        if not (0 <= x and x + w < width and 0 <= y and y + h < height):
            continue
        if not all(land[row][col] for row in range(y, y + h) for col in range(x, x + w)):
            continue
        pygame.draw.rect(surface, shadow, (x + 1, y + 1, w, h))
        pygame.draw.rect(surface, wall, (x, y, w, h))
        pygame.draw.line(surface, roof, (x, y + h - 1), (x + w - 1, y + h - 1))
        surface.set_at((x + w // 2, y + h - 2), shadow)


def paint_ports(surface, land, chart):
    width, height = surface.get_size()
    for port in chart.ports:
        dock = port.position * PIXELS_PER_TILE
        x, y = int(dock.x), int(dock.y)
        shore_cells = (Vector2(col, row)
                       for row in range(max(y - 22, 0), min(y + 23, height))
                       for col in range(max(x - 22, 0), min(x + 23, width)) if land[row][col])
        shore = min(shore_cells, key=dock.distance_squared_to, default=None)
        if shore is None:
            continue
        inland = (shore - dock).normalize()
        pygame.draw.line(surface, (141, 98, 65), shore, shore + inland * 18, 3)
        if port.name in BUILDINGS:
            paint_buildings(surface, land, shore, inland, port.name)
        pygame.draw.line(surface, (60, 57, 48), shore, dock, 6)
        pygame.draw.line(surface, (191, 142, 83), shore, dock, 3)
        pygame.draw.rect(surface, (214, 172, 103), (x - 3, y - 3, 7, 7))
        for offset in (-3, 3):
            surface.set_at((x + offset, y), (89, 62, 43))


def draw_terrain(chart):
    land = fine_land_mask(chart)
    distances = coast_distances(land)
    width, height = len(land[0]), len(land)
    paint = pygame.Surface((width, height))
    detail = Random(23)
    for y, row in enumerate(land):
        for x, solid in enumerate(row):
            distance = max(0, distances[y][x])
            grain = detail.random()
            if solid:
                color = desert_color(x / TERRAIN_DETAIL_SCALE, y / TERRAIN_DETAIL_SCALE,
                                     distance / TERRAIN_DETAIL_SCALE, grain)
            else:
                depth = min(1, distance / (22 * TERRAIN_DETAIL_SCALE))
                color = mix(SHALLOW_WATER, DEEP_WATER, depth ** 0.65)
                if distance in (round(2 * TERRAIN_DETAIL_SCALE), round(6 * TERRAIN_DETAIL_SCALE)):
                    color = mix(color, (115, 173, 151), 0.14)
                if grain < 0.015 and distance > 8 * TERRAIN_DETAIL_SCALE:
                    color = mix(color, (124, 169, 171), 0.19)
            paint.set_at((x, y), color)

    # Stylized green patches suggest the seasonal Wadi Fatimah and Tokar Delta.
    paint_grove(paint, land, 39.65, 21.64, 5, 21)
    paint_grove(paint, land, 37.72, 18.42, 6, 32)
    paint_ports(paint, land, chart)

    return pygame.transform.scale(paint, (width * PAINT_PIXEL, height * PAINT_PIXEL))


class WaterMotion:
    def __init__(self, chart):
        self.ripples = []
        self.foam = []
        width, height = chart.size
        random = Random(53)
        for y in range(1, height, 2):
            for x in range(1, width, 2):
                point = Vector2(x + random.uniform(-0.65, 0.65), y + random.uniform(-0.65, 0.65))
                if not chart.is_navigable(point):
                    continue
                phase = random.random()
                self.ripples.append((Vector2(chart_point(point)), phase))
                current = current_at(point)
                if current.length() < CALM_CURRENT_SPEED or random.random() < 0.17:
                    continue
                direction = current.normalize()
                if chart.can_sail_between(point - direction * 1.5, point + direction * 1.0):
                    self.foam.append((point, current, direction, phase))

    def draw(self, surface, elapsed, raft_position, reading):
        for point, offset in self.ripples:
            ripple = sin(elapsed * 1.75 + offset * 16)
            if ripple > 0.14:
                motion = Vector2(2.5 * ripple, 1.6 * ripple)
                color = mix((33, 75, 96), (75, 113, 127), ripple)
                pygame.draw.line(surface, color, point + motion, point + motion + (3 + 6 * ripple, 0))

        if reading <= 0:
            return
        radius_squared = 8.5 ** 2
        for point, current, direction, offset in self.foam:
            distance_squared = point.distance_squared_to(raft_position)
            if distance_squared >= radius_squared:
                continue
            progress = (elapsed * 0.48 + offset) % 1
            head = Vector2(chart_point(point + current * ((progress - 0.5) * 2.1)))
            length = (7 + current.length() * 37) * (0.73 + 0.46 * offset)
            across = Vector2(-direction.y, direction.x)
            tail = head - direction * length + across * (offset - 0.5) * 5
            bend = head - direction * (length * 0.52)
            fade = min(1.0, (radius_squared - distance_squared) / 18, reading * 3)
            fade *= 1 - abs(progress * 2 - 1) * 0.52
            color = mix((51, 96, 114), (174, 218, 198), fade)
            pygame.draw.lines(surface, color, False, (tail, bend, head), 2)
            pygame.draw.circle(surface, color, head, 2)


def make_raft_sprite():
    sprite = pygame.Surface((50, 42), pygame.SRCALPHA)
    pygame.draw.ellipse(sprite, (10, 25, 31, 110), (4, 12, 40, 24))
    for index, y in enumerate(range(11, 30, 3)):
        nose = 42 - abs(3 - index)
        pygame.draw.rect(sprite, (68, 43, 36), (5, y, nose - 4, 4), border_radius=2)
        pygame.draw.line(sprite, (168 + index * 6, 112 + index * 4, 64), (7, y), (nose - 1, y), 2)
        pygame.draw.line(sprite, (219, 160, 94), (31, y), (nose - 2, y))
    for x in (11, 35):
        pygame.draw.line(sprite, (69, 46, 38), (x, 10), (x, 32), 3)
        pygame.draw.line(sprite, (226, 187, 127), (x - 1, 10), (x - 1, 31))
    pygame.draw.rect(sprite, (109, 67, 45), (8, 19, 8, 7), border_radius=1)
    pygame.draw.line(sprite, (190, 133, 72), (9, 20), (14, 20), 2)
    pygame.draw.line(sprite, (91, 60, 42), (23, 10), (23, 29), 3)
    pygame.draw.polygon(sprite, (188, 163, 113), ((21, 6), (32, 18), (30, 26), (20, 27)))
    pygame.draw.polygon(sprite, (244, 223, 175), ((21, 7), (29, 18), (27, 24), (21, 25)))
    pygame.draw.line(sprite, (226, 199, 144), (21, 14), (26, 18))
    pygame.draw.circle(sprite, (33, 48, 47), (18, 27), 3)
    pygame.draw.circle(sprite, (201, 145, 95), (18, 24), 2)
    pygame.draw.line(sprite, (90, 60, 43), (16, 29), (10, 37), 2)
    pygame.draw.line(sprite, (201, 148, 87), (15, 30), (8, 37), 2)
    return sprite


def make_merchant_sprite():
    sprite = pygame.Surface((66, 50), pygame.SRCALPHA)
    pygame.draw.ellipse(sprite, (10, 25, 31, 110), (3, 15, 59, 27))
    outline = ((4, 14), (13, 11), (37, 10), (53, 14), (63, 23), (53, 32), (35, 38), (12, 36), (3, 30))
    pygame.draw.polygon(sprite, (54, 35, 38), outline)
    pygame.draw.polygon(sprite, (154, 83, 61), ((7, 16), (39, 13), (52, 17), (59, 23), (49, 32), (13, 34), (6, 28)))
    pygame.draw.polygon(sprite, (199, 141, 80), ((9, 19), (38, 16), (53, 22), (45, 28), (12, 31)))
    for y in (22, 25, 28):
        pygame.draw.line(sprite, (158, 105, 65), (8, y), (46, y - 2))
    pygame.draw.line(sprite, (234, 175, 100), (9, 16), (41, 13), 2)
    pygame.draw.rect(sprite, (115, 59, 48), (9, 19, 9, 11), border_radius=2)
    pygame.draw.line(sprite, (224, 169, 96), (10, 20), (16, 20), 2)
    pygame.draw.line(sprite, (64, 42, 40), (9, 25), (39, 23), 2)
    pygame.draw.line(sprite, (121, 93, 63), (24, 5), (46, 37), 2)
    pygame.draw.polygon(sprite, (158, 131, 90), ((24, 5), (47, 21), (48, 28), (45, 34), (39, 37), (19, 31)))
    pygame.draw.polygon(sprite, (241, 220, 174), ((24, 6), (45, 22), (46, 27), (42, 32), (37, 34), (21, 30)))
    pygame.draw.polygon(sprite, (252, 235, 193), ((25, 8), (40, 21), (35, 27), (23, 27)))
    pygame.draw.lines(sprite, (207, 178, 124), False, ((23, 18), (32, 24), (44, 26)))
    pygame.draw.lines(sprite, (212, 184, 132), False, ((22, 24), (34, 29), (43, 30)))
    pygame.draw.line(sprite, (99, 65, 47), (24, 5), (19, 31), 2)
    pygame.draw.polygon(sprite, (169, 70, 53), ((24, 5), (17, 3), (10, 5), (17, 7)))
    return sprite
