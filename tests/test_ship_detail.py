"""The finer ship art: two art pixels a unit on the chart, planking and sailcloth, and the portraits of a ship
in the sidebar and the yard."""
import unittest
from types import SimpleNamespace

import pygame
from pygame import Vector2

import ships
import ui
from ships import DETAIL, FULL_SAIL, PIXEL, RAMPS, Trim, material, render, trimmed
from shipyard import SHIPYARD, art
from seas import NARROW_SEAS
from tests.test_ship_fx import under_way
from vessels import BALINGER, COG

WIND = Vector2(0.3, 1)


def in_london():
    from random import Random
    from sailing import Voyage, load_chart
    chart = load_chart(NARROW_SEAS)
    voyage = Voyage(chart, Random(3))
    voyage.hold.coins = 20000
    voyage.position = next(port for port in chart.ports if port.name == "London").position
    voyage.toggle_dock()
    return voyage


def model(key, trim=FULL_SAIL, wind=90.0):
    with trimmed(trim):
        return SHIPYARD[key].build(wind)


def drawn(key, detail=DETAIL, trim=FULL_SAIL):
    ship = art(key)
    _, snapped, wind_step = ship.steps(15, WIND)
    return render(ship.build(wind_step, trim, 0), snapped, detail=detail)


class FinerArt(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.display.set_mode((1, 1))

    def test_on_the_chart_a_ship_keeps_her_size_with_twice_the_art_pixels(self):
        for key in ("raft", "balinger", "carrack"):
            fine, anchor = drawn(key)
            coarse, coarse_anchor = drawn(key, detail=1)
            for a, b in zip(fine.get_bounding_rect().size, coarse.get_bounding_rect().size):
                self.assertLess(abs(a - b), 8, key)
            self.assertLess(anchor.distance_to(coarse_anchor), 8, key)
            self.assertEqual(PIXEL // DETAIL, 1)  # an art pixel is a screen pixel: nothing is blown up

    def test_a_portrait_draws_finer_and_larger(self):
        chart, _ = drawn("balinger")
        portrait, _ = drawn("balinger", detail=4)
        self.assertGreater(portrait.get_bounding_rect().width, chart.get_bounding_rect().width * 1.8)

    def test_the_crew_are_drawn_on_the_finer_grid(self):
        self.assertTrue(all(len(rows) >= 2 * len(ships.FIGURES[pose]) - 2
                            for pose, rows in ships.FINE_FIGURES.items()))
        for pose, rows in ships.FINE_FIGURES.items():
            self.assertEqual(len({len(row) for row in rows}), 1, pose)  # every row the same width

    def test_the_outline_takes_the_colour_it_borders(self):
        image, _ = drawn("balinger")
        mask = pygame.mask.from_surface(image, 60)
        edges = {tuple(image.get_at(point))[:3] for point in mask.outline()}
        self.assertGreater(len(edges), 6)  # not one black line all round


class Planking(unittest.TestCase):
    def test_every_strake_and_plank_takes_its_own_shade(self):
        hull = [ramp for _, ramp, layer, _ in model("balinger").faces if layer == "hull"]
        self.assertGreater(len(hull), 150)
        shades = {ramp for ramp in hull if material(ramp) == "oak"}
        self.assertGreaterEqual(len(shades), 3)
        for ramp in hull:
            self.assertIn(ramp, RAMPS)

    def test_a_clinker_hull_is_riveted_and_a_carvel_one_is_not(self):
        iron = RAMPS["iron"][2]
        rivets = [mark for mark in model("balinger").marks if mark[2] == iron and len(mark[0]) == 1]
        self.assertGreater(len(rivets), 40)
        self.assertFalse([mark for mark in model("caravel").marks if mark[2] == iron and len(mark[0]) == 1])

    def test_the_deck_is_laid_in_boards(self):
        boards = [face for face in model("cog").faces if face[2] == "floor"]
        self.assertGreaterEqual(len(boards), ships.DECK_BOARDS)

    def test_the_inside_of_the_hull_keeps_each_plank_s_shade(self):
        self.assertEqual(ships.inside_of("oak"), "inner")
        self.assertTrue(ships.inside_of("oak~1").startswith("inner~"))
        self.assertEqual(ships.inside_of("planks"), "planks")


class Sailcloth(unittest.TestCase):
    def test_chart_cog_has_a_steering_watch_and_house_mark_on_the_course(self):
        cog = model("cog")
        aft = [pose for foot, pose, *_ in cog.figures if foot.z >= 15]
        self.assertCountEqual(aft, ["stand", "steer"])

        def marked(ship):
            return any(color == RAMPS["madder"][2] and rig is not None for _, color, rig in ship.trims)

        self.assertTrue(marked(cog))
        self.assertFalse(marked(model("cog", ships.FURLED)))
        self.assertFalse(marked(model("cog", Trim(dismasted=True))))


    def test_linen_is_sewn_from_cloths_and_matting_keeps_its_strips(self):
        cog = model("cog")
        self.assertEqual({ramp for _, ramp, layer, _ in cog.faces if layer == "sail"}, {"sail"})
        seams = [trim for trim in cog.trims if trim[1] == RAMPS["sail_seam"][2]]
        self.assertGreaterEqual(len(seams), 4)
        jalba = {ramp for _, ramp, layer, _ in model("jalba").faces if layer == "sail"}
        self.assertEqual(jalba, {"mat", "mat_seam"})

    def test_a_bonnet_is_laced_on_at_full_sail_and_off_when_reefed(self):
        lacing = RAMPS["rope"][0]

        def laced(trim, key="cog"):
            return any(colour == lacing and len(points) > 10 for points, colour, _ in model(key, trim).trims)

        self.assertTrue(laced(FULL_SAIL))
        self.assertFalse(laced(Trim(0.75)))
        self.assertFalse(laced(FULL_SAIL, "faering"))  # a Norse sail has none


class Portraits(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.display.set_mode((1, 1))

    def setUp(self):
        ships.next_frame()

    def test_she_is_drawn_as_fine_as_the_room_allows_and_fits_it(self):
        for key in ("faering", "balinger", "hulk", "carrack", "junk", "galley"):
            ship = art(key)
            for room in ((224, 164), (390, 280)):
                image, _ = ship.portrait(15, WIND, room=room)
                self.assertLessEqual(image.get_width(), room[0], (key, room))
                self.assertLessEqual(image.get_height(), room[1], (key, room))
        small, big = art("faering"), art("hulk")
        small.portrait(15, WIND, room=(390, 280))
        big.portrait(15, WIND, room=(390, 280))
        self.assertGreater(small.portrait_details[390, 280], big.portrait_details[390, 280])
        self.assertGreater(small.portrait_details[390, 280], DETAIL)

    def test_portraits_are_kept_and_fly_her_colours(self):
        ship = art("cog")
        first, _ = ship.portrait(15, WIND, room=(224, 164))
        self.assertIs(ship.portrait(15, WIND, room=(224, 164))[0], first)
        flown, _ = ship.portrait(15, WIND, flag="england", room=(224, 164))
        self.assertIsNot(flown, first)
        for frame in range(ships.MOST_PORTRAITS + 5):
            ships.next_frame()
            ship.portrait(15, WIND, Trim(heel=frame % 7 * 3), frame, room=(224, 164))
        self.assertLessEqual(len(ship.portraits), ships.MOST_PORTRAITS)

    def test_a_new_portrait_waits_for_a_frame_with_drawing_to_spare(self):
        ship = art("hulk")
        shown, _ = ship.portrait(15, WIND, room=(224, 164))
        self.assertLessEqual(ships.renders_left, 0)  # that took this frame's drawing
        self.assertIs(ship.portrait(15, WIND, ships.FURLED, room=(224, 164))[0], shown)
        ships.next_frame()
        self.assertIsNot(ship.portrait(15, WIND, ships.FURLED, room=(224, 164))[0], shown)
        other = art("pescareza")  # a ship never yet shown here is drawn at once all the same
        self.assertIsNotNone(other.portrait(15, WIND, room=(224, 164))[0])

    def test_the_portrait_shows_how_her_sails_stand(self):
        ship = art("balinger")
        full, _ = ship.portrait(15, WIND, FULL_SAIL, room=(224, 164))
        ships.next_frame()
        furled, _ = ship.portrait(15, WIND, ships.FURLED, room=(224, 164))
        cloth = lambda image: pygame.mask.from_surface(image, 60).count()
        self.assertLess(cloth(furled), cloth(full) * 0.8)


class SidebarAndYard(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))

    def test_the_sidebar_shows_your_ship_as_she_is(self):
        import main
        desk = ui.Desk()
        desk.fleet = main.Fleet()
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        log = SimpleNamespace(entries=[(6.0, "Cast off from London.")])
        for voyage in (under_way(COG), in_london()):
            ships.next_frame()
            canvas.fill((0, 0, 0))
            desk.draw_sidebar(canvas, voyage, log)
            self.assertIn(voyage.vessel.key, desk.fleet.arts)
        self.assertTrue(desk.fleet["cog"].portraits)

    def test_the_yard_shows_the_ship_you_are_looking_at(self):
        import main
        from port_ui import PortScreen
        desk = ui.Desk()
        desk.fleet = main.Fleet()
        port = PortScreen(desk)
        voyage = in_london()
        voyage.buy_vessel(BALINGER)
        port.visit(voyage)
        port.tab = [key for key, _ in port.tabs].index("shipwright")
        canvas = pygame.Surface(ui.CANVAS_SIZE)
        for row, key in enumerate(vessel.key for vessel in voyage.shipwright()):
            port.selected[port.view] = row  # the Ships section
            ships.next_frame()
            port.draw(canvas, voyage, (), (0, 0))
            self.assertTrue(desk.fleet[key].portraits, key)



class ShipCards(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.font.init()
        pygame.display.set_mode((1, 1))

    def traffic(self):
        from sailing import PortTraffic, load_chart
        from random import Random
        return PortTraffic(load_chart(NARROW_SEAS), Random(5))

    def test_a_click_picks_the_ship_drawn_there(self):
        from ship_card import PICK, picked
        traffic = self.traffic()
        first, second = traffic.ships[:2]
        places = {id(first): (500, 400), id(second): (560, 400)}
        where = lambda ship: places.get(id(ship))  # the rest are out of view
        self.assertIs(picked(traffic.ships, where, (505, 380)), first)
        self.assertIs(picked(traffic.ships, where, (556, 384)), second)
        self.assertIsNone(picked(traffic.ships, where, (500, 400 + PICK + 20)))

    def test_her_card_tells_her_story_and_steps_through_the_sea(self):
        import main
        from ship_card import ShipCard, course
        desk = ui.Desk()
        card = ShipCard(desk)
        traffic, voyage = self.traffic(), in_london()
        ship = traffic.ships[0]
        self.assertIn(ship.port.name, course(ship))  # lying in port before she sails
        voyage.account.shares[ship.venture.name] = 3
        fleet, canvas = main.Fleet(), pygame.Surface(ui.CANVAS_SIZE)
        card.show(ship)
        for other in traffic.ships:
            ships.next_frame()
            card.draw(canvas, voyage, fleet, (0, 0))
            card.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_TAB), traffic)
        self.assertIs(card.ship, ship)  # round the whole sea and back to her
        card.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_LEFT), traffic)
        self.assertIs(card.ship, traffic.ships[-1])
        card.handle_click(card.rect().center)
        self.assertTrue(card.open)
        card.handle_click((5, 5))
        self.assertFalse(card.open)


    def test_hail_a_ship_near_by_for_her_news(self):
        from ship_card import ShipCard
        from sailing import HAIL_HOURS, HAIL_RANGE
        traffic, voyage = self.traffic(), in_london()
        voyage.toggle_dock()
        ship = traffic.ships[0]
        traffic.depart(ship, voyage.markets)
        voyage.unheard = [(voyage.day, "Fire swept through Visby, and 300 died.", "Visby")]
        card = ShipCard(ui.Desk())
        card.show(ship)
        voyage.position = ship.position + Vector2(HAIL_RANGE + 2, 0)
        self.assertFalse(card.in_hail(ship, voyage))
        voyage.position = ship.position + Vector2(1, 0)
        self.assertTrue(card.in_hail(ship, voyage))
        card.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN), traffic, voyage)
        tags = [tag for _, tag, _ in voyage.news]
        self.assertEqual(tags, ["news", "rumour"])
        self.assertIn(ship.destination.name, voyage.news[1][2])
        self.assertIn("Visby", voyage.notice)
        hailed, told = card.talk  # the card shows what was called across: the ship's log leaves it out
        self.assertIs(hailed, ship)
        self.assertEqual(len(told), 2)
        card.draw(pygame.Surface(ui.CANVAS_SIZE), voyage, __import__("main").Fleet(), (0, 0))
        card.handle_key(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_RETURN), traffic, voyage)
        self.assertEqual(len(voyage.news), 2)  # nothing new so soon, nor the same word twice
        self.assertIn("told you all", voyage.notice)
        voyage.hours += HAIL_HOURS
        voyage.hail(ship)
        self.assertEqual([tag for _, tag, _ in voyage.news], ["rumour", "news", "rumour"])


if __name__ == "__main__":
    unittest.main()
