import os
from math import atan2, ceil, degrees, sin

os.environ.setdefault("PYGAME_HIDE_SUPPORT_PROMPT", "1")
import pygame
from pygame import Vector2

from art import GOLD, GREEN, INK, LINE, MUTED, PANEL, RED, RED_SEA_BOUNDS, TEXT, chart_point, draw_arrow, draw_terrain
from art import WaterMotion, make_merchant_sprite, make_raft_sprite
from market import CARGO_LIMIT, PRODUCTS, SUPPLIES, SUPPLY_LIMIT, WARES
from sailing import CALM_CURRENT_SPEED, SUPPLY_RULES, PortTraffic, Voyage, current_at, load_chart


TITLE = "Against the Current"
WINDOW_TITLE = f"{TITLE} · Red Sea"
CANVAS_SIZE = (2560, 1440)
MARGIN = 42
CHART_TOP = 112
SIDEBAR_GAP = 27
CARDINALS = ("E", "SE", "S", "SW", "W", "NW", "N", "NE")
WINDOW_BACK = (8, 15, 20)
ACTIVE = (39, 61, 58)
WIND_INK = (132, 201, 202)
PORT_LABEL_OFFSETS = {"Jeddah": (-10, 11), "Suakin": (67, 1), "Massawa": (77, -71)}


def compass(vector):
    angle = degrees(atan2(vector.y, vector.x))
    return CARDINALS[round(angle / 45) % len(CARDINALS)]


def label(surface, font, value, position, color=TEXT):
    surface.blit(font.render(value, True, color), position)


def centered(surface, font, value, position, color=TEXT):
    image = font.render(value, True, color)
    surface.blit(image, image.get_rect(center=position))


def framed(surface, rect, fill=PANEL, border=LINE):
    pygame.draw.rect(surface, fill, rect)
    pygame.draw.rect(surface, border, rect, 1)


def draw_wake(scene, point, motion, phase, size):
    if motion.length_squared() < 0.05:
        return
    direction = motion.normalize()
    across = Vector2(-direction.y, direction.x)
    for index in range(3):
        length = size * (0.50 + index * 0.29) + 2.7 * sin(phase + index)
        center = Vector2(point) - direction * length
        spread = size * (0.10 + 0.04 * index)
        color = ((124, 167, 162), (91, 144, 143), (69, 122, 129))[index]
        for side in (-1, 1):
            pygame.draw.line(scene, color, center + across * (spread * side),
                             center + across * ((spread + 5) * side) - direction * 5, 2)


def draw_chart(canvas, terrain, frame, voyage, traffic, water, raft_sprite, merchant_sprite, small, elapsed):
    scene = canvas.subsurface(frame)
    scene.blit(terrain, (0, 0))
    water.draw(scene, elapsed, voyage.position, voyage.water_read_time)
    phase = elapsed * 6.25
    raft_point = chart_point(voyage.position)
    if voyage.speed > 0.45:
        draw_wake(scene, raft_point, voyage.velocity + current_at(voyage.position), phase, 74)

    for ship in traffic.ships:
        point = chart_point(ship.position)
        if ship.destination is not None:
            draw_wake(scene, point, Vector2(1, 0).rotate(ship.heading), phase, 108)
        turned = pygame.transform.rotate(merchant_sprite, -ship.heading)
        scene.blit(turned, turned.get_rect(center=point))

    turned = pygame.transform.rotate(raft_sprite, -voyage.heading)
    scene.blit(turned, turned.get_rect(center=raft_point))

    for port in voyage.chart.ports:
        x, y = chart_point(port.position)
        color = GREEN if port in voyage.visited else GOLD
        pygame.draw.line(scene, INK, (x, y - 15), (x, y - 51), 5)
        pygame.draw.polygon(scene, color, ((x + 2, y - 51), (x + 23, y - 43), (x + 2, y - 35)))
        text = small.render(port.name, True, color)
        dx, dy = PORT_LABEL_OFFSETS.get(port.name, (0, 0))
        tag = text.get_rect(midtop=(x + dx, y + 32 + dy)).inflate(24, 12)
        tag.clamp_ip(scene.get_rect().inflate(-18, -18))
        framed(scene, tag, INK)
        scene.blit(text, text.get_rect(center=tag.center))

    west, _, east, _ = RED_SEA_BOUNDS
    for longitude in (36, 38, 40, 42, 44):
        x = round((longitude - west) * frame.width / (east - west))
        y = frame.height - 34
        red, green, blue, _ = terrain.get_at((x, y))
        ink = (93, 65, 48) if (red * 3 + green * 6 + blue) / 10 > 137 else TEXT
        pygame.draw.line(scene, ink, (x, frame.height - 16), (x, frame.height - 1), 2)
        centered(scene, small, f"{longitude}° E", (x, y), ink)

    compass_center = Vector2(frame.width - 80, 95)
    pygame.draw.circle(scene, (117, 83, 59), compass_center, 30)
    pygame.draw.circle(scene, (219, 171, 106), compass_center, 30, 2)
    draw_arrow(scene, compass_center + (0, 13), Vector2(0, -1), 27, TEXT)
    centered(scene, small, "N", (compass_center.x, compass_center.y - 47), (91, 62, 45))
    coast_ink = (107, 73, 47)
    centered(scene, small, "Northeast Africa", (frame.width * 0.22, frame.height * 0.75), coast_ink)
    centered(scene, small, "Arabian Peninsula", (frame.width * 0.78, frame.height * 0.22), coast_ink)
    pygame.draw.rect(canvas, LINE, frame.inflate(2, 2), 1)


def draw_header(canvas, voyage, title, font, small):
    title_image = title.render(TITLE, True, TEXT)
    canvas.blit(title_image, (MARGIN, 26))
    label(canvas, small, "Red Sea", (MARGIN + title_image.get_width() + 38, 61), GOLD)
    food, water = (voyage.hold.owned(product) for product in SUPPLIES)
    stats = (("Hull", f"{voyage.hull}%", RED if voyage.leaking or not voyage.hull else TEXT),
             ("Health", f"{ceil(voyage.health)}%", RED if voyage.health <= 35 else TEXT),
             ("Fatigue", f"{round(voyage.fatigue)}%", GOLD if voyage.fatigue >= 55 else TEXT),
             ("Food", str(food), supply_color(food)), ("Water", str(water), supply_color(water)),
             ("Lumber", str(voyage.lumber), TEXT), ("Coins", f"{voyage.hold.coins:,}", GOLD))
    for index, (name, value, color) in enumerate(stats):
        x = CANVAS_SIZE[0] - MARGIN - (len(stats) - index) * 164
        pygame.draw.line(canvas, LINE, (x - 19, 28), (x - 19, 86), 1)
        label(canvas, small, name, (x, 24), MUTED)
        label(canvas, font, value, (x, 52), color)


def supply_color(units):
    if not units:
        return RED
    return GOLD if units <= 2 else TEXT


def right_aligned(surface, font, text, x, y, color=TEXT):
    image = font.render(text, True, color)
    surface.blit(image, image.get_rect(topright=(x, y)))


def draw_helm(canvas, x, y, right, voyage, font, small):
    label(canvas, small, "Helm", (x, y + 25), GOLD)
    center = Vector2(x + 109, y + 153)
    radius = 81
    pygame.draw.circle(canvas, INK, center, radius)
    pygame.draw.circle(canvas, LINE, center, radius, 2)
    pygame.draw.circle(canvas, LINE, center, radius - 14, 1)
    for angle in range(0, 360, 15):
        direction = Vector2(1, 0).rotate(angle)
        tick = 12 if angle % 90 == 0 else 6
        pygame.draw.line(canvas, MUTED if tick == 12 else LINE,
                         center + direction * (radius - tick), center + direction * (radius - 2), 1)
    for letter, direction in (("N", (0, -1)), ("E", (1, 0)), ("S", (0, 1)), ("W", (-1, 0))):
        centered(canvas, small, letter, center + Vector2(direction) * (radius + 14))

    heading = Vector2(1, 0).rotate(voyage.heading)
    across = Vector2(-heading.y, heading.x)
    pygame.draw.polygon(canvas, GOLD, (center + heading * 51, center + across * 10,
                                      center - heading * 16, center - across * 10))
    pygame.draw.circle(canvas, (98, 79, 45), center, 4)
    wind = voyage.wind.normalize()
    across = Vector2(-wind.y, wind.x)
    pygame.draw.line(canvas, WIND_INK, center + wind * 57, center + wind * 63, 3)
    pygame.draw.polygon(canvas, WIND_INK, (center + wind * 77, center + wind * 66 + across * 5,
                                          center + wind * 66 - across * 5))

    bearing = round(voyage.heading + 90) % 360
    current_display = "Unread"
    if voyage.water_read_time > 0:
        current = current_at(voyage.position)
        current_display = "Calm" if current.length() < CALM_CURRENT_SPEED else compass(current)
    readings = (("Heading", f"{bearing:03}° {compass(heading)}", GOLD),
                ("Wind pushes", compass(voyage.wind), WIND_INK),
                ("Current", current_display, TEXT if voyage.water_read_time else MUTED),
                ("Speed", f"{voyage.speed_knots:.1f} kn", TEXT))
    for index, (name, value, color) in enumerate(readings):
        row = y + 62 + index * 51
        label(canvas, small, name, (x + 244, row + 4), MUTED)
        right_aligned(canvas, font, value, right, row, color)


def draw_sidebar(canvas, sidebar, voyage, heading_font, font, small):
    framed(canvas, sidebar)
    x, y, right = sidebar.x + 35, sidebar.y + 31, sidebar.right - 35
    label(canvas, heading_font, "Voyage ledger", (x, y), TEXT)

    y += 101
    label(canvas, small, "Port calls", (x, y), GOLD)
    right_aligned(canvas, small, f"{len(voyage.visited)} of {len(voyage.chart.ports)} visited", right, y, MUTED)
    for index, port in enumerate(voyage.chart.ports):
        row_y = y + 43 + index * 66
        pygame.draw.line(canvas, LINE, (x, row_y + 47), (right, row_y + 47))
        color = GREEN if port in voyage.visited else MUTED
        pygame.draw.circle(canvas, color, (x + 8, row_y + 15), 5, 0 if port in voyage.visited else 1)
        label(canvas, font, port.name, (x + 25, row_y), TEXT)
        if voyage.docked == port:
            right_aligned(canvas, small, "Docked", right, row_y + 4, GOLD)

    y += 294
    label(canvas, small, "Cargo hold", (x, y), GOLD)
    right_aligned(canvas, small, f"{voyage.hold.cargo} / {CARGO_LIMIT}", right, y, MUTED)
    for index, product in enumerate(WARES):
        row_y = y + 47 + index * 54
        label(canvas, font, product.name, (x, row_y), MUTED)
        right_aligned(canvas, font, str(voyage.hold.owned(product)), right, row_y)

    y += 238
    pygame.draw.line(canvas, LINE, (x, y), (right, y))
    draw_helm(canvas, x, y, right, voyage, font, small)

    y += 288
    pygame.draw.line(canvas, LINE, (x, y), (right, y))
    label(canvas, small, "Supplies at sea", (x, y + 24), GOLD)
    for index, product in enumerate(SUPPLIES):
        row = y + 57 + 60 * index
        interval, _ = SUPPLY_RULES[product]
        units = voyage.hold.owned(product)
        label(canvas, font, product.name, (x, row), supply_color(units))
        status = f"1 every {interval} s" if units else "Out of stock"
        right_aligned(canvas, small, status, right, row + 5, MUTED if units else RED)
        ratio = 1 - voyage.supply_time[product] / interval if units else 0
        pygame.draw.rect(canvas, LINE, (x, row + 37, right - x, 5))
        pygame.draw.rect(canvas, GREEN, (x, row + 37, round((right - x) * ratio), 5))

    if voyage.leaking:
        label(canvas, small, "Leaking hull. Bailing builds fatigue at sea.", (x, y + 191), RED)
    if not all(voyage.hold.supplies.values()) and not voyage.docked and voyage.begun and not voyage.failed:
        label(canvas, small, "Health falling. Resupply at port.", (x, y + 223), RED)


def draw_footer(canvas, frame, voyage, market_open, font, small, fullscreen):
    y = frame.bottom + 13
    status = f"{voyage.notice} Press Enter to restart." if voyage.failed else voyage.notice
    label(canvas, font, status, (MARGIN, y), RED if voyage.failed else TEXT)
    if voyage.docked and not market_open:
        label(canvas, small, "T  Open market", (CANVAS_SIZE[0] - 264, y + 3), GOLD)
    if voyage.failed:
        keys = (("Enter", "Restart"), ("Esc", "Quit"))
    elif market_open:
        keys = (("Up / Down", "Select"), ("B", "Buy"), ("S", "Sell"), ("T / Esc", "Close market"), ("E", "Cast off"))
    else:
        port = voyage.nearby_port()
        dock_action = "Cast off" if voyage.docked else f"Dock at {port.name}" if port else "Dock at a pier"
        keys = (("Up", "Paddle"), ("Down", "Brake"), ("Left / Right", "Steer"),
                ("Space", "Raise anchor" if voyage.anchored else "Drop anchor"), ("C", "Read the water"),
                ("E", dock_action), ("R", "Repair"))
    keys += (("F11", "Windowed" if fullscreen else "Full screen"),)
    x = MARGIN
    for key, action in keys:
        key_image = small.render(key, True, GOLD)
        key_box = key_image.get_rect(topleft=(x + 8, y + 45)).inflate(16, 8)
        observing = key == "C" and voyage.water_read_time > 0
        framed(canvas, key_box, ACTIVE if observing else PANEL, GOLD if observing else LINE)
        canvas.blit(key_image, key_image.get_rect(center=key_box.center))
        label(canvas, small, action, (key_box.right + 11, y + 45), MUTED)
        x = key_box.right + 11 + small.size(action)[0] + 30


def market_layout(frame):
    panel = pygame.Rect(0, 0, 1320, 294 + 95 * len(PRODUCTS))
    panel.center = frame.center
    close = pygame.Rect(panel.right - 202, panel.top + 44, 153, 55)
    rows = [pygame.Rect(panel.x + 41, panel.y + 206 + row * 95, panel.width - 82, 77)
            for row in range(len(PRODUCTS))]
    return panel, close, rows


def market_buttons(row):
    return (pygame.Rect(row.x + 638, row.y + 13, 146, 50), pygame.Rect(row.x + 836, row.y + 13, 146, 50))


def draw_market(canvas, frame, shade, voyage, selected, title, font, small, cursor):
    canvas.blit(shade, frame)
    panel, close, rows = market_layout(frame)
    framed(canvas, panel, INK, GOLD)
    label(canvas, small, "Port market", (panel.x + 46, panel.y + 40), GOLD)
    label(canvas, title, voyage.docked.name, (panel.x + 41, panel.y + 69))
    framed(canvas, close, ACTIVE if close.collidepoint(cursor) else PANEL, GOLD if close.collidepoint(cursor) else LINE)
    centered(canvas, small, "Close", close.center)
    columns = ((25, "Good"), (245, "Local demand"), (477, "Port stock"),
               (665, "Buy"), (864, "Sell"), (1060, "On board"))
    for offset, text in columns:
        label(canvas, small, text, (rows[0].x + offset, panel.y + 166), MUTED)

    listings = voyage.markets[voyage.docked.name]
    for index, (product, row) in enumerate(zip(PRODUCTS, rows)):
        active = index == selected
        framed(canvas, row, ACTIVE if active else PANEL, GOLD if active else LINE)
        listing = listings[product]
        demand = "High" if listing.stock < listing.demand * 0.8 else "Low" if listing.stock > listing.demand * 1.2 else "Steady"
        label(canvas, font, product.name, (row.x + 25, row.y + 21))
        label(canvas, small, demand, (row.x + 245, row.y + 27), GOLD if demand == "High" else MUTED)
        label(canvas, font, str(listing.stock), (row.x + 477, row.y + 21), MUTED)
        buy, sell = listing.prices(product)
        buy_button, sell_button = market_buttons(row)
        can_buy = not voyage.hold.buy_blocker(product, listing)
        can_sell = not voyage.hold.sell_blocker(product)
        framed(canvas, buy_button, ACTIVE if can_buy and buy_button.collidepoint(cursor) else INK, GOLD if can_buy else LINE)
        centered(canvas, font, str(buy), buy_button.center, TEXT if can_buy else MUTED)
        if product in WARES:
            framed(canvas, sell_button, ACTIVE if can_sell and sell_button.collidepoint(cursor) else INK, GOLD if can_sell else LINE)
            centered(canvas, font, str(sell), sell_button.center, TEXT if can_sell else MUTED)
            onboard = str(voyage.hold.owned(product))
        else:
            onboard = f"{voyage.hold.owned(product)} / {SUPPLY_LIMIT}"
        label(canvas, font, onboard, (row.x + 1060, row.y + 21), TEXT)

    label(canvas, small, "Coins per unit. Prices respond to local stock.", (panel.x + 46, panel.bottom - 55), MUTED)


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
    scene = draw_terrain(chart)
    water = WaterMotion(chart)
    frame = pygame.Rect((MARGIN, CHART_TOP), scene.get_size())
    sidebar_x = frame.right + SIDEBAR_GAP
    sidebar = pygame.Rect(sidebar_x, frame.top, CANVAS_SIZE[0] - MARGIN - sidebar_x, frame.height)
    desktop = pygame.display.get_desktop_sizes()[0]
    scale = min(1, max(1, desktop[0] - 50) / CANVAS_SIZE[0], max(1, desktop[1] - 100) / CANVAS_SIZE[1])
    windowed_size = tuple(max(1, round(side * scale)) for side in CANVAS_SIZE)
    window = pygame.display.set_mode(windowed_size, pygame.RESIZABLE)
    pygame.display.set_caption(WINDOW_TITLE)
    canvas = pygame.Surface(CANVAS_SIZE).convert()
    shade = pygame.Surface(frame.size).convert()
    shade.fill((5, 14, 17))
    shade.set_alpha(159)
    scene = scene.convert()
    raft_sprite = pygame.transform.scale_by(make_raft_sprite(), 1.75).convert_alpha()
    merchant_sprite = pygame.transform.scale_by(make_merchant_sprite(), 1.75).convert_alpha()
    title = pygame.font.SysFont("dejavuserif", 58, bold=True)
    heading_font = pygame.font.SysFont("dejavuserif", 40, bold=True)
    font = pygame.font.Font(None, 42)
    small = pygame.font.Font(None, 30)
    clock = pygame.time.Clock()
    voyage, traffic = Voyage(chart), PortTraffic(chart)
    market_open, selected = False, 0
    fullscreen = False
    scaled = None

    try:
        while True:
            seconds = min(clock.tick(60) / 1000, 0.05)
            events = pygame.event.get()
            viewport = viewport_for(window.get_size(), CANVAS_SIZE)
            for event in events:
                if event.type == pygame.QUIT:
                    return
                if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1 and market_open:
                    position = game_point(event.pos, viewport, CANVAS_SIZE)
                    _, close, rows = market_layout(frame)
                    if close.collidepoint(position):
                        market_open = False
                    else:
                        for index, row in enumerate(rows):
                            if row.collidepoint(position):
                                selected = index
                                buy, sell = market_buttons(row)
                                if buy.collidepoint(position) or sell.collidepoint(position):
                                    voyage.trade(PRODUCTS[index], buying=buy.collidepoint(position))
                if event.type != pygame.KEYDOWN:
                    continue
                if event.key == pygame.K_F11:
                    if not fullscreen:
                        windowed_size = window.get_size()
                        window = pygame.display.set_mode((0, 0), pygame.FULLSCREEN)
                    else:
                        window = pygame.display.set_mode(windowed_size, pygame.RESIZABLE)
                    fullscreen = not fullscreen
                    viewport = viewport_for(window.get_size(), CANVAS_SIZE)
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
                        voyage.trade(PRODUCTS[selected], buying=event.key == pygame.K_b)
                elif event.key in (pygame.K_SPACE, pygame.K_a):
                    voyage.toggle_anchor()
                elif event.key == pygame.K_c:
                    voyage.read_water()
                elif event.key == pygame.K_r:
                    voyage.repair()
                elif event.key == pygame.K_RETURN and voyage.failed:
                    voyage = Voyage(chart)

            keys = pygame.key.get_pressed()
            if seconds:
                voyage.update(seconds, int(keys[pygame.K_RIGHT]) - int(keys[pygame.K_LEFT]),
                              keys[pygame.K_UP], keys[pygame.K_DOWN])
                traffic.update(seconds)
            canvas.fill(INK)
            draw_header(canvas, voyage, title, font, small)
            draw_chart(canvas, scene, frame, voyage, traffic, water, raft_sprite, merchant_sprite, small,
                       pygame.time.get_ticks() / 1000)
            draw_sidebar(canvas, sidebar, voyage, heading_font, font, small)
            draw_footer(canvas, frame, voyage, market_open, font, small, fullscreen)
            if market_open:
                cursor = game_point(pygame.mouse.get_pos(), viewport, CANVAS_SIZE)
                draw_market(canvas, frame, shade, voyage, selected, title, font, small, cursor)
            image = canvas
            if viewport.size != CANVAS_SIZE:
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
