"""The weather on the chart: the light dims under a gale's and a storm's cloud, rain streaks across it slanting
with the wind, snow drifts down and across it in freezing air, dust blows across it in a warm sea's gale, and
lightning flashes in a storm. Fog closes in round the ship: clear water about her for as far as she can see
(Voyage.sight), a pale wall beyond it. It is drawn steady, never pulsing.

The sky itself (what it is, and how wet and dark) is weather.sky(); this only draws it, over the chart or the
close view, after everything else on them.
"""
from random import Random

import pygame

TILE = 256  # the rain and dust are drawn on a square this wide, repeated across the chart
RAIN = (188, 204, 226)
DUST = (226, 196, 140)
HAZE = (252, 226, 184)  # the light through blowing dust: warmer, a little dimmer
SNOW = (240, 244, 252)
FOG = (214, 220, 222)  # the fog's grey-white
FOG_STEPS = 18  # rings between the clear water and the fog's wall
RAIN_FALL = 900  # pixels a second the rain falls down the chart
SNOW_FALL = 110  # and the snow, drifting down
SNOW_DRIFT = 60  # and blown along by each unit of the wind's east-west push
DUST_DRIFT = 420  # and the dust blows downwind
FLASHES = (0.0, 0.08, 0.2, 0.26)  # within each lightning beat, the flash's on and off times, in seconds
BEAT = 7.3  # seconds between flashes


def flakes():
    """One tile of snowflakes, seamless when repeated: small squares on the game's grid, some larger and
    brighter (nearer), some smaller and fainter."""
    tile = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
    random = Random(41)
    for _ in range(70):
        x, y = random.randrange(0, TILE, 3), random.randrange(0, TILE, 3)
        size = random.choice((3, 3, 3, 6))
        alpha = random.randint(150, 230) if size == 6 else random.randint(110, 190)
        for dx in (-TILE, 0, TILE):
            for dy in (-TILE, 0, TILE):
                tile.fill((*SNOW, alpha), (x + dx, y + dy, size, size))
    return tile


def streaks(kind, slant):
    """One tile of rain or dust, seamless when repeated. slant: how far each streak leans east (+) or west (-)
    over its length, from the wind's east-west push; dust lies along the wind instead."""
    tile = pygame.Surface((TILE, TILE), pygame.SRCALPHA)
    random = Random(17 if kind == "rain" else 29)
    colour = RAIN if kind == "rain" else DUST
    for _ in range(90 if kind == "rain" else 50):
        x, y = random.uniform(0, TILE), random.uniform(0, TILE)
        if kind == "rain":
            length = random.uniform(14, 26)
            end = (x + slant * length * 0.35, y + length)
            alpha, width = random.randint(110, 170), 2
        else:
            length = random.uniform(28, 64)
            end = (x + length, y + slant * length * 0.25)
            alpha, width = random.randint(90, 150), 3
        for dx in (-TILE, 0, TILE):  # drawn again a tile over, so a streak cut at an edge goes on at the other
            for dy in (-TILE, 0, TILE):
                pygame.draw.line(tile, (*colour, alpha), (x + dx, y + dy), (end[0] + dx, end[1] + dy), width)
    return tile


class WeatherLayer:
    """Draws the sky's weather over a view of the sea. Keeps one tile of rain or dust for each slant."""

    def __init__(self):
        self.tiles = {}
        self.veils = {}  # the fog round the ship, by (scene size, clear radius, thickness), drawn once

    def tile(self, kind, slant):
        if (kind, slant) not in self.tiles:
            self.tiles[kind, slant] = flakes() if kind == "snow" else streaks(kind, slant)
        return self.tiles[kind, slant]

    def veil(self, size, radius, thickness):
        """The fog over a scene with the ship at its centre: clear within radius pixels, thickening over as far
        again to a wall as thick as thickness (0 to 1) makes it."""
        key = (size, radius, thickness)
        if key not in self.veils:
            if len(self.veils) >= 3:  # each is twice the scene each way: keep only a few
                self.veils.clear()
            width, height = size[0] * 2, size[1] * 2
            veil = pygame.Surface((width, height), pygame.SRCALPHA)
            wall = round(120 + 125 * thickness / 10)
            veil.fill((*FOG, wall))
            centre = (width // 2, height // 2)
            for step in range(FOG_STEPS, -1, -1):  # from the wall inward, each ring a little clearer
                share = step / FOG_STEPS
                ring = radius * (1 + share)
                alpha = round(wall * share ** 1.5)
                pygame.draw.circle(veil, (*FOG, alpha), centre, max(1, round(ring)))
            pygame.draw.circle(veil, (*FOG, 0), centre, max(1, round(radius)))
            self.veils[key] = veil
        return self.veils[key]

    def draw(self, scene, voyage, elapsed, ship=None, tile=None):
        """ship: where she is drawn in the scene, and tile: pixels to a chart tile there, for the fog."""
        overhead = voyage.sky()
        if overhead.fog > 0.05 and ship is not None and tile:
            radius = min(scene.get_width(), round(voyage.sight() * tile / 8) * 8)
            veil = self.veil(scene.get_size(), radius, round(overhead.fog * 10))
            scene.blit(veil, (round(ship[0]) - veil.get_width() // 2, round(ship[1]) - veil.get_height() // 2))
        if overhead.dust:
            scene.fill(HAZE, special_flags=pygame.BLEND_RGB_MULT)
        elif overhead.gloom > 0:
            shade = round(255 * (1 - overhead.gloom))
            scene.fill((shade, shade, min(255, shade + 14)), special_flags=pygame.BLEND_RGB_MULT)
        amount = overhead.rain if not overhead.dust else 0.7
        if amount > 0.05:
            wind = voyage.wind
            if overhead.dust:
                slant = max(-2, min(2, round(wind.y / max(0.5, abs(wind.x)) * 2)))
                tile = self.tile("dust", slant)
                way = wind.normalize() if wind.length_squared() else pygame.Vector2(1, 0)
                ox, oy = elapsed * DUST_DRIFT * way.x, elapsed * DUST_DRIFT * way.y
            elif overhead.snow:
                tile = self.tile("snow", 0)
                oy = elapsed * SNOW_FALL * (1 + 0.5 * min(2.0, wind.length()))
                ox = elapsed * SNOW_DRIFT * wind.x  # the wind carries it across
            else:
                slant = max(-2, min(2, round(wind.x)))  # the rain leans the way the wind blows it
                tile = self.tile("rain", slant)
                oy = elapsed * RAIN_FALL
                ox = oy * slant * 0.35 / 1.0
            tile.set_alpha(round(255 * min(1.0, amount)))
            # Thick snow falls in layers, the nearer faster, so a blizzard fills the air.
            layers = 1 + (overhead.snow and amount > 0.3) + (overhead.snow and amount > 0.6)
            width, height = scene.get_size()
            for layer in range(layers):
                pace = 1 + 0.6 * layer
                start_x = int(ox * pace + layer * 97) % TILE - TILE
                start_y = int(oy * pace + layer * 151) % TILE - TILE
                for y in range(start_y, height, TILE):
                    for x in range(start_x, width, TILE):
                        scene.blit(tile, (x, y))
        if overhead.lightning and flashing(elapsed):
            scene.fill((70, 70, 84), special_flags=pygame.BLEND_RGB_ADD)


def flashing(elapsed):
    """Whether lightning lights the sea at this moment: a double flash every BEAT seconds."""
    beat = elapsed % BEAT
    return FLASHES[0] <= beat < FLASHES[1] or FLASHES[2] <= beat < FLASHES[3]
