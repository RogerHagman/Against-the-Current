"""Officers and the captain: people with nine skills that grow by doing (officers.py). Officers are signed on
at the inns, from those seeking a berth there; whoever aboard knows a skill best does that work."""
import os
import unittest
from unittest import mock

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import pygame
from pygame import Vector2

import officers
import save
import ui
from market import GOODS, SUPPLIES
from officers import EFFECTS, EXPERIENCE, JOBS, LEVELS, RULES, SKILLS, Person, level_for, standard
from sailing import FORESIGHT_HOURS, ORDERS, READ_WATER_FATIGUE, READ_WATER_SECONDS, MAX_HULL
from tests.test_data import docked_at
from tests.test_nations import Quiet
from tests.test_ship_fx import under_way
from vessels import COG, JALBA, MARKAB, NEF, RAFT
from weather import GALE

GALE_SPELL = (Vector2(0, GALE + 0.2), 10.0)  # a gale from the north, for ten hours


def weathering(*jobs):
    """A cog under way, stores full, with officers of these jobs aboard, in weather that changes: her spell
    runs out an hour past the longest foresight."""
    ship = under_way(COG)
    for product in SUPPLIES:
        ship.hold.supplies[product] = ship.hold.supply_limit
    ship.steady = False
    ship.wind_zone = None  # the weather she brings is the weather of the zone she was put in
    ship.wind_time = FORESIGHT_HOURS + 1
    ship.officers = [standard(job) for job in jobs]
    return ship


def on_a(vessel, coins=200000, port="Jeddah"):
    voyage = docked_at(port, coins=coins)
    voyage.buy_vessel(vessel)
    return voyage


class People(unittest.TestCase):
    def test_a_skill_s_level_follows_its_experience(self):
        self.assertEqual(level_for(0), 0)
        self.assertEqual(level_for(LEVELS[1] - 0.1), 0)
        self.assertEqual(level_for(LEVELS[1]), 1)
        self.assertEqual(level_for(LEVELS[-1] * 2), len(LEVELS) - 1)

    def test_a_person_s_level_is_one_more_than_their_skills(self):
        person = Person("Hans Kock", "boatswain")
        self.assertEqual(person.overall, 1)
        person.set_level("seamanship", 3)
        person.set_level("command", 1)
        self.assertEqual(person.overall, 5)
        self.assertEqual(person.strongest(), [("seamanship", 3), ("command", 1)])

    def test_learning_tells_when_a_skill_rises_and_stops_at_the_top(self):
        person = Person("Captain")
        self.assertIsNone(person.learn("trade", LEVELS[1] / 2))
        self.assertEqual(person.learn("trade", LEVELS[1]), 1)
        person.learn("trade", 10 ** 6)
        self.assertEqual(person.level("trade"), len(LEVELS) - 1)
        self.assertEqual(person.progress("trade"), 1.0)

    def test_an_officer_asks_more_as_he_learns(self):
        green, seasoned = standard("carpenter"), standard("carpenter")
        seasoned.set_level("carpentry", 4)
        self.assertGreater(seasoned.fee, green.fee)
        self.assertGreater(seasoned.wage, green.wage)
        cadet = standard("cadet")
        self.assertEqual(cadet.overall, 1)
        self.assertEqual((cadet.fee, cadet.wage), (JOBS["cadet"]["fee"], JOBS["cadet"]["wage"]))

    def test_every_job_is_hired_for_real_skills(self):
        for job, terms in JOBS.items():
            self.assertTrue(set(terms["chief"]) | set(terms["lesser"]) <= set(SKILLS), job)
            self.assertIn(terms["icon"], ui.ICON_ROWS, job)
        for skill in SKILLS:
            self.assertTrue(any(skill in terms["chief"] + terms["lesser"] for terms in JOBS.values()),
                            f"no job brings {skill}")

    def test_the_fighting_skills_are_there_before_the_fights(self):
        for skill in officers.FIGHTING:
            self.assertIn(skill, SKILLS)
            self.assertIn(skill, EXPERIENCE)
        arms = standard("master at arms")
        self.assertGreater(arms.level("arms"), 0)
        self.assertGreater(arms.level("marksmanship"), 0)
        self.assertGreater(arms.level("tactics"), 0)


class AtTheInn(unittest.TestCase):
    def test_an_inn_has_officers_seeking_a_berth_named_in_its_realm_s_tongue(self):
        voyage = on_a(JALBA)
        waiting = voyage.recruits()
        self.assertEqual(len(waiting), RULES["recruits"])
        arabic = officers.PEOPLE["tongues"]["arabic"]
        for _, person in waiting:
            self.assertIn(person.job, JOBS)
            self.assertIn(person.name.split()[0], arabic["given"])
            self.assertIn(" ibn ", person.name)

    def test_the_same_officers_wait_until_the_week_turns(self):
        voyage = on_a(JALBA)
        before = voyage.recruits()
        self.assertEqual(voyage.recruits(), before)
        voyage.day += RULES["recruit_days"]
        self.assertNotEqual(voyage.recruits(), before)

    def test_an_officer_signed_on_leaves_the_inn_and_takes_a_berth(self):
        voyage = on_a(JALBA)
        index, person = voyage.recruits()[0]
        coins = voyage.hold.coins
        voyage.hire_officer(index)
        self.assertEqual(voyage.officers, [person])
        self.assertEqual(coins - voyage.hold.coins, person.fee)
        self.assertNotIn(person, [waiting for _, waiting in voyage.recruits()])
        self.assertIn(person.name, voyage.notice)
        restored = save.to_voyage(save.voyage(voyage))
        self.assertEqual(restored.officers, [person])
        self.assertEqual(restored.recruits(), voyage.recruits())

    def test_berths_and_jobs_limit_who_signs_on(self):
        voyage = docked_at("Jeddah", coins=200000)
        voyage.hire_officer("sailing master")
        self.assertIn("raft has none", voyage.notice)
        voyage.buy_vessel(JALBA)  # two berths
        voyage.hire_officer("sailing master")
        voyage.hire_officer("sailing master")
        self.assertIn("already keep a sailing master", voyage.notice)
        voyage.hire_officer("cadet")
        voyage.hire_officer("bookkeeper")
        self.assertIn("no officer's berth free", voyage.notice)
        self.assertEqual([officer.job for officer in voyage.officers], ["sailing master", "cadet"])
        voyage.dismiss_officer("sailing master")
        self.assertEqual([officer.job for officer in voyage.officers], ["cadet"])

    def test_a_short_purse_signs_on_no_one(self):
        voyage = on_a(JALBA)
        voyage.hold.coins = 5
        voyage.hire_officer("carpenter")
        self.assertEqual(voyage.officers, [])
        self.assertIn("You're short", voyage.notice)

    def test_officers_are_paid_at_dawn_and_lose_heart_unpaid(self):
        voyage = on_a(MARKAB)
        for job in ("first mate", "barber-surgeon"):
            voyage.hire_officer(job)
        voyage.random = Quiet()
        coins = voyage.hold.coins
        voyage.new_day()
        self.assertEqual(coins - voyage.hold.coins, sum(officer.wage for officer in voyage.officers))
        voyage.hold.coins, heart = 0, voyage.morale
        voyage.new_day()
        self.assertEqual(len(voyage.officers), 2)  # they stay aboard, for now
        self.assertLess(voyage.morale, heart)
        self.assertIn("lose heart", voyage.notice)

class LearningByDoing(unittest.TestCase):
    def test_whoever_knows_a_skill_best_does_the_work(self):
        voyage = on_a(JALBA)
        self.assertTrue(voyage.doer("navigation").captain)  # no one knows it: you do it
        voyage.officers = [standard("chief navigator")]
        self.assertEqual(voyage.doer("navigation"), voyage.officers[0])
        voyage.captain.set_level("navigation", 2)
        self.assertTrue(voyage.doer("navigation").captain)  # as good as he is: you keep it

    def test_you_learn_a_share_of_an_officer_s_work_and_a_cadet_learns_from_all_of_it(self):
        voyage = on_a(MARKAB)
        navigator, cadet = standard("chief navigator"), standard("cadet")
        voyage.officers = [navigator, cadet]
        before, watched = navigator.experience["navigation"], voyage.captain.experience["navigation"]
        voyage.practise("navigation", 40)
        self.assertAlmostEqual(navigator.experience["navigation"] - before, 40)
        self.assertAlmostEqual(voyage.captain.experience["navigation"] - watched, 40 * RULES["watching"])
        self.assertAlmostEqual(cadet.experience["navigation"], 40 * RULES["learner"])

    def test_a_skill_reaching_a_new_level_is_told(self):
        voyage = on_a(JALBA)
        voyage.practise("trade", LEVELS[1])
        self.assertEqual(voyage.captain.level("trade"), 1)
        self.assertIn("trade grows", voyage.notice)

    def test_trading_teaches_trade(self):
        voyage = docked_at("Jeddah")
        voyage.trade(GOODS["salt"], True, 5)
        self.assertGreater(voyage.captain.experience.get("trade", 0), 0)

    def test_sailing_with_a_crew_teaches_the_sea_the_crew_and_arms(self):
        ship = under_way(COG)
        ship.crew, ship.anchored, ship.speed = 10, False, 2.0
        ship.drill(1.0)
        for skill in ("seamanship", "navigation", "command", "arms", "marksmanship", "tactics"):
            self.assertGreater(ship.captain.experience.get(skill, 0), 0, skill)
        self.assertEqual(ship.captain.experience.get("trade", 0), 0)

    def test_a_first_landfall_teaches_navigation(self):
        voyage = docked_at("Jeddah")
        self.assertEqual(voyage.captain.experience["navigation"], EXPERIENCE["landfall"])
        voyage.toggle_dock()
        voyage.toggle_dock()  # the same port again teaches nothing more
        self.assertEqual(voyage.captain.experience["navigation"], EXPERIENCE["landfall"])

    def test_mending_the_hull_teaches_carpentry(self):
        ship = under_way(COG)
        ship.hull, ship.lumber = 60, 99
        ship.repair()
        self.assertEqual(ship.hull, 60)  # the work takes time now (Roger)
        ship.mend(ship.mend_left)
        self.assertEqual(ship.hull, MAX_HULL)
        self.assertAlmostEqual(ship.captain.experience["carpentry"], EXPERIENCE["carpentry"] * 40)


class WhatSkillsDo(unittest.TestCase):
    def test_a_navigator_reads_a_gale_hours_before_it_comes(self):
        ship = weathering("chief navigator")
        hours = ship.foresight()
        self.assertEqual(hours, EFFECTS["foresight"] * 2)
        with mock.patch("sailing.new_spell", return_value=GALE_SPELL):
            ship.update_weather(2.0)  # the weather is settled, but not yet in sight
            self.assertIsNotNone(ship.wind_next)
            self.assertIsNone(ship.foreseen())
            ship.update_weather(FORESIGHT_HOURS - 1 - hours + 0.5)
        self.assertIn("reads the sky: a gale will make up from the N", ship.notice)
        self.assertIn(ship.officers[0].name, ship.notice)
        self.assertEqual(ship.foreseen(), GALE_SPELL[0])
        self.assertEqual(ui.helm_note(ship), ("Gale foreseen from the N  ·  Close-reef in good time", ui.CAUTION))

    def test_what_he_reads_is_the_weather_that_comes(self):
        ship = weathering("chief navigator")
        with mock.patch("sailing.new_spell", return_value=GALE_SPELL):
            ship.update_weather(FORESIGHT_HOURS - 1)
        with mock.patch("sailing.new_spell", side_effect=AssertionError("drawn twice")):
            ship.update_weather(FORESIGHT_HOURS)
        self.assertEqual(ship.wind_goal, GALE_SPELL[0])
        self.assertIsNone(ship.wind_next)

    def test_with_no_navigator_the_gale_comes_unheralded(self):
        ship = weathering()
        notice = ship.notice
        with mock.patch("sailing.new_spell", return_value=GALE_SPELL):
            ship.update_weather(FORESIGHT_HOURS)
        self.assertIsNotNone(ship.wind_next)
        self.assertIsNone(ship.foreseen())
        self.assertEqual(ship.notice, notice)

    def test_you_read_the_sky_yourself_once_you_know_it(self):
        ship = weathering()
        ship.captain.set_level("navigation", 1)
        with mock.patch("sailing.new_spell", return_value=GALE_SPELL):
            ship.update_weather(FORESIGHT_HOURS + 1 - EFFECTS["foresight"] + 0.1)
        self.assertIn("You read the sky", ship.notice)

    def test_in_port_a_navigator_counsels_biding_there(self):
        voyage = docked_at("Jeddah", coins=200000)
        voyage.officers = [standard("chief navigator")]
        voyage.wind_next, voyage.wind_time = GALE_SPELL, 1.0
        for product in SUPPLIES:
            voyage.hold.supplies[product] = voyage.hold.supply_limit
        self.assertEqual(ui.helm_note(voyage), ("Gale foreseen from the N  ·  Bide in port", ui.CAUTION))

    def test_the_coming_spell_is_saved(self):
        voyage = docked_at("Jeddah")
        voyage.wind_next = GALE_SPELL
        self.assertEqual(save.to_voyage(save.voyage(voyage)).wind_next, GALE_SPELL)

    def test_a_seaman_reads_the_water_longer_and_with_less_strain(self):
        ship = weathering()
        ship.read_water()
        self.assertEqual(ship.water_read_time, READ_WATER_SECONDS)
        ship.read_water()
        reading = ship.skill_fatigue(ORDERS["read_fatigue"], "seamanship")  # each reading's own small cost
        self.assertAlmostEqual(ship.fatigue, READ_WATER_FATIGUE + 2 * reading)
        master = weathering("sailing master")
        level = master.best("seamanship")
        master.read_water()
        self.assertAlmostEqual(master.water_read_time, READ_WATER_SECONDS + EFFECTS["read_hours"] * level)
        master.read_water()
        reading_well = master.skill_fatigue(ORDERS["read_fatigue"], "seamanship")
        self.assertLess(reading_well, reading)
        self.assertAlmostEqual(master.fatigue, READ_WATER_FATIGUE - EFFECTS["read_strain"] * level + 2 * reading_well)

    def test_a_seaman_and_a_mate_get_more_out_of_the_crew(self):
        ship = under_way(COG)
        ship.crew = COG.crew_min
        plain = ship.handling()
        ship.officers = [standard("boatswain")]
        self.assertGreater(ship.handling(), plain)

    def test_a_surgeon_heals_faster(self):
        plain, tended = docked_at("Jeddah"), docked_at("Jeddah")
        tended.officers = [standard("barber-surgeon")]
        for voyage in (plain, tended):
            voyage.health = 50
            voyage.heal(10)
        self.assertGreater(tended.health, plain.health)
        self.assertGreater(tended.officers[0].experience["medicine"], LEVELS[2])

    def test_a_carpenter_saves_lumber_but_a_repair_takes_at_least_one(self):
        ship = under_way(NEF)
        need = ship.repair_lumber
        ship.officers = [standard("carpenter")]
        self.assertLess(ship.repair_lumber, need)
        raft = under_way(RAFT)
        raft.officers = [standard("carpenter")]
        raft.officers[0].set_level("carpentry", 5)
        self.assertEqual(raft.repair_lumber, 1)

    def test_a_master_at_arms_keeps_discontented_hands_aboard(self):
        plain, kept = on_a(MARKAB), on_a(MARKAB)
        kept.officers = [standard("master at arms")]
        for voyage in (plain, kept):
            voyage.crew = MARKAB.crew_max
            voyage.morale = 30.0  # a 55% chance of desertion; with his arms at 2, 38%
            voyage.random = Quiet(0.45)  # and the fewest go
            voyage.toggle_dock()
            voyage.toggle_dock()  # a landfall
        self.assertEqual(kept.crew, MARKAB.crew_max)
        self.assertEqual(plain.crew, MARKAB.crew_max - 1)


class Saved(unittest.TestCase):
    def test_you_and_your_officers_are_saved(self):
        voyage = on_a(JALBA)
        voyage.hire_officer("first mate")
        voyage.captain.learn("seamanship", 77)
        restored = save.to_voyage(save.voyage(voyage))
        self.assertEqual(restored.captain, voyage.captain)
        self.assertEqual(restored.officers, voyage.officers)
        self.assertEqual(restored.recruit_seed, voyage.recruit_seed)

    def test_an_old_save_s_officers_and_skills_carry_over(self):
        voyage = on_a(JALBA)
        data = save.voyage(voyage)
        del data["captain"]
        data["officers"] = ["bookkeeper", "purser"]  # a job long gone is dropped
        data["skills"] = {"textiles": 2, "foodstuffs": 1}
        restored = save.to_voyage(data)
        self.assertEqual(restored.officers, [standard("bookkeeper")])
        self.assertEqual(restored.captain.level("trade"), 2)


class Screens(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))

    def test_the_inn_lists_your_officers_then_those_waiting_and_signs_them_on(self):
        from port_ui import PortScreen
        voyage = on_a(MARKAB)
        voyage.hire_officer("carpenter")
        port = PortScreen(ui.Desk())
        port.visit(voyage)
        port.tab = [key for key, _ in port.tabs].index("inn")
        people = port.inn_people(voyage)
        self.assertEqual(people[0][:2], ("aboard", voyage.officers[0]))
        self.assertEqual([kind for kind, _, _ in people[1:]], ["waiting"] * RULES["recruits"])
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        for section in range(2):  # Crew, then the back room, where the officers sit at the back table
            port.sections["inn"] = section
            for row in range(len(port.rows(voyage, ()))):
                port.selected[port.view] = row
                port.draw(canvas, voyage, (), (0, 0))
        self.assertEqual(port.section, "back")
        # The first waiting who isn't a carpenter (you keep one of each job; the inn's recruits are random).
        row = next(row for row, (kind, person, _) in enumerate(people) if kind == "waiting" and person.job != "carpenter")
        waiting = people[row][1]
        port.act(voyage, (), row + 1, False)  # after the round
        self.assertIn(waiting, voyage.officers)
        port.act(voyage, (), 1, True)  # pay off the carpenter
        self.assertEqual(voyage.officers, [waiting])

    def test_the_ledger_has_a_crew_page(self):
        from ledger_ui import PAGES, LedgerPanel
        self.assertIn("Crew", PAGES)
        voyage = on_a(MARKAB)
        for job in ("first mate", "cadet"):
            voyage.hire_officer(job)
        voyage.captain.learn("trade", 200)
        book = LedgerPanel(ui.Desk())
        book.page = "Crew"
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        book.draw(canvas, voyage, (0, 0))
        book.draw(canvas, docked_at("Jeddah"), (0, 0))  # a raft, and no officers


if __name__ == "__main__":
    unittest.main()
