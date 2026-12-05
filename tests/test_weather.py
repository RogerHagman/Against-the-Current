"""Weather, and what it asks of a ship: spells and gusts, press, reefing, fatigue, storms and masts."""
import unittest
from random import Random

from pygame import Vector2

from sailing import MAX_HULL, chart_for
from seas import BISCAY, NARROW_SEAS, RED_SEA, SEAS
from tests.test_ships import docked
from vessels import BALINGER, COG, JALBA, SAIL_SETTINGS
from weather import CLIMATES, GALE, SAIL, STORM, blowing_from, compass, name_for

FRESH, MODERATE, STORMY = 1.4, 1.0, 3.0
OPEN_SEA = chart_for(BISCAY)


def at_sea(vessel=JALBA, crew=None):
    """A ship with a full crew, under way in open water mid-Red Sea."""
    voyage = docked()
    voyage.vessel, voyage.sail, voyage.spread = vessel, len(SAIL_SETTINGS) - 1, 1.0
    voyage.crew = vessel.crew_min if crew is None else crew
    voyage.docked, voyage.anchored = None, False
    return voyage


def made_good(voyage, heading, wind, seconds=6.0, sail=None):
    """Sail on a fixed heading in a steady wind, in the open Atlantic off Biscay; returns the ground made
    to windward (negative: blown back)."""
    voyage.chart, voyage.position, voyage.heading = OPEN_SEA, Vector2(21, 21), heading
    voyage.velocity.update(0, 0)
    voyage.set_wind(wind)
    if sail is not None:
        voyage.sail = sail
        voyage.spread = (0.25, 0.5, 0.75, 1.0)[sail]
    start = voyage.position.copy()
    for _ in range(int(seconds * 30)):
        voyage.update(1 / 30, 0, False, False)
    return (voyage.position - start).dot(-Vector2(wind).normalize())


class Weather(unittest.TestCase):
    def test_every_sea_has_a_climate(self):
        for sea in SEAS:
            self.assertIn(sea.key, CLIMATES, sea.name)

    def test_the_weather_data_hangs_together(self):
        from weather import SCALE, SPELLS
        limits = [limit for limit, _ in SCALE]
        self.assertEqual(limits, sorted(limits))
        self.assertLess(SPELLS["strongest"], SPELLS["gale"][0])
        self.assertLess(SPELLS["gale"][1], SPELLS["storm"][0])
        for key, climate in CLIMATES.items():
            self.assertLess(climate.gales + climate.storms, 0.5, key)
            self.assertTrue(0 <= climate.bearing < 360, key)
        from vessels import VESSELS
        for key, ship in VESSELS.items():
            self.assertTrue(ship.carries > 0 or not ship.sails, key)

    def test_the_wind_stays_within_bounds_over_a_long_voyage(self):
        # The old wind multiplied by a random factor at each shift, and wandered off to nothing or to hurricanes.
        for sea in (RED_SEA, NARROW_SEAS, BISCAY):
            voyage = docked()
            voyage.chart = chart_for(sea)
            voyage.random = Random(11)
            strengths = []
            for _ in range(3000):
                voyage.update_weather(1.0)
                strengths.append(voyage.wind.length())
            self.assertLess(max(strengths), 4.5, sea.name)
            self.assertTrue(0.7 < sorted(strengths)[len(strengths) // 2] < 1.4, sea.name)
            self.assertGreater(sum(s < GALE for s in strengths) / len(strengths), 0.8, sea.name)

    def test_the_wind_veers_gradually_and_blows_from_the_prevailing_quarter(self):
        voyage = docked()
        voyage.random = Random(3)
        quarters, previous = [], voyage.wind_mean.copy()
        for _ in range(2000):
            voyage.update_weather(1 / 10)
            if previous.length_squared() and voyage.wind_mean.length_squared():
                self.assertLess(abs(previous.angle_to(voyage.wind_mean) + 180) % 360 - 180, 2.0)
            previous = voyage.wind_mean.copy()
            quarters.append(compass(-voyage.wind_mean))
        self.assertGreater(sum(q in ("N", "NW", "NE") for q in quarters) / len(quarters), 0.6)  # the Red Sea northerly

    def test_names_and_directions(self):
        self.assertEqual(name_for(1.1), "Moderate breeze")
        self.assertEqual(name_for(GALE), "Gale")
        self.assertEqual(name_for(STORM), "Storm")
        self.assertEqual(compass(-blowing_from(270, 1)), "W")  # a westerly comes from the west
        self.assertEqual(compass(blowing_from(0, 1)), "S")  # a northerly blows south

    def test_a_coming_storm_is_announced(self):
        voyage = at_sea()
        voyage.steady, voyage.wind_time = False, 0
        voyage.random = Random(1)
        import weather
        real = weather.new_spell
        try:
            import sailing
            sailing.new_spell = lambda random, climate: (blowing_from(0, 3.0), 10)
            voyage.update_weather(0.1)
        finally:
            sailing.new_spell = real
        self.assertIn("storm is coming", voyage.notice)
        self.assertLess(voyage.wind.length(), 2.0)  # it builds over some hours: there's time to anchor


class UnderSail(unittest.TestCase):
    def test_a_cog_claws_to_windward_in_a_moderate_breeze_and_it_is_hard_work(self):
        cog = at_sea(COG)
        ground = made_good(cog, 112, Vector2(MODERATE, 0))
        running = -made_good(at_sea(COG), 0, Vector2(MODERATE, 0), seconds=3) * 2
        self.assertGreater(ground, 0.5)  # she makes ground against it...
        self.assertLess(ground, running / 4)  # ...slowly
        self.assertLess(cog.pressure(), 1)  # without being overpressed
        self.assertGreater(cog.fatigue, 4)  # but beating tires the crew
        easy = at_sea(COG)
        made_good(easy, 0, Vector2(MODERATE, 0))
        self.assertEqual(easy.fatigue, 0)  # running free does not

    def test_in_a_fresh_breeze_a_reef_beats_full_sail(self):
        full, reefed = at_sea(COG), at_sea(COG)
        full_ground = made_good(full, 112, Vector2(FRESH, 0), sail=3)
        reefed_ground = made_good(reefed, 112, Vector2(FRESH, 0), sail=2)
        self.assertGreater(full.pressure(), 1)
        self.assertLess(reefed.pressure(), 1)
        self.assertGreater(reefed_ground, full_ground)
        self.assertGreater(full.fatigue, reefed.fatigue)
        self.assertIn("overpressed", full.notice)

    def test_a_short_handed_or_weary_crew_carries_less_sail(self):
        full, short, weary = at_sea(COG), at_sea(COG, crew=4), at_sea(COG)
        weary.fatigue = 90
        for voyage in (full, short, weary):
            voyage.set_wind(Vector2(1.2, 0))
            voyage.heading = 90
        self.assertGreater(short.pressure(), full.pressure())
        self.assertGreater(weary.pressure(), full.pressure())

    def test_no_ship_can_sail_against_a_storm(self):
        for vessel, heading in ((COG, 112), (JALBA, 112)):
            ship = at_sea(vessel)
            self.assertLess(made_good(ship, heading, Vector2(STORMY, 0), seconds=4, sail=0), 0, vessel.name)
        raft = docked()
        raft.docked, raft.anchored = None, False
        raft.chart, raft.position, raft.heading = OPEN_SEA, Vector2(21, 21), 180
        raft.set_wind(Vector2(STORMY, 0))
        start = raft.position.copy()
        for _ in range(90):
            raft.update(1 / 30, 0, True, False)  # paddling hard into it
        self.assertGreater(raft.position.x, start.x)  # blown back all the same

    def test_full_sail_in_a_storm_breaks_the_mast_but_running_close_reefed_survives(self):
        reckless = at_sea(COG)
        made_good(reckless, 0, Vector2(STORMY, 0), seconds=3, sail=3)  # running before it
        self.assertTrue(reckless.dismasted)
        self.assertLess(reckless.hull, MAX_HULL)
        self.assertEqual(SAIL_SETTINGS[reckless.sail], "Close-reefed")
        self.assertIn("mast goes by the board", reckless.notice)
        careful = at_sea(COG)
        made_good(careful, 0, Vector2(STORMY, 0), seconds=10, sail=0)
        self.assertFalse(careful.dismasted)

    def test_at_anchor_a_ship_rides_out_a_storm(self):
        ship = at_sea(COG)
        ship.position = Vector2(60, 50)
        ship.set_wind(Vector2(STORMY, 0))
        ship.toggle_anchor()
        start = ship.position.copy()
        for _ in range(300):
            ship.update(1 / 30, 0, False, False)
        self.assertEqual(ship.position, start)
        self.assertFalse(ship.dismasted)
        self.assertEqual(ship.hull, MAX_HULL)

    def test_a_sail_splits_when_overpressed_below_a_gale(self):
        ship = at_sea(COG)
        made_good(ship, 90, Vector2(1.8, 0), seconds=8, sail=3)
        self.assertFalse(ship.dismasted)
        self.assertEqual(SAIL_SETTINGS[ship.sail], "Close-reefed")

    def test_a_light_ship_keeps_her_mast_below_a_gale(self):
        # A balinger carries little sail: at full sail in a strong breeze she was far enough overpressed that
        # her mast went, and with a new mast stepped and sail made again, went again. Below a gale the sail is
        # what gives, and the spare the crew bends on is close-reefed at once, so the strain doesn't fill again.
        for crew, wind in ((BALINGER.crew_min, 1.94), (BALINGER.crew_max, 1.9)):
            ship = at_sea(BALINGER, crew)
            ship.fatigue = 60
            made_good(ship, 90, Vector2(wind, 0), seconds=12, sail=3)
            self.assertFalse(ship.dismasted, crew)
            self.assertEqual(ship.hull, MAX_HULL)
            self.assertEqual(SAIL_SETTINGS[ship.sail], "Close-reefed")
            self.assertLessEqual(ship.spread, 0.25)
            self.assertIn("sail splits", ship.notice)

    def test_a_split_sail_comes_in_at_once(self):
        ship = at_sea(COG)
        ship.set_wind(Vector2(1.8, 0))
        ship.heading, ship.strain = 90, 99.9
        ship.update(1 / 30, 0, False, False)
        self.assertEqual(ship.sail, 0)
        self.assertEqual(ship.spread, 0.25)
        self.assertEqual(ship.strain, 0)

    def test_a_dismasted_ship_cannot_make_sail_until_a_new_mast_is_stepped(self):
        ship = at_sea(COG)
        ship.dismasted, ship.sail, ship.spread = True, 0, 0.25
        ship.trim(1)
        self.assertEqual(ship.sail, 0)
        self.assertIn("Dismasted", ship.notice)
        need = SAIL["mast_lumber"] * COG.repair_lumber
        ship.lumber = need
        ship.repair()
        self.assertFalse(ship.dismasted)
        self.assertEqual(ship.lumber, 0)
        ship.trim(1)
        self.assertEqual(ship.sail, 1)

    def test_the_shipwright_fits_a_new_mast(self):
        ship = docked()
        ship.buy_vessel(JALBA)
        sound = ship.yard_repair_cost()
        ship.dismasted = True
        self.assertGreater(ship.yard_repair_cost(), sound)
        ship.yard_repair()
        self.assertFalse(ship.dismasted)
        self.assertIn("new mast", ship.notice)


if __name__ == "__main__":
    unittest.main()
