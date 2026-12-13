"""World-anchored colour and relief for the retraced sailing charts."""
from dataclasses import dataclass

import numpy as np

from gamedata import load

REGIONS = load("water")
GRAIN = np.random.default_rng(2031).standard_normal((512, 512), dtype="f")


def interpolate(grid, cell, width, height):
    """Bilinear interpolation from tile centres to art pixels."""
    def axis(n):
        index, fraction = np.divmod(2*np.arange(n)+cell, 2*cell)
        return index, fraction.astype('f') / (2*cell)

    x, u = axis(width)
    y, v = axis(height)
    lines = grid[:, x] * (1-u) + grid[:, x+1] * u
    return lines[y] * (1-v[:, None]) + lines[y+1] * v[:, None]


def unit(x):
    return np.clip(x, 0, 1)


def offshore(land, flats):
    """Distance from dry ground in tiles, including the small skerries.
    Cap the falloff at 20 tiles. A chart edge isn't a beach.
    """
    distance = np.where(land, 0, 20).astype('f')
    distance[flats] = .65
    for _ in range(20):
        pad = np.pad(distance, 1, mode="edge")
        along = np.minimum(pad[1:-1, :-2], pad[1:-1, 2:])
        across = np.minimum(pad[:-2, 1:-1], pad[2:, 1:-1])
        diagonal = np.minimum(np.minimum(pad[:-2, :-2], pad[2:, 2:]),
                              np.minimum(pad[2:, :-2], pad[:-2, 2:]))
        distance = np.minimum(distance, np.minimum(1 + np.minimum(along, across), 1.414 + diagonal))
    return distance


def smooth(x):
    a = unit(x)
    return a*a*(3-2*a)


def noise(x, y, period):
    """Sample the same grain at every camera origin, including negative borders."""
    def axis(p):
        p = p / period
        i = np.floor(p)
        return i.astype(int) % len(GRAIN), smooth(p-i)

    i, u = axis(x)
    j, v = axis(y)
    lines = GRAIN[:, i]*(1-u) + GRAIN[:, (i+1) % len(GRAIN)]*u
    return lines[j]*(1-v[:, None]) + lines[(j+1) % len(GRAIN)]*v[:, None]


def blur(grid):
    p = np.pad(grid, 1, mode="edge")
    rows = (p[:, :-2] + 2*p[:, 1:-1] + p[:, 2:]) * .25
    return (rows[:-2] + 2*rows[1:-1] + rows[2:]) * .25


@dataclass(frozen=True)
class Water:
    palette: list
    shine: float
    clarity: float
    spacing: float = 1

    def __post_init__(self):
        if not (0 <= self.shine <= 1 and 0 <= self.clarity <= 1 and .5 <= self.spacing <= 2):
            raise ValueError("Check shine, clarity and spacing in data/water.toml")
        if len(self.palette) != 5 or any(len(bytes.fromhex(c)) != 3 for c in self.palette):
            raise ValueError("Water needs five RRGGBB colours")

    def colours(self, depth, mid, fine):
        k = 1-np.exp(-depth/(23+8*self.clarity))
        level = 4*unit(k+self.clarity*.026*mid+.009*fine)
        i = np.minimum(level.astype(int), 3)
        f = level-i.astype('f')
        for channel in zip(*(bytes.fromhex(c) for c in self.palette)):
            ramp = np.array(channel, dtype='f')
            yield ramp[i]*(1-f) + ramp[i+1]*f


class Seabed:
    """One bounded cache per chart. Only the wave worker reads or replaces it."""
    def __init__(self, chart, land, flats):
        region = REGIONS[chart.sea.key].copy()
        ports = region.pop('ports', {})
        self.region = Water(**region)
        self.ports = []
        for port in chart.ports:
            if port.name in ports:
                settings = ports[port.name].copy()
                radius = settings.pop('radius')
                if radius <= 0 or 'spacing' in settings:
                    raise ValueError(f"Check radius and regional spacing for {port.name}")
                dx, dy = settings.pop('offset', (0, 0))
                self.ports.append((port.x+dx, port.y+dy, radius, Water(**(region | settings))))
        self.shore = offshore(land, flats) - .5
        south, east = (g[1:-1, 1:-1] for g in np.gradient(np.pad(self.shore, 1, mode="edge")))
        self.slope = east+.7*south
        self.shelf = self.shore
        for _ in range(4):
            self.shelf = blur(self.shelf)
        self.cache = None

    def sample(self, ox, oy, w, h, cell):
        if self.cache is not None:
            x, y, scale, layers = self.cache
            height, width = layers[0].shape
        if (self.cache is None or scale != cell or ox < x or oy < y
                or ox+w > x+width or oy+h > y+height):
            margin = 32
            x, y = ox-margin, oy-margin
            layers = self.refresh(x, y, w+2*margin, h+2*margin, cell)
            self.cache = x, y, cell, layers
        return tuple(layer[oy-y:oy-y+h, ox-x:ox-x+w] for layer in layers)

    def refresh(self, x, y, w, h, cell):
        """Keep the seabed under the camera. Rebuilding the whole view on
        every scroll can stall the wave worker long enough to lose its lead.
        """
        if self.cache is None or self.cache[2] != cell:
            return self.build(x, y, w, h, cell)
        ox, oy, _, old = self.cache
        rows, cols = old[0].shape
        left, right = max(x, ox), min(x+w, ox+cols)
        top, bottom = max(y, oy), min(y+h, oy+rows)
        if left >= right or top >= bottom:
            return self.build(x, y, w, h, cell)

        layers = tuple(np.empty((h, w), dtype=a.dtype) for a in old)
        for dest, src in zip(layers, old):
            dest[top-y:bottom-y, left-x:right-x] = src[top-oy:bottom-oy, left-ox:right-ox]
        for x0, y0, x1, y1 in ((x, y, x+w, top), (x, bottom, x+w, y+h),
                               (x, top, left, bottom), (right, top, x+w, bottom)):
            if x1 > x0 and y1 > y0:
                strip = self.build(x0, y0, x1-x0, y1-y0, cell)
                for dest, src in zip(layers, strip):
                    dest[y0-y:y1-y, x0-x:x1-x] = src
        return layers

    def build(self, ox, oy, w, h, cell):
        tx, ty = ox//cell-1, oy//cell-1
        xs = np.arange(tx, tx+w//cell+4).clip(0, self.shore.shape[1]-1)
        ys = np.arange(ty, ty+h//cell+4).clip(0, self.shore.shape[0]-1)

        def sample(grid):
            field = interpolate(grid[np.ix_(ys, xs)], cell, w+cell, h+cell)
            return field[oy%cell:oy%cell+h, ox%cell:ox%cell+w]

        x = (np.arange(w, dtype='f')+ox)/cell
        y = (np.arange(h, dtype='f')+oy)/cell
        bank = noise(x, y, 4.7)
        mid = noise(x, y, .97)
        fine = noise(x, y, .13)
        shore = np.maximum(0, sample(self.shore)+.055*mid+.023*fine)
        # Light from the north-west. Estimate the overhang from the local slope.
        shade = unit(.5-shore*1.6)*unit(.6+sample(self.slope))
        depth = np.maximum(0, 7*(.66*shore+.34*sample(self.shelf))*(1+.09*bank+.04*mid))
        near = smooth(shore*.7)
        base = list(self.region.colours(depth, mid, fine))
        shine, clarity = self.region.shine, self.region.clarity
        for px, py, radius, local in self.ports:
            if x[-1] < px-radius or x[0] > px+radius or y[-1] < py-radius or y[0] > py+radius:
                continue
            distance = np.hypot(x-px, y[:, None]-py)
            weight = smooth(1.5*(1-distance/radius))
            for channel, tint in zip(base, local.colours(depth, mid, fine)):
                channel += weight*(tint-channel)
            shine = shine + weight*(local.shine-shine)
            clarity = clarity + weight*(local.clarity-clarity)

        # A dark cut paired with a pale lip. Both fade well before the open sea.
        level = np.sqrt(depth+.2)*.94 + .017*fine
        weight = unit(1-depth/48)*unit(.68+.15*bank)
        cut = unit(1-abs((level+.12) % 1-.5)*6.8)*weight*.38
        lip = unit(1-abs((level-.01) % 1-.5)*10)*weight*.36
        sand = (1-smooth(depth/31))*unit(.14+.55*mid+.29*fine)*.65*clarity
        texture = 2.35*bank+1.25*mid+.9*fine
        for channel, bottom, dark, pale in zip(base, (188,166,107), (8,38,53), (208,231,196)):
            channel += texture
            channel += (bottom-channel)*sand
            channel += (dark-channel)*cut
            channel += (pale-channel)*lip
            channel += (dark-channel)*shade
        sun = shine*unit(1.4*bank+.3*mid-.45)*near
        return (*base, near, smooth(depth/48), sun, fine)
