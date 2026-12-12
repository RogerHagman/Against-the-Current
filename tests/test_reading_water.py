"""Reading the water (C) pays (Roger): it shows the tide and rides a fair one, shows the shoals and keeps her
off them, and reads signs of harbours not yet on your charts. Unread, a shoal may ground her, with no harm to
her hull, until the tide lifts her off or the crew kedges her off (Space)."""
import json
import unittest
import unittest.mock

from pygame import Vector2

import save
import waters
from sailing import GROUND, SIGHT, PortTraffic, Voyage, chart_for
from seas import BALTIC, NARROW_SEAS
from vessels import COG


def flooding(hours=0.0):
    """An hour when the Narrow Seas' flood runs strongly."""
    while waters.stream(hours, waters.TIDES["narrow_seas"]["phase"]) < 0.5:
        hours += 0.25
    return hours


def at_sea(sea=NARROW_SEAS):
    voyage = Voyage(chart_for(sea))
    voyage.docked, voyage.anchored, voyage.begun = None, False, True
    voyage.vessel, voyage.crew = COG, 10
    return voyage


class TheTide(unittest.TestCase):
    def test_reading_rides_a_fair_stream_and_never_a_foul_one(self):
        voyage = at_sea()
        voyage.hours = flooding()
        flow = waters.tide("narrow_seas", voyage.hours)
        voyage.heading = Vector2(1, 0).angle_to(flow)  # along the flood
        self.assertEqual(voyage.work_the_tide(), Vector2())  # unread, the open sea's tide doesn't touch her
        voyage.read_water()
        self.assertGreater(voyage.work_the_tide().length(), 0.4)
        self.assertIn("fair for her", voyage.notice)
        self.assertIn("turns in", voyage.notice)
        voyage.heading = (voyage.heading + 180) % 360  # against it
        self.assertEqual(voyage.work_the_tide(), Vector2())
        self.assertIn("foul", voyage.tide_words())

    def test_the_baltic_has_no_tide_to_read(self):
        voyage = at_sea(BALTIC)
        self.assertIsNone(voyage.tide_words())
        self.assertEqual(waters.tide("baltic", 5.0), Vector2())

    def test_the_tide_turns_and_rises(self):
        hours = flooding()
        turns = waters.turns_in("narrow_seas", hours)
        before = waters.stream(hours + turns - 0.2, 0.0)
        after = waters.stream(hours + turns + 0.2, 0.0)
        self.assertLess(before * after, 0)
        self.assertLess(waters.height("narrow_seas", hours), waters.height("narrow_seas", hours + 0.5))  # rising


class Shoals(unittest.TestCase):
    def on_the_goodwins(self):
        voyage = at_sea()
        name, centre, _ = next(shoal for shoal in voyage.shoals() if shoal[0] == "Goodwin Sands")
        voyage.position = Vector2(centre)
        voyage.speed = 3.0
        voyage.random = unittest.mock.Mock(wraps=voyage.random)
        voyage.random.random = lambda: 0.0  # whatever can happen, does
        voyage.hours = next(h / 4 for h in range(200) if waters.height("narrow_seas", h / 4) < -0.8)  # low water
        return voyage

    def test_the_sea_s_shoals_and_the_rutter_s_are_on_every_chart(self):
        voyage = at_sea()
        names = {name for name, *_ in voyage.shoals()}
        self.assertIn("Goodwin Sands", names)
        self.assertTrue(at_sea(BALTIC).shoals())

    def test_sailing_blind_over_a_shoal_she_takes_the_ground_unharmed(self):
        voyage = self.on_the_goodwins()
        hull = voyage.hull
        voyage.take_ground(0.1)
        self.assertGreater(voyage.aground, 0)
        self.assertEqual(voyage.hull, hull)
        self.assertIn("Goodwin Sands", voyage.notice)
        where = Vector2(voyage.position)
        voyage.set_wind(Vector2(0, 1.5))
        for _ in range(10):
            voyage.update(0.05, 0, False, False)
        self.assertEqual(voyage.position, where)  # she lies there

    def test_kedging_heaves_her_off_and_she_floats_clear(self):
        voyage = self.on_the_goodwins()
        voyage.take_ground(0.1)
        fatigue = voyage.fatigue
        voyage.toggle_anchor()  # Space, aground: kedge her off
        self.assertFalse(voyage.anchored)
        self.assertEqual(voyage.aground, GROUND["kedge_hours"])
        self.assertGreater(voyage.fatigue, fatigue)
        for _ in range(12):
            voyage.update(0.05, 0, False, False)
        self.assertEqual(voyage.aground, 0)
        self.assertTrue(voyage.afloat)
        voyage.speed = 3.0
        voyage.take_ground(0.1)  # still over the sand, but just off it: she won't ground again at once
        self.assertEqual(voyage.aground, 0)

    def test_reading_the_water_keeps_her_clear_and_shows_the_sand(self):
        voyage = self.on_the_goodwins()
        voyage.read_water()
        voyage.take_ground(0.1)
        self.assertEqual(voyage.aground, 0)
        self.assertIn("Goodwin Sands", {name for name, *_ in voyage.shoal_signs()})
        self.assertIn("Shoal water: Goodwin Sands", voyage.notice)

    def test_a_raft_draws_too_little_to_ground(self):
        voyage = self.on_the_goodwins()
        voyage.vessel = Voyage(chart_for(NARROW_SEAS)).vessel
        voyage.take_ground(0.1)
        self.assertEqual(voyage.aground, 0)

    def test_a_harbour_s_pilots_bring_her_in_clear(self):
        voyage = at_sea()
        voyage.position = Vector2(voyage.chart.ports[0].position)
        self.assertIsNone(voyage.shoal_here())

    def test_the_plate_says_aground_and_what_to_do(self):
        import ui
        voyage = self.on_the_goodwins()
        voyage.take_ground(0.1)
        words, level = ui.helm_note(voyage)
        self.assertIn("Kedge off (Space)", words)
        self.assertEqual(level, ui.TROUBLE)


class SignsOfLand(unittest.TestCase):
    def test_the_water_tells_of_a_harbour_beyond_sight_and_marks_it_roughly(self):
        voyage = at_sea()
        port = voyage.chart.ports[0]
        voyage.charted.discard(port.name)
        voyage.position = Vector2(port.position) + Vector2(SIGHT * 1.5, 0)
        voyage.discover()
        self.assertFalse(voyage.on_charts(port.name))
        voyage.read_water()
        self.assertIn("a harbour lies to the", voyage.notice)
        self.assertIn(port.name, voyage.signs)
        self.assertNotIn(port.name, voyage.notice)  # the water tells where, not the name
        (centre, radius), = voyage.sign_marks()
        self.assertLess(centre.distance_to(port.position), SIGHT * 1.5 * 0.2 + 0.5)
        voyage.position = Vector2(port.position) + Vector2(SIGHT - 1, 0)
        voyage.discover()
        self.assertNotIn(port.name, voyage.signs)
        self.assertEqual(voyage.sign_marks(), [])

    def test_signs_and_grounding_are_saved(self):
        voyage = at_sea()
        voyage.signs["Calais"] = [1.8, 50.95]
        voyage.aground, voyage.afloat = 1.5, True
        traffics = {NARROW_SEAS.key: PortTraffic(voyage.chart)}
        saved = save.restore(json.loads(json.dumps(save.snapshot(voyage, NARROW_SEAS, traffics)))).voyage
        self.assertEqual(saved.signs, {"Calais": [1.8, 50.95]})
        self.assertEqual((saved.aground, saved.afloat), (1.5, True))
