"""Headless play-throughs of the real main loop, driven by scripted key presses."""
import time
import unittest

import pygame

import main as game
import sailing
from vessels import SUNBUQ


def key(code, mod=0):
    return pygame.event.Event(pygame.KEYDOWN, key=code, mod=mod)


class Script:
    """Feeds the loop one frame's events at a time, records notices, and quits at the end."""

    def __init__(self, steps, start_port=0, coins=None, record=None):
        self.steps, self.frame, self.notices, self.voyage, self.times = steps, 0, [], None, []
        self.start_port, self.coins, self.record = start_port, coins, record
        self.real_get, self.real_voyage = pygame.event.get, game.Voyage

    def __enter__(self):
        script = self

        class Watched(self.real_voyage):
            def __init__(self, *args, **kwargs):
                super().__init__(*args, **kwargs)
                if script.start_port is not None:
                    self.position = self.chart.ports[script.start_port].position
                if script.coins is not None:
                    self.hold.coins = script.coins
                script.voyage = self

        def get(*args, **kwargs):
            self.frame += 1
            self.times.append(time.perf_counter())
            self.real_get()
            if self.voyage is not None and (not self.notices or self.notices[-1] != self.voyage.notice):
                self.notices.append(self.voyage.notice)
            if self.record:
                self.record(self)
            if self.frame > max(self.steps):
                return [pygame.event.Event(pygame.QUIT)]
            return self.steps.get(self.frame, [])

        game.Voyage = Watched
        pygame.event.get = get
        return self

    def __exit__(self, *exc):
        pygame.event.get, game.Voyage = self.real_get, self.real_voyage


class Play(unittest.TestCase):
    def test_sailing_reading_repairing_and_the_chart(self):
        steps = {5: [key(pygame.K_SPACE)], 30: [key(pygame.K_c)], 40: [key(pygame.K_c)], 60: [key(pygame.K_r)],
                 70: [key(pygame.K_m)], 80: [key(pygame.K_m)], 120: [key(pygame.K_F11)], 130: [key(pygame.K_F11)],
                 160: []}
        with Script(steps, start_port=None) as run:
            game.main()
        self.assertIn("Anchor raised.", run.notices)
        self.assertIn("Repeatedly reading the water adds fatigue.", run.notices)

    def test_a_day_in_port(self):
        steps = {
            5: [key(pygame.K_e)],  # dock: the port screen opens on the market
            10: [key(pygame.K_DOWN), key(pygame.K_DOWN), key(pygame.K_2)],  # salt, lots of 5
            12: [key(pygame.K_b)],
            16: [key(pygame.K_s, pygame.KMOD_SHIFT)],  # sell it all back
            20: [key(pygame.K_RIGHT)],  # the shipwright: the sunbuq is the first row
            22: [key(pygame.K_b)],
            26: [key(pygame.K_RIGHT), key(pygame.K_1)],  # the inn: sign on four
            28: [key(pygame.K_b)] * 4,
            32: [key(pygame.K_DOWN), key(pygame.K_b)],  # a round, and the gossip
            36: [key(pygame.K_RIGHT), key(pygame.K_3)],  # the counting house: deposit 1,000
            38: [key(pygame.K_b)],
            40: [key(pygame.K_DOWN), key(pygame.K_DOWN), key(pygame.K_1), key(pygame.K_b)],  # one share
            44: [key(pygame.K_e)],  # cast off
            46: [key(pygame.K_SPACE), key(pygame.K_DOWN)],  # a sailing ship: Down shortens sail
            60: [],
        }
        with Script(steps, coins=6000) as run:
            game.main()
        voyage = run.voyage
        text = "\n".join(run.notices)
        self.assertIn("Bought 5 units of salt", text)
        self.assertIn("Sold 5 units of salt", text)
        self.assertIs(voyage.vessel, SUNBUQ)
        self.assertEqual(voyage.crew, 4)
        self.assertIn("A sailor from", text)
        self.assertEqual(round(voyage.account.deposit), 1000)
        self.assertEqual(sum(voyage.account.shares.values()), 1)
        self.assertIsNone(voyage.docked)
        self.assertEqual(voyage.sail, 1)
        self.assertIn("Half sail.", text)

    def test_the_loop_keeps_pace(self):
        with Script({200: []}, start_port=None) as run:
            game.main()
        frames = sorted(b - a for a, b in zip(run.times[20:], run.times[21:]))
        # Generous, so a busy machine doesn't fail it: the median frame well inside 1/30 s.
        self.assertLess(frames[len(frames) // 2], 1 / 30)


if __name__ == "__main__":
    unittest.main()
