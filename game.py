import pygame
import random
import sys
import math
import json
from pathlib import Path

# Initialize Pygame
pygame.init()

# --- FULL SCREEN SETUP ---
screen = pygame.display.set_mode((0, 0), pygame.FULLSCREEN | pygame.DOUBLEBUF)
WIDTH, HEIGHT = screen.get_size()
pygame.display.set_caption("Dodge the Blocks - Ultimate Edition")

# Colors
WHITE = (255, 255, 255)
BLACK = (0, 0, 0)
BLUE = (0, 120, 255)
GLOW_BLUE = (100, 180, 255)
DARK_BLUE = (0, 50, 150)
BLOCK_COLORS = [(255, 50, 50), (255, 165, 0), (0, 255, 100), (200, 50, 255)]
GOLD = (255, 215, 0)
CYAN = (0, 255, 255)
PINK = (255, 105, 180)
GREEN = (50, 255, 100)
RED = (255, 50, 50)
PURPLE = (150, 50, 255)

# Game Settings
PLAYER_SIZE = 50
PLAYER_SPEED = 12
BLOCK_SIZE = 50
INITIAL_BLOCK_SPEED = 5
FPS = 60

# Power-up types
POWERUP_SHIELD = "shield"
POWERUP_SLOW = "slow"
POWERUP_SHRINK = "shrink"
POWERUP_MAGNET = "magnet"

# Fonts
font = pygame.font.SysFont("Arial", 36)
small_font = pygame.font.SysFont("Arial", 24)
tiny_font = pygame.font.SysFont("Arial", 18)
big_font = pygame.font.SysFont("Arial", 72, bold=True)
title_font = pygame.font.SysFont("Arial", 96, bold=True)
clock = pygame.time.Clock()

# Game State Manager
class GameState:
    """Manages persistent game data and settings."""
    def __init__(self):
        self.save_file = Path.home() / '.dodge_game_save.json'
        self.data = self.load_data()
        
    def load_data(self):
        """Load saved game data."""
        default_data = {
            'high_score': 0,
            'total_games': 0,
            'total_time_played': 0,
            'achievements': [],
            'difficulty': 'normal',
            'best_combo': 0,
            'total_powerups': 0
        }
        
        try:
            if self.save_file.exists():
                with open(self.save_file, 'r') as f:
                    loaded = json.load(f)
                    default_data.update(loaded)
        except:
            pass
        
        return default_data
    
    def save_data(self):
        """Save game data to file."""
        try:
            with open(self.save_file, 'w') as f:
                json.dump(self.data, f)
        except:
            pass
    
    def update_stats(self, score, combo, powerups_collected):
        """Update game statistics."""
        if score > self.data['high_score']:
            self.data['high_score'] = score
        if combo > self.data['best_combo']:
            self.data['best_combo'] = combo
        self.data['total_games'] += 1
        self.data['total_powerups'] += powerups_collected
        self.save_data()
    
    def unlock_achievement(self, achievement):
        """Unlock an achievement."""
        if achievement not in self.data['achievements']:
            self.data['achievements'].append(achievement)
            self.save_data()
            return True
        return False

game_state = GameState()

class Particle:
    """Enhanced particle effect with various types."""
    def __init__(self, x, y, color, velocity=None, particle_type='normal'):
        self.x = x
        self.y = y
        self.color = color
        self.size = random.randint(3, 8) if particle_type == 'normal' else random.randint(2, 5)
        self.lifetime = random.randint(30, 50) if particle_type == 'sparkle' else random.randint(20, 40)
        self.age = 0
        self.type = particle_type
        
        if velocity:
            self.vx, self.vy = velocity
        else:
            angle = random.uniform(0, 2 * math.pi)
            speed = random.uniform(3, 7) if particle_type == 'explosion' else random.uniform(2, 5)
            self.vx = math.cos(angle) * speed
            self.vy = math.sin(angle) * speed
    
    def update(self):
        if self.type == 'sparkle':
            # Sparkles float upward
            self.y -= 1
            self.x += math.sin(self.age * 0.2) * 0.5
        else:
            self.x += self.vx
            self.y += self.vy
            self.vy += 0.3  # Gravity
        
        self.age += 1
        return self.age < self.lifetime
    
    def draw(self, screen):
        progress = self.age / self.lifetime
        alpha = int(255 * (1 - progress))
        size = int(self.size * (1 - progress * 0.7))
        
        if size > 0:
            s = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
            
            if self.type == 'sparkle':
                # Star shape for sparkles
                points = []
                for i in range(5):
                    angle = i * (2 * math.pi / 5) - math.pi / 2
                    points.append((
                        size + math.cos(angle) * size,
                        size + math.sin(angle) * size
                    ))
                pygame.draw.polygon(s, (*self.color[:3], alpha), points)
            else:
                color_with_alpha = (*self.color[:3], alpha)
                pygame.draw.circle(s, color_with_alpha, (size, size), size)
            
            screen.blit(s, (int(self.x - size), int(self.y - size)))

class PowerUp:
    """Enhanced power-up with animations."""
    def __init__(self, x, y, powerup_type):
        self.x = x
        self.y = y
        self.type = powerup_type
        self.size = 40
        self.speed = 3
        self.angle = 0
        self.spawn_particles = []
        
        # Power-up properties
        if powerup_type == POWERUP_SHIELD:
            self.color = CYAN
            self.symbol = "🛡"
            self.name = "SHIELD"
        elif powerup_type == POWERUP_SLOW:
            self.color = PINK
            self.symbol = "⏱"
            self.name = "SLOW-MO"
        elif powerup_type == POWERUP_MAGNET:
            self.color = PURPLE
            self.symbol = "🧲"
            self.name = "MAGNET"
        else:  # SHRINK
            self.color = GOLD
            self.symbol = "↓"
            self.name = "SHRINK"
    
    def update(self):
        self.y += self.speed
        self.angle += 5
        
        # Spawn trailing particles
        if random.random() < 0.3:
            self.spawn_particles.append(
                Particle(self.x, self.y, self.color, particle_type='sparkle')
            )
    
    def draw(self, screen):
        # Update particles
        self.spawn_particles = [p for p in self.spawn_particles if p.update()]
        for particle in self.spawn_particles:
            particle.draw(screen)
        
        # Pulsing glow effect
        pulse = abs(math.sin(self.angle * 0.05)) * 20 + 10
        glow_size = self.size + pulse
        
        # Multiple glow layers
        for i in range(3):
            glow = glow_size + i * 10
            s = pygame.Surface((glow * 2, glow * 2), pygame.SRCALPHA)
            alpha = 80 - i * 20
            pygame.draw.circle(s, (*self.color, alpha), (glow, glow), glow)
            screen.blit(s, (int(self.x - glow), int(self.y - glow)))
        
        # Inner circle with gradient
        pygame.draw.circle(screen, self.color, (int(self.x), int(self.y)), self.size)
        
        # Bright center
        inner_color = tuple(min(255, c + 100) for c in self.color[:3])
        pygame.draw.circle(screen, inner_color, (int(self.x), int(self.y)), self.size // 2)
        
        # Border
        pygame.draw.circle(screen, WHITE, (int(self.x), int(self.y)), self.size, 3)
        
        # Symbol
        symbol_font = pygame.font.SysFont("Arial", 28, bold=True)
        symbol_text = symbol_font.render(self.symbol, True, WHITE)
        screen.blit(symbol_text, (int(self.x - symbol_text.get_width()//2), 
                                   int(self.y - symbol_text.get_height()//2)))

class Trail:
    """Enhanced trail effect."""
    def __init__(self, x, y, size, color):
        self.x = x
        self.y = y
        self.size = size
        self.color = color
        self.lifetime = 20
        self.age = 0
    
    def update(self):
        self.age += 1
        return self.age < self.lifetime
    
    def draw(self, screen):
        progress = self.age / self.lifetime
        alpha = int(200 * (1 - progress))
        size = int(self.size * (1 - progress * 0.3))
        
        s = pygame.Surface((size * 2, size * 2), pygame.SRCALPHA)
        pygame.draw.rect(s, (*self.color, alpha), (0, 0, size, size), border_radius=10)
        screen.blit(s, (int(self.x), int(self.y)))

class FloatingText:
    """Floating text for notifications."""
    def __init__(self, x, y, text, color, size=24, duration=60):
        self.x = x
        self.y = y
        self.start_y = y
        self.text = text
        self.color = color
        self.font = pygame.font.SysFont("Arial", size, bold=True)
        self.lifetime = duration
        self.age = 0
    
    def update(self):
        self.age += 1
        self.y = self.start_y - (self.age * 2)
        return self.age < self.lifetime
    
    def draw(self, screen):
        progress = self.age / self.lifetime
        alpha = int(255 * (1 - progress))
        
        # Outline
        outline_surf = self.font.render(self.text, True, BLACK)
        for dx, dy in [(-2, -2), (-2, 2), (2, -2), (2, 2)]:
            outline_surf.set_alpha(alpha)
            screen.blit(outline_surf, (int(self.x + dx), int(self.y + dy)))
        
        # Main text
        text_surf = self.font.render(self.text, True, self.color)
        text_surf.set_alpha(alpha)
        screen.blit(text_surf, (int(self.x), int(self.y)))

class Achievement:
    """Achievement notification."""
    def __init__(self, title, description):
        self.title = title
        self.description = description
        self.lifetime = 180
        self.age = 0
        self.y = -100
        self.target_y = 50
    
    def update(self):
        self.age += 1
        # Slide in animation
        if self.age < 30:
            self.y = self.y + (self.target_y - self.y) * 0.2
        elif self.age > 150:
            self.y -= 3
        
        return self.age < self.lifetime
    
    def draw(self, screen):
        # Background
        bg_width = 400
        bg_height = 80
        bg_x = WIDTH - bg_width - 20
        bg_y = int(self.y)
        
        bg_surf = pygame.Surface((bg_width, bg_height), pygame.SRCALPHA)
        pygame.draw.rect(bg_surf, (0, 0, 0, 200), (0, 0, bg_width, bg_height), border_radius=15)
        pygame.draw.rect(bg_surf, GOLD, (0, 0, bg_width, bg_height), 3, border_radius=15)
        screen.blit(bg_surf, (bg_x, bg_y))
        
        # Trophy icon
        trophy = title_font.render("🏆", True, GOLD)
        screen.blit(trophy, (bg_x + 10, bg_y + 10))
        
        # Text
        title_text = small_font.render(self.title, True, GOLD)
        desc_text = tiny_font.render(self.description, True, WHITE)
        screen.blit(title_text, (bg_x + 70, bg_y + 15))
        screen.blit(desc_text, (bg_x + 70, bg_y + 45))

def draw_background(stars, time_offset=0):
    """Draw animated starfield background with parallax."""
    # Dynamic gradient based on game time
    for i in range(HEIGHT):
        ratio = i / HEIGHT
        r = int(10 + ratio * 20 + math.sin(time_offset * 0.01) * 5)
        g = int(10 + ratio * 30 + math.sin(time_offset * 0.015) * 5)
        b = int(40 + ratio * 80 + math.sin(time_offset * 0.02) * 10)
        pygame.draw.line(screen, (r, g, b), (0, i), (WIDTH, i))
    
    # Stars with parallax
    for star in stars:
        star[1] += star[2]  # Move down at different speeds
        if star[1] > HEIGHT:
            star[1] = 0
            star[0] = random.randint(0, WIDTH)
        
        # Twinkling effect
        twinkle = abs(math.sin(time_offset * 0.1 + star[0] * 0.01))
        brightness = int(star[3] * 255 * (0.5 + twinkle * 0.5))
        
        size = star[4]
        if size > 1:
            pygame.draw.circle(screen, (brightness, brightness, brightness), 
                             (int(star[0]), int(star[1])), size)
        else:
            screen.set_at((int(star[0]), int(star[1])), (brightness, brightness, brightness))

def draw_player_with_effects(screen, x, y, size, shield_active, trail_particles, frame_count):
    """Draw player with enhanced effects."""
    player_rect = pygame.Rect(x, y, size, size)
    
    # Draw trail
    for trail in trail_particles:
        trail.draw(screen)
    
    # Shield effect with animation
    if shield_active:
        shield_pulse = abs(math.sin(frame_count * 0.1)) * 5
        for i in range(4):
            shield_radius = size + 15 + i * 8 + shield_pulse
            alpha = 120 - i * 25
            s = pygame.Surface((shield_radius * 2, shield_radius * 2), pygame.SRCALPHA)
            pygame.draw.circle(s, (*CYAN, alpha), (shield_radius, shield_radius), shield_radius, 4)
            screen.blit(s, (int(x + size//2 - shield_radius), int(y + size//2 - shield_radius)))
    
    # Player glow with pulse
    pulse = abs(math.sin(frame_count * 0.05)) * 5 + 15
    glow_surface = pygame.Surface((size + pulse * 2, size + pulse * 2), pygame.SRCALPHA)
    pygame.draw.rect(glow_surface, (*GLOW_BLUE, 120), (0, 0, size + pulse * 2, size + pulse * 2), 
                    border_radius=15)
    screen.blit(glow_surface, (x - pulse, y - pulse))
    
    # Player body with gradient effect
    pygame.draw.rect(screen, DARK_BLUE, player_rect, border_radius=10)
    
    # Highlight
    highlight_rect = pygame.Rect(x + 5, y + 5, size - 10, size // 2)
    pygame.draw.rect(screen, BLUE, highlight_rect, border_radius=8)
    
    # Border
    pygame.draw.rect(screen, WHITE, player_rect, 4, border_radius=10)
    
    return player_rect

def draw_block_with_shadow(screen, block, frame_count):
    """Draw block with enhanced shadow and effects."""
    x, y, color = block[0], block[1], block[2]
    
    # Animated rotation
    rotation = (frame_count + y) % 360
    
    # Shadow
    shadow_offset = 8
    shadow_rect = pygame.Rect(x + shadow_offset, y + shadow_offset, BLOCK_SIZE, BLOCK_SIZE)
    shadow_surface = pygame.Surface((BLOCK_SIZE, BLOCK_SIZE), pygame.SRCALPHA)
    pygame.draw.rect(shadow_surface, (0, 0, 0, 120), (0, 0, BLOCK_SIZE, BLOCK_SIZE), border_radius=10)
    screen.blit(shadow_surface, shadow_rect)
    
    # Block body
    block_rect = pygame.Rect(x, y, BLOCK_SIZE, BLOCK_SIZE)
    pygame.draw.rect(screen, color, block_rect, border_radius=10)
    
    # Darker inner section
    darker_color = tuple(max(0, c - 50) for c in color)
    inner_rect = pygame.Rect(x + 5, y + BLOCK_SIZE//2, BLOCK_SIZE - 10, BLOCK_SIZE//2 - 5)
    pygame.draw.rect(screen, darker_color, inner_rect, border_radius=8)
    
    # Highlight with animation
    highlight_size = abs(math.sin(rotation * 0.05)) * 5 + 5
    highlight = pygame.Rect(x + 5, y + 5, BLOCK_SIZE - 10, int(highlight_size))
    pygame.draw.rect(screen, (255, 255, 255, 180), highlight, border_radius=5)
    
    # Border
    pygame.draw.rect(screen, WHITE, block_rect, 2, border_radius=10)
    
    return block_rect

def show_combo_text(screen, combo, x, y, frame_count):
    """Display combo counter with enhanced animation."""
    if combo > 1:
        # Scale based on combo
        base_size = 35
        combo_size = int(base_size + min(combo * 3, 50))
        
        # Pulsing animation
        pulse = abs(math.sin(frame_count * 0.2)) * 5
        combo_size += int(pulse)
        
        combo_font = pygame.font.SysFont("Arial", combo_size, bold=True)
        
        # Color gradient based on combo
        if combo < 5:
            color = GOLD
        elif combo < 10:
            color = (255, 100, 255)
        else:
            color = (255, 50, 50)
        
        combo_text = combo_font.render(f"{combo}x COMBO!", True, color)
        
        # Animated outline
        outline_text = combo_font.render(f"{combo}x COMBO!", True, BLACK)
        for dx, dy in [(-3, -3), (-3, 3), (3, -3), (3, 3)]:
            screen.blit(outline_text, (x + dx, y + dy))
        
        # Glow effect
        glow_surf = combo_font.render(f"{combo}x COMBO!", True, WHITE)
        glow_surf.set_alpha(50)
        for i in range(3):
            offset = (i + 1) * 3
            screen.blit(glow_surf, (x - offset, y - offset))
        
        screen.blit(combo_text, (x, y))
        
        # Streak indicator
        if combo >= 5:
            streak_text = tiny_font.render("ON FIRE! 🔥", True, (255, 100, 0))
            screen.blit(streak_text, (x + combo_text.get_width()//2 - 40, y + combo_size + 5))

def draw_hud(screen, score, high_score, combo, shield_timer, slow_timer, shrink_timer, 
            magnet_timer, fps_display=None):
    """Draw enhanced HUD."""
    # Main score panel
    panel_width = 350
    panel_height = 140
    hud_bg = pygame.Surface((panel_width, panel_height), pygame.SRCALPHA)
    pygame.draw.rect(hud_bg, (0, 0, 0, 180), (0, 0, panel_width, panel_height), border_radius=15)
    pygame.draw.rect(hud_bg, GOLD, (0, 0, panel_width, panel_height), 3, border_radius=15)
    screen.blit(hud_bg, (20, 20))
    
    # Score with icon
    score_text = font.render(f"Score: {score:,}", True, WHITE)
    screen.blit(score_text, (35, 35))
    
    # High score
    high_text = small_font.render(f"Best: {high_score:,}", True, GOLD)
    screen.blit(high_text, (35, 80))
    
    # Difficulty indicator
    diff = game_state.data['difficulty'].upper()
    diff_color = GREEN if diff == 'EASY' else (GOLD if diff == 'NORMAL' else RED)
    diff_text = tiny_font.render(f"Mode: {diff}", True, diff_color)
    screen.blit(diff_text, (35, 115))
    
    # FPS counter (debug)
    if fps_display:
        fps_text = tiny_font.render(f"FPS: {int(fps_display)}", True, (150, 150, 150))
        screen.blit(fps_text, (WIDTH - 100, 20))
    
    # Active power-ups panel
    powerup_y = HEIGHT - 80
    active_powerups = []
    
    if shield_timer > 0:
        active_powerups.append(("🛡 SHIELD", shield_timer, CYAN))
    if slow_timer > 0:
        active_powerups.append(("⏱ SLOW-MO", slow_timer, PINK))
    if shrink_timer > 0:
        active_powerups.append(("↓ SHRINK", shrink_timer, GOLD))
    if magnet_timer > 0:
        active_powerups.append(("🧲 MAGNET", magnet_timer, PURPLE))
    
    for powerup_name, timer, color in active_powerups:
        seconds = timer // 60
        # Power-up panel
        pw_bg = pygame.Surface((220, 40), pygame.SRCALPHA)
        pygame.draw.rect(pw_bg, (0, 0, 0, 180), (0, 0, 220, 40), border_radius=10)
        
        # Progress bar
        bar_width = int((timer / 300) * 200)  # Assuming max 5 seconds
        pygame.draw.rect(pw_bg, color, (10, 25, bar_width, 8), border_radius=4)
        
        screen.blit(pw_bg, (30, powerup_y))
        
        # Text
        pw_text = small_font.render(f"{powerup_name}: {seconds}s", True, color)
        screen.blit(pw_text, (40, powerup_y + 5))
        
        powerup_y -= 50

def check_achievements(score, combo, powerups_collected, achievements_list):
    """Check and unlock achievements."""
    new_achievements = []
    
    # Score milestones
    if score >= 1000 and game_state.unlock_achievement('first_1k'):
        new_achievements.append(Achievement("Getting Started!", "Reached 1,000 points"))
    if score >= 5000 and game_state.unlock_achievement('master'):
        new_achievements.append(Achievement("Master Dodger!", "Reached 5,000 points"))
    if score >= 10000 and game_state.unlock_achievement('legend'):
        new_achievements.append(Achievement("Legend!", "Reached 10,000 points"))
    
    # Combo achievements
    if combo >= 10 and game_state.unlock_achievement('combo_10'):
        new_achievements.append(Achievement("Combo Master!", "10x combo streak"))
    if combo >= 20 and game_state.unlock_achievement('combo_20'):
        new_achievements.append(Achievement("Unstoppable!", "20x combo streak"))
    
    # Power-up achievements
    if powerups_collected >= 5 and game_state.unlock_achievement('collector'):
        new_achievements.append(Achievement("Collector!", "Collected 5 power-ups"))
    
    return new_achievements

def main_menu():
    """Enhanced main menu."""
    stars = [[random.randint(0, WIDTH), random.randint(0, HEIGHT), 
              random.uniform(0.3, 1.5), random.uniform(0.3, 1), random.randint(1, 2)] 
             for _ in range(150)]
    
    particles = []
    menu_time = 0
    selected = 0
    menu_items = ["START GAME", "DIFFICULTY", "STATS", "QUIT"]
    
    # Spawn decorative particles
    particle_spawn_timer = 0
    
    while True:
        menu_time += 1
        clock.tick(FPS)
        
        draw_background(stars, menu_time)
        
        # Spawn floating particles
        particle_spawn_timer += 1
        if particle_spawn_timer > 10:
            particle_spawn_timer = 0
            particles.append(Particle(
                random.randint(0, WIDTH), HEIGHT,
                random.choice([BLUE, CYAN, GOLD, PINK]),
                velocity=(random.uniform(-1, 1), random.uniform(-3, -1)),
                particle_type='sparkle'
            ))
        
        # Update and draw particles
        particles = [p for p in particles if p.update()]
        for particle in particles:
            particle.draw(screen)
        
        # Title with glow
        title = title_font.render("DODGE BLOCKS", True, WHITE)
        title_shadow = title_font.render("DODGE BLOCKS", True, BLUE)
        title_shadow.set_alpha(100)
        
        title_x = WIDTH // 2 - title.get_width() // 2
        title_y = HEIGHT // 4
        
        # Animated title
        title_offset = int(math.sin(menu_time * 0.05) * 10)
        screen.blit(title_shadow, (title_x + 5, title_y + 5))
        screen.blit(title, (title_x, title_y + title_offset))
        
        # Subtitle
        subtitle = small_font.render("Ultimate Edition", True, GOLD)
        screen.blit(subtitle, (WIDTH // 2 - subtitle.get_width() // 2, title_y + 100))
        
        # Menu items
        for i, item in enumerate(menu_items):
            item_y = HEIGHT // 2 + i * 70
            
            if i == selected:
                # Selected item
                item_font = font
                item_color = GOLD
                # Pulse effect
                scale = 1 + abs(math.sin(menu_time * 0.1)) * 0.1
                item_font = pygame.font.SysFont("Arial", int(36 * scale), bold=True)
                
                # Arrow indicators
                arrow_left = font.render("▶", True, GOLD)
                arrow_right = font.render("◀", True, GOLD)
                screen.blit(arrow_left, (WIDTH // 2 - 200, item_y))
                screen.blit(arrow_right, (WIDTH // 2 + 150, item_y))
            else:
                item_font = font
                item_color = WHITE
            
            item_text = item_font.render(item, True, item_color)
            screen.blit(item_text, (WIDTH // 2 - item_text.get_width() // 2, item_y))
        
        # High score display
        high_score_text = small_font.render(
            f"High Score: {game_state.data['high_score']:,}", 
            True, CYAN
        )
        screen.blit(high_score_text, (WIDTH // 2 - high_score_text.get_width() // 2, HEIGHT - 100))
        
        # Controls hint
        controls = tiny_font.render("↑↓ Navigate  |  ENTER Select  |  ESC Quit", True, (150, 150, 150))
        screen.blit(controls, (WIDTH // 2 - controls.get_width() // 2, HEIGHT - 50))
        
        pygame.display.flip()
        
        # Handle input
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    pygame.quit()
                    sys.exit()
                if event.key == pygame.K_UP:
                    selected = (selected - 1) % len(menu_items)
                if event.key == pygame.K_DOWN:
                    selected = (selected + 1) % len(menu_items)
                if event.key == pygame.K_RETURN:
                    if selected == 0:  # Start game
                        return "play"
                    elif selected == 1:  # Difficulty
                        return "difficulty"
                    elif selected == 2:  # Stats
                        return "stats"
                    elif selected == 3:  # Quit
                        pygame.quit()
                        sys.exit()

def difficulty_menu():
    """Difficulty selection menu."""
    difficulties = ["EASY", "NORMAL", "HARD"]
    current = difficulties.index(game_state.data['difficulty'].upper())
    
    stars = [[random.randint(0, WIDTH), random.randint(0, HEIGHT), 
              random.uniform(0.3, 1.5), random.uniform(0.3, 1), random.randint(1, 2)] 
             for _ in range(150)]
    
    menu_time = 0
    
    while True:
        menu_time += 1
        clock.tick(FPS)
        
        draw_background(stars, menu_time)
        
        # Title
        title = big_font.render("SELECT DIFFICULTY", True, WHITE)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, HEIGHT // 4))
        
        # Difficulty options
        for i, diff in enumerate(difficulties):
            item_y = HEIGHT // 2 + i * 80
            
            if i == current:
                color = GOLD
                item_font = pygame.font.SysFont("Arial", 48, bold=True)
                arrow_left = font.render("▶", True, GOLD)
                arrow_right = font.render("◀", True, GOLD)
                screen.blit(arrow_left, (WIDTH // 2 - 250, item_y))
                screen.blit(arrow_right, (WIDTH // 2 + 200, item_y))
            else:
                color = WHITE
                item_font = font
            
            item_text = item_font.render(diff, True, color)
            screen.blit(item_text, (WIDTH // 2 - item_text.get_width() // 2, item_y))
            
            # Description
            descriptions = [
                "Slower blocks, more powerups",
                "Balanced gameplay",
                "Fast blocks, rare powerups"
            ]
            if i == current:
                desc = tiny_font.render(descriptions[i], True, (200, 200, 200))
                screen.blit(desc, (WIDTH // 2 - desc.get_width() // 2, item_y + 45))
        
        controls = tiny_font.render("↑↓ Select  |  ENTER Confirm  |  ESC Back", True, (150, 150, 150))
        screen.blit(controls, (WIDTH // 2 - controls.get_width() // 2, HEIGHT - 50))
        
        pygame.display.flip()
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return
                if event.key == pygame.K_UP:
                    current = (current - 1) % len(difficulties)
                if event.key == pygame.K_DOWN:
                    current = (current + 1) % len(difficulties)
                if event.key == pygame.K_RETURN:
                    game_state.data['difficulty'] = difficulties[current].lower()
                    game_state.save_data()
                    return

def stats_menu():
    """Statistics screen."""
    stars = [[random.randint(0, WIDTH), random.randint(0, HEIGHT), 
              random.uniform(0.3, 1.5), random.uniform(0.3, 1), random.randint(1, 2)] 
             for _ in range(150)]
    
    menu_time = 0
    
    while True:
        menu_time += 1
        clock.tick(FPS)
        
        draw_background(stars, menu_time)
        
        # Title
        title = big_font.render("STATISTICS", True, WHITE)
        screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 80))
        
        # Stats
        stats = [
            ("High Score", f"{game_state.data['high_score']:,}"),
            ("Total Games", f"{game_state.data['total_games']}"),
            ("Best Combo", f"{game_state.data['best_combo']}x"),
            ("Power-ups Collected", f"{game_state.data['total_powerups']}"),
            ("Achievements", f"{len(game_state.data['achievements'])}")
        ]
        
        y_offset = 220
        for label, value in stats:
            label_text = font.render(label, True, CYAN)
            value_text = font.render(value, True, GOLD)
            
            screen.blit(label_text, (WIDTH // 2 - 200, y_offset))
            screen.blit(value_text, (WIDTH // 2 + 50, y_offset))
            y_offset += 70
        
        # Back instruction
        controls = small_font.render("Press ESC to return", True, (150, 150, 150))
        screen.blit(controls, (WIDTH // 2 - controls.get_width() // 2, HEIGHT - 80))
        
        pygame.display.flip()
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return

def game_loop():
    """Enhanced main game loop."""
    # Difficulty modifiers
    diff = game_state.data['difficulty']
    speed_mult = 0.7 if diff == 'easy' else (1.0 if diff == 'normal' else 1.3)
    powerup_chance = 0.005 if diff == 'easy' else (0.003 if diff == 'normal' else 0.002)
    
    # Initialize game state
    player_x = WIDTH // 2 - PLAYER_SIZE // 2
    player_y = HEIGHT - PLAYER_SIZE - 40
    player_size = PLAYER_SIZE
    
    blocks = []
    powerups = []
    particles = []
    trail_particles = []
    floating_texts = []
    achievements_display = []
    
    stars = [[random.randint(0, WIDTH), random.randint(0, HEIGHT), 
              random.uniform(0.5, 2), random.uniform(0.3, 1), random.randint(1, 3)] 
             for _ in range(100)]
    
    score = 0
    combo = 0
    max_combo = 0
    last_dodge_time = 0
    current_speed = INITIAL_BLOCK_SPEED * speed_mult
    powerups_collected = 0
    
    # Power-up states
    shield_active = False
    shield_timer = 0
    slow_active = False
    slow_timer = 0
    shrink_active = False
    shrink_timer = 0
    magnet_active = False
    magnet_timer = 0
    
    running = True
    paused = False
    frame_count = 0
    fps_list = []
    
    while running:
        dt = clock.tick(FPS)
        fps_list.append(clock.get_fps())
        if len(fps_list) > 60:
            fps_list.pop(0)
        avg_fps = sum(fps_list) / len(fps_list) if fps_list else 60
        
        frame_count += 1
        
        # Event Handling
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return score, combo, powerups_collected
                if event.key == pygame.K_p:
                    paused = not paused
        
        if paused:
            # Draw pause screen
            pause_surf = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            pause_surf.fill((0, 0, 0, 150))
            screen.blit(pause_surf, (0, 0))
            
            pause_text = big_font.render("PAUSED", True, WHITE)
            screen.blit(pause_text, (WIDTH // 2 - pause_text.get_width() // 2, HEIGHT // 2))
            
            hint = small_font.render("Press P to continue", True, CYAN)
            screen.blit(hint, (WIDTH // 2 - hint.get_width() // 2, HEIGHT // 2 + 100))
            
            pygame.display.flip()
            continue
        
        # Background
        draw_background(stars, frame_count)
        
        # Movement
        keys = pygame.key.get_pressed()
        if keys[pygame.K_LEFT] and player_x > 0:
            player_x -= PLAYER_SPEED
        if keys[pygame.K_RIGHT] and player_x < WIDTH - player_size:
            player_x += PLAYER_SPEED
        
        # Trail effect
        if frame_count % 3 == 0:
            trail_particles.append(Trail(player_x, player_y, player_size, BLUE))
        
        trail_particles = [t for t in trail_particles if t.update()]
        
        # Block spawning
        if random.random() < 0.06:
            block_x = random.randint(0, WIDTH - BLOCK_SIZE)
            blocks.append([block_x, -BLOCK_SIZE, random.choice(BLOCK_COLORS)])
        
        # Power-up spawning
        if random.random() < powerup_chance and len(powerups) < 2:
            powerup_x = random.randint(50, WIDTH - 50)
            powerup_types = [POWERUP_SHIELD, POWERUP_SLOW, POWERUP_SHRINK, POWERUP_MAGNET]
            powerup_type = random.choice(powerup_types)
            powerups.append(PowerUp(powerup_x, -40, powerup_type))
        
        # Update power-ups
        for powerup in powerups[:]:
            powerup.update()
            if powerup.y > HEIGHT:
                powerups.remove(powerup)
        
        # Calculate effective speed
        effective_speed = current_speed * (0.5 if slow_active else 1.0)
        
        # Update blocks
        player_rect = pygame.Rect(player_x, player_y, player_size, player_size)
        
        for block in blocks[:]:
            block[1] += effective_speed
            block_rect = draw_block_with_shadow(screen, block, frame_count)
            
            # Collision
            if player_rect.colliderect(block_rect):
                if shield_active:
                    shield_active = False
                    shield_timer = 0
                    blocks.remove(block)
                    floating_texts.append(FloatingText(
                        player_x + player_size//2 - 50, player_y - 30, 
                        "SHIELD SAVED!", CYAN, 28
                    ))
                    for _ in range(30):
                        particles.append(Particle(
                            block[0] + BLOCK_SIZE//2, block[1] + BLOCK_SIZE//2, 
                            CYAN, particle_type='explosion'
                        ))
                else:
                    # Game over
                    for _ in range(80):
                        particles.append(Particle(
                            player_x + player_size//2, player_y + player_size//2, 
                            BLUE, particle_type='explosion'
                        ))
                    return score, max_combo, powerups_collected
            
            # Dodge detection
            if (block[1] > player_y + player_size and 
                block[1] < player_y + player_size + 25 and
                abs(block[0] - player_x) < BLOCK_SIZE + player_size and
                abs(block[0] - player_x) > 5):
                
                if frame_count - last_dodge_time < 40:
                    combo += 1
                    if combo > max_combo:
                        max_combo = combo
                    floating_texts.append(FloatingText(
                        player_x + player_size//2 - 60, player_y - 40,
                        f"+{combo * 2} COMBO!", GOLD, 32
                    ))
                else:
                    combo = 1
                    floating_texts.append(FloatingText(
                        player_x + player_size//2 - 40, player_y - 30,
                        "DODGE!", WHITE, 24
                    ))
                
                last_dodge_time = frame_count
                score += combo * 2
                
                # Dodge particles
                for _ in range(5):
                    particles.append(Particle(
                        player_x + player_size//2, player_y,
                        GOLD, particle_type='sparkle'
                    ))
            
            # Remove off-screen
            if block[1] > HEIGHT:
                blocks.remove(block)
        
        # Power-up collection
        for powerup in powerups[:]:
            # Magnet effect
            if magnet_active:
                dx = player_x + player_size//2 - powerup.x
                dy = player_y + player_size//2 - powerup.y
                dist = math.sqrt(dx*dx + dy*dy)
                if dist < 200 and dist > 0:
                    powerup.x += (dx / dist) * 3
                    powerup.y += (dy / dist) * 3
            
            powerup_rect = pygame.Rect(
                powerup.x - powerup.size, powerup.y - powerup.size,
                powerup.size * 2, powerup.size * 2
            )
            
            if player_rect.colliderect(powerup_rect):
                powerups.remove(powerup)
                powerups_collected += 1
                
                floating_texts.append(FloatingText(
                    powerup.x - 50, powerup.y - 50,
                    f"{powerup.name}!", powerup.color, 32
                ))
                
                # Activate power-up
                if powerup.type == POWERUP_SHIELD:
                    shield_active = True
                    shield_timer = 300
                elif powerup.type == POWERUP_SLOW:
                    slow_active = True
                    slow_timer = 240
                elif powerup.type == POWERUP_SHRINK:
                    shrink_active = True
                    shrink_timer = 300
                    player_size = PLAYER_SIZE // 2
                else:  # MAGNET
                    magnet_active = True
                    magnet_timer = 360
                
                # Collection particles
                for _ in range(20):
                    particles.append(Particle(
                        powerup.x, powerup.y, powerup.color, 
                        particle_type='sparkle'
                    ))
        
        # Draw power-ups
        for powerup in powerups:
            powerup.draw(screen)
        
        # Update power-up timers
        if shield_timer > 0:
            shield_timer -= 1
            if shield_timer == 0:
                shield_active = False
        
        if slow_timer > 0:
            slow_timer -= 1
            if slow_timer == 0:
                slow_active = False
        
        if shrink_timer > 0:
            shrink_timer -= 1
            if shrink_timer == 0:
                shrink_active = False
                player_size = PLAYER_SIZE
        
        if magnet_timer > 0:
            magnet_timer -= 1
            if magnet_timer == 0:
                magnet_active = False
        
        # Draw player
        draw_player_with_effects(screen, player_x, player_y, player_size, 
                                shield_active, trail_particles, frame_count)
        
        # Update particles
        particles = [p for p in particles if p.update()]
        for particle in particles:
            particle.draw(screen)
        
        # Update floating text
        floating_texts = [t for t in floating_texts if t.update()]
        for text in floating_texts:
            text.draw(screen)
        
        # Score progression
        score += 1
        if score % 500 == 0:
            current_speed += 0.5 * speed_mult
        
        # Reset combo
        if frame_count - last_dodge_time > 80:
            combo = 0
        
        # Check achievements
        new_achievements = check_achievements(score, max_combo, powerups_collected, achievements_display)
        achievements_display.extend(new_achievements)
        
        # Update and draw achievements
        achievements_display = [a for a in achievements_display if a.update()]
        for achievement in achievements_display:
            achievement.draw(screen)
        
        # Draw HUD
        draw_hud(screen, score, game_state.data['high_score'], combo,
                shield_timer, slow_timer, shrink_timer, magnet_timer, avg_fps)
        
        # Combo display
        if combo > 1:
            show_combo_text(screen, combo, WIDTH // 2 - 120, 80, frame_count)
        
        pygame.display.flip()

def game_over_screen(final_score, best_combo, powerups_collected):
    """Enhanced game over screen."""
    # Update stats
    game_state.update_stats(final_score, best_combo, powerups_collected)
    
    particles = []
    for _ in range(150):
        particles.append(Particle(
            random.randint(0, WIDTH), random.randint(0, HEIGHT),
            random.choice([BLUE, GOLD, CYAN, PINK]), particle_type='sparkle'
        ))
    
    stars = [[random.randint(0, WIDTH), random.randint(0, HEIGHT), 
              random.uniform(0.5, 2), random.uniform(0.3, 1), random.randint(1, 3)] 
             for _ in range(100)]
    
    alpha = 0
    menu_time = 0
    
    # Check if new high score
    is_high_score = final_score >= game_state.data['high_score']
    
    while True:
        menu_time += 1
        clock.tick(FPS)
        
        draw_background(stars, menu_time)
        
        # Update particles
        particles = [p for p in particles if p.update()]
        for particle in particles:
            particle.draw(screen)
        
        # Fade in
        if alpha < 255:
            alpha = min(alpha + 3, 255)
        
        # Game over text
        go_text = big_font.render("GAME OVER", True, RED if not is_high_score else GOLD)
        go_text.set_alpha(alpha)
        screen.blit(go_text, (WIDTH//2 - go_text.get_width()//2, HEIGHT//5))
        
        # High score indicator
        if is_high_score and alpha > 200:
            hs_text = font.render("🏆 NEW HIGH SCORE! 🏆", True, GOLD)
            pulse = abs(math.sin(menu_time * 0.1))
            hs_text.set_alpha(int(200 + pulse * 55))
            screen.blit(hs_text, (WIDTH//2 - hs_text.get_width()//2, HEIGHT//5 + 100))
        
        # Stats panel
        panel_y = HEIGHT // 2 - 50
        stats = [
            ("Final Score", f"{final_score:,}", WHITE),
            ("Best Combo", f"{best_combo}x", GOLD),
            ("Power-ups", f"{powerups_collected}", CYAN),
            ("High Score", f"{game_state.data['high_score']:,}", GOLD)
        ]
        
        for label, value, color in stats:
            label_text = small_font.render(label, True, (200, 200, 200))
            value_text = font.render(value, True, color)
            
            label_text.set_alpha(alpha)
            value_text.set_alpha(alpha)
            
            screen.blit(label_text, (WIDTH//2 - 200, panel_y))
            screen.blit(value_text, (WIDTH//2 + 50, panel_y))
            panel_y += 60
        
        # Instructions
        retry_text = small_font.render("Press SPACE to Play Again", True, GREEN)
        menu_text = small_font.render("Press ESC for Menu", True, WHITE)
        
        retry_text.set_alpha(alpha)
        menu_text.set_alpha(alpha)
        
        screen.blit(retry_text, (WIDTH//2 - retry_text.get_width()//2, HEIGHT * 4//5))
        screen.blit(menu_text, (WIDTH//2 - menu_text.get_width()//2, HEIGHT * 4//5 + 50))
        
        pygame.display.flip()
        
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    return "play"
                if event.key == pygame.K_ESCAPE:
                    return "menu"

def main():
    """Main game flow."""
    while True:
        action = main_menu()
        
        if action == "play":
            final_score, best_combo, powerups = game_loop()
            action = game_over_screen(final_score, best_combo, powerups)
            if action == "menu":
                continue
        elif action == "difficulty":
            difficulty_menu()
        elif action == "stats":
            stats_menu()

if __name__ == "__main__":
    print("\n" + "="*70)
    print("DODGE THE BLOCKS - Ultimate Edition")
    print("="*70)
    print("Controls:")
    print("  Arrow Keys  - Move player")
    print("  P           - Pause game")
    print("  ESC         - Menu/Quit")
    print("\nFeatures:")
    print("  • Multiple difficulty modes")
    print("  • Achievement system")
    print("  • Power-ups and combos")
    print("  • Statistics tracking")
    print("="*70 + "\n")
    
    main()