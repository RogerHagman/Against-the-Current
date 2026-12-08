"""The calendar and the seasons (almanac.py, [calendar] and [seasons] in data/weather.toml)."""
import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import almanac
from weather import CLIMATES, climate_for


class Calendar(unittest.TestCase):
    def test_the_voyage_begins_on_the_first_of_april(self):
        self.assertEqual(almanac.date(0), "1 April")
        self.assertEqual(almanac.date(30, short=True), "1 May")
        self.assertEqual(almanac.date(275), "1 January")  # the year turns

    def test_each_day_falls_in_the_season_whose_height_is_nearest(self):
        self.assertEqual(almanac.season(0), "spring")
        self.assertEqual(almanac.season(100), "summer")
        self.assertEqual(almanac.season(200), "autumn")
        self.assertEqual(almanac.season(290), "winter")


class Seasons(unittest.TestCase):
    def winter(self):
        return (almanac.HEIGHTS[0][1] - almanac.CALENDAR["start"]) % almanac.YEAR

    def summer(self):
        return (almanac.HEIGHTS[2][1] - almanac.CALENDAR["start"]) % almanac.YEAR

    def test_winter_is_colder_and_stormier_than_summer_in_the_north(self):
        for key in ("narrow_seas", "baltic", "biscay"):
            winter, summer = climate_for(key, self.winter()), climate_for(key, self.summer())
            self.assertLess(winter.temperature, summer.temperature - 10, key)
            self.assertGreater(winter.gales, summer.gales * 2, key)
            self.assertGreater(winter.storms, summer.storms * 2, key)

    def test_the_weather_eases_from_one_season_to_the_next(self):
        temperatures = [climate_for("baltic", self.winter() + step).temperature for step in range(0, 91, 10)]
        self.assertEqual(temperatures, sorted(temperatures))  # warming steadily toward spring
        self.assertAlmostEqual(climate_for("baltic", self.winter()).temperature,
                               CLIMATES["baltic"].temperature + almanac.SEASONS["baltic"]["warmth"][0])

    def test_the_voyage_feels_the_season(self):
        from tests.test_economy import docked
        voyage = docked("London")
        spring = voyage.climate_at(*voyage.here()).temperature
        voyage.day = self.winter()
        self.assertLess(voyage.climate_at(*voyage.here()).temperature, spring - 5)

    def test_a_new_season_is_the_dawn_s_news(self):
        from tests.test_economy import docked
        voyage = docked("London")
        voyage.day = self.winter() - 80  # deep in autumn
        while almanac.season(voyage.day) == "autumn":
            voyage.day += 1
        voyage.new_day()
        self.assertIn("Winter comes", voyage.notice)
        self.assertEqual(voyage.news[0][1], "news")
