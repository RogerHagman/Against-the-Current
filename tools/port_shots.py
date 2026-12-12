"""Screenshots of a traced 4x sea: the ship parked off each port and at the launch point, as the game draws it.

    python tools/port_shots.py <sea> <folder>

Runs the real game headless on the 4x test (its own saves and a fresh paint cache), so the pictures are
what a player would see. One PNG per port, named for it, plus launch.png.
"""
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
os.environ["AGAINST_THE_CURRENT_TEST_4X"] = "1"
os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
os.environ.setdefault("AGAINST_THE_CURRENT_CACHE", tempfile.mkdtemp(prefix="atc-shots-cache-"))
os.environ["AGAINST_THE_CURRENT_SAVES"] = tempfile.mkdtemp(prefix="atc-shots-saves-")
sys.path.insert(0, str(ROOT))

import pygame  # noqa: E402
from pygame import Vector2  # noqa: E402

import benchmark  # noqa: E402
import main as game  # noqa: E402
import seas  # noqa: E402
from vessels import COG  # noqa: E402

HOLD = 40  # frames at each spot, so the blocks around it are painted before the picture


class Shots(benchmark.Autopilot):
    def __init__(self, sea, folder):
        self.spots = []
        self.folder = folder
        self.target = sea
        super().__init__(10_000, headless=True)

    def begin(self, voyage):
        voyage.vessel, voyage.crew, voyage.anchored = COG, 10, False
        self.spots = [(port.name, Vector2(port.x, port.y)) for port in voyage.chart.ports]
        self.spots.append(("launch", Vector2(voyage.chart.spawn)))
        self.frames = len(self.spots) * HOLD + 2
        self.voyage = voyage

    def frame(self, voyage, events):
        events = super().frame(voyage, events)
        spot, step = divmod(self.count, HOLD)
        if spot < len(self.spots):
            name, place = self.spots[spot]
            voyage.position = Vector2(place)
            voyage.heading = 90
            if step == HOLD - 1:
                pygame.image.save(pygame.display.get_surface(), str(self.folder / f"{name.replace(' ', '-')}.png"))
        return events

    def view(self, frame):
        return "parked"


def run(key, folder):
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    sea = next(sea for sea in seas.SEAS if sea.key == key)
    shots = Shots(sea, folder)
    game.main(sea, autopilot=shots)
    taken = sorted(path.name for path in folder.glob("*.png"))
    print(f"{key}: {len(taken)} screenshots in {folder}: {', '.join(taken)}")


if __name__ == "__main__":
    run(sys.argv[1], sys.argv[2])
