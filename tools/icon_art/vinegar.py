import sys; sys.path.insert(0, __import__('os').path.dirname(__file__))
import numpy as np
from paint import *

c = Canvas()
GLAZE = ramp("#27321a", "#3b4a22", "#51642c", "#6a7f37", "#84994a", "#a3b464", "#c7d38f")
CLAY = ramp("#4a2a18", "#6e3f22", "#8f5630", "#b0703e", "#c98d55")
CLOTH = ramp("#6f5f45", "#8f7d5c", "#ad9b77", "#c8b791", "#ddd0ab", "#efe6c8")
CORD = ramp("#4a3018", "#7a5228", "#a8773c", "#c99a55")
WOOD = ramp("#3d2412", "#5e3a1c", "#7a4c26", "#9a6534", "#b98044", "#d29c5c")
POSCA = ramp("#4a1418", "#6e2224", "#8e3530", "#b05244")
LEAF = ramp("#24401a", "#365e22", "#4f7f2e", "#72a044", "#98c060")

def body(t):
    return np.interp(t, [0, 0.12, 0.35, 0.6, 0.85, 1], [13, 31, 37.5, 35, 29, 24])
lathe(c, 56, 30, 110, body, GLAZE)
ridges = (c.id == 1) & (((c.yy.astype(int)) % 7) == 0) & (c.yy > 40)
c.rgb[ridges] *= 0.88
lathe(c, 56, 108, 114, lambda t: 24 - 2 * t, CLAY)
lathe(c, 56, 20, 34, lambda t: 14 - 2 * np.sin(t * np.pi), GLAZE)
lathe(c, 56, 17, 22, lambda t: 17 + 0 * t, GLAZE)
poly(c, [(36, 20), (42, 11), (56, 7), (70, 11), (76, 20), (80, 34), (74, 30), (69, 38), (63, 31),
         (56, 39), (49, 31), (43, 38), (38, 30), (32, 34)], CLOTH,
     light=0.9 - 0.55 * (c.xx - 34) / 44 - 0.25 * (c.yy - 8) / 27)
lathe(c, 56, 23, 27, lambda t: 20 + 0 * t, CORD)
poly(c, [(74, 25), (80, 29), (83, 41), (80, 42), (77, 31), (73, 28)], CORD, light=0.5)
ellipse(c, 77, 26, 3.5, 3, CORD)
# glossy highlight on the glaze
hl = (((c.xx - 36) / 4) ** 2 + ((c.yy - 60) / 11) ** 2 <= 1) & (c.id == 1)
c.rgb[hl] = c.rgb[hl] * 0.4 + np.array([230, 238, 200]) * 0.6
hl2 = (((c.xx - 34) / 2) ** 2 + ((c.yy - 78) / 3) ** 2 <= 1) & (c.id == 1)
c.rgb[hl2] = c.rgb[hl2] * 0.5 + np.array([230, 238, 200]) * 0.5
# a glaze band round the belly
band = (c.id == 1) & (np.abs(c.yy - 50 - 0.06 * np.abs(c.xx - 56)) < 1.4)
c.rgb[band] *= 0.7
# the cup of posca, with mint
lathe(c, 98, 90, 116, lambda t: 14 - 3 * t, WOOD)
ring = (c.id == c.next - 1) & ((np.abs(c.yy - 97) < 1.2) | (np.abs(c.yy - 109) < 1.2))
c.rgb[ring] = np.array([70, 70, 74])
ellipse(c, 98, 90, 14, 4.5, WOOD)
ellipse(c, 98, 90.6, 11, 3, POSCA)
for (x, y, r) in ((83, 96, 4.5), (87, 91, 4), (80, 90, 3.6)):
    ellipse(c, x, y, r, r * 0.62, LEAF)
c.outline()
c.save(__import__('os').path.join(__import__('os').path.dirname(__file__), '..', '..', 'assets', 'goods', 'vinegar.png'))
