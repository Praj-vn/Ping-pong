import os
import pygame
from .paddle import Paddle
from .ball import Ball
import time
import traceback

# Initialize pygame mixer (best-effort)
MIXER_AVAILABLE = False
try:
    pygame.mixer.init()
    MIXER_AVAILABLE = True
except Exception as e:
    print("⚠️ Warning: Could not initialize pygame.mixer:", e)
    MIXER_AVAILABLE = False

WHITE = (255, 255, 255)
BLACK = (0, 0, 0)

def _try_load_sound(path):
    """
    Try to load a sound via pygame.mixer.Sound and return the Sound object or None.
    Logs the exception (traceback) to help debug format issues.
    """
    if not MIXER_AVAILABLE:
        return None
    try:
        s = pygame.mixer.Sound(path)
        print(f"Loaded sound: {path} (duration {s.get_length():.3f}s)")
        return s
    except Exception as e:
        print(f"⚠️ Failed to load sound '{path}': {e}")
        traceback.print_exc()
        return None

class GameEngine:
    def __init__(self, width, height):
        self.width = int(width)
        self.height = int(height)
        self.paddle_width = 10
        self.paddle_height = 100

        # paddles
        self.player = Paddle(10, height // 2 - 50, self.paddle_width, self.paddle_height)
        self.ai = Paddle(width - 20, height // 2 - 50, self.paddle_width, self.paddle_height)

        # ball (signature kept compatible)
        self.ball = Ball(width // 2, height // 2, 7, 7, width, height)

        # fonts/scores
        pygame.font.init()
        self.font = pygame.font.SysFont("Arial", 30)
        self.large_font = pygame.font.SysFont("Arial", 60)
        self.small_font = pygame.font.SysFont("Arial", 20)
        self.player_score = 0
        self.ai_score = 0

        # sounds (we'll try to load paddle.wav, wall.wav, score.wav)
        self.paddle_sound = None
        self.wall_sound = None
        self.score_sound = None

        if MIXER_AVAILABLE:
            base_path = os.path.join(os.getcwd(), "sounds")
            # allow flexible filenames - try .wav then .ogg
            def load_with_fallback(name):
                wav_path = os.path.join(base_path, f"{name}.wav")
                ogg_path = os.path.join(base_path, f"{name}.ogg")
                mp3_path = os.path.join(base_path, f"{name}.mp3")
                # Try WAV first
                if os.path.isfile(wav_path):
                    s = _try_load_sound(wav_path)
                    if s:
                        return s
                # try OGG
                if os.path.isfile(ogg_path):
                    s = _try_load_sound(ogg_path)
                    if s:
                        return s
                # try MP3 as last resort (may or may not work on mac)
                if os.path.isfile(mp3_path):
                    s = _try_load_sound(mp3_path)
                    if s:
                        return s
                # nothing found/loaded
                print(f"Info: No playable file found for '{name}' (checked .wav, .ogg, .mp3)")
                return None

            # load each sound individually and non-fatally
            self.paddle_sound = load_with_fallback("paddle")
            self.wall_sound = load_with_fallback("wall")
            self.score_sound = load_with_fallback("score")
        else:
            print("Info: Mixer not available — sound disabled.")

        # game state
        self.game_over = False
        self._menu_buttons = []
        self.winner_text = None
        self.exit_requested = False
        self.winning_score = 5
        self._last_time = time.perf_counter()

    # Input (movement). main should pass events and dt externally; this file follows that pattern.
    def handle_input(self, events):
        keys = pygame.key.get_pressed()
        now = time.perf_counter()
        dt = now - self._last_time if hasattr(self, "_last_time") else 1/60.0
        if dt <= 0 or dt > 0.5:
            dt = 1/60.0
        self._last_time = now

        move_speed = 300
        dy = 0
        if keys[pygame.K_w]:
            dy = -move_speed * dt
        elif keys[pygame.K_s]:
            dy = move_speed * dt
        if dy != 0:
            self.player.move(int(round(dy)), self.height)

    def handle_game_over_input(self, events):
        for event in events:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_3:
                    self.winning_score = 2
                    self._restart_match_for_replay()
                elif event.key == pygame.K_5:
                    self.winning_score = 3
                    self._restart_match_for_replay()
                elif event.key == pygame.K_7:
                    self.winning_score = 4
                    self._restart_match_for_replay()
                elif event.key == pygame.K_ESCAPE:
                    self.exit_requested = True
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = event.pos
                for rect, action in getattr(self, "_menu_buttons", []):
                    if rect.collidepoint(mx, my):
                        if action == "3":
                            self.winning_score = 2
                            self._restart_match_for_replay()
                        elif action == "5":
                            self.winning_score = 3
                            self._restart_match_for_replay()
                        elif action == "7":
                            self.winning_score = 4
                            self._restart_match_for_replay()
                        elif action == "exit":
                            self.exit_requested = True

    # Update (dt must be provided by main)
    def update(self, dt):
        if self.game_over:
            return

        # move ball, detect wall bounce (Ball.move returns True if wall bounce)
        wall_bounced = self.ball.move(dt)
        if wall_bounced and self.wall_sound:
            try:
                self.wall_sound.play()
            except Exception as e:
                print("Warning: failed to play wall sound:", e)

        # collision with paddles
        ball_rect = self.ball.rect()
        left_rect = self.player.rect()
        right_rect = self.ai.rect()

        if ball_rect.colliderect(left_rect) and self.ball.vx < 0:
            self.ball.vx = -self.ball.vx
            if self.paddle_sound:
                try:
                    self.paddle_sound.play()
                except Exception as e:
                    print("Warning: failed to play paddle sound:", e)
            self.ball.x = left_rect.right + self.ball.radius + 1
            self.ball._update_rect()

        if ball_rect.colliderect(right_rect) and self.ball.vx > 0:
            self.ball.vx = -self.ball.vx
            if self.paddle_sound:
                try:
                    self.paddle_sound.play()
                except Exception as e:
                    print("Warning: failed to play paddle sound:", e)
            self.ball.x = right_rect.left - self.ball.radius - 1
            self.ball._update_rect()

        # scoring
        if self.ball.x - self.ball.radius <= 0:
            self.ai_score += 1
            if self.score_sound:
                try:
                    self.score_sound.play()
                except Exception as e:
                    print("Warning: failed to play score sound:", e)
            self.ball.reset()
            self._check_for_game_over()
            return
        elif self.ball.x + self.ball.radius >= self.width:
            self.player_score += 1
            if self.score_sound:
                try:
                    self.score_sound.play()
                except Exception as e:
                    print("Warning: failed to play score sound:", e)
            self.ball.reset()
            self._check_for_game_over()
            return

        # AI follow
        try:
            self.ai.auto_track(self.ball, self.height, dt)
        except TypeError:
            try:
                self.ai.auto_track(self.ball, self.height)
            except Exception:
                pass

    # Game over helpers
    def _check_for_game_over(self):
        if self.player_score >= self.winning_score:
            self.game_over = True
            self.winner_text = "Player Wins!"
            self._build_menu_buttons()
        elif self.ai_score >= self.winning_score:
            self.game_over = True
            self.winner_text = "AI Wins!"
            self._build_menu_buttons()

    def _restart_match_for_replay(self):
        self.player_score = 0
        self.ai_score = 0
        self.ball.reset()
        self.player.y = (self.height - self.player.height) / 2
        self.ai.y = (self.height - self.ai.height) / 2
        self.game_over = False
        self.winner_text = None
        self.exit_requested = False

    def _build_menu_buttons(self):
        self._menu_buttons = []
        opts = [("Best of 3", "3"), ("Best of 5", "5"), ("Best of 7", "7"), ("Exit", "exit")]
        btn_w, btn_h, gap = 280, 36, 12
        start_y = (self.height // 2) + 10
        cx = self.width // 2
        for i, (label, action) in enumerate(opts):
            top = start_y + i * (btn_h + gap)
            rect = pygame.Rect(cx - btn_w // 2, top, btn_w, btn_h)
            self._menu_buttons.append((rect, action))

    # Rendering
    def render_game_over(self, screen):
        screen.fill(BLACK)
        if self.winner_text:
            surf = self.large_font.render(self.winner_text, True, WHITE)
            screen.blit(surf, surf.get_rect(center=(self.width // 2, self.height // 2 - 80)))
        info = f"Current target: first to {self.winning_score} wins"
        info_s = self.small_font.render(info, True, WHITE)
        screen.blit(info_s, info_s.get_rect(center=(self.width // 2, self.height // 2 - 30)))
        if not hasattr(self, "_menu_buttons") or not self._menu_buttons:
            self._build_menu_buttons()
        for rect, action in self._menu_buttons:
            pygame.draw.rect(screen, WHITE, rect, border_radius=6)
            label = {
                "3": "Best of 3 ",
                "5": "Best of 5 ",
                "7": "Best of 7 ",
                "exit": "Exit"
            }.get(action, "")
            txt = self.small_font.render(label, True, BLACK)
            screen.blit(txt, txt.get_rect(center=rect.center))
        hint = "Click or press 3 / 5 / 7 to replay, or ESC to exit"
        hint_s = self.small_font.render(hint, True, WHITE)
        screen.blit(hint_s, hint_s.get_rect(center=(self.width // 2, self.height // 2 + 200)))

    def render(self, screen):
        screen.fill(BLACK)
        if not self.game_over:
            pygame.draw.rect(screen, WHITE, self.player.rect())
            pygame.draw.rect(screen, WHITE, self.ai.rect())
            pygame.draw.ellipse(screen, WHITE, self.ball.rect())
            pygame.draw.aaline(screen, WHITE, (self.width // 2, 0), (self.width // 2, self.height))
            left_s = self.font.render(str(self.player_score), True, WHITE)
            right_s = self.font.render(str(self.ai_score), True, WHITE)
            screen.blit(left_s, (self.width // 4 - left_s.get_width() // 2, 20))
            screen.blit(right_s, (3 * self.width // 4 - right_s.get_width() // 2, 20))
        else:
            self.render_game_over(screen)
