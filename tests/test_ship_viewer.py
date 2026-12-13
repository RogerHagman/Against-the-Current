"""Viewer controls, animation and separation from voyage models."""
import unittest

import pygame

import ships
from deck_watch import AT_YARD, REEF_TIME, RETURN, TIED, reef_watch, work_rigs
import ui
from menu import Menu
from ship_viewer import FLEET, WATER
from shipyard import SHIPYARD


class Viewer(unittest.TestCase):
    def test_chart_and_viewer_keep_each_ships_distinguishing_features(self):
        for ship in FLEET:
            with self.subTest(ship=ship.key):
                chart = SHIPYARD[ship.key].build(110)
                enlarged = ship.build(110)
                self.assertEqual(len(chart.masts), len(enlarged.masts))
                self.assertEqual(len(chart.steering), len(enlarged.helms))
                self.assertEqual(sum(pose == "steer" for _, pose, *_ in chart.figures), 1)
                for model in (chart, enlarged):
                    paints = {ramp for _, ramp, layer, _ in model.faces if layer == "sail"}
                    if ship.key in ("faering", "galley"):
                        self.assertIn("madder", paints)
                    if ship.key == "balinger":
                        self.assertIn("indigo", paints)
                    if ship.key == "galley":
                        self.assertEqual(sum(pose == "row" for _, pose, *_ in model.figures), 32)
                    if ship.key == "raft":
                        jar = [ps for ps, ramp, layer, _ in model.faces if layer == "cargo" and ramp == "jar"]
                        self.assertGreater(len(jar), 12)
                    if ship.key in ("hulk", "nef"):
                        self.assertTrue(any(color == ships.RAMPS["madder"][2] for _, color, _ in model.trims))

    def test_galley_oarsmen_stay_seated_during_reefing(self):
        ship = next(t for t in FLEET if t.key == "galley")
        model = ship.build(110)
        hands = list(reef_watch(model, AT_YARD+1, list(work_rigs(model))))
        self.assertEqual(sum(m.pose == "row" for m in hands), 32)
        self.assertTrue(any(m.pose == "heave" for m in hands))

    def test_ready_about_continues_without_a_playback_channel(self):
        from unittest.mock import patch
        with patch("audio.saved_volume", return_value=1), patch("pygame.mixer.Sound") as sound:
            sound.return_value.play.side_effect = IndexError("invalid channel index")
            self.key(pygame.K_k)
            sound.return_value.play.assert_called_once()
            self.assertIsNone(self.view.channel)
            self.assertEqual(self.view.action, "Ready about")

    def test_helm_closeup_and_steering_watch(self):
        from deck_watch import helm_angle, steer, watch
        v = self.view
        for index, ship in enumerate(FLEET):
            v.select(index)
            self.key(pygame.K_j)
            self.assertGreater(v.zoom, 1)
            self.assertFalse(v.turning)
            model = ship.build(110)
            count = 2 if ship.key == "nef" else 1
            self.assertEqual(len(model.helms), count)
            for order in ("All hands", "Ready about"):
                t = .8 if order == "All hands" else 1.2
                crew = list(watch(model, order, t))
                angle = helm_angle(order, t, True)
                _, fittings = steer(model, crew, order, angle, t)
                hands = [man for man in crew if man.tiller is not None]
                self.assertEqual(len(hands), count)
                for man, (helm, grip, along) in zip(hands, fittings):
                    self.assertEqual(man.tiller, grip)
                    self.assertNotEqual(grip, helm.handle)
                    self.assertAlmostEqual(grip.distance_to(helm.head), helm.handle.distance_to(helm.head))
                    if helm.dedicated:
                        self.assertEqual(man.pose, "steer")
                        if order == "All hands":
                            self.assertTrue(any(m.pose == "call" for m in crew))
            self.click(v.buttons["Fit"].center)
            self.click(v.buttons["Helm"].center)
            self.assertGreater(v.zoom, 1)
            self.key(pygame.K_k)
            v.advance(1.2)
            v.draw(self.canvas)
        self.assertEqual(helm_angle("Ready about", 1.2, True), -helm_angle("Ready about", 1.2, False))

    @classmethod
    def setUpClass(cls):
        pygame.display.init()
        pygame.display.set_mode((1, 1))
        pygame.font.init()
        cls.canvas = pygame.Surface(ui.CANVAS_SIZE)
        cls.menu = Menu(ui.load_fonts(), "A saved voyage")

    def setUp(self):
        self.menu.viewer = None
        self.key(pygame.K_v)
        self.view = self.menu.viewer

    def key(self, key):
        return self.menu.handle(pygame.event.Event(pygame.KEYDOWN, key=key))

    def click(self, pos, button=1):
        self.menu.handle(pygame.event.Event(pygame.MOUSEBUTTONDOWN, button=button, pos=pos), pos)

    def test_return_preserves_save_and_menu_choice(self):
        self.key(pygame.K_ESCAPE)
        self.assertIsNone(self.menu.viewer)
        self.click(self.menu.viewer_button.center)
        self.click(self.menu.viewer.buttons["Back   Esc"].center)
        self.assertIsNone(self.menu.viewer)
        self.assertEqual(self.key(pygame.K_RETURN), "continue")

    def test_crew_replay_pause_and_drill(self):
        v = self.view
        self.key(pygame.K_w)
        self.assertTrue(v.trim().hauling)
        v.advance(3)
        self.assertTrue(v.trim().bowlines)
        self.assertFalse(v.trim().hauling)
        self.click(v.buttons["Haul bowlines"].center)
        self.assertTrue(v.trim().hauling)
        self.key(pygame.K_d)
        v.advance(AT_YARD)
        self.assertEqual(v.spread, 1)
        v.advance((TIED-AT_YARD)/2)
        self.assertEqual(v.spread, .625)
        self.key(pygame.K_SPACE)
        v.advance(3)
        self.assertEqual(v.spread, .625)
        self.key(pygame.K_SPACE)
        v.advance(REEF_TIME - v.action_time)
        self.assertEqual(v.spread, .25)
        v.advance(REEF_TIME)
        self.assertEqual(v.spread, 1)
        for setting in range(5):
            self.key(pygame.K_0 + setting)
            v.advance(REEF_TIME)
            self.assertEqual(v.spread, setting / 4)
            self.assertIsNone(v.reef_from)

    def test_climbers_work_at_the_yard_while_the_deck_crew_haul(self):
        for ship in FLEET[1:]:
            with ships.trimmed(ships.Trim(.5, hauling=True)):
                model = ship.build(110)
            rigs = list(work_rigs(model))
            self.assertGreaterEqual(len(rigs), 1)
            for t in (2, REEF_TIME-2):
                party = list(reef_watch(model, t, rigs))
                self.assertEqual(sum(m.pose == "climb" for m in party), len(rigs), ship.key)
            party = list(reef_watch(model, AT_YARD + 1, rigs))
            self.assertTrue(any(m.pose == "heave" and m.lead is not None for m in party), ship.key)
            for man, rig in zip(party, rigs):
                self.assertEqual(man.pose, "tie")
                self.assertEqual(man.grip, rig.yard(rig.station))
                self.assertEqual(man.foot, rig.rope(rig.station))
                self.assertGreater(man.foot.z, rig.deck)
            self.assertFalse(any(m.grip for m in reef_watch(model, REEF_TIME, rigs)))

    def test_aloft_camera_and_manual_reef(self):
        v = self.view
        self.key(pygame.K_1)
        v.advance(AT_YARD + 1)
        self.key(pygame.K_y)
        self.assertTrue(v.track_yard)
        self.assertGreater(v.zoom, 1)
        self.menu.draw(self.canvas)
        v.advance(RETURN - v.action_time)
        self.assertEqual(v.spread, .25)
        self.key(pygame.K_f)
        self.assertFalse(v.track_yard)
        v.select(0)
        self.key(pygame.K_y)
        self.assertFalse(v.track_yard)

    def test_orbit_pan_zoom_and_reset(self):
        v = self.view
        self.click(WATER.center)
        v.handle(pygame.event.Event(pygame.MOUSEMOTION, pos=(WATER.centerx + 400, WATER.centery + 200)))
        self.assertEqual((v.yaw, v.tilt), (110, 46))
        self.click(WATER.center, 3)
        v.handle(pygame.event.Event(pygame.MOUSEMOTION, pos=(WATER.centerx + 70, WATER.centery)))
        self.assertEqual(v.pan.x, 70)
        v.handle(pygame.event.Event(pygame.MOUSEWHEEL, y=2))
        self.assertGreater(v.zoom, 1)
        self.key(pygame.K_r)
        self.assertEqual((v.zoom, v.pan.length()), (1, 0))

    def test_every_model_draws_and_the_chart_keeps_its_own_geometry(self):
        v = self.view
        self.assertEqual([ship.key for ship in FLEET], list(SHIPYARD))
        before = SHIPYARD["cog"].build(110)
        for index, ship in enumerate(FLEET):
            self.click(v.tiles[index][0].center)
            self.assertEqual(v.index, index)
            v.command("Deck")
            v.command("Haul bowlines")
            self.assertEqual(v.trim().hauling, ship.key != "raft")
            self.menu.draw(self.canvas)
            v.command("Fit")
            v.command("Furled")
            v.advance(REEF_TIME)
            v.tilt, v.yaw = 75, 90
            self.menu.draw(self.canvas)
            self.assertEqual(v.trim().spread, 1 if ship.key == "raft" else 0)
        after = SHIPYARD["cog"].build(110)
        self.assertEqual(before.waterline, after.waterline)
        self.assertNotEqual(before.waterline, next(t for t in FLEET if t.key == "cog").build(110).waterline)
        self.assertEqual(ships.FULL_SAIL, ships.Trim())

    def test_caller_goes_first_then_every_hand_works(self):
        from deck_watch import CALL, aft, watch
        for ship in FLEET:
            if ship.key == "raft":
                continue
            model = ship.build(110)
            caller = aft(model)
            self.assertLess(caller.x, 0, ship.key)
            opening = list(watch(model, "All hands", CALL / 2))
            self.assertEqual([m.foot for m in opening if m.pose == "call"], [caller])
            self.assertFalse(any(m.pose in ("walk", "heave") for m in opening))
            crew = list(watch(model, "All hands", CALL + 6))
            self.assertEqual(sum(m.pose == "steer" for m in crew), 1)
            rowers = sum(pose == "row" for _, pose, *_ in model.figures)
            self.assertEqual(sum(m.pose == "row" for m in crew), rowers)
            self.assertEqual(sum(m.pose == "heave" for m in crew), len(crew)-1-rowers)
            if ship.key == "cog":
                self.assertGreater(len(crew), len(opening))
                self.assertGreater(caller.z, max(p.z for p, *_ in model.figures if p is not caller))

    def test_all_hands_replay_pauses_and_is_optional_without_sound(self):
        from unittest.mock import patch
        v = self.view
        with patch("audio.saved_volume", return_value=0):
            self.key(pygame.K_q)
            self.assertTrue(v.follow)
            self.assertIsNone(v.channel)
            zoom = v.zoom
            self.key(pygame.K_SPACE)
            v.advance(4)
            self.assertEqual(v.action_time, 0)
            self.key(pygame.K_SPACE)
            v.advance(4)
            self.assertTrue(v.trim().hauling)
            self.assertLess(v.zoom, zoom)
            self.key(pygame.K_q)
            self.assertEqual(v.action_time, 0)
            self.assertFalse(v.trim().hauling)
            v.select(0)
            self.key(pygame.K_q)
            self.assertEqual(v.action, "On watch")

    def test_other_orders(self):
        from deck_watch import watch
        v = self.view
        model = FLEET[v.index].build(110)
        for key, pose in ((pygame.K_h, "hammer"), (pygame.K_l, "sound")):
            self.key(key)
            v.advance(7)
            self.assertIn(pose, {m.pose for m in watch(model, v.action, v.action_time)})
            v.draw(self.canvas)

    def test_tack_starts_with_crew_already_working_and_helm_responding(self):
        from deck_watch import HELM_OVER, TURN_END, TACK_TIME, helm_angle, watch, steer
        from unittest.mock import patch
        v = self.view
        with patch("audio.saved_volume", return_value=0):
            for i, ship in enumerate(FLEET[1:], 1):
                v.select(i)
                for wind, sign in (("Port", 1), ("Starboard", -1)):
                    v.command(wind)
                    self.key(pygame.K_k)
                    initial = v.yaw
                    v.advance(.05)
                    model = ship.build(v.wind_angle())
                    crew = list(watch(model, v.action, v.action_time))
                    angle = helm_angle(v.action, v.action_time, sign > 0)
                    steer(model, crew, v.action, angle, v.action_time)
                    self.assertGreater(sign*angle, 0)
                    self.assertNotEqual(v.yaw, initial)
                    self.assertFalse(any(m.pose == "walk" for m in crew))
                    self.assertTrue(any(m.pose == "heave" and m.lead is not None for m in crew))
                    self.assertEqual(sum(m.pose == "call" for m in crew), 1)
                    self.assertTrue(v.trim().hauling)
                    v.advance(HELM_OVER-v.action_time)
                    self.assertEqual(helm_angle(v.action, v.action_time, sign > 0), sign*18)
                    self.key(pygame.K_SPACE)
                    v.advance(1)
                    self.assertAlmostEqual(v.action_time, HELM_OVER)
                    self.key(pygame.K_SPACE)
                    v.advance(TURN_END/2-HELM_OVER)
                    self.assertAlmostEqual((v.yaw-initial) % 360, (-sign*70) % 360)
                    self.assertTrue(v.trim().luffing)
                    self.assertEqual(v.trim().heel, 0)
                    with ships.trimmed(v.trim()):
                        model = ship.build(-180)
                    crew = list(watch(model, v.action, v.action_time))
                    self.assertTrue(any(m.pose == "heave" and m.lead is not None for m in crew), ship.key)
                    v.draw_ship(self.canvas)
                    v.advance(TACK_TIME-v.action_time)
                    self.assertEqual(v.action, "On watch")
                    self.assertAlmostEqual((v.yaw-initial) % 360, (-sign*140) % 360)
                    self.assertEqual(v.wind, "Starboard" if sign > 0 else "Port")
                    self.assertEqual(v.zoom, 1)


    def test_combined_muster_keeps_the_same_climbers_and_deck_watch(self):
        from deck_watch import CALL, MUSTER, muster_watch
        for ship in FLEET[1:]:
            with ships.trimmed(ships.Trim(hauling=True)):
                model = ship.build(110)
            rigs = list(work_rigs(model))
            opening = list(muster_watch(model, CALL/2, rigs))
            self.assertEqual(sum(m.pose == "call" for m in opening), 1)
            self.assertFalse(any(m.grip or m.lead for m in opening))
            rush = list(muster_watch(model, MUSTER-.5, rigs))
            self.assertEqual(len(rush), len(opening)+len(rigs))
            self.assertTrue(all(m.pose == "walk" for m in rush[-len(rigs):]))
            for t, pose in ((2, "climb"), (AT_YARD+1, "tie"), (REEF_TIME-2, "climb")):
                crew = list(muster_watch(model, MUSTER+t, rigs))
                self.assertEqual([(m.coat, m.hood) for m in crew], [(m.coat, m.hood) for m in rush])
                self.assertEqual(sum(m.pose == pose for m in crew), len(rigs), ship.key)
                self.assertTrue(any(m.lead is not None for m in crew), ship.key)

    def test_all_hands_reefs_only_once_the_crew_are_aloft(self):
        from deck_watch import MUSTER
        from unittest.mock import patch
        v = self.view
        with patch("audio.saved_volume", return_value=0):
            self.key(pygame.K_q)
            self.assertEqual(v.target, 1)
            v.advance(.75)
            self.key(pygame.K_2)
            self.assertEqual((v.action, v.action_time, v.target), ("All hands", .75, 2))
            v.advance(MUSTER + AT_YARD - .75)
            self.assertEqual(v.spread, 1)
            self.assertEqual(v.zoom, 1)
            v.advance((TIED-AT_YARD)/2)
            self.assertAlmostEqual(v.spread, .75)
            v.draw_ship(self.canvas)
            v.advance(MUSTER + REEF_TIME - v.action_time)
            self.assertEqual((v.spread, v.action), (.5, "On watch"))
            self.key(pygame.K_q)
            v.advance(MUSTER + REEF_TIME)
            self.assertEqual(v.spread, .25)
            self.key(pygame.K_q)
            self.assertIsNone(v.reef_from)
