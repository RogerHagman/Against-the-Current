"""Continuous shading and fine rigging for the ship viewer, independent of chart sprite art."""
from math import cos, pi, radians, sin
from random import Random

import pygame
from pygame import Vector2 as V2, Vector3 as V

from deck_watch import AT_YARD, MUSTER, RETURN, helm_angle, muster_rigs, muster_watch, steer, reef_watch, watch, work_rigs
from ships import FLUTTER_FRAMES, RAMPS, material, normal_of, roll, to_world

SUN = V(-.45, .54, .72).normalize()
TAR = (48, 34, 24)
HEMP = (167, 130, 79)


def mix(a, b, t):
    return tuple(round(x + (y - x) * t) for x, y in zip(a, b))


def render(model, yaw, tilt, heel, frame, detail, order="On watch", time=0, *, reef=False, spread=1, port=True):
    """Project in model units, then paint from the far rail to the near one."""
    pitch = radians(tilt)
    eye = V(0, cos(pitch), sin(pitch))
    up = V(0, -eye.z, eye.y)
    # Rotate the camera axes into the hull's frame once for all vertices.
    right, up, eye, light = [roll(to_world(p, -yaw), -heel) for p in (V(1, 0, 0), up, eye, SUN)]
    angle = helm_angle(order, time, port)
    ladders = list(work_rigs(model)) if reef else []
    if reef and order == "All hands":
        ladders = muster_rigs(model, ladders)
        people = muster_watch(model, time, ladders)
        time -= MUSTER  # folds, ties and the climbing party share the reef clock
    else:
        people = reef_watch(model, time, ladders) if reef else watch(model, order, time)
    crew = list(people)
    faces, fittings = steer(model, crew, order, angle, time)
    crew.sort(key=lambda man: man.foot.dot(eye))
    points = [p for ps, *_ in faces for p in ps]
    points.extend(man.foot + (0, 0, 6) for man in crew)
    xs = [p.dot(right) * detail for p in points]
    ys = [-p.dot(up) * detail for p in points]
    anchor = V2(12 - min(xs), 12 - min(ys))
    surface = pygame.Surface((int(max(xs) + anchor.x + 14), int(max(ys) + anchor.y + 14)), pygame.SRCALPHA)
    rng = Random(21)

    def xy(p):
        return anchor + V2(p.dot(right), -p.dot(up)) * detail

    def line(path, color, size=1):
        if size <= 1:
            pygame.draw.aalines(surface, color, False, path)
        else:
            pygame.draw.lines(surface, color, False, path, round(size))

    def painter(face):
        ps, ramp, layer, _ = face
        normal = normal_of(ps)
        if normal.dot(eye) < 0:
            normal = -normal
        poly = [xy(p) for p in ps]
        palette = RAMPS[ramp]
        strength = max(0, normal.dot(light))
        if layer == "sail":
            strength = abs(normal.dot(light))
            # Bleached ridges and shaded hollows between the long strips of sewn cloth.
            a, b, c, d = poly
            # A local crease runs down from each hand as the linen is pulled.
            pulls = []
            if reef and AT_YARD <= time <= RETURN and not ramp.startswith("junk"):
                for man in crew:
                    if man.pose == "tie" and man.grip.distance_to(ps[0]) < 10:
                        pulls.append((xy(man.grip), sin(man.phase)))
            for i in range(12):
                u, v = i / 12, (i + 1) / 12
                fold = .055 * cos(u * 4 * pi) + .023 * sin(u * 8 * pi)
                for grip, tug in pulls:
                    distance = a.lerp(b, u).distance_to(grip) / detail
                    fold += max(0, 1-distance/6)*.18*cos(distance*4 + tug*1.6)
                tint = mix(palette[0], palette[-1], min(1, .34 + .55 * strength + fold))
                strip = [a.lerp(b, u), a.lerp(b, v), d.lerp(c, v), d.lerp(c, u)]
                pygame.draw.polygon(surface, tint, strip)
                # Cross threads follow the moving cloth instead of sliding across it.
                if i == 0:
                    for k in range(1, 10):
                        line([a.lerp(d, k/10), b.lerp(c, k/10)], mix(tint, TAR, .045))
                if i in (0, 6):
                    line([strip[0], strip[3]], mix(tint, TAR, .21))
            return
        if layer == "pennant":
            phase = 2*pi*frame/FLUTTER_FRAMES
            poly[2].y += detail*sin(phase)
            poly[3].y += detail*sin(phase + 2)
        timber = material(ramp) in ("oak", "oak_b", "teak", "teak_b", "planks", "rail", "spar", "log", "log_b")
        tone = .18 + .78 * strength
        if layer == "hull":
            tone *= .58 + min(.42, ps[0].z * .06)
        color = mix(palette[0], palette[-1], tone)
        pygame.draw.polygon(surface, color, poly)
        if layer == "floor" and len(poly) > 4:
            line(poly[:len(poly)//2], mix(color, TAR, .55))
        if timber and len(poly) == 4:
            a, b, c, d = poly
            if (b-a).length_squared() < (d-a).length_squared():
                b, d = d, b
            for i in range(6):
                t = (i + rng.random()) / 6
                start, end = a.lerp(d, t), b.lerp(c, t)
                grain = mix(color, TAR if i % 2 else palette[-1], .23)
                line([start.lerp(end, rng.random()*.4), start.lerp(end, .6 + rng.random()*.4)], grain)

    def depth(face):
        return sum(p.dot(eye) for p in face[0]) / len(face[0])

    def near_side(face):
        # A fitting on the near bow stays on the visible side even when the
        # whole bow lies beyond the centre of the hull in camera depth.
        return sum(p.y for p in face[0])*eye.y >= 0

    def cord(a, b):
        path = [xy(a), xy(b)]
        line(path, TAR, max(1, detail * .12))
        if detail >= 15:
            line([p + (0, -1) for p in path], HEMP)

    def sailor(man):
        foot, pose, coat, hood = man.foot, man.pose, man.coat, man.hood
        face, beat = man.facing, sin(man.phase)
        stride = beat if pose == "edge" else 0
        pull = (1 - beat) / 2 if pose == "heave" else 1 if pose == "brace" else 0
        lean = {"call": .48, "point": .35, "hammer": .84, "steer": .2 + .12*beat,
                "walk": .32, "sound": .65, "heave": .46 - 1.22*pull, "brace": -.68}.get(pose, .06*beat)
        legs = {"sit": 1.05, "row": 1.05, "hammer": .97, "sound": 1.73}.get(pose, 2.2)
        if pose == "tie":
            legs = 1.65 + .16*beat
            lean = .36
        hip = foot + (0, 0, legs - .33*pull + .12*abs(stride))
        neck = hip + (face*lean, 0, 1.53 - .28*abs(lean))
        if man.tiller is not None and pose == "steer":
            neck += (man.tiller - foot - V(1, 0, 3)) * .42
        hand = neck + (face*1.15, 0, .92 - 1.74*pull)
        if man.lead is not None:
            cord(man.lead, hand)
        if pose == "call":
            for j in range(3):
                ray = neck + (1.1, 0, .55)
                line([xy(ray), xy(ray + (1.2 + .38*beat, 0, j-1))], (255, 213, 122), detail*.12)
        if pose == "sound":
            hand = neck + (1, 1.25 if foot.y >= 0 else -1.25, .6*beat)
            drop = V(hand.x, hand.y*1.55, .25)
            cord(hand, drop)
            pygame.draw.circle(surface, TAR, xy(drop), max(1, round(detail*.2)))
        if pose == "hammer":
            hand = neck + (face*.82, 0, -.54 + .87*beat)
            tip = hand + (face*.44, 0, .66*beat)
            cord(hand, tip)
            line([xy(tip - (.29,0,0)), xy(tip + (.29,0,0))], (59, 57, 55), detail*.28)
        fabric = RAMPS[coat]

        def limb(a, b, radius, color):
            start, end = xy(a), xy(b)
            r = max(1, round(radius * detail))
            pygame.draw.line(surface, color, start, end, r * 2)
            for point in (start, end):
                pygame.draw.circle(surface, color, point, r)
            line([start - (r*.45, 0), end - (r*.45, 0)], mix(color, (255, 232, 179), .22), r*.4)

        if man.boots:
            # Feet are sampled on the path independently of the pelvis. The
            # planted boot remains fixed, even as the sailor rounds a corner.
            forward = man.forward
            across = forward.rotate_z(90)
            up = V(0,0,1)
            sway = .085*cos(man.phase)
            hip = foot + across*sway + up*(2.14+.09*beat*beat)
            neck = hip + forward*.26 + up*1.48
            for i, boot in enumerate(man.boots):
                s = 2*i-1
                thigh = hip + across*(.2*s)
                bend = max(.04, 1.08**2 - boot.distance_squared_to(thigh)*.25)**.5
                knee = boot.lerp(thigh,.5) + forward*bend
                limb(boot,knee,.16,(67,45,33))
                limb(knee,thigh,.22,(91,73,58))
                limb(boot,boot+forward*.31,.15,TAR)
            limb(hip-up*.22,neck,.48,fabric[1])
            limb(hip-across*.46+up*.36,hip+across*.46+up*.36,.1,TAR)
            head = neck+forward*.08+up*.61
            limb(neck,head,.32,(182,122,80))
            limb(head,head+forward*.25-up*.09,.16,(218,164,112))
            limb(head-forward*.08+up*.15,head+up*.29,.38,RAMPS[hood][1] if hood else TAR)
            for s in (-1,1):
                shoulder = neck+across*(.4*s)-up*.08
                swing = -s*cos(man.phase)
                elbow = shoulder+forward*(.37*swing-.13)+across*(s*.14)-up*.76
                wrist = elbow+forward*(.42+.32*swing)-up*(.58-.22*swing)
                limb(shoulder,elbow,.22,fabric[-2])
                limb(elbow,wrist,.15,(176,115,74))
            return

        for s in (-1, 1):
            boot = foot + (face*s*(.31 + .74*stride), .26*s, .15 + .35*max(0, s*stride))
            if pose == "climb":
                boot = foot + (.39*s, .14*s, .19 + .56*s*beat)
            elif pose in ("edge", "tie"):
                boot = foot + man.along * (s*.4 + .25*s*stride) + V(0, 0, .13)
            knee = boot.lerp(hip, .5) + (face*(.22 + .44*abs(stride)), .21*s, 0)
            if pose == "climb":
                knee.x += .46*face
            limb(boot, knee, .16, (67, 45, 33))
            limb(knee, hip + (0, .2*s, 0), .22, (91, 73, 58))
            limb(boot, boot + (.32*face, 0, 0), .15, TAR)
        limb(hip - (0, 0, .22), neck, .48, fabric[1])
        limb(hip + (0, -.45, .36), hip + (0, .45, .36), .1, TAR)
        head = neck + (.08, 0, .61)
        limb(neck, head, .32, (182, 122, 80))
        limb(head, head + (.25*face, 0, -.09), .16, (218, 164, 112))
        limb(head + (-.08, 0, .15), head + (0, 0, .29), .38, RAMPS[hood][1] if hood else TAR)
        for s in (-1, 1):
            shoulder = neck + (0, .4*s, -.08)
            grip = hip + (face*(.13 - .74*s*stride), .57*s, -.1 + .26*abs(stride))
            if pose == "row":
                grip = foot + (-.81, .34*s, 2.32)
            elif man.tiller is not None and (pose == "steer" or s < 0):
                grip = man.tiller + man.along*(s*.28)
            elif pose == "climb":
                grip = man.grip + (.39*s, 0, -.54*s*beat)
            elif pose in ("edge", "tie"):
                reach = .55*s if pose == "edge" else s*(.38 + .24*beat)
                grip = man.grip + man.along*reach
                if pose == "tie":
                    grip.z -= .45*(1 + s*beat)
                    cord(grip, man.grip + man.along*(s*.38) + V(0, 0, -1.28))
            elif pose in ("heave", "brace", "sound", "hammer"):
                grip = hand + (0, .12*s, .1*s)
            elif pose == "call":
                grip = head + (.34, .27*s, -.14)
            elif pose == "look" and s == 1:
                grip = head + (.47, 0, .24)
            elif pose == "point" and s == 1:
                grip = shoulder + (1.83, .14, .3 + beat*.35)
            elbow = shoulder.lerp(grip, .5) + (-.18*face, .5*s if pose == "call" else .18*s, -.25)
            limb(shoulder, elbow, .22, fabric[-2])
            limb(elbow, grip, .15, (176, 115, 74))

    # Break the waterline into dark reflected timber and narrow curls of white water.
    for side in (-1, 1):
        path = [xy(V(p.x, side*p.y, 0)) for p in model.waterline]
        line(path, (20, 52, 61), detail * .94)
        for a, b in zip(path, path[1:]):
            for k in range(9):
                point = a.lerp(b, rng.random()) + V2(rng.uniform(-.6,.6), rng.uniform(.12,.79)) * detail
                color = rng.choice(((57, 118, 127), (109, 162, 162), (182, 206, 191), (21, 64, 77)))
                line([point, point + V2(detail * rng.uniform(.13,.75), 0)], color, detail*.095)
    ordered = sorted(faces, key=depth)
    for face in ordered:
        if face[2] == "hull" and normal_of(face[0]).dot(eye) <= 0:
            painter(face)
    for face in ordered:
        if face[2] == "floor":
            painter(face)
    # Sort the deck watch with the fittings. Compare at torso height so
    # a sailor walking behind a barrel cannot paint boots across its front.
    standing = []
    for face in ordered:
        if face[2] in ("detail", "mast", "cargo", "crew") or (face[2] == "outboard" and not near_side(face)):
            distance = depth(face)
            if face[2] == "mast":
                base = face[0][0]
                distance = base.dot(eye)
                if model.gunwale:
                    distance += (model.deck.z+2-base.z)*eye.z
            standing.append((distance, face, None))
    for man in crew:
        if man.pose != "call" and man.grip is None and man.tiller is None:
            standing.append((man.foot.dot(eye)+2*eye.z, None, man))
    for _,face,man in sorted(standing,key=lambda item: item[0]):
        if man is None:
            painter(face)
        else:
            sailor(man)

    def timber(a, b, width, body, highlight):
        start, end = xy(a), xy(b)
        line([start, end], TAR, detail*(width + .12))
        line([start, end], body, detail*width)
        offset = V2(0, width*detail*.28)
        line([start-offset, end-offset], highlight, detail*width*.21)

    def steering_station():
        for helm, grip, along in fittings:
            head = helm.head
            wood = (143, 79, 37), (234, 167, 89)
            iron = (52, 52, 47), (161, 151, 120)
            base = V(head.x, head.y, helm.foot.z)
            if helm.pivot != head:
                timber(base, head, .59, *wood)
                timber(base, base + (0, 0, .3), .96, *iron)
                timber(base + (0, 0, .36), base + (0, 0, .52), .77, *iron)
            timber(head - (0, 0, .48), head + (0, 0, .32), .74, *iron)
            timber(head - along*.38, grip + along*.59, .38, *wood)
            timber(head + along*.46, head + along*.72, .46, *iron)
            timber(grip - along*.53, grip + along*.53, .32, HEMP, (255, 216, 144))
            for end in (-.6, .6):
                at = grip + along*end
                timber(at - along*.08, at + along*.08, .43, *iron)
        for man in crew:
            if man.tiller is not None and man.pose != "call":
                sailor(man)

    # From the stern, the raised steering station is in front of the after sails.
    near_stern = eye.x < -.45 and fittings[0][0].dedicated
    if not near_stern:
        steering_station()
    for face in ordered:
        if face[2] == "hull" and normal_of(face[0]).dot(eye) > 0:
            painter(face)
    for path, side, color in model.marks:
        if side and side * eye.y <= .1:
            continue
        if len(path) == 1:
            pygame.draw.circle(surface, color, xy(path[0]), max(1, detail//14))
        else:
            line([xy(p) for p in path], color)
    for face in ordered:
        if face[2] == "outboard" and near_side(face):
            painter(face)
    for a, b, _ in model.lines:
        cord(a, b)
    # Keep each sail's seams and devices behind any nearer sail.
    rigs = {rig for _, _, layer, rig in model.faces if layer == "sail" or layer == "yard"}
    for rig in sorted(rigs, key=lambda group: group.pivot.dot(eye)):
        for face in ordered:
            if face[3] is rig and face[2] in ("sail", "yard", "pennant"):
                painter(face)
        for path, color, owner in model.trims:
            if owner is rig:
                width = .35 if color[0] > 145 and color[1] < 90 else .10
                line([xy(p) for p in path], color, detail*width)
    if reef:
        for ladder in ladders:
            for a, b in ladder.lines():
                cord(a, b)
            # Tighten individual gaskets around the gathered folds at each work station.
            if spread < 1 and AT_YARD <= time:
                u = ladder.station
                amount = (1-spread) * min(1, (time-AT_YARD)*2)
                for j in range(-3, 4):
                    step = min(.029, u/4)
                    at = ladder.yard(u+j*step)
                    span = (ladder.b-ladder.a)*step*.52
                    tuck = .12*sin(2*pi*time+j) if time < RETURN else 0
                    fold = at - (0, 0, (.9 + tuck)*amount)
                    for dy, tint in ((.33, (153, 117, 74)), (0, (205, 171, 120)), (-.28, (246, 224, 172))):
                        ridge = fold - (0, 0, dy*amount)
                        line([xy(ridge-span), xy(ridge+span)], tint, max(1, detail*amount*.4))
                    if time > RETURN - 1.6 + .24*j and j % 2 == 0:
                        cord(at+(0,0,.24), at-(0,0,1.3*amount))
    if near_stern:
        steering_station()
    # Draw the climbing watch against the canvas, above the standing rigging.
    for man in crew:
        if man.grip is not None:
            sailor(man)
    # Keep the caller visible during the cut to the stern, even on a multi-masted ship.
    for man in crew:
        if man.pose == "call":
            sailor(man)
    return surface, anchor
