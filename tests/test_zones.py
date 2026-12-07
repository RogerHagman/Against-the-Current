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

    def test_a_navigator_sees_the_zones_round_her_and_further_the_better_he_is(self):
        voyage = channel()
        self.assertEqual(voyage.zone_winds(), [])
        voyage.captain.set_level("navigation", 1)
        near = voyage.zone_winds()
        self.assertEqual(len(near), (2 * ZONES["sight"] + 1) ** 2)
        self.assertEqual(near[0][0], voyage.wind_zone)
        voyage.captain.set_level("navigation", 5)
        self.assertEqual(len(voyage.zone_winds()), (2 * ZONES["sight_most"] + 1) ** 2)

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


if __name__ == "__main__":
    unittest.main()
