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


class Oscillation(unittest.TestCase):
    def winter(self):
        return Seasons.winter(None)

    def test_a_positive_year_is_mild_and_stormy_in_the_north_and_calm_in_the_south(self):
        day = self.winter()
        for key in ("narrow_seas", "baltic"):
            plain, wild = climate_for(key, day), climate_for(key, day, 1.5)
            self.assertGreater(wild.temperature, plain.temperature + 2)
            self.assertGreater(wild.gales, plain.gales * 1.4)
        self.assertLess(climate_for("iberia", day, 1.5).storms, climate_for("iberia", day).storms * 0.6)

    def test_a_negative_year_is_hard_in_the_north_with_easterlies_and_stormy_in_the_south(self):
        day = self.winter()
        hard = climate_for("baltic", day, -1.5)
        self.assertLess(hard.temperature, climate_for("baltic", day).temperature - 4)
        self.assertAlmostEqual(hard.easterly, 0.45)
        self.assertGreater(climate_for("biscay", day, -1.5).storms, climate_for("biscay", day).storms)
        self.assertEqual(climate_for("red_sea", day, -1.5), climate_for("red_sea", day))

    def test_summer_barely_feels_it(self):
        summer = Seasons.summer(None)
        self.assertLess(abs(climate_for("baltic", summer, 2).temperature - climate_for("baltic", summer).temperature),
                        1.3)

    def test_easterly_spells_blow_from_the_east(self):
        from random import Random
        from weather import new_spell
        hard = climate_for("baltic", self.winter(), -2.0)
        winds = [new_spell(Random(seed), hard)[0] for seed in range(200)]
        from_east = sum(wind.x < 0 for wind in winds)  # blowing toward the west
        self.assertGreater(from_east, 60)

    def test_the_index_is_drawn_per_year_on_its_own_chances_and_saved(self):
        import save
        from tests.test_economy import docked
        voyage = docked("London")
        state = voyage.random.getstate()
        first = voyage.nao_index()
        later = voyage.nao_index(day=500)
        self.assertEqual(voyage.random.getstate(), state)  # the voyage's own chances untouched
        self.assertEqual(sorted(voyage.nao), [-1, 0])
        self.assertTrue(all(abs(index) <= almanac.NAO["limit"] for index in voyage.nao.values()))
        restored = save.to_voyage(save.voyage(voyage))
        self.assertEqual((restored.nao_index(), restored.nao_index(day=500)), (first, later))

    def test_the_winter_s_notice_names_its_temper_and_word_comes_from_other_seas(self):
        from tests.test_economy import docked
        voyage = docked("Lübeck")
        voyage.day = self.winter() - 80
        while almanac.season(voyage.day) == "autumn":
            voyage.day += 1
        voyage.nao[almanac.nao_year(voyage.day)] = -1.6
        voyage.new_day()
        self.assertIn("a hard, still winter", voyage.notice)
        self.assertTrue(any("Word from Iberia" in words for _, _, words in voyage.news))

    def test_a_hard_winter_makes_northern_furs_and_grain_dear(self):
        from market import GOODS
        from tests.test_economy import docked
        prices = {}
        for index in (-1.6, 1.6):
            voyage = docked("Lübeck")
            voyage.day = self.winter() - 30
            voyage.nao[almanac.nao_year(voyage.day)] = index
            for _ in range(40):
                voyage.day += 1
                voyage.new_day()
            listing = voyage.markets["Lübeck"].get(GOODS["furs"]) or voyage.markets["Lübeck"][GOODS["grain"]]
            prices[index] = listing.level
        self.assertGreater(prices[-1.6], prices[1.6] * 1.1)


class Meteorology(unittest.TestCase):
    def voyage_with_navigator(self, level):
        from officers import LEVELS
        from tests.test_economy import docked
        voyage = docked("London")
        voyage.captain.experience["navigation"] = LEVELS[level]
        return voyage

    def test_the_book_is_sold_at_one_chancery_a_year(self):
        voyage = self.voyage_with_navigator(5)
        self.assertIn(voyage.book_port(), almanac.NAO["book"]["ports"])

    def test_only_a_master_navigator_can_learn_it_and_then_reads_the_winter_truly(self):
        from sailing import HOURS_PER_DAY
        days = almanac.NAO["book"]["study_days"]
        novice = self.voyage_with_navigator(4)
        novice.book = True
        novice.study(days * HOURS_PER_DAY + 1)
        self.assertIsNone(novice.forecaster())
        master = self.voyage_with_navigator(5)
        master.book = True
        master.study(days * HOURS_PER_DAY - 1)
        self.assertIsNone(master.forecaster())
        master.study(2)
        self.assertIs(master.forecaster(), master.captain)
        master.day = (almanac.NAO["draw_day"] + 10 - almanac.CALENDAR["start"]) % almanac.YEAR  # mid October
        master.nao[almanac.nao_year(master.day)] = -1.6
        said = [master.weather_wise() for _ in range(40)]
        told = [words for words in said if words]
        self.assertTrue(told)
        self.assertTrue(all("hard winter" in words and words.startswith("You hear") for words in told))

    def test_buying_the_book_at_its_chancery(self):
        voyage = self.voyage_with_navigator(5)
        port = voyage.book_port()
        from tests.test_economy import docked
        voyage = docked(port)
        voyage.hold.coins = 5000
        voyage.buy_book()
        self.assertTrue(voyage.book)
        self.assertEqual(voyage.hold.coins, 5000 - almanac.NAO["book"]["price"])
        self.assertIsNone(voyage.book_port())
