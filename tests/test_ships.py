"""Ship classes, sailing by the wind, the shipwright and the crew."""
import unittest
from random import Random

from pygame import Vector2

from market import SALT, WATER
from sailing import MAX_HULL, Voyage, load_chart
from vessels import (BALINGER, CARAVEL, JALBA, MARKAB, RAFT, SAIL_SETTINGS, SAIL_SPREAD, SAILOR_WAGE, SIGNING_DAY, SUNBUQ, crew_factor,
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
    voyage.heading = heading
    voyage.set_wind(wind)
    start = voyage.position.copy()
    for _ in range(int(seconds * 30)):
        voyage.update(1 / 30, 0, False, False)
    return start.distance_to(voyage.position)


class RegionalShips(unittest.TestCase):
    def test_buy_crew_sail_and_resume(self):
        import json
        import save
        from seas import SEAS
        from tests.test_economy import docked as docked_at
        from vessels import VESSELS

        for key, ports in (("junk", {"Aden"}), ("carrack", {"Lisbon", "Seville", "Genoa"}),
                           ("galley", {"Barcelona", "Tunis"})):
            ship = VESSELS[key]
            yards = {port.name for sea in SEAS for port in sea.ports if ship in port.shipwright}
            self.assertEqual(yards, ports)
            for name in sorted(yards):
                with self.subTest(ship=key, port=name):
                    voyage = docked_at(name, coins=50000)
                    voyage.buy_vessel(ship)
                    self.assertIs(voyage.vessel, ship)
                    self.assertEqual(voyage.hold.coins, 50000 - ship.price)
                    voyage.hire(ship.crew_min)
                    self.assertEqual(voyage.crew, ship.crew_min)
                    voyage.toggle_dock()
                    voyage.set_wind(Vector2(1, 0).rotate(voyage.heading))
                    start = voyage.position.copy()
                    for _ in range(30):
                        voyage.update(1 / 30, 0, False, False)
                    self.assertGreater(voyage.position.distance_to(start), 0.1)
                    data = json.loads(json.dumps(save.snapshot(voyage, voyage.sea, {})))
                    resumed = save.restore(data).voyage
                    self.assertIs(resumed.vessel, ship)
                    self.assertEqual(resumed.crew, voyage.crew)
                    self.assertEqual(resumed.hold.cargo_limit, ship.cargo)
                    self.assertEqual(resumed.hold.supply_limit, ship.stores)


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
        # Square rigs beat better than they did, but the lateen still points higher.
        self.assertGreater(sail(sunbuq, 118, Vector2(1.0, 0), 2), sail(jalba, 118, Vector2(1.0, 0), 2) * 1.2)

    def test_up_and_down_reef_and_shake_out(self):
        ship = docked()
        ship.buy_vessel(SUNBUQ)
        ship.crew = SUNBUQ.crew_min  # alone, you couldn't shake a reef out again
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
        self.assertEqual((voyage.hull, voyage.lumber), (50, 0))  # the lumber goes in; the work takes hours
        voyage.mend(voyage.mend_left / 2)
        self.assertTrue(50 < voyage.hull < MAX_HULL)
        voyage.mend(voyage.mend_left)
        self.assertEqual((voyage.hull, voyage.mending), (MAX_HULL, ""))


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
        self.assertEqual(coins - voyage.hold.coins, SUNBUQ.crew_max * (SAILOR_WAGE + 6 * SIGNING_DAY))  # a Monday
        self.assertEqual(voyage.inns["Jeddah"], waiting - SUNBUQ.crew_max)
        voyage.dismiss(3)
        self.assertEqual((voyage.crew, voyage.inns["Jeddah"]), (SUNBUQ.crew_max - 3, waiting - SUNBUQ.crew_max + 3))

    def test_a_crew_eats_and_drinks(self):
        lone, crewed = docked(), docked()
        crewed.buy_vessel(JALBA)
        crewed.crew = 8
        self.assertAlmostEqual(crewed.ration_hours(WATER), lone.ration_hours(WATER) / 3)

    def test_wages_at_dawn_and_heart_lost_when_broke(self):
        voyage = docked(coins=10000)
        voyage.buy_vessel(JALBA)
        voyage.hire(10)
        voyage.hold.coins = 1000
        voyage.update(24 * 5, 0, False, False)  # Monday 06:00 to Saturday 06:00: no pay till Sunday
        self.assertEqual(voyage.hold.coins, 1000)
        voyage.update(24, 0, False, False)  # to Sunday 06:00: payday
        self.assertEqual(voyage.hold.coins, 1000 - 10 * SAILOR_WAGE)
        voyage.hold.coins, heart = 4 * SAILOR_WAGE, voyage.morale
        voyage.hours -= 24  # back a day, to Saturday, so the next dawn is payday again
        voyage.day -= 1
        voyage.update(24, 0, False, False)
        self.assertEqual((voyage.crew, voyage.hold.coins), (10, 0))  # nobody deserts on the spot
        self.assertLess(voyage.morale, heart)
        self.assertIn("lose heart", voyage.notice)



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



class SmallBoats(unittest.TestCase):
    """A færing in the north and a fishing caravel in the south: the step up from the raft, a run or two of trade
    away, before a balinger or a caravel."""

    def test_every_european_yard_builds_a_small_boat_the_raft_can_trade_up_to(self):
        from market import Hold
        from seas import NARROW_SEAS, SEAS
        from vessels import FAERING, PESCAREZA
        boats = {"narrow_seas": FAERING, "baltic": FAERING, "biscay": PESCAREZA, "iberia": PESCAREZA}
        from port_ui import ROWS
        for sea in SEAS:
            for port in sea.ports:
                self.assertLessEqual(len(port.shipwright) + 4, ROWS, port.name)  # with lumber, repair, registry and awning
                if port.shipwright and sea.key in boats:
                    cheapest = min(port.shipwright, key=lambda vessel: vessel.price)
                    self.assertIs(cheapest, boats[sea.key], port.name)
        for boat in (FAERING, PESCAREZA):
            self.assertGreater(boat.price, Hold().coins, boat.name)  # not bought off the beach: trade first
            self.assertEqual(boat.crew_min, 2, boat.name)
            self.assertTrue(all(boat.price * 1.5 < ship.price and boat.cargo < ship.cargo
                                for ship in (SUNBUQ, BALINGER, CARAVEL)), boat.name)

    def test_a_small_boat_sails_nearly_as_well_as_the_ship_she_leads_to(self):
        # The raft keeps up only while someone paddles; under sail the boats come close to the bigger ships
        # they lead to, but they need a reef sooner.
        from tests.test_weather import OPEN_SEA, at_sea
        from vessels import FAERING, PESCAREZA

        def speed(voyage, heading, wind):
            voyage.chart, voyage.heading = OPEN_SEA, heading
            voyage.sea_state = lambda: 1  # a slight sea, which every boat rides easily (seaway.py)
            voyage.velocity.update(0, 0)
            voyage.set_wind(Vector2(wind, 0))
            for _ in range(300):
                voyage.position = Vector2(21, 21)  # held in open water
                voyage.update(1 / 30, 0, False, False)
            return voyage.velocity.length()

        raft = docked()
        raft.docked, raft.anchored = None, False
        drifting = speed(raft, 90, 1.0)
        for boat, bigger in ((FAERING, BALINGER), (PESCAREZA, CARAVEL)):
            for heading in (0, 90):
                small, big = speed(at_sea(boat), heading, 0.9), speed(at_sea(bigger), heading, 0.9)
                self.assertTrue(0.8 * big < small < big, (boat.name, heading))
            self.assertGreater(speed(at_sea(boat), 90, 1.0), drifting * 2, boat.name)
            self.assertLess(boat.carries, bigger.carries, boat.name)

    def test_off_the_raft_into_a_faering_in_london(self):
        from seas import NARROW_SEAS
        from vessels import FAERING
        chart = load_chart(NARROW_SEAS)
        voyage = Voyage(chart, Random(4))
        voyage.position = chart.ports[[port.name for port in chart.ports].index("London")].position
        voyage.toggle_dock()
        voyage.hold.coins = FAERING.price
        voyage.buy_vessel(FAERING)
        self.assertIs(voyage.vessel, FAERING)
        self.assertEqual(voyage.hold.coins, 0)  # the raft fetches nothing in trade
        self.assertEqual(voyage.hold.cargo_limit, FAERING.cargo)
        self.assertIn("hire them at the inn", voyage.notice)


class Seas(unittest.TestCase):
    def test_no_chart_has_a_gap_that_looks_open_but_the_raft_cannot_pass(self):
        # A one-tile gap between islets looks open on the painted chart but is too narrow for the raft:
        # the Baltic once had a ring of them round the water by its launch point.
        import sys
        from pathlib import Path

        from sailing import LAND_TILES
        from seas import NARROW_SEAS, SEAS
        sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))
        from europe import narrows
        for sea in SEAS:
            land = [[tile in LAND_TILES for tile in row] for row in load_chart(sea).rows]
            self.assertEqual(narrows(land), [], sea.name)

    def test_a_gap_whose_two_sides_meet_only_the_long_way_round_is_a_narrow(self):
        # Off Langeland a one-tile gap between an islet and an island stopped the raft, though the water
        # either side joined far off round the island. The islet touches the coast beyond by a corner,
        # so there is no slipping round it either.
        import sys
        from pathlib import Path
        sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))
        from europe import narrows
        chart = ["~~~~~~~~~~~~~~",
                 "~~~~~~~~~~~~~~",
                 "FFFFFF~~~~~~~~",
                 "~~~~~~F~~~~~~~",
                 "~~~~~~~~FFFF~~",
                 "~~~~~~~~FFFF~~",
                 "~~~~~~~~~~~~~~",
                 "~~~~~~~~~~~~~~",
                 "~~~~~~~~~~~~~~"]
        land = [[tile == "F" for tile in row] for row in chart]
        self.assertIn((7, 4), narrows(land))
        land[3][6] = False
        self.assertEqual(narrows(land), [])

    def test_the_raft_passes_the_langeland_gap(self):
        from sailing import chart_for
        from seas import BALTIC
        chart = chart_for(BALTIC)
        self.assertTrue(chart.can_sail_between(Vector2(42.42, 67.4), Vector2(42.0, 66.0)))
        self.assertTrue(chart.can_sail_between(Vector2(42.0, 66.0), Vector2(42.0, 63.0)))

    def test_sailing_off_a_chart_edge_into_the_next_sea(self):
        from sailing import chart_for
        from seas import BALTIC, BISCAY, GULF, IBERIA, IRELAND, NARROW_SEAS, NORTH_SEA, RED_SEA, WESTERN_MED
        from vessels import COG

        def run(sea, lon, lat, heading, seconds=8.0):
            chart = chart_for(sea)
            voyage = Voyage(chart, Random(3))
            voyage.position = sea.tile(lon, lat, chart.size)
            voyage.vessel, voyage.crew, voyage.anchored = COG, 10, False
            voyage.heading = heading
            voyage.set_wind(Vector2(1.3, 0).rotate(heading))
            for _ in range(round(seconds / 0.05)):
                voyage.update(0.05, 0, False, False)
                if voyage.sea is not sea:
                    break
            return voyage

        # South out of the Narrow Seas off Brittany, into Biscay: same longitude, just inside the new chart.
        voyage = run(NARROW_SEAS, -5.5, 47.8, 90)
        self.assertIs(voyage.sea, BISCAY)
        lon, lat = voyage.sea.lonlat(voyage.position, voyage.chart.size)
        self.assertAlmostEqual(lon, -5.5, delta=0.15)
        self.assertGreater(lat, 47.3)
        self.assertIn("Bordeaux", voyage.markets)
        self.assertIn("London", voyage.markets)
        self.assertIn("Bay of Biscay", voyage.notice)
        # North out of the Narrow Seas by Jutland comes out in the Baltic's overlapping corner, and back.
        self.assertIs(run(NARROW_SEAS, 7.6, 55.2, 270).sea, BALTIC)
        self.assertIs(run(BALTIC, 6.8, 54.6, 180).sea, NARROW_SEAS)
        # West out of the Skagerrak into the North Sea; west out of the Narrow Seas into Ireland's chart; east
        # out of the Baltic up the Gulf of Finland; and east out of Iberia into the Western Mediterranean.
        self.assertIs(run(BALTIC, 6.6, 57.0, 180).sea, NORTH_SEA)
        self.assertIs(run(NARROW_SEAS, -6.3, 51.5, 180).sea, IRELAND)
        self.assertIs(run(BALTIC, 24.8, 59.8, 0).sea, GULF)
        self.assertIs(run(IBERIA, 4.2, 38.0, 0).sea, WESTERN_MED)
        # Where no chart lies beyond, the edge holds, as it always has.
        self.assertIs(run(BALTIC, 19.5, 61.4, 270).sea, BALTIC)
        red = run(RED_SEA, 34.5, 27.6, 270)
        self.assertIs(red.sea, RED_SEA)


if __name__ == "__main__":
    unittest.main()


class CastingOff(unittest.TestCase):
    def test_she_casts_off_bow_to_the_sea(self):
        # Turned about alongside the quay: she leaves the way she came in, and if that way leads onto land
        # (she came in at an angle), on the nearest heading with a clear run out of every harbour in the world.
        from seas import NARROW_SEAS, SEAS
        for sea in SEAS:
            chart = load_chart(sea)
            voyage = Voyage(chart)
            for port in chart.ports:
                with self.subTest(port=port.name):
                    voyage.position = Vector2(port.position)
                    voyage.docked = port
                    voyage.heading = 0.0
                    voyage.toggle_dock()
                    self.assertIsNone(voyage.docked)
                    self.assertFalse(voyage.coast_ahead(3.0), voyage.heading)
        chart = load_chart(NARROW_SEAS)
        voyage = Voyage(chart)
        voyage.position, voyage.docked = Vector2(chart.ports[0].position), chart.ports[0]  # London, in from the east
        voyage.heading = 190.0
        voyage.toggle_dock()
        self.assertEqual(voyage.heading, 10.0)  # simply turned about, back down the Thames


class Inlets(unittest.TestCase):
    """Firths, fjords and sounds that open on the sea can be sailed into, not only looked at."""

    INLETS = {
        "baltic": [("Oslofjord", 10.72, 59.85), ("Moonsund", 22.7, 58.72), ("Smålandsfarvandet", 11.7, 55.04),
                   ("Strelasund", 13.1, 54.4), ("Little Belt", 9.78, 55.54)],
        "north_sea": [("Moray Firth", -4.05, 57.62), ("Firth of Tay", -3.0, 56.45), ("upper Forth", -3.8, 56.16)],
        "narrow_seas": [("Humber", -0.2, 53.68), ("Dollart", 7.05, 53.55), ("Elbe", 9.0, 53.85)],
    }

    def test_inlets_join_the_open_sea(self):
        from collections import deque
        from sailing import WATER_TILES, chart_for
        from seas import SEAS
        for sea in SEAS:
            if sea.key not in self.INLETS:
                continue
            chart = chart_for(sea)
            width, height = chart.size

            def centre(tile):
                return Vector2(tile[0] + 0.5, tile[1] + 0.5)

            start = (int(chart.ports[0].position.x), int(chart.ports[0].position.y))
            start = min(((x, y) for y in range(height) for x in range(width)
                         if chart.is_navigable(centre((x, y)), edge=False)),
                        key=lambda t: (Vector2(t) - Vector2(start)).length_squared())
            seen, queue = {start}, deque([start])
            while queue:
                x, y = queue.popleft()
                for dx in (-1, 0, 1):
                    for dy in (-1, 0, 1):
                        step = (x + dx, y + dy)
                        if (step not in seen and 0 <= step[0] < width and 0 <= step[1] < height
                                and chart.rows[step[1]][step[0]] in WATER_TILES
                                and chart.is_navigable(centre(step), edge=False)
                                and chart.can_sail_between(centre((x, y)), centre(step))):
                            seen.add(step)
                            queue.append(step)
            for name, lon, lat in self.INLETS[sea.key]:
                spot = sea.tile(lon, lat, chart.size)
                near = any(abs(x + 0.5 - spot.x) <= 1.5 and abs(y + 0.5 - spot.y) <= 1.5 for x, y in seen)
                self.assertTrue(near, f"{name} ({sea.name}) cannot be reached from the open sea")
