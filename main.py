import pygame
import random

# Initialize pygame
pygame.init()

# Constants
WIDTH, HEIGHT = 800, 800  # Screen dimensions
GRID_SIZE = 200           # Grid dimensions

# Colors
LAND_COLOR = (34, 139, 34)  # Green for land
WATER_COLOR = (30, 144, 255)  # Blue for water
RAFT_COLOR = (139, 69, 19)    # Brown for the raft (ship)
FORWARD_COLOR = (255, 0, 0)   # Red for the forward-facing side

# Raft initial position and orientation
raft_position = [100, 100]  # Starting in the middle of the grid
raft_orientation = 0  # 0: Default, 90: Rotated clockwise, 180: Upside down, 270: Rotated counterclockwise
anchored = False  # Anchor status

# Wind constants
WIND_DIRECTIONS = [0, 90, 180, 270]  # Possible wind directions
current_wind = random.choice(WIND_DIRECTIONS)  # Initialize wind direction
WIND_STRENGTH = 1  # Reduced wind strength

# Load map from text file
def load_map():
    with open('map.txt', 'r') as file:
        game_map = [list(line.strip()) for line in file.readlines()]
    return game_map

# Draw the grid on the screen
def draw_map(screen, game_map):
    TILE_SIZE = WIDTH // GRID_SIZE  # Ensure tiles are uniformly sized to fill the screen
    for row in range(len(game_map)):
        for col in range(len(game_map[row])):
            color = LAND_COLOR if game_map[row][col] == '.' else WATER_COLOR
            pygame.draw.rect(
                screen,
                color,
                (col * TILE_SIZE, row * TILE_SIZE, TILE_SIZE, TILE_SIZE),
            )

# Rotate the raft shape
def rotate_raft(raft_shape, orientation):
    if orientation == 0:
        return raft_shape
    elif orientation == 90:
        return [list(row) for row in zip(*raft_shape[::-1])]
    elif orientation == 180:
        return [row[::-1] for row in raft_shape[::-1]]
    elif orientation == 270:
        return [list(row) for row in zip(*raft_shape)][::-1]

# Draw the raft on the screen
def draw_raft(screen, position, orientation):
    TILE_SIZE = WIDTH // GRID_SIZE
    # Raft dimensions
    raft_shape = [
        [1, 1, 1, 1],
        [1, 1, 1, 1],
        [1, 1, 1, 1],
        [1, 0, 0, 1],
        [1, 0, 0, 1]
    ]

    raft_shape = rotate_raft(raft_shape, orientation)

    for r, row in enumerate(raft_shape):
        for c, cell in enumerate(row):
            if cell == 1:  # Only draw where the raft exists
                # Mark the forward-facing side with a different color
                if orientation == 0 and r == 0:  # Top row is forward when orientation is 0
                    color = FORWARD_COLOR
                elif orientation == 90 and c == len(row) - 1:  # Right column is forward when orientation is 90
                    color = FORWARD_COLOR
                elif orientation == 180 and r == len(raft_shape) - 1:  # Bottom row is forward when orientation is 180
                    color = FORWARD_COLOR
                elif orientation == 270 and c == 0:  # Left column is forward when orientation is 270
                    color = FORWARD_COLOR
                else:
                    color = RAFT_COLOR
                pygame.draw.rect(
                    screen,
                    color,
                    (
                        (position[1] + c) * TILE_SIZE,  # X position
                        (position[0] + r) * TILE_SIZE,  # Y position
                        TILE_SIZE, TILE_SIZE           # Size of each tile
                    ),
                )

# Move the raft forward
def move_raft_forward(position, orientation):
    raft_shape = [
        [1, 1, 1, 1],
        [1, 1, 1, 1],
        [1, 1, 1, 1],
        [1, 0, 0, 1],
        [1, 0, 0, 1]
    ]

    raft_height = len(raft_shape)
    raft_width = len(raft_shape[0])
    if orientation == 0:  # Moving upward
        if position[0] - raft_height >= 0:
            position[0] -= 1
    elif orientation == 90:  # Moving right
        if position[1] + raft_width < GRID_SIZE:
            position[1] += 1
    elif orientation == 180:  # Moving downward
        if position[0] + raft_height < GRID_SIZE:
            position[0] += 1
    elif orientation == 270:  # Moving left
        if position[1] - raft_width >= 0:
            position[1] -= 1

# Apply wind effect

def apply_wind(position, wind_direction, orientation, game_map):
    raft_shape = [
        [1, 1, 1, 1],
        [1, 1, 1, 1],
        [1, 1, 1, 1],
        [1, 0, 0, 1],
        [1, 0, 0, 1]
    ]

    raft_height = len(raft_shape)
    raft_width = len(raft_shape[0])

    new_position = position[:]
    if wind_direction == orientation:  # Tailwind
        move_raft_forward(new_position, orientation)
    elif (wind_direction - orientation) % 360 == 180:  # Headwind
        # Move at 1/4 speed
        if wind_direction == 0:  # Wind blowing upward
            if new_position[0] - WIND_STRENGTH // 4 >= 0:
                new_position[0] -= WIND_STRENGTH // 4
        elif wind_direction == 90:  # Wind blowing to the right
            if new_position[1] + WIND_STRENGTH // 4 < GRID_SIZE:
                new_position[1] += WIND_STRENGTH // 4
        elif wind_direction == 180:  # Wind blowing downward
            if new_position[0] + WIND_STRENGTH // 4 < GRID_SIZE:
                new_position[0] += WIND_STRENGTH // 4
        elif wind_direction == 270:  # Wind blowing to the left
            if new_position[1] - WIND_STRENGTH // 4 >= 0:
                new_position[1] -= WIND_STRENGTH // 4
    # Ensure raft does not move out of bounds or onto land
    if (0 <= new_position[0] <= GRID_SIZE - raft_height and
        0 <= new_position[1] <= GRID_SIZE - raft_width and
        all(game_map[new_position[0] + r][new_position[1] + c] == '~'
            for r in range(raft_height) for c in range(raft_width) if raft_shape[r][c] == 1)):
        position[0], position[1] = new_position[0], new_position[1]

# Main function
def main():
    global anchored, current_wind, raft_orientation

    screen = pygame.display.set_mode((WIDTH, HEIGHT))
    pygame.display.set_caption("Against the Current")

    clock = pygame.time.Clock()
    running = True

    # Load the map
    game_map = load_map()

    while running:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_UP:
                    move_raft_forward(raft_position, raft_orientation)
                if event.key == pygame.K_LEFT:
                    raft_orientation = (raft_orientation - 90) % 360
                if event.key == pygame.K_RIGHT:
                    raft_orientation = (raft_orientation + 90) % 360
                if event.key == pygame.K_a:  # Toggle anchoring
                    anchored = not anchored

        if not anchored:
            apply_wind(raft_position, current_wind, raft_orientation, game_map)

        # Ensure forward motion unless anchored
        if not anchored:
            move_raft_forward(raft_position, raft_orientation)

        screen.fill((0, 0, 0))  # Clear screen
        draw_map(screen, game_map)
        draw_raft(screen, raft_position, raft_orientation)

        pygame.display.flip()
        clock.tick(30)

    pygame.quit()

if __name__ == "__main__":
    main()
