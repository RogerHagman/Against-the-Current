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


class Snow(unittest.TestCase):
    def test_freezing_air_turns_squalls_and_storms_to_snow(self):
        from weather import GALE, STORM, sky
        self.assertEqual(sky(GALE, False, 12, freezing=True).name, "Snow squalls")
        self.assertTrue(sky(STORM, False, 12, freezing=True).snow)
        self.assertEqual(sky(STORM, False, 12, freezing=True).name, "Blizzard")
        self.assertEqual(sky(1.65, False, 12, freezing=True).name, "Light snow")
        self.assertFalse(sky(0.5, False, 12, freezing=True).snow)  # a clear sky lets nothing fall
        self.assertFalse(sky(GALE, True, 12, freezing=True).snow)  # a warm sea never snows
        self.assertFalse(sky(GALE, False, 12).snow)

    def test_it_snows_in_a_baltic_winter_but_not_in_summer(self):
        from pygame import Vector2
        from tests.test_economy import docked
        voyage = docked("Lübeck")
        voyage.wind_mean = Vector2(1.65, 0)  # overcast
        voyage.hours = 4.0  # the small hours
        voyage.day = Seasons.winter(None)
        self.assertTrue(voyage.sky().snow)
        voyage.day = Seasons.summer(None)
        self.assertFalse(voyage.sky().snow)

    def test_the_chart_draws_the_snow(self):
        import pygame
        from pygame import Vector2
        from sky import WeatherLayer
        from tests.test_economy import docked
        pygame.display.init()
        voyage = docked("Lübeck")
        voyage.wind_mean = voyage.wind = Vector2(1.65, 0)
        voyage.hours, voyage.day = 4.0, Seasons.winter(None)
        scene = pygame.Surface((600, 400))
        WeatherLayer().draw(scene, voyage, 1.0)
        self.assertTrue(any(scene.get_at((x, y))[0] > 30 for x in range(0, 600, 3) for y in range(0, 400, 3)))
