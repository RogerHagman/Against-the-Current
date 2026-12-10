"""The chart table: the whole sea on a sheet of vellum, where you lay your course with the navigator's
instruments. They do the sums and you make the choices:

- the wind rose and its rhumb lines: a leg laid near one of the 32 winds runs true along it, named;
- the straightedge (1) lays the route's marks, showing each leg's wind, miles and hours as you draw it;
- the dividers (2) measure: click a point, and they read the miles and hours to wherever you point next;
- the toleta de marteloio works out the boards for a leg into the wind, drawn as a zigzag;
- dead reckoning: the ship's track pricked each hour, and a ring round her that widens the longer she is
  out of sight of a port, honestly showing how far the reckoning may be out (never moving the ship).

A route laid here and sailed in about the hours reckoned earns the navigator his due: the crew takes heart
and he learns from it. Plain clicking still lays a route; nothing here is a penalty.

All of it is drawn in code for now; the art Roger paints (art/chart-table-prompts.md) is to replace it.
"""
from math import atan2, cos, degrees, radians, sin

import pygame
from pygame import Vector2

import ui
from sailing import KNOTS_PER_TILE_PER_SECOND, MOST_MARKS
from terrain import TILE, chart_point

WINDS = 32
SNAP = 4.0  # degrees: a leg this near a rhumb line is laid along it
PLAN_SPEED = 1.5  # times her full_way: the speed reckoned before she has sailed enough to know her own
SPEED_HOURS = 12  # the last hours of her track that her reckoned speed comes from
TRACK_HOURS = 240  # pricks kept on the chart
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
        self.tool = "rule"
        self.divider = None
        self.track = []  # (hour, position) each game hour at sea
        self.fix_hour = 0.0
        self.plan = None  # {"start": hour, "hours": reckoned, "end": final mark}
        self.watching = False
        self.chart = None
        self._sheet = None

    # Where things are -----------------------------------------------------------------------------------------
    def layout(self, rect, overview, camera):
        """The vellum on the table, the chart drawn on it, and how many canvas pixels a chart pixel takes."""
        tray = 300
        room = pygame.Rect(rect.x + 30, rect.y + 70, rect.width - tray - 60, rect.height - 120)
        world = Vector2(camera.world)
        scale = min(room.width / world.x, room.height / world.y)
        area = pygame.Rect(0, 0, round(world.x * scale), round(world.y * scale))
        area.center = room.center
        vellum = area.inflate(56, 56)
        return vellum, area, scale

    def tray_rects(self, rect):
        x = rect.right - 300
        return [pygame.Rect(x, rect.y + 90 + index * 190, 270, 170) for index in range(len(TOOLS))]

    def to_canvas(self, tile, area, scale):
        x, y = chart_point(Vector2(tile))
        return Vector2(area.x + x * scale, area.y + y * scale)

    def to_tile(self, point, area, scale):
        if not area.collidepoint(point):
            return None
        return Vector2((point[0] - area.x) / scale / TILE, (point[1] - area.y) / scale / TILE)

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
        return min(40.0, hours * per_hour)

    def tick(self, voyage):
        """Each frame: prick the track on the hour, take a fix by a port, and see a route laid here home."""
        if voyage.chart is not self.chart:
            self.chart, self.track, self.plan, self.divider = voyage.chart, [], None, None
            self.fix_hour = voyage.hours
        if voyage.docked or any(voyage.position.distance_to(port.position) < FIX_DISTANCE
                                for port in voyage.chart.ports):
            self.fix_hour = voyage.hours
        if not voyage.docked and (not self.track or voyage.hours - self.track[-1][0] >= 1):
            self.track.append((voyage.hours, Vector2(voyage.position)))
            del self.track[:-TRACK_HOURS]
        if voyage.docked and self.track:
            self.track = []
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
    def pick_tool(self, key):
        for tool, _, number, _ in TOOLS:
            if key == number:
                self.tool, self.divider = tool, None
                return True
        return False

    def click(self, voyage, point, rect, overview, camera, back=False):
        """A click on the table: a tool from the tray, or the tool in hand used on the chart."""
        vellum, area, scale = self.layout(rect, overview, camera)
        if back:
            if self.tool == "dividers" and self.divider is not None:
                self.divider = None
                return
            if voyage.route:
                voyage.route.pop()
                voyage.notice = "You take up your last mark."
            elif voyage.course is not None:
                voyage.clear_course("You take up your mark and take the helm.")
                self.plan = None
            self.replan(voyage)
            return
        for (tool, *_), tray in zip(TOOLS, self.tray_rects(rect)):
            if tray.collidepoint(point):
                self.tool, self.divider = tool, None
                return
        spot = self.to_tile(point, area, scale)
        if spot is None:
            return
        if self.tool == "dividers":
            self.divider = None if self.divider is not None and spot.distance_to(self.divider) < 0.5 else spot
            return
        if voyage.failed or voyage.docked:
            voyage.notice = "Cast off first: the chart table plans from where she lies at sea."
            return
        last = self.last_mark(voyage)
        spot, _ = self.laid(voyage, last, spot)
        if not voyage.chart.is_navigable(spot):
            voyage.notice = "That's ashore, or too close in: lay your mark on open water."
            return
        if voyage.course is not None and 1 + len(voyage.route) >= MOST_MARKS:
            voyage.notice = f"A route holds {MOST_MARKS} marks; that's as far ahead as you can plot."
            return
        voyage.set_course(spot, add=voyage.course is not None)
        self.replan(voyage)

    def last_mark(self, voyage):
        if voyage.course is None:
            return Vector2(voyage.position)
        return Vector2(voyage.route[-1] if voyage.route else voyage.course)

    def laid(self, voyage, last, spot):
        """Where a mark goes: onto the rhumb line when near one and that is still water."""
        on_line, wind = snapped(last, spot)
        if wind is not None and voyage.chart.is_navigable(on_line):
            return on_line, wind
        return Vector2(spot), None

    def replan(self, voyage):
        """The route as it stands, reckoned from where she is now."""
        if voyage.course is None:
            self.plan = None
            return
        marks = [Vector2(voyage.position), Vector2(voyage.course), *map(Vector2, voyage.route)]
        _, hours = self.reckon(voyage, marks)
        self.plan = {"start": voyage.hours, "hours": max(1.0, hours), "end": marks[-1]}

    # Drawing --------------------------------------------------------------------------------------------------
    def sheet(self, overview, size):
        """The chart on vellum: the overview faded warm, cached for its size."""
        key = (id(overview), size)
        if self._sheet is None or self._sheet[0] != key:
            chart = pygame.transform.smoothscale(overview, size)
            wash = pygame.Surface(size)
            wash.fill(VELLUM)
            wash.set_alpha(70)
            chart.blit(wash, (0, 0))
            self._sheet = (key, chart)
        return self._sheet[1]

    def draw(self, canvas, rect, overview, voyage, traffic, fonts, camera, cursor):
        vellum, area, scale = self.layout(rect, overview, camera)
        self.draw_table(canvas, rect)
        shadow = vellum.move(10, 12)
        pygame.draw.rect(canvas, (20, 12, 8), shadow, border_radius=6)
        pygame.draw.rect(canvas, VELLUM, vellum, border_radius=6)
        pygame.draw.rect(canvas, VELLUM_EDGE, vellum, 4, border_radius=6)
        canvas.blit(self.sheet(overview, area.size), area)
        clip = canvas.get_clip()
        canvas.set_clip(area)
        self.draw_rhumbs(canvas, area)
        to = lambda tile: self.to_canvas(tile, area, scale)
        self.draw_track(canvas, voyage, to, scale)
        self.draw_ports(canvas, voyage, traffic, fonts, to)
        self.draw_route(canvas, voyage, fonts, to)
        spot = self.to_tile(cursor, area, scale) if cursor is not None else None
        if spot is not None:
            if self.tool == "rule" and not voyage.docked and not voyage.failed:
                self.draw_pencil(canvas, voyage, fonts, to, spot)
            elif self.tool == "dividers":
                self.draw_dividers(canvas, voyage, fonts, to, spot)
        self.draw_ship(canvas, voyage, fonts, to, scale)
        canvas.set_clip(clip)
        self.draw_tray(canvas, rect, fonts)
        title = fonts["heading"].render("The chart table  ·  1 straightedge, 2 dividers  ·  right-click takes up  ·  "
                                        "M to return", True, ui.PARCHMENT)
        canvas.blit(title, title.get_rect(midtop=(rect.centerx - 150, rect.y + 18)))
        self.draw_summary(canvas, rect, voyage, fonts)

    def draw_table(self, canvas, rect):
        canvas.fill(ui.DESK[1], rect)
        for row in range(rect.y, rect.bottom, 46):
            shade = ui.DESK[2 + (row // 46) % 2]
            pygame.draw.rect(canvas, shade, (rect.x, row, rect.width, 44))
            pygame.draw.line(canvas, ui.DESK[0], (rect.x, row + 44), (rect.right, row + 44), 2)
            for grain in range(3):
                y = row + 9 + grain * 12
                pygame.draw.line(canvas, ui.DESK[1], (rect.x, y), (rect.right, y + (grain - 1) * 3), 1)

    def draw_rhumbs(self, canvas, area):
        """A great rose in the middle and eight about it on a ring, their 32 winds crossing the sheet."""
        centre = Vector2(area.center)
        ring = min(area.width, area.height) * 0.36
        reach = Vector2(area.size).length()
        roses = [centre] + [centre + along_bearing(index * 45) * ring for index in range(8)]
        lines = pygame.Surface(area.size, pygame.SRCALPHA)
        offset = Vector2(area.topleft)
        for rose in roses:
            for wind in range(WINDS):
                colour = BLACK_WIND if wind % 4 == 0 else GREEN_WIND if wind % 2 == 0 else RED_WIND
                alpha = 110 if wind % 4 == 0 else 80
                end = rose + along_bearing(wind * 360 / WINDS) * reach
                pygame.draw.line(lines, (*colour, alpha), rose - offset, end - offset, 1)
        canvas.blit(lines, area)
        for rose in roses[1:]:
            pygame.draw.circle(canvas, VELLUM_EDGE, rose, 6)
            pygame.draw.circle(canvas, RED_WIND, rose, 3)
        # The rose itself sits in the sheet's top right corner, out of the way of the sea.
        size = min(100, ring * 0.3)
        self.draw_rose(canvas, Vector2(area.right - size - 40, area.y + size + 40), size)

    def draw_rose(self, canvas, centre, size):
        """The wind rose: 32 points, the eight winds long and named by their initials, north a fleur."""
        for wind in reversed(range(WINDS)):
            length = size if wind % 4 == 0 else size * 0.7 if wind % 2 == 0 else size * 0.5
            width = size * (0.16 if wind % 4 == 0 else 0.11)
            ahead = along_bearing(wind * 360 / WINDS)
            side = Vector2(-ahead.y, ahead.x)
            tip = centre + ahead * length
            colour = BLACK_WIND if wind % 4 == 0 else GREEN_WIND if wind % 2 == 0 else RED_WIND
            for half, shade in ((1, colour), (-1, ui.PARCHMENT_SHADE)):
                pygame.draw.polygon(canvas, shade, (centre, tip, centre + side * width * half))
            pygame.draw.aalines(canvas, ui.INK, True, (centre + side * width, tip, centre - side * width))
        pygame.draw.circle(canvas, ui.BRASS, centre, size * 0.12)
        pygame.draw.circle(canvas, ui.INK, centre, size * 0.12, 2)
        font = ui.mark_font()
        for index, name in enumerate(WIND_NAMES):
            spot = centre + along_bearing(index * 45) * (size + 18)
            letter = font.render(name[0], True, RED_WIND if index == 0 else ui.INK)
            canvas.blit(letter, letter.get_rect(center=spot))

    def draw_track(self, canvas, voyage, to, scale):
        for _, position in self.track:
            pygame.draw.circle(canvas, ui.INK, to(position), 3)
            pygame.draw.circle(canvas, VELLUM, to(position), 1)
        doubt = self.doubt(voyage)
        if doubt > 0.5 and not voyage.docked:
            radius = doubt * TILE * scale
            here = to(voyage.position)
            for step in range(0, 360, 10):
                start, end = radians(step), radians(step + 5)
                pygame.draw.arc(canvas, ui.SEA_INK, (here.x - radius, here.y - radius, radius * 2, radius * 2),
                                start, end, 2)

    def draw_ports(self, canvas, voyage, traffic, fonts, to):
        for port in voyage.chart.ports:
            at = to(port.position)
            pygame.draw.circle(canvas, ui.INK, at, 8)
            pygame.draw.circle(canvas, ui.GREEN_INK if port in voyage.visited else ui.PARCHMENT, at, 5)
            label = fonts["label_small"].render(port.name, True, ui.INK)
            canvas.blit(label, label.get_rect(midleft=(at.x + 12, at.y)))
        for ship in traffic.ships:
            at = to(ship.position)
            pygame.draw.circle(canvas, ui.INK_SOFT, at, 4)

    def draw_route(self, canvas, voyage, fonts, to):
        if voyage.course is None:
            return
        marks = [Vector2(voyage.position), Vector2(voyage.course), *map(Vector2, voyage.route)]
        for start, end in zip(marks, marks[1:]):
            self.draw_leg(canvas, voyage, fonts, to, start, end, labelled=True)
        ui.draw_course(canvas, to(marks[0]), *(to(mark) for mark in marks[1:]))

    def draw_leg(self, canvas, voyage, fonts, to, start, end, labelled=False, pencil=False):
        """One leg: a ruled ink line (pencil while drawing), the boards if it runs into the wind, its label."""
        tiles, boards = self.leg_tiles(voyage, start, end)
        a, b = to(start), to(end)
        if not voyage.chart.can_sail_between(Vector2(start), Vector2(end)):
            pygame.draw.line(canvas, RED_WIND, a, b, 5)
        pygame.draw.line(canvas, ui.INK_FAINT if pencil else ui.INK, a, b, 2)
        if boards:
            (u1, len1), (u2, len2) = boards
            count = boards_for(a.distance_to(b))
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

    def draw_pencil(self, canvas, voyage, fonts, to, spot):
        last = self.last_mark(voyage)
        end, wind = self.laid(voyage, last, spot)
        self.draw_leg(canvas, voyage, fonts, to, last, end, pencil=True)
        ring = ui.BRASS_LIGHT if wind is not None else ui.INK_FAINT
        pygame.draw.circle(canvas, ui.INK, to(end), 10, 4)
        pygame.draw.circle(canvas, ring, to(end), 9, 2)
        self.draw_straightedge(canvas, to(last), to(end))

    def draw_straightedge(self, canvas, a, b):
        """The rule lying along the pencilled leg, just off it."""
        gap = b - a
        if gap.length() < 10:
            return
        ahead = gap.normalize()
        side = Vector2(-ahead.y, ahead.x)
        lo, hi = a - ahead * 40 + side * 8, b + ahead * 40 + side * 8
        rule = (lo, hi, hi + side * 26, lo + side * 26)
        pygame.draw.polygon(canvas, (164, 122, 74), rule)
        pygame.draw.polygon(canvas, ui.INK, rule, 2)
        for along in range(0, int((hi - lo).length()), 24):
            tick = lo + ahead * along
            pygame.draw.line(canvas, ui.INK, tick, tick + side * (10 if along % 120 == 0 else 6), 1)

    def draw_dividers(self, canvas, voyage, fonts, to, spot):
        first = self.divider if self.divider is not None else spot
        a, b = to(first), to(spot)
        hinge = (a + b) / 2 + Vector2(0, -max(60, a.distance_to(b) * 0.45))
        for leg in (a, b):
            pygame.draw.line(canvas, ui.INK, hinge, leg, 6)
            pygame.draw.line(canvas, ui.BRASS, hinge, leg, 3)
            pygame.draw.circle(canvas, ui.INK, leg, 3)
        pygame.draw.circle(canvas, ui.BRASS_DARK, hinge, 9)
        pygame.draw.circle(canvas, ui.BRASS_LIGHT, hinge, 5)
        if self.divider is None:
            words = "Click to set the dividers' first point"
        else:
            tiles = first.distance_to(spot)
            miles = tiles * KNOTS_PER_TILE_PER_SECOND
            words = f"{miles:.0f} miles  ·  about {tiles / self.speed(voyage):.0f} hours at her pace"
        label = fonts["small"].render(words, True, ui.INK)
        box = label.get_rect(midbottom=hinge - Vector2(0, 14))
        pygame.draw.rect(canvas, VELLUM, box.inflate(12, 4), border_radius=3)
        canvas.blit(label, box)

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

    def draw_tray(self, canvas, rect, fonts):
        for (tool, name, number, use), tray in zip(TOOLS, self.tray_rects(rect)):
            held = tool == self.tool
            pygame.draw.rect(canvas, ui.WOOD_DARK, tray, border_radius=8)
            pygame.draw.rect(canvas, ui.BRASS_LIGHT if held else ui.BRASS_DARK, tray, 4 if held else 2,
                             border_radius=8)
            centre = Vector2(tray.centerx, tray.y + 70)
            if tool == "rule":
                body = pygame.Rect(0, 0, 200, 28)
                body.center = centre
                pygame.draw.rect(canvas, (164, 122, 74), body)
                pygame.draw.rect(canvas, ui.INK, body, 2)
                for x in range(body.x + 8, body.right, 16):
                    pygame.draw.line(canvas, ui.INK, (x, body.y), (x, body.y + 8), 1)
            else:
                hinge = centre + Vector2(0, -40)
                for leg in (centre + Vector2(-40, 40), centre + Vector2(40, 40)):
                    pygame.draw.line(canvas, ui.INK, hinge, leg, 6)
                    pygame.draw.line(canvas, ui.BRASS, hinge, leg, 3)
                pygame.draw.circle(canvas, ui.BRASS_LIGHT, hinge, 7)
            ui.text(canvas, fonts["bold"], f"{number}  {name}", (tray.centerx, tray.bottom - 54),
                    ui.BRASS_LIGHT if held else ui.PARCHMENT, "midtop")
            ui.text(canvas, fonts["small"], use, (tray.centerx, tray.bottom - 26), ui.PARCHMENT_SHADE, "midtop")

    def draw_summary(self, canvas, rect, voyage, fonts):
        lines = []
        if voyage.course is not None:
            marks = [Vector2(voyage.position), Vector2(voyage.course), *map(Vector2, voyage.route)]
            miles, hours = self.reckon(voyage, marks)
            legs = len(marks) - 1
            lines.append(f"Your course: {legs} leg{'s' * (legs != 1)}, {miles:,.0f} miles, about {hours:.0f} hours")
            if self.plan is not None:
                lines.append(f"Make it in {self.plan['hours'] * REWARD_SLACK:.0f} hours and the crew will trust you")
        doubt = self.doubt(voyage) * KNOTS_PER_TILE_PER_SECOND
        if not voyage.docked:
            lines.append(f"Reckoned within {doubt:.0f} miles" if doubt >= 1 else "A sure fix on your position")
        lines.append(f"Her pace: about {self.speed(voyage) * KNOTS_PER_TILE_PER_SECOND:.1f} miles an hour")
        x, y = rect.right - 300, rect.y + 90 + len(TOOLS) * 190 + 10
        for line in lines:
            for part in wrap(fonts["small"], line, 270):
                ui.text(canvas, fonts["small"], part, (x, y), ui.PARCHMENT)
                y += 32
            y += 8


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
