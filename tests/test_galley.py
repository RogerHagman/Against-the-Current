"""Galley oars, independent of wind and canvas."""
import unittest

from pygame import Vector2

from ship_fx import trim_of
from shipyard import art
from tests.test_audio import listen
from tests.test_weather import at_sea
from vessels import VESSELS


def calm(key="galley", crew=None):
    v = at_sea(VESSELS[key], crew)
    v.heading = 0
    v.set_wind(Vector2())
    v.velocity.update(0, 0)
    v.fatigue = 0
    return v


def stroke(v, sprint=False, row=True):
    v.update(1 / 30, 0, False, False, row=row, sprint=sprint)


class Galley(unittest.TestCase):
    def test_pursuit_in_a_calm(self):
        idle, steady, fast = calm(), calm(), calm()
        for _ in range(25):
            stroke(idle, row=False)
            stroke(steady)
            stroke(fast, sprint=True)
        self.assertAlmostEqual(idle.velocity.x, 0)
        self.assertGreater(steady.velocity.x, 1)
        self.assertGreater(fast.velocity.x, steady.velocity.x * 1.5)
        self.assertGreater(fast.fatigue, steady.fatigue)
        self.assertGreater(steady.fatigue, idle.fatigue)
        self.assertEqual(fast.rowing, 2)
        stroke(fast, row=False)
        self.assertEqual(fast.rowing, 0)

    def test_holding_sprint_slows_back_to_cruising_speed(self):
        v = calm()
        v.position = Vector2(31, 32)
        speeds = []
        for _ in range(120):
            stroke(v, sprint=True)
            speeds.append(v.velocity.x)
        self.assertEqual(v.rowing, 1)
        self.assertLess(v.velocity.x, max(speeds) * .65)
        self.assertEqual(v.hull, 100)

    def test_exhaustion_and_recovery(self):
        v = calm()
        v.fatigue = 74.5
        stroke(v, sprint=True)
        self.assertEqual(v.rowing, 2)
        stroke(v, sprint=True)
        self.assertEqual(v.rowing, 1)
        v.fatigue = 100
        stroke(v, sprint=True)
        self.assertEqual(v.rowing, 0)
        v.fatigue = 94
        stroke(v)
        self.assertEqual(v.rowing, 0)
        v.fatigue = 89
        stroke(v)
        self.assertEqual(v.rowing, 1)

    def test_requires_available_crew_and_a_free_galley(self):
        anchored = calm()
        anchored.anchored = True
        grounded = calm()
        grounded.aground = 2
        for v in (anchored, grounded, calm(crew=0), calm("carrack")):
            stroke(v, sprint=True)
            self.assertEqual(v.rowing, 0)
            self.assertAlmostEqual(v.velocity.x, 0)
        short, full = calm(crew=8), calm()
        stroke(short, sprint=True)
        stroke(full)
        self.assertEqual(short.rowing, 1)
        self.assertLess(short.velocity.x, full.velocity.x)

    def test_stroke_animates_banks_and_changes_sound_cadence(self):
        v = calm()
        bank = art("galley")
        def blades(frame):
            model = bank.build(0, trim_of(v), frame)
            return [points for points, paint, layer, _ in model.faces if layer == "outboard" and paint == "oak"]
        self.assertEqual(blades(0), blades(3))
        stroke(v)
        self.assertNotEqual(blades(0), blades(3))
        normal = listen(v, frames=90).count("oar")
        self.assertGreater(normal, 0)
        stroke(v, sprint=True)
        self.assertGreater(listen(v, frames=90).count("oar"), normal)

    def test_carrack_capacity(self):
        import save
        ship = VESSELS["carrack"]
        self.assertEqual((ship.price, ship.cargo, ship.stores), (40000, 180, 130))
        v = calm("carrack")
        v.hold.cargo_limit, v.hold.supply_limit = 150, 96
        hold = save.restore(save.snapshot(v, v.sea, {})).voyage.hold
        self.assertEqual((hold.cargo_limit, hold.supply_limit), (180, 130))

    def test_reload_keeps_exhaustion_but_releases_the_key(self):
        import save
        v = calm()
        stroke(v)
        resumed = save.restore(save.snapshot(v, v.sea, {})).voyage
        self.assertEqual(resumed.rowing, 0)
        v.fatigue = 100
        stroke(v)
        resumed = save.restore(save.snapshot(v, v.sea, {})).voyage
        stroke(resumed, sprint=True)
        self.assertTrue(resumed.oars_spent)
        self.assertEqual(resumed.rowing, 0)
