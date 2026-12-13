"""Experimental, larger ship models used only by the viewer."""
from dataclasses import replace

from pygame import Vector3 as V

from deck_watch import fit_helm
from deck_paths import lay_out
from shipyard import SHIPYARD


def fit_out(ship, wind):
    """Build fresh geometry. Never mutate the shipyard registry or a chart model."""
    m = ship.build(wind, viewer=True)
    if not m.gunwale:
        fit_helm(m, ship.key)
        return m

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
    lay_out(m, ship.key, deck)
    fit_helm(m, ship.key)
    return m


FLEET = tuple(replace(ship, build=lambda wind, source=ship: fit_out(source, wind)) for ship in SHIPYARD.values())
