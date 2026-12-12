"""Copy your 1x voyage into a save slot of the 4x test.

    .venv/bin/python tools/import_1x_save.py [--from FILE] [--slot N]

Reads the 1x autosave (or --from FILE) and writes it into the first empty 4x slot (or --slot N, which must
be empty), so the voyage goes on at 4x where it was. The 1x save is only read, never changed, and a 4x slot
that holds a voyage is never written over.

Saves keep their places in degrees (save.py, FORMAT 2), so the move is mostly the game's own load and save:
first on the 1x charts, which also brings an older save that kept tiles into degrees, then on the 4x charts.
What the finer 4x coast can leave on land is put right: a ship at sea that lands ashore is moved to the
nearest open water, a docked one is put at her port's pier, and a merchant left ashore goes back to her
port and picks a fresh voyage.
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def phase_1x(source, out):
    """On the 1x charts: load the voyage and save it again, so every place is in degrees."""
    sys.path.insert(0, str(ROOT))
    import save
    saved = save.load(source)
    data = save.snapshot(saved.voyage, saved.home, saved.traffics, saved.log, save.read(source).get("name"))
    Path(out).write_text(json.dumps(data), encoding="utf-8")


def nearest_water(chart, position, reach=40):
    """The open water nearest a point, searched in rings of half a tile, or None."""
    from pygame import Vector2
    if chart.is_navigable(position):
        return position
    for ring in range(1, reach * 2 + 1):
        step = ring / 2
        best = None
        for index in range(ring * 8):
            point = position + Vector2(step, 0).rotate(index * 360 / (ring * 8))
            if chart.is_navigable(point):
                distance = point.distance_squared_to(position)
                if best is None or distance < best[0]:
                    best = (distance, point)
        if best:
            return best[1]
    return None


def phase_4x(data_file, slot, name):
    """On the 4x charts: take the voyage up, put right what the finer coast left ashore, save into the slot."""
    from collections import deque
    sys.path.insert(0, str(ROOT))
    import save
    from pygame import Vector2
    from sailing import chart_for
    data = json.loads(Path(data_file).read_text(encoding="utf-8"))
    saved = save.restore(data)
    state, notes = saved.voyage, []
    if state.docked is not None:
        state.position = Vector2(state.docked.position)
    elif not state.chart.is_navigable(state.position):
        water = nearest_water(state.chart, state.position)
        if water is None:
            raise save.SaveError("Her place at sea is ashore on the 4x chart, with no open water near.")
        notes.append(f"moved {state.position.distance_to(water):.1f} tiles off the 4x coast")
        state.position = water
    if state.course is not None and not state.chart.is_navigable(state.course):
        state.clear_course(None)
        notes.append("her course was ashore at 4x, so it was cleared")
    moved = 0
    for key, traffic in saved.traffics.items():
        chart = chart_for(save.SEA[key])
        for ship in traffic.ships:
            if not chart.is_navigable(ship.position) or any(
                    not chart.is_navigable(point) for point in ship.waypoints):
                ship.position = Vector2(ship.port.position)
                ship.destination, ship.waypoints = None, deque()
                moved += 1
    if moved:
        notes.append(f"{moved} merchant(s) sent back to port")
    target = save.slot_path(slot)
    save.save(state, saved.home, saved.traffics, saved.log, where=target, name=name)
    print(f"Saved into 4x slot {slot}: {target}")
    print(save.summary_of(state))
    for note in notes:
        print(" -", note)


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--from", dest="source", help="the 1x save to copy (default: your 1x autosave)")
    parser.add_argument("--slot", type=int, help="the empty 4x slot to fill (default: the first empty one)")
    parser.add_argument("--phase", choices=("1x", "4x"), help=argparse.SUPPRESS)
    parser.add_argument("--data", help=argparse.SUPPRESS)
    parser.add_argument("--name", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.phase == "1x":
        return phase_1x(args.source, args.data)
    if args.phase == "4x":
        return phase_4x(args.data, args.slot, args.name)

    env = {key: value for key, value in os.environ.items() if key != "AGAINST_THE_CURRENT_TEST_4X"}
    env.setdefault("SDL_VIDEODRIVER", "dummy")
    sys.path.insert(0, str(ROOT))
    import save  # the 1x folder: this process never sets the 4x test
    source = Path(args.source) if args.source else save.path()
    if not source.exists():
        sys.exit(f"No 1x save at {source}")
    four = Path(env.get("AGAINST_THE_CURRENT_SAVES") or save.folder()) / "4x test"
    taken = {number for number in range(1, save.SLOTS + 1) if (four / f"slot {number}.json").exists()}
    slot = args.slot or next((number for number in range(1, save.SLOTS + 1) if number not in taken), None)
    if slot is None:
        sys.exit("Every 4x slot holds a voyage. Empty one first (nothing is written over).")
    if not 1 <= slot <= save.SLOTS:
        sys.exit(f"Slots run from 1 to {save.SLOTS}.")
    if slot in taken:
        sys.exit(f"4x slot {slot} already holds a voyage; pick an empty one (nothing is written over).")

    with tempfile.TemporaryDirectory() as scratch:
        data = Path(scratch) / "voyage.json"
        me = [sys.executable, str(Path(__file__).resolve())]
        subprocess.run(me + ["--phase", "1x", "--from", str(source), "--data", str(data)], env=env, check=True)
        name = json.loads(data.read_text(encoding="utf-8")).get("name") or "From the 1x voyage"
        env4 = dict(env, AGAINST_THE_CURRENT_TEST_4X="1", AGAINST_THE_CURRENT_SAVES=str(four))
        result = subprocess.run(me + ["--phase", "4x", "--data", str(data), "--slot", str(slot), "--name", name],
                                env=env4)
        if result.returncode:
            sys.exit(result.returncode)


if __name__ == "__main__":
    main()
