import sys; sys.path.insert(0, __import__('os').path.dirname(__file__))
import numpy as np
from paint import *

c = Canvas()
GLASS = ramp("#2a1a10", "#4a2a14", "#6e3e1a", "#8f5422", "#b06e30", "#d0914a")
CORK = ramp("#5a3a1c", "#80562c", "#a4743e", "#c49458")
WAX = ramp("#4a0e10", "#701a1a", "#982a26", "#c04a3c")
LINEN = ramp("#7a6e5a", "#a39478", "#c4b597", "#dccfb2", "#efe6cf", "#faf5e6")
POT = ramp("#3a2a20", "#5a4230", "#7a5a40", "#9a7654", "#b8946c")
LID = ramp("#3d2412", "#5e3a1c", "#80512a", "#a06a38", "#c08850")
LEAF = ramp("#24401a", "#365e22", "#4f7f2e", "#72a044", "#98c060")
STEM = ramp("#3a3a18", "#5a5a24", "#7a7a34")
RED = ramp("#5a1010", "#8a1c1a", "#b02c26", "#d04a3a")

# a brown glass phial of tincture, behind
lathe(c, 78, 34, 92, lambda t: np.interp(t, [0, 0.25, 0.4, 0.7, 1], [6, 6, 18, 20, 18]), GLASS)
hl = (c.id == 1) & (((c.xx - 70) / 2.5) ** 2 + ((c.yy - 66) / 9) ** 2 <= 1)
c.rgb[hl] = c.rgb[hl] * 0.35 + np.array([250, 220, 170]) * 0.65
lathe(c, 78, 24, 36, lambda t: 6.5 - 1 * t, CORK)
lathe(c, 78, 34, 40, lambda t: 8 + 0 * t, WAX)
# a bundle of herbs, lying across the back right
for i, (x0, y0, x1, y1) in enumerate(((84, 104, 120, 70), (86, 106, 124, 80), (82, 102, 112, 64))):
    t = np.linspace(0, 1, 30)
    for tt in t:
        x, y = x0 + (x1 - x0) * tt, y0 + (y1 - y0) * tt
        if tt > 0.35:
            pass
    poly(c, [(x0, y0), (x1, y1), (x1 + 2, y1 + 1), (x0 + 2, y0 + 1)], STEM, light=0.5)
for (x, y, r, a) in ((112, 70, 6, 0.6), (118, 78, 6, 0.5), (106, 66, 5, 0.6), (120, 70, 5, 0.6),
                     (110, 78, 5.5, 0.55), (116, 86, 5, 0.6), (104, 74, 4.5, 0.6)):
    ellipse(c, x, y, r, r * a, LEAF)
poly(c, [(93, 92), (99, 96), (97, 100), (91, 96)], RED, light=0.6)  # the red thread round the bundle
# a turned wooden salve box, front right
lathe(c, 96, 100, 118, lambda t: 19 + 0 * t, POT)
lathe(c, 96, 94, 104, lambda t: 20 + 0 * t, LID)
ellipse(c, 96, 94, 20, 6, LID)
ellipse(c, 96, 93.5, 6, 2.2, ramp("#5e3a1c", "#a06a38", "#d0a060"))
# a rolled linen bandage, front left, its end trailing
lathe(c, 40, 74, 112, lambda t: 26 + 0 * t, LINEN)
wraps = (c.id == c.next - 1) & (((c.yy.astype(int) - 74) % 9) == 0)
c.rgb[wraps] *= 0.86
ellipse(c, 40, 74, 26, 9, LINEN)
spiral = (c.id == c.next - 1) & (np.abs(np.sqrt(((c.xx - 40) / 26) ** 2 + ((c.yy - 74) / 9) ** 2) * 7 % 1.4 - 0.7) < 0.18)
c.rgb[spiral] *= 0.8
poly(c, [(60, 104), (72, 108), (86, 118), (80, 122), (64, 114), (56, 110)], LINEN,
     light=0.75 - 0.3 * (c.xx - 56) / 30)
# a red cross stitched on the bandage
cross = (c.id > 0) & ((c.xx >= 36) & (c.xx < 44) & (c.yy >= 86) & (c.yy < 104) |
                      (c.xx >= 31) & (c.xx < 49) & (c.yy >= 91) & (c.yy < 99))
c.rgb[cross] = RED[2] * (1 - 0.25 * ((c.xx[cross] - 31) / 18))[:, None]
c.outline()
c.save(__import__('os').path.join(__import__('os').path.dirname(__file__), '..', '..', 'assets', 'goods', 'remedies.png'))
