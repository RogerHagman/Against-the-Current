"""The desk: its title bar, the plate under the compass that says how she sails or what's wrong, and a layout
that keeps the chart between the title bar and the footer."""
import dataclasses
import unittest
import unittest.mock
from types import SimpleNamespace

import pygame
from pygame import Vector2

import ui
from market import SUPPLIES
from sailing import LEAK_HULL
from tests.test_ship_detail import in_london
from tests.test_ship_fx import under_way
from vessels import BALINGER, COG, RAFT, SAIL_SPREAD
from weather import GALE, STORM


def sailing(vessel=COG, **kwargs):
    """A ship under way with her stores full, so only what a test sets weighs on the plate."""
    ship = under_way(vessel, **kwargs)
    for product in SUPPLIES:
        ship.hold.supplies[product] = ship.hold.supply_limit
    return ship


class HelmNote(unittest.TestCase):
    def test_sailing_well_names_her_point_of_sail_and_canvas(self):
        words, trouble = ui.helm_note(sailing(COG))  # the wind on her beam
        self.assertEqual(trouble, ui.FINE)
        self.assertIn("Beam reach", words)
        self.assertIn("Full sail", words)

    def test_head_to_wind_she_luffs_and_is_told_to_bear_away(self):
        ship = sailing(COG, heading=270)  # straight into the wind
        self.assertEqual(ui.helm_note(ship), ("Luffing  ·  Bear away", ui.TROUBLE))

    def test_a_straining_rig_calls_for_a_reef(self):
        ship = sailing(COG)
        ship.strain = 40
        self.assertEqual(ui.helm_note(ship), ("Straining  ·  Take in a reef (Down)", ui.TROUBLE))

    def test_a_leak_says_whether_there_is_lumber_to_mend_it(self):
        ship = sailing(COG)
        ship.hull = LEAK_HULL - 5
        ship.lumber = COG.repair_lumber
        self.assertEqual(ui.helm_note(ship), ("Leaking  ·  Repair her (R)", ui.TROUBLE))
        ship.lumber = 0
        self.assertEqual(ui.helm_note(ship), ("Leaking  ·  Make port for lumber", ui.TROUBLE))

    def test_empty_stores_send_her_to_port_or_to_the_market(self):
        ship = sailing(COG)
        food = SUPPLIES[0]
        ship.hold.supplies[food] = 0
        words, trouble = ui.helm_note(ship)
        self.assertEqual(trouble, ui.TROUBLE)
        self.assertEqual(words, f"No {food.name.lower()} aboard  ·  Make port")
        london = in_london()
        london.hold.supplies[food] = 0
        self.assertEqual(ui.helm_note(london)[0], f"No {food.name.lower()} aboard  ·  Buy at the market (T)")

    def test_a_gale_making_up_calls_for_a_close_reef_until_she_has_one(self):
        ship = sailing(COG)  # a fresh wind from the north, on her beam
        ship.wind_goal = Vector2(0, GALE + 0.2)  # the log has just named a gale
        self.assertEqual(ui.helm_note(ship), ("Gale making up from the N  ·  Close-reef (Down) or anchor (Space)", ui.TROUBLE))
        ship.set_wind(Vector2(0, GALE + 0.2))  # and now it blows
        self.assertEqual(ui.helm_note(ship)[0], "Gale from the N  ·  Close-reef (Down) or anchor (Space)")
        ship.sail = 0
        self.assertNotIn("Gale", ui.helm_note(ship)[0])  # close-reefed, she is ready for it
        ship.sail = 3
        ship.anchored = True
        self.assertEqual(ui.helm_note(ship), ("At anchor  ·  Space weighs it", ui.FINE))

    def test_the_plate_and_the_wind_words_name_the_same_wind(self):
        ship = sailing(COG)
        ship.set_wind(Vector2(0, 1.8))  # a strong breeze, steady
        ship.wind = Vector2(0, GALE + 0.1)  # gusting past a gale's strength for a moment
        self.assertNotIn("Gale", ui.helm_note(ship)[0])  # a gust is no gale
        pygame.init()
        desk = ui.Desk()
        self.assertEqual(desk.breeze(ship), "Strong breeze")
        ship.wind_goal = Vector2(0, GALE + 0.2)  # the log names a gale: both say it is making up
        self.assertTrue(ui.helm_note(ship)[0].startswith("Gale making up"))
        self.assertEqual(desk.breeze(ship), "Strong breeze, rising")  # the plate alone names the gale
        ship.wind_goal = Vector2(0, STORM + 0.2)
        self.assertTrue(ui.helm_note(ship)[0].startswith("Storm coming"))
        self.assertEqual(desk.breeze(ship), "Strong breeze, rising")

    def test_a_storm_is_ridden_out_at_anchor_or_run_before_close_reefed(self):
        ship = sailing(COG, wind=Vector2(0, STORM + 0.2))  # on her beam
        self.assertEqual(ui.helm_note(ship), ("Storm from the N  ·  Anchor (Space) or run close-reefed", ui.TROUBLE))
        ship.sail = 0
        self.assertEqual(ui.helm_note(ship)[0], "Storm from the N  ·  Anchor (Space) or run before it")
        ship.heading = 90  # running before it
        self.assertNotIn("Storm", ui.helm_note(ship)[0])
        raft = sailing(RAFT)
        raft.wind_goal = Vector2(0, STORM + 0.2)
        self.assertEqual(ui.helm_note(raft)[0], "Storm coming from the N  ·  Anchor (Space)")

    def test_cautions_come_in_yellow_before_the_trouble(self):
        ship = sailing()
        food = SUPPLIES[0]
        ship.hold.supplies[food] = 1  # a few hours' food left
        self.assertEqual(ui.helm_note(ship), ("Stores for under a day  ·  Make port", ui.CAUTION))
        ship = sailing()
        ship.hull = ui.DAMAGED - 5
        ship.lumber = COG.repair_lumber
        self.assertEqual(ui.helm_note(ship), ("Hull damaged  ·  Repair her (R)", ui.CAUTION))
        ship = sailing()
        ship.strain = ui.WORKING_STRAIN
        self.assertEqual(ui.helm_note(ship), ("Rig working hard  ·  Ready to reef", ui.CAUTION))
        ship = sailing(wind=Vector2(0, 0.8))  # a gentle breeze: a tired crew can still handle her canvas
        ship.fatigue = ui.TIRING
        self.assertEqual(ui.helm_note(ship), ("Crew tiring  ·  Rest them soon", ui.CAUTION))
        ship.fatigue = ui.WEARY  # past tiring, it is trouble
        self.assertEqual(ui.helm_note(ship)[1], ui.TROUBLE)

    def test_in_port_a_damaged_hull_sends_you_to_the_shipyard(self):
        london = in_london()
        for product in SUPPLIES:
            london.hold.supplies[product] = london.hold.supply_limit
        london.hull = ui.DAMAGED - 5
        self.assertEqual(ui.helm_note(london), ("Hull damaged  ·  Repair at the shipyard (T)", ui.CAUTION))

    def test_at_anchor_and_moored_are_no_trouble(self):
        ship = sailing(COG)
        ship.anchored = True
        self.assertEqual(ui.helm_note(ship), ("At anchor  ·  Space weighs it", ui.FINE))
        self.assertEqual(ui.helm_note(in_london()), ("Alongside the quay  ·  T opens the port", ui.FINE))


class Alone(unittest.TestCase):
    """A ship that wants a crew can't be sailed without one, but a captain alone isn't helpless: close-reefed,
    she creeps home."""

    def test_alone_you_can_only_handle_her_close_reefed(self):
        ship = sailing(COG)
        ship.crew = 0
        ship.sail = 0
        ship.trim(1)
        self.assertEqual(ship.sail, 0)
        self.assertIn("only close-reefed", ship.notice)
        self.assertFalse(sailing(RAFT).alone())  # a raft wants no crew

    def test_canvas_set_when_the_crew_goes_is_taken_in_alone_slowly(self):
        ship = sailing(COG)
        ship.crew = 0
        ship.sail, ship.spread = 3, 1.0
        ship.update(1.0, 0, False, False)
        self.assertEqual(ship.sail, 0)
        self.assertGreater(ship.spread, 0.8)  # an hour on, most of it is still aloft
        for _ in range(8):
            ship.update(1.0, 0, False, False)
        self.assertAlmostEqual(ship.spread, SAIL_SPREAD[0])

    def test_close_reefed_she_creeps_and_you_rest(self):
        def day_under_sail(crew):
            ship = sailing(COG)
            ship.crew, ship.sail, ship.spread, ship.fatigue = crew, 0, SAIL_SPREAD[0], 30.0
            start = Vector2(ship.position)
            for _ in range(24 * 4):
                ship.update(0.25, 0, False, False)
            return ship.position.distance_to(start), ship.fatigue
        alone, tired = day_under_sail(0)
        crewed, _ = day_under_sail(COG.crew_min)
        self.assertGreater(alone, 0.2 * crewed)  # she moves, and answers
        self.assertLess(alone, 0.7 * crewed)  # but slowly
        self.assertLess(tired, 30.0)  # tending a close reef alone, you rest
        self.assertEqual(ui.helm_note(sailing_alone())[0], "No crew  ·  Creep to port close-reefed")
        head_to_wind = sailing_alone()
        head_to_wind.heading = (Vector2(1, 0).angle_to(-head_to_wind.wind) + 10) % 360  # ten degrees off the wind
        self.assertEqual(ui.helm_note(head_to_wind)[0], "No crew, luffing  ·  Bear away, then tack")

    def test_alone_she_still_beats_slowly_to_windward(self):
        def to_windward(crew):
            best = 0.0
            for off in range(55, 95, 5):  # the best of her close-hauled headings, wind from the north
                ship = under_way(BALINGER, Vector2(0, 1.0), heading=(270 + off) % 360)
                for product in SUPPLIES:
                    ship.hold.supplies[product] = 50
                ship.crew, ship.sail, ship.spread = crew, 0, SAIL_SPREAD[0]
                start = Vector2(ship.position)
                for _ in range(120):
                    ship.update(0.05, 0, False, False)
                best = max(best, (start.y - ship.position.y) / 6)
            return best
        alone, crewed = to_windward(0), to_windward(BALINGER.crew_min)
        self.assertGreater(alone, 0.3 * crewed)  # tacking, she gains ground against the wind
        self.assertLess(alone, crewed)

    def test_short_hands_tire_only_working_more_than_a_close_reef(self):
        ship = sailing(COG, wind=Vector2(0, 0.8))
        ship.crew = COG.crew_min // 2
        ship.sail, ship.spread = 0, SAIL_SPREAD[0]
        ship.fatigue = 20.0
        ship.update(1.0, 0, False, False)
        self.assertLess(ship.fatigue, 20.0)
        ship.sail, ship.spread, ship.fatigue = 3, 1.0, 20.0
        ship.update(1.0, 0, False, False)
        self.assertGreater(ship.fatigue, 20.0)


def sailing_alone():
    ship = sailing(COG)
    ship.crew = 0
    return ship


class Wages(unittest.TestCase):
    def test_the_plate_warns_when_the_purse_cannot_pay_dawn_s_wages(self):
        ship = under_way(COG)
        for product in SUPPLIES:
            ship.hold.supplies[product] = ship.hold.supply_limit
        ship.crew, ship.hold.coins = COG.crew_min, 10_000
        self.assertNotIn("wages", ui.caution_note(ship))
        ship.hold.coins = ship.wages_to_payday - 1
        self.assertEqual(ui.caution_note(ship), "Can't pay Sunday's wages  ·  Unpaid, they lose heart")
        ship.hours = 5 * 24 + 12  # Saturday noon: Sunday's pay is the next dawn's
        self.assertEqual(ui.caution_note(ship), "Can't pay dawn's wages  ·  Unpaid, they lose heart")
        voyage = in_london()
        voyage.buy_vessel(COG)
        voyage.hire(COG.crew_min)
        for product in SUPPLIES:
            voyage.hold.supplies[product] = voyage.hold.supply_limit
        voyage.hold.coins = 0
        self.assertEqual(ui.caution_note(voyage), "Can't pay Sunday's wages  ·  Sell, or draw coin")


class Helm(unittest.TestCase):
    def test_the_helm_answers_in_real_time_whatever_the_game_speed(self):
        import sailing
        turned = []
        for speed in (1.0, 0.4):
            ship = under_way(RAFT)  # a raft always answers the helm, way on or not
            with unittest.mock.patch.object(sailing, "GAME_SPEED", speed):
                ship.update(speed * 0.1, 1, False, False)  # a tenth of a real second's game hours
            turned.append(ship.heading)
        self.assertAlmostEqual(turned[0], turned[1])


class Clock(unittest.TestCase):
    def test_the_clock_shows_minutes_by_tens(self):
        self.assertEqual(ui.clock(6.0), ("Mon, day 1", "06:00"))
        self.assertEqual(ui.clock(6.5), ("Mon, day 1", "06:30"))
        self.assertEqual(ui.clock(13.29), ("Mon, day 1", "13:10"))  # 13:17, to the last ten minutes
        self.assertEqual(ui.clock(24 + 23.99), ("Tue, day 2", "23:50"))
        self.assertEqual(ui.clock(47.9999999999), ("Wed, day 3", "00:00"))  # not 24:00


class Layout(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))

    def test_the_chart_sits_between_the_title_bar_and_the_footer(self):
        desk = ui.Desk()
        frame_top = desk.chart_rect.y - ui.FRAME
        self.assertLess(desk.title_rect.bottom, frame_top)
        self.assertEqual(desk.sidebar_rect.y, frame_top)
        self.assertLess(desk.chart_rect.bottom + ui.FRAME, desk.footer_y)
        chip = desk.fonts["small"].get_linesize() + 12
        self.assertLessEqual(desk.footer_y + chip, ui.CANVAS_SIZE[1])

    def test_every_word_on_the_plate_fits_inside_it(self):
        desk = ui.Desk()
        room = desk.plate_room()
        words = ["Becalmed", "Under paddle", "At anchor  ·  Space weighs it", "Alongside the quay  ·  T opens the port",
                 "Luffing  ·  Bear away", "Straining  ·  Take in a reef (Down)", "Overpressed  ·  Take in a reef (Down)",
                 "Leaking  ·  Repair her (R)", "Dismasted  ·  Make port for lumber", "Short-handed  ·  Sign on hands at an inn",
                 "No crew  ·  Creep to port close-reefed", "No crew, luffing  ·  Bear away, then tack",
                 "Crew weary  ·  Rest them in port", "No food or water aboard  ·  Buy at the market (T)",
                 "No food or water aboard  ·  Make port"]
        words += ["Stores for under a day  ·  Make port", "Stores for under a day  ·  Buy at the market (T)",
                  "Hull damaged  ·  Repair her (R)", "Hull damaged  ·  Make port", "Hull damaged  ·  Repair at the shipyard (T)",
                  "Rig working hard  ·  Ready to reef", "Crew tiring  ·  Rest them soon",
                  "Can't pay dawn's wages  ·  Sell, or draw coin", "Can't pay dawn's wages  ·  Unpaid, they lose heart",
                  "Mutiny brewing  ·  Pay them, feed them", "Crew sullen  ·  Deserters will rob you",
                  "Crew discontent  ·  Pay and feed them well", "Crew discontent  ·  Hands may desert ashore"]
        words += [f"{what} foreseen from the {where}  ·  {advice}" for what in ("Gale", "Storm") for where in ("NW", "SE")
                  for advice in ("Close-reef in good time", "Make for an anchorage", "Bide in port")]
        words += [f"{what} from the {where}  ·  {advice}" for what in ("Gale making up", "Gale", "Storm coming", "Storm")
                  for where in ("NW", "SE") for advice in ("Close-reef (Down) or anchor (Space)",
                  "Anchor (Space) or run close-reefed", "Anchor (Space) or run before it", "Anchor (Space)")]
        words += [f"{name}  ·  {setting}" for _, name in ui.POINTS_OF_SAIL for setting in (*ui.SAIL_SETTINGS, "For your mark", "Beating for your mark")]
        for line_words in words:
            lines = ui.plate_lines(desk.fonts, line_words, room)
            self.assertLessEqual(len(lines), 2, line_words)
            for font, line in lines:
                self.assertLessEqual(font.size(line)[0], room, line)
        # In port or at anchor an icon stands at the plate's left, and whatever it can say there keeps clear of it.
        trouble = ["Leaking  ·  Repair her (R)", "Leaking  ·  Make port for lumber", "Dismasted  ·  Make port for lumber"]
        said = {"docked": trouble + ["No food or water aboard  ·  Buy at the market (T)", "Alongside the quay  ·  T opens the port",
                                    "Stores for under a day  ·  Buy at the market (T)", "Hull damaged  ·  Repair at the shipyard (T)",
                                    "Storm foreseen from the NW  ·  Bide in port",
                                    "Can't pay dawn's wages  ·  Sell, or draw coin", "Mutiny brewing  ·  Pay them, feed them",
                                    "Crew sullen  ·  Deserters will rob you", "Crew discontent  ·  Pay and feed them well"],
                "anchored": trouble + ["No food or water aboard  ·  Make port", "At anchor  ·  Space weighs it",
                                       "Stores for under a day  ·  Make port", "Hull damaged  ·  Repair her (R)",
                                       "Hull damaged  ·  Make port", "Can't pay dawn's wages  ·  Unpaid, they lose heart",
                                       "Mutiny brewing  ·  Pay them, feed them", "Crew sullen  ·  Deserters will rob you",
                                       "Crew discontent  ·  Hands may desert ashore"]}
        for mark, lines_said in said.items():
            room = desk.plate_room(mark)
            for line_words in lines_said:
                lines = ui.plate_lines(desk.fonts, line_words, room)
                self.assertLessEqual(len(lines), 2, line_words)
                for font, line in lines:
                    self.assertLessEqual(font.size(line)[0], room, (mark, line))

    def test_the_title_bar_flies_the_flag_of_the_port_you_lie_in(self):
        desk = ui.Desk()
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        voyage = in_london()
        desk.draw(canvas, voyage, SimpleNamespace(entries=[]), False, False, (-6, 49, 4, 53))
        self.assertIn(voyage.sea.port("London").nation, desk.flags)
        at_sea = under_way(COG)
        desk.draw_title(canvas, at_sea)  # at sea it names the sea alone, without a flag

    def test_the_title_bar_keeps_the_purse_the_account_and_the_loan(self):
        desk = ui.Desk()
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        voyage = in_london()
        voyage.hold.coins = 123456789
        voyage.account.debt = 98765432
        voyage.flag = "england"
        voyage.crowns["england"].loan = 0.021
        self.assertEqual(ui.percent(voyage.rates()[1]), "2.1%")  # shown in brackets beside the loan
        desk.draw_title(canvas, voyage)  # huge sums shorten to fit between the port and the day
        figures = ui.fit_row(desk.fonts["bold"], [voyage.hold.coins, 0, 98765432], [200, 200, 200], 500)
        self.assertNotEqual(figures, [f"{voyage.hold.coins:,}", "0", f"{98765432:,}"])

    def test_a_long_port_name_never_lets_the_purse_cover_the_stores(self):
        desk = ui.Desk()
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        voyage = in_london()
        voyage.hold.coins, voyage.account.deposit = 56336, 3637  # Roger's bar at Castiglione, which overlapped
        sky = dataclasses.replace(voyage.sky(), icon="sun_cloud", name="Fair, some cloud")
        voyage.sky = lambda: sky
        london = voyage.sea.port("London")
        voyage.docked = dataclasses.replace(voyage.docked, name="Castiglione della Pescaia")
        sea = dataclasses.replace(voyage.sea, name="The Western Mediterranean (4x test)")
        with unittest.mock.patch.object(type(voyage), "sea", unittest.mock.PropertyMock(return_value=sea)), \
                unittest.mock.patch.object(type(sea), "port", lambda _sea, _name: london):
            desk.tips.clear()
            desk.draw_title(canvas, voyage)
        areas = [area for area, _title, _words in desk.tips]
        for index, area in enumerate(areas):
            for other in areas[index + 1:]:
                self.assertFalse(area.colliderect(other), (area, other))
        self.assertLessEqual(max(area.right for area in areas), desk.title_rect.right)


class ClickableSkills(unittest.TestCase):
    def test_each_skill_in_the_sidebar_row_can_be_found_under_the_pointer(self):
        pygame.init()
        desk = ui.Desk()
        canvas = pygame.Surface((1600, 1000))
        voyage = sailing()
        desk.draw_skills(canvas, desk.paper.x + 20, desk.paper.right - 20, 300, voyage)
        keys = [key for key, _active, _hours in desk.active_skills(voyage)]
        self.assertEqual(sorted(desk.skill_spots), sorted(keys))
        for key, ring in desk.skill_spots.items():
            self.assertEqual(desk.skill_at(ring.center), key)
        self.assertIsNone(desk.skill_at((0, 0)))


class JobPaintings(unittest.TestCase):
    def test_envoys_and_rescues_show_their_own_paintings(self):
        import contracts
        pygame.init()
        desk = ui.Desk()
        for kind in contracts.ICONS:
            job = SimpleNamespace(product=None, kind=kind)
            self.assertEqual(contracts.Job.icon.fget(job), kind)
            self.assertIn(kind, desk.icons)
            self.assertIn(kind, desk.large_icons)
            self.assertEqual(desk.large_icons[kind].get_width(), 50)


class WindWindow(unittest.TestCase):
    def test_every_name_on_the_wind_scale_falls_in_one_of_roger_s_five_bands(self):
        from weather import SCALE
        named = [name for _band, _colour, names in ui.WIND_BANDS for name in names]
        self.assertEqual(sorted(named), sorted(name for _limit, name in SCALE))
        self.assertEqual([ui.wind_band(strength) for strength in (0.1, 1.0, 1.8, GALE + 0.1, STORM + 0.1)],
                         [0, 1, 2, 3, 4])

    def test_the_window_sits_where_the_wind_blows_from_and_blinks_only_on_a_change(self):
        from weather import blowing_from
        pygame.init()
        if not ui.PaintedDials.present():
            self.skipTest("Roger's compass art is not here")
        dials = ui.PaintedDials()
        centre = (200, 200)
        sw = blowing_from(225, 1.0)
        spot = Vector2(centre) + Vector2(0, -0.47 * dials.SIZE / 2).rotate(225)  # inside the window, to the SW
        canvas = pygame.Surface((400, 400))
        dials.draw(canvas, centre, 0, sw, None, None, sw, sw)
        light = canvas.get_at((round(spot.x), round(spot.y)))
        self.assertGreater(light.b, light.r)  # light blue
        steady, rising = pygame.Surface((400, 400)), pygame.Surface((400, 400))
        with unittest.mock.patch("pygame.time.get_ticks", return_value=dials.BLINK_MS // 2):
            dials.draw(steady, centre, 0, sw, None, None, sw, sw)
            dials.draw(rising, centre, 0, sw, None, None, sw, blowing_from(225, 2.2))
        edge = dials.window_points(centre, 225)[0]  # a corner of the outer edge, clear of the inset
        self.assertNotEqual(steady.get_at((round(edge.x), round(edge.y))), rising.get_at((round(edge.x), round(edge.y))))
