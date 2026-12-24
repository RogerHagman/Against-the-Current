import os
import sys
import warnings
from pathlib import Path

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
# Windows stretches a program that doesn't say it knows the screen's scaling, which blurs every pixel.
os.environ.setdefault("SDL_WINDOWS_DPI_AWARENESS", "permonitorv2")
if __name__ == "__main__" and "--test-4x" in sys.argv:
    # The 4x test: read before the seas are built (seas.py), so the Red Sea is the one on tiles a quarter the size.
    os.environ["AGAINST_THE_CURRENT_TEST_4X"] = "1"
import pygame
from pygame import Vector2

import audio
import save
import ship_fx
import ships
import shipyard
import ui
from sky import WeatherLayer
from close import CloseView
from hold_ui import HoldPanel
import hold_scene
from rations_ui import RationsPanel
from ledger_ui import LedgerPanel
from menu import Menu
import seas
from slots_ui import SlotPanel
from nations import NATIONS, flag_image
from port_ui import PortScreen
from sailing import PortTraffic, Voyage, chart_for, game_steps
from job_card import JobCard
from place_card import PlaceCard, building_at
from ship_card import ShipCard, picked
from chart_blocks import Blocks
from chart_table import ChartTable, draw_harbour_flag
from terrain import FINE, TILE, Camera, WaterMotion, chart_point

PORT_HOURS_A_FRAME = 2.0  # how fast the hours your business in port takes run by, a frame at a time

TITLE = "Against the Current"
ICON = Path(__file__).resolve().parent / "assets" / "icon.png"  # from Roger's painting of the cog
LABEL_FLAGS = {}  # each nation's flag at the size port labels show it


def draw_port_labels(scene, voyage, fonts, camera):
    for port in voyage.chart.ports:
        if not voyage.on_charts(port.name):
            continue  # port fog: not on your charts yet
        if not camera.visible(chart_point(port.position), margin=40):
            continue
        x, y = camera.to_view(chart_point(port.position))
        dx, dy = voyage.sea.port(port.name).label_offset
        visited = port in voyage.visited
        image = fonts["bold"].render(port.name, True, ui.INK)
        nation = voyage.sea.port(port.name).nation
        if nation not in LABEL_FLAGS:
            LABEL_FLAGS[nation] = flag_image(NATIONS[nation], 3)
        flag = LABEL_FLAGS[nation]
        tag = image.get_rect(center=(x + dx, y + dy)).inflate(30 + flag.get_width() + 12, 10)
        if visited:
            tag.width += 26
        tag.clamp_ip(scene.get_rect().inflate(-12, -12))
        pygame.draw.rect(scene, ui.PARCHMENT, tag, border_radius=3)
        pygame.draw.rect(scene, ui.INK, tag, 3, border_radius=3)
        mark = scene.blit(flag, flag.get_rect(midleft=(tag.x + 14, tag.centery)))
        pygame.draw.rect(scene, ui.INK, mark.inflate(4, 4), 2)
        scene.blit(image, image.get_rect(midleft=(mark.right + 12, tag.centery)))
        if visited:
            right = tag.right - 12
            pygame.draw.lines(scene, ui.GREEN_INK, False,
                              ((right - 16, tag.centery), (right - 10, tag.centery + 7), (right, tag.centery - 9)), 4)


class Fleet:
    """Ship art by vessel key, built the first time each type is seen."""

    def __init__(self):
        self.arts = {}

    def __getitem__(self, key):
        if key not in self.arts:
            self.arts[key] = shipyard.art(key)
        return self.arts[key]


def draw_note(canvas, rect, fonts, text):
    """A parchment slip across the middle of the chart, for a moment's wait."""
    image = fonts["heading"].render(text, True, ui.INK)
    slip = image.get_rect(center=rect.center).inflate(80, 40)
    pygame.draw.rect(canvas, ui.PARCHMENT, slip, border_radius=6)
    pygame.draw.rect(canvas, ui.INK, slip, 4, border_radius=6)
    canvas.blit(image, image.get_rect(center=slip.center))


class SeaView:
    """One sea as the desk shows it: the painted chart, its camera and overview, the moving water, the
    merchant traffic between its ports, and its close view once asked for. Built the first time the
    voyage reaches the sea, and kept for the next visit. The traffic is the voyage's own (main() keeps
    every sea's, to move and to save), handed to the view to draw."""

    def __init__(self, chart, fonts, desk, traffic):
        self.chart = chart
        # The chart is painted in blocks kept on disk; only those near the view are held in memory.
        self.terrain = Blocks(chart, ui.chart_fonts(fonts))
        width, height = self.terrain.size
        self.camera = Camera((width, height), desk.chart_rect.size, chart.sea.bounds)
        factor = min(desk.chart_rect.width / width, (desk.chart_rect.height - 90) / height)
        self.overview = self.terrain.overview(factor).convert()
        self.water = WaterMotion(chart, self.terrain)
        if self.terrain.paintings is not None:
            from waves import WaveField
            self.water.waves = WaveField(chart)
        self.traffic = traffic
        self.close = None

    def close_view(self, prosperity, invested=None):
        if self.close is None:
            self.close = CloseView(self.chart, self.terrain, prosperity, invested)
            self.close.waves = self.water.waves
        return self.close


def draw_chart(scene, terrain, water, voyage, traffic, fleet, fonts, elapsed, camera, fx=None):
    offset = camera.offset
    if water.waves:
        water.draw_sea(scene, elapsed, voyage, offset)
    else:
        terrain.draw(scene, offset)
    water.draw(scene, elapsed, voyage.position, voyage.water_read_time, offset)
    # Each vessel: position, heading, art, how hard it is moving (0-1), and a phase to keep them out of step.
    vessels = [(ship.position, ship.heading, fleet[ship.vessel.key],
                ship.speed / ship.vessel.full_way if ship.destination else 0.0, index + 1, ship.flag)
               for index, ship in enumerate(traffic.ships)]
    vessels.append((voyage.position, voyage.heading, fleet[voyage.vessel.key],
                    voyage.speed / voyage.vessel.full_way, 0, voyage.flag))
    for wreck in voyage.wrecks():
        ui.draw_wreck(scene, camera.to_view(chart_point(wreck)))
    tile = chart_point(Vector2(1, 0))[0] - chart_point(Vector2())[0]
    for centre, radius, power, turning, churn, marked, name in voyage.race_signs():
        point = camera.to_view(chart_point(centre))
        ui.draw_race(scene, point, radius * tile, power, turning, elapsed, marked, churn)
    for name, centre, radius in voyage.shoal_signs():  # read in the water: the sands she would ground on
        ui.draw_shoal(scene, camera.to_view(chart_point(centre)), radius * tile, name, fonts["tiny"])
    for centre, radius in voyage.sign_marks():  # a harbour the water told of, roughly where it lies
        ui.draw_sign(scene, camera.to_view(chart_point(centre)), radius * tile, fonts["bold"])
    if voyage.course is not None:
        ui.draw_course(scene, camera.to_view(chart_point(voyage.position)),
                       *(camera.to_view(chart_point(mark)) for mark in (voyage.course, *voyage.route)))
        bound = next((port for port in voyage.chart.ports if port.name == voyage.bound_for), None)
        if bound is not None:  # the port the route ends at: she docks there on arriving
            draw_harbour_flag(scene, camera.to_view(chart_point(bound.position)), fonts,
                              f"Bound for {bound.name}")
    sight = voyage.sight()  # in fog, ships beyond it are hidden
    for position, heading, art, way, phase, flag in sorted(vessels, key=lambda vessel: vessel[0].y):
        if phase and position.distance_to(voyage.position) > sight:
            continue
        point = chart_point(position)
        if camera.visible(point, margin=120):
            motion = water.waves.motion(position, heading, FINE) if water.waves else None
            draw_vessel(scene, camera.to_view(point), art, heading, voyage.wind, elapsed, way, phase, flag, fx, motion)
    draw_port_labels(scene, voyage, fonts, camera)
    # One block beyond the view is readied each frame (painting, then its moving water), ahead of the ship.
    if terrain.prefetch(offset, scene.get_size()) is None:
        water.prefetch(offset, scene.get_size())


def draw_vessel(surface, point, art, heading, wind, elapsed, way, phase, flag, fx, motion=None):
    """One vessel; yours (phase 0) through ShipFx, with her trim and what is happening to her rig."""
    if phase == 0 and fx is not None:
        fx.draw(surface, point, art, heading, wind, elapsed, way, flag, motion)
    else:
        art.draw(surface, point, heading, wind, elapsed, way, phase, flag, motion=motion)


def display_window():
    """The display's window, to size, place and make full screen. (pygame-ce warns that drawing through
    this object is going away; the game only moves and sizes it.)"""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", DeprecationWarning)
        return pygame.Window.from_display_module()


# Opens a hidden window the way the game does, in a throwaway process. Some graphics drivers kill the program
# outright (an X error, not an exception) when they can't make an OpenGL context, so this is the only safe way
# to ask.
GL_PROBE = ("import os; os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'; import pygame; pygame.display.init(); "
            "pygame.display.set_mode((64, 64), pygame.SCALED | pygame.HIDDEN, vsync=1); pygame.quit()")


def choose_renderer():
    """Work round a graphics driver that can't open the game's window through GLX (as when a driver was updated
    and the machine not yet restarted): try EGL instead, and failing that draw in software. Returns what was
    chosen, or None when the window opens as usual. SDL_RENDER_DRIVER or SDL_VIDEO_X11_FORCE_EGL, if set,
    are left alone, so either can still be chosen by hand. Only Linux has GLX, and a packaged game has no
    Python to ask with: its sys.executable is the game itself."""
    if not sys.platform.startswith("linux") or getattr(sys, "frozen", False):
        return None
    if (os.environ.get("SDL_RENDER_DRIVER") or os.environ.get("SDL_VIDEO_X11_FORCE_EGL")
            or os.environ.get("SDL_VIDEODRIVER") == "dummy"):
        return None
    import subprocess

    def opens(**settings):
        try:
            probe = subprocess.run([sys.executable, "-c", GL_PROBE], capture_output=True, timeout=20,
                                   env={**os.environ, **settings})
        except (OSError, subprocess.SubprocessError):
            return True  # couldn't ask; open the window as usual
        return probe.returncode == 0

    if opens():
        return None
    if opens(SDL_VIDEO_X11_FORCE_EGL="1"):
        os.environ["SDL_VIDEO_X11_FORCE_EGL"] = "1"
        print("The graphics driver couldn't open a GLX window, so the game opens through EGL this time.")
        return "egl"
    os.environ["SDL_RENDER_DRIVER"] = "software"
    print("The graphics driver couldn't open an OpenGL window, so the game draws in software this time.")
    return "software"


def open_window(canvas_size, size=None):
    """The window. Its surface is the canvas itself, at the full design size: pygame's SCALED mode has SDL
    scale it to the window on the graphics card each time it is shown, letterboxed, and translate the
    mouse back to canvas pixels. Shown in step with the display's refresh (vsync) where the driver allows."""
    # Smooth scaling when the window is smaller than the canvas, as the old software scaling was.
    os.environ.setdefault("SDL_RENDER_SCALE_QUALITY", "linear")
    flags = pygame.SCALED | pygame.RESIZABLE
    try:
        canvas = pygame.display.set_mode(canvas_size, flags, vsync=1)
    except pygame.error:
        canvas = pygame.display.set_mode(canvas_size, flags)
    # Start the window as large as the desktop comfortably allows, never larger than the canvas.
    desktop = pygame.display.get_desktop_sizes()[0]
    scale = min(1, max(1, desktop[0] - 50) / canvas_size[0], max(1, desktop[1] - 100) / canvas_size[1])
    window = display_window()
    window.minimum_size = (canvas_size[0] // 4, canvas_size[1] // 4)  # SCALED would hold it at the canvas size
    window.size = size or tuple(max(1, round(side * scale)) for side in canvas_size)
    window.position = pygame.WINDOWPOS_CENTERED
    return canvas


def toggle_fullscreen(fullscreen):
    """Full screen at the desktop's own resolution, or back to the window. Returns the new state; a display
    that can't go full screen (the tests' dummy one) stays as it is."""
    window = display_window()
    try:
        if fullscreen:
            window.set_windowed()
        else:
            window.set_fullscreen(desktop=True)
    except pygame.error:
        return fullscreen
    return not fullscreen


def frame_rate():
    """Frames a second to aim for: the display's own refresh, so vsync and the clock agree."""
    rate = pygame.display.get_current_refresh_rate() if pygame.display.get_init() else 0
    return rate if 30 <= rate <= 240 else 60


def present():
    """Show the canvas: SDL uploads it and scales it to the window on the graphics card."""
    pygame.display.flip()


def choose_sea(canvas, fonts, saving=True):
    """The opening menu. Returns the chosen sea, the saved voyage (save.Saved) to continue, or None when
    the player quits."""
    numbered = saving and seas.TEST_4X  # save slots: on the 4x test first (Roger)
    saved = save.summary() if saving else None
    if numbered and not saved:
        filled = sum(1 for _, _, name, _, _ in save.slots() if name) + len(save.earlier())
        saved = f"{filled} saved voyage{'s' if filled != 1 else ''}" if filled else None
    menu = Menu(fonts, saved)
    slots = SlotPanel()
    clock = pygame.time.Clock()
    while True:
        clock.tick(30)
        for event in pygame.event.get():
            if slots.open:
                picked_slot = slots.handle(event, getattr(event, "pos", None))
                if picked_slot and picked_slot[0] == "load":
                    try:
                        return save.load_from_panel(picked_slot[1])
                    except save.SaveError as error:
                        slots.notice = str(error)
                elif picked_slot and picked_slot[0] == "rename":
                    try:
                        save.rename(picked_slot[1], picked_slot[2])
                    except (save.SaveError, OSError) as error:
                        slots.notice = f"Couldn't rename it ({error})."
                    slots.refresh()
                if event.type == pygame.QUIT:
                    return None
                continue
            choice = menu.handle(event, getattr(event, "pos", None))
            if choice is False:
                return None
            if choice:
                menu.draw(canvas, painting=True)
                present()
                if choice != "continue":
                    return choice
                if numbered:
                    slots.show("load")
                    continue
                try:
                    return save.load()
                except save.SaveError as error:
                    menu.refuse(str(error))
        menu.draw(canvas)
        slots.draw(canvas, fonts)
        present()


def main(sea=None, autopilot=None, saving=None):
    """Run the game. With no sea given, the opening menu asks which sea to start in, or offers to continue
    the saved voyage. An autopilot (benchmark.py) sails a scripted voyage instead of the player, and never
    touches the player's save. saving=False plays without reading or writing the save (save.py)."""
    saving = not autopilot if saving is None else saving
    numbered = saving and seas.TEST_4X  # save slots, on the 4x test first (Roger)
    choose_renderer()  # before the display starts: SDL reads which GL to use as it starts
    pygame.display.init()
    pygame.font.init()
    canvas_size = ui.CANVAS_SIZE
    pygame.display.set_icon(pygame.image.load(ICON))  # before the window opens, or Windows keeps pygame's own
    canvas = open_window(canvas_size, autopilot and autopilot.window)
    pygame.display.set_caption(TITLE)
    fps = frame_rate()

    fonts = ui.load_fonts()
    resumed = None
    if sea is None:
        sea = choose_sea(canvas, fonts, saving)
        if sea is None:
            pygame.quit()
            return
        if isinstance(sea, save.Saved):
            resumed, sea = sea, sea.home
    desk = ui.Desk()
    sound = audio.Soundboard(save.folder() if saving else None)
    fx = ship_fx.ShipFx()
    weather = WeatherLayer()  # the sky's rain, dust, gloom and lightning, over the chart
    show_overview = False
    show_close = False
    fleet = Fleet()
    desk.fleet = fleet
    port = PortScreen(desk)
    slots = SlotPanel()  # numbered saves, on the 4x test (F5 to save into one, F9 to take one up)
    hold = HoldPanel(desk)
    below = hold_scene.HoldScene(desk)  # the painted hold, from the sidebar's row of rooms
    rations = RationsPanel(desk)  # what the crew is given, opened with P
    book = LedgerPanel(desk)  # the captain's ledger
    card = ShipCard(desk)  # a merchant ship's card, opened with a click on her
    place = PlaceCard(desk)  # a building's card, opened with a click on it in the close view
    jobs_card = JobCard(desk)  # shown over everything when a guildhall job is done
    port.book = book
    clock = pygame.time.Clock()
    log = ui.ShipLog()
    book.log = log
    views = {}  # each sea's painted chart, by key, once the voyage reaches it
    traffics = {}  # and its merchant traffic, which keeps sailing whichever sea you're in
    home = sea  # where a fresh voyage sets out, after a wreck
    pictures = {}  # each other reached sea's overview for the chart table: its view's, or the one kept on disk

    def charted(voyage):
        """The other seas of her world the voyage has reached, for the chart table's seamless vellum: each chart
        with its painted overview, or None where it isn't painted yet (the table draws it plainly)."""
        found = []
        for key in traffics:
            other = save.SEA.get(key)
            if other is None or other is voyage.sea or not other.world or other.world != voyage.sea.world:
                continue
            chart = chart_for(other)
            if key in views:
                pictures[key] = views[key].overview
            elif key not in pictures:
                width, height = chart.size[0] * TILE, chart.size[1] * TILE
                factor = min(desk.chart_rect.width / width, (desk.chart_rect.height - 90) / height)
                picture = Blocks(chart, ui.chart_fonts(fonts)).overview(factor, paint=False)
                pictures[key] = picture.convert() if picture is not None else None
            found.append((chart, pictures[key]))
        return found

    def fresh_table():
        table = ChartTable()
        table.neighbours = charted
        return table

    def toggle_room(room):
        """Switch directly between cabin and chart, or return to deck or port."""
        nonlocal show_overview
        show_overview = not (show_overview and table.room == room and not port.open)
        below.open = False
        table.enter(room)
        if voyage.docked:
            port.open = not show_overview

    def use_skill(key, more=False):
        """A skill from the sidebar's row, clicked: the same as its key (Roger)."""
        if key == "reef":
            if voyage.vessel.sails:
                voyage.trim(1 if more else -1)
            return
        {"read_water": voyage.read_water, "bowlines": voyage.haul_bowlines, "ready_about": voyage.ready_about,
         "plot_beat": voyage.plot_beat, "all_hands": voyage.call_all_hands, "anchor": voyage.toggle_anchor,
         "repair": voyage.repair}[key]()

    def reach(chart):
        """The view of a sea the voyage has come to: its traffic set sailing the first time (shares can be
        held in any sea's ships, so the voyage's list of ventures grows), its chart painted once."""
        key = chart.sea.key
        if key not in traffics:
            traffics[key] = PortTraffic(chart)
            voyage.ventures.extend(traffics[key].ventures)
        if key not in views:
            views[key] = SeaView(chart, fonts, desk, traffics[key])
            # Build the close view now, while loading, not on the first Z (a 150 ms hitch mid-voyage).
            views[key].close_view(voyage.prosperity, voyage.funded_towns())
        views[key].traffic = traffics[key]
        pygame.display.set_caption(f"{TITLE} · {chart.sea.name}")
        return views[key]

    def take_up(saved):
        """Continue a saved voyage: its ship, its seas' traffic, its log."""
        nonlocal voyage, home, here, table
        voyage, home = saved.voyage, saved.home
        port.conversation, port.talk = None, (None, [])
        book.reader = None
        table = fresh_table()
        traffics.clear()
        traffics.update(saved.traffics)
        log.clear()
        log.entries[:] = saved.log[:log.size]
        log.last = voyage.notice
        here = reach(voyage.chart)
        here.camera.follow(voyage.position)
        port.open = voyage.docked is not None
        hold.open = book.open = rations.open = below.open = False
        card.shut()
        place.shut()

    def set_out_anew():
        """A fresh voyage never writes over the saved one: set it aside first, into Earlier voyages. If it
        can't be moved, this voyage isn't saved at all rather than risk the old one."""
        nonlocal saving
        if not saving:
            return
        try:
            shelved = save.set_aside()
        except OSError as error:
            saving = False
            voyage.notice = (f"Your saved voyage couldn't be set aside ({error.strerror or error}), so this "
                             "voyage won't be saved.")
            return
        if shelved:
            voyage.notice = "Your last voyage is kept safe in Earlier voyages."

    def keep_in(number):
        """Write the voyage into a numbered slot, named for where she is. Returns whether it was written."""
        try:
            save.save(voyage, home, traffics, log.entries, where=save.slot_path(number),
                      name=save.default_name(voyage))
        except OSError as error:
            slots.notice = f"The voyage could not be saved: {error.strerror or error}."
            return False
        return True

    def keep(notice=None):
        """Save the voyage; a wreck is never saved, so the last save stays to go back to."""
        if not saving or voyage.failed:
            return
        try:
            save.save(voyage, home, traffics, log.entries, name=save.default_name(voyage))
        except OSError as error:
            voyage.notice = f"The voyage could not be saved: {error.strerror or error}."
            return
        if notice:
            voyage.notice = notice

    voyage = here = None
    if resumed:
        take_up(resumed)
    else:
        table = fresh_table()
        start = chart_for(sea)
        traffics[sea.key] = PortTraffic(start)
        voyage = Voyage(start, ventures=list(traffics[sea.key].ventures))
        set_out_anew()
        if autopilot:
            autopilot.begin(voyage)
        here = reach(start)
    here.camera.follow(voyage.position)
    repeating = False
    fullscreen = False

    def chart_spot(point):
        """The chart position under a point on the canvas, in the view showing, or None."""
        x, y = point[0] - desk.chart_rect.x, point[1] - desk.chart_rect.y
        if show_close:
            view = here.close_view(voyage.prosperity, voyage.funded_towns())
            return view.position_at((x, y))
        ox, oy = here.camera.offset
        return Vector2((x + ox) / TILE, (y + oy) / TILE)

    def ship_places(ship):
        """Where a merchant ship floats on the canvas in the view showing, or None when she's out of it."""
        if show_close:
            place = here.close_view(voyage.prosperity, voyage.funded_towns()).screen_of(ship.position)
            if place is not None:
                place = (place[0], place[1] - 18)  # drawn twice the chart's size, so her middle stands higher
        else:
            point = chart_point(ship.position)
            place = here.camera.to_view(point) if here.camera.visible(point) else None
        return None if place is None else (place[0] + desk.chart_rect.x, place[1] + desk.chart_rect.y)

    try:
        while True:
            seconds = min(clock.tick(fps) / 1000, 0.05)  # real seconds: sound, effects and the view run on these
            ships.next_frame()
            events = pygame.event.get()
            if autopilot:
                events = autopilot.frame(voyage, events)
            for event in events:
                if event.type == pygame.QUIT:
                    keep()
                    return
                if slots.open:
                    picked_slot = slots.handle(event, getattr(event, "pos", None))
                    if picked_slot and picked_slot[0] == "save":
                        number = picked_slot[1]
                        if keep_in(number):
                            slots.shut()
                            voyage.notice = f"Voyage saved in slot {number}."
                    elif picked_slot and picked_slot[0] == "load":
                        try:
                            saved = save.load_from_panel(picked_slot[1])
                        except save.SaveError as error:
                            slots.notice = str(error)
                        else:
                            take_up(saved)
                            slots.shut()
                    elif picked_slot and picked_slot[0] == "rename":
                        try:
                            save.rename(picked_slot[1], picked_slot[2])
                        except (save.SaveError, OSError) as error:
                            slots.notice = f"Couldn't rename it ({error})."
                        slots.refresh()
                    continue
                if book.reader and not (event.type == pygame.KEYDOWN and event.key == pygame.K_F11):
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        book.handle_click(event.pos)
                    elif event.type == pygame.KEYDOWN:
                        book.handle_key(event, voyage)
                    continue
                if jobs_card.open(voyage):  # a job just done: its card takes the first click or key
                    if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                        jobs_card.handle_click(voyage)
                        continue
                    if event.type == pygame.KEYDOWN and jobs_card.handle_key(event, voyage):
                        continue
                if (event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and desk.helm_box.collidepoint(event.pos)
                        and not (card.open or place.open or book.open or rations.open or hold.open or below.open
                                 or port.open or show_overview or voyage.failed)):
                    command = next((key for key, area in desk.helm_buttons.items() if area.collidepoint(event.pos)), None)
                    if command is None:
                        continue
                    event = pygame.event.Event(pygame.KEYDOWN, key=command, mod=0)
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    point = event.pos
                    if card.open:
                        card.handle_click(point, voyage)
                    elif place.open:
                        place.handle_click(point)
                    elif book.open:
                        book.handle_click(point)
                    elif rations.open:
                        rations.handle_click(point, voyage)
                    elif hold.open:
                        hold.handle_click(point, voyage)
                    elif desk.skill_at(point) and not voyage.failed and not (port.open and voyage.docked):
                        use_skill(desk.skill_at(point))  # the sidebar's skills answer a click as their keys do
                    elif desk.hold_rect.collidepoint(point) and not voyage.failed:
                        if hold_scene.present() and desk.dials is not None:
                            below.open = not below.open  # down into the hold
                            show_overview = False
                            if voyage.docked:  # in port, the port's screens step aside for it, as for the cabin
                                port.open = not below.open
                        else:
                            hold.open = True
                    elif below.open and desk.chart_rect.collidepoint(point):
                        prop = below.click(point)
                        if prop == "deck":
                            below.open = False
                            port.open = voyage.docked is not None
                        elif prop == "rations":
                            rations.open = True
                        elif prop == "goods":
                            hold.open = True
                    elif (show_close and not (show_overview or port.open or below.open or voyage.failed)
                          and desk.labels_button.collidepoint(point)):
                        desk.building_labels = not desk.building_labels
                    elif (room := desk.room_at(point)) and not voyage.failed and (not port.open or voyage.docked):
                        toggle_room(room)
                    elif port.open and voyage.docked:
                        every = bool(pygame.key.get_mods() & pygame.KMOD_SHIFT)
                        port.handle_click(point, every, voyage, here.traffic.ventures)
                    elif show_overview and desk.chart_rect.collidepoint(point) and not voyage.failed:
                        action = table.click(voyage, point, desk.chart_rect, here.overview, here.camera)
                        if action in ("ledger", "Log"):
                            book.toggle()
                            if table.room == "cabin":
                                book.page = "Assets" if action == "ledger" else action
                        elif action == "hold":
                            hold.open = True
                        elif action == "rations":
                            rations.open = True
                        elif action == "deck":
                            toggle_room("cabin")
                    elif desk.chart_rect.collidepoint(point) and not voyage.failed:
                        ship = picked(here.traffic.ships, ship_places, point)
                        if ship is not None:
                            card.show(ship)
                        elif show_close and not port.open and (spot := building_at(
                                here.close_view(voyage.prosperity, voyage.funded_towns()),
                                (point[0] - desk.chart_rect.x, point[1] - desk.chart_rect.y))):
                            place.show(*spot)
                        elif (spot := chart_spot(point)) is not None and not port.open:
                            # Steer for where you clicked; with Shift held, lay it as the route's next mark.
                            voyage.set_course(spot, add=bool(pygame.key.get_mods() & pygame.KMOD_SHIFT))
                busy = card.open or place.open or book.open or rations.open or hold.open or (port.open and voyage.docked)
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 3 and not busy:
                    if desk.skill_at(event.pos) == "reef" and not voyage.failed and not (port.open and voyage.docked):
                        use_skill("reef", more=True)  # a right-click on the reef shakes one out
                    elif show_overview and not port.open:
                        table.click(voyage, event.pos, desk.chart_rect, here.overview, here.camera, back=True)
                    else:
                        voyage.clear_course("You let go of your mark and take the helm.")
                # The chart table open and nothing over it: the wheel zooms the chart, the middle button pans it.
                on_table = (show_overview and not port.open and table.room == "table" and not busy
                            and not jobs_card.open(voyage))
                if event.type == pygame.MOUSEWHEEL and on_table:
                    # pygame-ce gives the wheel's place from 2.5.8; before that, the cursor's.
                    at = event.dict.get("pos") or pygame.mouse.get_pos()
                    table.zoom_at(at, event.y, desk.chart_rect, here.overview, here.camera)  # never a reef here
                elif event.type == pygame.MOUSEWHEEL and not busy and voyage.vessel.sails and not voyage.failed:
                    voyage.trim(1 if event.y > 0 else -1)  # the wheel shakes out a reef, or takes one in
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 2 and on_table:
                    table.start_drag(event.pos, desk.chart_rect, here.overview, here.camera)
                if event.type == pygame.MOUSEMOTION and table.grab is not None:
                    if on_table and event.buttons[1]:
                        table.drag_to(event.pos, desk.chart_rect, here.overview, here.camera)
                    else:  # let go out of the window, or the view gone from under it
                        table.end_drag()
                if event.type == pygame.MOUSEBUTTONUP and event.button == 2:
                    table.end_drag()  # wherever it is let go
                if event.type != pygame.KEYDOWN:
                    continue
                if event.key == pygame.K_F11:
                    fullscreen = toggle_fullscreen(fullscreen)
                elif (port.conversation and port.open and voyage.docked and not (hold.open or rations.open or book.open)
                      and event.key in (pygame.K_ESCAPE, pygame.K_l)):
                    port.handle_key(event, voyage, here.traffic.ventures)
                elif event.key == pygame.K_h and not voyage.failed:
                    hold.open = not hold.open
                    book.open = rations.open = False
                    card.shut()
                    place.shut()
                elif event.key == pygame.K_l and not voyage.failed:
                    book.toggle()
                    hold.open = rations.open = False
                    card.shut()
                    place.shut()
                elif event.key == pygame.K_p and not voyage.failed:
                    rations.open = not rations.open
                    hold.open = book.open = False
                    card.shut()
                    place.shut()
                elif event.key == pygame.K_ESCAPE:
                    if card.open:
                        card.shut()
                    elif place.open:
                        place.shut()
                    elif book.open:
                        book.open = False
                    elif rations.open:
                        rations.open = False
                    elif hold.open:
                        hold.open = False
                    elif below.open:
                        below.open = False
                        port.open = voyage.docked is not None
                    elif show_overview and not port.open:
                        toggle_room(table.room)
                    elif port.open:
                        port.open = False
                    else:
                        keep()
                        return
                elif event.key == pygame.K_v:
                    voyage.notice = sound.cycle_volume()
                elif event.key == pygame.K_F5 and numbered and saving and not voyage.failed:
                    slots.show("save")
                elif event.key == pygame.K_F9 and numbered and saving:
                    slots.show("load")
                elif event.key == pygame.K_F5:
                    keep("Voyage saved.")
                elif event.key == pygame.K_F9 and saving:
                    try:
                        take_up(save.load())
                    except save.SaveError as error:
                        voyage.notice = str(error)
                    else:
                        voyage.notice = f"Back to your saved voyage: {save.summary_of(voyage)}."
                elif event.key == pygame.K_e:
                    port.conversation, port.talk = None, (None, [])
                    voyage.toggle_dock()
                    port.open = voyage.docked is not None
                    if voyage.docked:
                        keep()  # quietly, each time you make port
                elif event.key == pygame.K_t and voyage.docked:
                    port.open = not port.open
                    show_overview = False
                elif event.key in (pygame.K_m, pygame.K_i) and (not port.open or voyage.docked) and not voyage.failed:
                    toggle_room("table" if event.key == pygame.K_m else "cabin")
                elif event.key == pygame.K_BACKSPACE and on_table:
                    table.enter("cabin")
                elif on_table and not voyage.failed and event.key == pygame.K_3:
                    table.turn_glass(voyage)
                elif on_table and not voyage.failed and table.pick_tool(pygame.key.name(event.key)):
                    pass
                elif (event.key == pygame.K_n and show_close and not (busy or below.open or show_overview or voyage.failed)):
                    desk.building_labels = not desk.building_labels
                elif event.key == pygame.K_z and not port.open:
                    # The close view: the water round the ship four times nearer, ports drawn in full.
                    show_close = not show_close
                    place.shut()
                    if show_close:
                        here.close_view(voyage.prosperity, voyage.funded_towns()).origin = None
                elif card.open:
                    card.handle_key(event, here.traffic, voyage)
                elif book.open:
                    book.handle_key(event, voyage)
                elif rations.open:
                    rations.handle_key(event, voyage)
                elif hold.open:
                    hold.handle_key(event, voyage)
                elif port.open and voyage.docked:
                    port.handle_key(event, voyage, here.traffic.ventures)
                elif event.key in (pygame.K_UP, pygame.K_DOWN) and voyage.vessel.sails:
                    voyage.trim(1 if event.key == pygame.K_UP else -1)
                elif event.key in (pygame.K_SPACE, pygame.K_a):
                    voyage.toggle_anchor()
                elif event.key == pygame.K_c:
                    voyage.read_water()
                elif event.key == pygame.K_w:
                    voyage.haul_bowlines()
                elif event.key == pygame.K_b:
                    voyage.plot_beat()
                elif event.key == pygame.K_q:
                    voyage.call_all_hands()
                elif event.key == pygame.K_k:
                    voyage.ready_about()
                elif event.key == pygame.K_r:
                    voyage.repair()
                elif event.key == pygame.K_RETURN and voyage.failed:
                    table = fresh_table()
                    start = chart_for(home)
                    voyage = Voyage(start, ventures=[venture for traffic in traffics.values()
                                                     for venture in traffic.ventures])
                    # The merchants of every sea already sailed keep trading there, so the new voyage
                    # keeps books on those ports too.
                    for key in traffics:
                        voyage.meet(save.SEA[key])
                    set_out_anew()
                    here = reach(start)
                    port.open = hold.open = book.open = rations.open = False
                    card.shut()
                    place.shut()
                    here.camera.follow(voyage.position)
                    log.clear()

            port_open = port.open and voyage.docked is not None
            if not port_open:
                port.conversation = None
            # Holding a key in the port screen or the hold keeps trading; in the ledger, keeps turning marks.
            trading = slots.open or port_open or hold.open or book.open or card.open or place.open or rations.open
            repeat = trading and not (book.reader or port.conversation)
            if repeat != repeating:
                pygame.key.set_repeat(*((380, 90) if repeat else (0, 0)))
                repeating = repeat
            keys = pygame.key.get_pressed()
            if seconds:
                steering = not (trading or below.open)
                # The game itself runs on game hours, at the game speed, in short steps. In port the clock stands
                # still but for the hours your business there takes, run a couple at a time so you see them pass.
                passing = game_steps(seconds)
                if voyage.docked is not None:
                    limit = PORT_HOURS_A_FRAME
                    if port.conversation:
                        limit = port.conversation.time_step(voyage, limit)
                    passing = game_steps(voyage.pass_port_time(limit), speed=1.0)
                for hours in passing:
                    voyage.update(hours, (int(keys[pygame.K_RIGHT]) - int(keys[pygame.K_LEFT])) * steering,
                                  keys[pygame.K_UP] and steering, keys[pygame.K_DOWN] and steering,
                                  row=steering and keys[pygame.K_o],
                                  sprint=keys[pygame.K_LSHIFT] or keys[pygame.K_RSHIFT])
                    for traffic in traffics.values():
                        for notice in traffic.update(hours, voyage.markets, voyage.account, voyage.crowns,
                                                      voyage):
                            voyage.tell("ventures", notice)
                paddling = bool(keys[pygame.K_UP] and steering and not voyage.vessel.sails)
                sound.update(voyage, seconds, audio.Scene(port.key if port_open else None, paddling))
                fx.update(voyage, seconds, fleet[voyage.vessel.key])
            table.tick(voyage)
            log.watch(voyage)
            if voyage.chart is not here.chart:
                # Sailed off the chart's edge into the next sea: paint it the first time, and pick up there.
                arrived = voyage.chart.sea
                if arrived.key not in views:
                    draw_note(canvas, desk.chart_rect, fonts, f"Painting {arrived.name}...")
                    present()
                here = reach(voyage.chart)
                clock.tick()
                here.camera.follow(voyage.position)
                if show_close:
                    here.close_view(voyage.prosperity, voyage.funded_towns()).origin = None
            here.camera.follow(voyage.position, seconds)
            cursor = pygame.mouse.get_pos()
            scene = canvas.subsurface(desk.chart_rect)
            elapsed = pygame.time.get_ticks() / 1000
            # The chart table covers the whole chart, so the sea under it isn't drawn; the chart's blocks are
            # still readied ahead of the ship.
            covered = show_overview and not port_open
            reading = "reader" if book.reader else "news" if book.open and book.page == "News" else None
            if book.reader and len(book.reader.notes) > 1:
                reading = "notes"
            if port.conversation and not (book.open or book.reader or hold.open or rations.open):
                reading = "inn"
            if port_open and port.key == "charthouse" and not (book.open or book.reader or hold.open or rations.open):
                reading = "charthouse"
            if show_close:
                close_view = here.close_view(voyage.prosperity, voyage.funded_towns())
                close_view.update_towns(voyage.prosperity, voyage.funded_towns())
                close_view.follow(voyage.position, close_view.view_size(scene), seconds)
                desk.draw(canvas, voyage, log, port_open, fullscreen, close_view.bounds(scene), close=True,
                          hold_open=hold.open, ledger_open=book.open, rations_open=rations.open, reading=reading)
            else:
                desk.draw(canvas, voyage, log, port_open, fullscreen, here.camera.bounds(), hold_open=hold.open,
                          ledger_open=book.open, rations_open=rations.open, reading=reading)
            if covered:
                if not show_close and here.terrain.prefetch(here.camera.offset, scene.get_size()) is None:
                    here.water.prefetch(here.camera.offset, scene.get_size())
            elif show_close:
                close_view.draw(scene, voyage, here.traffic, fleet, fonts, elapsed, seconds, fx,
                                building_labels=desk.building_labels)
                for wreck in voyage.wrecks():
                    if (wreck_at := close_view.screen_of(wreck)) is not None:
                        ui.draw_wreck(scene, wreck_at)
                for centre, radius, power, turning, churn, marked, name in voyage.race_signs():
                    at, edge = close_view.screen_of(centre), close_view.screen_of(centre + Vector2(radius, 0))
                    if at is not None and edge is not None:
                        ui.draw_race(scene, at, edge[0] - at[0], power, turning, elapsed, marked, churn)
                for name, centre, radius in voyage.shoal_signs():
                    at, edge = close_view.screen_of(centre), close_view.screen_of(centre + Vector2(radius, 0))
                    if at is not None and edge is not None:
                        ui.draw_shoal(scene, at, edge[0] - at[0], name, fonts["tiny"])
                for centre, radius in voyage.sign_marks():
                    at, edge = close_view.screen_of(centre), close_view.screen_of(centre + Vector2(radius, 0))
                    if at is not None and edge is not None:
                        ui.draw_sign(scene, at, edge[0] - at[0], fonts["bold"])
                if voyage.course is not None:
                    ship_at = close_view.screen_of(voyage.position)
                    if ship_at is not None:
                        ui.draw_course(scene, ship_at, *(close_view.screen_of(mark)
                                                         for mark in (voyage.course, *voyage.route)))
                    bound = next((port for port in voyage.chart.ports if port.name == voyage.bound_for), None)
                    bound_at = close_view.screen_of(bound.position) if bound is not None else None
                    if bound_at is not None:
                        draw_harbour_flag(scene, bound_at, fonts, f"Bound for {bound.name}")
                ship_at = close_view.screen_of(voyage.position)
                beside = close_view.screen_of(voyage.position + Vector2(1, 0))
                tile_size = beside[0] - ship_at[0] if ship_at is not None and beside is not None else None
                weather.draw(scene, voyage, elapsed, ship_at, tile_size)
            else:
                draw_chart(scene, here.terrain, here.water, voyage, here.traffic, fleet, fonts, elapsed, here.camera, fx)
                ship_at = here.camera.to_view(chart_point(voyage.position))
                tile_size = chart_point(Vector2(1, 0))[0] - chart_point(Vector2())[0]
                weather.draw(scene, voyage, elapsed, ship_at, tile_size)
            if not (covered or port_open or voyage.failed or below.open or hold.open or rations.open or book.open
                    or book.reader or card.open or place.open or jobs_card.open(voyage)):
                desk.draw_helm(canvas, voyage, show_close)
            if covered:
                table.draw(canvas, desk.chart_rect, here.overview, voyage, here.traffic, fonts, here.camera, cursor)
            if port_open:
                port.draw(canvas, voyage, here.traffic.ventures, cursor)
            elif voyage.failed:
                desk.draw_failed(canvas, voyage)
            if below.open and not voyage.failed and not port_open:
                below.draw(canvas, voyage, fonts, cursor)
            if hold.open and not voyage.failed:
                hold.draw(canvas, voyage, cursor)
            if rations.open and not voyage.failed:
                rations.draw(canvas, voyage, cursor)
            if (book.open or book.reader) and not voyage.failed:
                book.draw(canvas, voyage, cursor)
            if card.open and not voyage.failed and not port_open:
                card.draw(canvas, voyage, fleet, cursor)
            if place.open and not voyage.failed and not port_open:
                place.draw(canvas, voyage, cursor)
            if jobs_card.open(voyage) and not voyage.failed:
                jobs_card.draw(canvas, voyage)
            desk.draw_tips(canvas, cursor)
            slots.draw(canvas, fonts)
            present()
    finally:
        if autopilot:
            autopilot.finish(fps)
        pygame.quit()


def note_crash():
    """Write the error that is stopping the game to crash.txt beside the saves, so a player without a console
    has something to send. Each crash replaces the last. Never raises: the real error must still come out."""
    import traceback
    from datetime import datetime
    from __version__ import __version__
    try:
        folder = save.folder()
        folder.mkdir(parents=True, exist_ok=True)
        (folder / "crash.txt").write_text(f"{TITLE} {__version__} on {sys.platform}, {datetime.now():%Y-%m-%d %H:%M}"
                                          f"\n\n{traceback.format_exc()}", encoding="utf-8")
    except OSError:
        pass


def keep_test_apart():
    """The 4x test saves and paints in folders of its own, inside the usual ones, so the player's own voyage
    and painted charts are never read or written by it."""
    import terrain
    os.environ["AGAINST_THE_CURRENT_SAVES"] = str(save.folder() / "4x test")
    os.environ["AGAINST_THE_CURRENT_CACHE"] = str(terrain.cache_dir() / "4x test")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=TITLE)
    parser.add_argument("--benchmark", action="store_true",
                        help="play a scripted voyage for about half a minute and report how smoothly it ran")
    parser.add_argument("--frames", type=int, default=1700, help="benchmark length in frames")
    parser.add_argument("--headless", action="store_true", help="benchmark without opening a window")
    parser.add_argument("--window", help="benchmark in a window of this size, such as 1920x1080")
    parser.add_argument("--report", metavar="FOLDER", help="write the benchmark's report here, not beside the game")
    parser.add_argument("--sea", help="benchmark on this sea (its key, such as baltic), from its launch point")
    parser.add_argument("--test-4x", action="store_true",
                        help="play the 4x test: the Red Sea on tiles a quarter the size, with its own saves "
                             "(a '4x test' folder beside the usual ones), so your voyage is never touched")
    options = parser.parse_args()
    if options.test_4x:
        keep_test_apart()
    try:
        if options.benchmark:
            import benchmark
            window = tuple(int(side) for side in options.window.split("x")) if options.window else None
            benchmark.run(options.frames, options.headless, window, options.report, options.sea)
        else:
            main()
    except Exception:
        note_crash()
        raise
