import pygame
import sys
import random
import time
import os

# --- ІНІЦІАЛІЗАЦІЯ ---
pygame.init()
pygame.mixer.init()

# --- НАЛАШТУВАННЯ ЕКРАНА (50% від монітора) ---
info = pygame.display.Info()
WIDTH = int(info.current_w * 0.5)
HEIGHT = int(info.current_h * 0.5)
# Мінімальні розміри для захисту від надто малих екранів
WIDTH = max(WIDTH, 800)
HEIGHT = max(HEIGHT, 600)

screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("Морська Баталія: Ultimate Edition")
clock = pygame.time.Clock()

# --- ШЛЯХИ ТА РЕСУРСИ (Звуки) ---
BASE_PATH = r'C:\Users\1\PyCharmMiscProject'
SOUNDS_PATH = os.path.join(BASE_PATH, 'звуки')

sound_hit = None
sound_miss = None
try:
    if os.path.exists(os.path.join(SOUNDS_PATH, 'waves_atlantic_ocean.mp3')):
        pygame.mixer.music.load(os.path.join(SOUNDS_PATH, 'waves_atlantic_ocean.mp3'))
        pygame.mixer.music.play(-1)

    if os.path.exists(os.path.join(SOUNDS_PATH, 'soundreality-explosion.mp3')):
        sound_hit = pygame.mixer.Sound(os.path.join(SOUNDS_PATH, 'soundreality-explosion.mp3'))

    if os.path.exists(os.path.join(SOUNDS_PATH, 'universfield-water-splash.mp3')):
        sound_miss = pygame.mixer.Sound(os.path.join(SOUNDS_PATH, 'universfield-water-splash.mp3'))
except Exception as e:
    print(f"Не вдалося завантажити звуки: {e}")

# --- КОЛЬОРИ ---
C_BG = (230, 225, 215)
C_GRID = (40, 50, 60)
C_WATER = (173, 216, 230)
C_WATER_HOVER = (135, 206, 235)
C_GOLD = (218, 165, 32)
C_TEXT = (30, 30, 30)
C_BTN = (180, 190, 200)
C_BTN_HOVER = (150, 160, 170)
C_HIT = (200, 50, 50)
C_MISS = (50, 100, 150)
C_SUNK = (30, 30, 30)
C_VALID = (50, 200, 50)
C_INVALID = (200, 50, 50)
C_OVERLAY = (0, 0, 0, 180)

SHIP_COLORS = [(80, 80, 80), (180, 60, 60), (60, 120, 180)]

# --- РОЗМІРИ ---
CELL_SIZE = int(HEIGHT * 0.065)
BOARD_SIZE = CELL_SIZE * 10

# --- СТАНИ ГРИ ---
S_MENU = "MENU"
S_BOT_SELECT = "BOT_SELECT"
S_SETUP = "SETUP"
S_TRANSITION = "TRANSITION"
S_GAME = "GAME"
S_VICTORY = "VICTORY"

# --- ШРИФТИ ---
font_small = pygame.font.SysFont("Arial", max(14, int(HEIGHT * 0.02)))
font_main = pygame.font.SysFont("Arial", max(18, int(HEIGHT * 0.025)), bold=True)
font_large = pygame.font.SysFont("Arial", max(24, int(HEIGHT * 0.04)), bold=True)
font_title = pygame.font.SysFont("Arial", max(36, int(HEIGHT * 0.08)), bold=True)


class Ship:
    def __init__(self, size, x, y, horizontal, color):
        self.size = size
        self.x = x
        self.y = y
        self.horizontal = horizontal
        self.color = color
        self.hits = 0
        self.sunk = False

    def get_cells(self):
        return [(self.x + i, self.y) if self.horizontal else (self.x, self.y + i) for i in range(self.size)]


class Animation:
    def __init__(self, x, y, anim_type):
        self.x, self.y = x, y
        self.type = anim_type  # 'hit' or 'miss'
        self.start_time = pygame.time.get_ticks()
        self.duration = 500  # 0.5 секунди

    def draw(self, surface, grid_x, grid_y):
        elapsed = pygame.time.get_ticks() - self.start_time
        if elapsed > self.duration: return False

        progress = elapsed / self.duration
        cx = grid_x + self.x * CELL_SIZE + CELL_SIZE // 2
        cy = grid_y + self.y * CELL_SIZE + CELL_SIZE // 2

        if self.type == 'hit':
            radius = int((CELL_SIZE // 2) * progress)
            pygame.draw.circle(surface, (255, 100, 0), (cx, cy), radius, 3)
            # Уламки
            for _ in range(4):
                dx = random.randint(-15, 15) * progress
                dy = random.randint(-15, 15) * progress
                pygame.draw.circle(surface, (200, 50, 50), (int(cx + dx), int(cy + dy)), 2)
        elif self.type == 'miss':
            radius = int((CELL_SIZE // 2) * progress)
            pygame.draw.circle(surface, (200, 230, 255), (cx, cy), radius, 2)
            pygame.draw.line(surface, (255, 255, 255), (cx, cy), (cx, cy - int(15 * progress)), 2)  # Фонтанчик
        return True


class GameEngine:
    def __init__(self):
        self.fleet_template = {4: 1, 3: 2, 2: 3, 1: 4}
        self.reset()

    def reset(self):
        self.state = S_MENU
        self.vs_bot = False
        self.bot_diff = "EASY"

        self.ships = {1: [], 2: []}
        self.shots = {1: {}, 2: {}}
        self.mines = {1: 2, 2: 2}

        self.current_player = 1
        self.setup_player = 1
        self.winner = None

        self.color_idx = 0
        self.drag_ship_size = None
        self.drag_ship_hor = True

        self.turn_timer_start = 0
        self.paused = False
        self.weapon_mode = "NORMAL"
        self.animations = []

        self.show_rules = False
        self.show_options = False
        self.sound_on = True
        self.music_on = True

        self.bot_targets = []

    def start_turn_timer(self):
        self.turn_timer_start = pygame.time.get_ticks()

    def get_remaining_time(self):
        if self.paused or self.state != S_GAME: return 60
        elapsed = (pygame.time.get_ticks() - self.turn_timer_start) // 1000
        return max(0, 60 - elapsed)

    def is_valid_placement(self, p, size, x, y, hor, skip_ship=None):
        cells = [(x + i, y) if hor else (x, y + i) for i in range(size)]
        for cx, cy in cells:
            if not (0 <= cx < 10 and 0 <= cy < 10): return False
        for s in self.ships[p]:
            if s == skip_ship: continue
            for sx, sy in s.get_cells():
                for cx, cy in cells:
                    if abs(sx - cx) <= 1 and abs(sy - cy) <= 1:
                        return False
        return True

    def auto_place(self, p):
        self.ships[p] = []
        for sz, count in sorted(self.fleet_template.items(), reverse=True):
            for _ in range(count):
                placed = False
                attempts = 0
                while not placed and attempts < 100:
                    x, y, h = random.randint(0, 9), random.randint(0, 9), random.choice([True, False])
                    if self.is_valid_placement(p, sz, x, y, h):
                        self.ships[p].append(Ship(sz, x, y, h, SHIP_COLORS[self.color_idx]))
                        placed = True
                    attempts += 1

    def handle_shot(self, x, y):
        if self.weapon_mode == "MINE":
            if self.mines[self.current_player] > 0:
                self.mines[self.current_player] -= 1
                cells_to_shoot = [(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)]
                for cx, cy in cells_to_shoot:
                    if 0 <= cx < 10 and 0 <= cy < 10:
                        self._process_single_shot(cx, cy)
                self.end_turn()
        else:
            if (x, y) not in self.shots[self.current_player]:
                self._process_single_shot(x, y)
                self.end_turn()

    def _process_single_shot(self, x, y):
        if (x, y) in self.shots[self.current_player]: return False

        opp = 2 if self.current_player == 1 else 1
        hit = False

        for s in self.ships[opp]:
            if (x, y) in s.get_cells():
                self.shots[self.current_player][(x, y)] = 'hit'
                s.hits += 1
                if s.hits == s.size: s.sunk = True
                hit = True
                self.animations.append(Animation(x, y, 'hit'))

                if self.sound_on and sound_hit:
                    sound_hit.play()

                if self.vs_bot and self.bot_diff == "HARD" and self.current_player == 2:
                    self._add_bot_targets(x, y)
                break

        if not hit:
            self.shots[self.current_player][(x, y)] = 'miss'
            self.animations.append(Animation(x, y, 'miss'))
            if self.sound_on and sound_miss:
                sound_miss.play()

        return hit

    def force_random_shot(self):
        opp = 2 if self.current_player == 1 else 1
        empty_cells = [(x, y) for x in range(10) for y in range(10) if (x, y) not in self.shots[self.current_player]]
        if empty_cells:
            tx, ty = random.choice(empty_cells)
            self._process_single_shot(tx, ty)
        self.end_turn()

    def end_turn(self):
        opp = 2 if self.current_player == 1 else 1

        if all(s.sunk for s in self.ships[opp]):
            self.winner = self.current_player
            self.state = S_VICTORY
            return

        self.current_player = opp
        self.weapon_mode = "NORMAL"

        if self.vs_bot and self.current_player == 2:
            self.bot_turn()
        else:
            if not self.vs_bot:
                self.state = S_TRANSITION
            self.start_turn_timer()

    def bot_turn(self):
        pygame.time.delay(500)

        if self.bot_diff == "HARD" and self.bot_targets:
            while self.bot_targets:
                tx, ty = self.bot_targets.pop()
                if (tx, ty) not in self.shots[2]:
                    self._process_single_shot(tx, ty)
                    self.end_turn()
                    return

        empty_cells = [(x, y) for x in range(10) for y in range(10) if (x, y) not in self.shots[2]]
        if empty_cells:
            tx, ty = random.choice(empty_cells)
            self._process_single_shot(tx, ty)
        self.end_turn()

    def _add_bot_targets(self, x, y):
        for dx, dy in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nx, ny = x + dx, y + dy
            if 0 <= nx < 10 and 0 <= ny < 10 and (nx, ny) not in self.shots[2]:
                self.bot_targets.append((nx, ny))


game = GameEngine()


# --- ФУНКЦІЇ МАЛЮВАННЯ UI ---

def draw_text(surface, text, font, color, rect, center=True):
    txt_surf = font.render(text, True, color)
    txt_rect = txt_surf.get_rect()
    if center:
        txt_rect.center = rect.center
    else:
        txt_rect.topleft = (rect.x + 5, rect.y + 5)
    surface.blit(txt_surf, txt_rect)


def draw_button(rect, text, action=None, color=C_BTN, hover_color=C_BTN_HOVER, font=font_main, disabled=False):
    mx, my = pygame.mouse.get_pos()

    if disabled:
        pygame.draw.rect(screen, (150, 150, 150), rect, border_radius=8)
        draw_text(screen, text, font, (100, 100, 100), rect)
        return False

    hover = rect.collidepoint(mx, my)
    pygame.draw.rect(screen, hover_color if hover else color, rect, border_radius=8)
    pygame.draw.rect(screen, C_TEXT, rect, 2, border_radius=8)

    draw_text(screen, text, font, C_TEXT, rect)

    if hover and pygame.mouse.get_pressed()[0]:
        pygame.time.delay(150)
        if action: action()
        return True
    return False


def draw_icon_button(rect, icon_char, action=None, color=C_BTN):
    return draw_button(rect, icon_char, action, color, font=font_large)


def draw_grid(surface, x, y, player_id, show_ships=True, interactive=False):
    grid_rect = pygame.Rect(x, y, BOARD_SIZE, BOARD_SIZE)

    pygame.draw.rect(surface, C_WATER, grid_rect)

    for i in range(11):
        pygame.draw.line(surface, C_GRID, (x + i * CELL_SIZE, y), (x + i * CELL_SIZE, y + BOARD_SIZE), 2)
        pygame.draw.line(surface, C_GRID, (x, y + i * CELL_SIZE), (x + BOARD_SIZE, y + i * CELL_SIZE), 2)

    for s in game.ships[player_id]:
        if show_ships or s.sunk:
            c = C_SUNK if s.sunk else s.color
            if not show_ships and not s.sunk and game.vs_bot and player_id == 1:
                s_surf = pygame.Surface((s.size * CELL_SIZE if s.horizontal else CELL_SIZE,
                                         CELL_SIZE if s.horizontal else s.size * CELL_SIZE), pygame.SRCALPHA)
                s_surf.fill((s.color[0], s.color[1], s.color[2], 80))
                surface.blit(s_surf, (x + s.x * CELL_SIZE, y + s.y * CELL_SIZE))
            else:
                rect = pygame.Rect(x + s.x * CELL_SIZE, y + s.y * CELL_SIZE,
                                   s.size * CELL_SIZE if s.horizontal else CELL_SIZE,
                                   CELL_SIZE if s.horizontal else s.size * CELL_SIZE)
                pygame.draw.rect(surface, c, rect.inflate(-6, -6), border_radius=4)

    owner_shots = 2 if player_id == 1 else 1
    for (sx, sy), status in game.shots[owner_shots].items():
        cx = x + sx * CELL_SIZE + CELL_SIZE // 2
        cy = y + sy * CELL_SIZE + CELL_SIZE // 2
        if status == 'hit':
            pygame.draw.line(surface, C_HIT, (cx - 10, cy - 10), (cx + 10, cy + 10), 4)
            pygame.draw.line(surface, C_HIT, (cx + 10, cy - 10), (cx - 10, cy + 10), 4)
        else:
            pygame.draw.circle(surface, C_MISS, (cx, cy), 6)

    if interactive and grid_rect.collidepoint(pygame.mouse.get_pos()):
        mx, my = pygame.mouse.get_pos()
        gx, gy = (mx - x) // CELL_SIZE, (my - y) // CELL_SIZE
        if 0 <= gx < 10 and 0 <= gy < 10:
            if game.weapon_mode == "MINE":
                h_rect = pygame.Rect(x + gx * CELL_SIZE, y + gy * CELL_SIZE, CELL_SIZE * 2, CELL_SIZE * 2)
                h_rect = h_rect.clip(grid_rect)
                pygame.draw.rect(surface, (255, 0, 0, 100), h_rect, 3)
            else:
                h_rect = pygame.Rect(x + gx * CELL_SIZE, y + gy * CELL_SIZE, CELL_SIZE, CELL_SIZE)
                pygame.draw.rect(surface, (255, 255, 255, 100), h_rect, 3)

    return grid_rect


def draw_overlays():
    if game.show_rules:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill(C_OVERLAY)
        screen.blit(overlay, (0, 0))

        r_w, r_h = 450, 400
        rect = pygame.Rect(WIDTH // 2 - r_w // 2, HEIGHT // 2 - r_h // 2, r_w, r_h)
        pygame.draw.rect(screen, C_BG, rect, border_radius=15)
        pygame.draw.rect(screen, C_TEXT, rect, 3, border_radius=15)

        draw_text(screen, "ПРАВИЛА ГРИ", font_large, C_TEXT, pygame.Rect(rect.x, rect.y + 15, rect.w, 40))

        # Розбитий текст для кращого вміщення у вікно
        rules = [
            "- Розставте 10 кораблів.",
            "  Кораблі не можуть торкатися один одного.",
            "- Поворот корабля — клавіша 'R'.",
            "- Гра йде по черзі. 1 хід = 60 секунд.",
            "- Якщо час вийшов — випадковий",
            "  постріл і хід переходить.",
            "- Спецзброя: 'Міна' б'є область 2x2",
            "  (по 2 штуки на кожного гравця).",
            "- Перемагає той, хто першим",
            "  знищить флот супротивника."
        ]

        for i, text in enumerate(rules):
            draw_text(screen, text, font_main, C_TEXT, pygame.Rect(rect.x + 20, rect.y + 65 + i * 30, rect.w - 40, 30),
                      center=False)

        draw_icon_button(pygame.Rect(rect.right - 45, rect.y + 10, 35, 35), "X",
                         lambda: setattr(game, 'show_rules', False), C_HIT)

    if game.show_options:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill(C_OVERLAY)
        screen.blit(overlay, (0, 0))

        r_w, r_h = 300, 250
        rect = pygame.Rect(WIDTH // 2 - r_w // 2, HEIGHT // 2 - r_h // 2, r_w, r_h)
        pygame.draw.rect(screen, C_BG, rect, border_radius=15)
        pygame.draw.rect(screen, C_TEXT, rect, 3, border_radius=15)

        draw_icon_button(pygame.Rect(rect.right - 45, rect.y + 10, 35, 35), "X",
                         lambda: setattr(game, 'show_options', False), C_HIT)
        draw_text(screen, "ОПЦІЇ", font_large, C_TEXT, pygame.Rect(rect.x, rect.y + 20, rect.w, 40))

        snd_txt = "Звук: УВІМК" if game.sound_on else "Звук: ВИМК"
        draw_button(pygame.Rect(rect.x + 40, rect.y + 80, 220, 40), snd_txt,
                    lambda: setattr(game, 'sound_on', not game.sound_on))

        def toggle_music():
            game.music_on = not game.music_on
            if game.music_on:
                pygame.mixer.music.set_volume(1.0)
            else:
                pygame.mixer.music.set_volume(0.0)

        mus_txt = "Музика: УВІМК" if game.music_on else "Музика: ВИМК"
        draw_button(pygame.Rect(rect.x + 40, rect.y + 130, 220, 40), mus_txt, toggle_music)

        draw_button(pygame.Rect(rect.x + 40, rect.y + 190, 220, 40), "Головне меню",
                    lambda: (setattr(game, 'show_options', False), game.reset()), C_HIT)


# --- ГОЛОВНИЙ ЦИКЛ ---
def main():
    while True:
        screen.fill(C_BG)
        mx, my = pygame.mouse.get_pos()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit()
                sys.exit()

            if game.state == S_SETUP and event.type == pygame.KEYDOWN and not game.show_rules and not game.show_options:
                if event.key == pygame.K_r:
                    game.drag_ship_hor = not game.drag_ship_hor

        if game.state == S_MENU:
            draw_text(screen, "МОРСЬКА БАТАЛІЯ", font_title, C_TEXT, pygame.Rect(0, HEIGHT * 0.1, WIDTH, 60))

            bw, bh = 300, 60
            bx = WIDTH // 2 - bw // 2
            draw_button(pygame.Rect(bx, HEIGHT * 0.35, bw, bh), "Гравець проти Гравця",
                        lambda: setattr(game, 'state', S_SETUP), C_GOLD)
            draw_button(pygame.Rect(bx, HEIGHT * 0.5, bw, bh), "Гравець проти Бота",
                        lambda: setattr(game, 'state', S_BOT_SELECT), C_GOLD)

            draw_icon_button(pygame.Rect(WIDTH - 70, 20, 50, 50), "?", lambda: setattr(game, 'show_rules', True))
            draw_button(pygame.Rect(WIDTH - 160, 20, 80, 50), "OPT", lambda: setattr(game, 'show_options', True))

        elif game.state == S_BOT_SELECT:
            draw_text(screen, "ВИБІР СКЛАДНОСТІ", font_title, C_TEXT, pygame.Rect(0, HEIGHT * 0.2, WIDTH, 60))
            bw, bh = 250, 60
            bx = WIDTH // 2 - bw // 2

            def set_bot(diff):
                game.vs_bot = True
                game.bot_diff = diff
                game.auto_place(2)
                game.state = S_SETUP

            draw_button(pygame.Rect(bx, HEIGHT * 0.4, bw, bh), "Легко (Випадково)", lambda: set_bot("EASY"),
                        (150, 200, 150))
            draw_button(pygame.Rect(bx, HEIGHT * 0.55, bw, bh), "Складно (Стратег)", lambda: set_bot("HARD"),
                        (200, 150, 150))
            draw_button(pygame.Rect(bx, HEIGHT * 0.75, bw, bh), "Назад", lambda: setattr(game, 'state', S_MENU))

        elif game.state == S_SETUP:
            p = game.setup_player
            pygame.draw.circle(screen, C_TEXT, (50, 50), 30)
            draw_text(screen, str(p) if not game.vs_bot else "Ви", font_large, (255, 255, 255),
                      pygame.Rect(20, 20, 60, 60))

            draw_icon_button(pygame.Rect(WIDTH - 70, 20, 50, 50), "?", lambda: setattr(game, 'show_rules', True))
            draw_button(pygame.Rect(WIDTH - 200, 20, 110, 40), "В меню", game.reset, C_HIT)

            grid_x = 50
            grid_y = 100
            draw_grid(screen, grid_x, grid_y, p, True, False)

            panel_x = grid_x + BOARD_SIZE + 40
            draw_text(screen, "ФЛОТ", font_large, C_TEXT, pygame.Rect(panel_x, 80, 200, 40), center=False)

            cur_y = 130
            for sz, tot in sorted(game.fleet_template.items(), reverse=True):
                cur_count = sum(1 for s in game.ships[p] if s.size == sz)
                rem = tot - cur_count

                for i in range(sz):
                    pygame.draw.rect(screen, SHIP_COLORS[game.color_idx], (panel_x + i * 25, cur_y, 20, 20))
                draw_text(screen, f"x {rem}", font_main, C_TEXT, pygame.Rect(panel_x + sz * 25 + 10, cur_y, 50, 20),
                          center=False)

                btn_rect = pygame.Rect(panel_x, cur_y - 5, 200, 30)
                if rem > 0 and not game.show_rules and not game.show_options:
                    # Клік по кораблю в інвентарі
                    if btn_rect.collidepoint(mx, my) and pygame.mouse.get_pressed()[0] and not game.drag_ship_size:
                        game.drag_ship_size = sz
                        pygame.time.delay(200)
                cur_y += 45

            draw_button(pygame.Rect(panel_x, cur_y + 10, 150, 35), "Колір",
                        lambda: setattr(game, 'color_idx', (game.color_idx + 1) % len(SHIP_COLORS)))
            draw_button(pygame.Rect(panel_x, cur_y + 55, 150, 35), "Очистити", lambda: game.ships[p].clear(),
                        (200, 150, 150))
            draw_button(pygame.Rect(panel_x, cur_y + 100, 150, 35), "Авто", lambda: game.auto_place(p), (150, 200, 150))

            all_placed = len(game.ships[p]) == 10

            def on_ready():
                if game.vs_bot:
                    game.state = S_GAME
                    game.start_turn_timer()
                else:
                    if game.setup_player == 1:
                        game.state = S_TRANSITION
                        game.setup_player = 2
                    else:
                        game.state = S_TRANSITION
                        game.current_player = 1

            draw_button(pygame.Rect(panel_x, HEIGHT - 80, 150, 50), "READY", on_ready,
                        C_GOLD if all_placed else (150, 150, 150), disabled=not all_placed)

            # Логіка розміщення кораблів (Клікніть щоб вибрати, клікніть щоб поставити)
            gx, gy = (mx - grid_x) // CELL_SIZE, (my - grid_y) // CELL_SIZE
            in_grid = 0 <= gx < 10 and 0 <= gy < 10

            if in_grid and not game.show_rules and not game.show_options:
                # Правий клік для скасування або видалення
                if pygame.mouse.get_pressed()[2]:
                    if game.drag_ship_size:
                        game.drag_ship_size = None
                        pygame.time.delay(200)
                    else:
                        for s in game.ships[p]:
                            if (gx, gy) in s.get_cells():
                                game.ships[p].remove(s)
                                pygame.time.delay(200)
                                break

                if game.drag_ship_size:
                    valid = game.is_valid_placement(p, game.drag_ship_size, gx, gy, game.drag_ship_hor)
                    c = C_VALID if valid else C_INVALID
                    for i in range(game.drag_ship_size):
                        tx, ty = (gx + i, gy) if game.drag_ship_hor else (gx, gy + i)
                        if 0 <= tx < 10 and 0 <= ty < 10:
                            pygame.draw.rect(screen, c,
                                             (grid_x + tx * CELL_SIZE, grid_y + ty * CELL_SIZE, CELL_SIZE, CELL_SIZE),
                                             3)

                    # Лівий клік для підтвердження встановлення
                    if pygame.mouse.get_pressed()[0] and valid:
                        game.ships[p].append(
                            Ship(game.drag_ship_size, gx, gy, game.drag_ship_hor, SHIP_COLORS[game.color_idx]))
                        game.drag_ship_size = None
                        pygame.time.delay(200)
            else:
                # Малюємо корабель за курсором, якщо він вибраний
                if game.drag_ship_size and not game.show_rules and not game.show_options:
                    # Правий клік для відміни вибору за межами сітки
                    if pygame.mouse.get_pressed()[2]:
                        game.drag_ship_size = None
                        pygame.time.delay(200)
                    else:
                        for i in range(game.drag_ship_size):
                            dx = i * CELL_SIZE if game.drag_ship_hor else 0
                            dy = 0 if game.drag_ship_hor else i * CELL_SIZE
                            pygame.draw.rect(screen, (150, 150, 150), (mx + dx, my + dy, CELL_SIZE, CELL_SIZE), 3)

        elif game.state == S_TRANSITION:
            pygame.draw.rect(screen, C_GRID, (0, 0, WIDTH, HEIGHT))
            txt = f"Черга Гравця {game.current_player if len(game.ships[2]) == 10 else 2}"
            if len(game.ships[2]) == 10 and game.current_player == 1:
                txt = "Бій починається! Хід Гравця 1"

            draw_text(screen, txt, font_title, (255, 255, 255), pygame.Rect(0, HEIGHT * 0.3, WIDTH, 50))

            def go_next():
                if len(game.ships[2]) < 10:
                    game.state = S_SETUP
                else:
                    game.state = S_GAME
                    game.start_turn_timer()

            draw_button(pygame.Rect(WIDTH // 2 - 100, HEIGHT * 0.5, 200, 60), "READY", go_next, C_GOLD)

        elif game.state == S_GAME:
            draw_icon_button(pygame.Rect(WIDTH - 70, 20, 50, 50), "?", lambda: setattr(game, 'show_rules', True))
            draw_button(pygame.Rect(WIDTH - 160, 20, 80, 50), "OPT", lambda: setattr(game, 'show_options', True))

            p_name = f"Гравець {game.current_player}" if not game.vs_bot else (
                "Ви" if game.current_player == 1 else "Бот")
            draw_text(screen, f"Хід: {p_name}", font_large, C_TEXT, pygame.Rect(20, 20, 200, 40), center=False)

            time_left = game.get_remaining_time()
            t_color = C_HIT if time_left <= 10 else C_TEXT
            draw_text(screen, f"⏱ {time_left}s", font_large, t_color, pygame.Rect(20, 60, 200, 40), center=False)

            if time_left <= 0 and not game.paused and not game.show_options:
                game.force_random_shot()

            draw_text(screen, "Зброя:", font_main, C_TEXT, pygame.Rect(20, 120, 100, 30), center=False)
            w1_c = C_GOLD if game.weapon_mode == "NORMAL" else C_BTN
            draw_button(pygame.Rect(20, 150, 120, 40), "Звичайна", lambda: setattr(game, 'weapon_mode', "NORMAL"), w1_c)

            mines_cnt = game.mines[game.current_player]
            w2_c = C_GOLD if game.weapon_mode == "MINE" else C_BTN
            draw_button(pygame.Rect(150, 150, 120, 40), f"Міна ({mines_cnt})",
                        lambda: setattr(game, 'weapon_mode', "MINE") if mines_cnt > 0 else None,
                        w2_c, disabled=(mines_cnt == 0))

            opp = 2 if game.current_player == 1 else 1
            grid_x = WIDTH // 2 - BOARD_SIZE // 2
            grid_y = 200

            interactive = (not game.vs_bot) or (game.vs_bot and game.current_player == 1)
            g_rect = draw_grid(screen, grid_x, grid_y, opp, show_ships=False, interactive=interactive)

            if interactive and g_rect.collidepoint(mx, my) and not game.show_options and not game.show_rules:
                if pygame.mouse.get_pressed()[0]:
                    gx, gy = (mx - grid_x) // CELL_SIZE, (my - grid_y) // CELL_SIZE
                    if 0 <= gx < 10 and 0 <= gy < 10:
                        game.handle_shot(gx, gy)
                        pygame.time.delay(200)

            game.animations = [a for a in game.animations if a.draw(screen, grid_x, grid_y)]

        elif game.state == S_VICTORY:
            overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
            overlay.fill(C_OVERLAY)
            screen.blit(overlay, (0, 0))

            winner_text = "ВИ ПЕРЕМОГЛИ!" if (game.vs_bot and game.winner == 1) else f"ПЕРЕМОГА ГРАВЦЯ {game.winner}!"
            draw_text(screen, winner_text, font_title, C_GOLD, pygame.Rect(0, HEIGHT * 0.3, WIDTH, 60))

            bw, bh = 200, 50
            draw_button(pygame.Rect(WIDTH // 2 - bw // 2, HEIGHT * 0.5, bw, bh), "Грати Знову", game.reset,
                        (150, 200, 150))
            draw_button(pygame.Rect(WIDTH // 2 - bw // 2, HEIGHT * 0.6, bw, bh), "Головне Меню",
                        lambda: setattr(game, 'state', S_MENU), C_BTN)

        draw_overlays()

        game.paused = game.show_options or game.show_rules

        pygame.display.flip()
        clock.tick(60)


if __name__ == "__main__":
    main()
