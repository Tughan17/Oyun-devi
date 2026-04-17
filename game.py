"""
Space Invaders - OOP Tabanlı Oyun
Author: Student
Nesne Tabanlı Programlama Prensipleri:
  - Encapsulation (Kapsülleme)
  - Inheritance (Kalıtım)
  - Polymorphism (Çok Biçimlilik)
  - Abstraction (Soyutlama)
"""

import pygame
import random
import math
import sys
import os

pygame.init()

# ─────────────────────────────────────────────
# CONSTANTS
# ─────────────────────────────────────────────
WIDTH, HEIGHT = 800, 600
FPS = 60
WHITE  = (255, 255, 255)
BLACK  = (0,   0,   0)
GREEN  = (0,   255, 0)
RED    = (255, 0,   0)
BLUE   = (0,   100, 255)
YELLOW = (255, 220, 0)
CYAN   = (0,   220, 220)
GRAY   = (120, 120, 120)
PURPLE = (180, 0,   255)
ORANGE = (255, 140, 0)


# ─────────────────────────────────────────────
# ABSTRACTION: Abstract base class
# ─────────────────────────────────────────────
class GameObject:
    """
    Tüm oyun nesnelerinin temel soyut sınıfı.
    Soyutlama (Abstraction) prensibini uygular:
    update() ve draw() metodları alt sınıflarda
    zorunlu olarak tanımlanmalıdır.
    """
    def __init__(self, x: float, y: float, width: int, height: int, color: tuple):
        self._x = x          # Kapsülleme: protected attribute
        self._y = y
        self._width = width
        self._height = height
        self._color = color
        self._active = True

    # ── Properties (Encapsulation) ──
    @property
    def x(self): return self._x
    @x.setter
    def x(self, val): self._x = val

    @property
    def y(self): return self._y
    @y.setter
    def y(self, val): self._y = val

    @property
    def active(self): return self._active
    @active.setter
    def active(self, val): self._active = val

    def get_rect(self) -> pygame.Rect:
        return pygame.Rect(int(self._x), int(self._y), self._width, self._height)

    def collides_with(self, other: "GameObject") -> bool:
        return self.get_rect().colliderect(other.get_rect())

    # ── Abstract methods (Abstraction) ──
    def update(self, *args, **kwargs):
        raise NotImplementedError("update() must be implemented by subclass")

    def draw(self, surface: pygame.Surface):
        raise NotImplementedError("draw() must be implemented by subclass")


# ─────────────────────────────────────────────
# Bullet – Mermi sınıfı
# ─────────────────────────────────────────────
class Bullet(GameObject):
    """Mermi nesnesi. GameObject'ten kalıtım alır."""
    def __init__(self, x: float, y: float, speed: float, color: tuple, damage: int = 1):
        super().__init__(x, y, 4, 12, color)
        self.__speed = speed       # Kapsülleme: private attribute
        self.__damage = damage

    @property
    def damage(self): return self.__damage

    def update(self):
        self._y += self.__speed
        if self._y < -20 or self._y > HEIGHT + 20:
            self._active = False

    def draw(self, surface: pygame.Surface):
        pygame.draw.rect(surface, self._color,
                         (int(self._x), int(self._y), self._width, self._height),
                         border_radius=2)
        # Glow effect
        glow = pygame.Surface((self._width + 4, self._height + 4), pygame.SRCALPHA)
        pygame.draw.rect(glow, (*self._color, 60),
                         (0, 0, self._width + 4, self._height + 4), border_radius=3)
        surface.blit(glow, (int(self._x) - 2, int(self._y) - 2))


# ─────────────────────────────────────────────
# Player – Oyuncu sınıfı
# ─────────────────────────────────────────────
class Player(GameObject):
    """
    Oyuncu uzay gemisi.
    Kapsülleme: can, skor, ateş hızı gibi özellikler
    private/protected olarak saklanır.
    """
    def __init__(self, x: float, y: float):
        super().__init__(x, y, 48, 32, CYAN)
        self.__health   = 3
        self.__score    = 0
        self.__shoot_cd = 0          # cooldown
        self.__shoot_delay = 18      # frames between shots
        self.__speed    = 5
        self.__bullets: list[Bullet] = []
        self.__invincible = 0        # invincibility frames after hit

    # ── Properties ──
    @property
    def health(self): return self.__health

    @property
    def score(self): return self.__score

    @property
    def bullets(self): return self.__bullets

    def add_score(self, pts: int):
        self.__score += pts

    def take_damage(self):
        if self.__invincible > 0:
            return False
        self.__health -= 1
        self.__invincible = 120
        return True

    def shoot(self):
        if self.__shoot_cd <= 0:
            bx = self._x + self._width // 2 - 2
            by = self._y - 14
            self.__bullets.append(Bullet(bx, by, -10, CYAN, damage=1))
            self.__shoot_cd = self.__shoot_delay
            return True
        return False

    def update(self, keys):
        if keys[pygame.K_LEFT]  and self._x > 0:
            self._x -= self.__speed
        if keys[pygame.K_RIGHT] and self._x < WIDTH - self._width:
            self._x += self.__speed
        if keys[pygame.K_SPACE]:
            self.shoot()

        self.__shoot_cd  = max(0, self.__shoot_cd - 1)
        self.__invincible = max(0, self.__invincible - 1)

        for b in self.__bullets:
            b.update()
        self.__bullets = [b for b in self.__bullets if b.active]

    def draw(self, surface: pygame.Surface):
        # Invincibility flicker
        if self.__invincible > 0 and (self.__invincible // 6) % 2 == 0:
            return

        x, y, w, h = int(self._x), int(self._y), self._width, self._height
        # Body
        pygame.draw.polygon(surface, self._color, [
            (x + w//2, y), (x, y + h), (x + w, y + h)
        ])
        # Cockpit
        pygame.draw.circle(surface, WHITE, (x + w//2, y + h//2 + 4), 7)
        pygame.draw.circle(surface, BLUE,  (x + w//2, y + h//2 + 4), 4)
        # Engine glow
        pygame.draw.circle(surface, ORANGE, (x + w//2, y + h), 5)

        for b in self.__bullets:
            b.draw(surface)


# ─────────────────────────────────────────────
# Enemy – Düşman hiyerarşisi (Inheritance + Polymorphism)
# ─────────────────────────────────────────────
class Enemy(GameObject):
    """
    Temel düşman sınıfı.
    Kalıtım: tüm düşman türleri bu sınıftan türer.
    """
    def __init__(self, x, y, width, height, color, health, score_value, speed=1.0):
        super().__init__(x, y, width, height, color)
        self._health      = health
        self._score_value = score_value
        self._speed_x     = speed
        self._shoot_timer = random.randint(60, 180)
        self._bullets: list[Bullet] = []
        self._anim_frame  = 0

    @property
    def score_value(self): return self._score_value

    @property
    def bullets(self): return self._bullets

    def take_damage(self, amount: int = 1):
        self._health -= amount
        if self._health <= 0:
            self._active = False
            return True
        return False

    def move_horizontal(self, dx: float):
        self._x += dx

    def move_down(self, dy: float):
        self._y += dy

    def try_shoot(self) -> bool:
        self._shoot_timer -= 1
        if self._shoot_timer <= 0:
            self._shoot_timer = random.randint(90, 240)
            bx = self._x + self._width // 2 - 2
            by = self._y + self._height
            self._bullets.append(Bullet(bx, by, 4, RED, damage=1))
            return True
        return False

    def update(self):
        self._anim_frame = (self._anim_frame + 1) % 60
        for b in self._bullets:
            b.update()
        self._bullets = [b for b in self._bullets if b.active]

    # ── Polimorfizm: her alt sınıf kendi çizimini yapar ──
    def draw(self, surface: pygame.Surface):
        pygame.draw.rect(surface, self._color,
                         (int(self._x), int(self._y), self._width, self._height))
        for b in self._bullets:
            b.draw(surface)


class BasicEnemy(Enemy):
    """Standart düşman – düşük can, düşük puan."""
    def __init__(self, x, y):
        super().__init__(x, y, 36, 28, GREEN, health=1, score_value=10, speed=1.0)

    def draw(self, surface: pygame.Surface):
        x, y = int(self._x), int(self._y)
        # Body
        pygame.draw.rect(surface, self._color, (x + 4, y + 6, 28, 18), border_radius=4)
        # Eyes (animasyonlu)
        eye_y = y + 12
        blink = (self._anim_frame // 20) % 3 == 0
        if not blink:
            pygame.draw.circle(surface, BLACK, (x + 12, eye_y), 4)
            pygame.draw.circle(surface, BLACK, (x + 24, eye_y), 4)
            pygame.draw.circle(surface, WHITE, (x + 12, eye_y), 2)
            pygame.draw.circle(surface, WHITE, (x + 24, eye_y), 2)
        # Antennae
        pygame.draw.line(surface, self._color, (x + 12, y + 6), (x + 8,  y), 2)
        pygame.draw.line(surface, self._color, (x + 24, y + 6), (x + 28, y), 2)
        pygame.draw.circle(surface, WHITE, (x + 8,  y), 2)
        pygame.draw.circle(surface, WHITE, (x + 28, y), 2)
        for b in self._bullets:
            b.draw(surface)


class ArmoredEnemy(Enemy):
    """Zırhlı düşman – yüksek can, yüksek puan. Kalıtım ile genişletildi."""
    def __init__(self, x, y):
        super().__init__(x, y, 40, 32, YELLOW, health=3, score_value=30, speed=0.7)
        self.__shield_color = YELLOW

    def take_damage(self, amount: int = 1):
        dead = super().take_damage(amount)
        # Renk hasara göre değişir (görsel feedback)
        if self._health == 2:
            self._color = ORANGE
        elif self._health == 1:
            self._color = RED
        return dead

    def draw(self, surface: pygame.Surface):
        x, y = int(self._x), int(self._y)
        pygame.draw.rect(surface, self._color, (x, y + 8, 40, 20), border_radius=6)
        # Helmet / armor top
        pygame.draw.rect(surface, self._color, (x + 6, y, 28, 14), border_radius=3)
        # Visor
        pygame.draw.rect(surface, BLACK, (x + 10, y + 4, 20, 8), border_radius=2)
        pygame.draw.rect(surface, CYAN,  (x + 12, y + 5, 16, 5), border_radius=1)
        # Health pips
        for i in range(self._health):
            pygame.draw.circle(surface, GREEN, (x + 8 + i * 12, y + 32), 4)
        for b in self._bullets:
            b.draw(surface)


class BossEnemy(Enemy):
    """
    Boss düşman – çok fazla can, hızlı ateş, özel çizim.
    Polimorfizm: try_shoot() ve draw() tamamen override edildi.
    """
    def __init__(self, x, y):
        super().__init__(x, y, 80, 56, PURPLE, health=20, score_value=200, speed=1.5)
        self.__phase = 1
        self.__shoot_pattern = 0

    @property
    def phase(self): return self.__phase

    def take_damage(self, amount: int = 1):
        dead = super().take_damage(amount)
        if self._health <= 10 and self.__phase == 1:
            self.__phase = 2
            self._color  = RED
            self._speed_x *= 1.5
        return dead

    def try_shoot(self) -> bool:
        self._shoot_timer -= 1
        if self._shoot_timer <= 0:
            self._shoot_timer = 40 if self.__phase == 2 else 60
            cx = self._x + self._width // 2
            self.__shoot_pattern = (self.__shoot_pattern + 1) % 3
            if self.__shoot_pattern == 0:
                # Single shot
                self._bullets.append(Bullet(cx - 2, self._y + self._height, 5, RED))
            elif self.__shoot_pattern == 1:
                # Spread shot
                for ang in [-15, 0, 15]:
                    rad = math.radians(ang)
                    self._bullets.append(
                        Bullet(cx - 2, self._y + self._height,
                               5 * math.cos(rad) if ang else 5,
                               RED))
            else:
                # Double shot
                self._bullets.append(Bullet(cx - 20, self._y + self._height, 5, ORANGE))
                self._bullets.append(Bullet(cx + 16, self._y + self._height, 5, ORANGE))
            return True
        return False

    def draw(self, surface: pygame.Surface):
        x, y = int(self._x), int(self._y)
        w, h = self._width, self._height
        # Main body
        pygame.draw.ellipse(surface, self._color, (x, y + 16, w, h - 16))
        pygame.draw.ellipse(surface, self._color, (x + 12, y, w - 24, 32))
        # Eyes
        offset = int(math.sin(self._anim_frame * 0.15) * 2)
        pygame.draw.circle(surface, RED,   (x + 22, y + 26 + offset), 8)
        pygame.draw.circle(surface, RED,   (x + 58, y + 26 - offset), 8)
        pygame.draw.circle(surface, WHITE, (x + 22, y + 26 + offset), 4)
        pygame.draw.circle(surface, WHITE, (x + 58, y + 26 - offset), 4)
        # Health bar
        bar_w = int(w * (self._health / 20))
        pygame.draw.rect(surface, GRAY,  (x, y - 10, w, 6))
        pygame.draw.rect(surface, GREEN, (x, y - 10, bar_w, 6))
        # Phase indicator
        if self.__phase == 2:
            pygame.draw.rect(surface, RED, (x, y, w, h), 2)
        for b in self._bullets:
            b.draw(surface)


# ─────────────────────────────────────────────
# Shield – Kalkan
# ─────────────────────────────────────────────
class Shield(GameObject):
    """Oyuncuyu koruyan yıkılabilir kalkan."""
    def __init__(self, x, y):
        super().__init__(x, y, 60, 20, (0, 180, 80))
        self.__health = 4

    @property
    def health(self): return self.__health

    def take_damage(self):
        self.__health -= 1
        if self.__health <= 0:
            self._active = False

    def update(self):
        pass

    def draw(self, surface: pygame.Surface):
        ratio = self.__health / 4
        col = (int(255 * (1 - ratio)), int(180 * ratio), 0)
        x, y = int(self._x), int(self._y)
        pygame.draw.rect(surface, col, (x, y, self._width, self._height), border_radius=6)
        for i in range(self.__health):
            pygame.draw.rect(surface, WHITE, (x + 4 + i * 14, y + 4, 10, 12), border_radius=2)


# ─────────────────────────────────────────────
# Particle – Patlama efekti
# ─────────────────────────────────────────────
class Particle:
    """Patlama efekti için parçacık nesnesi."""
    def __init__(self, x, y, color):
        self.x = x + random.uniform(-10, 10)
        self.y = y + random.uniform(-10, 10)
        angle = random.uniform(0, 2 * math.pi)
        speed = random.uniform(1, 5)
        self.vx = math.cos(angle) * speed
        self.vy = math.sin(angle) * speed
        self.color = color
        self.life  = random.randint(20, 50)
        self.max_life = self.life
        self.radius = random.randint(2, 5)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.1
        self.life -= 1

    def draw(self, surface):
        alpha = int(255 * (self.life / self.max_life))
        r = max(1, int(self.radius * (self.life / self.max_life)))
        pygame.draw.circle(surface, self.color, (int(self.x), int(self.y)), r)


# ─────────────────────────────────────────────
# EnemyFormation – Düşman formasyonu (Composite pattern)
# ─────────────────────────────────────────────
class EnemyFormation:
    """
    Düşman grubunu yönetir.
    Kapsülleme: hareket mantığı ve oluşturma içeride gizli.
    """
    def __init__(self, level: int):
        self.__enemies: list[Enemy] = []
        self.__direction = 1
        self.__speed = 0.8 + level * 0.2
        self.__drop_amount = 20
        self.__level = level
        self.__boss: BossEnemy | None = None
        self._build_formation(level)

    @property
    def enemies(self): return self.__enemies

    @property
    def boss(self): return self.__boss

    def _build_formation(self, level):
        rows = min(3 + level // 2, 5)
        cols = min(8 + level, 12)
        for row in range(rows):
            for col in range(cols):
                x = 60 + col * 58
                y = 60 + row * 50
                if level >= 3 and row == 0:
                    self.__enemies.append(ArmoredEnemy(x, y))
                else:
                    self.__enemies.append(BasicEnemy(x, y))

        # Boss every 3 levels
        if level % 3 == 0:
            self.__boss = BossEnemy(WIDTH // 2 - 40, 40)
            self.__enemies.append(self.__boss)

    def update(self):
        if not self.__enemies:
            return

        # Determine movement
        move_down = False
        for e in self.__enemies:
            if (self.__direction > 0 and e.x + e._width >= WIDTH - 10) or \
               (self.__direction < 0 and e.x <= 10):
                move_down = True
                self.__direction *= -1
                break

        dx = self.__speed * self.__direction
        for e in self.__enemies:
            if move_down:
                e.move_down(self.__drop_amount)
            else:
                e.move_horizontal(dx)
            e.update()
            e.try_shoot()

        self.__enemies = [e for e in self.__enemies if e.active]

    def lowest_y(self) -> float:
        if not self.__enemies:
            return 0
        return max(e.y + e._height for e in self.__enemies)

    def all_bullets(self) -> list[Bullet]:
        bullets = []
        for e in self.__enemies:
            bullets.extend(e.bullets)
        return bullets

    def increase_speed(self):
        self.__speed *= 1.05


# ─────────────────────────────────────────────
# HUD – Heads-Up Display
# ─────────────────────────────────────────────
class HUD:
    """Oyun arayüzü (puan, can, seviye göstergesi)."""
    def __init__(self, font_big, font_small):
        self.__font_big   = font_big
        self.__font_small = font_small

    def draw(self, surface, player: Player, level: int):
        # Score
        score_txt = self.__font_big.render(f"SCORE: {player.score}", True, WHITE)
        surface.blit(score_txt, (10, 10))

        # Level
        lvl_txt = self.__font_small.render(f"LEVEL {level}", True, YELLOW)
        surface.blit(lvl_txt, (WIDTH // 2 - lvl_txt.get_width() // 2, 14))

        # Lives
        for i in range(player.health):
            pygame.draw.polygon(surface, CYAN, [
                (WIDTH - 30 - i * 35, HEIGHT - 20),
                (WIDTH - 14 - i * 35, HEIGHT - 20),
                (WIDTH - 22 - i * 35, HEIGHT - 36),
            ])


# ─────────────────────────────────────────────
# GameStateManager – Durum makinesi
# ─────────────────────────────────────────────
class GameStateManager:
    """
    Oyun durumlarını (menü, oyun, game over, kazandı)
    yönetir. Kapsülleme ile durum geçişleri kontrol altında.
    """
    MENU     = "menu"
    PLAYING  = "playing"
    GAMEOVER = "gameover"
    WIN      = "win"
    PAUSED   = "paused"

    def __init__(self):
        self.__state = self.MENU

    @property
    def state(self): return self.__state

    def transition(self, new_state: str):
        valid = {self.MENU, self.PLAYING, self.GAMEOVER, self.WIN, self.PAUSED}
        if new_state in valid:
            self.__state = new_state


# ─────────────────────────────────────────────
# Game – Ana oyun sınıfı (Facade pattern)
# ─────────────────────────────────────────────
class Game:
    """
    Tüm sistemleri bir araya getiren ana oyun sınıfı.
    """
    def __init__(self):
        self.__screen  = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Space Invaders – OOP Edition")
        self.__clock   = pygame.time.Clock()
        self.__font_big   = pygame.font.SysFont("consolas", 28, bold=True)
        self.__font_small = pygame.font.SysFont("consolas", 20)
        self.__font_huge  = pygame.font.SysFont("consolas", 52, bold=True)

        self.__state_mgr = GameStateManager()
        self.__reset_game()

        # Starfield background
        self.__stars = [(random.randint(0, WIDTH), random.randint(0, HEIGHT),
                         random.uniform(0.5, 2.5)) for _ in range(150)]

    def __reset_game(self):
        self.__player    = Player(WIDTH // 2 - 24, HEIGHT - 70)
        self.__level     = 1
        self.__formation = EnemyFormation(self.__level)
        self.__shields   = self.__create_shields()
        self.__particles: list[Particle] = []
        self.__hud       = HUD(self.__font_big, self.__font_small)
        self.__high_score = 0

    def __create_shields(self) -> list[Shield]:
        shields = []
        for i in range(4):
            sx = 80 + i * (WIDTH // 4)
            shields.append(Shield(sx, HEIGHT - 130))
        return shields

    # ── Explosion ──
    def __spawn_explosion(self, x, y, color, count=20):
        for _ in range(count):
            self.__particles.append(Particle(x, y, color))

    # ── Collision detection ──
    def __check_collisions(self):
        # Player bullets vs enemies
        for bullet in self.__player.bullets[:]:
            for enemy in self.__formation.enemies[:]:
                if bullet.collides_with(enemy):
                    bullet.active = False
                    killed = enemy.take_damage(bullet.damage)
                    if killed:
                        self.__player.add_score(enemy.score_value)
                        self.__spawn_explosion(
                            enemy.x + enemy._width // 2,
                            enemy.y + enemy._height // 2,
                            enemy._color, 25)
                        self.__formation.increase_speed()
                    else:
                        self.__spawn_explosion(enemy.x, enemy.y, WHITE, 8)

        # Player bullets vs shields
        for bullet in self.__player.bullets[:]:
            for shield in self.__shields:
                if shield.active and bullet.collides_with(shield):
                    bullet.active = False
                    shield.take_damage()

        # Enemy bullets vs player
        for bullet in self.__formation.all_bullets():
            if bullet.active and bullet.collides_with(self.__player):
                bullet.active = False
                hit = self.__player.take_damage()
                if hit:
                    self.__spawn_explosion(
                        self.__player.x + 24, self.__player.y + 16, RED, 30)

        # Enemy bullets vs shields
        for bullet in self.__formation.all_bullets():
            for shield in self.__shields:
                if shield.active and bullet.collides_with(shield):
                    bullet.active = False
                    shield.take_damage()

    # ── Draw background ──
    def __draw_background(self):
        self.__screen.fill((5, 5, 20))
        for sx, sy, spd in self.__stars:
            size = 1 if spd < 1.5 else 2
            pygame.draw.circle(self.__screen, (200, 200, 255), (int(sx), int(sy)), size)

    def __scroll_stars(self):
        self.__stars = [
            (sx, (sy + spd * 0.3) % HEIGHT, spd)
            for sx, sy, spd in self.__stars
        ]

    # ── Screen renderers ──
    def __draw_menu(self):
        self.__draw_background()
        title = self.__font_huge.render("SPACE INVADERS", True, CYAN)
        self.__screen.blit(title, (WIDTH // 2 - title.get_width() // 2, 130))

        sub = self.__font_big.render("OOP Edition", True, YELLOW)
        self.__screen.blit(sub, (WIDTH // 2 - sub.get_width() // 2, 200))

        for i, line in enumerate([
            "ENTER  →  Start Game",
            "ARROWS →  Move",
            "SPACE  →  Shoot",
            "P      →  Pause",
        ]):
            txt = self.__font_small.render(line, True, WHITE)
            self.__screen.blit(txt, (WIDTH // 2 - txt.get_width() // 2, 300 + i * 36))

        hs = self.__font_small.render(f"HIGH SCORE: {self.__high_score}", True, GREEN)
        self.__screen.blit(hs, (WIDTH // 2 - hs.get_width() // 2, 490))

    def __draw_gameover(self):
        self.__draw_background()
        go = self.__font_huge.render("GAME OVER", True, RED)
        self.__screen.blit(go, (WIDTH // 2 - go.get_width() // 2, 180))
        sc = self.__font_big.render(f"Score: {self.__player.score}", True, WHITE)
        self.__screen.blit(sc, (WIDTH // 2 - sc.get_width() // 2, 280))
        rs = self.__font_small.render("ENTER to Retry   ESC to Menu", True, GRAY)
        self.__screen.blit(rs, (WIDTH // 2 - rs.get_width() // 2, 360))

    def __draw_win(self):
        self.__draw_background()
        win = self.__font_huge.render("YOU WIN!", True, GREEN)
        self.__screen.blit(win, (WIDTH // 2 - win.get_width() // 2, 180))
        sc = self.__font_big.render(f"Score: {self.__player.score}", True, WHITE)
        self.__screen.blit(sc, (WIDTH // 2 - sc.get_width() // 2, 280))
        nx = self.__font_small.render("ENTER → Next Level", True, CYAN)
        self.__screen.blit(nx, (WIDTH // 2 - nx.get_width() // 2, 360))

    def __draw_paused(self):
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 140))
        self.__screen.blit(overlay, (0, 0))
        p = self.__font_huge.render("PAUSED", True, YELLOW)
        self.__screen.blit(p, (WIDTH // 2 - p.get_width() // 2, HEIGHT // 2 - 40))

    # ── Main game loop frame ──
    def __update_playing(self, keys):
        self.__scroll_stars()
        self.__player.update(keys)
        self.__formation.update()
        self.__check_collisions()

        # Update particles
        for p in self.__particles:
            p.update()
        self.__particles = [p for p in self.__particles if p.life > 0]

        # Win condition
        if not self.__formation.enemies:
            self.__high_score = max(self.__high_score, self.__player.score)
            self.__state_mgr.transition(GameStateManager.WIN)

        # Lose conditions
        if self.__player.health <= 0:
            self.__high_score = max(self.__high_score, self.__player.score)
            self.__state_mgr.transition(GameStateManager.GAMEOVER)

        if self.__formation.lowest_y() >= HEIGHT - 80:
            self.__high_score = max(self.__high_score, self.__player.score)
            self.__state_mgr.transition(GameStateManager.GAMEOVER)

    def __draw_playing(self):
        self.__draw_background()
        self.__player.draw(self.__screen)
        for e in self.__formation.enemies:
            e.draw(self.__screen)
        for s in self.__shields:
            if s.active:
                s.draw(self.__screen)
        for p in self.__particles:
            p.draw(self.__screen)
        self.__hud.draw(self.__screen, self.__player, self.__level)

        # Bottom line
        pygame.draw.line(self.__screen, GRAY, (0, HEIGHT - 50), (WIDTH, HEIGHT - 50), 1)

    # ── Main run loop ──
    def run(self):
        running = True
        while running:
            keys = pygame.key.get_pressed()

            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                if event.type == pygame.KEYDOWN:
                    st = self.__state_mgr.state
                    if event.key == pygame.K_ESCAPE:
                        if st == GameStateManager.PLAYING:
                            self.__state_mgr.transition(GameStateManager.MENU)
                        elif st in (GameStateManager.MENU, GameStateManager.PAUSED):
                            running = False

                    if event.key == pygame.K_RETURN:
                        if st == GameStateManager.MENU:
                            self.__reset_game()
                            self.__state_mgr.transition(GameStateManager.PLAYING)
                        elif st == GameStateManager.GAMEOVER:
                            self.__reset_game()
                            self.__state_mgr.transition(GameStateManager.PLAYING)
                        elif st == GameStateManager.WIN:
                            self.__level += 1
                            old_score = self.__player.score
                            self.__player = Player(WIDTH // 2 - 24, HEIGHT - 70)
                            self.__player.add_score(old_score)
                            self.__formation = EnemyFormation(self.__level)
                            self.__shields   = self.__create_shields()
                            self.__state_mgr.transition(GameStateManager.PLAYING)

                    if event.key == pygame.K_p and st == GameStateManager.PLAYING:
                        self.__state_mgr.transition(GameStateManager.PAUSED)
                    elif event.key == pygame.K_p and st == GameStateManager.PAUSED:
                        self.__state_mgr.transition(GameStateManager.PLAYING)

            # State-based update & draw
            state = self.__state_mgr.state
            if state == GameStateManager.PLAYING:
                self.__update_playing(keys)
                self.__draw_playing()
            elif state == GameStateManager.MENU:
                self.__scroll_stars()
                self.__draw_menu()
            elif state == GameStateManager.GAMEOVER:
                self.__scroll_stars()
                self.__draw_gameover()
            elif state == GameStateManager.WIN:
                self.__scroll_stars()
                self.__draw_win()
            elif state == GameStateManager.PAUSED:
                self.__draw_playing()
                self.__draw_paused()

            pygame.display.flip()
            self.__clock.tick(FPS)

        pygame.quit()
        sys.exit()


# ─────────────────────────────────────────────
# Entry point
# ─────────────────────────────────────────────
if __name__ == "__main__":
    game = Game()
    game.run()
