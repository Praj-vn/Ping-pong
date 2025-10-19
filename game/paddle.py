# game/paddle.py
import pygame

class Paddle:
    def __init__(self, x, y, width, height, speed=800):
        """
        x, y: top-left coordinates
        width, height: paddle size in pixels
        speed: nominal max pixels/second for paddle (used by AI & optionally player)
        """
        self.x = int(x)
        self.y = float(y)
        self.width = int(width)
        self.height = int(height)
        self.speed = float(speed)        # nominal px/s (AI max)
        self.velocity = 0.0              # current vertical velocity (px/s)

    def move(self, dy, screen_height):
        """
        Immediate player-controlled movement. `dy` is pixel delta (int).
        This keeps existing external API compatibility.
        """
        self.y += dy
        # clamp to screen
        if self.y < 0:
            self.y = 0.0
        if self.y + self.height > screen_height:
            self.y = float(screen_height - self.height)
        # approximate velocity for one-frame move (useful if caller wants to examine it)
        self.velocity = float(dy)

    def auto_track(self, ball, screen_height, dt=1/60.0, max_speed=None):
        """
        Improved AI tracking:
        - dt: seconds since last frame (main should pass it)
        - max_speed: optional override for AI speed (px/s). If not set, uses self.speed.
        Behavior:
        - Predicts a short lookahead based on ball.vx distance/time to reach paddle.
        - Moves toward predicted ball center, clamped by max_speed*dt (frame-limited).
        - This yields smooth, responsive AI that doesn't appear to "lag" behind fast balls.
        """
        if max_speed is None:
            max_speed = self.speed

        # Safety: ensure dt is sane
        if dt <= 0 or dt > 0.5:
            dt = 1/60.0

        # get paddle center and ball center
        try:
            ball_rect = ball.rect() if callable(getattr(ball, "rect", None)) else ball.rect
            ball_cx = float(ball_rect.centerx)
            ball_cy = float(ball_rect.centery)
        except Exception:
            # fallback: try attributes
            ball_cx = getattr(ball, "x", float(self.x + self.width//2))
            ball_cy = getattr(ball, "y", float(self.y + self.height//2))

        # Predictive lookahead: estimate when the ball might reach the paddle's x
        # Use a small lookahead multiplier so the AI doesn't overreact.
        lookahead = 0.0
        try:
            ball_vx = float(getattr(ball, "vx", 0.0))
            # approximate horizontal distance from ball to paddle center
            paddle_cx = float(self.x + self.width / 2)
            dist_x = paddle_cx - ball_cx
            if ball_vx != 0:
                time_to_reach = abs(dist_x / ball_vx)
                # clamp lookahead to a small range to avoid chasing far-ahead predictions
                lookahead = min(0.6, max(0.0, time_to_reach * 0.4))
            else:
                lookahead = 0.0
        except Exception:
            lookahead = 0.0

        # predicted vertical position = ball_cy + ball_vy * lookahead
        try:
            ball_vy = float(getattr(ball, "vy", 0.0))
        except Exception:
            ball_vy = 0.0
        predicted_y = ball_cy + ball_vy * lookahead

        # target paddle center y should match predicted_y
        target_center_y = predicted_y
        current_center_y = self.rect().centery

        # desired delta in pixels
        delta = target_center_y - current_center_y

        # max movement this frame
        max_step = max_speed * dt
        # clamp step to [-max_step, max_step]
        if delta > max_step:
            step = max_step
        elif delta < -max_step:
            step = -max_step
        else:
            step = delta

        # apply step
        self.y += step

        # clamp to screen
        if self.y < 0:
            self.y = 0.0
        if self.y + self.height > screen_height:
            self.y = float(screen_height - self.height)

        # set velocity as px/s (approx)
        self.velocity = step / dt if dt > 0 else 0.0

    def clamp(self, screen_height):
        """Explicit clamp helper if caller wants to enforce bounds."""
        if self.y < 0:
            self.y = 0.0
            self.velocity = 0.0
        if self.y + self.height > screen_height:
            self.y = float(screen_height - self.height)
            self.velocity = 0.0

    def rect(self):
        """Return up-to-date pygame.Rect for the paddle (top-left coords)."""
        return pygame.Rect(int(self.x), int(round(self.y)), int(self.width), int(self.height))
