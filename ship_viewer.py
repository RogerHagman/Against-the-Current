"""A dry run of the shipyard models. No voyage, crew costs or save state involved."""
from math import cos, hypot, pi, radians, sin
from random import Random

import pygame
from pygame import Rect, Vector2

import audio
import save
import ships
from deck_watch import (AT_YARD, CALL, MUSTER, ORDERS, REEF_TIME, TACK_ARC, TACK_TIME, TIED,
                        HELM_OVER, TACK_CALL, TURN_END, aft, ease, reef_stage, tack_fraction, work_rigs)
import ui
import viewer_art
from viewer_models import FLEET
from vessels import SAIL_SETTINGS, SAIL_SPREAD

WATER = Rect(42, 138, 1790, 1000)
PANEL = Rect(1856, 126, 680, 1024)
SPREAD = (0, *SAIL_SPREAD)
SAILS = ("Furled", *SAIL_SETTINGS)
WINDS = {"Port": 110, "Starboard": -110, "Astern": 0, "Head on": 180}
ACTIONS = ("On watch", "Haul bowlines", "Reef drill", "Under strain", *ORDERS)


def sea():
    """Sunlit streaks on deep water, painted once behind the model."""
    area = pygame.Surface(WATER.size)
    for y in range(WATER.height):
        area.fill((20 + y // 65, 60 + y // 26, 77 + y // 32), (0, y, WATER.width, 1))
    rng = Random(31)
    for _ in range(4200):
        x, y = rng.randrange(WATER.width), rng.randrange(WATER.height)
        tint = rng.choice(((48, 104, 119), (29, 75, 91), (42, 92, 111)))
        area.fill(tint, (x, y, rng.randrange(5, 32), 2))
    return area


class ShipViewer:
    def __init__(self, fonts, backdrop):
        self.fonts = fonts
        self.background = backdrop.copy()
        self.background.blit(sea(), WATER)
        pygame.draw.rect(self.background, ui.BRASS, WATER.inflate(8, 8), 4)
        self.background.blit(ui.framed_panel(PANEL.size, 37)[0], PANEL)
        self.tiles = []
        self.sizes = []
        self.sterns = []
        for i, ship in enumerate(FLEET):
            model = ship.build(110)
            self.sterns.append(-model.waterline[0].x)
            image, _ = viewer_art.render(model, 0, 22, 0, 0, 3)
            tile = Rect(40 + i * 2480 // len(FLEET), 1170, 2480 // len(FLEET) - 6, 174)
            thumb = image.get_rect().fit(tile.inflate(-24, -26))
            self.tiles.append((tile, pygame.transform.scale(image, thumb.size)))
            # For each height keep the widest sweep of any spar or plank around the mast.
            # Fit the whole turn at full sail, so the camera stays put while she reefs.
            sweep = {}
            for angle in WINDS.values():
                for points, _, _, _ in ship.build(angle).faces:
                    for p in points:
                        z = round(p.z)
                        sweep[z] = max(sweep.get(z, 0), hypot(p.x, p.y))
            self.sizes.append(sweep)
        self.buttons = {"Back   Esc": Rect(2240, 26, 276, 76)}
        for labels, top in ((SAILS[::-1], 216), (tuple(WINDS), 485), (ACTIONS, 695)):
            for i, name in enumerate(labels):
                width = 596 if i == len(labels) - 1 and len(labels) % 2 else 292
                self.buttons[name] = Rect(1898 + i % 2 * 304, top + i // 2 * 69, width, 61)
        for i, name in enumerate(("Turn", "Pause", "Reset")):
            self.buttons[name] = Rect(1898 + i * 202, 1024, 192, 76)
        self.buttons["Helm"] = Rect(866, 1031, 180, 76)
        self.buttons["Aloft"] = Rect(1058, 1031, 180, 76)
        self.buttons["Deck"] = Rect(1250, 1031, 180, 76)
        self.buttons["Fit"] = Rect(1442, 1031, 180, 76)
        for i, name in enumerate(("-", "+")):
            self.buttons[name] = Rect(1634 + i * 86, 1031, 76, 76)
        self.channel = None
        self.follow = False
        self.hover = None
        self.drag = None
        self.last = pygame.time.get_ticks()
        self.index = next(i for i, ship in enumerate(FLEET) if ship.key == "cog")
        self.reset()

    @property
    def reef_time(self):
        return self.action_time - (MUSTER if self.action == "All hands" else 0)

    def stop_order(self):
        self.follow = False
        if self.channel is not None:
            self.channel.stop()
            self.channel = None

    def call(self):
        about = self.action == "Ready about"
        if not about:
            self.focus_deck(caller=True)
            self.follow = True
            self.opening = self.zoom, self.pan.copy()
        volume = audio.saved_volume(save.folder())
        if not volume:
            return
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            # SDL can retain the voyage's reserved channels across a mixer restart,
            # even when pygame has reset the channel count to eight.
            first = len(audio.BEDS)
            if pygame.mixer.get_num_channels() <= first:
                pygame.mixer.set_num_channels(first + 1)
            for index in range(first, pygame.mixer.get_num_channels()):
                channel = pygame.mixer.Channel(index)
                if not channel.get_busy():
                    sound = pygame.mixer.Sound(audio.AUDIO / ("ready-about.ogg" if about else "all-hands.ogg"))
                    sound.set_volume(.8 * volume)
                    channel.play(sound)
                    self.channel = channel
                    break
        except (pygame.error, OSError):
            pass  # The caption and gesture also work without a sound device.

    def reset(self):
        self.stop_order()
        self.yaw, self.tilt, self.zoom = 10, 22, 1.0
        self.lock_view = False
        self.track_yard = False
        self.pan = Vector2()
        self.wind = "Port"
        self.action = "On watch"
        self.target = 4
        self.reef_from = None
        self.spread = 1.0
        self.paused = self.turning = False
        self.elapsed = self.action_time = 0.0
        self.cache = {}

    @property
    def raft(self):
        return FLEET[self.index].key == "raft"

    def select(self, index):
        self.stop_order()
        if self.action in ORDERS:
            if self.reef_from is not None:
                self.spread = self.reef_from
                self.target = min(range(len(SPREAD)), key=lambda i: abs(SPREAD[i]-self.spread))
                self.reef_from = None
            self.action = "On watch"
        self.index = index % len(FLEET)
        self.lock_view = False
        self.track_yard = False
        self.pan.update(0, 0)
        self.zoom = 1
        self.cache.clear()
        if self.raft:
            self.reef_from = None
            self.action, self.target, self.spread = "On watch", 4, 1.0

    def enabled(self, name):
        return not (self.raft and name in (*SAILS, "Aloft", "Haul bowlines", "Reef drill", *ORDERS))

    def command(self, name):
        if not self.enabled(name):
            return
        # Picking the reef during the muster keeps the same crew, camera and sound cue.
        if self.action == "All hands" and self.reef_time < AT_YARD and self.reef_from is not None:
            if name == "Reef drill" or (name in SAILS and SPREAD[SAILS.index(name)] < self.reef_from):
                self.target = 1 if name == "Reef drill" else SAILS.index(name)
                return
        if name in SAILS or name in ACTIONS or (name in WINDS and self.action == "Ready about"):
            self.stop_order()
            self.reef_from = None
        if name in ("Fit", "Deck", "Helm", "Turn", "Aloft", "All hands"):
            self.follow = False
            self.track_yard = name == "Aloft"
            self.lock_view = name in ("Helm", "Deck", "Aloft")
        if name in SAILS:
            self.target = SAILS.index(name)
            if self.spread != SPREAD[self.target]:
                self.reef_from = self.spread
            self.action = "On watch"
            self.action_time = 0
            self.paused = False
        elif name in WINDS:
            self.wind = name
            if self.track_yard:
                self.focus_yard()
            if self.action == "Ready about":
                self.action = "On watch"
        elif name in ACTIONS:
            self.action = name
            self.action_time = 0
            self.paused = False
            if name == "All hands":
                if self.spread > SPREAD[1]:
                    # Respect a smaller sail already ordered, otherwise take in all three reefs.
                    self.reef_from = self.spread
                    if not 0 < SPREAD[self.target] < self.spread:
                        self.target = 1
                self.call()
            elif name == "Ready about":
                self.start_wind = self.wind if self.wind in ("Port", "Starboard") else "Port"
                self.wind = self.start_wind
                self.turning = False
                if not self.target:
                    self.target = 4
                self.call()
            elif name == "Reef drill":
                self.reef_from = self.spread
                self.target = 1 if self.spread > 0.5 else 4
            elif name != "On watch" and not self.target:
                self.target = 4
        elif name == "Pause":
            self.paused = not self.paused
            if self.channel:
                if self.paused:
                    self.channel.pause()
                else:
                    self.channel.unpause()
        elif name == "Turn":
            self.turning = not self.turning
            self.paused = False
            if self.channel:
                self.channel.unpause()
        elif name == "Fit":
            self.pan.update(0, 0)
            self.zoom = 1
        elif name == "Aloft":
            self.focus_yard()
        elif name in ("Deck", "Helm"):
            self.focus_deck(helm=name == "Helm")
        elif name == "Reset":
            self.reset()
        elif name in ("+", "-"):
            self.magnify(1 if name == "+" else -1, WATER.center)

    def framing(self):
        tilt = radians(self.tilt)
        sweep = self.sizes[self.index]
        above = max(r * sin(tilt) + z * cos(tilt) for z, r in sweep.items())
        below = max(r * sin(tilt) - z * cos(tilt) for z, r in sweep.items())
        scale = min(780 / max(sweep.values()), 870 / (above + below))
        return scale, (above - below) / 2

    def focus_yard(self):
        with ships.trimmed(self.trim()):
            model = FLEET[self.index].build((self.wind_angle() + 180) % 360 - 180)
        rig = next(work_rigs(model))
        # Look squarely along the normal to the spar, with room for both hands.
        span = rig.b - rig.a
        self.yaw = (-Vector2(span.x, span.y).as_polar()[1] + 90) % 180 - 90
        self.turning, self.tilt = False, 15
        scale, centre = self.framing()
        self.zoom = min(4, 1490 / (span.length()*scale))
        lean = self.trim().heel * (1 if self.wind_angle() > 0 else -1)
        point = ships.to_world(ships.roll(rig.yard(.5), lean), self.yaw)
        self.pan = -scale*self.zoom*Vector2(point.x, centre + point.y*sin(radians(self.tilt))
                                           - (point.z-2)*cos(radians(self.tilt)))

    def focus_deck(self, caller=False, helm=False):
        """Look in from the side the working sailor stands on, even before the order."""
        with ships.trimmed(ships.Trim(hauling=True)):
            model = FLEET[self.index].build(WINDS[self.wind])
        foot = next((p for p, pose, *_ in model.figures if pose == "haul"), model.figures[0][0])
        if caller:
            foot = aft(model)
        self.yaw, self.tilt = (-18 if foot.y >= 0 else 162), 25
        if caller:
            self.yaw = -12
        if helm:
            foot = model.helms[-1].foot - (0, 1, 4)
            self.yaw, self.tilt = -65, 43
        self.turning = False
        scale, centre = self.framing()
        self.zoom = min(4, max(1.6, (68 if helm else 48) / scale))
        scale *= self.zoom
        point = ships.to_world(foot, self.yaw)
        tilt = radians(self.tilt)
        self.pan = -scale * Vector2(point.x, point.y * sin(tilt) + centre - point.z * cos(tilt) - 4)
        if caller:
            self.work_zoom = min(1.65, self.zoom)
            deck = min(p.z for p, *_ in model.figures)
            self.work_pan = Vector2(0, -(centre - deck - 3)*self.framing()[0]*self.work_zoom)

    def magnify(self, steps, pos):
        self.follow = False
        self.lock_view = False
        self.track_yard = False
        old = self.zoom
        self.zoom = max(0.55, min(4, old * 1.16 ** steps))
        # Keep the point under the pointer in place.
        self.pan += (Vector2(pos) - WATER.center - self.pan) * (1 - self.zoom / old)

    def handle(self, event):
        """Return True to go back to the sea choices."""
        if event.type == pygame.KEYDOWN:
            if event.key in (pygame.K_ESCAPE, pygame.K_v):
                self.stop_order()
                return True
            if event.key in (pygame.K_LEFT, pygame.K_RIGHT):
                self.select(self.index + (1 if event.key == pygame.K_RIGHT else -1))
            elif pygame.K_0 <= event.key <= pygame.K_4:
                self.command(SAILS[event.key - pygame.K_0])
            else:
                keys = {pygame.K_SPACE: "Pause", pygame.K_r: "Reset", pygame.K_t: "Turn",
                        pygame.K_w: "Haul bowlines", pygame.K_d: "Reef drill", pygame.K_EQUALS: "+",
                        pygame.K_MINUS: "-", pygame.K_UP: "+", pygame.K_DOWN: "-",
                        pygame.K_j: "Helm", pygame.K_y: "Aloft", pygame.K_c: "Deck", pygame.K_f: "Fit", pygame.K_q: "All hands",
                        pygame.K_k: "Ready about", pygame.K_l: "Read water", pygame.K_h: "Repair"}
                self.command(keys.get(event.key))
        elif event.type == pygame.MOUSEBUTTONDOWN:
            if WATER.collidepoint(event.pos) and event.button in (1, 3):
                if event.button == 1:
                    for name in ("+", "-", "Helm", "Aloft", "Deck", "Fit"):
                        if self.buttons[name].collidepoint(event.pos):
                            self.command(name)
                            return
                self.follow = False
                self.lock_view = False
                self.track_yard = False
                self.drag = event.button, Vector2(event.pos)
                self.turning = False
            elif event.button == 1:
                for i, (tile, _) in enumerate(self.tiles):
                    if tile.collidepoint(event.pos):
                        self.select(i)
                for name, rect in self.buttons.items():
                    if rect.collidepoint(event.pos):
                        if name == "Back   Esc":
                            self.stop_order()
                            return True
                        self.command(name)
        elif event.type == pygame.MOUSEMOTION:
            self.hover = event.pos
            if self.drag:
                button, start = self.drag
                delta = Vector2(event.pos) - start
                self.drag = button, Vector2(event.pos)
                if button == 1:
                    self.yaw = (self.yaw + delta.x * 0.25) % 360
                    self.tilt = min(75, max(3, self.tilt + delta.y * 0.12))
                else:
                    self.pan += delta
        elif event.type in (pygame.MOUSEBUTTONUP, pygame.WINDOWFOCUSLOST):
            self.drag = None
        elif event.type == pygame.MOUSEWHEEL:
            pos = self.hover if self.hover and WATER.collidepoint(self.hover) else WATER.center
            self.magnify(event.y, pos)

    def advance(self, dt):
        if self.paused:
            return
        previous = self.trim().spread, self.wind_angle()
        about = self.action == "Ready about"
        self.elapsed += dt
        self.action_time += dt
        if self.follow:
            # Hold on the caller, then pull back as the watch comes on deck.
            t = max(0, min(1, (self.action_time - CALL + .3) / 1.6))
            weight = 1 - t*t*(3-2*t)
            zoom, pan = self.opening
            self.zoom = self.work_zoom + (zoom - self.work_zoom)*weight
            self.pan = self.work_pan.lerp(pan, weight)
            self.follow = t < 1
            if self.reef_from is not None:
                # Leave room for both the masthead and the working deck as the first hand climbs.
                lift = min(1, max(0, (self.reef_time+.6)/2.8))
                lift = lift*lift*(3-2*lift)
                self.zoom += (1-self.zoom)*lift
                self.pan *= 1-lift
                self.follow = lift < 1
        if about and not self.lock_view:
            # A fixed wind in world space. As the hull turns, the apparent wind
            # changes by the opposite angle. Manual orbit adds to this rotation.
            self.yaw = (self.yaw + previous[1] - self.wind_angle()) % 360
        if about and self.action_time >= TACK_TIME - 1e-8:
            self.wind = "Starboard" if self.start_wind == "Port" else "Port"
            self.action = "On watch"
            self.action_time = 0
            self.stop_order()
        if self.turning:
            self.yaw = (self.yaw + 26 * dt) % 360
        goal = SPREAD[self.target]
        if self.reef_from is None:
            self.spread += max(-dt * .35, min(dt * .35, goal - self.spread))
        else:
            t = max(0, min(1, (self.reef_time - AT_YARD) / (TIED - AT_YARD)))
            self.spread = self.reef_from + (goal - self.reef_from)*t*t*(3-2*t)
        if self.track_yard and previous != (self.trim().spread, self.wind_angle()):
            self.focus_yard()
        if self.reef_from is not None and self.reef_time >= REEF_TIME - 1e-8:
            self.action_time = 0
            if self.action == "All hands":
                self.action = "On watch"
            if self.action == "Reef drill":
                self.reef_from = goal
                self.target = 4 if self.target == 1 else 1
            else:
                self.reef_from = None

    def wind_angle(self):
        if self.action == "Ready about":
            return (110 + TACK_ARC * tack_fraction(self.action_time)) * (1 if self.start_wind == "Port" else -1)
        return WINDS[self.wind]

    def trim(self):
        taut = self.action == "Haul bowlines"
        working = self.reef_from is not None or self.spread != SPREAD[self.target] or (taut and self.action_time < 2.5)
        if self.action == "All hands":
            working = self.action_time >= CALL
        elif self.action == "Ready about":
            working = True
        strain = self.action == "Under strain"
        into_wind = abs(abs(self.wind_angle()) - 180) < 30
        heel = 0 if into_wind or self.wind == "Astern" else round(self.spread * (15 if strain else 5))
        if self.action == "Ready about":
            heel = round(5 * self.spread * ease(abs(abs(self.wind_angle()) - 180), 10, 65))
        return ships.Trim(round(self.spread * 32) / 32, strained=strain, luffing=into_wind,
                          heel=heel, bowlines=taut, hauling=working)

    def draw_wake(self, canvas, origin, scale):
        """Trace the stern's previous positions in the water, relative to the moving hull."""
        now = self.action_time
        fade = ease(now, 0, HELM_OVER) * (1 - ease(now, TURN_END, TACK_TIME))
        if not fade:
            return
        radius = self.sterns[self.index] * scale
        tilt = sin(radians(self.tilt))
        arc = TACK_ARC if self.start_wind == "Port" else -TACK_ARC
        start = self.yaw + arc*tack_fraction(now)
        centre = Vector2()
        rng = Random(31)
        canvas.set_clip(WATER)
        for i in range(90):
            t = now - i/30
            direction = Vector2(1, 0).rotate(start - arc*tack_fraction(t))
            # Lose way as the canvas spills, regain it on the new tack.
            speed = .97 - .5*sin(tack_fraction(t)*pi)
            stern = centre - direction*radius
            centre -= direction*(radius*speed/30)
            across = Vector2(-direction.y, direction.x)
            for side in (-1, 1):
                for _ in range(5):
                    offset = side*(.07 + i*.004 + rng.uniform(-.045, .045))
                    p = stern + radius*(across*offset + direction*rng.uniform(-.07, .07))
                    p.y *= tilt
                    strength = fade*(1-i/90)*rng.uniform(.24, .93)
                    color = pygame.Color(28, 79, 99).lerp((201, 230, 215), strength)
                    pos = origin + p
                    pygame.draw.line(canvas, color, pos, pos + (radius*.044, 0), max(2, round(radius*.01)))
        canvas.set_clip(None)

    def draw_ship(self, canvas):
        trim = self.trim()
        frame = ships.rig_frame(self.elapsed, trim)
        angle = (self.wind_angle() + 180) % 360 - 180
        sweep = self.sizes[self.index]
        detail = max(4, round((1536 if self.zoom > 2 else 1024) / max(2 * max(sweep.values()), max(sweep))))
        tick = int(self.action_time * 30)  # Keep footfalls smooth between sail animation frames.
        key = self.yaw, self.tilt, angle, detail, trim, frame, self.action, tick, self.reef_from
        if key not in self.cache:
            with ships.trimmed(trim, frame):
                model = FLEET[self.index].build(angle)
            if len(self.cache) >= 8:
                del self.cache[next(iter(self.cache))]
            self.cache[key] = viewer_art.render(model, self.yaw, self.tilt, trim.heel if angle > 0 else -trim.heel,
                                                frame, detail, self.action, self.action_time,
                                                reef=self.reef_from is not None, spread=trim.spread,
                                                port=self.wind == "Port")
        image, anchor = self.cache[key]
        scale, centre = self.framing()
        scale *= self.zoom
        origin = Vector2(WATER.center) + self.pan
        origin.y += centre * scale + 4 * sin(self.elapsed * 1.8)
        if self.action == "Ready about":
            self.draw_wake(canvas, origin, scale)
        factor = scale / detail
        dest = Rect(origin - anchor * factor, Vector2(image.get_size()) * factor)
        # Scale only visible pixels when zoomed into a deck.
        visible = dest.clip(WATER)
        if visible:
            source = Rect((visible.x - dest.x) / factor, (visible.y - dest.y) / factor,
                          visible.w / factor + 2, visible.h / factor + 2).clip(image.get_rect())
            canvas.set_clip(WATER)
            canvas.blit(pygame.transform.smoothscale_by(image.subsurface(source), factor),
                        Vector2(dest.topleft) + Vector2(source.topleft) * factor)
            canvas.set_clip(None)

    def draw(self, canvas):
        now = pygame.time.get_ticks()
        self.advance(min(0.1, (now - self.last) / 1000))
        self.last = now
        canvas.blit(self.background, (0, 0))
        self.draw_ship(canvas)

        def label(value, pos, color=ui.INK, font="plate", anchor="center"):
            ui.text(canvas, self.fonts[font], value, pos, color, anchor)

        ship = FLEET[self.index]
        label(ship.name, (50, 64), ui.PARCHMENT, "market_title", "midleft")
        label(f"{ship.region}   ·   {ship.era}", (1818, 66), ui.BRASS_LIGHT, "body", "midright")
        label("Ship viewer", (2050, 63), ui.PARCHMENT, "title")
        for y, title in ((173, f"Sail setting   ·   {round(self.spread * 100)}%"), (448, "Wind"), (653, "Crew & rig")):
            label(title, (PANEL.centerx, y), ui.RUBRIC, "title")
        label("Raft   ·   No watch below" if self.raft else "Q   All hands to reef     ·     K   Ready about",
              (PANEL.centerx, 991), ui.INK_SOFT, "italic")
        if ((self.action == "All hands" and self.action_time < CALL) or
                (self.action == "Ready about" and self.action_time < TACK_CALL)):
            plaque = Rect(0, 0, 528, 90)
            plaque.midtop = WATER.centerx, WATER.top + 44
            pygame.draw.rect(canvas, ui.INK, plaque, border_radius=6)
            pygame.draw.rect(canvas, ui.BRASS, plaque, 3, border_radius=6)
            caption = "Ready about!" if self.action == "Ready about" else "All hands on deck!"
            label(caption, plaque.center, ui.BRASS_LIGHT, "title")
        elif self.action == "Ready about":
            t = self.action_time
            stage = ("Steady on course" if t >= TURN_END else
                     "Head to wind" if self.trim().luffing else "Trim the sails" if abs(self.wind_angle()) > 180
                     else "Haul the braces")
            plaque = Rect(60, 160, 462, 62)
            pygame.draw.rect(canvas, (20, 53, 67), plaque, border_radius=6)
            label(f"{stage}   ·   {round(TACK_ARC*tack_fraction(t))}°", plaque.center, ui.BRASS_LIGHT, "plate")
        elif self.reef_from is not None:
            stage = reef_stage(self.reef_time, SPREAD[self.target] < self.reef_from)
            plaque = Rect(60, 160, 410, 62)
            pygame.draw.rect(canvas, (20, 53, 67), plaque, border_radius=6)
            label(stage, plaque.center, ui.BRASS_LIGHT, "plate")
        active = {SAILS[self.target], self.wind, self.action}
        if self.turning:
            active.add("Turn")
        if self.paused:
            active.add("Pause")
        for name, box in self.buttons.items():
            dark = not PANEL.contains(box)
            enabled = self.enabled(name)
            hover = enabled and self.hover and box.collidepoint(self.hover)
            selected = enabled and name in active
            fill = ui.RUBRIC if selected else ui.BRASS_LIGHT if hover else ui.INK if dark else ui.PARCHMENT_SHADE
            pygame.draw.rect(canvas, fill, box, border_radius=6)
            pygame.draw.rect(canvas, ui.BRASS if dark else ui.INK_FAINT, box, 3, border_radius=6)
            color = ui.PARCHMENT if selected or (dark and not hover) else ui.INK if enabled else ui.INK_FAINT
            label("Resume" if name == "Pause" and self.paused else name, box.center, color)
        pygame.draw.rect(canvas, (20, 53, 67), (62, 1031, 567, 76), border_radius=6)
        label(f"View  {round(self.yaw) % 360:03d}°     Tilt  {round(self.tilt)}°     Zoom  {self.zoom:.1f}×",
              (76, 1070), ui.PARCHMENT, "plate", "midleft")
        tooltip = None
        for i, (tile, thumb) in enumerate(self.tiles):
            selected = i == self.index
            hover = self.hover and tile.collidepoint(self.hover)
            if hover:
                tooltip = FLEET[i].name, tile.centerx
            canvas.fill((46, 99, 117) if selected or hover else (25, 59, 73), tile)
            canvas.blit(thumb, thumb.get_rect(center=tile.center))
            pygame.draw.rect(canvas, ui.BRASS_LIGHT if selected or hover else ui.BRASS, tile, 6 if selected else 2)
        if tooltip:
            name, x = tooltip
            box = Rect(0, 0, self.fonts["plate"].size(name)[0] + 52, 68)
            box.midbottom = x, 1164
            box.clamp_ip(canvas.get_rect())
            canvas.fill(ui.INK, box)
            pygame.draw.rect(canvas, ui.BRASS_LIGHT, box, 2)
            label(name, box.center, ui.PARCHMENT)
        label("Left / Right   Change ship      ·      Drag   Rotate & tilt      ·      Right drag   Pan      ·      Wheel   Zoom"
              "      ·      T   Turn      ·      Space   Pause      ·      R   Reset", (1280, 1390), ui.PARCHMENT)
