"""Viewer choreography. Model coordinates run from the stern (-x) to the bow (+x)."""
from dataclasses import dataclass, replace
from math import pi, sin

from pygame import Vector3 as V

from deck_paths import Deck, Path, muster_plan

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
    forward: V | None = None
    boots: list[V] | None = None


def aft(model):
    return next(p for p, pose, *_ in model.figures if pose == "steer")


def destination(model, start, sounding=None):
    x = start.x + (3.4 if start.x < 4 else -2.6)
    if sounding is not None:
        x = max(x, model.gunwale[-1].x * (.65 - .15*(sounding % 3)))
    rail = min(model.gunwale[1:-1], key=lambda p: abs(p.x-x))
    return x, rail.y * (.68 if start.y >= 0 else -.68)


def muster_routes(model, rigs=(), relief=False):
    starts = []
    for foot, pose, *_ in model.figures:
        if pose in ("steer","row") or foot.z != model.deck.z:
            continue
        starts.append((foot.x, foot.y, *destination(model, foot)))
    ladders = tuple((rig.base.x,rig.base.y,rig.side) for rig in rigs)
    return muster_plan(model.deck,tuple(starts),ladders,relief)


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
    if muster and mid:
        plan = muster_routes(model, relief=relief and mid.y >= 5)
        for i, route in enumerate(plan.relief):
            if work > .35*i:
                figures.append((route.points[0], "relief", ("madder","indigo")[i], "robe"))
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
        if pose == "row":
            man.facing = -1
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
            if pose == "stand" and start.z == model.deck.z:
                side = 1 if start.y >= 0 else -1
                end = V(start.x+4.4, side*mid.y*.68, start.z)
                path = model.deck.route(start,end,5)
                if path.length < 1.8:
                    path = model.deck.route(start, end-(8.8,0,0),5)
                cycle = (time+i*1.4) % 8
                reverse = cycle >= 4
                leg = cycle % 4
                duration = max(.65, path.length/2.1)
                if leg < duration and path.length > .65:
                    path.walk(man,leg/duration,reverse)
                else:
                    if not reverse and path.length > .65:
                        man.foot = V(path.points[-1])
                    man.pose = "stand" if reverse else "look"
                    man.facing = 1 if path.points[-1].x >= start.x else -1
                    if reverse:
                        man.facing *= -1
            yield man
            continue
        if pose == "relief":
            delay = .5 if coat == "madder" else .85
        else:
            delay = .1 * (i % 3)
        # Hands on raised castles stay there. Everyone else works inside the nearest rail.
        step = max(0, work-delay)
        if start.z == model.deck.z:
            if pose == "relief":
                path = plan.relief[0 if coat == "madder" else 1]
            elif muster:
                path = plan.routes[start.x,start.y]
            else:
                x,y = destination(model, start, i if order == "Read water" else None)
                path = model.deck.route(start, V(x,y,start.z), 19)
            speed = 5.2 if muster else 3.6
            duration = path.length/speed
            if step < duration:
                if step:
                    path.walk(man,step/duration)
                else:
                    man.pose = "stand"
                yield man
                continue
            man.foot = V(path.points[-1])
        x = man.foot.x
        if order == "Read water":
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
    plan: Deck
    muster: tuple[Path, Path] | None = None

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

    def climb(self, man, time, approach=None):
        # Retrace the same route coming down, alternating hands and feet.
        t = max(0, min(time, REEF_TIME-time) - (.48 if self.side < 0 else 0))
        centre = self.centre
        target = self.station
        man.phase = t * 3.6*pi
        if t < .65:
            path = approach or self.plan.route(man.foot,self.base,6)
            returning = time > REEF_TIME/2
            path.walk(man,1-t/.65 if returning else t/.65,returning != (approach is not None))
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
    deck = model.deck.z
    mid = model.gunwale[len(model.gunwale)//2]
    for side in ((1, -1) if mid.y >= 5 else (1,)):
        # Lead the two ladders to opposite quarters so the sailors have separate paths.
        x = mast.x + (-1 if b.x < a.x else 1)*side*mid.y*.94
        rail = min(model.gunwale[1:-1], key=lambda p: abs(p.x-x))
        base = model.deck.point(model.deck.nearest(x,side*rail.y*.84))
        yield WorkRig(a, b, centre + .035*side, base, deck, side, model.deck)


def muster_rigs(model, rigs):
    """Use the reserved landings for both the painted shrouds and the climbers."""
    plan = muster_routes(model, rigs)
    return [replace(rig, base=V(approach.points[0]), muster=(route, approach))
            for rig, (route, approach) in zip(rigs, plan.climbers)]


def reef_watch(model, time, rigs):
    """Keep the original sheet handler on deck, with relief hands on small boats."""
    hands = list(model.figures)
    deck = rigs[0].deck
    for i, rig in enumerate(rigs):
        candidates = [f for f in hands if f[1] == "stand" and f[0].z <= deck+1]
        chosen = min(candidates, key=lambda f: f[0].distance_squared_to(rig.base), default=None)
        if (chosen and chosen[0].z == deck and sum(f[1] != "row" for f in hands) > 3
                and rig.plan.route(chosen[0],rig.base,5).points[-1] == rig.base):
            hands.remove(chosen)
            foot, _, coat, hood = chosen
        else:
            foot = rig.plan.route(rig.base, rig.base+(2,0,0),2.5).points[-1]
            coat, hood = ("madder" if not i else "indigo"), "robe"
        yield rig.climb(Sailor(V(foot), "walk", coat, hood, 0), time)
    for i, (foot, pose, coat, hood) in enumerate(hands):
        phase = time * 2*pi + i * 1.4
        if pose == "row":
            yield Sailor(foot, pose, coat, hood, phase, facing=-1)
            continue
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
    if rigs and rigs[0].muster is None:
        rigs = muster_rigs(model, rigs)
    for index, rig in enumerate(rigs):
        path, approach = rig.muster
        delay = CALL + index*.32
        if time <= delay:
            continue
        coat = "indigo" if index else "madder"
        man = Sailor(V(path.points[0]), "walk", coat, "robe", 0)
        if time >= MUSTER:
            yield rig.climb(man, min(REEF_TIME, time-MUSTER), approach)
            continue
        path.walk(man,(time-delay)/(MUSTER-delay),reverse=True)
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
