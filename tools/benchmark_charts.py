"""Graphs of benchmark runs (python main.py --benchmark), as SVG files.

Before and after a change, for the changelog:

    python tools/benchmark_charts.py docs/benchmarks/0.11

The folder holds the per-frame CSV files that `python main.py --benchmark` writes, named
before-<setup>.csv and after-<setup>.csv (for instance before-headless.csv, after-window-2560.csv).
Two graphs are written beside them:

    draw-tail.svg    the slowest tenth of frames, before and after, for each setup: how long the game
                     took to draw them, against the 60 Hz frame budget
    over-budget.svg  for each setup, the share of frames whose drawing overran the budget, and the
                     slowest frame, before and after

Two runs side by side, such as two machines (each run's .txt report, beside its .csv, gives its screen's
refresh rate and so its frame budget):

    python tools/benchmark_charts.py --compare mine.csv friends.csv --names Mine "A friend's" --out docs/benchmarks/machines

    compare-tail.svg      the frames from the median to the worst, the slowest spread out
    compare-timeline.svg  each run's draw time frame by frame, with the close view and whole chart marked

Only the standard library is used, so it runs wherever the game does. The graphs follow the system
light or dark theme.
"""
import argparse
import csv
import math
import re
import sys
from pathlib import Path

BUDGET = 1000 / 60
SETTLE = 30  # the first frames settle in, as in the report
SETUPS = {"headless": "Headless", "window-2560": "Window, 2560 × 1440", "window-1920": "Window, 1920 × 1080"}
FONT = 'system-ui, -apple-system, "Segoe UI", sans-serif'

# One hue in two shades: the old version recedes, the new one stands out. Checked with the dataviz
# palette validator (ordinal, both themes).
STYLE = """
  .surface { fill: #fcfcfb; }
  .title { fill: #0b0b0b; font-size: 17px; font-weight: 600; }
  .subtitle, .label { fill: #52514e; font-size: 13px; }
  .value { fill: #0b0b0b; font-size: 12px; font-variant-numeric: tabular-nums; }
  .tick { fill: #898781; font-size: 12px; font-variant-numeric: tabular-nums; }
  .grid { stroke: #e1e0d9; stroke-width: 1; }
  .axis { stroke: #c3c2b7; stroke-width: 1; }
  .budget { stroke: #52514e; stroke-width: 1.5; stroke-dasharray: 5 4; }
  .before { stroke: #86b6ef; fill: none; }
  .after { stroke: #184f95; fill: none; }
  .dot.before { fill: #86b6ef; }
  .dot.after { fill: #184f95; }
  .run1 { stroke: #2a78d6; fill: none; }
  .run2 { stroke: #eb6834; fill: none; }
  .band { fill: #e1e0d9; opacity: 0.5; }
  .dot { stroke: #fcfcfb; }
  .link { stroke: #c3c2b7; stroke-width: 2; }
  @media (prefers-color-scheme: dark) {
    .surface { fill: #1a1a19; }
    .title, .value { fill: #f0efec; }
    .subtitle, .label { fill: #c3c2b7; }
    .grid { stroke: #2c2c2a; }
    .axis, .link { stroke: #383835; }
    .budget { stroke: #c3c2b7; }
    .before { stroke: #1c5cab; }
    .after { stroke: #86b6ef; }
    .dot.before { fill: #1c5cab; }
    .dot.after { fill: #86b6ef; }
    .run1 { stroke: #3987e5; }
    .run2 { stroke: #d95926; }
    .band { fill: #2c2c2a; opacity: 0.9; }
    .dot { stroke: #1a1a19; }
  }
"""


def frames(path):
    """Each frame's draw time in milliseconds, after the first frames settle in."""
    with open(path, newline="") as file:
        return [float(row["draw_ms"]) for row in csv.DictReader(file)][SETTLE:]


def percentile(values, share):
    ordered = sorted(values)
    return ordered[min(len(ordered) - 1, int(len(ordered) * share))]


def nice_top(value, step):
    return step * math.ceil(value / step)


def svg(width, height, body, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {width} {height}" width="{width}" '
            f'height="{height}" role="img" aria-label="{label}" font-family=\'{FONT}\'>\n'
            f'<style>{STYLE}</style>\n<rect class="surface" width="{width}" height="{height}" rx="8"/>\n'
            + "\n".join(body) + "\n</svg>\n")


def text(x, y, words, kind, anchor="start", extra=""):
    return f'<text class="{kind}" x="{x:.1f}" y="{y:.1f}" text-anchor="{anchor}"{extra}>{words}</text>'


def legend(x, y, version_before, version_after):
    """The two versions' swatches, left to right."""
    body, at = [], x
    for kind, name in (("before", version_before), ("after", version_after)):
        body.append(f'<line class="{kind}" x1="{at}" y1="{y - 4}" x2="{at + 18}" y2="{y - 4}" stroke-width="3" '
                    'stroke-linecap="round"/>')
        body.append(text(at + 24, y, name, "label"))
        at += 24 + 8 * len(name) + 24
    return body


def draw_tail(data, versions, out):
    """Small multiples, one per setup: draw time across the slowest tenth of frames (p90 to max)."""
    panel_w, panel_h, gap, left, top = 300, 260, 48, 56, 122
    width = left + len(data) * panel_w + (len(data) - 1) * gap + 44
    height = top + panel_h + 56
    peak = max(max(values) for pair in data.values() for values in pair)
    y_top = nice_top(peak, 20)
    body = [text(24, 34, "The slowest frames, before and after", "title"),
            text(24, 56, f"Time to draw each frame (ms) across the slowest tenth, from the 90th percentile to "
                         f"the worst. Dashed: the 60 Hz budget, {BUDGET:.1f} ms.", "subtitle")]
    body += legend(24, 84, *versions)
    to_y = lambda ms: top + panel_h * (1 - ms / y_top)
    for index, (setup, (before, after)) in enumerate(data.items()):
        x0 = left + index * (panel_w + gap)
        to_x = lambda share: x0 + panel_w * (share - 0.9) / 0.1
        body.append(text(x0, top - 10, SETUPS.get(setup, setup), "label", extra=' font-weight="600"'))
        for ms in range(0, int(y_top) + 1, 20):
            body.append(f'<line class="grid" x1="{x0}" y1="{to_y(ms):.1f}" x2="{x0 + panel_w}" y2="{to_y(ms):.1f}"/>')
            if index == 0:
                body.append(text(x0 - 8, to_y(ms) + 4, ms, "tick", "end"))
        body.append(f'<line class="axis" x1="{x0}" y1="{to_y(0):.1f}" x2="{x0 + panel_w}" y2="{to_y(0):.1f}"/>')
        for share, name in ((0.9, "p90"), (0.95, "p95"), (0.99, "p99"), (1.0, "max")):
            body.append(text(to_x(share), top + panel_h + 18, name, "tick", "middle"))
        body.append(f'<line class="budget" x1="{x0}" y1="{to_y(BUDGET):.1f}" x2="{x0 + panel_w}" '
                    f'y2="{to_y(BUDGET):.1f}"/>')
        for kind, values in (("before", before), ("after", after)):
            ordered = sorted(values)
            start = int(len(ordered) * 0.9)
            points = [(to_x(0.9 + 0.1 * (i - start) / max(1, len(ordered) - 1 - start)), to_y(ms))
                      for i, ms in enumerate(ordered[start:], start)]
            path = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
            name = versions[0] if kind == "before" else versions[1]
            body.append(f'<polyline class="{kind}" fill="none" stroke-width="2" stroke-linejoin="round" '
                        f'points="{path}"><title>{name}, {SETUPS.get(setup, setup)}: p90 '
                        f'{percentile(values, 0.9):.1f} ms, p99 {percentile(values, 0.99):.1f} ms, worst '
                        f'{max(values):.1f} ms</title></polyline>')
            # Label the worst frame: where the two versions part most.
            x, y = points[-1]
            body.append(text(x + 6, y + 4, f"{max(values):.0f}", "value"))
        if index == 0:
            body.append(text(x0 + 4, to_y(BUDGET) - 6, "budget", "tick"))
    body.append(text(left, height - 14, "Percentile of frames, by draw time", "label"))
    (out / "draw-tail.svg").write_text(svg(width, height, body, "Draw time of the slowest tenth of frames, "
                                                                "before and after, for each setup"))


def over_budget(data, versions, out):
    """Two dumbbell panels: share of frames over budget, and the slowest frame, per setup."""
    measures = (("Frames that overran the budget (%)", lambda v: 100 * sum(ms > BUDGET for ms in v) / len(v), "%", 1),
                ("Slowest frame (ms)", max, " ms", 0))
    panel_w, row_h, gap, left, top = 340, 46, 60, 190, 128
    width = left + len(measures) * panel_w + gap + 40
    height = top + row_h * len(data) + 40
    body = [text(24, 34, "Fewer frames over budget, and shorter stalls", "title"),
            text(24, 56, f"Drawing measured per frame against the 60 Hz budget of {BUDGET:.1f} ms; each row "
                         "moves from the old version to the new.", "subtitle")]
    body += legend(24, 84, *versions)
    for column, (name, measure, unit, places) in enumerate(measures):
        x0 = left + column * (panel_w + gap)
        values = {setup: (measure(before), measure(after)) for setup, (before, after) in data.items()}
        step = 2 if unit == "%" else 20
        top_value = nice_top(max(max(pair) for pair in values.values()) * 1.08, step)
        to_x = lambda value: x0 + panel_w * value / top_value
        body.append(text(x0, top - 12, name, "label", extra=' font-weight="600"'))
        bottom = top + row_h * len(data)
        tick = step * max(1, round(top_value / step / 5))
        for value in range(0, int(top_value) + 1, int(tick)):
            body.append(f'<line class="grid" x1="{to_x(value):.1f}" y1="{top}" x2="{to_x(value):.1f}" y2="{bottom}"/>')
            body.append(text(to_x(value), bottom + 18, value, "tick", "middle"))
        for row, (setup, (old, new)) in enumerate(values.items()):
            y = top + row_h * (row + 0.5)
            if column == 0:
                body.append(text(24, y + 4, SETUPS.get(setup, setup), "label"))
            body.append(f'<line class="link" x1="{to_x(old):.1f}" y1="{y}" x2="{to_x(new):.1f}" y2="{y}"/>')
            for kind, value, version in (("before", old, versions[0]), ("after", new, versions[1])):
                body.append(f'<circle class="dot {kind}" cx="{to_x(value):.1f}" cy="{y}" r="6" stroke-width="2">'
                            f'<title>{version}, {SETUPS.get(setup, setup)}: {value:.{places}f}{unit}</title></circle>')
            label_old = text(to_x(old) + 12, y + 4, f"{old:.{places}f}{unit}", "value")
            label_new = text(to_x(new) - 12, y + 4, f"{new:.{places}f}{unit}", "value", "end")
            body += [label_old, label_new]
    (out / "over-budget.svg").write_text(svg(width, height, body, "Share of frames over budget and slowest "
                                                                  "frame, before and after, for each setup"))


# ---------------------------------------------------------------- two runs side by side

class Run:
    """One benchmark run: each frame's view and draw time once the game has settled, and the refresh rate
    of the screen it ran on, read from the report beside the CSV (60 Hz when there is none)."""

    def __init__(self, path, name):
        with open(path, newline="") as file:
            rows = list(csv.DictReader(file))[SETTLE:]
        self.name = name
        self.views = [row["view"] for row in rows]
        self.draws = [float(row["draw_ms"]) for row in rows]
        report = Path(path).with_suffix(".txt")
        found = re.search(r"target (\d+) Hz", report.read_text()) if report.exists() else None
        self.refresh = int(found.group(1)) if found else 60

    @property
    def budget(self):
        return 1000 / self.refresh

    def stats(self):
        return (f"median {percentile(self.draws, 0.5):.1f}, p99 {percentile(self.draws, 0.99):.1f}, "
                f"worst {max(self.draws):.1f} ms")


def legend_runs(x, y, runs):
    body, at = [], x
    for index, run in enumerate(runs, 1):
        name = f"{run.name} ({run.refresh} Hz)"
        body.append(f'<line class="run{index}" x1="{at}" y1="{y - 4}" x2="{at + 18}" y2="{y - 4}" stroke-width="3" '
                    'stroke-linecap="round"/>')
        body.append(text(at + 24, y, name, "label"))
        at += 24 + 8 * len(name) + 28
    return body


def budget_lines(runs, x0, x1, to_y, label_left=False):
    """Each screen's frame budget, dashed and named at the right; one line when the screens agree."""
    body, seen = [], set()
    for run in sorted(runs, key=lambda run: run.refresh):
        if run.refresh in seen:
            continue
        seen.add(run.refresh)
        y = to_y(run.budget)
        body.append(f'<line class="budget" x1="{x0}" y1="{y:.1f}" x2="{x1}" y2="{y:.1f}"/>')
        words = f"{run.refresh} Hz budget, {run.budget:.1f} ms"
        body.append(text(x0 + 6, y - 6, words, "tick") if label_left else text(x1 - 4, y - 6, words, "tick", "end"))
    return body


def compare_tail(runs, out):
    """The draw time of every frame from the median to the worst. The axis spreads the tail out: each step
    to the right is ten times rarer (p90, p99, p99.9), which is where stutters live."""
    width, height, left, top, plot_w, plot_h = 1100, 520, 64, 110, 900, 330
    spread = lambda share: -math.log10(1 - share)
    end = max(math.log10(len(run.draws)) for run in runs)
    to_x = lambda share: left + plot_w * (spread(share) - spread(0.5)) / (end - spread(0.5))
    y_top = nice_top(max(max(run.draws) for run in runs), 10)
    to_y = lambda ms: top + plot_h * (1 - ms / y_top)
    body = [text(24, 34, "Slow frames on each machine", "title"),
            text(24, 56, "Time to draw each frame (ms), from the median frame to the worst; each step right is ten "
                         "times rarer. Dashed: each screen's frame budget.", "subtitle")]
    body += legend_runs(24, 84, runs)
    step = 10 if y_top <= 80 else 20
    for ms in range(0, int(y_top) + 1, step):
        body.append(f'<line class="grid" x1="{left}" y1="{to_y(ms):.1f}" x2="{left + plot_w}" y2="{to_y(ms):.1f}"/>')
        body.append(text(left - 8, to_y(ms) + 4, ms, "tick", "end"))
    body.append(f'<line class="axis" x1="{left}" y1="{to_y(0):.1f}" x2="{left + plot_w}" y2="{to_y(0):.1f}"/>')
    ticks = [(0.5, "p50"), (0.9, "p90"), (0.99, "p99"), (0.999, "p99.9")]
    for share, name in ticks:
        if spread(share) < end - 0.08:
            body.append(text(to_x(share), top + plot_h + 18, name, "tick", "middle"))
    body.append(text(left + plot_w, top + plot_h + 18, "worst", "tick", "middle"))
    body += budget_lines(runs, left, left + plot_w, to_y, label_left=True)
    for index, run in enumerate(runs, 1):
        ordered = sorted(run.draws)
        count = len(ordered)
        points = [(left + plot_w * (math.log10(count / (count - i)) - spread(0.5)) / (end - spread(0.5)), to_y(ms))
                  for i, ms in enumerate(ordered) if i >= count // 2]
        path = " ".join(f"{x:.1f},{y:.1f}" for x, y in points)
        body.append(f'<polyline class="run{index}" stroke-width="2" stroke-linejoin="round" points="{path}">'
                    f'<title>{run.name}: {run.stats()}</title></polyline>')
        x, y = points[-1]
        body.append(text(x + 8, y + 4, f"{max(run.draws):.0f}", "value"))
    body.append(text(left, height - 18, "Share of frames at least this fast", "label"))
    (out / "compare-tail.svg").write_text(svg(width, height, body, "Draw time from the median frame to the "
                                                                   "worst, on each machine"))


def compare_timeline(runs, out):
    """Each run frame by frame, one panel each on a shared scale, with the script's views marked."""
    width, left, top, plot_w, plot_h, gap = 1100, 64, 112, 990, 190, 74
    height = top + len(runs) * (plot_h + gap) + 4
    y_top = nice_top(max(max(run.draws) for run in runs), 10)
    body = [text(24, 34, "Frame by frame through the benchmark voyage", "title"),
            text(24, 56, "Time to draw each frame (ms). Shaded: the stretches in the close view and on the whole "
                         "chart. Dashed: the screen's frame budget.", "subtitle")]
    body += legend_runs(24, 84, runs)
    for index, run in enumerate(runs, 1):
        y0 = top + (index - 1) * (plot_h + gap) + 26
        to_y = lambda ms: y0 + plot_h * (1 - min(ms, y_top) / y_top)
        to_x = lambda frame: left + plot_w * frame / max(1, len(run.draws) - 1)
        body.append(text(left, y0 - 12, f"{run.name}, {run.refresh} Hz: {run.stats()}", "label",
                         extra=' font-weight="600"'))
        start = 0
        for frame in range(1, len(run.views) + 1):  # shade each stretch away from the plain chart
            if frame == len(run.views) or run.views[frame] != run.views[start]:
                if run.views[start] != "chart":
                    x0, x1 = to_x(start), to_x(frame - 1)
                    body.append(f'<rect class="band" x="{x0:.1f}" y="{y0}" width="{x1 - x0:.1f}" height="{plot_h}"/>')
                    body.append(text((x0 + x1) / 2, y0 + 14, run.views[start], "tick", "middle"))
                start = frame
        step = 10 if y_top <= 80 else 20
        for ms in range(0, int(y_top) + 1, step):
            body.append(f'<line class="grid" x1="{left}" y1="{to_y(ms):.1f}" x2="{left + plot_w}" y2="{to_y(ms):.1f}"/>')
            body.append(text(left - 8, to_y(ms) + 4, ms, "tick", "end"))
        body.append(f'<line class="axis" x1="{left}" y1="{to_y(0):.1f}" x2="{left + plot_w}" y2="{to_y(0):.1f}"/>')
        body += budget_lines([run], left, left + plot_w, to_y)
        path = " ".join(f"{to_x(frame):.1f},{to_y(ms):.1f}" for frame, ms in enumerate(run.draws))
        body.append(f'<polyline class="run{index}" stroke-width="1.5" stroke-linejoin="round" points="{path}">'
                    f'<title>{run.name}: {run.stats()}</title></polyline>')
    body.append(text(left, height - 10, "Frames, start to finish (about half a minute)", "label"))
    (out / "compare-timeline.svg").write_text(svg(width, height + 14, body, "Draw time frame by frame on each "
                                                                            "machine"))


def compare(paths, names, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    runs = [Run(path, name) for path, name in zip(paths, names)]
    compare_tail(runs, out)
    compare_timeline(runs, out)
    print(f"Wrote {out / 'compare-tail.svg'} and {out / 'compare-timeline.svg'}")


def main(folder, versions=None):
    out = Path(folder)
    data = {}
    for setup in SETUPS:
        before, after = out / f"before-{setup}.csv", out / f"after-{setup}.csv"
        if before.exists() and after.exists():
            data[setup] = frames(before), frames(after)
    if not data:
        sys.exit(f"No before-*.csv and after-*.csv pairs in {out}")
    if versions is None:
        from_version = out.name  # docs/benchmarks/0.11 compares 0.10 with 0.11
        major, minor = from_version.split(".")
        versions = (f"{major}.{int(minor) - 1:02d}", from_version)
    draw_tail(data, versions, out)
    over_budget(data, versions, out)
    print(f"Wrote {out / 'draw-tail.svg'} and {out / 'over-budget.svg'}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Graphs of benchmark runs, as SVG files.")
    parser.add_argument("folder", nargs="?", default="docs/benchmarks/0.11",
                        help="a folder of before-*.csv and after-*.csv runs, to graph before against after")
    parser.add_argument("--compare", nargs=2, metavar="CSV", help="two runs to graph side by side instead")
    parser.add_argument("--names", nargs=2, default=("First", "Second"), help="what to call the two runs")
    parser.add_argument("--out", default=".", help="where to write the comparison's graphs")
    options = parser.parse_args()
    if options.compare:
        compare(options.compare, options.names, options.out)
    else:
        main(options.folder)
