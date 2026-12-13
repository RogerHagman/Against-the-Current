"""Ground contact, obstacle clearance and continuity of the viewer's deck watch."""
import unittest
from itertools import combinations

from pygame import Vector3 as V

from deck_paths import Path
from deck_watch import CALL, MUSTER, REEF_TIME, Sailor, muster_rigs, muster_watch, reef_watch, watch, work_rigs
from viewer_models import FLEET


class DeckPaths(unittest.TestCase):
    def test_support_foot_does_not_slide_between_steps(self):
        path = Path([V(0,0,2), V(2,0,2), V(2,3,2)])
        for reverse in (False, True):
            previous = None
            for i in range(101):
                man = path.walk(Sailor(V(), "stand", "robe", None, 0), i/100, reverse)
                self.assertAlmostEqual(min(p.z for p in man.boots), 2.15)
                if previous:
                    for before, after in zip(previous, man.boots):
                        if before.z == after.z == 2.15:
                            self.assertEqual(before, after)
                previous = man.boots

    def test_cog_routes_around_casks(self):
        m = next(ship for ship in FLEET if ship.key == "cog").build(110)
        deck = m.deck
        path = deck.route(V(4,0,deck.z), V(17,0,deck.z), 25)
        self.assertGreater(path.length, 13)
        for i in range(101):
            p = path.at(path.length*i/100)
            for x in (7,11):
                self.assertTrue(abs(p.x-x*1.19)>1.8*1.19 or abs(p.y)>3)

    def test_watch_and_relief_stay_on_deck_until_the_first_rung(self):
        for ship in FLEET[1:]:
            model = ship.build(110)
            rigs = list(work_rigs(model))
            for order in ("On watch", "All hands", "Read water", "Repair"):
                for step in range(40):
                    for man in watch(model, order, step*.17):
                        if man.pose == "walk":
                            self.assertIsNotNone(man.boots, ship.key)
                            self.assertAlmostEqual(man.foot.z, model.deck.z)
            before = list(muster_watch(model, MUSTER-.001, rigs))[-len(rigs):]
            after = list(muster_watch(model, MUSTER+.001, rigs))[-len(rigs):]
            for i, rig in enumerate(rigs):
                self.assertLess(before[i].foot.distance_to(after[i].foot), .01, ship.key)
                end = .65 + (.48 if rig.side < 0 else 0)
                man = list(reef_watch(model, end-.001, rigs))[i]
                self.assertLess(man.foot.distance_to(rig.base), .01, ship.key)

    def test_all_hands_keep_clear_on_the_way_out_and_back(self):
        for ship in FLEET[1:]:
            model = ship.build(110)
            rigs = muster_rigs(model, list(work_rigs(model)))
            for reef in (False, True):
                with self.subTest(ship=ship.key, reef=reef):
                    times = [CALL+i/30 for i in range(132)]
                    if reef:
                        times.extend(MUSTER+REEF_TIME-i/30 for i in range(60))
                    for time in times:
                        crew = muster_watch(model, time, rigs) if reef else watch(model, "All hands", time)
                        on_deck = [m for m in crew if m.foot.z <= model.deck.z+1]
                        for a,b in combinations(on_deck,2):
                            if "row" in (a.pose,b.pose) and "walk" not in (a.pose,b.pose):
                                continue
                            self.assertGreater(a.foot.distance_to(b.foot), 1.8, (time,a.foot,b.foot))
