"""The crew's morale (sailing.Voyage.morale, [morale] in data/economy.toml): unpaid wages and long short rations
wear it down; pay, food, drink and shore leave bring it back. At half or below, hands may desert at a
landfall; at a quarter or below they rob you as they go; at nothing they mutiny and leave you the raft."""
import os
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")

import ledger
import save
from market import GOODS, SUPPLIES, WARES
from officers import standard
from sailing import MORALE, SAILOR_WAGE, STORES
from tests.test_data import docked_at
from tests.test_nations import Quiet
from sailing import HOURS_PER_DAY
from vessels import MARKAB, PAYDAY, RAFT

FOOD, WATER = SUPPLIES


def crewed(vessel=MARKAB, coins=200000):
    """A ship docked at Jeddah with a full crew, well stocked."""
    voyage = docked_at("Jeddah", coins=coins)
    voyage.buy_vessel(vessel)
    voyage.crew = vessel.crew_max
    for product in SUPPLIES:
        voyage.hold.supplies[product] = voyage.hold.supply_limit
    voyage.said.clear()
    voyage.day, voyage.hours = PAYDAY, PAYDAY * HOURS_PER_DAY + 6  # payday's dawn: new_day pays the sailors' week
    return voyage


def at_sea(voyage):
    voyage.toggle_dock()
    voyage.begun = True
    return voyage


def landfall(voyage):
    """Cast off and put straight back in."""
    if voyage.docked:
        voyage.toggle_dock()
    voyage.toggle_dock()


class Wages(unittest.TestCase):
    def test_a_new_crew_starts_content(self):
        self.assertEqual(crewed().morale, MORALE["start"])

    def test_unpaid_wages_cost_heart_by_the_share_unpaid(self):
        voyage = crewed()
        voyage.hold.coins = voyage.wages // 2
        voyage.new_day()
        self.assertEqual(voyage.crew, MARKAB.crew_max)  # nobody walks off at dawn
        self.assertAlmostEqual(voyage.morale, MORALE["start"] - MORALE["unpaid"] * 0.5, delta=1.0)
        self.assertIn("lose heart", voyage.notice)

    def test_a_good_commander_slows_the_loss(self):
        plain, led = crewed(), crewed()
        led.officers = [standard("first mate")]
        for voyage in (plain, led):
            voyage.hold.coins = 0
            voyage.new_day()
        self.assertGreater(led.morale, plain.morale)

    def test_full_pay_and_full_rations_bring_heart_back(self):
        voyage = crewed()
        voyage.morale = 40.0
        voyage.new_day()
        self.assertEqual(voyage.morale, 40.0 + MORALE["content"])

    def test_new_hands_sign_on_content_and_mix_in(self):
        voyage = crewed()
        voyage.crew = MARKAB.crew_max // 2
        voyage.morale = 20.0
        voyage.inns["Jeddah"] = MARKAB.crew_max
        voyage.hire(MARKAB.crew_max // 2)
        self.assertAlmostEqual(voyage.morale, (20.0 + MORALE["start"]) / 2, delta=1.0)


class Rations(unittest.TestCase):
    def test_short_rations_are_borne_a_while_then_wear_heart_down(self):
        voyage = at_sea(crewed())
        voyage.rations["food"] = 0.5
        voyage.mood(MORALE["short_grace"] - 1)
        self.assertEqual(voyage.morale, MORALE["start"])
        voyage.mood(5)
        self.assertAlmostEqual(voyage.morale, MORALE["start"] - 4 * MORALE["short"], places=3)

    def test_running_out_is_twice_as_bad_as_half_rations(self):
        half, out = at_sea(crewed()), at_sea(crewed())
        half.rations["water"] = 0.5
        out.hold.supplies[WATER] = 0
        for voyage in (half, out):
            voyage.short_hours = MORALE["short_grace"]
            voyage.mood(5)
        self.assertAlmostEqual(MORALE["start"] - out.morale, 2 * (MORALE["start"] - half.morale), places=3)

    def test_a_full_meal_ends_the_stretch(self):
        voyage = at_sea(crewed())
        voyage.short_hours = 100
        voyage.mood(1)
        self.assertEqual(voyage.short_hours, 0)

    def test_generous_rations_lift_heart(self):
        voyage = at_sea(crewed())
        voyage.morale = 40.0
        voyage.rations.update(food=1.5, water=1.5)
        voyage.mood(10)
        self.assertAlmostEqual(voyage.morale, 40.0 + MORALE["generous"] * 10, places=3)

    def test_a_day_gone_short_brings_no_heart_back_at_dawn(self):
        voyage = at_sea(crewed())
        voyage.morale = 40.0
        voyage.rations["food"] = 0.8
        voyage.mood(1)
        voyage.new_day()
        self.assertEqual(voyage.morale, 40.0)


    def test_sailors_are_paid_only_on_sunday(self):
        voyage = crewed()
        voyage.day, voyage.hours = 2, 2 * HOURS_PER_DAY + 6  # a Wednesday
        coins = voyage.hold.coins
        voyage.new_day()
        self.assertEqual(voyage.hold.coins, coins)
        voyage.day, voyage.hours = PAYDAY, PAYDAY * HOURS_PER_DAY + 6
        voyage.new_day()
        self.assertEqual(voyage.hold.coins, coins - voyage.wages)

    def test_signing_on_costs_a_week_and_five_a_day_till_payday(self):
        voyage = crewed()
        fees = []
        for day in range(7):
            voyage.hours = day * HOURS_PER_DAY + 12
            fees.append(voyage.signing_fee)
        self.assertEqual(fees, [65, 60, 55, 50, 45, 40, 70])

    def test_a_short_payday_keeps_heart_from_returning_till_amends_are_made(self):
        voyage = crewed()
        voyage.hold.coins = 0
        voyage.new_day()
        low = voyage.morale
        voyage.hold.coins = 10**6
        voyage.day, voyage.hours = 0, 6.0  # Monday: nothing due, but the week is owed
        voyage.new_day()
        self.assertLessEqual(voyage.morale, low + 1e-9)
        voyage.day, voyage.hours = PAYDAY, PAYDAY * HOURS_PER_DAY + 6
        voyage.new_day()  # this week paid in full, but last week's still owed
        self.assertLessEqual(voyage.morale, low + 1e-9)

    def test_making_amends_pays_what_is_owed_with_interest_and_lifts_the_freeze(self):
        voyage = crewed()
        voyage.hold.coins = 0
        voyage.new_day()
        self.assertEqual(voyage.owed, voyage.wages)
        voyage.hold.coins = coins = 10**6
        voyage.make_amends()
        self.assertEqual(coins - voyage.hold.coins, round(voyage.wages * (1 + MORALE["amends_interest"])))
        self.assertEqual(voyage.owed, 0)
        low = voyage.morale  # the freeze lifted, but no heart yet
        voyage.day, voyage.hours = 0, 6.0  # a Monday: nothing due, and nothing owed now
        voyage.new_day()
        self.assertGreater(voyage.morale, low)

    def test_generous_amends_win_heart_back_at_once(self):
        plain, generous = crewed(), crewed()
        for voyage in (plain, generous):
            voyage.hold.coins = 0
            voyage.new_day()
            voyage.hold.coins = 10**6
        before = plain.morale
        plain.make_amends()
        generous.make_amends(generous=True)
        self.assertEqual(plain.morale, before)
        self.assertEqual(generous.morale, before + MORALE["amends"])
        self.assertEqual(10**6 - generous.hold.coins, round(generous.wages * (1 + MORALE["amends_generous"])))

class Drink(unittest.TestCase):
    def test_a_tot_at_dawn_cheers_the_crew(self):
        voyage = crewed()
        voyage.morale = 40.0
        voyage.stores["ale"] = 5
        for _ in range(10):
            voyage.new_day()
        self.assertGreater(voyage.morale, 40.0 + 10 * MORALE["content"])
        self.assertLess(voyage.stores["ale"], 5)

    def test_the_best_drink_aboard_is_poured(self):
        voyage = crewed()
        voyage.stores.update(ale=5, aqua_vitae=5)
        voyage.morale = 40.0
        voyage.tot()
        self.assertEqual(voyage.morale, 40.0 + STORES["aqua_vitae"]["cheer"])

    def test_no_tot_when_its_ration_is_stopped(self):
        voyage = crewed()
        voyage.stores["ale"] = 5
        voyage.rations["ale"] = 0.0
        voyage.morale = 40.0
        voyage.tot()
        self.assertEqual(voyage.morale, 40.0)


class ShoreLeave(unittest.TestCase):
    def test_heart_returns_in_port(self):
        voyage = crewed()
        voyage.morale = 30.0
        voyage.update(4, 0, False, False)
        self.assertAlmostEqual(voyage.morale, 30.0 + 4 * MORALE["shore"], places=3)


class Desertion(unittest.TestCase):
    def test_a_content_crew_stays(self):
        voyage = crewed()
        voyage.morale = MORALE["desert"] + 1
        voyage.random = Quiet(0.0)  # every chance comes up
        landfall(voyage)
        self.assertEqual(voyage.crew, MARKAB.crew_max)

    def test_at_half_or_below_some_may_desert_at_a_landfall(self):
        voyage = crewed()
        voyage.morale = 40.0
        voyage.random = Quiet(0.0, best=True)
        coins, inn = voyage.hold.coins, voyage.inns["Jeddah"]
        landfall(voyage)
        gone = MARKAB.crew_max - voyage.crew
        self.assertGreaterEqual(gone, 1)
        self.assertEqual(voyage.inns["Jeddah"], inn + gone)  # they're at the inn, looking for a better ship
        self.assertEqual(voyage.hold.coins, coins)  # and took nothing
        self.assertIn("deserted", voyage.notice)

    def test_the_chance_may_not_come_up(self):
        voyage = crewed()
        voyage.morale = 49.0
        voyage.random = Quiet(0.9)
        landfall(voyage)
        self.assertEqual(voyage.crew, MARKAB.crew_max)

    def test_at_a_quarter_or_below_they_take_cargo_and_coins(self):
        voyage = crewed()
        spices = GOODS["spices"]
        voyage.hold.wares[spices], voyage.hold.paid[spices] = 10, 100.0
        voyage.morale = 20.0
        voyage.random = Quiet(0.0)  # one deserter
        voyage.random.choices = lambda population, weights: [population[weights.index(max(weights))]]
        coins = voyage.hold.coins
        landfall(voyage)
        self.assertEqual(voyage.crew, MARKAB.crew_max - 1)
        self.assertEqual(voyage.hold.wares[spices], 10 - MORALE["steal_bales"])
        self.assertAlmostEqual(voyage.hold.paid[spices], 10.0 * (10 - MORALE["steal_bales"]))
        self.assertEqual(coins - voyage.hold.coins, MORALE["steal_coins"])
        self.assertIn("taking", voyage.notice)
        self.assertEqual(ledger.shown(voyage)[-1]["title"], "Deserters robbed you")


    def test_the_ill_paid_always_rob_you_and_the_well_paid_never(self):
        for pay, morale, robbed in ((2, 40.0, True), (3, 40.0, True), (5, 40.0, False), (5, 20.0, True),
                                    (7, 20.0, False), (8, 20.0, False)):
            voyage = crewed()
            voyage.pay, voyage.morale = pay, morale
            voyage.random = Quiet(0.0)
            coins = voyage.hold.coins
            landfall(voyage)
            self.assertLess(voyage.crew, MARKAB.crew_max, pay)
            self.assertEqual(voyage.hold.coins < coins, robbed, pay)


class Pay(unittest.TestCase):
    def test_pay_is_set_a_coin_at_a_time_between_two_and_eight(self):
        voyage = crewed()
        for _ in range(10):
            voyage.set_pay(1)
        self.assertEqual(voyage.pay, 8)
        for _ in range(10):
            voyage.set_pay(-1)
        self.assertEqual(voyage.pay, 2)
        self.assertEqual(voyage.wages, voyage.crew * 14)

    def test_payday_pays_the_week_at_the_pay_set(self):
        voyage = crewed()
        voyage.pay, coins = 8, voyage.hold.coins
        voyage.new_day()
        self.assertEqual(coins - voyage.hold.coins, voyage.crew * 56)

    def test_the_well_paid_lose_heart_slower_while_paid(self):
        hearts = {}
        for pay in (2, 5, 8):
            voyage = crewed()
            voyage.pay = pay
            voyage.dishearten(10)
            hearts[pay] = voyage.morale
        self.assertLess(hearts[2], hearts[5])
        self.assertLess(hearts[5], hearts[8])
        owed = crewed()
        owed.pay, owed.owed = 8, 100
        owed.dishearten(10)
        self.assertEqual(owed.morale, hearts[5])  # owed their wages, good pay is no comfort

    def test_the_well_paid_are_more_loyal(self):
        stayed = {}
        for pay in (2, 8):
            voyage = crewed()
            voyage.pay, voyage.morale = pay, 40.0
            voyage.random = Quiet(0.5)
            landfall(voyage)
            stayed[pay] = voyage.crew == MARKAB.crew_max
        self.assertEqual(stayed, {2: False, 8: True})

class Mutiny(unittest.TestCase):
    def test_at_nothing_the_crew_takes_the_ship_and_leaves_you_the_raft(self):
        voyage = at_sea(crewed())
        voyage.officers = [standard("first mate")]
        voyage.hold.wares[GOODS["spices"]] = 10
        voyage.stores["ale"] = 4
        coins = voyage.hold.coins
        voyage.morale = 1.0
        voyage.dishearten(5)
        self.assertIs(voyage.vessel, RAFT)
        self.assertEqual((voyage.crew, voyage.officers, voyage.hold.cargo, voyage.stores), (0, [], 0, {}))
        self.assertEqual(voyage.hold.coins, coins)  # your purse stays with you
        self.assertEqual(voyage.hold.supplies[FOOD], 5)  # a few days' food and water
        self.assertEqual(voyage.hold.cargo_limit, RAFT.cargo)
        self.assertIn("Mutiny", voyage.notice)
        self.assertEqual(ledger.shown(voyage)[-1]["title"], "Lost the markab to mutiny")

    def test_unpaid_too_long_the_crew_mutinies_in_port(self):
        voyage = crewed()
        voyage.hold.coins = 0
        days = 0
        while voyage.vessel is not RAFT and days < 20:
            voyage.new_day()
            days += 1
        self.assertIs(voyage.vessel, RAFT)
        self.assertEqual(days, 3)  # a full crew unpaid three dawns running
        self.assertIn("quay at Jeddah", voyage.notice)

    def test_the_log_warns_as_heart_falls(self):
        voyage = crewed()
        voyage.morale = 52.0
        voyage.dishearten(4)
        self.assertIn("grumbles", voyage.notice)
        voyage.morale = 27.0
        voyage.dishearten(4)
        self.assertIn("help themselves", voyage.notice)


class ThePlate(unittest.TestCase):
    def test_the_plate_warns_as_heart_falls(self):
        import ui
        voyage = crewed()
        for morale, words in ((60, ""), (45, "Crew discontent  ·  Pay and feed them well"),
                              (20, "Crew sullen  ·  Deserters will rob you"), (8, "Mutiny brewing  ·  Pay them, feed them")):
            voyage.morale = morale
            self.assertEqual(ui.trouble_note(voyage) or ui.caution_note(voyage), words)


class Saved(unittest.TestCase):
    def test_morale_is_saved(self):
        voyage = crewed()
        voyage.morale, voyage.short_hours, voyage.short_day = 33.5, 12.0, True
        voyage.tots["ale"] = 0.4
        restored = save.to_voyage(save.voyage(voyage))
        self.assertEqual((restored.morale, restored.short_hours, restored.short_day, restored.tots),
                         (33.5, 12.0, True, {"ale": 0.4}))


if __name__ == "__main__":
    unittest.main()
