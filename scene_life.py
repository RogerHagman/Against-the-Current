"""Life in the painted scenes: small things that move over a painting, on the game's 3-pixel grid.

Only small things move: flames, a candle, steam off the bowls, snow past a window, a cat. The light of a room
never pulses (big areas of light that brighten and dim are hard on the eyes), so the fire's glow on the walls
stays as painted and only the tongues of flame change.

A scene's life is a function life(canvas, rect, tick, painting) that draws over the painting already blitted at
rect; tick counts tenths of a second. Places are in art pixels (a third of the scene's pixels).
"""
from math import sin
from random import Random

import pygame

from market_art import PIXEL, outline

CAT = ((48, 46, 52), (30, 28, 34), (234, 232, 226))  # a black and white cat: coat, shade, white
EYE = (150, 200, 60)
CAT_LOOP = 200  # tenths of a second: twenty seconds from the floor to the mantel and back


def cat_at(t, home, foot, ledge, mantel, warm):
    """Where the cat is and what it's doing over a loop: asleep by the hearth, it wakes and stretches, pads to
    the wall, leaps up onto the mantel beam, walks out over the fire and curls up in the warmth; later it jumps
    down and goes back to its place. Returns x, feet y, pose, facing (-1 left, 1 right)."""
    t %= CAT_LOOP
    if t < 30:
        return home, foot, "sleep", 1
    if t < 42:
        return home, foot, "stretch" if t < 36 else "sit", -1
    if t < 52:  # pad to below the beam's end
        return home + (t - 42) * (ledge - home) // 10, foot, f"walk{(t // 2) % 2}", -1 if ledge < home else 1
    if t < 62:  # the leap: up in an arc onto the beam
        k = (t - 52) / 10
        return ledge, round(foot + (mantel - foot) * k - 16 * 4 * k * (1 - k)), "leap", 1
    if t < 80:  # along the beam to the middle, over the fire
        return ledge + (t - 62) * (warm - ledge) // 18, mantel, f"walk{(t // 2) % 2}", 1
    if t < 160:
        return warm, mantel, "sleep" if t > 88 else "sit", -1
    if t < 176:  # back along the beam
        return warm + (t - 160) * (ledge - warm) // 16, mantel, f"walk{(t // 2) % 2}", -1
    if t < 186:  # down to the floor
        k = (t - 176) / 10
        return ledge, round(mantel + (foot - mantel) * k - 6 * 4 * k * (1 - k)), "leap", -1
    return ledge + (t - 186) * (home - ledge) // 14, foot, f"walk{(t // 2) % 2}", 1


def cat(layer, x, y, pose, facing, tick):
    """The cat, feet at y, its head toward facing."""
    coat, dark, light = CAT
    f = facing
    if pose == "sleep":  # curled in a loaf, the flank rising and falling
        breathe = (tick // 8) % 2
        pygame.draw.ellipse(layer, coat, (x - 6, y - 5 - breathe, 12, 5 + breathe))
        pygame.draw.line(layer, light, (x - 3, y - 1), (x + 2, y - 1))  # white paws tucked under
        pygame.draw.rect(layer, coat, (x + 4 * f - 2, y - 5, 4, 4))
        layer.set_at((x + 4 * f - 1, y - 6), coat)
        layer.set_at((x + 4 * f + 1, y - 6), coat)
        layer.set_at((x + 4 * f, y - 3), light)  # the white muzzle
        layer.set_at((x + 4 * f + f, y - 3), light)
        return
    if pose in ("sit", "stretch"):
        if pose == "sit":
            pygame.draw.polygon(layer, coat, ((x - 3, y), (x - 2, y - 7), (x + 2, y - 7), (x + 4, y)))
            pygame.draw.line(layer, dark, (x + 3, y - 1), (x + 2, y - 6))
            pygame.draw.rect(layer, light, (x - 1 + f, y - 6, 2, 5))  # the white shirt-front
            pygame.draw.line(layer, light, (x - 2, y - 1), (x + 2, y - 1))  # white paws
            head = (x + f, y - 10)
        else:  # front low, rear up
            pygame.draw.polygon(layer, coat, ((x - 6 * f, y), (x - 5 * f, y - 6), (x + 3 * f, y - 3), (x + 5 * f, y)))
            head = (x + 5 * f, y - 4)
        pygame.draw.rect(layer, coat, (head[0] - 2, head[1], 5, 4))
        layer.set_at((head[0] - 2, head[1] - 1), coat)
        layer.set_at((head[0] + 2, head[1] - 1), coat)
        layer.set_at((head[0] + f, head[1] + 1), EYE)
        pygame.draw.rect(layer, light, (head[0] - 1 + f, head[1] + 2, 2, 2))
        sway = (tick // 5) % 3 - 1
        pygame.draw.line(layer, coat, (x - 3 * f, y - 1), (x - 6 * f, y - 4 + sway))
        return
    stride = 1 if pose.endswith("1") else 0
    body_y = y - 6 if pose != "leap" else y - 5
    pygame.draw.ellipse(layer, coat, (x - 5, body_y, 11, 4))
    pygame.draw.line(layer, light, (x - 2, body_y + 3), (x + 3, body_y + 3))  # the white belly
    if pose == "leap":  # stretched out, legs fore and aft
        pygame.draw.line(layer, coat, (x + 4 * f, body_y + 2), (x + 8 * f, body_y + 4))
        pygame.draw.line(layer, coat, (x - 4 * f, body_y + 2), (x - 8 * f, body_y + 4))
    else:
        for leg, phase in ((x - 4, 0), (x - 2, 1), (x + 2, 0), (x + 4, 1)):
            off = stride if phase else -stride
            pygame.draw.line(layer, dark if phase else coat, (leg, body_y + 3), (leg + off, y - 1))
            layer.set_at((leg + off, y - 1), light)  # white socks
    hx = x + 6 * f
    pygame.draw.rect(layer, coat, (hx - 2, body_y - 3, 5, 4))
    layer.set_at((hx - 2, body_y - 4), coat)
    layer.set_at((hx + 2, body_y - 4), coat)
    layer.set_at((hx + f, body_y - 2), EYE)
    pygame.draw.rect(layer, light, (hx - 1 + f, body_y - 1, 2, 2))
    pygame.draw.line(layer, coat, (x - 5 * f, body_y + 1), (x - 8 * f, body_y - 3))  # the tail up


def flame_frames(painting, box, count=6, seed="flames", keep=(), unit=PIXEL, hot=((255, 170, 60), (70, 90, 70))):
    """Frames of a painted fire whose tongues rise and fall: inside box (art pixels), each pair of columns of
    flame reaches a grid cell or two higher than painted, or stays, from frame to frame. Only flame pixels move; the glow on
    the walls stays as painted. keep: rects (art pixels, in the scene) of what stands in front of the fire,
    such as a head of hair the colour of flame, which neither moves nor is drawn over. unit: the size of box's
    pixels and of a tongue's step, in scene pixels (1 for a small flame in a painting at full size); hot: the
    flame's colour and how far from it a pixel may be."""
    rnd = Random(seed)
    x0, y0, w, h = (v * unit for v in box)
    area = painting.subsurface((x0, y0, w, h)).copy()
    hot = pygame.mask.from_threshold(area, hot[0], (*hot[1], 255))
    still = pygame.Mask((w, h))
    for kx, ky, kw, kh in keep:
        still.draw(pygame.Mask((kw * unit, kh * unit), fill=True), (kx * unit - x0, ky * unit - y0))
    hot.erase(still, (0, 0))
    frames = []
    for _ in range(count):
        frame = area.copy()
        for cx in range(0, w, unit * 2):
            lift = rnd.choice((0, 0, 1, 1, 2)) * unit  # this pair of columns' tongues reach higher
            if not lift:
                continue
            for x in range(cx, min(w, cx + unit * 2)):
                for y in range(h - lift):
                    if hot.get_at((x, y + lift)) and not still.get_at((x, y)):
                        frame.set_at((x, y), area.get_at((x, y + lift)))
        frames.append(frame)
    return frames


def cell(canvas, rect, x, y, colour):
    """Fill one art pixel at (x, y) of the scene drawn at rect."""
    canvas.fill(colour, (rect.x + x * PIXEL, rect.y + y * PIXEL, PIXEL, PIXEL))


class NorthernInn:
    """The northern inn's painting: a fire under a great plastered hood, a wall candle, a lantern down the
    passage, steaming bowls on the tray and the table, a window onto the snowy town, and the black and white cat
    who sleeps on the hearth and climbs up onto the hood's beam over the fire.

    The painting is Roger's, drawn at the scene's full size rather than on the 3-pixel grid; places here are
    still in art pixels (a third of the scene's), except the two small lights, which are in scene pixels."""
    FIRE = (20, 92, 19, 22)  # the fireplace's mouth, where the flames are
    IN_FRONT = ((35, 106, 15, 20),)  # the serving girl's head, her hair the colour of the flames
    HEARTH = pygame.Rect(31, 335, 47, 29)  # scene pixels: where the cat is painted asleep
    BRICKS = 30  # scene pixels: the hearth's stones repeat at this step, to lay the floor under the painted cat
    PILLAR = 46  # left of this, above the hearth's edge, is the brick jamb, which the painted cat doesn't cover
    CANDLE = (203, 145)  # scene pixels: the wall candle's flame, its top
    LANTERN = pygame.Rect(374, 242, 6, 10)  # scene pixels: the flame in the passage lantern's glass
    STEAM = ((63, 115), (71, 116), (27, 146), (58, 148))  # the tray's bowls and the table's
    WINDOW = pygame.Rect(74, 42, 33, 21)
    CAT = dict(home=18, foot=120, ledge=12, mantel=67, warm=28)

    def __init__(self):
        self.made = None

    def make(self, painting):
        self.made = painting
        self.flames = flame_frames(painting, self.FIRE, keep=self.IN_FRONT)
        # the hearth without its painted cat, who is drawn moving instead: each stone carried along from the right
        floor = painting.subsurface(self.HEARTH.inflate(self.BRICKS, 0).move(self.BRICKS // 2, 0)).copy()
        for y in range(self.HEARTH.height):
            first = 0 if self.HEARTH.y + y >= 344 else self.PILLAR - self.HEARTH.x
            for x in range(self.HEARTH.width - 1, first - 1, -1):
                floor.set_at((x, y), floor.get_at((x + self.BRICKS, y)))
        self.floor = floor.subsurface((0, 0, self.HEARTH.width, self.HEARTH.height)).copy()
        # where the window shows the sky, snow may fall
        sky = pygame.mask.from_threshold(painting, (176, 190, 214), (40, 40, 40, 255))
        self.panes = {(x, y) for x in range(self.WINDOW.left, self.WINDOW.right)
                      for y in range(self.WINDOW.top, self.WINDOW.bottom)
                      if sky.get_at((x * PIXEL + 1, y * PIXEL + 1))}

    def __call__(self, canvas, rect, tick, painting):
        if self.made is not painting:
            self.make(painting)
        canvas.blit(self.floor, (rect.x + self.HEARTH.x, rect.y + self.HEARTH.y))
        x, y, w, h = self.FIRE
        canvas.blit(self.flames[(tick // 2) % len(self.flames)], (rect.x + x * PIXEL, rect.y + y * PIXEL))
        # the candle's flame leans and stands: a few pixels at its tip
        cx, cy = self.CANDLE
        lean = (0, 0, 1, 0, -1, 0)[(tick // 3) % 6]
        canvas.fill((240, 140, 40), (rect.x + cx + lean, rect.y + cy - 2, 2, 2))
        canvas.fill((255, 214, 110), (rect.x + cx, rect.y + cy, 2, 3))
        # the lantern's flame, small behind its glass, stirs
        lantern = self.LANTERN.move(rect.topleft)
        stir = (0, 1, 0, 2, 1, 0, 1)[(tick // 2) % 7]
        canvas.fill((255, 238, 150), (lantern.x + 2, lantern.y + 2 + stir, 2, lantern.height - 4 - stir))
        # steam off the bowls: a few faint puffs rising and swaying
        steam = pygame.Surface((PIXEL, PIXEL), pygame.SRCALPHA)
        for index, (bx, by) in enumerate(self.STEAM):
            for puff in range(3):
                age = (tick + index * 7 + puff * 6) % 18
                sx = bx + round(sin((tick + puff * 9) / 5 + index) * 1.2)
                steam.fill((240, 236, 228, 120 - age * 6))
                canvas.blit(steam, (rect.x + sx * PIXEL, rect.y + (by - age // 2) * PIXEL))
        # snow drifting down past the window, only where the panes show sky
        for flake in range(16):
            fx = self.WINDOW.left + (flake * 13 + (tick // 7 + flake) % 3) % self.WINDOW.width
            fy = self.WINDOW.top + (flake * 5 + tick // 3) % self.WINDOW.height
            if (fx, fy) in self.panes:
                cell(canvas, rect, fx, fy, (236, 240, 248))
        # the cat
        layer = pygame.Surface((rect.width // PIXEL, rect.height // PIXEL), pygame.SRCALPHA)
        x, y, pose, facing = cat_at(tick, **self.CAT)
        x = max(12, min(layer.get_width() - 12, x))  # the whole cat, tail and legs, stays in the picture
        cat(layer, x, y, pose, facing, tick)
        canvas.blit(pygame.transform.scale(outline(layer), rect.size), rect)


class BackRoom:
    """The inn's back room, where a sailor or an old seadog sits over his cup (Roger's paintings, at the scene's
    full size; places in scene pixels): the hanging lantern's flame and the shelf candle's stir, and snow drifts
    past the leaded window onto the town. The lantern's glow on the beams stays as painted."""
    LANTERN = (330, 166, 16, 26)  # the flame behind the lantern's glass
    CANDLE = (279, 196, 9, 16)
    WINDOW = pygame.Rect(150, 173, 80, 47)
    PANE = ((70, 96, 160), (60, 60, 80))  # the night sky's blue through the leading

    def __init__(self):
        self.made = None

    def make(self, painting):
        self.made = painting
        self.lantern = flame_frames(painting, self.LANTERN, seed="lantern", unit=1,
                                    hot=((255, 214, 120), (20, 60, 90)))
        self.candle = flame_frames(painting, self.CANDLE, seed="candle", unit=1, hot=((255, 200, 110), (20, 70, 100)))
        sky = pygame.mask.from_threshold(painting, self.PANE[0], (*self.PANE[1], 255))
        self.panes = {(x, y) for x in range(self.WINDOW.left, self.WINDOW.right, 2)
                      for y in range(self.WINDOW.top, self.WINDOW.bottom) if sky.get_at((x, y))}

    def __call__(self, canvas, rect, tick, painting):
        if self.made is not painting:
            self.made = None
            self.make(painting)
        for frames, (x, y, _, _), pace in ((self.lantern, self.LANTERN, 2), (self.candle, self.CANDLE, 3)):
            canvas.blit(frames[(tick // pace) % len(frames)], (rect.x + x, rect.y + y))
        for flake in range(22):  # snow falling past the window, only where the panes show the night
            fx = self.WINDOW.left + (flake * 23 + (tick // 6 + flake) % 4) % self.WINDOW.width
            fy = self.WINDOW.top + (flake * 11 + tick // 2) % self.WINDOW.height
            if (fx - fx % 2, fy) in self.panes:
                canvas.fill((226, 234, 246), (rect.x + fx, rect.y + fy, 2, 2))


LIVES = {"inn-north.png": NorthernInn(), "backroom-north-seadog.png": BackRoom(),
         "backroom-north-seadog-2.png": BackRoom(), "backroom-north-sailor.png": BackRoom(),
         "backroom-north-merchant.png": BackRoom(), "backroom-north-empty.png": BackRoom()}
