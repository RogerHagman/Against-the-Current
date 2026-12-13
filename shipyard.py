"""The shipyard: every vessel type in the game, each assembled from the ships.py kit.

A type is a builder that takes the wind's angle to the hull (degrees from the bow toward
starboard, in the direction the air moves) and returns a Model. Register new types with
@ship_type. Keep each recipe true to its period and coast, and note the evidence it rests on.
Sizes are in art pixels and compressed on purpose: real lengths run from a few metres to
well over thirty, but every vessel still has to read on the chart.
"""
from dataclasses import dataclass
from typing import Callable

from pygame import Vector3

import ship_fittings as fittings
from ships import (Model, RAMPS, ShipArt, beam_ends, bowsprit, hull, lateen_rig, lug_rig, oars, post, square_rig,
                   steering_oar, stern_rudder)

SHIPYARD = {}


@dataclass(frozen=True)
class ShipType:
    key: str
    name: str
    region: str
    era: str
    build: Callable[[float], Model]


def ship_type(key, name, region, era):
    def register(build):
        SHIPYARD[key] = ShipType(key, name, region, era, build)
        return build
    return register


def art(key):
    return ShipArt(SHIPYARD[key].build)


@ship_type("raft", "Castaway's raft", "anywhere", "any age")
def raft(wind_angle, *, viewer=False):
    """Lashed logs with a small mat sail, a water jar, and the castaway at the steering paddle."""
    model = Model()
    length, count, spacing, radius = 26, 6, 2.6, 1.1
    fittings.raft_logs(model, length, count, spacing, radius, viewer)
    half_width = (count - 1) / 2 * spacing + radius
    model.waterline = [Vector3(x, half_width * f, 0) for x, f in
                       ((-length * 0.5, 0.9), (-length * 0.2, 1.0), (length * 0.2, 1.0), (length * 0.5, 0.55))]

    # The castaway stands aft at the steering paddle; the red headcloth marks the player.
    model.person(-9.0, 0.6, 1.4, headcloth="headcloth", pose="steer")
    first = len(model.faces)
    model.face(((-9.4, 1.6, 5.6), (-15.5, 2.6, -0.8), (-15.0, 3.4, -0.8), (-8.8, 2.2, 5.6)), "spar", "outboard")
    model.box((-15.2, 3.0, -1.2), (2.6, 0.7, 1.6), "spar", "outboard")

    model.steering.append(model.faces[first:])
    head, foot_a, foot_b, rig = square_rig(model, 4.0, 1.4, 18, 16.5, 4.6, 5.2, 6.0, wind_angle, "mat")
    model.lines = [(head, Vector3(length * 0.46, 0, 1.4), None), (head, Vector3(-length * 0.40, 0, 1.4), None),
                   (foot_a, Vector3(-length * 0.22, -half_width * 0.8, 1.4), rig),
                   (foot_b, Vector3(-length * 0.22, half_width * 0.8, 1.4), rig)]
    return model


@ship_type("faering", "Færing", "Norway, the North Sea and the Baltic", "9th-15th century")
def faering(wind_angle, *, viewer=False):
    """The Norse four-oared boat: the smallest of the clinker boats that worked every northern shore.

    After the færing found with the Gokstad ship (about 900), a light double-ended clinker boat of about
    six and a half metres rowed with two pairs of oars, and the Norwegian færings that kept its lines for
    centuries after: high curving stem and stern, a steering oar on the starboard quarter, and a small
    square sail on a mast stepped amidships when the wind served.
    """
    model = Model()
    length, beam, freeboard = 26, 8, 3.8
    bands = ((0.0, 0.34, "oak"), (0.34, 0.66, "oak_b"), (0.66, 0.88, "oak"), (0.88, 1.0, "rail"))
    shape = hull(model, length, beam, freeboard, bands, stations=22 if viewer else 16, sheer=0.48, stern_sheer=0.42, bilge=0.86,
                 seams=((0.34, "lap"), (0.66, "lap")))
    fittings.rails(model, shape, viewer, "madder", 0.22, "rail")
    # Stem and stern sweep up alike: she is double-ended, and either end could meet a sea.
    stem_top = shape.bow + (2.2, 0, 3.0)
    stern_top = shape.stern + (-2.2, 0, 3.0)
    post(model, shape.waterline[-1] + (-0.4, 0, 0), stem_top, 0.9, "oak_b")
    post(model, shape.waterline[0] + (0.4, 0, 0), stern_top, 0.9, "oak_b")
    quarter = shape.at(-9.5)
    steering_oar(model, Vector3(quarter.x, quarter.y, quarter.z), 1, 9)
    oars(model, shape, 2, -4.0, 5.0, 5.0, rowers=False)

    fittings.thwarts(model, shape, (-4, 5), "oak_b")
    fittings.net(model, 8.5, 0, 1.65, 2.8, 3.8, viewer)
    fittings.coil(model, -2, 1.6, 1.72, 1.23, viewer)
    model.person(-8.5, -0.6, 1.8, headcloth=None, body="tunic", pose="steer")
    model.person(6.5, 1.0, 1.8, headcloth="madder", body="tunic", pose="haul")

    head, foot_a, foot_b, rig = square_rig(model, 0.5, 1.6, 24, 21.0, freeboard + 2.0, 6.5, 7.5, wind_angle,
                                           "sail", rows=4, bonnet=False)
    model.lines += [(head, stem_top, None), (head, stern_top, None),
                    (foot_a, Vector3(-6, -beam * 0.45, freeboard), rig),
                    (foot_b, Vector3(-6, beam * 0.45, freeboard), rig)]
    fittings.rigging(model, viewer)
    fittings.sail_bands(model, 6, {0:"madder", 5:"madder"})
    return model


@ship_type("pescareza", "Caravela pescareza", "Portugal and Andalusia", "13th-15th century")
def pescareza(wind_angle, *, viewer=False):
    """The little fishing caravel of the Portuguese and Andalusian coast, the boat the exploring caravel grew from.

    Portuguese charters name caravelas from the middle 1200s as small fishing and coasting boats, long
    before the Henrican voyages. No period image of one survives; this follows the later caravel at a
    fisherman's scale: an open carvel hull with a small square stern, a stern rudder and tiller, and a
    single lateen on a mast stepped well forward.
    """
    model = Model()
    length, beam, freeboard = 28, 9, 4.2
    bands = ((0.0, 0.2, "pitch"), (0.2, 0.56, "oak"), (0.56, 0.64, "pitch_b"), (0.64, 0.88, "oak_b"),
             (0.88, 1.0, "rail"))
    shape = hull(model, length, beam, freeboard, bands, stations=22 if viewer else 16, sheer=0.35, stern=0.34, stern_sheer=0.18)
    fittings.rails(model, shape, viewer, "indigo", 0.31, "rail")
    stem_top = shape.bow + (1.6, 0, 2.2)
    post(model, shape.waterline[-1] + (-0.4, 0, 0), stem_top, 0.9, "oak_b")
    tiller = stern_rudder(model, shape.waterline[0] + (-0.3, 0, 0), freeboard * 1.2, 2.8, "oak")
    model.lines.append((tiller, Vector3(-9.5, 0, freeboard * 1.05), None))

    fittings.thwarts(model, shape, (-6, 8), "oak")
    fittings.net(model, -2.5, .5, 1.85, 4, 3.6, viewer)
    fittings.coil(model, 2, -1.75, 1.89, 1.25, viewer)
    fittings.vessel(model, 2.5, 1.6, 1.94, ((0,.84,None), (.9,1.12,"thatch"), (1,1.16,"rope"),
                                           (1.78,1.3,"thatch"), (1.94,1.38,"spar")), viewer)
    model.person(-10.0, 0.4, 2.2, headcloth="madder", body="tunic", pose="steer")
    model.person(-1.0, -2.2, 2.2, headcloth=None, body="tunic", pose="haul")

    head, clew, lee, rig = lateen_rig(model, 5.0, 2.0, 24, 30, wind_angle, "sail", rake=0.12)
    model.lines += [(head, stem_top, None), (head, Vector3(-3, beam * 0.46, freeboard), None),
                    (head, Vector3(-3, -beam * 0.46, freeboard), None),
                    (clew, Vector3(-8, lee * beam * 0.42, freeboard * 1.1), rig)]
    fittings.rigging(model, viewer)
    fittings.sail_bands(model, 7, {6:"ochre"})
    return model


@ship_type("jalba", "Jalba", "Red Sea", "12th-14th century")
def jalba(wind_angle, *, viewer=False):
    """The Red Sea's sewn-plank cargo and pilgrim ship.

    Ibn Jubayr (1183): planks sewn with coir, no nails, pilgrims packed aboard.
    Agius, Classic Ships of Islam: square sails of palm-leaf matting, one or two masts;
    double-ended with straight raked posts; black hulls in 13th-century paintings, limed
    below the waterline; stern-hung rudders shown from the 1130s.
    """
    model = Model()
    length, beam, freeboard = 44, 12, 6.4
    shape = hull(model, length, beam, freeboard,
                 ((0.0, 0.16, "lime"), (0.16, 0.47, "pitch"), (0.47, 0.80, "pitch_b"), (0.80, 1.0, "rail")),
                 stations=22 if viewer else 16, sheer=0.34, seams=((0.47, "stitch"), (0.80, "stitch")))
    fittings.rails(model, shape, viewer, "ochre", 0.67, "teak")
    stem_top = shape.bow + (2.4, 0, 3.4)
    stern_top = shape.stern + (-2.0, 0, 3.0)
    post(model, shape.waterline[-1] + (-0.4, 0, 0), stem_top, 1.1, "pitch_b")
    post(model, shape.waterline[0] + (-0.6, 0, 0), stern_top, 1.1, "pitch_b")
    tiller = stern_rudder(model, shape.waterline[0], freeboard * 1.25, 4.0, "pitch")
    model.lines.append((tiller, Vector3(-15.5, 0.6, freeboard * 1.2), None))

    # Bales of cotton and bolts of indigo and madder cloth, water jars forward, a mat awning aft.
    for x, y, ramp in ((-4.0, -2.4, "bale"), (-4.0, 2.4, "indigo"), (6.0, -2.2, "madder"), (6.0, 2.3, "bale")):
        fittings.bale(model, x, y, 2.6, 4.2, 3.6, 3.6, ramp)
    for x in (12.5, 15.0):
        fittings.water_jar(model, x, -.7, 2.65, viewer)
    fittings.awning(model, -11.2, 4, 6, 3.55, "thatch", "bale", viewer)
    # Pilgrims in white crowd the open hull; the crew wear coloured headcloths.
    for x, y, cloth in ((-0.6, 2.6, "robe"), (9.5, 0.4, "robe"), (3.4, -1.0, "indigo"), (-7.4, 2.8, "robe")):
        model.person(x, y, 2.6, headcloth=cloth, pose="sit" if x < 0 else "haul" if cloth == "indigo" else "stand")
    model.person(-16.2, 0.4, 3.4, headcloth="madder", pose="steer")

    main_head, main_a, main_b, main = square_rig(model, 2.0, 2.4, 34, 31.0, freeboard + 3.2, 10.5, 12.5,
                                                 wind_angle, "mat")
    mizzen_head, mizzen_a, mizzen_b, mizzen = square_rig(model, -14.0, 2.6, 22, 19.5, freeboard + 4.0, 5.0, 6.0,
                                                         wind_angle, "mat")
    model.lines += [(main_head, stem_top, None), (mizzen_head, main_head + (0, 0, -3), None),
                    (main_head, Vector3(-6, beam * 0.46, freeboard), None),
                    (main_head, Vector3(-6, -beam * 0.46, freeboard), None),
                    (mizzen_head, stern_top, None),
                    (main_a, Vector3(-8, -beam * 0.45, freeboard * 1.1), main),
                    (main_b, Vector3(-8, beam * 0.45, freeboard * 1.1), main),
                    (mizzen_a, Vector3(-19, -beam * 0.3, freeboard * 1.3), mizzen),
                    (mizzen_b, Vector3(-19, beam * 0.3, freeboard * 1.3), mizzen)]
    fittings.stitched_posts(model, shape, viewer)
    fittings.rigging(model, viewer)
    return model


@ship_type("sunbuq", "Sunbuq", "Red Sea", "13th-14th century")
def sunbuq(wind_angle, *, viewer=False):
    """A small sewn coasting boat of the Red Sea ports.

    Ibn Battuta (1330s) crossed and coasted the Red Sea in sunbuqs, small open boats that
    ferried people and goods between the pilgrim ports. The sewn, double-ended hull follows
    the jalba; the single raked yard is an inference from later Red Sea craft, not a period image.
    """
    model = Model()
    length, beam, freeboard = 32, 9, 4.8
    shape = hull(model, length, beam, freeboard,
                 ((0.0, 0.18, "lime"), (0.18, 0.55, "teak"), (0.55, 0.82, "teak_b"), (0.82, 1.0, "rail")),
                 stations=22 if viewer else 16, sheer=0.39, seams=((0.55, "stitch"),))
    fittings.rails(model, shape, viewer, "indigo", 0.4, "teak_b")
    stem_top = shape.bow + (2.6, 0, 3.0)
    stern_top = shape.stern + (-1.4, 0, 2.2)
    post(model, shape.waterline[-1] + (-0.4, 0, 0), stem_top, 1.0, "teak_b")
    post(model, shape.waterline[0] + (-0.5, 0, 0), stern_top, 1.0, "teak_b")
    tiller = stern_rudder(model, shape.waterline[0], freeboard * 1.25, 3.2, "teak")
    model.lines.append((tiller, Vector3(-11.0, 0.4, freeboard * 1.1), None))

    fittings.bale(model, -3, 0, 2.2, 4, 4.6, 3, "bale")
    fittings.water_jar(model, 6.7, -1.3, 2.25, viewer)
    fittings.coil(model, 7.7, 1.52, 2.25, 1.22, viewer)
    fittings.thwarts(model, shape, (-7.5, 10.4), "teak")
    model.person(1.5, 1.8, 2.2, headcloth="indigo", pose="haul")
    model.person(-11.4, 0.4, 2.6, headcloth="madder", pose="steer")

    head, clew, lee, rig = lateen_rig(model, 4.0, 2.2, 26, 34, wind_angle, "mat", rake=0.16)
    model.lines += [(head, stem_top, None), (head, Vector3(-4, beam * 0.46, freeboard), None),
                    (head, Vector3(-4, -beam * 0.46, freeboard), None),
                    (clew, Vector3(-9, lee * beam * 0.42, freeboard * 1.1), rig)]
    fittings.stitched_posts(model, shape, viewer)
    fittings.rigging(model, viewer)
    return model


@ship_type("markab", "Markab", "Red Sea and Indian Ocean", "12th-14th century")
def markab(wind_angle, *, viewer=False):
    """The great sewn ship of the Karimi spice merchants.

    Markab is simply "ship", the word the sources use for the large ocean-going vessels that carried
    pepper and cloth from Aden up to Aydhab and Jeddah. Sewn teak planking as on the jalba (and as on
    the earlier Belitung wreck); square mat sails on two masts; a roofed deckhouse aft for the merchants.
    """
    model = Model()
    length, beam, freeboard = 56, 15, 7.6
    shape = hull(model, length, beam, freeboard,
                 ((0.0, 0.14, "lime"), (0.14, 0.44, "teak"), (0.44, 0.52, "pitch_b"), (0.52, 0.84, "teak_b"),
                  (0.84, 1.0, "rail")),
                 stations=22 if viewer else 16, sheer=0.37, seams=((0.44, "stitch"), (0.84, "stitch")))
    fittings.rails(model, shape, viewer, "madder", 0.96, "teak_b")
    stem_top = shape.bow + (3.0, 0, 3.8)
    stern_top = shape.stern + (-2.0, 0, 3.4)
    post(model, shape.waterline[-1] + (-0.4, 0, 0), stem_top, 1.3, "teak_b")
    post(model, shape.waterline[0] + (-0.6, 0, 0), stern_top, 1.3, "teak_b")
    tiller = stern_rudder(model, shape.waterline[0], freeboard * 1.3, 4.6, "teak")
    # The merchants' deckhouse aft, roofed with palm matting; the helmsman stands on its roof.
    fittings.gallery(model, -23, -12, freeboard*.9, 4.2, 4.5, "teak_b", "indigo", viewer, "thatch")
    model.lines.append((tiller, Vector3(-21.0, 0.4, freeboard * 0.9 + 4.2), None))

    for x, y, ramp in ((-6.0, -2.6, "bale"), (-6.0, 2.6, "indigo"), (0.0, -2.6, "madder"), (0.0, 2.6, "bale"),
                       (8.0, 0.0, "bale")):
        fittings.bale(model, x, y, 3, 4.4, 4, 3.8, ramp)
    for x in (14.0, 16.6):
        fittings.water_jar(model, x, -.85, 3, viewer)
    for x, y, cloth, pose in ((-2.5, 0.2, "madder", "haul"), (11.5, -2.0, "indigo", "stand"),
                              (4.0, 3.0, "robe", "sit")):
        model.person(x, y, 3.0, headcloth=cloth, pose=pose)
    model.person(-20.5, 0.4, freeboard * 0.9 + 4.2, headcloth="madder", pose="steer")

    main_head, main_a, main_b, main = square_rig(model, 0.0, 2.6, 44, 40.0, freeboard + 4.0, 13.5, 15.5,
                                                 wind_angle, "mat")
    fore_head, fore_a, fore_b, fore = square_rig(model, 17.0, 3.0, 30, 27.0, freeboard + 4.0, 7.0, 8.0,
                                                 wind_angle, "mat", flag=False)
    model.lines += [(fore_head, stem_top, None), (main_head, fore_head + (0, 0, -3), None),
                    (main_head, Vector3(-8, beam * 0.47, freeboard), None),
                    (main_head, Vector3(-8, -beam * 0.47, freeboard), None),
                    (main_head, stern_top, None),
                    (main_a, Vector3(-11, -beam * 0.45, freeboard * 1.1), main),
                    (main_b, Vector3(-11, beam * 0.45, freeboard * 1.1), main),
                    (fore_a, Vector3(9, -beam * 0.45, freeboard * 1.05), fore),
                    (fore_b, Vector3(9, beam * 0.45, freeboard * 1.05), fore)]
    fittings.stitched_posts(model, shape, viewer)
    fittings.rigging(model, viewer, ratlines=True)
    return model


@ship_type("cog", "Cog", "North Sea and Baltic", "13th-14th century")
def cog(wind_angle, *, viewer=False):
    """Hanseatic cargo carrier after the Bremen cog (c. 1380) and town seals.
    The chart keeps the same hull, stern gallery and sail with fewer subpixel fittings.
    """
    m = Model()
    bands = ((0, .13, "pitch"), (.13, .43, "oak"), (.43, .53, "pitch_b"), (.53, .78, "oak_b"),
             (.78, .85, "pitch"), (.85, .96, "madder"), (.96, 1, "rail"))
    shape = hull(m, 54, 16, 8, bands, sheer=.32, stations=22 if viewer else 14, bilge=.94,
                 seams=tuple((f, "lap") for f in (.13, .25, .36, .53, .65, .78, .96)))
    bow = shape.bow + (3, 0, 5)
    post(m, shape.waterline[-1] - (.6, 0, 0), bow, 1.2, "oak_b")
    post(m, shape.waterline[0], shape.stern + (-2, 0, 4), 1.3, "oak_b")
    stock = stern_rudder(m, shape.waterline[0] - (1, 0, 0), 12, 5, "pitch_b")
    beam_ends(m, shape, range(-18, 19, 5), .70, "rail")
    for side in (-1, 1):
        for fraction, color in ((.97, "ochre"), (.84, "rail"), (.54, "pitch"), (.43, "oak")):
            path = [a.lerp(b, fraction) for a, b in zip(shape.waterline, shape.gunwale)]
            m.marks.append(([Vector3(p.x, side * p.y, p.z) for p in path], side, RAMPS[color][-1]))
        for p in shape.gunwale[1:-1:1 if viewer else 2]:
            m.box((p.x, side * p.y, p.z - .3), (.38, .45, 1.35), "oak", "detail")
        for a, b in zip(shape.gunwale, shape.gunwale[1:]):
            start, end = Vector3(a.x, side*a.y, a.z+1), Vector3(b.x, side*b.y, b.z+1)
            if viewer:
                m.prism(start, end, .25, "rail", "detail", 3)
            else:
                m.marks.append(([start, end], side, RAMPS["rail"][-1]))
    # A gallery of dark uprights, red panels and ochre mouldings aft.
    m.box((-20, 0, 9.5), (14, 11, 5.3), "oak", "detail", "planks")
    for z, h, wood in ((10, .45, "pitch"), (13.7, .35, "ochre"), (14, .8, "madder"), (14.8, .35, "rail")):
        m.box((-20, 0, z), (14.6, 11.6, h), wood, "detail")
    for x in range(-27, -12, 2):
        for side in (-1, 1):
            m.box((x, side * 5.65, 9.9), (.43, .5, 7), "spar", "detail")
            if x < -13:
                m.box((x+1, side*5.56, 11.2), (1.3, .2, 1.8), "pitch", "detail")
                m.box((x+1, side*5.71, 11.2), (.15, .16, 1.8), "rail", "detail")
    for side in (-1, 1):
        m.box((-20, side * 5.65, 16.8), (14.6, .58, .42), "rail", "detail")
        m.box((-27, side * 5.65, 17.2), (.55, .55, 1), "ochre", "detail")
    for x in (-27, -13):
        m.box((x, 0, 16.8), (.55, 11.5, .42), "rail", "detail")
    for x in (-7, -3, 7, 11):
        m.prism((x,-3,6), (x,3,6), 1.7, "cask", "cargo")
        for y in (-2, 2):
            m.prism((x,y,6), (x,y+.32,6), 1.8, "iron", "cargo")
    if viewer:
        # The viewer adds its own articulated steering watch and moving bar.
        m.person(-20, 1, 15, "madder", "steer", "indigo")
    else:
        m.person(-17, 2.3, 15, "madder", "stand", "indigo")
        m.person(-20, -.7, 15, "indigo", "steer", "robe")
        m.box(stock, (.8, .8, 6), "oak", "detail")
        m.box((stock.x + 2, 0, 17.6), (5, .6, .6), "spar", "detail")
    m.person(-9, -3, 6, "indigo", "stand", "robe")
    m.person(3, 4, 6, None, "haul", "tunic")
    m.person(16, -1, 7, "madder", "stand", "indigo")
    head, a, b, rig = square_rig(m, 1, 5, 51, 45, 15, 15, 17, wind_angle, "sail", rows=12)
    m.lines.extend(((head,bow,None),(a,Vector3(-12,-7,9),rig),(b,Vector3(-12,7,9),rig)))
    for side in (-1,1):
        ropes = [Vector3(x,side*7.6,9) for x in (-11,-8,-5,-2)]
        eye = head - (0,0,4)
        for foot in ropes:
            m.lines.append((eye,foot,None))
        for i in range(1, 16, 1 if viewer else 3):
            m.lines.append((ropes[0].lerp(eye,i/20),ropes[-1].lerp(eye,i/20),None))
    # A merchant's lozenge and forked house mark painted on the moving linen.
    panels = [ps for ps, _, layer, _ in m.faces if layer == "sail"]
    if len(panels) >= 54:
        rows = len(panels)//6
        def cloth(u, v):
            col, row = int(u*6), int(v*rows)
            tl,tr,br,bl = panels[row*6+col]
            return tl.lerp(tr,u*6-col).lerp(bl.lerp(br,u*6-col),v*rows-row)
        for path in (((.5,.19),(.69,.39),(.5,.59),(.31,.39),(.5,.19)),
                     ((.5,.12),(.5,.68)), ((.40,.26),(.60,.26)), ((.5,.57),(.6,.68))):
            m.trims.append(([cloth(*p) for p in path], RAMPS["madder"][2],rig))
    return m


@ship_type("balinger", "Balinger", "Channel and Biscay", "14th-15th century")
def balinger(wind_angle, *, viewer=False):
    """The small, quick clinker ship of the Channel: coaster, despatch boat and raider.

    After English and Breton records and seals: a low open clinker hull with a raked stem, a single
    square sail, a stern rudder, and a few sweeps a side to work in and out of harbour or chase in a calm.
    """
    model = Model()
    length, beam, freeboard = 36, 10, 5.4
    bands = ((0.0, 0.3, "oak"), (0.3, 0.62, "oak_b"), (0.62, 0.86, "oak"), (0.86, 1.0, "rail"))
    shape = hull(model, length, beam, freeboard, bands, stations=22 if viewer else 16, sheer=0.32, bilge=0.9,
                 seams=((0.3, "lap"), (0.62, "lap")))
    fittings.rails(model, shape, viewer, "indigo", 0.42, "oak_b")
    stem_top = shape.bow + (2.8, 0, 2.6)
    stern_top = shape.stern + (-2.0, 0, 2.0)
    post(model, shape.waterline[-1] + (-0.5, 0, 0), stem_top, 1.1, "oak_b")
    post(model, shape.waterline[0] + (-0.5, 0, 0), stern_top, 1.1, "oak_b")
    stern_rudder(model, shape.waterline[0] + (-0.8, 0, 0), freeboard * 1.25, 3.6, "oak")
    oars(model, shape, 5, -8.0, 9.0, 7.0)

    fittings.thwarts(model, shape, (-8,-3.75,.5,4.75,9), "indigo")
    fittings.hooped_cask(model, -5.7, 0, 2.6, 1.25, 4)
    fittings.coil(model, 7, 1.6, 2.6, 1.55, viewer)
    model.box((-13,0,5.15),(5.5,6.1,.53),"oak_b","detail","planks")
    model.person(-14.5, 0.4, freeboard * 1.05, headcloth=None, body="tunic", pose="steer")
    model.person(10.0, -1.2, 2.4, headcloth="madder", body="tunic", pose="haul")

    head, foot_a, foot_b, rig = square_rig(model, 2.0, 2.0, 34, 30.0, freeboard + 2.6, 9.5, 10.5, wind_angle,
                                           "sail", rows=5)
    model.lines += [(head, stem_top, None), (head, stern_top, None),
                    (foot_a, Vector3(-8, -beam * 0.45, freeboard), rig),
                    (foot_b, Vector3(-8, beam * 0.45, freeboard), rig)]
    fittings.rigging(model, viewer, ratlines=True)
    fittings.sail_bands(model, 6, {1:"indigo",4:"indigo"})
    return model


@ship_type("hulk", "Hulk", "North Sea and Baltic", "14th-15th century")
def hulk(wind_angle, *, viewer=False):
    """The great round-hulled bulk carrier of the later Hanse, outgrowing the cog.

    After the seal of New Shoreham (1295) and Hanseatic seals of the 1400s: a deep banana-shaped hull
    whose planking sweeps up to end at the gunwale with no stem or sternpost, castles built onto both
    ends, a single great square sail and a fighting top at the masthead.
    """
    model = Model()
    length, beam, freeboard = 56, 18, 10.0
    bands = ((0.0, 0.2, "pitch"), (0.2, 0.42, "oak"), (0.42, 0.62, "oak_b"), (0.62, 0.82, "oak"),
             (0.82, 1.0, "rail"))
    # Planks run up to meet at either end: a high, curving sheer and no posts at all.
    shape = hull(model, length, beam, freeboard, bands, stations=22 if viewer else 16, sheer=0.65, stern_sheer=0.55, bilge=0.97,
                 seams=((0.2, "lap"), (0.42, "lap"), (0.62, "lap")))
    fittings.rails(model, shape, viewer, "madder", 1.14, "rail")
    stern_rudder(model, shape.waterline[0] + (-0.6, 0, 0), freeboard * 1.35, 5.0, "oak")
    fittings.gallery(model, 16.0, 27.0, freeboard * 1.3, 5.6, shape.at(21).y * 0.92, "oak_b", "madder", viewer)
    fittings.gallery(model, -27.5, -15.0, freeboard * 1.25, 6.4, shape.at(-21).y * 0.94, "oak_b", "madder", viewer)
    beam_ends(model, shape, (-9, -2, 5, 12), 0.6)

    for x in (-8.0, -3.0, 2.0, 7.0):
        fittings.hooped_cask(model, x, 0, 4.8, 1.9, 6.8)
    fittings.bale(model, 11, 0, 4.6, 4.4, 7, 3.6, "bale")
    fittings.stern_lights(model, -27.65, 14.3, shape.at(-21).y*.92, "madder", viewer)
    for x, y, hood in ((-11.0, 2.6, "madder"), (0.0, -3.0, None), (9.0, 3.0, "indigo")):
        model.person(x, y, 4.0, headcloth=hood, body="tunic", pose="haul" if hood is None else "stand")
    model.person(-21.0, 0.6, freeboard * 1.25 + 6.4, headcloth="madder", body="tunic", pose="steer")
    model.person(21.0, -1.0, freeboard * 1.3 + 5.6, headcloth=None, body="tunic")

    # A tiny topsail stands in for the fighting top's crow's nest: the top itself is the box under it.
    head, foot_a, foot_b, rig = square_rig(model, 0.0, 3.0, 62, 47.0, freeboard + 5.0, 14.5, 16.0, wind_angle,
                                           "sail", rows=7, topsail=(58.0, 54.0, 3.0, 3.4))
    model.lines += [(head, shape.bow + (0, 0, 4.0), None), (head, shape.stern + (0, 0, 4.0), None),
                    (head, Vector3(-10, beam * 0.48, freeboard), None),
                    (head, Vector3(-10, -beam * 0.48, freeboard), None),
                    (foot_a, Vector3(-13, -beam * 0.45, freeboard * 1.05), rig),
                    (foot_b, Vector3(-13, beam * 0.45, freeboard * 1.05), rig)]
    fittings.rigging(model, viewer, ratlines=True)
    fittings.merchant_mark(model, (((.34,.33),(.5,.17),(.66,.33),(.5,.5),(.34,.33)),
                                    ((.5,.17),(.5,.68)), ((.34,.54),(.66,.54))), "madder", 6)
    return model


@ship_type("nef", "Nave", "Mediterranean", "13th century")
def nef(wind_angle, *, viewer=False):
    """A Genoese or Venetian round ship of the crusading fleets.

    Two lateen masts, the foremast the taller, steering oars on both quarters, castles at
    bow and stern, carvel planking with a heavy wale.
    """
    model = Model()
    length, beam, freeboard = 52, 15, 7.6
    bands = ((0.0, 0.14, "pitch"), (0.14, 0.46, "teak"), (0.46, 0.54, "pitch_b"), (0.54, 0.84, "teak_b"),
             (0.84, 1.0, "rail"))
    shape = hull(model, length, beam, freeboard, bands, stations=22 if viewer else 16, sheer=0.43)
    fittings.rails(model, shape, viewer, "vermilion", 0.9, "teak")
    stem_top = shape.bow + (1.6, 0, 3.6)
    stern_top = shape.stern + (-1.4, 0, 3.0)
    post(model, shape.waterline[-1] + (-0.4, 0, 0), stem_top, 1.2, "teak_b")
    post(model, shape.waterline[0] + (-0.6, 0, 0), stern_top, 1.2, "teak_b")
    quarter = shape.at(-19)
    for side in (-1, 1):
        steering_oar(model, Vector3(quarter.x, side * quarter.y, quarter.z), side, 14)
    fittings.gallery(model, -26.0, -15.5, freeboard * 1.25, 4.4, shape.at(-19).y * 0.96, "teak_b", "vermilion", viewer)
    fittings.gallery(model, 15.5, 24.0, freeboard * 1.2, 3.6, shape.at(19).y * 0.96, "teak_b", "vermilion", viewer)

    for x in (-6.0, 0.0, 6.0):
        fittings.bale(model, x, 0, 3, 4.4, 6, 3.4, "bale")
    fittings.hatch(model, 11.6, 3.2, 4.2, 5, viewer)
    model.person(-19, .8, 13.9, "madder", "steer", "indigo")
    if not viewer:
        model.person(-19, -3.1, 13.9, "indigo", "stand", "robe")
    for x, y, hood in ((-9.0, 2.6, "madder"), (3.0, -2.6, None), (10.0, 2.4, "indigo")):
        model.person(x, y, 3.0, headcloth=hood, body="tunic", pose="haul" if hood is None else "stand")

    fore_head, fore_clew, fore_lee, fore = lateen_rig(model, 11.0, 3.0, 42, 58, wind_angle, "sail", rake=0.14)
    main_head, main_clew, main_lee, main = lateen_rig(model, -5.0, 3.0, 34, 46, wind_angle, "sail", rake=0.06,
                                                      flag=False)
    model.lines += [(fore_head, stem_top, None), (main_head, fore_head + (0, 0, -4), None),
                    (fore_head, Vector3(4, beam * 0.48, freeboard), None),
                    (fore_head, Vector3(4, -beam * 0.48, freeboard), None),
                    (main_head, stern_top, None),
                    (fore_clew, Vector3(-4, fore_lee * beam * 0.45, freeboard * 1.1), fore),
                    (main_clew, Vector3(-20, main_lee * beam * 0.4, freeboard * 1.3), main)]
    fittings.rigging(model, viewer)
    fittings.merchant_mark(model, (((.46,.24),(.64,.42),(.76,.24)),
                                    ((.64,.42),(.64,.69)), ((.51,.55),(.78,.55))), "madder", 7)
    return model


@ship_type("junk", "Ocean junk", "South China Sea", "13th century")
def junk(wind_angle, *, viewer=False):
    """A Fujian ocean-going junk of the Song and Yuan.

    After the Quanzhou ship (c. 1272) and travellers' accounts: a broad hull with transom
    ends and a high stern, lime-putty (chunam) seams, a large stern rudder, and tall
    battened lug sails of matting on three masts.
    """
    model = Model()
    length, beam, freeboard = 58, 18, 8.0
    bands = ((0.0, 0.16, "lime"), (0.16, 0.48, "teak"), (0.48, 0.56, "vermilion"), (0.56, 0.86, "teak_b"),
             (0.86, 1.0, "rail"))
    shape = hull(model, length, beam, freeboard, bands, stations=22 if viewer else 16, sheer=0.27, stern_sheer=0.55, bow=0.34, stern=0.56,
                 seams=((0.16, "lap"), (0.86, "lap")))
    fittings.rails(model, shape, viewer, "vermilion", 1.14, "teak_b")
    tiller = stern_rudder(model, shape.waterline[0] + (-0.6, 0, 0), freeboard * 1.3, 4.6, "teak")
    fittings.junk_house(model, viewer)
    model.person(-19, .8, 12.8, "madder", "steer", "indigo")
    model.lines.append((tiller, Vector3(-22, 0, 12.8), None))
    fittings.hatch(model, 16.8, 3.5, 3.8, 8.4, viewer)
    for x in (-6.0, 0.0, 6.0, 12.0):
        fittings.bale(model, x, 0, 3.4, 4.4, 7, 3.6, "bale" if x % 12 else "indigo")
    for x, y in ((-9.0, 3.0), (3.0, -3.4), (15.0, 2.0)):
        model.person(x, y, 3.4, headcloth=None, body="indigo", pose="haul" if x > 10 else "stand")

    fore_head, fore_clew, fore_lee, fore = lug_rig(model, 20.0, 3.0, 34, 15, freeboard + 4.0, wind_angle, "junk",
                                                   battens=6, flag=False)
    main_head, main_clew, main_lee, main = lug_rig(model, 3.0, 3.0, 48, 22, freeboard + 4.0, wind_angle, "junk",
                                                   battens=8)
    mizzen_head, mizzen_clew, mizzen_lee, mizzen = lug_rig(model, -13.0, 4.0, 32, 13, freeboard + 6.0, wind_angle,
                                                           "junk", battens=6, flag=False)
    model.lines += [(main_clew, Vector3(-8, main_lee * beam * 0.4, freeboard), main),
                    (fore_clew, Vector3(10, fore_lee * beam * 0.4, freeboard), fore),
                    (mizzen_clew, Vector3(-24, mizzen_lee * beam * 0.3, freeboard * 1.4), mizzen)]
    fittings.rigging(model, viewer)
    return model


@ship_type("caravel", "Caravela latina", "Atlantic coast of Iberia", "15th century")
def caravel(wind_angle, *, viewer=False):
    """The Portuguese exploring caravel of the Henrican voyages.

    Two or three lateen masts, a slim hull (about 3.5 to 1), a shallow draught, a stern rudder and a
    low sterncastle; the red cross of the Order of Christ on the sails. The flat transom follows
    modern reconstructions rather than a confirmed period source.
    """
    model = Model()
    length, beam, freeboard = 42, 12, 6.2
    bands = ((0.0, 0.18, "pitch"), (0.18, 0.50, "oak"), (0.50, 0.58, "pitch_b"), (0.58, 0.86, "oak_b"),
             (0.86, 1.0, "rail"))
    shape = hull(model, length, beam, freeboard, bands, stations=22 if viewer else 16, sheer=0.38, stern=0.42, stern_sheer=0.25)
    fittings.rails(model, shape, viewer, "indigo", 0.77, "oak")
    stem_top = shape.bow + (1.8, 0, 2.6)
    post(model, shape.waterline[-1] + (-0.4, 0, 0), stem_top, 1.1, "oak_b")
    tiller = stern_rudder(model, shape.waterline[0] + (-0.4, 0, 0), freeboard * 1.25, 3.6, "oak")
    fittings.gallery(model, -19.5, -11.0, freeboard * 1.12, 3.0, shape.at(-14).y * 0.97, "oak_b", "indigo", viewer)
    model.lines.append((tiller, Vector3(-14.0, 0, freeboard * 1.12), None))

    for x in (-3.0, 3.0):
        fittings.hooped_cask(model, x, 0, 3.4, 1.5, 5.2)
    fittings.hatch(model, 10.1, 3.4, 4.7, 5.5, viewer)
    fittings.coil(model, -8, -2.7, 3.2, 1.46, viewer)
    model.person(-15.0, 0.4, freeboard * 1.12 + 3.0, headcloth="madder", body="tunic", pose="steer")
    model.person(6.0, -1.8, 3.0, headcloth=None, body="tunic", pose="haul")
    model.person(-6.0, 2.2, 3.0, headcloth="indigo", body="tunic")

    main_head, main_clew, main_lee, main = lateen_rig(model, 6.0, 2.6, 36, 46, wind_angle, "sail", rake=0.10,
                                                      cross=True)
    mizzen_head, mizzen_clew, mizzen_lee, mizzen = lateen_rig(model, -9.0, 2.6, 26, 30, wind_angle, "sail",
                                                              rake=0.04, flag=False, cross=True)
    model.lines += [(main_head, stem_top, None), (main_head, Vector3(0, beam * 0.48, freeboard), None),
                    (main_head, Vector3(0, -beam * 0.48, freeboard), None), (mizzen_head, main_head + (0, 0, -6), None),
                    (main_clew, Vector3(-6, main_lee * beam * 0.45, freeboard * 1.1), main),
                    (mizzen_clew, Vector3(-19, mizzen_lee * beam * 0.35, freeboard * 1.3), mizzen)]
    fittings.rigging(model, viewer)
    return model


@ship_type("carrack", "Carrack", "Atlantic and Mediterranean", "late 15th-16th century")
def carrack(wind_angle, *, viewer=False):
    """The great ship of the age of exploration.

    A high forecastle projecting over the bow and a sterncastle behind; square courses on the fore and
    main masts with a main topsail over a fighting top; a lateen on the mizzen; a bowsprit; heavy wales.
    """
    model = Model()
    length, beam, freeboard = 56, 17, 8.6
    bands = ((0.0, 0.14, "pitch"), (0.14, 0.40, "oak"), (0.40, 0.47, "pitch_b"), (0.47, 0.70, "oak_b"),
             (0.70, 0.77, "pitch_b"), (0.77, 0.90, "oak"), (0.90, 1.0, "rail"))
    shape = hull(model, length, beam, freeboard, bands, stations=22 if viewer else 16, sheer=0.4, bilge=0.9)
    fittings.rails(model, shape, viewer, "madder", 1.1, "rail")
    stern_top = shape.stern + (-1.6, 0, 2.6)
    post(model, shape.waterline[0] + (-0.6, 0, 0), stern_top, 1.3, "oak_b")
    stern_rudder(model, shape.waterline[0] + (-0.8, 0, 0), freeboard * 1.3, 4.4, "oak")
    # The forecastle rides high and juts out over the stem; the sterncastle sits lower behind.
    fittings.gallery(model, 17.0, 30.5, freeboard * 1.25, 6.0, shape.at(20).y * 0.9, "oak_b", "madder", viewer)
    fittings.gallery(model, -29.0, -14.0, freeboard * 1.2, 5.4, shape.at(-20).y * 0.97, "oak_b", "madder", viewer)
    sprit = bowsprit(model, Vector3(28.0, 0, freeboard * 1.25 + 3.0), 14.0, lift=0.35)

    for x in (-6.0, 0.0, 6.0):
        fittings.bale(model, x, 0, 3.6, 4.4, 7, 3.8, "bale")
    fittings.stern_lights(model, -29.1, 11.9, shape.at(-20).y*.95, "ochre", viewer)
    fittings.braces(model, shape, (-19,-13,-7,7,13,19), "pitch_b")
    fittings.hatch(model, 12, 3.9, 5, 6, viewer)
    for j in range(1,5):
        foot = Vector3(28, 0, freeboard*1.25+3).lerp(sprit,j/6)
        model.lines.append((foot, shape.bow, None))
    model.person(-21.0, 0.6, freeboard * 1.2 + 5.4, headcloth=None, body="tunic", pose="steer")
    model.person(23.0, -1.0, freeboard * 1.25 + 6.0, headcloth="madder", body="tunic")
    model.person(-4.0, 2.6, 3.4, headcloth=None, body="tunic", pose="haul")
    model.person(9.0, -2.4, 3.4, headcloth="indigo", body="tunic")

    fore_head, fore_a, fore_b, fore = square_rig(model, 19.0, 4.0, 42, 38.0, freeboard * 1.25 + 7.0, 8.5, 10.0,
                                                 wind_angle, "sail", rows=4, cross=True, flag=False)
    main_head, main_a, main_b, main = square_rig(model, 1.0, 3.0, 62, 44.0, freeboard + 6.0, 13.0, 15.0,
                                                 wind_angle, "sail", rows=6, cross=True,
                                                 topsail=(58.0, 48.0, 6.5, 8.5))
    mizzen_head, mizzen_clew, mizzen_lee, mizzen = lateen_rig(model, -17.0, freeboard * 1.2 + 5.4, 40, 30,
                                                              wind_angle, "sail", rake=0.04, flag=False)
    model.lines += [(fore_head, sprit, None), (main_head, fore_head + (0, 0, -2), None),
                    (main_head, Vector3(-8, beam * 0.48, freeboard), None),
                    (main_head, Vector3(-8, -beam * 0.48, freeboard), None),
                    (mizzen_head, stern_top, None),
                    (main_a, Vector3(-10, -beam * 0.45, freeboard * 1.1), main),
                    (main_b, Vector3(-10, beam * 0.45, freeboard * 1.1), main),
                    (fore_a, Vector3(10, -beam * 0.45, freeboard * 1.05), fore),
                    (fore_b, Vector3(10, beam * 0.45, freeboard * 1.05), fore),
                    (mizzen_clew, Vector3(-27, mizzen_lee * beam * 0.35, freeboard * 1.4), mizzen)]
    fittings.rigging(model, viewer, ratlines=True)
    return model


@ship_type("galley", "Galea sottile", "Mediterranean", "14th-16th century")
def galley(wind_angle, *, viewer=False):
    """The Venetian light war galley.

    Long, narrow and low, rowed by a bank of oars on each side, with a great lateen on a mast that
    could be lowered, a beaked spur at the bow and an awning over the poop.
    """
    model = Model()
    length, beam, freeboard = 64, 9, 3.4
    bands = ((0.0, 0.25, "pitch"), (0.25, 0.70, "teak_b"), (0.70, 0.84, "vermilion"), (0.84, 1.0, "rail"))
    shape = hull(model, length, beam, freeboard, bands, stations=22 if viewer else 16, sheer=0.26, stern_sheer=0.5, bilge=0.9)
    fittings.rails(model, shape, viewer, "ochre", 0.28, "teak")
    stern_top = shape.stern + (-1.6, 0, 3.8)
    post(model, shape.waterline[0] + (-0.6, 0, 0), stern_top, 1.1, "teak_b")
    stern_rudder(model, shape.waterline[0] + (-0.8, 0, 0), freeboard * 1.6, 3.2, "teak")
    # The spur: a long beak projecting forward at the waterline's height above the stem.
    bow = shape.bow
    model.face((bow + (-1.0, 0, -0.6), bow + (11.0, 0, 0.6), bow + (11.0, 0, 1.4), bow + (-1.0, 0, 0.6)),
               "pitch_b", "detail")
    # An awning of striped cloth on hoops over the poop.
    model.box((-25,0,3.8),(10,6.6,.96),"teak_b","detail","planks")
    fittings.awning(model, -22.3, 4.76, 6.2, 3.23, "madder", "robe", viewer)
    fittings.galley_banks(model, shape, viewer)
    fittings.coil(model, 25.3, 0, 2.08, 1.49, viewer)
    model.person(4.0, 1.0, 2.0, headcloth="indigo", body="tunic", pose="haul")
    model.person(-28.5, 0.4, freeboard * 1.4, headcloth="madder", body="tunic", pose="steer")

    head, clew, lee, rig = lateen_rig(model, 8.0, 2.0, 30, 50, wind_angle, "sail", rake=0.06, tack_drop=0.18)
    model.lines += [(head, bow + (2.0, 0, 1.0), None), (head, Vector3(-8, beam * 0.5, freeboard), None),
                    (head, Vector3(-8, -beam * 0.5, freeboard), None),
                    (clew, Vector3(-14, lee * beam * 0.45, freeboard * 1.2), rig)]
    fittings.rigging(model, viewer)
    fittings.sail_bands(model, 7, {6:"madder"})
    return model
