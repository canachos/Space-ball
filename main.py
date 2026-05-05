import pygame
import math
import sys
from enum import Enum
from dataclasses import dataclass
from typing import List, Tuple

# Initialize Pygame
pygame.init()

# Constants
SCREEN_WIDTH = 1000
SCREEN_HEIGHT = 600
FPS = 60
GRAVITY = 500  # pixels/s^2 (not used in all levels)
G = 1000  # Gravitational constant for planets
FRICTION = 0.98  # Friction coefficient per frame
DAMPING = 0.8  # Collision damping
MAX_DRAG_LENGTH = 200  # Max length for power arrow
MAX_POWER = 750  # Max power value

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
RED = (255, 0, 0)
BLUE = (0, 0, 255)
GREEN = (0, 255, 0)
YELLOW = (255, 255, 0)
CYAN = (0, 255, 255)
GRAY = (100, 100, 100)
SPACE_BLACK = (5, 5, 20)
STAR_WHITE = (220, 220, 255)
WALL_PURPLE = (140, 80, 255)
WALL_OUTLINE = (220, 220, 255)
PLANET_ORANGE = (255, 140, 60)
UI_TEXT = (255, 255, 255)
UI_ACCENT = (0, 255, 255)


class GameState(Enum):
    PLAYING = 1
    LEVEL_COMPLETE = 2
    GAME_OVER = 3


@dataclass
class Vector2:
    x: float
    y: float
    
    def __add__(self, other):
        return Vector2(self.x + other.x, self.y + other.y)
    
    def __sub__(self, other):
        return Vector2(self.x - other.x, self.y - other.y)
    
    def __mul__(self, scalar):
        return Vector2(self.x * scalar, self.y * scalar)
    
    def __neg__(self):
        return Vector2(-self.x, -self.y)
    
    def length(self):
        return math.sqrt(self.x**2 + self.y**2)
    
    def normalize(self):
        length = self.length()
        if length == 0:
            return Vector2(0, 0)
        return Vector2(self.x / length, self.y / length)


class Ball:
    def __init__(self, position: Vector2, radius: float = 10, mass: float = 1):
        self.position = position
        self.velocity = Vector2(0, 0)
        self.radius = radius
        self.mass = mass
    
    def update(self, dt: float, forces: List[Vector2]):
        # Sum forces
        total_force = Vector2(0, 0)
        for force in forces:
            total_force = total_force + force
        
        # Newton's Second Law: F = ma => a = F/m
        acceleration = total_force * (1 / self.mass)
        
        # Update velocity and position
        self.velocity = self.velocity + acceleration * dt
        self.position = self.position + self.velocity * dt
        
        # Apply friction
        self.velocity = self.velocity * FRICTION
    
    def draw(self, screen):
        pygame.draw.circle(screen, WHITE, (int(self.position.x), int(self.position.y)), self.radius)


class Hole:
    def __init__(self, position: Vector2, radius: float = 20):
        self.position = position
        self.radius = radius
        self.capture_radius = radius + 10
        self.snap_radius = 5
    
    def check_ball_in_hole(self, ball: Ball) -> bool:
        distance = (ball.position - self.position).length()
        velocity_magnitude = ball.velocity.length()
        return distance < self.radius and velocity_magnitude < 20  # Lower velocity threshold
    
    def draw(self, screen):
        x = int(self.position.x)
        y = int(self.position.y)
        pygame.draw.circle(screen, (0, 255, 255), (x, y), self.radius + 12, 4)
        pygame.draw.circle(screen, (180, 0, 255), (x, y), self.radius + 6, 3)
        pygame.draw.circle(screen, BLACK, (x, y), self.radius)
        pygame.draw.circle(screen, WHITE, (x, y), 3)


class Wall:
    def __init__(self, rect: pygame.Rect):
        self.rect = rect
    
    def check_collision(self, ball: Ball) -> bool:
        # Simple circle-rect collision
        closest_x = max(self.rect.left, min(ball.position.x, self.rect.right))
        closest_y = max(self.rect.top, min(ball.position.y, self.rect.bottom))
        distance = math.sqrt((ball.position.x - closest_x)**2 + (ball.position.y - closest_y)**2)
        return distance < ball.radius
    
    def resolve_collision(self, ball: Ball):
        # Resolve collision using surface normal reflection
        if not self.check_collision(ball):
            return

        closest_x = max(self.rect.left, min(ball.position.x, self.rect.right))
        closest_y = max(self.rect.top, min(ball.position.y, self.rect.bottom))
        closest_point = Vector2(closest_x, closest_y)

        normal = ball.position - closest_point
        if normal.length() == 0:
            # ball center is inside wall or at corner; use velocity direction fallback
            if ball.velocity.length() == 0:
                return
            normal = ball.velocity.normalize() * -1
        normal = normal.normalize()

        # move ball out of collision so it sits exactly on surface
        ball.position = closest_point + normal * ball.radius

        # reflect velocity around normal: v' = v - 2*(v·n)*n
        vel_dot = ball.velocity.x * normal.x + ball.velocity.y * normal.y
        reflected = ball.velocity - normal * (2 * vel_dot)
        ball.velocity = reflected * DAMPING

        # Prevent unwanted near-zero stickiness
        if abs(ball.velocity.x) < 1:
            ball.velocity.x = 0
        if abs(ball.velocity.y) < 1:
            ball.velocity.y = 0
    
    def draw(self, screen):
        pygame.draw.rect(screen, WALL_PURPLE, self.rect)
        pygame.draw.rect(screen, WALL_OUTLINE, self.rect, 2)


class Planet:
    def __init__(self, position: Vector2, mass: float, radius: float):
        self.position = position
        self.mass = mass
        self.radius = radius
        self.max_gravity_radius = 150  # Max distance for gravity effect
    
    def get_gravitational_force(self, ball: Ball) -> Vector2:
        direction = self.position - ball.position
        distance = direction.length()
        if distance > self.max_gravity_radius or distance == 0:
            return Vector2(0, 0)
        force_magnitude = (G * self.mass * ball.mass) / (distance ** 2)
        force_direction = direction.normalize()
        return force_direction * force_magnitude
    
    def draw(self, screen):
        # pygame.draw.circle(screen, BLUE, (int(self.position.x), int(self.position.y)), int(self.radius))
        pygame.draw.circle(screen, PLANET_ORANGE, (int(self.position.x), int(self.position.y)), int(self.radius))
        pygame.draw.circle(screen, WALL_OUTLINE, (int(self.position.x), int(self.position.y)), int(self.radius), 2)


class Level:
    def __init__(self, ball_start: Vector2, hole: Hole, walls: List[Wall], planets: List[Planet], par: int):
        self.start_pos = ball_start
        self.ball = Ball(ball_start)
        self.hole = hole
        self.walls = walls
        self.planets = planets
        self.par = par
        self.strokes = 0
    
    def update(self, dt: float):
        forces = []
        
        # Add gravitational forces from planets
        for planet in self.planets:
            forces.append(planet.get_gravitational_force(self.ball))
        
        # Sink force for hole
        distance = (self.ball.position - self.hole.position).length()
        if distance < self.hole.capture_radius and self.ball.velocity.length() < 30:
            direction_to_hole = (self.hole.position - self.ball.position).normalize()
            sink_force = direction_to_hole * 500  # Strong pull toward hole
            forces.append(sink_force)
            self.ball.velocity = self.ball.velocity * 0.95  # Slow down velocity
        
        self.ball.update(dt, forces)
        
        # Check collisions with walls
        for wall in self.walls:
            if wall.check_collision(self.ball):
                wall.resolve_collision(self.ball)
        
        # Keep ball within screen bounds (backup safety against tunneling)
        if self.ball.position.x < self.ball.radius:
            self.ball.position.x = self.ball.radius
            self.ball.velocity.x = abs(self.ball.velocity.x) * DAMPING
        elif self.ball.position.x > SCREEN_WIDTH - self.ball.radius:
            self.ball.position.x = SCREEN_WIDTH - self.ball.radius
            self.ball.velocity.x = -abs(self.ball.velocity.x) * DAMPING

        if self.ball.position.y < self.ball.radius:
            self.ball.position.y = self.ball.radius
            self.ball.velocity.y = abs(self.ball.velocity.y) * DAMPING
        elif self.ball.position.y > SCREEN_HEIGHT - self.ball.radius:
            self.ball.position.y = SCREEN_HEIGHT - self.ball.radius
            self.ball.velocity.y = -abs(self.ball.velocity.y) * DAMPING

        # Snap to hole if very close
        if distance < self.hole.snap_radius:
            self.ball.position = self.hole.position
            self.ball.velocity = Vector2(0, 0)
    
    def draw(self, screen):
        self.ball.draw(screen)
        self.hole.draw(screen)
        for wall in self.walls:
            wall.draw(screen)
        for planet in self.planets:
            planet.draw(screen)


class Game:
    def __init__(self):
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.stars = self.create_stars()
        pygame.display.set_caption("Physics Mini Golf")
        self.clock = pygame.time.Clock()
        self.state = GameState.PLAYING
        self.current_level = 0
        self.total_score = 0
        self.level_result_text = ""
        self.screen_walls = [
            Wall(pygame.Rect(-20, 0, 20, SCREEN_HEIGHT)),  # Left
            Wall(pygame.Rect(SCREEN_WIDTH, 0, 20, SCREEN_HEIGHT)),  # Right
            Wall(pygame.Rect(0, -20, SCREEN_WIDTH, 20)),  # Top
            Wall(pygame.Rect(0, SCREEN_HEIGHT, SCREEN_WIDTH, 20))  # Bottom
        ]
        self.levels = self.create_levels()
        self.aiming = False
        self.aim_start = None
    
    def create_levels(self):
        levels = []
        
        # Level 1: Basic Physics
        ball_start1 = Vector2(100, 300)
        hole1 = Hole(Vector2(900, 300))
        walls1 = self.screen_walls + [
            Wall(pygame.Rect(200, 200, 20, 200)),
            Wall(pygame.Rect(400, 100, 20, 200)),
            Wall(pygame.Rect(600, 300, 20, 200))
        ]
        planets1 = []  # No gravity
        levels.append(Level(ball_start1, hole1, walls1, planets1, par=4))
        
        # Level 2: Collisions
        ball_start2 = Vector2(100, 300)
        hole2 = Hole(Vector2(900, 300))
        walls2 = self.screen_walls + [
            Wall(pygame.Rect(200, 200, 20, 200)),
            Wall(pygame.Rect(400, 100, 20, 200)),
            Wall(pygame.Rect(600, 300, 20, 200)),
            Wall(pygame.Rect(300, 400, 100, 20)),  # Bumper
            Wall(pygame.Rect(500, 200, 100, 20))   # Bumper
        ]
        planets2 = []
        levels.append(Level(ball_start2, hole2, walls2, planets2, par=5))
        
        # Level 3: Gravity
        ball_start3 = Vector2(100, 300)
        hole3 = Hole(Vector2(900, 300))
        walls3 = self.screen_walls + [
            Wall(pygame.Rect(200, 200, 20, 200)),
            Wall(pygame.Rect(600, 300, 20, 200))
        ]
        planets3 = [
            Planet(Vector2(350, 150), 1000, 30),
            Planet(Vector2(500, 380), 900, 28),
            Planet(Vector2(700, 180), 1100, 32),
            Planet(Vector2(780, 420), 850, 24),
            Planet(Vector2(520, 150), 950, 26)
        ]
        levels.append(Level(ball_start3, hole3, walls3, planets3, par=6))
        
        return levels
    
    def handle_input(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # Left click
                    mouse_pos = Vector2(*event.pos)
                    ball_pos = self.levels[self.current_level].ball.position
                    distance = (mouse_pos - ball_pos).length()
                    if distance < self.levels[self.current_level].ball.radius:
                        self.aiming = True
                        self.aim_start = mouse_pos
            elif event.type == pygame.MOUSEBUTTONUP:
                if event.button == 1 and self.aiming:
                    mouse_pos = Vector2(*event.pos)
                    drag_vector = mouse_pos - self.aim_start
                    drag_length = min(drag_vector.length(), MAX_DRAG_LENGTH)
                    power = (drag_length / MAX_DRAG_LENGTH) * MAX_POWER
                    if power > 0:
                        current_level = self.levels[self.current_level]
                        current_level.strokes += 1
                        direction = -drag_vector.normalize()  # Opposite direction for golf-like swing
                        impulse = direction * power
                        # Apply impulse directly to velocity
                        self.levels[self.current_level].ball.velocity = self.levels[self.current_level].ball.velocity + (impulse * (1 / self.levels[self.current_level].ball.mass))
                    self.aiming = False
                    self.aim_start = None
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_r:  # Reset level
                    self.reset_level()
        return True
    
    def reset_level(self):
        # Reset ball to start position
        self.levels[self.current_level].ball = Ball(self.levels[self.current_level].start_pos)
        self.levels[self.current_level].strokes = 0
    
    def update(self, dt):
        if self.state == GameState.PLAYING:
            self.levels[self.current_level].update(dt)
            if self.levels[self.current_level].hole.check_ball_in_hole(self.levels[self.current_level].ball):
                level = self.levels[self.current_level]
                level_score = level.strokes - level.par
                self.total_score += level_score
                self.level_result_text = self.get_score_name(level_score)
                self.state = GameState.LEVEL_COMPLETE
    
    def draw(self):
        self.draw_space_background()
        self.levels[self.current_level].draw(self.screen)
        
        # Draw aim line if aiming
        if self.aiming and self.aim_start:
            mouse_pos = Vector2(*pygame.mouse.get_pos())
            drag_vector = mouse_pos - self.aim_start
            if drag_vector.length() > 0:
                direction = drag_vector.normalize()
                arrow_length = min(drag_vector.length(), MAX_DRAG_LENGTH)
                arrow_end = self.aim_start + direction * arrow_length
                pygame.draw.line(self.screen, RED, (self.aim_start.x, self.aim_start.y), (arrow_end.x, arrow_end.y), 3)
        
        # Draw UI
        font = pygame.font.SysFont(None, 36)
        level = self.levels[self.current_level]
        level_text = font.render(f"Level {self.current_level + 1} | Par {level.par} | Strokes: {level.strokes}", True, UI_TEXT)
        self.screen.blit(level_text, (10, 10))
        score_display = f"Score: {self.total_score:+d}"
        score_text = font.render(score_display, True, UI_ACCENT)
        self.screen.blit(score_text, (SCREEN_WIDTH - score_text.get_width() - 10, 10))
        
        if self.state == GameState.LEVEL_COMPLETE:
            result_text = font.render(self.level_result_text, True, UI_ACCENT)
            win_text = font.render("Level Complete! Press SPACE to continue", True, UI_TEXT)
            self.screen.blit(result_text, (SCREEN_WIDTH // 2 - result_text.get_width() // 2, SCREEN_HEIGHT // 2 - 40))
            self.screen.blit(win_text, (SCREEN_WIDTH // 2 - win_text.get_width() // 2, SCREEN_HEIGHT // 2))
        
        pygame.display.flip()
    
    def run(self):
        running = True
        while running:
            dt = self.clock.tick(FPS) / 1000.0  # Delta time in seconds
            
            running = self.handle_input()
            self.update(dt)
            self.draw()
            
            if self.state == GameState.LEVEL_COMPLETE:
                keys = pygame.key.get_pressed()
                if keys[pygame.K_SPACE]:
                    self.current_level += 1
                    if self.current_level >= len(self.levels):
                        self.state = GameState.GAME_OVER
                    else:
                        self.level_result_text = ""
                        self.state = GameState.PLAYING
        
        pygame.quit()
        sys.exit()

    def get_score_name(self, score):
        if score == -3:
            return "Albatross -3"
        elif score == -2:
            return "Eagle -2"
        elif score == -1:
            return "Birdie -1"
        elif score == 0:
            return "Par 0"
        elif score == 1:
            return "Bogey +1"
        elif score == 2:
            return "Double Bogey +2"
        elif score == 3:
            return "Triple Bogey +3"
        elif score > 3:
            return f"+{score}"
        else:
            return str(score)

    def create_stars(self):
        stars = []
        for i in range(120):
            x = (i * 73) % SCREEN_WIDTH
            y = (i * 41) % SCREEN_HEIGHT
            radius = 1 if i % 4 else 2
            stars.append((x, y, radius))
        return stars

    def draw_space_background(self):
        self.screen.fill(SPACE_BLACK)

        for x, y, radius in self.stars:
            pygame.draw.circle(self.screen, STAR_WHITE, (x, y), radius)

        # Decorative planets in the background only
        pygame.draw.circle(self.screen, (80, 80, 180), (850, 90), 45)
        pygame.draw.circle(self.screen, (180, 90, 50), (120, 520), 35)
        pygame.draw.circle(self.screen, (70, 160, 120), (940, 500), 25)


if __name__ == "__main__":
    game = Game()
    game.run()