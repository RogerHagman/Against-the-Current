"""The wind's zones: each part of the sea keeps its own weather (weather.py, data/weather.toml [zones])."""
import unittest
from random import Random

from pygame import Vector2

import save
from sailing import Voyage, chart_for
from seas import NARROW_SEAS
from weather import ZONES, blend, blowing_from, corners, zone_centre, zone_of


def channel(seed=5):
    voyage = Voyage(chart_for(NARROW_SEAS), Random(seed))
    voyage.update_weather(0.1)
    return voyage


class Zones(unittest.TestCase):
    def test_the_zones_round_her_keep_weather_of_their_own(self):
        voyage = channel()
        apart = 0
        for _ in range(400):
            voyage.update_weather(1.0)
            winds = [voyage.zone(key).mean for key in [voyage.wind_zone, *voyage.zones]]
            spread = max(abs((winds[0].angle_to(wind) + 180) % 360 - 180) for wind in winds)
            apart += spread > 60
        self.assertGreater(apart, 100)  # most of the time, somewhere near her the wind blows quite otherwise

    def test_sailing_into_another_zone_brings_its_weather_and_the_one_left_keeps_hers(self):
        voyage = channel()
        left, mine = voyage.wind_zone, Vector2(voyage.wind_own)
        ahead = (left[0] + 1, left[1])
        theirs = Vector2(voyage.zone(ahead).mean)
        lon, lat = zone_centre(ahead)
        voyage.position = voyage.sea.tile(lon, lat, voyage.chart.size)
        voyage.update_weather(0.01)
        self.assertEqual(voyage.wind_zone, ahead)
        self.assertLess(voyage.wind_own.distance_to(theirs), 0.05)
        self.assertLess(voyage.zones[left].mean.distance_to(mine), 0.05)
        self.assertLess(voyage.wind_mean.distance_to(voyage.wind_own), 0.05)  # at its centre, her zone's wind

    def test_between_zones_the_wind_is_blended_without_falling_calm(self):
        east, west = blowing_from(90, 1.0), blowing_from(270, 1.0)
        self.assertAlmostEqual(blend([(east, 0.5), (west, 0.5)]).length(), 1.0)
        self.assertAlmostEqual(blend([(east, 0.25), (blowing_from(0, 1.0), 0.75)]).length(), 1.0)
        shares = corners(1.0, 51.0)
        self.assertAlmostEqual(sum(share for _, share in shares), 1.0)
        self.assertIn(zone_of(1.0, 51.0), [key for key, _ in shares])

    def test_a_navigator_reads_the_wind_ahead_for_the_compass(self):
        voyage = channel()
        self.assertIsNone(voyage.predicted_wind())
        voyage.captain.set_level("navigation", 1)
        for _ in range(200):  # somewhere ahead, sooner or later, it blows otherwise than here
            voyage.update_weather(1.0)
            ahead = voyage.predicted_wind()
            self.assertIsNotNone(ahead)
            if abs((voyage.wind_mean.angle_to(ahead) + 180) % 360 - 180) > 30:
                break
        else:
            self.fail("the wind ahead was always the wind here")
        voyage.heading += 180  # looking the other way, he reads other zones
        self.assertNotEqual(voyage.predicted_wind(), ahead)

    def test_the_zones_are_saved(self):
        voyage = channel()
        for _ in range(30):
            voyage.update_weather(1.0)
        restored = save.to_voyage(save.voyage(voyage))
        self.assertEqual(restored.wind_zone, voyage.wind_zone)
        self.assertEqual(set(restored.zones), set(voyage.zones))
        key = next(iter(voyage.zones))
        self.assertEqual(restored.zones[key].goal, voyage.zones[key].goal)
        voyage.update_weather(1.0)
        restored.update_weather(1.0)
        self.assertEqual(restored.wind_mean, voyage.wind_mean)  # the same weather goes on


class FairWinds(unittest.TestCase):
    def test_a_fair_wind_drives_her_harder_and_she_carries_her_way_into_a_head_wind(self):
        from tests.test_weather import at_sea, made_good
        from vessels import COG
        running = at_sea(COG)
        made_good(running, 0, Vector2(1.0, 0), seconds=2)  # before the wind
        self.assertGreater(running.fair_gain(), 1.2)
        fast = running.speed
        while abs((running.heading - 0 + 180) % 360 - 180) < 140:  # she rounds up into a head wind...
            running.update(1 / 120, 1, False, False)
        for _ in range(15):  # ...and half an hour on, she still has way on her
            running.update(1 / 30, 0, False, False)
        self.assertGreater(running.speed, fast * 0.4)
        beam = at_sea(COG)
        beam.set_wind(Vector2(1.0, 0))
        beam.heading = 90
        self.assertEqual(beam.fair_gain(), 1 + 0.3 * (1 - 90 / 100))


if __name__ == "__main__":
    unittest.main()
