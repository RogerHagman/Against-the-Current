"""Ship classes, sailing by the wind, the shipwright and the crew."""
import unittest
from random import Random

from pygame import Vector2

from market import SALT, WATER
from sailing import MAX_HULL, Voyage, load_chart
from vessels import (JALBA, MARKAB, RAFT, SAIL_SETTINGS, SAIL_SPREAD, SAILOR_WAGE, SIGNING_FEE, SUNBUQ, crew_factor,
                     polar, trade_in)

CHART = load_chart()


def docked(port=0, coins=50000):
    voyage = Voyage(CHART, Random(5))
    voyage.hold.coins = coins
    voyage.position = CHART.ports[port].position
    voyage.toggle_dock()
    return voyage


def sail(voyage, heading, wind, seconds=6.0):
    """Sail on a fixed heading in a steady wind from open water; returns the distance made good."""
    voyage.docked = None
    voyage.anchored = False
    voyage.position = Vector2(60, 50)  # mid-sea between Jeddah and Suakin
    voyage.velocity.update(0, 0)
    voyage.heading, voyage.wind, voyage.wind_time = heading, Vector2(wind), 999
    start = voyage.position.copy()
    for _ in range(int(seconds * 30)):
        voyage.update(1 / 30, 0, False, False)
    return start.distance_to(voyage.position)


class Rigs(unittest.TestCase):
    def test_square_sails_run_and_lateens_point(self):
        self.assertEqual(polar("square", 0), 1.0)
        self.assertEqual(polar("square", 150), 0.0)
        self.assertGreater(polar("lateen", 115), polar("lug", 115))
        self.assertGreater(polar("lug", 115), polar("square", 115))
        self.assertGreater(polar("square", 10), polar("lateen", 10))

    def test_crews(self):
        self.assertEqual(crew_factor(RAFT, 0), 1.0)
        self.assertLess(crew_factor(JALBA, 2), crew_factor(JALBA, 8))
        self.assertLess(crew_factor(JALBA, 8), crew_factor(JALBA, 20))

    def test_a_jalba_runs_fast_and_cannot_beat_to_windward(self):
        ship = docked()
        ship.buy_vessel(JALBA)
        ship.crew = JALBA.crew_min
        east = Vector2(1.2, 0)
        running = sail(ship, 0, east)
        reaching = sail(ship, 90, east)
        beating = sail(ship, 150, east)
        self.assertGreater(running, reaching)
        self.assertGreater(reaching, beating * 3)
        # Close-reefed she goes slowly, but no sail setting stops her: only the anchor does.
        ship.sail, ship.spread = len(SAIL_SETTINGS) - 1, 1.0
        full = sail(ship, 0, east, seconds=2)
        ship.sail, ship.spread = 0, SAIL_SPREAD[0]
        reefed = sail(ship, 0, east, seconds=2)
        self.assertLess(reefed, full / 2)
        self.assertGreater(reefed, full / 8)
        ship.anchored = True
        start = ship.position.copy()
        for _ in range(60):
            ship.update(1 / 30, 0, False, False)
        self.assertLess(start.distance_to(ship.position), 0.05)

    def test_a_sunbuq_points_higher_than_a_jalba(self):
        sunbuq, jalba = docked(), docked()
        sunbuq.buy_vessel(SUNBUQ)
        jalba.buy_vessel(JALBA)
        sunbuq.crew, jalba.crew = SUNBUQ.crew_min, JALBA.crew_min
        self.assertGreater(sail(sunbuq, 118, Vector2(1.2, 0)), sail(jalba, 118, Vector2(1.2, 0)) * 1.5)

    def test_up_and_down_reef_and_shake_out(self):
        ship = docked()
        ship.buy_vessel(SUNBUQ)
        self.assertEqual(SAIL_SETTINGS[ship.sail], "Full sail")
        for _ in range(4):
            ship.trim(-1)
        self.assertEqual(SAIL_SETTINGS[ship.sail], "Close-reefed")
        self.assertIn("anchor", ship.notice)  # there is no setting below close-reefed
        ship.trim(1)
        self.assertEqual(SAIL_SETTINGS[ship.sail], "Two reefs")
        raft = docked()
        raft.trim(-1)
        self.assertEqual(raft.sail, len(SAIL_SETTINGS) - 1)  # the raft paddles; it has nothing to reef

    def test_the_crew_takes_time_to_reef(self):
        ship = docked()
        ship.buy_vessel(SUNBUQ)
        ship.trim(-1)
        ship.trim(-1)
        ship.handle_sail(0.2)
        self.assertGreater(ship.spread, SAIL_SPREAD[ship.sail])  # still taking the reefs in
        short = docked()
        short.buy_vessel(SUNBUQ)
        short.crew = SUNBUQ.crew_min
        ship.crew = 0
        for voyage in (ship, short):
            voyage.spread, voyage.sail = 1.0, 0
            voyage.handle_sail(0.5)
        self.assertLess(short.spread, ship.spread)  # a full crew reefs faster

    def test_a_ship_needs_way_on_to_steer(self):
        ship = docked()
        ship.buy_vessel(SUNBUQ)
        ship.speed = 0
        still = ship.steerage()
        ship.speed = SUNBUQ.full_way
        self.assertLess(still, 0.5)
        self.assertEqual(ship.steerage(), 1.0)
        raft = docked()
        raft.speed = 0
        self.assertEqual(raft.steerage(), 1.0)  # the paddle turns her on the spot


class Shipwright(unittest.TestCase):
    def test_buying_a_ship_trades_in_the_old_one(self):
        voyage = docked(coins=20000)
        voyage.buy_vessel(SUNBUQ)
        self.assertIs(voyage.vessel, SUNBUQ)
        self.assertEqual(voyage.hold.coins, 20000 - SUNBUQ.price)
        self.assertEqual((voyage.hold.cargo_limit, voyage.hold.supply_limit), (SUNBUQ.cargo, SUNBUQ.stores))
        voyage.hull = 50
        before = voyage.hold.coins
        voyage.buy_vessel(JALBA)
        self.assertEqual(before - voyage.hold.coins, JALBA.price - trade_in(SUNBUQ, 50))
        self.assertEqual(voyage.hull, MAX_HULL)

    def test_cargo_must_fit_and_yards_build_their_own_types(self):
        voyage = docked(coins=40000)
        voyage.buy_vessel(MARKAB)
        voyage.hold.wares[SALT] = 50
        voyage.buy_vessel(SUNBUQ)
        self.assertIs(voyage.vessel, MARKAB)
        self.assertIn("won't fit", voyage.notice)
        suakin = docked(port=1)
        suakin.buy_vessel(MARKAB)
        self.assertIs(suakin.vessel, RAFT)
        self.assertIn("No one in Suakin", suakin.notice)

    def test_lumber_and_yard_repairs(self):
        voyage = docked(coins=1000)
        voyage.buy_lumber(3)
        self.assertEqual((voyage.lumber, voyage.hold.coins), (5, 910))
        voyage.hull = 60
        cost = voyage.yard_repair_cost()
        voyage.yard_repair()
        self.assertEqual((voyage.hull, voyage.hold.coins), (MAX_HULL, 910 - cost))

    def test_bigger_ships_need_more_lumber_at_sea(self):
        voyage = docked()
        voyage.buy_vessel(MARKAB)
        voyage.hull = 50
        voyage.repair()
        self.assertEqual((voyage.hull, voyage.lumber), (50, 2))
        voyage.lumber = 3
        voyage.repair()
        self.assertEqual((voyage.hull, voyage.lumber), (MAX_HULL, 0))


class Crew(unittest.TestCase):
    def test_hiring_needs_room_sailors_and_coin(self):
        raft = docked()
        raft.hire(3)
        self.assertEqual(raft.crew, 0)
        voyage = docked(coins=10000)
        voyage.buy_vessel(SUNBUQ)
        coins = voyage.hold.coins
        waiting = voyage.inns["Jeddah"]
        voyage.hire(None)
        self.assertEqual(voyage.crew, SUNBUQ.crew_max)
        self.assertEqual(coins - voyage.hold.coins, SUNBUQ.crew_max * SIGNING_FEE)
        self.assertEqual(voyage.inns["Jeddah"], waiting - SUNBUQ.crew_max)
        voyage.dismiss(3)
        self.assertEqual((voyage.crew, voyage.inns["Jeddah"]), (SUNBUQ.crew_max - 3, waiting - SUNBUQ.crew_max + 3))

    def test_a_crew_eats_and_drinks(self):
        lone, crewed = docked(), docked()
        crewed.buy_vessel(JALBA)
        crewed.crew = 8
        self.assertAlmostEqual(crewed.ration_hours(WATER), lone.ration_hours(WATER) / 3)

    def test_wages_at_dawn_and_desertion_when_broke(self):
        voyage = docked(coins=10000)
        voyage.buy_vessel(JALBA)
        voyage.hire(10)
        voyage.hold.coins = 1000
        voyage.update(24, 0, False, False)  # 06:00 to 06:00 the next day
        self.assertEqual(voyage.hold.coins, 1000 - 10 * SAILOR_WAGE)
        voyage.hold.coins = 4 * SAILOR_WAGE
        voyage.update(24, 0, False, False)
        self.assertEqual((voyage.crew, voyage.hold.coins), (4, 0))
        self.assertIn("deserted", voyage.notice)



class Amenities(unittest.TestCase):
    def test_a_port_only_offers_what_it_has(self):
        from seas import NARROW_SEAS
        from vessels import COG
        chart = load_chart(NARROW_SEAS)
        names = [port.name for port in chart.ports]
        voyage = Voyage(chart, Random(2))
        voyage.hold.coins = 50000
        voyage.position = chart.ports[names.index("Calais")].position
        voyage.toggle_dock()
        voyage.buy_vessel(COG)
        self.assertIs(voyage.vessel, RAFT)
        self.assertIn("no shipyard", voyage.notice)
        voyage.toggle_dock()
        voyage.position = chart.ports[names.index("Bristol")].position
        voyage.toggle_dock()
        voyage.deposit(100)
        self.assertIn("no counting house", voyage.notice)
        voyage.buy_vessel(COG)
        self.assertIs(voyage.vessel, COG)


if __name__ == "__main__":
    unittest.main()
