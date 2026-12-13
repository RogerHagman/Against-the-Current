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
from water_art import Seabed, interpolate, unit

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


def chart_light(u, v, t, angle, strength):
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
    foam = unit((ridges+.31*chop-1.78+.73*strength)*3)*unit((strength-.24)*2.1)
    return (3+6*strength)*ridges + (1+3*strength)*chop, foam, chop


def illuminate(layers, light, foam, facets):
    red, green, blue, near, deep, sun, grain = layers
    light = near*light + sun*(10+4*facets)
    glint = unit((facets+.45*grain-1.45)*2.5)*sun*.72
    foam = foam*deep
    pixels = np.zeros_like(red, dtype=np.uint32)
    for channel, tint, white, gold in zip((red, green, blue), (.81,1,1.02), (208,234,228), (255,235,184)):
        value = channel + tint*light
        value += (white-value)*foam
        value += (gold-value)*glint
        pixels <<= 8
        pixels |= value.clip(0,255).astype(np.uint32)
    return pixels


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
        tiles = np.array([list(row) for row in chart.rows])
        self.land = np.isin(tiles, list(LAND_TILES))
        self.bed = Seabed(chart, self.land, tiles == "%")
        self.pending = self.patch = None
        self.last = -1
        self.last_view = None
        self.direction = None
        self.phase = (0., 0.)
        self.grid_key = None

    def update(self, offset, size, cell, wind, elapsed):
        if self.pending is not None:
            if not self.pending.done():
                return
            self.patch = self.pending.result()
            self.pending = None
        if self.patch and self.patch.cell == cell and 0 <= elapsed-self.last < 1/30:
            return
        # Aim one render interval ahead in Z. Keep the current view covered
        # even if the ship stops or the camera jumps.
        target = offset
        if cell == CELL and self.last_view is not None:
            target = tuple(now + max(-BORDER, min(BORDER, now-prev))
                           for now, prev in zip(offset, self.last_view))
        self.last_view = offset if cell == CELL else None
        self.last = elapsed
        self.pending = WORKER.submit(self.render, target, size, cell, tuple(wind), elapsed)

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
        scale = CELL / cell / self.bed.region.spacing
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
        layers = self.bed.sample(ox, oy, w, h, cell)
        if cell != CELL:
            light, foam, facets = chart_light(u, v, t, angle, s)
            pixels = illuminate(layers, light, foam*.86, facets*1.35)
            return Patch(ox, oy, cell, pixels, wave*s)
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
        facets = np.sin(.92*v+.06*u+.48*ripple-1.6*t)+.64*fine
        pixels = illuminate(layers, (9+19*s)*light, foam, facets)
        return Patch(ox, oy, cell, pixels, wave*s)

    def paint(self, art, offset, cell):
        """Only replace deep paint. Keep the lighter shallows, reef flats,
        beach, harbour buildings and every other mark on the chart intact."""
        patch = self.patch
        if patch is None or patch.cell != cell:
            return
        x, y = offset[0]-patch.x, offset[1]-patch.y
        w, h = art.get_size()
        # A late worker can leave a narrow strip beyond the patch. Mirror
        # just that strip until it arrives, keeping the rest world-aligned.
        rows, cols = patch.pixels.shape
        left, top = max(0, -x), max(0, -y)
        right, bottom = max(0, x+w-cols), max(0, y+h-rows)
        if 2*(left+right) >= w or 2*(top+bottom) >= h:
            return  # A distant camera jump needs a fresh patch.
        source = patch.pixels[y+top:y+h-bottom, x+left:x+w-right]
        if left or top or right or bottom:
            source = np.pad(source, ((top, bottom), (left, right)), mode='reflect')
        pixels = pygame.surfarray.pixels2d(art).T
        deep = self.chart.sea.water['deep']
        water = (pixels == art.map_rgb(deep[0])) | (pixels == art.map_rgb(deep[1]))
        water |= pixels == art.map_rgb(deep[2])
        # Fen pools share the innermost sea ink. Leave pools on land alone.
        xs = ((np.arange(w)+offset[0])//cell).clip(0, self.land.shape[1]-1)
        ys = ((np.arange(h)+offset[1])//cell).clip(0, self.land.shape[0]-1)
        water |= (pixels == art.map_rgb(deep[3])) & ~self.land[np.ix_(ys, xs)]
        np.copyto(pixels, source, where=water)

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
