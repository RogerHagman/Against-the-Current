import os

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame
from pygame import Vector2

import shipyard
import ui
from close import CloseView
from hold_ui import HoldPanel
from menu import Menu
from port_ui import PortScreen
from sailing import PortTraffic, Voyage, chart_for
from terrain import Camera, WaterMotion, chart_point, paint_chart

TITLE = "Against the Current"
WINDOW_BACK = (6, 10, 14)


def draw_port_labels(scene, voyage, fonts, camera):
    for port in voyage.chart.ports:
        if not camera.visible(chart_point(port.position), margin=40):
            continue
        x, y = camera.to_view(chart_point(port.position))
        dx, dy = voyage.sea.port(port.name).label_offset
        visited = port in voyage.visited
        image = fonts["bold"].render(port.name, True, ui.INK)
        tag = image.get_rect(center=(x + dx, y + dy)).inflate(30, 10)
        if visited:
            tag.width += 26
        tag.clamp_ip(scene.get_rect().inflate(-12, -12))
        pygame.draw.rect(scene, ui.PARCHMENT, tag, border_radius=3)
        pygame.draw.rect(scene, ui.INK, tag, 3, border_radius=3)
        scene.blit(image, image.get_rect(midleft=(tag.x + 15, tag.centery)))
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
    voyage reaches the sea, and kept for the next visit."""

    def __init__(self, chart, fonts, desk):
        self.chart = chart
        self.painted = paint_chart(chart, ui.chart_fonts(fonts))
        self.terrain = self.painted.surface.convert()
        self.camera = Camera(self.terrain.get_size(), desk.chart_rect.size, chart.sea.bounds)
        factor = min(desk.chart_rect.width / self.terrain.get_width(),
                     (desk.chart_rect.height - 90) / self.terrain.get_height())
        self.overview = pygame.transform.smoothscale_by(self.terrain, factor)
        self.water = WaterMotion(chart, self.painted)
        self.traffic = PortTraffic(chart)
        self.close = None

    def close_view(self, prosperity):
        if self.close is None:
            self.close = CloseView(self.chart, self.painted, prosperity)
        return self.close


def draw_chart(scene, terrain, water, voyage, traffic, fleet, fonts, elapsed, camera):
    offset = camera.offset
    scene.blit(terrain, (0, 0), (offset, scene.get_size()))
    water.draw(scene, elapsed, voyage.position, voyage.water_read_time, offset)
    # Each vessel: position, heading, art, how hard it is moving (0-1), and a phase to keep them out of step.
    vessels = [(ship.position, ship.heading, fleet[ship.vessel.key],
                ship.speed / ship.vessel.full_way if ship.destination else 0.0, index + 1)
               for index, ship in enumerate(traffic.ships)]
    vessels.append((voyage.position, voyage.heading, fleet[voyage.vessel.key],
                    voyage.speed / voyage.vessel.full_way, 0))
    for position, heading, art, way, phase in sorted(vessels, key=lambda vessel: vessel[0].y):
        point = chart_point(position)
        if camera.visible(point, margin=120):
            art.draw(scene, camera.to_view(point), heading, voyage.wind, elapsed, way, phase)
    draw_port_labels(scene, voyage, fonts, camera)


def draw_overview(canvas, rect, overview, voyage, traffic, fonts, camera):
    """The whole chart at a glance: ports, ships, and the part of the sea the desk is showing."""
    canvas.fill(ui.NIGHT, rect)
    scale = overview.get_width() / camera.world.x
    area = overview.get_rect(center=rect.center)
    canvas.blit(overview, area)
    to_overview = lambda point: (area.x + point[0] * scale, area.y + point[1] * scale)
    x, y = to_overview(camera.offset)
    pygame.draw.rect(canvas, ui.BRASS_LIGHT, (x, y, camera.view.x * scale, camera.view.y * scale), 4)
    for port in voyage.chart.ports:
        px, py = to_overview(chart_point(port.position))
        pygame.draw.circle(canvas, ui.INK, (px, py), 9)
        pygame.draw.circle(canvas, ui.GREEN_INK if port in voyage.visited else ui.PARCHMENT, (px, py), 6)
        label = fonts["bold"].render(port.name, True, ui.INK)
        tag = label.get_rect(midleft=(px + 16, py)).inflate(18, 4)
        pygame.draw.rect(canvas, ui.PARCHMENT, tag, border_radius=3)
        pygame.draw.rect(canvas, ui.INK, tag, 2, border_radius=3)
        canvas.blit(label, label.get_rect(center=tag.center))
    for ship in traffic.ships:
        sx, sy = to_overview(chart_point(ship.position))
        pygame.draw.circle(canvas, ui.INK, (sx, sy), 6)
        pygame.draw.circle(canvas, ui.BRASS, (sx, sy), 4)
    # You: an arrow along your heading, in red.
    px, py = to_overview(chart_point(voyage.position))
    ahead = Vector2(1, 0).rotate(voyage.heading)
    across = Vector2(-ahead.y, ahead.x)
    tip = Vector2(px, py) + ahead * 16
    points = (tip, Vector2(px, py) - ahead * 10 + across * 10, Vector2(px, py) - ahead * 4,
              Vector2(px, py) - ahead * 10 - across * 10)
    pygame.draw.polygon(canvas, ui.RUBRIC, points)
    pygame.draw.polygon(canvas, ui.INK, points, 3)
    banner = fonts["heading"].render("The whole chart  ·  M to return", True, ui.PARCHMENT)
    canvas.blit(banner, banner.get_rect(midtop=(rect.centerx, rect.y + 18)))


def viewport_for(window_size, canvas_size):
    factor = min(window_size[0] / canvas_size[0], window_size[1] / canvas_size[1])
    viewport = pygame.Rect(0, 0, max(1, round(canvas_size[0] * factor)), max(1, round(canvas_size[1] * factor)))
    viewport.center = window_size[0] // 2, window_size[1] // 2
    return viewport


def game_point(position, viewport, canvas_size):
    x, y = position
    return ((x - viewport.x) * canvas_size[0] / viewport.width, (y - viewport.y) * canvas_size[1] / viewport.height)


def present(window, canvas, scaled=None):
    """Scale the canvas into the window, letterboxed. Returns the scaled surface for reuse."""
    canvas_size = canvas.get_size()
    viewport = viewport_for(window.get_size(), canvas_size)
    image = canvas
    if viewport.size != canvas_size:
        if scaled is None or scaled.get_size() != viewport.size:
            scaled = pygame.Surface(viewport.size).convert()
        image = pygame.transform.smoothscale(canvas, viewport.size, scaled)
    if viewport.size != window.get_size():
        window.fill(WINDOW_BACK)
    window.blit(image, viewport)
    pygame.display.flip()
    return scaled


def choose_sea(window, canvas, fonts):
    """The opening menu. Returns the chosen sea, or None when the player quits."""
    menu = Menu(fonts)
    clock = pygame.time.Clock()
    scaled = None
    while True:
        clock.tick(30)
        viewport = viewport_for(window.get_size(), canvas.get_size())
        for event in pygame.event.get():
            position = getattr(event, "pos", None)
            choice = menu.handle(event, position and game_point(position, viewport, canvas.get_size()))
            if choice is False:
                return None
            if choice:
                menu.draw(canvas, painting=True)
                present(window, canvas)
                return choice
        menu.draw(canvas)
        scaled = present(window, canvas, scaled)


def main(sea=None):
    """Run the game. With no sea given, the opening menu asks which sea to start in."""
    pygame.display.init()
    pygame.font.init()
    canvas_size = ui.CANVAS_SIZE
    desktop = pygame.display.get_desktop_sizes()[0]
    scale = min(1, max(1, desktop[0] - 50) / canvas_size[0], max(1, desktop[1] - 100) / canvas_size[1])
    windowed_size = tuple(max(1, round(side * scale)) for side in canvas_size)
    window = pygame.display.set_mode(windowed_size, pygame.RESIZABLE)
    pygame.display.set_caption(TITLE)

    fonts = ui.load_fonts()
    canvas = pygame.Surface(canvas_size).convert()
    if sea is None:
        sea = choose_sea(window, canvas, fonts)
        if sea is None:
            pygame.quit()
            return
    pygame.display.set_caption(f"{TITLE} · {sea.name}")
    desk = ui.Desk()
    start = chart_for(sea)
    views = {sea.key: SeaView(start, fonts, desk)}
    here = views[sea.key]
    show_overview = False
    show_close = False
    fleet = Fleet()
    port = PortScreen(desk)
    hold = HoldPanel(desk)
    clock = pygame.time.Clock()
    log = ui.ShipLog()
    # Shares can be held in any sea's ships; the list grows as the voyage reaches new seas.
    voyage = Voyage(start, ventures=list(here.traffic.ventures))
    here.camera.follow(voyage.position)
    repeating = False
    fullscreen = False
    scaled = None

    try:
        while True:
            seconds = min(clock.tick(60) / 1000, 0.05)
            events = pygame.event.get()
            viewport = viewport_for(window.get_size(), canvas_size)
            for event in events:
                if event.type == pygame.QUIT:
                    return
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    point = game_point(event.pos, viewport, canvas_size)
                    if hold.open:
                        hold.handle_click(point, voyage)
                    elif desk.hold_rect.collidepoint(point) and not voyage.failed:
                        hold.open = True
                    elif port.open and voyage.docked:
                        every = bool(pygame.key.get_mods() & pygame.KMOD_SHIFT)
                        port.handle_click(point, every, voyage, here.traffic.ventures)
                if event.type != pygame.KEYDOWN:
                    continue
                if event.key == pygame.K_F11:
                    if not fullscreen:
                        windowed_size = window.get_size()
                        window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                    else:
                        window = pygame.display.set_mode(windowed_size, pygame.RESIZABLE)
                    fullscreen = not fullscreen
                    viewport = viewport_for(window.get_size(), canvas_size)
                elif event.key == pygame.K_h and not voyage.failed:
                    hold.open = not hold.open
                elif event.key == pygame.K_ESCAPE:
                    if hold.open:
                        hold.open = False
                    elif port.open:
                        port.open = False
                    else:
                        return
                elif event.key == pygame.K_e:
                    voyage.toggle_dock()
                    port.open = voyage.docked is not None
                elif event.key == pygame.K_t and voyage.docked:
                    port.open = not port.open
                elif event.key == pygame.K_m and not port.open:
                    show_overview = not show_overview
                elif event.key == pygame.K_z and not port.open:
                    # The close view: the water round the ship four times nearer, ports drawn in full.
                    show_close = not show_close
                    if show_close:
                        here.close_view(voyage.prosperity).origin = None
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
                elif event.key == pygame.K_r:
                    voyage.repair()
                elif event.key == pygame.K_RETURN and voyage.failed:
                    here = views[sea.key]
                    voyage = Voyage(start, ventures=[venture for view in views.values()
                                                     for venture in view.traffic.ventures])
                    # The merchants of every sea already sailed keep trading there, so the new voyage
                    # keeps books on those ports too.
                    for view in views.values():
                        voyage.meet(view.chart.sea)
                    port.open = hold.open = False
                    here.camera.follow(voyage.position)
                    log.clear()

            port_open = port.open and voyage.docked is not None
            # Holding a key in the port screen or the hold keeps trading.
            trading = port_open or hold.open
            if trading != repeating:
                pygame.key.set_repeat(*((380, 90) if trading else (0, 0)))
                repeating = trading
            keys = pygame.key.get_pressed()
            if seconds:
                steering = not port_open and not hold.open
                voyage.update(seconds, (int(keys[pygame.K_RIGHT]) - int(keys[pygame.K_LEFT])) * steering,
                              keys[pygame.K_UP] and steering, keys[pygame.K_DOWN] and steering)
                for view in views.values():
                    for notice in view.traffic.update(seconds, voyage.markets, voyage.account):
                        voyage.notice = notice
                        log.watch(voyage)
            log.watch(voyage)
            if voyage.chart is not here.chart:
                # Sailed off the chart's edge into the next sea: paint it the first time, and pick up there.
                arrived = voyage.chart.sea
                if arrived.key not in views:
                    draw_note(canvas, desk.chart_rect, fonts, f"Painting {arrived.name}...")
                    present(window, canvas)
                    views[arrived.key] = SeaView(voyage.chart, fonts, desk)
                    voyage.ventures.extend(views[arrived.key].traffic.ventures)
                    clock.tick()
                here = views[arrived.key]
                here.camera.follow(voyage.position)
                if show_close:
                    here.close_view(voyage.prosperity).origin = None
                pygame.display.set_caption(f"{TITLE} · {arrived.name}")
            here.camera.follow(voyage.position, seconds)
            cursor = game_point(pygame.mouse.get_pos(), viewport, canvas_size)
            scene = canvas.subsurface(desk.chart_rect)
            elapsed = pygame.time.get_ticks() / 1000
            if show_close:
                close_view = here.close_view(voyage.prosperity)
                close_view.update_towns(voyage.prosperity)
                close_view.follow(voyage.position, close_view.view_size(scene), seconds)
                desk.draw(canvas, voyage, log, port_open, fullscreen, close_view.bounds(scene), close=True,
                          hold_open=hold.open)
                close_view.draw(scene, voyage, here.traffic, fleet, fonts, elapsed, seconds)
            else:
                desk.draw(canvas, voyage, log, port_open, fullscreen, here.camera.bounds(), hold_open=hold.open)
                draw_chart(scene, here.terrain, here.water, voyage, here.traffic, fleet, fonts, elapsed, here.camera)
            if show_overview and not port_open:
                draw_overview(canvas, desk.chart_rect, here.overview, voyage, here.traffic, fonts, here.camera)
            if port_open:
                port.draw(canvas, voyage, here.traffic.ventures, cursor)
            elif voyage.failed:
                desk.draw_failed(canvas, voyage)
            if hold.open and not voyage.failed:
                hold.draw(canvas, voyage, cursor)
            scaled = present(window, canvas, scaled)
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
