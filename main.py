import os

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame
from pygame import Vector2

import shipyard
import ui
from market import PRODUCTS
from sailing import PortTraffic, Voyage, load_chart
from terrain import WaterMotion, chart_point, paint_chart

TITLE = "Against the Current"
WINDOW_TITLE = f"{TITLE} · Red Sea"
WINDOW_BACK = (6, 10, 14)
# Where each port's name sits relative to its pier, in screen pixels on the chart.
PORT_LABEL_OFFSETS = {"Jeddah": (150, 42), "Suakin": (-96, 66), "Massawa": (-60, 84)}


LOT_KEYS = (pygame.K_1, pygame.K_2, pygame.K_3, pygame.K_4)


def draw_port_labels(scene, voyage, fonts):
    for port in voyage.chart.ports:
        x, y = chart_point(port.position)
        dx, dy = PORT_LABEL_OFFSETS.get(port.name, (0, 48))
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


# Speeds, in tiles per second, at which a vessel's wake is fullest.
RAFT_FULL_WAY = 4.5
MERCHANT_FULL_WAY = 3.2


def draw_chart(scene, terrain, water, voyage, traffic, raft_art, jalba_art, fonts, elapsed):
    scene.blit(terrain, (0, 0))
    water.draw(scene, elapsed, voyage.position, voyage.water_read_time)
    # Each vessel: position, heading, art, how hard it is moving (0-1), and a phase to keep them out of step.
    vessels = [(ship.position, ship.heading, jalba_art,
                ship.speed / MERCHANT_FULL_WAY if ship.destination else 0.0, index + 1)
               for index, ship in enumerate(traffic.ships)]
    vessels.append((voyage.position, voyage.heading, raft_art, voyage.speed / RAFT_FULL_WAY, 0))
    for position, heading, art, way, phase in sorted(vessels, key=lambda vessel: vessel[0].y):
        art.draw(scene, chart_point(position), heading, voyage.wind, elapsed, way, phase)
    draw_port_labels(scene, voyage, fonts)


def viewport_for(window_size, canvas_size):
    factor = min(window_size[0] / canvas_size[0], window_size[1] / canvas_size[1])
    viewport = pygame.Rect(0, 0, max(1, round(canvas_size[0] * factor)), max(1, round(canvas_size[1] * factor)))
    viewport.center = window_size[0] // 2, window_size[1] // 2
    return viewport


def game_point(position, viewport, canvas_size):
    x, y = position
    return ((x - viewport.x) * canvas_size[0] / viewport.width, (y - viewport.y) * canvas_size[1] / viewport.height)


def main():
    chart = load_chart()
    pygame.display.init()
    pygame.font.init()
    canvas_size = ui.CANVAS_SIZE
    desktop = pygame.display.get_desktop_sizes()[0]
    scale = min(1, max(1, desktop[0] - 50) / canvas_size[0], max(1, desktop[1] - 100) / canvas_size[1])
    windowed_size = tuple(max(1, round(side * scale)) for side in canvas_size)
    window = pygame.display.set_mode(windowed_size, pygame.RESIZABLE)
    pygame.display.set_caption(WINDOW_TITLE)

    fonts = ui.load_fonts()
    painted = paint_chart(chart, ui.chart_fonts(fonts))
    terrain = painted.surface.convert()
    desk = ui.Desk(terrain.get_size())
    water = WaterMotion(chart, painted)
    canvas = pygame.Surface(canvas_size).convert()
    raft_art, jalba_art = shipyard.art("raft"), shipyard.art("jalba")
    clock = pygame.time.Clock()
    voyage, traffic, log = Voyage(chart), PortTraffic(chart), ui.ShipLog()
    market_open, selected, lot = False, 0, 0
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
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and market_open:
                    position = game_point(event.pos, viewport, canvas_size)
                    _, close, rows, lots = desk.market_layout()
                    every = pygame.key.get_mods() & pygame.KMOD_SHIFT
                    if close.collidepoint(position):
                        market_open = False
                    elif any(chip.collidepoint(position) for chip in lots):
                        lot = next(index for index, chip in enumerate(lots) if chip.collidepoint(position))
                    else:
                        for index, row in enumerate(rows):
                            if row.collidepoint(position):
                                selected = index
                                buy, sell = desk.market_buttons(row)
                                if buy.collidepoint(position) or sell.collidepoint(position):
                                    voyage.trade(PRODUCTS[index], buy.collidepoint(position),
                                                 None if every else ui.LOTS[lot][0])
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
                elif event.key == pygame.K_ESCAPE:
                    if market_open:
                        market_open = False
                    else:
                        return
                elif event.key == pygame.K_e:
                    voyage.toggle_dock()
                    market_open = voyage.docked is not None
                    selected = 0
                elif event.key == pygame.K_t and voyage.docked:
                    market_open = not market_open
                elif market_open:
                    if event.key in (pygame.K_UP, pygame.K_DOWN):
                        step = 1 if event.key == pygame.K_DOWN else -1
                        selected = (selected + step) % len(PRODUCTS)
                    elif event.key in (pygame.K_b, pygame.K_s):
                        every = event.mod & pygame.KMOD_SHIFT
                        voyage.trade(PRODUCTS[selected], event.key == pygame.K_b, None if every else ui.LOTS[lot][0])
                    elif event.key in LOT_KEYS:
                        lot = LOT_KEYS.index(event.key)
                elif event.key in (pygame.K_SPACE, pygame.K_a):
                    voyage.toggle_anchor()
                elif event.key == pygame.K_c:
                    voyage.read_water()
                elif event.key == pygame.K_r:
                    voyage.repair()
                elif event.key == pygame.K_RETURN and voyage.failed:
                    voyage = Voyage(chart)
                    log.clear()

            # Holding Buy or Sell keeps trading while the market is open.
            if market_open != repeating:
                pygame.key.set_repeat(*((380, 90) if market_open else (0, 0)))
                repeating = market_open
            keys = pygame.key.get_pressed()
            if seconds:
                voyage.update(seconds, int(keys[pygame.K_RIGHT]) - int(keys[pygame.K_LEFT]),
                              keys[pygame.K_UP], keys[pygame.K_DOWN])
                traffic.update(seconds)
            log.watch(voyage)
            cursor = game_point(pygame.mouse.get_pos(), viewport, canvas_size)
            desk.draw(canvas, voyage, log, market_open, selected, cursor, fullscreen)
            scene = canvas.subsurface(desk.chart_rect)
            draw_chart(scene, terrain, water, voyage, traffic, raft_art, jalba_art, fonts, pygame.time.get_ticks() / 1000)
            desk.draw_overlay(canvas, voyage, market_open, selected, cursor, lot)
            image = canvas
            if viewport.size != canvas_size:
                if scaled is None or scaled.get_size() != viewport.size:
                    scaled = pygame.Surface(viewport.size).convert()
                image = pygame.transform.smoothscale(canvas, viewport.size, scaled)
            if viewport.size != window.get_size():
                window.fill(WINDOW_BACK)
            window.blit(image, viewport)
            pygame.display.flip()
    finally:
        pygame.quit()


if __name__ == "__main__":
    main()
