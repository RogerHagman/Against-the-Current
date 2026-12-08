"""Time in port ([port_time] in economy.toml): the clock stands still but for what you do there."""
import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
import pygame

import save
import ui
from market import GOODS, WARES
from port_ui import PortScreen
from sailing import HOURS_PER_DAY, PORT_TIME, game_steps
from tests.test_economy import docked
import fortunes


def town_at(voyage, level):
    """Set the town she lies at to a prosperity level."""
    share = dict(fortunes.LEVELS)[level]
    voyage.prosperity[voyage.docked.name] = round(fortunes.PLACES[voyage.docked.name].sailors * share) + 1
    assert voyage.level(voyage.docked.name) == level


class PortTime(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))

    def setUp(self):
        self.voyage = docked("London")
        self.port = PortScreen(ui.Desk())
        self.port.visit(self.voyage)

    def open(self, tab, section=0):
        self.port.tab = [key for key, _ in self.port.tabs].index(tab)
        if tab in ("inn", "market"):
            self.port.sections[tab] = section

    def test_a_deal_takes_time_and_looking_about_takes_none(self):
        self.open("market")
        self.port.switch_section(1)
        self.port.switch_section(-1)
        self.assertEqual(self.voyage.port_hours, 0)
        self.port.lot = 0
        self.port.act(self.voyage, (), 0, 0)  # buy one bale of the first ware
        one = PORT_TIME["market"] + PORT_TIME["bales"]
        self.assertAlmostEqual(self.voyage.port_hours, one)
        self.voyage.hold.coins = 0
        self.port.act(self.voyage, (), 0, 0)  # nothing bought, no time spent
        self.assertAlmostEqual(self.voyage.port_hours, one)

    def test_a_big_haul_takes_longer_but_not_in_step(self):
        self.open("market")
        self.port.lot = 0
        self.port.act(self.voyage, (), 0, 0)
        one = self.voyage.port_hours
        self.voyage.port_hours = 0.0
        self.port.lot = 2  # ten bales
        self.port.act(self.voyage, (), 0, 0)
        ten = self.voyage.port_hours
        self.assertGreater(ten, one * 2)
        self.assertLess(ten, one * 5)

    def test_the_hours_run_by_a_few_at_a_time(self):
        self.voyage.spend(5.0)
        self.assertEqual(self.voyage.pass_port_time(2.0), 2.0)
        self.assertEqual(self.voyage.pass_port_time(2.0), 2.0)
        self.assertEqual(self.voyage.pass_port_time(2.0), 1.0)
        self.assertEqual(self.voyage.port_hours, 0)
        self.assertAlmostEqual(sum(game_steps(1.0, speed=1.0)), 1.0)

    def test_a_night_at_the_inn_runs_to_morning_and_the_crew_wakes_rested(self):
        voyage = self.voyage
        voyage.crew, voyage.fatigue = 6, 80.0
        town_at(voyage, "steady")
        voyage.hours = 20.0  # eight in the evening of the first day
        coins = voyage.hold.coins
        self.open("inn", 0)
        self.port.act(voyage, (), 1, 0)  # A night's rest
        self.assertEqual(coins - voyage.hold.coins, PORT_TIME["bed"] + 6 * PORT_TIME["hammock"])
        self.assertEqual(voyage.port_hours, HOURS_PER_DAY - 20 + PORT_TIME["dawn"])  # to six the next morning
        while voyage.port_hours:
            for hours in game_steps(voyage.pass_port_time(2.0), speed=1.0):
                voyage.update(hours, 0, False, False)
        self.assertAlmostEqual(voyage.hours % HOURS_PER_DAY, PORT_TIME["dawn"], places=6)
        self.assertEqual(voyage.fatigue, 0)
        self.assertIn("wake rested", voyage.notice)

    def test_no_second_night_is_booked_before_the_first_is_slept(self):
        voyage = self.voyage
        voyage.sleep_at_inn()
        owed, coins = voyage.port_hours, voyage.hold.coins
        voyage.sleep_at_inn()
        self.assertEqual((voyage.port_hours, voyage.hold.coins), (owed, coins))

    def test_the_inn_lists_the_night_s_rest_and_the_officers_after_it(self):
        self.open("inn", 0)
        names = [row.name for row in self.port.rows(self.voyage, ())]
        self.assertEqual(names, ["Sailors", "A night's rest", "Make amends"])  # the round is in the back room
        self.port.draw(pygame.Surface(ui.CANVAS_SIZE), self.voyage, (), (0, 0))

    def test_time_owed_is_saved(self):
        self.voyage.sleep_at_inn()
        restored = save.to_voyage(save.voyage(self.voyage))
        self.assertEqual((restored.port_hours, restored.sleeping), (self.voyage.port_hours, True))


    def test_a_richer_town_keeps_a_dearer_inn_that_rests_and_cheers_more(self):
        voyage, nights = self.voyage, {}
        voyage.crew = 6
        for level in ("ruined", "steady", "rich"):
            town_at(voyage, level)
            voyage.fatigue, voyage.morale, coins = 80.0, 50.0, voyage.hold.coins
            voyage.sleep_at_inn()
            while voyage.port_hours:
                voyage.pass_port_time(2.0)
            nights[level] = (coins - voyage.hold.coins, voyage.fatigue, voyage.morale)
        self.assertLess(nights["ruined"][0], nights["steady"][0])
        self.assertLess(nights["steady"][0], nights["rich"][0])
        self.assertGreater(nights["ruined"][1], 0)  # straw in the loft leaves them half rested
        self.assertEqual(nights["rich"][1], 0)
        self.assertLess(nights["ruined"][2], nights["steady"][2])
        self.assertLess(nights["steady"][2], nights["rich"][2])


if __name__ == "__main__":
    unittest.main()
