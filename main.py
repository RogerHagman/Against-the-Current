import pygame
import random
import time

# Initialize pygame
pygame.init()

# Constants
WIDTH, HEIGHT = 800, 800  # Screen dimensions
GRID_SIZE = 200           # Grid dimensions

# Colors
LAND_COLOR = (155, 255, 34)  # Green for land
WATER_COLOR = (0, 100, 200)  # Blue for water
RAFT_COLOR = (139, 69, 19)    # Brown for the raft (ship)
FORWARD_COLOR = (255, 0, 0)   # Red for the forward-facing side
TEXT_COLOR = (255, 255, 255)  # White for text

# Raft initial position and orientation
raft_position = [100, 100]  # Starting in the middle of the grid
raft_orientation = 0  # 0: Default, 90: Rotated clockwise, 180: Upside down, 270: Rotated counterclockwise
anchored = False  # Anchor status
raft_damaged = False
raft_hitpoints = 100  # Raft starts with 2 hit points
headwind_start_time = None
lumber_count = 2  # User starts with 2 lots of lumber

# Wind constants
WIND_DIRECTIONS = [0, 90, 180, 270]  # Possible wind directionsaa
current_wind = random.choice(WIND_DIRECTIONS)  # Initialize wind direction
current_wind_strength = random.randint(1, 5)  # Wind strength level (1-5)

# Font for displaying wind direction
font = pygame.font.Font(None, 36)

# Timing for wind change
last_wind_change_time = time.time()
wind_change_interval = random.randint(10, 10)  # Change wind every 20-60 seconds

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

# Display wind direction and strength
def draw_wind_direction(screen, wind_direction, wind_strength):
    directions = {0: "North", 90: "East", 180: "South", 270: "West"}
    wind_text = font.render(f"Wind: {directions[wind_direction]} (Strength: {wind_strength})", True, TEXT_COLOR)
    screen.blit(wind_text, (10, 10))

# Display lumber count and raft hit points
def draw_status(screen, lumber_count, raft_hitpoints):
    lumber_text = font.render(f"Lumber: {lumber_count}", True, TEXT_COLOR)
    hitpoints_text = font.render(f"Raft HP: {raft_hitpoints}", True, TEXT_COLOR)
    screen.blit(lumber_text, (10, 40))
    screen.blit(hitpoints_text, (10, 70))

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

def apply_wind(position, wind_direction, wind_strength, orientation, game_map):
    global headwind_start_time, raft_damaged, raft_hitpoints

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
        if headwind_start_time is None:
            headwind_start_time = time.time()
        elapsed_time = time.time() - headwind_start_time
        if wind_strength >= 4:
            if elapsed_time > 1:  # Headwind longer than 1 second always damages the raft
                if raft_hitpoints > 0:
                    raft_hitpoints -= 1
                    print(f"The raft is damaged! Remaining HP: {raft_hitpoints}")
                if raft_hitpoints == 0:
                    print("The raft has broken due to prolonged headwind!")
                    pygame.quit()
                    exit()
                return
        # Move at 1/4 speed otherwise
        if wind_direction == 0:  # Wind blowing upward
            if new_position[0] - wind_strength // 4 >= 0:
                new_position[0] -= wind_strength // 4
        elif wind_direction == 90:  # Wind blowing to the right
            if new_position[1] + wind_strength // 4 < GRID_SIZE:
                new_position[1] += wind_strength // 4
        elif wind_direction == 180:  # Wind blowing downward
            if new_position[0] + wind_strength // 4 < GRID_SIZE:
                new_position[0] += wind_strength // 4
        elif wind_direction == 270:  # Wind blowing to the left
            if new_position[1] - wind_strength // 4 >= 0:
                new_position[1] -= wind_strength // 4
    else:
        headwind_start_time = None  # Reset timer if no longer in headwind

    # Ensure raft does not move out of bounds or onto land
    if (0 <= new_position[0] <= GRID_SIZE - raft_height and
        0 <= new_position[1] <= GRID_SIZE - raft_width and
        all(game_map[new_position[0] + r][new_position[1] + c] == '~'
            for r in range(raft_height) for c in range(raft_width) if raft_shape[r][c] == 1)):
        position[0], position[1] = new_position[0], new_position[1]

# Repair the raft
def repair_raft():
    global raft_damaged, lumber_count, raft_hitpoints
    if raft_hitpoints < 100 and lumber_count > 0:
        lumber_count -= 1
        raft_hitpoints = 100
        print("The raft has been repaired.")
    elif lumber_count == 0:
        print("No lumber left to repair the raft.")

# Main function
def main():
    global anchored, current_wind, current_wind_strength, raft_orientation, last_wind_change_time, wind_change_interval, headwind_start_time, raft_damaged, lumber_count, raft_hitpoints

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
                if event.key == pygame.K_r:  # Repair the raft
                    repair_raft()

        # Check if it's time to change wind direction
        current_time = time.time()
        if current_time - last_wind_change_time > wind_change_interval:
            current_wind = random.choice(WIND_DIRECTIONS)
            current_wind_strength = random.randint(1, 5)
            last_wind_change_time = current_time
            wind_change_interval = random.randint(20, 60)

        if not anchored:
            apply_wind(raft_position, current_wind, current_wind_strength, raft_orientation, game_map)

        # Ensure forward motion unless anchored
        if not anchored:
            move_raft_forward(raft_position, raft_orientation)

        screen.fill((0, 0, 0))  # Clear screen
        draw_map(screen, game_map)
        draw_raft(screen, raft_position, raft_orientation)
        draw_wind_direction(screen, current_wind, current_wind_strength)  # Display wind direction and strength
        draw_status(screen, lumber_count, raft_hitpoints)  # Display lumber count and raft hitpoints

        pygame.display.flip()
        clock.tick(15)  # Halve the game speed

    pygame.quit()

if __name__ == "__main__":
    main()
