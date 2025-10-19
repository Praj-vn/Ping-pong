import pygame
from game.game_engine import GameEngine
import time

# Initialize pygame
pygame.init()

# Screen dimensions
WIDTH, HEIGHT = 800, 600
SCREEN = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Ping Pong - Pygame Version")

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

# Clock
clock = pygame.time.Clock()
FPS = 60

# Engine
engine = GameEngine(WIDTH, HEIGHT)

def main():
    running = True
    last_time = time.perf_counter()
    while running:
        # compute dt
        now = time.perf_counter()
        dt = now - last_time
        if dt <= 0 or dt > 0.5:
            dt = 1.0 / FPS
        last_time = now

        # Poll events once
        events = pygame.event.get()
        for event in events:
            if event.type == pygame.QUIT:
                running = False

        if not engine.game_over:
            # pass events in case you want to expand to use them
            engine.handle_input(events)
            engine.update(dt)
        else:
            # when game over, handle menu input
            engine.handle_game_over_input(events)
            # allow exit_requested to stop loop
            if engine.exit_requested:
                running = False

        # render
        engine.render(SCREEN)
        pygame.display.flip()
        clock.tick(FPS)

    pygame.quit()

if __name__ == "__main__":
    main()
