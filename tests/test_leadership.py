"""The captain's leadership (sailing.Voyage.leadership, [officers] leadership in data/economy.toml): with
level 5 in one skill and 15 levels in all, every station aboard works 1% better for each of your levels."""
import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

from officers import EFFECTS, standard
from sailing import FORESIGHT_HOURS, LEADERSHIP, ORDERS
from tests.test_morale import crewed


def led(**levels):
    """A crewed ship whose captain has these skill levels, and a chief navigator aboard."""
    voyage = crewed()
    voyage.officers = [standard("chief navigator")]
    voyage.captain.experience.clear()
    for skill, level in levels.items():
        voyage.captain.set_level(skill, level)
    return voyage


LEADER = dict(seamanship=5, trade=4, command=3, medicine=3)  # 15 levels, one at 5


class Earning(unittest.TestCase):
    def test_fifteen_levels_with_one_at_five_make_a_leader(self):
        self.assertAlmostEqual(led(**LEADER).leadership(), LEADERSHIP["per_level"] * 15)

    def test_not_without_a_skill_at_five(self):
        self.assertEqual(led(seamanship=4, trade=4, command=4, medicine=4).leadership(), 0.0)

    def test_not_under_fifteen_levels(self):
        self.assertEqual(led(seamanship=5, trade=4, command=3, medicine=2).leadership(), 0.0)

    def test_every_level_more_adds_to_it(self):
        self.assertAlmostEqual(led(**LEADER, carpentry=2).leadership(), LEADERSHIP["per_level"] * 17)

    def test_the_log_says_when_you_become_a_leader(self):
        voyage = led(seamanship=5, trade=4, command=3, medicine=2)
        voyage.practise("medicine", 160)  # from level 2 to 3
        self.assertIn("You lead by example", voyage.notice)
        self.assertIn("15% better", voyage.notice)


class EveryStation(unittest.TestCase):
    def test_an_officer_works_better_under_a_leader(self):
        plain, leader = led(), led(**LEADER)
        self.assertEqual(plain.best("navigation"), 2)  # the navigator's own level
        self.assertAlmostEqual(leader.best("navigation"), 2 * 1.15)
        self.assertGreater(leader.foresight(), plain.foresight())
        self.assertGreater(leader.bettered("morale", "command"), plain.bettered("morale", "command"))
        self.assertAlmostEqual(leader.bowline_degrees() - plain.bowline_degrees(),
                               EFFECTS["bowline_degrees"] * (5 * 1.15 - plain.best("seamanship")), places=6)

    def test_no_one_who_knows_nothing_is_lifted(self):
        self.assertEqual(led(**LEADER).best("arms"), 0)
        self.assertFalse(led(**LEADER).knows("arms"))

    def test_it_never_carries_a_reading_past_its_limits(self):
        top = led(seamanship=5, navigation=5, trade=5, command=5, medicine=5, carpentry=5)
        top.officers = []
        self.assertLessEqual(top.foresight(), FORESIGHT_HOURS)
        top.beating = True
        self.assertEqual(top.overstand(), 0.0)
        self.assertGreaterEqual(top.lessened("repair_lumber", "carpentry"), 0.0)
        self.assertGreaterEqual(top.skill_fatigue(4.0, "seamanship"), 1.0)

    def test_a_threshold_still_wants_the_level_itself(self):
        voyage = led(seamanship=5, trade=2, command=4, medicine=4)  # trade 2 lifted to 2.3
        self.assertTrue(voyage.leadership())
        self.assertEqual(voyage.known("trade"), 2)


if __name__ == "__main__":
    unittest.main()
