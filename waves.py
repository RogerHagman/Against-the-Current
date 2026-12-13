"""Wind seas for the retraced sailing charts and their close views.

The worker only sees numbers and an immutable chart. Pygame surfaces, ship
drawing and the voyage stay on the main thread. A border round the last
finished patch lets the camera scroll independently of the water animation.
"""
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from math import atan2, cos, floor, radians, sin

import numpy as np
import pygame

import seaway
from sailing import LAND_TILES
from town import CELL

WORKER = ThreadPoolExecutor(max_workers=1, thread_name_prefix="waves")
BORDER = 16


def exposure(chart, land, x, y, width, height, toward, reach):
    """March all tile centres together, stopping at the first land or chart edge.

    As in seaway.fetch, a neighbouring chart gives full fetch, but only
    a named ocean edge adds swell. Leave the sheltered side of islands calm.
    """
    cols, rows = chart.size
    oceans = seaway.SEA["ocean"].get(chart.sea.key, ())
    xs = np.arange(x, x + width).clip(0, cols - 1)
    ys = np.arange(y, y + height).clip(0, rows - 1)
    active = ~land[np.ix_(ys, xs)]
    scale = active.astype('f')
    ocean = np.zeros_like(scale)
    for step in range(1, int(reach) + 1):
        ix = xs + floor(.5 + step * toward[0])
        iy = ys + floor(.5 + step * toward[1])
        outside_x = (ix < 0) | (ix >= cols)
        outside_y = (iy < 0) | (iy >= rows)
        outside = outside_x | outside_y[:, None]
        if outside.any():
            open_x = ((ix < 0) & ('west' in oceans)) | ((ix >= cols) & ('east' in oceans))
            open_y = ((iy < 0) & ('north' in oceans)) | ((iy >= rows) & ('south' in oceans))
            ocean[active & (open_x | (open_y[:, None] & ~outside_x))] = 1
            active &= ~outside
        hit = active & land[np.ix_(iy.clip(0, rows - 1), ix.clip(0, cols - 1))]
        scale[hit] = seaway.height(1, step - 1, reach, False)
        active &= ~hit
        if not active.any():
            break
    return scale, ocean


def interpolate(grid, cell, width, height):
    """Bilinear interpolation from tile centres to art pixels."""
    def axis(n):
        pos = np.arange(n, dtype='f') / cell + .5
        index = pos.astype(np.int32)
        return index, pos - index.astype('f')

    x, u = axis(width)
    y, v = axis(height)
    lines = grid[:, x] * (1-u) + grid[:, x+1] * u
    return lines[y] * (1-v[:, None]) + lines[y+1] * v[:, None]


def unit(x):
    return np.clip(x, 0, 1)


def offshore(land):
    """Distance from dry ground in tiles, including the small skerries.
    Cap the falloff at six tiles. A chart edge isn't a beach.
    """
    distance = np.where(land, 0, 6).astype('f')
    for _ in range(6):
        pad = np.pad(distance, 1, mode="edge")
        along = np.minimum(pad[1:-1, :-2], pad[1:-1, 2:])
        across = np.minimum(pad[:-2, 1:-1], pad[2:, 1:-1])
        diagonal = np.minimum(np.minimum(pad[:-2, :-2], pad[2:, 2:]),
                              np.minimum(pad[2:, :-2], pad[:-2, 2:]))
        distance = np.minimum(distance, np.minimum(1 + np.minimum(along, across), 1.414 + diagonal))
    return distance / 6


def chart_tone(u, v, t, angle, strength, distance):
    """Keep the chart still under a veering wind. Blend adjacent fixed
    directions instead of sweeping an entire pattern round the ship.
    """
    sector = angle / radians(30)
    first = floor(sector)
    weight = sector - first
    weight = weight*weight*(3-2*weight)
    # Stationary variations in colour break up the long ranks of crests.
    bank = np.sin(.017*u+.009*v) + .6*np.sin(.007*u-.026*v)
    bend = 1.3*bank + .52*np.sin(.054*u+.047*v-.32*t)
    ridges = 0
    for bearing, share in ((first, 1-weight), (first+1, weight)):
        if share < .001:
            continue
        a = radians(30*(bearing % 12))
        along = cos(a)*u + sin(a)*v
        across = sin(a)*u - cos(a)*v
        ridges += share*(np.sin(.084*along+.019*across+bend-.82*t)
                         + .62*np.sin(.107*along-.036*across+.63*bend-1.07*t))
    chop = np.sin(.12*u+.17*v+1.6*bend-1.15*t) * np.sin(.17*v-.07*u+.8*bank-.24*t)
    open_water = distance*distance*(3-2*distance)
    foam = unit((ridges+.31*chop-1.78+.73*strength)*3)*unit((strength-.24)*2.1)
    # Shoaling water gets lighter, while the moving highlights lose contrast.
    base = 99 - 32*distance - 14*strength*open_water + 3*bank
    light = (4+16*strength)*ridges + (2+5*strength)*chop
    return base + (1-open_water)*3*chop + open_water*(light + (97+71*strength)*foam)


@dataclass
class Patch:
    x: int
    y: int
    cell: int
    pixels: np.ndarray
    heights: np.ndarray


class WaveField:
    """One per sea. Both zoom levels sample the same moving wave fronts."""

    def __init__(self, chart):
        self.chart = chart
        west, _, east, _ = chart.sea.bounds
        self.reach = seaway.SEA['fetch'] * chart.size[0] / (east - west)
        self.land = np.isin(np.array([list(row) for row in chart.rows]), list(LAND_TILES))
        self.offshore = offshore(self.land)
        self.pending = self.patch = None
        self.last = -1
        self.direction = None
        self.phase = (0., 0.)
        self.grid_key = None
        # A continuous ramp keeps each sea's own tint. Reserve the top for foam.
        deep = np.array(chart.sea.water['deep'][0])
        colours = np.array([deep*.55, deep, deep+[7,46,46], deep+[35,94,83],
                            [133,190,185], [233,243,221]])
        palette = np.array([np.interp(np.linspace(0,5,256), np.arange(6), c)
                                 for c in colours.T], dtype=np.uint32)
        r, g, b = palette
        self.palette = (r << 16) | (g << 8) | b

    def update(self, offset, size, cell, wind, elapsed):
        if self.pending is not None:
            if not self.pending.done():
                return
            self.patch = self.pending.result()
            self.pending = None
        if self.patch and self.patch.cell == cell and 0 <= elapsed-self.last < 1/30:
            return
        self.last = elapsed
        self.pending = WORKER.submit(self.render, offset, size, cell, tuple(wind), elapsed)

    def render(self, offset, size, cell, wind, t):
        """Generate a patch off the display thread. Keep phase at the camera
        centre continuous as the wind veers instead of rotating the whole map."""
        ox, oy = (v-BORDER for v in offset)
        w, h = (n+2*BORDER for n in size)
        speed = float(np.hypot(*wind))
        angle = atan2(wind[1], wind[0]) if speed >= .05 else self.direction or 0.
        if self.direction is not None:
            delta = atan2(sin(angle-self.direction), cos(angle-self.direction))
            angle = self.direction + .12 * delta
        dx, dy = cos(angle), sin(angle)
        scale = CELL / cell
        cx, cy = (ox+w/2)*scale, (oy+h/2)*scale
        if self.direction is not None:
            a = sin(self.direction)-dy
            b = cos(self.direction)-dx
            self.phase = (self.phase[0]+a*cx-b*cy, self.phase[1]+b*cx+a*cy)
        self.direction = angle

        tx, ty = ox//cell-1, oy//cell-1
        bearing = round(angle/radians(5))*radians(5)
        key = tx, ty, w, h, cell, bearing
        if key != self.grid_key:
            fields = exposure(self.chart, self.land, tx, ty, w//cell+4, h//cell+4,
                              (-cos(bearing), -sin(bearing)), self.reach)
            if cell != CELL:
                xs = np.arange(tx, tx+w//cell+4).clip(0, self.land.shape[1]-1)
                ys = np.arange(ty, ty+h//cell+4).clip(0, self.land.shape[0]-1)
                self.distance = interpolate(self.offshore[np.ix_(ys, xs)], cell, w+cell, h+cell)
            self.grid = [interpolate(f, cell, w+cell, h+cell) for f in fields]
            self.grid_key = key
        i, j = ox%cell, oy%cell
        fetch, ocean = (f[j:j+h, i:i+w] for f in self.grid)
        if speed < .05:
            ocean = 0
        s = (speed*fetch + seaway.SEA['swell']*ocean)/3.6
        u = (np.arange(w, dtype='f')+ox)*scale
        v = (np.arange(h, dtype='f')[:, None]+oy)*scale
        x = dy*u-dx*v+self.phase[0]
        y = dx*u+dy*v+self.phase[1]
        bend = np.sin(.036*x+.044*y-.83*t) + .65*np.sin(.061*x-.073*y+.8*t)
        cross = np.sin(.013*x-.023*y+.96*t) + .64*np.sin(.028*x+.009*y-.68*t)
        y += 3.8*bend + 7*cross + 4*np.sin(.007*x+.015*y-.52*t+cross)
        long = np.sin(.017*x+.087*y-2*t)+.57*np.sin(-.026*x+.105*y-2.26*t)
        swell = np.sin(.009*x+.054*y-1.6*t+.38*long)
        wave = .62*long+.68*ocean*swell
        if cell != CELL:
            distance = self.distance[j:j+h, i:i+w]
            tone = chart_tone(u, v, t, angle, s, distance)
            return Patch(ox, oy, cell, self.palette[tone.clip(0,255).astype('B')], wave*s)
        chop = np.sin(.074*x+.22*y-3.3*t+.82*long)+.7*np.sin(-.052*x+.33*y-3.84*t)
        crest = .72*long+.32*ocean*swell+.23*chop+.19*cross
        light = .55*wave+.19*chop+.42*np.cos(.017*x+.087*y-2*t)
        ripple = np.sin(.18*x+.63*y-5.3*t+chop) + .72*np.sin(-.22*x+.85*y-6.1*t+.6*long)
        fine = np.sin(.32*x+1.53*y-8.3*t+ripple)
        light += .15*ripple+.10*fine
        crest += .14*ripple+.14*fine
        light += .45*unit((light+.22*fine-.8)*4)
        foam = unit((crest-1.96+1.05*s)*3.2)*unit((s-.22)*2.5)
        if speed > 1.65:
            # Gale and storm are both very rough. Let the wind keep
            # stripping more foam from the crests beyond that threshold.
            streaks = np.sin(.55*x+.5*y-5.8*t+1.1*bend+.72*ripple)
            spray = unit((streaks+.22*fine-.48)*1.5)*unit(crest+.25)
            foam = np.maximum(foam, spray*.48*unit((s-.62)*2.65))
        tone = 93-33*s + (10+68*s)*light
        tone += (246-tone)*foam
        return Patch(ox, oy, cell, self.palette[tone.clip(0,255).astype('B')], wave*s)

    def paint(self, art, offset, cell):
        """Only replace deep paint. Keep the lighter shallows, reef flats,
        beach, harbour buildings and every other mark on the chart intact."""
        patch = self.patch
        if patch is None or patch.cell != cell:
            return
        x, y = offset[0]-patch.x, offset[1]-patch.y
        w, h = art.get_size()
        source = patch.pixels[y:y+h, x:x+w]
        if x < 0 or y < 0 or source.shape != (h,w):
            return
        pixels = pygame.surfarray.pixels2d(art).T
        deep = self.chart.sea.water['deep']
        outer = pixels == art.map_rgb(deep[0])
        inner = pixels == art.map_rgb(deep[1])
        if cell == CELL:
            np.copyto(pixels, source, where=outer | inner)
        else:
            # Retain the chart's dithered depth contours. Average packed
            # channels without carrying low bits into the next channel.
            np.copyto(pixels, source, where=outer)
            tint = art.map_rgb(deep[1])
            pixels[inner] = ((source[inner] & 0xfefefe) >> 1) + ((tint & 0xfefefe) >> 1)

    def motion(self, position, heading, cell):
        patch = self.patch
        if patch is None or patch.cell != cell:
            return None
        x = round(position.x*cell)-patch.x
        y = round(position.y*cell)-patch.y
        if not (16 <= x < patch.heights.shape[1]-16 and 16 <= y < patch.heights.shape[0]-16):
            return None
        a = radians(heading)
        dx, dy = round(15*cos(a)), round(15*sin(a))
        z = patch.heights
        fore, aft = z[y+dy,x+dx], z[y-dy,x-dx]
        heave = (fore+2*z[y,x]+aft)*(-2 if cell == CELL else -1)
        pitch = (fore-aft)*cos(a)*(3 if cell == CELL else 1.5)
        return round(float(heave)), round(float(pitch), 1)
