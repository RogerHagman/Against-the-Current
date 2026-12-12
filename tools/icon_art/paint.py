"""Tiny painter for goods icons in the style of Roger's paintings: 128 px art, upscaled 2x."""
import numpy as np
from PIL import Image

N = 128
rng = np.random.default_rng(1350)  # fixed: the same picture every run


def ramp(*hexes):
    return np.array([[int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in hexes], float)


class Canvas:
    def __init__(self):
        self.rgb = np.zeros((N, N, 3))
        self.a = np.zeros((N, N), bool)
        self.id = np.zeros((N, N), int)
        self.ink = {}
        self.next = 1
        self.yy, self.xx = np.mgrid[0:N, 0:N].astype(float)

    def put(self, mask, light, colors, ink=None, grain=0.022, bands=None):
        """mask: bool; light: 0..1 per pixel; colors: ramp dark->light."""
        light = np.clip(light + rng.normal(0, grain, light.shape), 0, 0.999)
        if bands is not None:
            light = np.clip(light + bands, 0, 0.999)
        idx = (light * len(colors)).astype(int)
        self.rgb[mask] = colors[idx[mask]]
        self.a |= mask
        self.id[mask] = self.next
        self.ink[self.next] = (colors[0] * 0.45 + np.array([42, 26, 16]) * 0.55) if ink is None else np.array(ink, float)
        self.next += 1

    def outline(self):
        out = self.rgb.copy()
        a2 = self.a.copy()
        idp = np.pad(self.id, 1)
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0)):
            nb = idp[1 + dy:N + 1 + dy, 1 + dx:N + 1 + dx]
            # outside pixel next to a shape: outline in that shape's ink
            edge = (self.id == 0) & (nb > 0)
            for k in np.unique(nb[edge]):
                m = edge & (nb == k)
                out[m] = self.ink[k]
                a2 |= m
            # inner seam where a nearer shape (higher id) sits over a farther one
            seam = (self.id > 0) & (nb > self.id)
            for k in np.unique(nb[seam]):
                m = seam & (nb == k)
                out[m] = self.ink[k]
        self.rgb, self.a = out, a2

    def save(self, path, preview=None):
        img = np.zeros((N, N, 4), np.uint8)
        img[..., :3] = np.clip(self.rgb, 0, 255)
        img[..., 3] = self.a * 255
        im = Image.fromarray(img, "RGBA").resize((256, 256), Image.NEAREST)
        im.save(path)
        return im


def lathe(c, cx, top, bottom, radius, colors, light_dir=-0.75, **kw):
    """A turned body (pot, jar, cup): radius(t) for t 0..1 from top to bottom."""
    t = (c.yy - top) / (bottom - top)
    r = np.where((t >= 0) & (t <= 1), radius(np.clip(t, 0, 1)), 0)
    nx = np.where(r > 0, (c.xx + 0.5 - cx) / np.maximum(r, 1e-6), 9)
    mask = np.abs(nx) <= 1
    light = 0.55 + 0.45 * (nx * light_dir) - 0.15 * t + 0.25 * (1 - np.abs(nx)) ** 2
    rim = np.abs(nx) > 0.88
    light = np.where(rim, light - 0.18, light)
    c.put(mask, light, colors, **kw)
    return mask


def ellipse(c, cx, cy, rx, ry, colors, tilt_light=True, **kw):
    dx, dy = (c.xx + 0.5 - cx) / rx, (c.yy + 0.5 - cy) / ry
    d = dx * dx + dy * dy
    mask = d <= 1
    light = 0.6 - 0.35 * dx - 0.35 * dy + 0.15 * (1 - d) if tilt_light else 0.5 + 0 * d
    c.put(mask, light, colors, **kw)
    return mask


def poly(c, pts, colors, light=None, **kw):
    from PIL import ImageDraw
    m = Image.new("L", (N, N), 0)
    ImageDraw.Draw(m).polygon([(float(x), float(y)) for x, y in pts], fill=255)
    mask = np.array(m) > 0
    if light is None:
        light = 0.75 - 0.4 * (c.xx - min(x for x, _ in pts)) / max(1, max(x for x, _ in pts) - min(x for x, _ in pts))
    c.put(mask, light if np.ndim(light) else np.full((N, N), light), colors, **kw)
    return mask
