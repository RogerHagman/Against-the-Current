"""Viewer choreography. Model coordinates run from the stern (-x) to the bow (+x)."""
from dataclasses import dataclass
from math import pi, sin

from pygame import Vector3 as V

CALL = 1.8
MUSTER = CALL + 2.4  # time the climbing party reaches the shrouds
HELM_OVER = .45
TACK_CALL = .95
TURN_END = 2.8
TACK_TIME = 3.0
TACK_ARC = 140  # from 110 degrees off the wind through 180 to 250


def ease(time, start, end):
    t = min(1, max(0, (time-start)/(end-start)))
    return t*t*(3-2*t)


def tack_fraction(time):
    return ease(time, 0, TURN_END)


ORDERS = ("All hands", "Ready about", "Read water", "Repair")


@dataclass
class Sailor:
    foot: V
    pose: str
    coat: str
    hood: str | None
    phase: float
    lead: V | None = None
    facing: int = 1
    grip: V | None = None
    along: V | None = None
    tiller: V | None = None


def aft(model):
    return next(p for p, pose, *_ in model.figures if pose == "steer")


def watch(model, order, time, *, relief=True):
    """The call precedes any movement. Each hand has a route and a staggered work rhythm."""
    captain = aft(model)
    figures = list(model.figures)
    muster = order == "All hands"
    tacking = order == "Ready about"
    work = time - CALL if muster else time
    if tacking:
        # Use the moving yardarms as brace leads, including the after yards.
        yards = [ps[:2] for ps, ramp, layer, _ in model.faces if layer == "yard" and ramp == "spar"]
    mid = model.gunwale[len(model.gunwale)//2] if model.gunwale else None
    if muster and relief and work > 0 and mid and mid.y >= 5:
        # The watch below comes up the companionway in succession.
        for i, coat in enumerate(("madder", "indigo")):
            rise = min(1, (work - .35*i) * 2)
            if rise > 0:
                deck = min(p.z for p, *_ in model.figures)
                figures.append((V(-5, 3.8 - i*1.6, deck - 4.5*(1-rise)), "relief", coat, "robe"))
    for i, (start, pose, coat, hood) in enumerate(figures):
        phase = time * 2*pi + i * 1.74
        man = Sailor(V(start), pose, coat, hood, phase)
        if start is captain:
            if muster:
                man.pose = "call" if work < 0 else "point" if work < 2 else "steer"
            elif order == "Read water":
                man.pose = "look"
            elif tacking:
                man.pose = "call" if time < TACK_CALL else "steer"
            yield man
            continue
        if not mid or work < 0:
            yield man
            continue
        if tacking:
            man.lead = model.lead if pose in ("pull", "haul", "brace") else None
            if man.lead is None:
                man.lead = min(yards[i % len(yards)], key=lambda p: p.distance_squared_to(start))
            man.facing = 1 if man.lead.x > start.x else -1
            man.pose = "heave" if time < TURN_END else "brace"
            yield man
            continue
        if order not in ORDERS and model.lead is None:
            # Take a short watch along the rail, stop to scan, then walk back.
            if pose == "stand" and start.z <= mid.z + .8:
                cycle = (time + i * 1.4) % 8
                man.facing = 1 if cycle < 4 else -1
                leg = cycle % 4
                distance = min(1, leg / 1.7)
                man.foot.x += (distance if cycle < 4 else 1-distance) * min(3.2, mid.y*.5)
                man.pose = "walk" if leg < 1.7 else "look" if cycle < 4 else "stand"
                man.phase = leg * 3.6 * pi
            yield man
            continue
        if pose == "relief":
            first = coat == "madder"
            delay, x, side = (.5 if first else .85), (11 if first else -10), 1
        else:
            delay = .1 * (i % 3)
            side = 1 if start.y >= 0 else -1
            x = start.x + (3.4 if start.x < 4 else -2.6)
        if order == "Read water":
            x = max(x, model.gunwale[-1].x * (.65 - .15*(i % 3)))
        # Hands on raised castles stay there. Everyone else works inside the nearest rail.
        high = start.z > mid.z + .8
        rail = min(model.gunwale[1:-1], key=lambda p: abs(p.x-x))
        station = V(start.x + .6, start.y, start.z) if high else V(x, side*rail.y*.68, start.z)
        if pose == "relief":
            station.z = min(p.z for p, *_ in model.figures)
        distance = start.distance_to(station)
        step = max(0, work-delay)
        progress = min(1, step * 6 / max(1, distance))
        man.foot = start.lerp(station, progress*progress*(3-2*progress))
        man.facing = 1 if x >= start.x else -1
        if progress < 1:
            man.phase = step * 3.6 * pi
            man.pose = "walk" if step else "stand"
        elif order == "Read water":
            man.pose = "sound" if start.x == max(p.x for p, *_ in figures if p is not captain) else "look"
            man.facing = 1
        elif order == "Repair":
            man.pose = "hammer"
        elif order == "Haul bowlines" and time >= 2.5:
            man.pose, man.lead = "brace", model.lead
        else:
            man.pose = "heave"
            mast = min((head for _, head in model.masts), key=lambda head: abs(head.x - x))
            man.lead = model.lead if pose in ("pull", "haul", "brace") else mast
            man.facing = 1 if man.lead.x > x else -1
        yield man


# Both manual sail changes and the repeating drill use this clock. The cloth only
# moves once the last hand has reached the yard, and stops before anyone comes down.
AT_YARD = 5.0
TIED = 8.0
RETURN = 9.0
REEF_TIME = RETURN + AT_YARD


def reef_stage(time, shortening):
    if time < 0:
        return "To your stations!"
    if time < 3.6:
        return "Climbing the rigging"
    if time < AT_YARD:
        return "Out on the yard"
    if time < TIED:
        return "Gathering sail" if shortening else "Shaking out sail"
    if time < RETURN:
        return "Making fast"
    return "Back to deck"


@dataclass
class WorkRig:
    """A pair of shrouds and a footrope leading to the largest working yard."""
    a: V
    b: V
    centre: float
    base: V
    deck: float
    side: int

    @property
    def station(self):
        return .78 if self.side > 0 else min(.22, self.centre*.56)

    def yard(self, fraction):
        return self.a.lerp(self.b, fraction)

    def rope(self, fraction):
        return self.yard(fraction) - V(0, 0, 3.05 + .5*abs(sin(4*pi*fraction)))

    def rung(self, t):
        return self.base.lerp(self.rope(self.centre), t)

    def lines(self):
        for s in (-1, 1):
            yield self.base + (s*1.35, 0, 0), self.rung(1) + (s*.5, 0, 0)
        yield self.rung(1), self.yard(self.centre)
        count = max(3, round(self.base.distance_to(self.rung(1)) / 1.15))
        for i in range(count+1):
            t = i/count
            half = V(1.35 - .85*t, 0, 0)
            yield self.rung(t) - half, self.rung(t) + half
        previous = self.centre
        for i in range(1, 9):
            u = self.centre + (self.station + self.side*.08 - self.centre)*i/8
            yield self.rope(previous), self.rope(u)
            if i % 4 == 0:
                yield self.rope(u), self.yard(u)
            previous = u

    def climb(self, man, time):
        # Retrace the same route coming down, alternating hands and feet.
        t = max(0, min(time, REEF_TIME-time) - (.48 if self.side < 0 else 0))
        centre = self.centre
        target = self.station
        man.phase = t * 3.6*pi
        if t < .65:
            man.foot = man.foot.lerp(self.base, t/.65)
            man.pose = "walk"
        elif t < 3.4:
            f = (t-.65)/2.75
            man.foot = self.rung(f)
            man.pose = "climb"
            man.grip = self.rung(min(1, f+4/self.base.distance_to(self.rung(1))))
            man.grip.z = man.foot.z + 4
            man.phase = man.foot.z * pi/1.15
            man.facing = 1 if man.grip.x >= man.foot.x else -1
        else:
            u = centre + (target-centre)*min(1, (t-3.4)/1.1)
            man.foot = self.rope(u)
            man.grip = self.yard(u)
            man.along = (self.b-self.a).normalize()
            man.pose = "tie" if AT_YARD <= time <= RETURN else "edge"
            man.phase = time*2*pi + self.side
            man.facing = self.side if self.b.x > self.a.x else -self.side
        return man


def work_rigs(model):
    mast, _ = max(model.masts, key=lambda pair: pair[1].z)
    spars = [ps for ps, ramp, layer, rig in model.faces if layer == "yard" and ramp == "spar"
             and rig.pivot.distance_squared_to(mast) < .001]
    a, b = max(spars, key=lambda ps: ps[0].distance_squared_to(ps[1]))[:2]
    # The long lateen yard crosses its raked mast forward of the midpoint.
    if a.z == b.z:
        centre = .5
    elif abs(a.z-b.z) > 4:
        centre = .42
    else:
        centre = .22  # the battened yard lowers with the sail
    deck = min(p.z for p, *_ in model.figures)
    mid = model.gunwale[len(model.gunwale)//2]
    for side in ((1, -1) if mid.y >= 5 else (1,)):
        # Lead the two ladders to opposite quarters so the sailors have separate paths.
        x = mast.x + (-1 if b.x < a.x else 1)*side*mid.y*.94
        rail = min(model.gunwale[1:-1], key=lambda p: abs(p.x-x))
        base = V(x, side*rail.y*.89, rail.z)
        yield WorkRig(a, b, centre + .035*side, base, deck, side)


def reef_watch(model, time, rigs):
    """Keep the original sheet handler on deck, with relief hands on small boats."""
    hands = list(model.figures)
    deck = rigs[0].deck
    for i, rig in enumerate(rigs):
        candidates = [f for f in hands if f[1] == "stand" and f[0].z <= deck+1]
        chosen = min(candidates, key=lambda f: f[0].distance_squared_to(rig.base), default=None)
        if chosen and len(hands) > 3 and chosen[0].distance_to(rig.base) < 8:
            hands.remove(chosen)
            foot, _, coat, hood = chosen
        else:
            foot = V(rig.base.x + 1, rig.base.y*.75, deck)
            coat, hood = ("madder" if not i else "indigo"), "robe"
        yield rig.climb(Sailor(V(foot), "walk", coat, hood, 0), time)
    for i, (foot, pose, coat, hood) in enumerate(hands):
        phase = time * 2*pi + i * 1.4
        if pose == "steer":
            yield Sailor(foot, "point" if time < 1 else pose, coat, hood, phase)
            continue
        lead = model.lead if model.lead is not None and pose in ("haul", "pull", "brace") else rigs[0].yard(.5)
        hauling = AT_YARD-.35 <= time < TIED+.3
        yield Sailor(foot, "heave" if hauling else "brace", coat, hood, phase, lead, 1 if lead.x > foot.x else -1)


def muster_watch(model, time, rigs):
    """The existing watch takes the lines. The hands called up from aft go aloft."""
    for man in watch(model, "All hands", time, relief=False):
        if man.pose == "heave" and time >= MUSTER + TIED:
            man.pose = "brace"
        yield man
    for index, rig in enumerate(rigs):
        delay = CALL + index*.32
        if time <= delay:
            continue
        coat = "indigo" if index else "madder"
        start = V(-min(5, abs(model.gunwale[0].x)*.35), rig.side*1.6, rig.deck)
        station = V(rig.base.x, rig.base.y*.76, rig.deck)
        man = Sailor(station, "walk", coat, "robe", 0)
        if time >= MUSTER:
            yield rig.climb(man, min(REEF_TIME, time-MUSTER))
            continue
        # Come up the hatch in succession, then run to opposite sides of the ship.
        rise = min(1, (time-delay)/.45)
        progress = max(0, (time-delay-.45)/(MUSTER-delay-.45))
        man.foot = start.lerp(station, progress)
        man.foot.z -= (1-rise)*4.5
        man.facing = 1 if station.x > start.x else -1
        man.phase = (time-delay)*4.5*pi
        yield man


@dataclass
class Helm:
    faces: list
    pivot: V
    head: V
    foot: V
    handle: V
    dedicated: bool

    def turn(self, point, angle):
        return self.pivot + (point - self.pivot).rotate_z(angle)


def fit_helm(model, key):
    """Use the actual rudder heads and quarter mounts after stretching the hull."""
    captain = aft(model)
    model.helms = []
    dedicated = key in ("markab", "cog", "hulk", "nef", "junk", "caravel", "carrack", "galley")
    moving = {id(face) for group in model.steering for face in group}
    model.faces = [f for f in model.faces if id(f) not in moving]
    for group in model.steering:
        blade = group[0][0]
        deck = captain.z
        if key == "raft":
            pivot = blade[0].lerp(blade[3], .5)
            pivot.update(-10, 1.4, deck + 1.4)
            blade[0].update(pivot + (-.25, -.2, 0))
            blade[3].update(pivot + (.25, .2, 0))
            foot = V(captain)
            head = pivot
            handle = foot + (.95, .25, 3.3)
        elif key in ("nef", "faering"):
            pivot = blade[0].lerp(blade[3], .5)
            side = 1 if pivot.y > 0 else -1
            head = V(pivot.x, pivot.y, deck + 2.95)
            foot = V(head.x - .6, side * (abs(head.y) - 3.3), deck)
            handle = foot + (1, .6*side, 2.95)
        else:
            pivot = blade[1]
            model.lines = [line for line in model.lines if line[0].distance_to(pivot) > .4]
            for p in blade:
                p.y = 0
            head = V(pivot.x, 0, deck + 2.9)
            foot = V(max(captain.x + (1.3 if dedicated else 0), head.x + 2.6), -.68, deck)
            handle = foot + (1, .68, 2.9)
        if pivot.z < deck:
            # The lower stock passes behind the raised deck, beneath the bearing.
            model.box(pivot, (.57, .57, deck - pivot.z), "oak", "detail")
        if dedicated:
            captain.y = 2.3 if key != "nef" else 0
            captain.x = foot.x + 2.3
            if key == "galley":
                captain.x = foot.x + 1.6
        else:
            captain.update(foot)
        model.helms.append(Helm(group, pivot, head, foot, handle, dedicated))


def helm_angle(order, time, port):
    if order == "Ready about":
        over = ease(time, 0, HELM_OVER)
        centre = ease(time, TURN_END/2, TURN_END)
        return (1 if port else -1) * 18 * (over - centre)
    return 4*sin(time*1.9) + 1.5*sin(time*3.1)


def steer(model, crew, order, angle, time):
    """Assign the steering watch and move hands and blades about the same pivot."""
    faces = list(model.faces)
    fittings = []
    station = aft(model)
    captain = next(man for man in crew if man.foot == station)
    for helm in model.helms:
        sweep = angle * min(1, 3.6 / helm.head.distance_to(helm.handle))
        for ps, ramp, layer, rig in helm.faces:
            faces.append(([helm.turn(p, sweep) for p in ps], ramp, layer, rig))
        grip = helm.turn(helm.handle, sweep)
        along = (grip - helm.head).normalize()
        fittings.append((helm, grip, along))
        if helm.dedicated:
            if captain.pose == "steer":
                captain.pose = "look"
            man = Sailor(helm.foot, "steer", "robe", "indigo", time*3)
            crew.append(man)
        else:
            man = captain
        if man.pose == "steer":
            # Shift weight with the sweep so the returning bar clears the body.
            man.foot = helm.foot + (grip - helm.handle)*.64
        man.tiller, man.along = grip, along
    return faces, fittings
