"""Graphs for a version's before-and-after benchmarks, as SVG files for the changelog.

    python tools/benchmark_charts.py docs/benchmarks/0.11

The folder holds the per-frame CSV files that `python main.py --benchmark` writes, named
before-<setup>.csv and after-<setup>.csv (for instance before-headless.csv, after-window-2560.csv).
Two graphs are written beside them:

    draw-tail.svg    the slowest tenth of frames, before and after, for each setup: how long the game
                     took to draw them, against the 60 Hz frame budget
    over-budget.svg  for each setup, the share of frames whose drawing overran the budget, and the
                     slowest frame, before and after

Only the standard library is used, so it runs wherever the game does. The graphs follow the system
light or dark theme.
"""
import csv
import math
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
    main(sys.argv[1] if len(sys.argv) > 1 else "docs/benchmarks/0.11")
