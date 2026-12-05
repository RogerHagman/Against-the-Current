"""The sky and the air: what the title bar names and how warm it is, and the rain, dust, gloom and lightning
drawn over the chart."""
import unittest
from unittest import mock

import pygame
from pygame import Vector2

import sky
import ui
from tests.test_ship_fx import under_way
from vessels import COG
from weather import SAIL
from market import FOOD, WATER
from weather import CLIMATES, GALE, SKY, STORM, WARMTH, air, exposure, severity, temperature
from weather import sky as sky_over

SAIL_RECOVERY = SAIL["recovery"]


class Sky(unittest.TestCase):
    def test_the_sky_follows_the_wind(self):
        self.assertEqual(sky_over(0.5, False, 12).name, "Fair")
        self.assertEqual(sky_over(0.5, False, 23).name, "Clear")  # the moon at night
        self.assertEqual(sky_over(1.2, False, 12).icon, "sun_cloud")
        self.assertEqual(sky_over(1.7, False, 12).name, "Overcast")
        self.assertEqual(sky_over(GALE + 0.1, False, 12).name, "Squalls of rain")
        self.assertEqual(sky_over(STORM + 0.1, False, 12).name, "Storm")

    def test_rain_and_gloom_grow_with_the_weather(self):
        fair, squalls, storm = (sky_over(strength, False, 12) for strength in (0.8, GALE + 0.1, STORM + 0.2))
        self.assertEqual((fair.rain, fair.gloom), (0.0, 0.0))
        self.assertGreater(squalls.rain, 0)
        self.assertLess(squalls.gloom, storm.gloom)
        self.assertLessEqual(storm.gloom, SKY["gloom"])
        self.assertTrue(storm.lightning)

    def test_a_warm_sea_s_gale_blows_dust_not_rain(self):
        gale = sky_over(GALE + 0.1, True, 12)
        self.assertEqual((gale.name, gale.rain, gale.dust), ("Blowing dust", 0.0, True))
        self.assertGreater(sky_over(STORM + 0.2, True, 12).rain, 0)  # but a storm rains anywhere

    def test_every_sky_has_its_icon(self):
        for strength in (0.3, 1.2, 1.7, GALE + 0.1, STORM + 0.2):
            for warm in (False, True):
                for hour in (3, 12):
                    self.assertIn(sky_over(strength, warm, hour).icon, ui.ICON_ROWS)


class Temperature(unittest.TestCase):
    def test_the_afternoon_is_warmer_than_the_small_hours(self):
        red = CLIMATES["red_sea"]
        self.assertGreater(temperature(red, SKY["warmest"], 1.0), temperature(red, SKY["warmest"] - 12, 1.0))
        self.assertAlmostEqual(temperature(red, SKY["warmest"], 1.0), red.temperature + red.swing / 2, delta=0.5)

    def test_the_red_sea_is_warmer_than_the_narrow_seas(self):
        self.assertGreater(temperature(CLIMATES["red_sea"], 12, 1.0), temperature(CLIMATES["narrow_seas"], 12, 1.0) + 10)

    def test_wind_and_rain_cool_the_air(self):
        narrow = CLIMATES["narrow_seas"]
        self.assertLess(temperature(narrow, 12, STORM), temperature(narrow, 12, 1.0))
        self.assertLess(temperature(narrow, 12, 1.0, rain=1.0), temperature(narrow, 12, 1.0))

    def test_the_voyage_reads_its_own_sky_and_air(self):
        ship = under_way(COG, wind=Vector2(0, STORM + 0.2))
        self.assertEqual(ship.sky().name, "Storm")
        self.assertIsInstance(ship.temperature(), int)


class HeatAndCold(unittest.TestCase):
    """Between 10 and 25°C nothing changes; past either end, each degree weighs more than the last."""

    def ship_in(self, celsius):
        ship = under_way(COG)
        patcher = mock.patch.object(type(ship), "air", return_value=float(celsius))
        patcher.start()
        self.addCleanup(patcher.stop)
        return ship

    def test_the_comfortable_range_changes_nothing(self):
        low, high = WARMTH["comfortable"]
        for celsius in (low, 18, high):
            ship = self.ship_in(celsius)
            self.assertEqual(ship.exposure(), (0.0, 0.0))
            self.assertEqual(ship.exposure_fatigue(), 0.0)
            self.assertAlmostEqual(ship.ration_hours(WATER), WATER.lasts / ship.mouths)

    def test_heat_drinks_the_water_faster_degree_by_degree(self):
        hours = {}
        for celsius in (20, 30, 35):
            ship = self.ship_in(celsius)
            hours[celsius] = ship.ration_hours(WATER), ship.ration_hours(FOOD)
            mock.patch.stopall()
        self.assertAlmostEqual(hours[20][0] / hours[30][0], 1 + WARMTH["heat_water"] * severity(5))
        self.assertLess(hours[35][0], hours[30][0])
        self.assertAlmostEqual(hours[35][1], hours[20][1])  # the food goes as ever

    def test_cold_eats_the_food_faster(self):
        ship = self.ship_in(4)
        self.assertAlmostEqual(FOOD.lasts / ship.mouths / ship.ration_hours(FOOD), 1 + WARMTH["cold_food"] * severity(6))

    def test_either_tires_the_crew_at_sea(self):
        hot = self.ship_in(30)
        self.assertAlmostEqual(hot.exposure_fatigue(), WARMTH["exposure_fatigue"] * severity(5))
        mock.patch.stopall()
        cold = self.ship_in(6)
        self.assertAlmostEqual(cold.exposure_fatigue(), WARMTH["exposure_fatigue"] * severity(4))
        cold.fatigue = 10
        cold.update_fatigue(1.0, recovery=3.0)
        self.assertAlmostEqual(cold.fatigue, 10 - 3 + WARMTH["exposure_fatigue"] * severity(4))  # resting, but slower

    def test_each_degree_bites_harder_than_the_last(self):
        steps = [severity(degrees + 1) - severity(degrees) for degrees in range(0, 40)]
        self.assertTrue(all(later > earlier for earlier, later in zip(steps, steps[1:])))

    def test_the_arctic_is_far_worse_than_a_cool_day_off_southampton(self):
        southampton = self.ship_in(8)
        cool = southampton.exposure_fatigue(), southampton.ration_hours(FOOD)
        mock.patch.stopall()
        arctic = self.ship_in(-30)
        bitter = arctic.exposure_fatigue(), arctic.ration_hours(FOOD)
        self.assertLess(cool[0], 0.2)  # barely felt
        self.assertGreater(bitter[0], 50 * cool[0])  # twenty times the degrees, far more than twenty times the toll
        self.assertGreater(bitter[0], SAIL_RECOVERY * 2)  # no rest to be had: the crew tires even sailing easy
        self.assertLess(bitter[1], cool[1] / 3)  # the food goes three times as fast and more

    def test_the_red_sea_s_afternoon_is_hot_and_the_narrow_seas_comfortable(self):
        red, narrow = CLIMATES["red_sea"], CLIMATES["narrow_seas"]
        self.assertGreater(exposure(air(red, 15, 1.0))[0], 0)
        self.assertEqual(exposure(air(narrow, 15, 1.0)), (0.0, 0.0))


class Drawn(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.display.set_mode((1, 1))

    def test_a_storm_darkens_and_rains_on_the_chart(self):
        layer = sky.WeatherLayer()
        scene = pygame.Surface((600, 400))
        scene.fill((100, 120, 160))
        ship = under_way(COG, wind=Vector2(1.5, STORM))
        layer.draw(scene, ship, 1.0)  # between flashes
        average = pygame.transform.average_color(scene)
        self.assertLess(average[0] + average[1] + average[2], 100 + 120 + 160 + 40)  # darker, rain and all
        self.assertTrue(any(key[0] == "rain" for key in layer.tiles))

    def test_fair_weather_leaves_the_chart_alone(self):
        scene = pygame.Surface((300, 200))
        scene.fill((100, 120, 160))
        sky.WeatherLayer().draw(scene, under_way(COG, wind=Vector2(0, 0.8)), 1.0)
        self.assertEqual(tuple(pygame.transform.average_color(scene))[:3], (100, 120, 160))

    def test_lightning_flashes_now_and_then(self):
        moments = [step / 100 for step in range(0, round(sky.BEAT * 100))]
        lit = sum(sky.flashing(moment) for moment in moments)
        self.assertTrue(0 < lit < len(moments) * 0.1)


if __name__ == "__main__":
    unittest.main()
