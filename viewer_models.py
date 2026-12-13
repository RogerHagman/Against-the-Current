"""Experimental, larger ship models used only by the viewer."""
from dataclasses import replace

from pygame import Vector3 as V

from deck_watch import fit_helm
from shipyard import SHIPYARD, cog


def fit_out(ship, wind):
    """Build fresh geometry. Never mutate the shipyard registry or a chart model."""
    m = cog(wind, viewer=True) if ship.key == "cog" else ship.build(wind)
    if not m.gunwale:
        # Lash the stores across their tops.
        for x in (-3.6, -1.2):
            m.lines.append((V(x, 1.6, 3.8), V(x, 4.8, 3.8), None))
        fit_helm(m, ship.key)
        return m

    if ship.key in ("nef", "junk"):
        height = 13.9 if ship.key == "nef" else 12.8
        m.person(-19, .8, height, "madder", "steer", "indigo")

    # Lift the weather deck and its contents out of the deep holds of the chart miniatures.
    mid = m.gunwale[len(m.gunwale)//2]
    deck = max(mid.z - 2.2, mid.z * .52)
    lift = max(0, deck - min(p.z for p, *_ in m.figures))
    for p, *_ in m.figures:
        if p.z < deck:
            p.z = deck
    m.faces = [face for face in m.faces if face[2] != "floor"]
    for points, _, layer, _ in m.faces:
        if layer == "cargo":
            for p in points:
                p.z += lift

    # Lay the planks across the actual breadth of the hull at deck height.
    edge = [low.lerp(high, min(.99, deck / high.z)) for low, high in zip(m.waterline, m.gunwale)]
    boards = max(8, round(mid.y * 2))
    for j in range(boards):
        left = [V(p.x, p.y * (2*j/boards - 1), deck) for p in edge]
        right = [V(p.x, p.y * (2*(j+1)/boards - 1), deck) for p in edge]
        m.face(left + right[::-1], "planks" if j % 3 else "oak_b", "floor")
    for p in m.gunwale[1:-1]:
        for side in (-1, 1):
            # Inboard frames tying the deck to the sheer strake.
            m.box((p.x*.96, side*p.y*.94, deck), (.38, .36, max(.3, p.z-deck)), "spar", "detail")

    if ship.key != "cog":
        for foot, head in m.masts:
            # Shrouds set up abaft each mast, terminated in dark deadeyes.
            span = (head.z - foot.z) * .17
            for side in (-1, 1):
                for i in range(3):
                    g = min(m.gunwale, key=lambda p: abs(p.x - foot.x + span * (i+1) / 3))
                    end = V(g.x, side*g.y, g.z)
                    m.lines.append((head.lerp(foot, .12), end, None))
                    m.box(end, (.46, .42, .62), "pitch", "detail")
    # Halyards and lifts at the yard ends, and small wooden blocks at the clews.
    for points, ramp, layer, rig in list(m.faces):
        if layer != "yard" or ramp != "spar":
            continue
        _, head = min(m.masts, key=lambda mast: mast[0].distance_squared_to(rig.pivot))
        for end in points[:2]:
            m.lines.append((end, head, rig))
            m.box(end, (.38, .38, .6), "oak_b", "detail")
    # Stretch the deliberately compressed waterlines of the chart models. Transform
    # shared points once, including the sheets and the crew's working line.
    stretch = {"cog": 1.19, "galley": 1.35, "faering": 1.14, "junk": 1.08}.get(ship.key, 1.13)
    runs = [ps for ps, *_ in m.faces] + [ps for ps, *_ in m.marks] + [ps for ps, *_ in m.trims]
    runs += [(a, b) for a, b, _ in m.lines] + [m.waterline, m.gunwale, [p for p, *_ in m.figures]]
    runs.extend(m.masts)
    runs.append([rig.pivot for *_, rig in m.faces if rig])
    for p in {id(p): p for run in runs for p in run}.values():
        p.x *= stretch
    fit_helm(m, ship.key)
    return m


FLEET = tuple(replace(ship, build=lambda wind, source=ship: fit_out(source, wind)) for ship in SHIPYARD.values())
