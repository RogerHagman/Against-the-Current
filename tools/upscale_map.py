"""Upscale a hand-drawn tile chart by a whole factor: smooth coasts with a little wander, ground carried over
from the nearest old tile, reef flats likewise, port markers at the centre of their old tile with water round."""
import sys
import numpy as np
sys.path.insert(0, '.')
from sailing import LAND_TILES, WATER_TILES

def bilinear(field, f):
    h, w = field.shape
    ys = (np.arange(h * f) + 0.5) / f - 0.5
    xs = (np.arange(w * f) + 0.5) / f - 0.5
    y0 = np.clip(np.floor(ys).astype(int), 0, h - 1); y1 = np.clip(y0 + 1, 0, h - 1)
    x0 = np.clip(np.floor(xs).astype(int), 0, w - 1); x1 = np.clip(x0 + 1, 0, w - 1)
    ty = np.clip(ys - np.floor(ys), 0, 1)[:, None]; tx = np.clip(xs - np.floor(xs), 0, 1)[None, :]
    a = field[np.ix_(y0, x0)]; b = field[np.ix_(y0, x1)]; c = field[np.ix_(y1, x0)]; d = field[np.ix_(y1, x1)]
    return (a * (1 - tx) + b * tx) * (1 - ty) + (c * (1 - tx) + d * tx) * ty

def smooth_noise(shape, cell, rng):
    h, w = shape
    g = rng.uniform(-1, 1, (h // cell + 3, w // cell + 3))
    return bilinear(g, cell)[:h, :w]

def upscale(rows, f, seed=7):
    rng = np.random.default_rng(seed)
    h, w = len(rows), len(rows[0])
    grid = np.array([list(r) for r in rows])
    land = np.isin(grid, list(LAND_TILES)).astype(float)
    reef = (grid == '%').astype(float)
    H, W = h * f, w * f
    wander = smooth_noise((H, W), 3 * f, rng) * 0.16 + smooth_noise((H, W), f, rng) * 0.07
    new_land = bilinear(land, f) + wander > 0.5
    new_reef = (bilinear(reef, f) + wander * 0.8 > 0.5) & ~new_land
    # Ground: the old tile under a slightly wandered point, or the nearest old land tile.
    yy, xx = np.mgrid[0:H, 0:W]
    jx = smooth_noise((H, W), 2 * f, rng) * f * 0.6; jy = smooth_noise((H, W), 2 * f, rng) * f * 0.6
    oy = np.clip(((yy + 0.5 + jy) / f).astype(int), 0, h - 1); ox = np.clip(((xx + 0.5 + jx) / f).astype(int), 0, w - 1)
    kind = grid[oy, ox].copy()
    bad = new_land & ~np.isin(kind, list(LAND_TILES))
    for y, x in zip(*np.nonzero(bad)):
        cy, cx = y // f, x // f
        best = None
        for r in range(1, 4):
            for dy in range(-r, r + 1):
                for dx in range(-r, r + 1):
                    ny, nx = cy + dy, cx + dx
                    if 0 <= ny < h and 0 <= nx < w and grid[ny, nx] in LAND_TILES:
                        dist = (ny * f + f / 2 - y) ** 2 + (nx * f + f / 2 - x) ** 2
                        if best is None or dist < best[0]:
                            best = (dist, grid[ny, nx])
            if best:
                break
        kind[y, x] = best[1] if best else '.'
    out = np.where(new_land, kind, np.where(new_reef, '%', '~'))
    # Markers: water round them, the marker in the middle of its old tile.
    for y in range(h):
        for x in range(w):
            c = rows[y][x]
            if c in LAND_TILES or c in WATER_TILES:
                continue
            cy, cx = y * f + f // 2, x * f + f // 2
            for dy in range(-f, f + 1):
                for dx in range(-f, f + 1):
                    if dx * dx + dy * dy <= (f * 0.8) ** 2 and 0 <= cy + dy < H and 0 <= cx + dx < W \
                            and out[cy + dy, cx + dx] in LAND_TILES:
                        out[cy + dy, cx + dx] = '~'
            out[cy, cx] = c
    return [''.join(r) for r in out]

if __name__ == '__main__':
    src, dst, f = sys.argv[1], sys.argv[2], int(sys.argv[3])
    rows = open(src).read().split('\n')
    rows = [r for r in rows if r]
    big = upscale(rows, f)
    open(dst, 'w').write('\n'.join(big) + '\n')
    print(len(big[0]), 'x', len(big))
