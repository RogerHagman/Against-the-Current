"""The chart table: the whole sea on a sheet of vellum, where you lay your course with the navigator's
instruments. They do the sums and you make the choices:

- the wind rose and its rhumb lines: a leg laid near one of the 32 winds runs true along it, named;
- the straightedge (1) lays the route's marks, showing each leg's wind, miles and hours as you draw it;
- the dividers (2) measure: click a point, and they read the miles and hours to wherever you point next;
- the toleta de marteloio works out the boards for a leg into the wind, drawn as a zigzag;
- dead reckoning: the ship's track pricked each hour, and a ring round her that widens the longer she is
  out of sight of a port, honestly showing how far the reckoning may be out (never moving the ship).

A route laid here and sailed in about the hours reckoned earns the navigator his due: the crew takes heart
and he learns from it. The chart opens for inspection. Take up the straightedge to lay marks.

The vellum is seamless across the seas (Roger): the seas the voyage has reached lie round the one she is in,
each at its true place by longitude and latitude, and the wheel and a drag go on across them. A route can run
on into the next sea; the helm follows it over the seam, and the marks are carried onto the new chart there.
Waters she has not reached stay blank vellum, with no marks laid on them.

All of it is drawn in code for now; the art Roger paints (art/chart-table-prompts.md) is to replace it.
"""
from math import atan2, cos, degrees, floor, radians, sin
from pathlib import Path

import pygame
from pygame import Vector2

import ui
from sailing import KNOTS_PER_TILE_PER_SECOND, MOST_MARKS
from terrain import TILE

WINDS = 32
SNAP = 4.0  # degrees: a leg this near a rhumb line is laid along it
PLAN_SPEED = 1.5  # times her full_way: the speed reckoned before she has sailed enough to know her own
SPEED_HOURS = 12  # the last hours of her track that her reckoned speed comes from
TRACK_HOURS = 240  # pricks kept on the chart
GLASS_HOURS = 0.5
GLASS_DOUBT = 0.5  # growth of the reckoning ring while the glass is kept
FIX_DISTANCE = 6.0  # tiles: a port this near is a fix, and the reckoning starts again
REWARD_SLACK = 1.25  # a route sailed in no more than this times the hours reckoned is well laid
REWARD_HEART = 6.0
REWARD_PRACTICE = 30.0
POINTS = ("N", "NbE", "NNE", "NEbN", "NE", "NEbE", "ENE", "EbN", "E", "EbS", "ESE", "SEbE", "SE", "SEbS", "SSE",
          "SbE", "S", "SbW", "SSW", "SWbS", "SW", "SWbW", "WSW", "WbS", "W", "WbN", "WNW", "NWbW", "NW", "NWbN",
          "NNW", "NbW")
WIND_NAMES = ("Tramontana", "Greco", "Levante", "Scirocco", "Ostro", "Libeccio", "Ponente", "Maestro")
BLACK_WIND, GREEN_WIND, RED_WIND = (40, 30, 24), (56, 104, 62), (150, 42, 30)
VELLUM, VELLUM_EDGE = (232, 214, 172), (190, 160, 112)
TOOLS = (("rule", "Straightedge", "1", "lay a course"), ("dividers", "Dividers", "2", "measure"))
ART = Path(__file__).resolve().parent / "assets"
ART_SIZE = (1600, 1000)  # Roger's paintings: the table and the cabins
VIEWPORT = pygame.Rect(336, 166, 890, 664)  # the vellum on the table, where the chart is drawn
RESTS = {"rule": pygame.Rect(360, 900, 520, 70), "dividers": pygame.Rect(960, 895, 300, 80),
         "glass": pygame.Rect(1300, 865, 170, 110)}  # on the table's edge
CABINS = ("01-working-skippers-cabin", "02-established-captains-cabin", "03-prosperous-masters-cabin",
          "04-grand-flagship-cabin")
CABIN_TABLE = ((0.273, 0.414), (0.726, 0.414), (0.793, 0.746), (0.204, 0.746))  # the table, as parts of the picture
DESKS = ("03-storm-watch", "02-northern-daylight", "01-candle-watch", "04-merchant-master")  # plainest to finest
NO_CHART_TABLE = set()  # ships with only the chart in hand (none now: Roger gave the raft its own rough views)
OPEN_BOATS = {"raft", "faering", "pescareza", "sunbuq"}  # no cabin: the instruments come out on the chart aboard
OPEN_BOAT_DESK = "open_boat_chart/open-boat-chart-board.jpg"  # the vellum across a thwart, shared by the open boats
OPEN_BOAT_VIEWS = {  # each open boat's own view from the stern, and her chart board in it, as parts of the picture
    "faering": ((0.365, 0.602), (0.631, 0.602), (0.658, 0.779), (0.338, 0.779)),
    "pescareza": ((0.386, 0.579), (0.613, 0.579), (0.65, 0.744), (0.35, 0.744)),
    "sunbuq": ((0.391, 0.627), (0.594, 0.627), (0.628, 0.779), (0.357, 0.779)),
    "raft": ((0.353, 0.665), (0.636, 0.668), (0.666, 0.784), (0.332, 0.784)),
}
STAND_INS = {"open_boat_chart/raft.jpg": "open_boat_chart/faering.jpg",  # until Roger's raft paintings
             "open_boat_chart/raft-chart-board.jpg": OPEN_BOAT_DESK}
# Clickable objects as fractions of the fitted painting. Test props before the
# broad table outline, since the ledger and quill lie on the table itself.
CABIN_OBJECTS = {
    "ledger": (.665, .412, .103, .188),
    "Log": (.235, .548, .093, .204),
    "bunk": (.046, .344, .184, .242),
    "chest": (.792, .456, .176, .257),
    "attire": (.849, .116, .118, .34),
    "deck": (.45, .146, .128, .155),
    "rations": (.094, .105, .135, .117),
}
BOAT_OBJECTS = {
    "faering": {"hold": (.389, .424, .221, .117)},
    "pescareza": {"rations": (.523, .335, .082, .156), "hold": (.611, .364, .14, .18)},
    "sunbuq": {"rations": (.135, .518, .096, .172)},
    "raft": {"hold": (.617, .416, .134, .131)},
}
OBJECT_LABELS = {"table": "Open the map  ·  M", "ledger": "Captain’s ledger  ·  L",
                 "Log": "Ship’s log", "hold": "Cargo hold  ·  H",
                 "rations": "Rations  ·  P", "deck": "Return to {destination}  ·  I"}

CABIN_PREVIEWS = {"bunk": "Time compression", "chest": "Special items", "attire": "Personal attire"}


def cabin_preview(action, voyage):
    """Describe planned cabin features without changing the voyage."""
    if action == "bunk":
        mate = voyage.officer("first mate")
        if mate is None:
            return "Requires a first mate. Hire one at the inn."
        return f"First mate {mate.name} will take the watch while you rest."
    if action == "chest":
        return "Keep swords and other personal belongings here."
    if action == "attire":
        return "Choose what the captain wears."


TIER_PRICES = (5000, 10000, 15000)  # a ship dearer than each of these has the next finer cabin
DIVIDER_TIPS, DIVIDER_HINGE = ((0, 418), (236, 418)), (118, 20)  # in dividers-open.png
MOST_DIVIDER_SPREAD = 2.5  # the farthest the dividers' artwork opens, as times its painted span
MOST_ZOOM = 4.0  # the wheel brings the chart up to this many times nearer than the whole sea
PORT_PICK = 18  # canvas pixels: a click this near a port lays the mark on its approach, to dock on arriving
BOUND = (176, 120, 30)  # the gold of a port the route is bound for
UNCHARTED_WATER, UNCHARTED_LAND = (196, 202, 188), (204, 182, 136)  # a reached sea not painted this session
ZOOM_STEP = 1.25  # each notch of the wheel
LEDGER_SPOT = (0.825, 0.11, 0.165, 0.40)  # the book (or roll) at the top right of each painted desk, as parts of it
OPEN_BOAT_LEDGER = (0.825, 0.18, 0.13, 0.27)  # the bundle on the open boats' chart board
_ART = {}


def art(name):
    """A painting or instrument, loaded the first time it is drawn."""
    if name not in _ART:
        path = ART / name
        if not path.exists() and name in STAND_INS:
            path = ART / STAND_INS[name]
        image = pygame.image.load(str(path))
        _ART[name] = image.convert_alpha() if name.endswith(".png") else image.convert()
    return _ART[name]


def cabin_tier(vessel):
    """Which of the four cabins a decked ship has, by what she cost."""
    return sum(vessel.price > price for price in TIER_PRICES)


def cabin_picture(vessel):
    """The painting I opens for her: an open boat's own view, else her tier's cabin."""
    if open_boat(vessel):
        return f"open_boat_chart/{vessel.key}.jpg"
    return f"cabins/{CABINS[cabin_tier(vessel)]}.jpg"


def open_boat(vessel):
    return vessel.key in OPEN_BOATS


def raft(vessel):
    return vessel.key in NO_CHART_TABLE


def draw_harbour_flag(canvas, at, fonts, words, faint=False):
    """A port picked as the route's end: a gold ring round it and a pennant on a staff, with a slip of words.
    The same mark on the chart table and on the chart at sea, so it reads at a glance."""
    at = Vector2(at)
    gold = ui.INK_FAINT if faint else BOUND
    pygame.draw.circle(canvas, ui.INK, at, 17, 3)
    pygame.draw.circle(canvas, gold, at, 14, 4)
    top = at + Vector2(0, -44)
    pygame.draw.line(canvas, ui.INK, at + Vector2(0, -14), top, 3)
    pygame.draw.polygon(canvas, ui.INK, [top + Vector2(-1, -2), top + Vector2(26, 7), top + Vector2(-1, 16)])
    pygame.draw.polygon(canvas, gold, [top + Vector2(2, 1), top + Vector2(20, 7), top + Vector2(2, 13)])
    if fonts is not None and words:
        label = fonts["small"].render(words, True, ui.INK)
        box = label.get_rect(midbottom=top + Vector2(12, -12))  # above the pennant, clear of the legs' labels
        pygame.draw.rect(canvas, VELLUM, box.inflate(12, 6), border_radius=3)
        pygame.draw.rect(canvas, gold, box.inflate(12, 6), 2, border_radius=3)
        canvas.blit(label, box)


_UNCHARTED = {}


def uncharted(chart):
    """A reached sea whose painting isn't at hand this session: its land and water from the chart itself,
    plainly, one pixel a tile, until the painting is made."""
    if chart.sea.key not in _UNCHARTED:
        import numpy
        land = chart.land()
        colours = numpy.where(land[..., None], numpy.array(UNCHARTED_LAND), numpy.array(UNCHARTED_WATER))
        _UNCHARTED[chart.sea.key] = pygame.surfarray.make_surface(colours.transpose(1, 0, 2).astype("uint8"))
    return _UNCHARTED[chart.sea.key]


def fitted(rect, size=ART_SIZE):
    """A painting's place in a rect: as large as fits, centred."""
    scale = min(rect.width / size[0], rect.height / size[1])
    area = pygame.Rect(0, 0, round(size[0] * scale), round(size[1] * scale))
    area.center = rect.center
    return area, scale


def inside(point, polygon):
    x, y = point
    hit = False
    for (x1, y1), (x2, y2) in zip(polygon, polygon[1:] + polygon[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


def bearing_of(vector):
    """A chart vector's compass bearing, 0 north and clockwise (the chart is north-up, y down)."""
    return (degrees(atan2(vector.y, vector.x)) + 90) % 360


def along_bearing(bearing):
    return Vector2(sin(radians(bearing)), -cos(radians(bearing)))


def point_name(bearing):
    return POINTS[round(bearing / (360 / WINDS)) % WINDS]


def snapped(start, spot):
    """The spot moved onto the rhumb line from start nearest it, when within SNAP degrees, and its wind."""
    gap = Vector2(spot) - start
    if gap.length() < 1e-6:
        return Vector2(spot), None
    bearing = bearing_of(gap)
    wind = round(bearing / (360 / WINDS)) % WINDS
    rhumb = wind * 360 / WINDS
    off = (bearing - rhumb + 180) % 360 - 180
    if abs(off) > SNAP:
        return Vector2(spot), None
    return start + along_bearing(rhumb) * gap.length(), wind


def beat(start, end, wind_eye, close):
    """The toleta de marteloio for a leg: if it runs within close degrees of the wind's eye (game headings,
    0 east), the two boards a and b (tiles) along the close-hauled headings that make it good, else None."""
    gap = Vector2(end) - start
    if gap.length() < 1e-6 or close >= 179:
        return None
    off = (degrees(atan2(gap.y, gap.x)) - wind_eye + 180) % 360 - 180
    if abs(off) >= close:
        return None
    u1, u2 = Vector2(1, 0).rotate(wind_eye + close), Vector2(1, 0).rotate(wind_eye - close)
    det = u1.x * u2.y - u1.y * u2.x
    if abs(det) < 1e-9:
        return None
    a = (gap.x * u2.y - gap.y * u2.x) / det
    b = (u1.x * gap.y - u1.y * gap.x) / det
    return (u1, a), (u2, b)


def boards_for(length):
    return max(2, min(8, round(length / 40)))


class ChartTable:
    """The table's state between frames: the tool in hand, the dividers' first point, the ship's pricked
    track and the route laid here, with the hours it was reckoned at."""

    def __init__(self):
        self.tool = None
        self.tray_labels = {}
        self.preview = None
        self.room = "cabin"
        self.pending = []  # marks laid in port, taken up by the helm when she casts off
        self.was_docked = False
        self.bare = False  # a raft: no cabin or instruments, only the chart in hand
        self.divider = None
        self.track = []  # (hour, position) each game hour at sea
        self.glasses = []  # crosses between the hourly dots
        self.glass_started_at = None
        self.last_observation = None  # hour and position last frame, to prick a crossed boundary in place
        self.fix_hour = 0.0
        self.plan = None  # {"start": hour, "hours": reckoned, "end": final mark}
        self.watching = False
        self.chart = None
        self.zoom = 1.0  # the wheel's zoom, from the whole sea (1) up to MOST_ZOOM
        self.pan = Vector2()  # chart pixels: the top left of the stretch of chart in view when zoomed in
        self.grab = None  # a middle-button drag under way: (where the cursor went down, the pan then)
        self._sheet = None
        self.neighbours = lambda voyage: []  # main sets it: the other reached seas, as (chart, overview or None)
        self.others = []  # this frame's: (chart, overview, its rect on this chart in tiles: x0, y0, x1, y1)
        self.vellum = pygame.Rect(0, 0, 1, 1)  # the stretch of table the chart is drawn on
        self._legs = {}
        self.pending_port = None  # in port: the port the marks laid end at, docked at on arriving

    # Where things are -----------------------------------------------------------------------------------------
    def layout(self, rect, overview, camera):
        """The painted table in the rect, the chart on its vellum, and how many canvas pixels a chart pixel takes.
        In an open boat there is no table: the chart is held in hand, filling the view."""
        table, art_scale = fitted(rect)
        if self.bare:
            room = rect.inflate(-80, -160)
        else:
            room = pygame.Rect(table.x + VIEWPORT.x * art_scale, table.y + VIEWPORT.y * art_scale,
                               VIEWPORT.width * art_scale, VIEWPORT.height * art_scale)
        world = Vector2(camera.world)
        scale = min(room.width / world.x, room.height / world.y)
        area = pygame.Rect(0, 0, round(world.x * scale), round(world.y * scale))
        area.center = room.center
        self.vellum = room
        return table, area, scale

    def ledger_rect(self, rect, vessel):
        """Where the captain's book lies on the painted desk: clicking it opens the ledger (Roger)."""
        table, _ = fitted(rect)
        x, y, w, h = OPEN_BOAT_LEDGER if open_boat(vessel) else LEDGER_SPOT
        return pygame.Rect(table.x + x * table.width, table.y + y * table.height, w * table.width, h * table.height)

    def tray_rects(self, rect):
        table, art_scale = fitted(rect)
        return [pygame.Rect(table.x + RESTS[tool].x * art_scale, table.y + RESTS[tool].y * art_scale,
                            RESTS[tool].width * art_scale, RESTS[tool].height * art_scale) for tool in RESTS]

    def cabin_table(self, rect, vessel=None):
        """Where the chart table (or an open boat's chart board) is in the cabin's picture."""
        area, _ = fitted(rect)
        corners = OPEN_BOAT_VIEWS.get(vessel.key, CABIN_TABLE) if vessel is not None else CABIN_TABLE
        return [(area.x + x * area.width, area.y + y * area.height) for x, y in corners]

    def cabin_target(self, point, rect, vessel):
        """Share one hit test between hover feedback and the click."""
        area, _ = fitted(rect)
        if open_boat(vessel):
            objects = dict(BOAT_OBJECTS[vessel.key], deck=(.04, .08, .92, .23))
        else:
            objects = CABIN_OBJECTS.copy()
            tier = cabin_tier(vessel)
            if tier == 2:
                objects["deck"] = (.373, .142, .301, .172)
            elif tier == 3:
                objects["deck"] = (.372, .111, .325, .221)
                objects["chest"] = (.842, .482, .13, .251)
                objects["attire"] = (.787, .164, .153, .318)
                del objects["rations"]  # a lantern hangs in place of the jug
        for action, (x, y, w, h) in objects.items():
            box = pygame.Rect(area.x+x*area.w, area.y+y*area.h, w*area.w, h*area.h)
            if box.collidepoint(point):
                return action, [box.topleft, box.topright, box.bottomright, box.bottomleft]
        corners = self.cabin_table(rect, vessel)
        if inside(point, corners):
            return "table", corners
        return None, None

    def lens(self, area, scale):
        """Where the chart's top left falls on the canvas, and how many canvas pixels a chart pixel takes, at the
        zoom in hand. The one place the zoom is applied: everything drawn or clicked on the chart goes through it."""
        zoomed = scale * self.zoom
        return Vector2(area.topleft) - self.pan * zoomed, zoomed

    def to_canvas(self, tile, area, scale):
        origin, zoomed = self.lens(area, scale)
        return origin + Vector2(tile) * TILE * zoomed

    def to_tile(self, point, area, scale):
        """The tile under a point on the canvas (on this sea's chart, so off it beyond its edges), or None off the
        vellum."""
        if not self.vellum.collidepoint(point):
            return None
        origin, zoomed = self.lens(area, scale)
        return (Vector2(point) - origin) / zoomed / TILE

    def view_rect(self, overview, area, scale):
        """The stretch of chart in view, in the overview's own pixels (floats: left, top, width, height)."""
        world = Vector2(area.size) / scale
        across, down = overview.get_width() / world.x, overview.get_height() / world.y
        return (self.pan.x * across, self.pan.y * down, overview.get_width() / self.zoom,
                overview.get_height() / self.zoom)

    # Zoom and pan -----------------------------------------------------------------------------------------------
    # The seas round this one --------------------------------------------------------------------------------
    def gather(self, voyage):
        """The other reached seas of her world, each with its rect on this sea's chart in tiles."""
        here, size = voyage.sea, voyage.chart.size
        self.others = []
        for chart, overview in self.neighbours(voyage):
            west, south, east, north = chart.sea.bounds
            a, b = here.tile(west, north, size), here.tile(east, south, size)
            self.others.append((chart, overview, (a.x, a.y, b.x, b.y)))
        return self.others

    def reach(self, voyage):
        """The tiles the vellum may show: this sea and every reached sea about it (x0, y0, x1, y1)."""
        cols, rows = voyage.chart.size
        x0, y0, x1, y1 = 0.0, 0.0, float(cols), float(rows)
        for *_, (a, b, c, d) in self.others:
            x0, y0, x1, y1 = min(x0, a), min(y0, b), max(x1, c), max(y1, d)
        return x0, y0, x1, y1

    def least_zoom(self, area, scale, bounds=None):
        """As far out as the wheel goes: every reached sea on the vellum at once, or the whole sea alone."""
        x0, y0, x1, y1 = bounds or self.bounds_for(area, scale)
        fit = min(self.vellum.width / ((x1 - x0) * TILE * scale), self.vellum.height / ((y1 - y0) * TILE * scale))
        return min(1.0, fit)

    def on_chart(self, voyage, spot):
        """Where a spot on this sea's chart falls: (chart, its tile there), or None in waters not reached.
        This sea's own chart wins where the charts overlap."""
        cols, rows = voyage.chart.size
        if 0 <= spot[0] < cols and 0 <= spot[1] < rows:
            return voyage.chart, Vector2(spot)
        lon, lat = voyage.sea.lonlat(spot, voyage.chart.size)
        for chart, *_ in self.others:
            if chart.sea.contains(lon, lat):
                return chart, chart.sea.tile(lon, lat, chart.size)
        return None

    def water(self, voyage, spot):
        """Whether a spot is open water a ship can lie in, on whichever reached chart it falls; None where she
        has no chart. A chart's edge is open here, since the next chart goes on beyond it."""
        found = self.on_chart(voyage, spot)
        return None if found is None else found[0].is_navigable(found[1], edge=False)

    def clear_leg(self, voyage, start, end):
        """Whether a leg runs on open water all the way, across the seams of the reached seas too."""
        cols, rows = voyage.chart.size
        inside = lambda p: 0 <= p[0] < cols and 0 <= p[1] < rows
        if inside(start) and inside(end):
            return voyage.chart.can_sail_between(Vector2(start), Vector2(end))
        key = (voyage.sea.key, round(start[0], 2), round(start[1], 2), round(end[0], 2), round(end[1], 2))
        if key not in self._legs:
            if len(self._legs) > 200:
                self._legs.clear()
            start, end = Vector2(start), Vector2(end)
            steps = max(1, min(400, int(start.distance_to(end))))  # a tile apart: the pencil redraws it each move
            self._legs[key] = all(self.water(voyage, start.lerp(end, step / steps)) for step in range(steps + 1))
        return self._legs[key]

    def prepare(self, voyage, rect, overview, camera):
        """The table as it stands this frame: the seas about this one gathered, and the view held on them."""
        table, area, scale = self.layout(rect, overview, camera)
        self.gather(voyage)
        self._bounds = self.reach(voyage)
        if self.zoom < self.least_zoom(area, scale):
            self.zoom = self.least_zoom(area, scale)
        self.keep_in(area, scale)
        return table, area, scale

    def ports(self, voyage):
        """Every port of this sea and the reached seas about it: (port, where it lies on this chart in tiles)."""
        found = [(port, Vector2(port.position)) for port in voyage.chart.ports]
        for chart, *_ in self.others:
            for port in chart.ports:
                found.append((port, voyage.sea.tile(*chart.sea.lonlat(port.position, chart.size), voyage.chart.size)))
        return [(port, at) for port, at in found if voyage.on_charts(port.name)]  # port fog: only those on your charts

    def port_at(self, voyage, point, area, scale):
        """The port under a point on the canvas, if a click there would hook the route onto it."""
        best = None
        for port, at in self.ports(voyage):
            gap = self.to_canvas(at, area, scale).distance_to(point)
            if gap <= PORT_PICK and (best is None or gap < best[0]):
                best = (gap, port, at)
        return best[1:] if best else None

    def approach(self, voyage, port, at, last):
        """The mark that brings her to a port's pier: open water within reach of it, nearest the way she comes
        in from the last mark. None if the port has no such water about it."""
        found = self.on_chart(voyage, at)
        if found is None:
            return None
        chart, here = found
        pier = Vector2(port.position) if chart is not voyage.chart else Vector2(at)
        back = (lambda p: voyage.sea.tile(*chart.sea.lonlat(p, chart.size), voyage.chart.size)) \
            if chart is not voyage.chart else Vector2
        best = None
        for ring in (0.0, 0.5, 0.9, 1.3, 1.7, 2.1):
            for step in range(1 if ring == 0 else 24):
                spot = pier + Vector2(ring, 0).rotate(step * 15)
                if not chart.is_navigable(spot) or not chart.can_sail_between(spot, pier.lerp(spot, 0.999)):
                    continue
                gap = back(spot).distance_to(last)
                if best is None or gap < best[0]:
                    best = (gap, back(spot))
            if best is not None:
                break
        return None if best is None else Vector2(best[1])

    def bound_port(self, voyage):
        """The port the route laid here ends at, if it was laid on one."""
        return self.pending_port if voyage.docked else voyage.bound_for

    def keep_in(self, area, scale):
        """Hold the view on the reached seas: no panning off past their edges, and a view wider than them is
        centred on them."""
        zoomed = scale * self.zoom
        x0, y0, x1, y1 = (value * TILE for value in self.bounds_for(area, scale))
        off = (Vector2(self.vellum.topleft) - area.topleft) / zoomed  # chart pixels from the area to the vellum
        seen = Vector2(self.vellum.size) / zoomed
        pan = []
        for low, high, offset, width, now in ((x0, x1, off.x, seen.x, self.pan.x), (y0, y1, off.y, seen.y, self.pan.y)):
            if width >= high - low:
                centred = low + (high - low - width) / 2 - offset
                pan.append(0.0 if abs(centred) * zoomed < 1.5 else centred)  # the area's rounding, not a pan
            else:
                pan.append(max(low - offset, min(high - width - offset, now)))
        self.pan = Vector2(pan)

    def zoom_at(self, point, steps, rect, overview, camera):
        """The wheel over the chart: nearer (steps up) or farther, keeping the spot under the cursor where it is.
        Whether the cursor was over the chart."""
        _, area, scale = self.layout(rect, overview, camera)
        spot = self.to_tile(point, area, scale)
        if spot is None:
            return False
        least = self.least_zoom(area, scale)
        self.zoom = max(least, min(MOST_ZOOM, self.zoom * ZOOM_STEP ** steps))
        if abs(self.zoom - 1) < 0.001:
            self.zoom = 1.0
        zoomed = scale * self.zoom
        self.pan = spot * TILE - (Vector2(point) - area.topleft) / zoomed
        self.keep_in(area, scale)
        if self.grab is not None:  # panning as it zooms: the hold is taken afresh here, or the next move jumps
            self.grab = (Vector2(point), Vector2(self.pan))
        return True

    def start_drag(self, point, rect, overview, camera):
        """The middle button down on the chart takes hold of it, to pan."""
        self.layout(rect, overview, camera)
        if self.room == "table" and self.vellum.collidepoint(point):
            self.grab = (Vector2(point), Vector2(self.pan))
            return True
        return False

    def drag_to(self, point, rect, overview, camera):
        if self.grab is None:
            return
        _, area, scale = self.layout(rect, overview, camera)
        start, pan = self.grab
        self.pan = pan - (Vector2(point) - start) / (scale * self.zoom)
        self.keep_in(area, scale)

    def end_drag(self):
        self.grab = None

    def reset_view(self):
        """The whole sea again: each time the chart is opened, and in a new sea."""
        self.zoom, self.pan, self.grab = 1.0, Vector2(), None

    def bounds_for(self, area, scale):
        """The reached seas' tiles as gathered this frame, or this sea's alone before any."""
        return getattr(self, "_bounds", None) or (0.0, 0.0, *self.chart_size(area, scale))

    # Reckoning ------------------------------------------------------------------------------------------------
    def speed(self, voyage):
        """Tiles an hour she makes good, from her last hours at sea, or reckoned from her hull until she has."""
        recent = self.track[-SPEED_HOURS - 1:]
        if len(recent) >= 4:
            run = sum(a[1].distance_to(b[1]) for a, b in zip(recent, recent[1:]))
            hours = recent[-1][0] - recent[0][0]
            if hours > 0 and run > 0:
                return max(1.0, run / hours)
        return max(1.0, voyage.vessel.full_way * PLAN_SPEED)

    def leg_tiles(self, voyage, start, end):
        """The ground a leg takes to sail: straight, or along the boards when it runs into the wind."""
        boards = beat(start, end, voyage.wind_eye(), 180 - voyage.best_point()) if voyage.vessel.sails else None
        straight = Vector2(start).distance_to(end)
        return (boards[0][1] + boards[1][1]) if boards else straight, boards

    def reckon(self, voyage, marks):
        """Miles and hours over a run of marks."""
        tiles = sum(self.leg_tiles(voyage, a, b)[0] for a, b in zip(marks, marks[1:]))
        return tiles * KNOTS_PER_TILE_PER_SECOND, tiles / self.speed(voyage)

    def doubt(self, voyage):
        """How many tiles out the reckoning may be: growing with the hours since the last fix, less for a
        better navigator."""
        hours = max(0.0, voyage.hours - self.fix_hour)
        per_hour = max(0.08, 0.3 - 0.04 * voyage.best("navigation"))
        kept = voyage.hours - self.glass_started_at if self.glass_started_at is not None else 0
        return min(40.0, (hours - kept + kept * GLASS_DOUBT) * per_hour)

    def has_fix(self, voyage):
        return voyage.docked is not None or any(voyage.position.distance_to(port.position) < FIX_DISTANCE
                                                for port in voyage.chart.ports)

    def turn_glass(self, voyage):
        if voyage.vessel.key == "raft" or voyage.failed or self.glass_started_at is not None or self.has_fix(voyage):
            return
        self.glass_started_at = voyage.hours
        voyage.notice = "You turn the glass. The ship's boy will keep it until your next fix."

    def prick_track(self, voyage):
        """Interpolate dots on whole hours and, while the glass runs, crosses on intervening half hours."""
        hour, position = voyage.hours, Vector2(voyage.position)
        if self.last_observation is None:
            self.track.append((hour, position))
        else:
            before, start = self.last_observation
            first = floor(max(before, hour - TRACK_HOURS) / GLASS_HOURS) + 1
            for half in range(first, floor(hour / GLASS_HOURS) + 1):
                when = half * GLASS_HOURS
                if half % 2 == 0:
                    marks = self.track
                elif self.glass_started_at is not None and when > self.glass_started_at:
                    marks = self.glasses
                else:
                    continue
                marks.append((when, start.lerp(position, (when - before) / (hour - before))))
        self.last_observation = hour, position
        for marks in (self.track, self.glasses):
            while marks and marks[0][0] <= hour - TRACK_HOURS:
                marks.pop(0)

    def tick(self, voyage):
        """Each frame: prick the track on the hour, take a fix by a port, and see a route laid here home."""
        if voyage.chart is not self.chart:
            old = self.chart
            if old is not None and old.sea.world and old.sea.world == voyage.sea.world and not voyage.docked:
                # Over a seam into the next sea of her world: her track and the reckoning go on with her.
                carry = lambda p: voyage.sea.tile(*old.sea.lonlat(p, old.size), voyage.chart.size)
                self.track = [(hour, carry(point)) for hour, point in self.track]
                self.glasses = [(hour, carry(point)) for hour, point in self.glasses]
                if self.last_observation is not None:
                    hour, point = self.last_observation
                    self.last_observation = hour, carry(point)
                if self.plan is not None:
                    self.plan = dict(self.plan, end=carry(self.plan["end"]))
                self.divider = None
            else:
                self.glasses, self.glass_started_at, self.last_observation = [], None, None
                self.track, self.plan, self.divider = [], None, None
                self.pending, self.pending_port = [], None
                self.fix_hour = voyage.hours
            self.chart = voyage.chart
            self.reset_view()
        if voyage.docked:
            self.track.clear()
            self.glasses.clear()
            self.last_observation = None
        else:
            self.prick_track(voyage)
        if self.has_fix(voyage):
            self.fix_hour = voyage.hours
            self.glass_started_at = None
        if self.was_docked and not voyage.docked and self.pending and not voyage.failed:
            marks, self.pending = self.pending, []
            voyage.set_course(marks[0])
            for mark in marks[1:]:
                voyage.set_course(mark, add=True)
            voyage.bound_for, self.pending_port = self.pending_port, None
            self.replan(voyage)
            voyage.notice = ("Cast off. The helm takes up the course you laid at the chart table"
                             + (f", and docks at {voyage.bound_for} on arriving." if voyage.bound_for else "."))
        self.was_docked = voyage.docked is not None
        if self.plan is not None and voyage.course is None:
            plan, self.plan = self.plan, None
            if voyage.position.distance_to(plan["end"]) < 4 and not voyage.failed:
                taken = voyage.hours - plan["start"]
                if taken <= plan["hours"] * REWARD_SLACK:
                    voyage.hearten(REWARD_HEART)
                    voyage.practise("navigation", REWARD_PRACTICE)
                    voyage.notice = (f"Landfall as reckoned: {taken:.0f} hours against {plan['hours']:.0f} at the "
                                     "chart table. The crew trusts your course.")

    # Hands on the table ---------------------------------------------------------------------------------------
    def enter(self, room):
        self.room = room
        self.preview = None
        self.tool = self.divider = None
        self.reset_view()

    def toggle_tool(self, tool):
        self.tool = None if self.tool == tool else tool
        self.divider = None

    def pick_tool(self, key):
        if self.bare:
            return False
        for tool, _, number, _ in TOOLS:
            if key == number:
                self.toggle_tool(tool)
                return True
        return False

    def click(self, voyage, point, rect, overview, camera, back=False):
        """A click on the table: a tool from the tray, or the tool in hand used on the chart."""
        self.bare = raft(voyage.vessel)
        if self.room == "cabin" and not self.bare:
            if back:
                return
            action, _ = self.cabin_target(point, rect, voyage.vessel)
            if action in CABIN_PREVIEWS:
                self.preview = None if self.preview == action else action
                return
            self.preview = None
            if action == "table":
                self.enter("table")
                return
            return action
        vellum, area, scale = self.prepare(voyage, rect, overview, camera)
        if back:
            if self.tool == "dividers":
                self.divider = None
                return
            if self.tool is None and not self.bare:
                return
            if voyage.docked:
                if self.pending:
                    self.pending.pop()
                    self.pending_port = None
                    voyage.notice = "You take up your last mark."
                return
            if voyage.route:
                voyage.route.pop()
                voyage.bound_for = None
                voyage.notice = "You take up your last mark."
            elif voyage.course is not None:
                voyage.clear_course("You take up your mark and take the helm.")
                self.plan = None
            self.replan(voyage)
            return
        if not self.bare:
            for tool, rest in zip(RESTS, self.tray_rects(rect)):
                if rest.collidepoint(point) or self.tray_labels.get(tool, rest).collidepoint(point):
                    if tool == "glass":
                        self.turn_glass(voyage)
                    else:
                        self.toggle_tool(tool)
                    return
        if not self.bare and self.ledger_rect(rect, voyage.vessel).collidepoint(point):
            return "ledger"  # main opens the captain's ledger over the table
        if self.tool is None and not self.bare:
            return
        spot = self.to_tile(point, area, scale)
        if spot is None:
            return
        if self.tool == "dividers" and not self.bare:
            self.divider = None if self.divider is not None and spot.distance_to(self.divider) < 0.5 else spot
            return
        if voyage.failed:
            return
        last = self.last_mark(voyage)
        hooked = self.port_at(voyage, point, area, scale)
        if hooked is not None:
            approach = self.approach(voyage, *hooked, last)
            if approach is None:
                voyage.notice = f"There's no water to come alongside at {hooked[0].name}."
                return
            spot = approach
        else:
            spot, _ = self.laid(voyage, last, spot)
        water = self.water(voyage, spot)
        if water is None:
            voyage.notice = "You have no chart of those waters: sail there first, and they go on your chart."
            return
        if not water:
            voyage.notice = "That's ashore, or too close in: lay your mark on open water."
            return
        if len(self.marks(voyage)) >= MOST_MARKS:
            voyage.notice = f"A route holds {MOST_MARKS} marks; that's as far ahead as you can plot."
            return
        name = hooked[0].name if hooked is not None else None
        if voyage.docked:
            self.pending.append(spot)
            self.pending_port = name
            voyage.notice = (f"Bound for {name}: the helm steers there when you cast off, and docks on arriving."
                             if name else f"Mark {len(self.pending)} laid. The helm will steer the course when you cast off.")
            return
        voyage.set_course(spot, add=voyage.course is not None)
        voyage.bound_for = name
        if name:
            voyage.notice = f"Bound for {name}: the helm brings her alongside and docks on arriving."
        self.replan(voyage)
        if self.bare:
            self.plan = None  # no reckoning to be rewarded for without the instruments

    def marks(self, voyage):
        """The route's marks after where she lies: laid for the helm, or in port waiting to cast off."""
        if voyage.docked:
            return list(self.pending)
        if voyage.course is None:
            return []
        return [Vector2(voyage.course), *map(Vector2, voyage.route)]

    def last_mark(self, voyage):
        marks = self.marks(voyage)
        return Vector2(marks[-1] if marks else voyage.position)

    def laid(self, voyage, last, spot):
        """Where a mark goes: onto the rhumb line when near one and that is still water."""
        if self.bare:
            return Vector2(spot), None
        on_line, wind = snapped(last, spot)
        if wind is not None and self.water(voyage, on_line):
            return on_line, wind
        return Vector2(spot), None

    def replan(self, voyage):
        """The route as it stands, reckoned from where she is now."""
        if voyage.course is None or self.bare:
            self.plan = None
            return
        marks = [Vector2(voyage.position), Vector2(voyage.course), *map(Vector2, voyage.route)]
        _, hours = self.reckon(voyage, marks)
        self.plan = {"start": voyage.hours, "hours": max(1.0, hours), "end": marks[-1]}

    # Drawing --------------------------------------------------------------------------------------------------
    def sheet(self, voyage, overview, area, scale, font, inked=True):
        """The stretch of chart in view on vellum, the size of the area: the overview faded warm with the rhumb
        lines inked over it (inked), or plain (the chart in hand). Cached, so it is built again only while the
        view moves under the wheel or a drag."""
        others = tuple((id(chart), id(picture)) for chart, picture, _ in self.others)
        key = (id(overview), area.size, self.vellum.size, scale, self.zoom, round(self.pan.x, 2),
               round(self.pan.y, 2), inked, others, id(voyage.chart), voyage.rutter, font)
        if self._sheet is None or self._sheet[0] != key:
            self._sheet = (key, self.build_sheet(voyage, overview, area, scale, font, inked))
        return self._sheet[1]

    def build_sheet(self, voyage, overview, area, scale, font, inked):
        """The vellum: the reached seas about this one first, then this sea over them, each at its place."""
        sheet = pygame.Surface(self.vellum.size)
        sheet.fill(VELLUM)
        origin, zoomed = self.lens(area, scale)
        origin -= Vector2(self.vellum.topleft)
        for chart, picture, (x0, y0, x1, y1) in self.others:
            picture = picture or uncharted(chart)
            self.lay(sheet, picture, origin + Vector2(x0, y0) * TILE * zoomed, Vector2(x1 - x0, y1 - y0) * TILE * zoomed)
        cols, rows = self.chart_size(area, scale)
        self.lay(sheet, overview, origin, Vector2(cols, rows) * TILE * zoomed)
        if inked:
            wash = pygame.Surface(self.vellum.size)
            wash.fill(VELLUM)
            wash.set_alpha(70)
            sheet.blit(wash, (0, 0))
            self.ink_rhumbs(sheet, area, scale, Vector2(area.topleft) - self.vellum.topleft)
        self.ink_dangers(sheet, voyage, area, scale, font)
        return sheet

    def chart_size(self, area, scale):
        """This sea's chart in tiles, from the area (the whole sea at zoom 1)."""
        return area.width / scale / TILE, area.height / scale / TILE

    @staticmethod
    def lay(sheet, picture, at, size):
        """A sea's picture onto the sheet with its top left at `at` and `size` pixels across, only the part of
        it on the sheet scaled. Nearer than its own pixels it is kept square rather than blurred."""
        if size.x < 1 or size.y < 1:
            return
        across, down = size.x / picture.get_width(), size.y / picture.get_height()
        # Crop on whole picture pixels just covering the sheet, then set the crop so its fractions fall true.
        x0 = max(0, int(-at.x / across))
        y0 = max(0, int(-at.y / down))
        x1 = min(picture.get_width(), int((sheet.get_width() - at.x) / across + 0.999) + 1)
        y1 = min(picture.get_height(), int((sheet.get_height() - at.y) / down + 0.999) + 1)
        if x1 <= x0 or y1 <= y0:
            return
        scaled = (max(1, round((x1 - x0) * across)), max(1, round((y1 - y0) * down)))
        crop = picture.subsurface((x0, y0, x1 - x0, y1 - y0))
        grow = scaled[0] > crop.get_width()
        image = pygame.transform.scale(crop, scaled) if grow else pygame.transform.smoothscale(crop, scaled)
        sheet.blit(image, (round(at.x + x0 * across), round(at.y + y0 * down)))

    def draw(self, canvas, rect, overview, voyage, traffic, fonts, camera, cursor):
        canvas.fill(ui.NIGHT, rect)
        self.bare = raft(voyage.vessel)
        if self.bare:
            self.draw_bare(canvas, rect, overview, voyage, traffic, fonts, camera, cursor)
            return
        if self.room == "cabin":
            self.draw_cabin(canvas, rect, voyage, fonts, cursor)
            return
        table, area, scale = self.prepare(voyage, rect, overview, camera)
        desk = ("open_boat_chart/raft-chart-board.jpg" if voyage.vessel.key == "raft" else OPEN_BOAT_DESK) \
            if open_boat(voyage.vessel) else f"chart_table/{DESKS[cabin_tier(voyage.vessel)]}.jpg"
        key = ("desk", desk, table.size)
        if key not in _ART:
            _ART[key] = pygame.transform.smoothscale(art(desk), table.size)
        canvas.blit(_ART[key], table)
        canvas.blit(self.sheet(voyage, overview, area, scale, fonts["plate_italic_small"]), self.vellum)
        pygame.draw.rect(canvas, (150, 120, 80), self.vellum, 2)
        clip = canvas.get_clip()
        canvas.set_clip(self.vellum)
        self.draw_rose(canvas, *self.rose_place(area, scale))
        to = lambda tile: self.to_canvas(tile, area, scale)
        self.draw_track(canvas, voyage, to, scale * self.zoom)
        self.draw_ports(canvas, voyage, traffic, fonts, to)
        self.draw_route(canvas, voyage, fonts, to)
        self.draw_ship(canvas, voyage, fonts, to, scale)
        canvas.set_clip(clip)
        self.draw_tray(canvas, rect, fonts, voyage)
        spot = self.to_tile(cursor, area, scale) if cursor is not None else None
        if spot is not None:
            # The last mark or the dividers' first point may lie off the stretch in view: what runs to it stays
            # on the vellum rather than across the painted table.
            canvas.set_clip(self.vellum)
            if self.tool == "rule" and not voyage.failed:
                hooked = self.port_at(voyage, cursor, area, scale)
                approach = self.approach(voyage, *hooked, self.last_mark(voyage)) if hooked else None
                self.draw_pencil(canvas, voyage, fonts, to, spot, self.vellum, approach, hooked)
            elif self.tool == "dividers":
                self.draw_dividers(canvas, voyage, fonts, to, spot, self.vellum)
            canvas.set_clip(clip)
        book = self.ledger_rect(rect, voyage.vessel)
        if cursor is not None and book.collidepoint(cursor):
            glow = pygame.Surface(book.size, pygame.SRCALPHA)
            pygame.draw.rect(glow, (255, 226, 160, 40), glow.get_rect(), border_radius=12)
            canvas.blit(glow, book)
            pygame.draw.rect(canvas, ui.BRASS_LIGHT, book, 3, border_radius=12)
            label = fonts["small"].render("The ledger  ·  L", True, ui.PARCHMENT)
            box = label.get_rect(midtop=(book.centerx, book.bottom + 8))
            pygame.draw.rect(canvas, (20, 12, 8), box.inflate(16, 6), border_radius=4)
            canvas.blit(label, box)
        self.draw_summary(canvas, table, voyage, fonts)

    def draw_bare(self, canvas, rect, overview, voyage, traffic, fonts, camera, cursor):
        """A raft: the chart in hand, marks laid by eye, no rose, rule or reckoning."""
        _, area, scale = self.prepare(voyage, rect, overview, camera)
        canvas.blit(self.sheet(voyage, overview, area, scale, fonts["plate_italic_small"], inked=False), self.vellum)
        clip = canvas.get_clip()
        canvas.set_clip(self.vellum)
        to = lambda tile: self.to_canvas(tile, area, scale)
        self.draw_ports(canvas, voyage, traffic, fonts, to)
        if self.marks(voyage):
            marks = [voyage.position, *self.marks(voyage)]
            ui.draw_course(canvas, to(marks[0]), *(to(mark) for mark in marks[1:]))
        self.draw_bound(canvas, voyage, fonts, to)
        self.draw_ship(canvas, voyage, fonts, to, scale)
        canvas.set_clip(clip)
        lines = ["The chart in hand  ·  click to lay a mark, right-click to take it up  ·  wheel zooms  ·  M to return",
                 "A raft has no instruments: any boat gives you rule and dividers, a decked ship a cabin too."]
        y = rect.y + 18
        for line, font in zip(lines, (fonts["heading"], fonts["small"])):
            ui.text(canvas, font, line, (rect.centerx, y), ui.PARCHMENT, "midtop")
            y += 44

    def draw_cabin(self, canvas, rect, voyage, fonts, cursor):
        area, _ = fitted(rect)
        boat = open_boat(voyage.vessel)
        name = cabin_picture(voyage.vessel)
        key = ("cabin", name, area.size)
        if key not in _ART:
            _ART[key] = pygame.transform.smoothscale(art(name), area.size)
        canvas.blit(_ART[key], area)
        action, corners = self.cabin_target(cursor, rect, voyage.vessel) if cursor is not None else (None, None)
        if action:
            glow = pygame.Surface(rect.size, pygame.SRCALPHA)
            pygame.draw.polygon(glow, (255, 226, 160, 34), [(x - rect.x, y - rect.y) for x, y in corners])
            canvas.blit(glow, rect)
            pygame.draw.polygon(canvas, ui.BRASS_LIGHT, corners, 2)
        idle = ("Point at an item aboard" if boat else "Point at a cabin item")
        destination = "port" if voyage.docked else "deck"
        label = OBJECT_LABELS.get(action, idle + "  ·  M map  ·  I return to {destination}")
        if action in CABIN_PREVIEWS:
            label = CABIN_PREVIEWS[action] + "  ·  Coming soon"
        if self.preview and not boat:
            title = fonts["bold"].render(CABIN_PREVIEWS[self.preview] + "  ·  Coming soon", True, ui.BRASS_LIGHT)
            detail = fonts["small"].render(cabin_preview(self.preview, voyage), True, ui.PARCHMENT)
            panel = pygame.Rect(0, 0, max(title.get_width(), detail.get_width()) + 64,
                                title.get_height() + detail.get_height() + 38)
            panel.midtop = (area.centerx, area.y + round(area.h * .80))
            pygame.draw.rect(canvas, (30, 18, 12), panel, border_radius=6)
            pygame.draw.rect(canvas, ui.BRASS, panel, 2, border_radius=6)
            canvas.blit(title, title.get_rect(midtop=(panel.centerx, panel.top + 14)))
            canvas.blit(detail, detail.get_rect(midbottom=(panel.centerx, panel.bottom - 14)))
            if action is None or action == self.preview:
                label = "Click again or click an empty spot to close"
        hint = fonts["small"].render(label.format(destination=destination), True, ui.PARCHMENT)
        box = hint.get_rect(midbottom=(area.centerx, area.bottom - 16))
        pygame.draw.rect(canvas, (20, 12, 8), box.inflate(24, 8), border_radius=4)
        canvas.blit(hint, box)

    def roses(self, area, scale):
        """The rhumb lines' roses on the canvas: a great rose in the middle of the sea and eight about it on a
        ring. They are inked on the chart, so they zoom and pan with it."""
        world = Vector2(area.size) / scale
        centre, ring = world / 2, min(world.x, world.y) * 0.36
        origin, zoomed = self.lens(area, scale)
        roses = [centre] + [centre + along_bearing(index * 45) * ring for index in range(8)]
        return [origin + rose * zoomed for rose in roses]

    def ink_rhumbs(self, sheet, area, scale, shift=Vector2()):
        """The 32 winds of each rose crossing the sheet (a surface the size of the vellum, the area `shift` into
        it), lines kept fine."""
        reach = (Vector2(area.size).length() + Vector2(sheet.get_size()).length()) * max(1.0, self.zoom)
        roses = [rose - area.topleft + shift for rose in self.roses(area, scale)]
        lines = pygame.Surface(sheet.get_size(), pygame.SRCALPHA)
        for rose in roses:
            for wind in range(WINDS):
                colour = BLACK_WIND if wind % 4 == 0 else GREEN_WIND if wind % 2 == 0 else RED_WIND
                alpha = 110 if wind % 4 == 0 else 80
                end = rose + along_bearing(wind * 360 / WINDS) * reach
                pygame.draw.line(lines, (*colour, alpha), rose, end, 1)
        sheet.blit(lines, (0, 0))
        for rose in roses[1:]:
            pygame.draw.circle(sheet, VELLUM_EDGE, rose, 6)
            pygame.draw.circle(sheet, RED_WIND, rose, 3)

    def ink_dangers(self, sheet, voyage, area, scale, font):
        """Fixed rutter marks on the reached seas, all projected onto the current sea's vellum."""
        labels = []
        west, _, east, _ = voyage.sea.bounds
        pixels_per_degree = voyage.chart.size[0] * TILE * scale * self.zoom / (east - west)
        for chart in [voyage.chart, *(chart for chart, *_ in self.others)]:
            for kind, name, lon, lat, radius in voyage.rutter_dangers(chart.sea.key):
                tile = voyage.sea.tile(lon, lat, voyage.chart.size)
                at = self.to_canvas(tile, area, scale) - self.vellum.topleft
                if kind == "race":
                    left, _, right, _ = chart.sea.bounds
                    radius *= (right - left) / chart.size[0]  # this race's simulated tiles to longitude
                r = max(4, round(radius * pixels_per_degree))
                ring = pygame.Rect(0, 0, 2 * r, 2 * r)
                ring.center = at
                if not sheet.get_rect().colliderect(ring):
                    continue
                if kind == "race":
                    for angle in range(0, 360, 60):
                        pygame.draw.arc(sheet, RED_WIND, ring, radians(angle), radians(angle + 38), 2)
                else:
                    for y in range(-r, r + 1, 3):
                        for x in range(-r + y % 2, r + 1, 3):
                            if x * x + 2 * y * y <= r * r:
                                pygame.draw.circle(sheet, BLACK_WIND, at + (x, y), 1)
                label = font.render(name, True, ui.INK)
                box = label.get_rect(midleft=(ring.right + 3, at.y))
                if box.right > sheet.get_width():
                    box.right = ring.left - 3
                box.clamp_ip(sheet.get_rect())
                while any(box.colliderect(other) for other in labels) and box.bottom + box.height <= sheet.get_height():
                    box.y += box.height
                if abs(box.centery - at.y) > box.height:
                    pygame.draw.line(sheet, ui.INK_FAINT, at, box.midleft)
                sheet.blit(label, box)
                labels.append(box)

    def rose_place(self, area, scale):
        """Roger's wind rose sits in the sheet's top right corner, out of the way of the sea, the same size at
        any zoom."""
        size = min(100, min(area.width, area.height) * 0.36 * 0.3)
        return Vector2(area.right - size - 40, area.y + size + 40), size

    def draw_rose(self, canvas, centre, size):
        """Roger's wind rose, its fleur to the north."""
        key = ("rose", round(size))
        if key not in _ART:
            image = art("chart_table/instruments/wind-rose.png")
            height = round(size * 2.4)
            _ART[key] = pygame.transform.smoothscale(image, (round(image.get_width() * height / image.get_height()), height))
        image = _ART[key]
        canvas.blit(image, image.get_rect(center=centre))

    def draw_track(self, canvas, voyage, to, scale):
        for _, position in self.glasses:
            x, y = to(position)
            pygame.draw.line(canvas, ui.INK, (x - 2, y - 2), (x + 2, y + 2))
            pygame.draw.line(canvas, ui.INK, (x - 2, y + 2), (x + 2, y - 2))
        for _, position in self.track:
            pygame.draw.circle(canvas, ui.INK, to(position), 3)
            pygame.draw.circle(canvas, VELLUM, to(position), 1)
        if self.track and not voyage.docked:
            pin = _ART.get("pin") or _ART.setdefault("pin", pygame.transform.smoothscale_by(
                art("chart_table/instruments/pricking-pin-and-course-marks.png"), 0.22))
            canvas.blit(pin, pin.get_rect(bottomleft=to(self.track[-1][1]) + Vector2(-pin.get_width() * 0.3, 4)))
        doubt = self.doubt(voyage)
        if doubt > 0.5 and not voyage.docked:
            radius = doubt * TILE * scale
            here = to(voyage.position)
            for step in range(0, 360, 10):
                start, end = radians(step), radians(step + 5)
                pygame.draw.arc(canvas, ui.SEA_INK, (here.x - radius, here.y - radius, radius * 2, radius * 2),
                                start, end, 2)

    def draw_ports(self, canvas, voyage, traffic, fonts, to):
        for port, where in self.ports(voyage):
            at = to(where)
            pygame.draw.circle(canvas, ui.INK, at, 8)
            pygame.draw.circle(canvas, ui.GREEN_INK if port in voyage.visited else ui.PARCHMENT, at, 5)
            label = fonts["label_small"].render(port.name, True, ui.INK)
            canvas.blit(label, label.get_rect(midleft=(at.x + 12, at.y)))
        for ship in traffic.ships:
            at = to(ship.position)
            pygame.draw.circle(canvas, ui.INK_SOFT, at, 4)

    def draw_bound(self, canvas, voyage, fonts, to):
        """The port the route is bound for: a gold ring and pennant on it, and a slip saying she docks there."""
        name = self.bound_port(voyage)
        where = next((at for port, at in self.ports(voyage) if port.name == name), None) if name else None
        if where is None:
            return
        draw_harbour_flag(canvas, to(where), fonts, f"Bound for {name}  ·  docks on arriving")

    def draw_route(self, canvas, voyage, fonts, to):
        if self.marks(voyage):
            marks = [Vector2(voyage.position), *self.marks(voyage)]
            for start, end in zip(marks, marks[1:]):
                self.draw_leg(canvas, voyage, fonts, to, start, end, labelled=True)
            ui.draw_course(canvas, to(marks[0]), *(to(mark) for mark in marks[1:]))
        self.draw_bound(canvas, voyage, fonts, to)  # over the legs, so the port picked is never hidden

    def draw_leg(self, canvas, voyage, fonts, to, start, end, labelled=False, pencil=False):
        """One leg: a ruled ink line (pencil while drawing), the boards if it runs into the wind, its label."""
        tiles, boards = self.leg_tiles(voyage, start, end)
        a, b = to(start), to(end)
        if not self.clear_leg(voyage, start, end):
            pygame.draw.line(canvas, RED_WIND, a, b, 5)
        pygame.draw.line(canvas, ui.INK_FAINT if pencil else ui.INK, a, b, 2)
        if boards:
            (u1, len1), (u2, len2) = boards
            count = boards_for(a.distance_to(b) / self.zoom)  # as many boards at any zoom
            here = Vector2(start)
            points = [to(here)]
            for _ in range(count):
                here = here + u1 * (len1 / count)
                points.append(to(here))
                here = here + u2 * (len2 / count)
                points.append(to(here))
            pygame.draw.lines(canvas, RED_WIND, False, points, 2)
        if not labelled and not pencil:
            return None
        miles = tiles * KNOTS_PER_TILE_PER_SECOND
        hours = tiles / self.speed(voyage)
        wind = point_name(bearing_of(Vector2(end) - start))
        words = f"{wind}  ·  {miles:.0f} mi  ·  about {hours:.0f} h"
        if boards:
            words += f"  ·  beating, {(tiles - Vector2(start).distance_to(end)) * KNOTS_PER_TILE_PER_SECOND:.0f} mi more"
        label = fonts["small"].render(words, True, ui.INK)
        place = (a + b) / 2 + Vector2(0, -22) if not pencil else b + Vector2(22, 26)
        box = label.get_rect(midleft=place) if pencil else label.get_rect(center=place)
        pygame.draw.rect(canvas, VELLUM, box.inflate(12, 4), border_radius=3)
        canvas.blit(label, box)
        return box

    def draw_pencil(self, canvas, voyage, fonts, to, spot, area=None, approach=None, hooked=None):
        last = self.last_mark(voyage)
        if approach is not None:  # over a port: the rule hooks onto its pier, to dock there on arriving
            self.draw_leg(canvas, voyage, fonts, to, last, approach, pencil=True)
            self.draw_straightedge(canvas, to(last), to(approach), area)
            draw_harbour_flag(canvas, to(hooked[1]), fonts, f"Click: bound for {hooked[0].name}, docks on arriving",
                              faint=True)
            return
        end, wind = self.laid(voyage, last, spot)
        self.draw_leg(canvas, voyage, fonts, to, last, end, pencil=True)
        ring = ui.BRASS_LIGHT if wind is not None else ui.INK_FAINT
        pygame.draw.circle(canvas, ui.INK, to(end), 10, 4)
        pygame.draw.circle(canvas, ring, to(end), 9, 2)
        self.draw_straightedge(canvas, to(last), to(end), area)

    def draw_straightedge(self, canvas, a, b, area=None):
        """The rule lying along the pencilled leg, just off it, reaching a little past each end. Zoomed in, only
        the length of it over the vellum is made, however far off the last mark lies."""
        gap = b - a
        if gap.length() < 10:
            return
        ahead = gap.normalize()
        side = Vector2(-ahead.y, ahead.x)
        image = art("chart_table/instruments/straightedge.png")
        a, b = a - ahead * 60, b + ahead * 60
        if area is not None:
            seen = area.inflate(image.get_height() * 2 + 20, image.get_height() * 2 + 20).clipline(a, b)
            if not seen:
                return
            a, b = Vector2(seen[0]), Vector2(seen[1])
        length = round(a.distance_to(b))
        if length < 2:
            return
        rule = pygame.transform.smoothscale(image, (length, image.get_height()))
        rule = pygame.transform.rotate(rule, -degrees(atan2(gap.y, gap.x)))
        canvas.blit(rule, rule.get_rect(center=(a + b) / 2 + side * (image.get_height() / 2 + 6)))

    def draw_dividers(self, canvas, voyage, fonts, to, spot, area=None):
        first = self.divider if self.divider is not None else spot
        a, b = to(first), to(spot)
        image = art("chart_table/instruments/dividers-open.png")
        spread = max(40.0, a.distance_to(b))
        span = DIVIDER_TIPS[1][0] - DIVIDER_TIPS[0][0]
        factor = min(MOST_DIVIDER_SPREAD, spread / span)
        if spread > span * MOST_DIVIDER_SPREAD:
            # Wider than the dividers open (zoomed in, the first point may be far off): the span measured is
            # stepped out along a fine line between its two points, so the reading is plain whatever the art shows.
            pygame.draw.line(canvas, ui.INK, a, b, 1)
            for tip in (a, b):
                pygame.draw.circle(canvas, ui.INK, tip, 5, 2)
        legs = pygame.transform.smoothscale(image, (round(image.get_width() * factor), image.get_height()))
        angle = degrees(atan2(b.y - a.y, b.x - a.x)) if a.distance_to(b) > 1 else 0
        turned = pygame.transform.rotate(legs, -angle)
        # The tips' midpoint sits on the midpoint of the span measured; the hinge stands off to the north side.
        tip_mid = Vector2(legs.get_width() / 2, DIVIDER_TIPS[0][1])
        offset = (tip_mid - Vector2(legs.get_size()) / 2).rotate(angle)
        canvas.blit(turned, turned.get_rect(center=(a + b) / 2 - offset))
        hinge = (a + b) / 2 - Vector2(0, image.get_height() - DIVIDER_HINGE[1]).rotate(angle)
        label = fonts["small"].render(self.measure(voyage, spot), True, ui.INK)
        box = label.get_rect(midbottom=hinge - Vector2(0, 14))
        if area is not None:  # the instrument may run off the vellum, but its reading stays on it to be read
            box = box.inflate(12, 4).clamp(area).inflate(-12, -4)
        pygame.draw.rect(canvas, VELLUM, box.inflate(12, 4), border_radius=3)
        canvas.blit(label, box)

    def measure(self, voyage, spot):
        """The dividers' reading from their first point to the spot: on the sea, so the same at any zoom."""
        if self.divider is None:
            return "Click to set the dividers' first point"
        tiles = self.divider.distance_to(spot)
        miles = tiles * KNOTS_PER_TILE_PER_SECOND
        return f"{miles:.0f} miles  ·  about {tiles / self.speed(voyage):.0f} hours at her pace"

    def draw_ship(self, canvas, voyage, fonts, to, scale):
        at = to(voyage.position)
        ahead = Vector2(1, 0).rotate(voyage.heading)
        across = Vector2(-ahead.y, ahead.x)
        points = (at + ahead * 16, at - ahead * 10 + across * 10, at - ahead * 4, at - ahead * 10 - across * 10)
        pygame.draw.polygon(canvas, ui.RUBRIC, points)
        pygame.draw.polygon(canvas, ui.INK, points, 3)
        if voyage.wind.length() > 0.05:
            tail = at - voyage.wind.normalize() * 60
            pygame.draw.line(canvas, ui.WIND_BLUE, tail, at - voyage.wind.normalize() * 22, 3)

    def draw_tray(self, canvas, rect, fonts, voyage):
        """The straightedge and dividers at rest on the table's edge; the one in hand leaves its place empty."""
        self.tray_labels.clear()
        items = TOOLS if voyage.vessel.key == "raft" else (*TOOLS, ("glass", "Sandglass", "3", "turn"))
        for (tool, name, number, use), rest in zip(items, self.tray_rects(rect)):
            if tool != self.tool:
                key = ("rest", tool, rest.size)
                if key not in _ART:
                    if tool == "glass":
                        image = art("chart_table/instruments/sandglass.png")
                    elif tool == "rule":
                        image = art("chart_table/instruments/straightedge.png")
                    else:
                        image = pygame.transform.rotate(art("chart_table/instruments/dividers-closed.png"), -54)
                        image = image.subsurface(image.get_bounding_rect(min_alpha=40)).copy()
                    scale = min(rest.width / image.get_width(), rest.height / image.get_height())
                    _ART[key] = pygame.transform.smoothscale_by(image, scale)
                image = _ART[key]
                canvas.blit(image, image.get_rect(center=rest.center))
            state = "  (put down)" if tool == self.tool else ""
            if tool == "glass":
                state = "  (kept)" if self.glass_started_at is not None else "  (idle)"
            label = fonts["small"].render(f"{number}  {name}{state}", True,
                                          ui.BRASS_LIGHT if tool == self.tool else ui.PARCHMENT)
            box = label.get_rect(midtop=(rest.centerx, rest.bottom - 6))
            self.tray_labels[tool] = box.inflate(14, 4)
            pygame.draw.rect(canvas, (20, 12, 8), self.tray_labels[tool], border_radius=4)
            canvas.blit(label, box)

    def draw_summary(self, canvas, table, voyage, fonts):
        """The reckoning, written along the table's top edge above the vellum."""
        parts = []
        if self.marks(voyage):
            marks = [Vector2(voyage.position), *self.marks(voyage)]
            miles, hours = self.reckon(voyage, marks)
            legs = len(marks) - 1
            parts.append(f"{legs} leg{'s' * (legs != 1)}, {miles:,.0f} miles, about {hours:.0f} hours")
            if voyage.docked:
                parts.append("the helm takes it up when you cast off")
            elif self.plan is not None:
                parts.append(f"make it in {self.plan['hours'] * REWARD_SLACK:.0f} and the crew will trust you")
        doubt = self.doubt(voyage) * KNOTS_PER_TILE_PER_SECOND
        if not voyage.docked:
            parts.append(f"reckoned within {doubt:.0f} miles" if doubt >= 1 else "a sure fix")
        parts.append(f"her pace about {self.speed(voyage) * KNOTS_PER_TILE_PER_SECOND:.1f} miles an hour")
        keys = "1 straightedge, 2 dividers"
        if voyage.vessel.key != "raft":
            parts.append("the glass is kept" if self.glass_started_at is not None else "the glass stands idle")
            keys += ", 3 sandglass"
        if self.tool == "rule":
            keys = "Click to mark, right-click to undo  ·  1 put down, 2 dividers"
        elif self.tool == "dividers":
            keys = "Click to measure, right-click to clear  ·  2 put down, 1 straightedge"
        lines = ["  ·  ".join(parts),
                 keys + "  ·  wheel zooms, middle-drag pans  ·  "
                 + ("Backspace to the boat  ·  " if open_boat(voyage.vessel) else "Backspace to the cabin  ·  ")
                 + ("M to port" if voyage.docked else "M to deck")]
        scale = table.width / ART_SIZE[0]
        y = table.y + 40 * scale
        for line, font in zip(lines, (fonts["bold"], fonts["small"])):
            image = font.render(line, True, ui.PARCHMENT)
            if image.get_width() > table.width - 30:
                image = pygame.transform.smoothscale_by(image, (table.width - 30) / image.get_width())
            box = image.get_rect(midtop=(table.centerx, y))
            pygame.draw.rect(canvas, (20, 12, 8), box.inflate(18, 6), border_radius=4)
            canvas.blit(image, box)
            y += box.height + 8


def wrap(font, words, width):
    lines, line = [], ""
    for word in words.split():
        trial = f"{line} {word}".strip()
        if line and font.size(trial)[0] > width:
            lines.append(line)
            line = word
        else:
            line = trial
    return lines + ([line] if line else [])
