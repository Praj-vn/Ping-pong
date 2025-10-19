# game/ball.py
try:
    import pygame
except ImportError:
    # Minimal fallback so tools/analysis or tests that import this module don't fail
    class _Rect:
        def __init__(self, left, top, width, height):
            self.left = left
            self.top = top
            self.width = width
            self.height = height

        # provide a couple of common attributes used by some code paths
        @property
        def x(self):
            return self.left

        @property
        def y(self):
            return self.top

        def copy(self):
            return _Rect(self.left, self.top, self.width, self.height)

    class _FakePygame:
        Rect = _Rect

    pygame = _FakePygame()

import random
import math

class Ball:
    def __init__(self, x, y, radius, _unused, screen_width, screen_height, speed=420):
        """
        Constructor matches your previous signature: Ball(width//2, height//2, 7, 7, width, height)
        The 4th arg is unused here but kept for signature compatibility.
        speed: initial linear speed (px/s)
        """
        self.radius = int(radius)
        self.screen_width = int(screen_width)
        self.screen_height = int(screen_height)
        # center position floats
        self.x = float(x)
        self.y = float(y)
        # initial velocity set by reset/place_at
        self.vx = 0.0
        self.vy = 0.0
        self.base_speed = float(speed)
        # create rect from center
        self._update_rect()

        # initial serve
        self.place_at(self.screen_width // 2, self.screen_height // 2, direction=random.choice([-1, 1]))

    def _update_rect(self):
        left = int(round(self.x - self.radius))
        top = int(round(self.y - self.radius))
        self._rect = pygame.Rect(left, top, self.radius * 2, self.radius * 2)

    def rect(self):
        # always compute fresh rect so callers get up-to-date
        self._update_rect()
        return self._rect

    def place_at(self, cx, cy, direction=1):
        """Place ball center at cx,cy and launch in given horizontal direction (1=right, -1=left)."""
        self.x = float(cx)
        self.y = float(cy)
        # small random vertical angle
        angle = random.uniform(-0.25, 0.25)
        speed = self.base_speed
        self.vx = direction * speed * math.cos(angle)
        self.vy = speed * math.sin(angle)
        self._update_rect()

    def reset(self):
        """Reset to center and randomize initial direction."""
        self.place_at(self.screen_width // 2, self.screen_height // 2, direction=random.choice([-1, 1]))

    def move(self, dt=1/60.0):
        """
        Move ball using vx/vy as px/s. dt is seconds since last frame.
        Default dt=1/60 for compatibility if caller doesn't pass dt.
        """
        # If caller passes no dt, we assume 1/60; main will pass a proper dt.
        self.x += self.vx * dt
        self.y += self.vy * dt

        # top/bottom collisions: reflect vy if hit
        bounced = False
        if self.y - self.radius <= 0:
            self.y = float(self.radius)
            self.vy = -self.vy
            bounced = True
        elif self.y + self.radius >= self.screen_height:
            self.y = float(self.screen_height - self.radius)
            self.vy = -self.vy
            bounced = True

        self._update_rect()
        return bounced  # useful if caller wants to detect wall bounce
