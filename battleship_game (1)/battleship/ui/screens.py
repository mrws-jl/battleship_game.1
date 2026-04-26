# ui/screens.py — ScreenManager (finite-state machine)

import os
import math
import pygame

from config.settings import (
    C, SCREEN_WIDTH, SCREEN_HEIGHT,
    EMPTY, SHIP, MISS, HIT, SUNK,
    HORIZONTAL, VERTICAL,
    MODE_VS_AI, MODE_VS_HUMAN,
    AI_EASY, AI_MEDIUM, AI_HARD,
    DEFAULT_FLEET, BG_GAME_IMG, BG_PIRATE_IMG,
    ST_MENU, ST_SETTINGS, ST_HELP, ST_AI_SETUP,
    ST_PLACEMENT, ST_TRANSITION, ST_TURN_TRANSITION, ST_PLAYING, ST_GAME_OVER,
    CELL_SIZE, CELL_PAD
)
from game.board import Board
from game.player import Player
from game.ship import Ship
from game.ai import AIPlayer
from ui.widgets import (
    Button, txt, get_font,
    draw_grid, draw_ship_preview,
    grid_pixel, pixel_to_cell, COL_LETTERS,
)

# ── Математика макета (Grid/Flex Layout) ──────────────────────────────────────
LABEL_OFF = 26
BOARD_W = LABEL_OFF + 10 * (CELL_SIZE + CELL_PAD)
BOARD_H = BOARD_W

# Екран розміщення
GRID_OX_PLACE = (SCREEN_WIDTH - BOARD_W) // 2
GRID_OY_PLACE = 120

# Екран гри (Дві дошки)
GAP_BETWEEN_BOARDS = 120
TOTAL_PLAY_W = (BOARD_W * 2) + GAP_BETWEEN_BOARDS
GRID_OX_LEFT = (SCREEN_WIDTH - TOTAL_PLAY_W) // 2
GRID_OX_RIGHT = GRID_OX_LEFT + BOARD_W + GAP_BETWEEN_BOARDS
GRID_OY_PLAY = 110

AI_DELAY = 1.0
TURN_TIME_LIMIT = 30.0

# ── Локалізація ──────────────────────────────────────────────────────────────
LANG_DICT = {
    'ua': {
        'vs_ai': 'Гра проти AI', 'vs_human': 'Два гравці', 'settings': 'Налаштування',
        'help': 'Довідка', 'quit': 'Вийти', 'back': 'Назад', 'easy': 'Легкий',
        'medium': 'Середній', 'hard': 'Складний', 'start': 'Почати гру',
        'lang_btn': '🌐 Мова: Українська', 'menu_btn': 'В Меню', 'turn_pass': 'Передати хід',
        'continue': 'Продовжити', 'play_again': 'Грати знову', 'ai_setup_title': 'Гра проти AI',
        'ai_setup_subtitle': 'Оберіть рівень складності:', 'miss': 'Промах!',
        'pass_device': 'Передайте пристрій: ', 'ready': 'готовий!',
        'no_peek': 'Увага: не підглядайте!', 'pl_1': 'Капітан 1', 'pl_2': 'Капітан 2',
        'rotate': 'Повернути (R)', 'auto': 'Випадково', 'clear': 'Очистити поле',
        'confirm': 'Підтвердити',
        'timer_on': f'⏳ Таймер: Увімк ({int(TURN_TIME_LIMIT)}с)',
        'timer_off': '⏳ Таймер: Вимк',
        'time_out': '⏱ Час вийшов! Пропуск ходу.',
    },
    'en': {
        'vs_ai': 'Play vs AI', 'vs_human': 'Two Players', 'settings': 'Settings',
        'help': 'Help', 'quit': 'Quit', 'back': 'Back', 'easy': 'Easy',
        'medium': 'Medium', 'hard': 'Hard', 'start': 'Start Game',
        'lang_btn': '🌐 Language: English', 'menu_btn': 'Main Menu', 'turn_pass': 'Pass Turn',
        'continue': 'Continue', 'play_again': 'Play Again', 'ai_setup_title': 'Vs AI Setup',
        'ai_setup_subtitle': 'Select Difficulty Level:', 'miss': 'Miss!',
        'pass_device': 'Pass device to: ', 'ready': 'is ready!',
        'no_peek': 'Warning: Do not peek!', 'pl_1': 'Captain 1', 'pl_2': 'Captain 2',
        'rotate': 'Rotate (R)', 'auto': 'Randomize', 'clear': 'Clear Board',
        'confirm': 'Confirm Fleet',
        'timer_on': f'⏳ Timer: On ({int(TURN_TIME_LIMIT)}s)',
        'timer_off': '⏳ Timer: Off',
        'time_out': "⏱ Time's up! Turn skipped.",
    }
}


class _SoundMgr:
    def __init__(self):
        self._sounds = {}
        try:
            import numpy as np
            sr = 44100

            def tone(freq, dur, amp=0.4, decay=True):
                t = np.linspace(0, dur, int(sr * dur))
                w = np.sin(2 * np.pi * freq * t)
                if decay: w *= np.exp(-5 * t)
                w = (w * amp * 32767).astype(np.int16)
                w = np.column_stack([w, w])
                return pygame.sndarray.make_sound(w)

            self._sounds['miss'] = tone(300, 0.25)
            self._sounds['hit'] = tone(600, 0.30)
            self._sounds['sunk'] = tone(200, 0.60)
            self._sounds['click'] = tone(800, 0.08, amp=0.2)
            self._sounds['win'] = tone(880, 0.50, decay=False)
        except Exception:
            pass

    def play(self, name: str):
        if s := self._sounds.get(name):
            try:
                s.play()
            except:
                pass


def _build_queue() -> list[dict]:
    queue = []
    for cfg in DEFAULT_FLEET:
        for _ in range(cfg['count']):
            queue.append({'name': cfg['name'], 'size': cfg['size']})
    return queue


class ScreenManager:
    def __init__(self, screen: pygame.Surface):
        self.screen = screen
        self.snd = _SoundMgr()
        self.clock = pygame.time.Clock()

        self.bg_game = self._load_image(BG_GAME_IMG)
        self.bg_pirate = self._load_image(BG_PIRATE_IMG)

        self.lang = 'ua'
        self.timer_enabled = False

        self.mode = MODE_VS_AI
        self.ai_difficulty = AI_MEDIUM
        self.player_names = ['Капітан 1', 'Капітан 2']

        self.players: list[Player] = []
        self.ai_engine: AIPlayer | None = None
        self.current: int = 0

        self.placement_player_idx = 0
        self.placement_queue: list[dict] = []
        self.placement_idx: int = 0
        self.ghost_ori = HORIZONTAL
        self.hover_cell: tuple | None = None

        self.last_result: int | None = None
        self.result_msg = ''
        self.log: list[str] = []
        self.game_over_winner: int | None = None

        self.ai_timer = 0.0
        self.ai_thinking = False
        self.turn_time = 0.0

        self.flash_cell: tuple | None = None
        self.flash_timer = 0.0

        self.state = ST_MENU
        self._buttons: dict[str, list[Button]] = {}
        self._build_all_buttons()

    def _load_image(self, filename):
        if os.path.exists(filename):
            try:
                img = pygame.image.load(filename).convert()
                return pygame.transform.smoothscale(img, (SCREEN_WIDTH, SCREEN_HEIGHT))
            except:
                pass
        return None

    def _build_all_buttons(self):
        cx = SCREEN_WIDTH // 2
        t = LANG_DICT[self.lang]

        # ── МЕНЮ ──
        menu_y = 260
        gap = 75
        self._buttons[ST_MENU] = [
            Button(t['vs_ai'], cx, menu_y, 340, 60, text_size=24),
            Button(t['vs_human'], cx, menu_y + gap, 340, 60, text_size=24),
            Button(t['settings'], cx, menu_y + gap * 2, 340, 60, text_size=24),
            Button(t['help'], cx, menu_y + gap * 3, 340, 60, text_size=24),
            Button(t['quit'], cx, menu_y + gap * 4.5, 240, 48, color=C['btn_danger'], hover_color=C['btn_danger_h'],
                   text_size=22),
        ]

        # ── НАЛАШТУВАННЯ AI ──
        self._buttons[ST_AI_SETUP] = [
            Button(t['easy'], cx - 220, 300, 180, 50, color=C['btn_ok'], text_size=22),
            Button(t['medium'], cx, 300, 180, 50, text_size=22),
            Button(t['hard'], cx + 220, 300, 180, 50, color=C['btn_danger'], text_size=22),
            Button(t['start'], cx, 420, 280, 56, color=C['btn_ok'], hover_color=C['btn_ok_h']),
            Button(t['back'], cx, 510, 200, 50, text_size=20),
        ]

        # ── НАЛАШТУВАННЯ ГРИ ──
        timer_text = t['timer_on'] if self.timer_enabled else t['timer_off']
        self._buttons[ST_SETTINGS] = [
            Button(t['lang_btn'], cx, 260, 340, 60, text_size=24),
            Button(timer_text, cx, 350, 340, 60, text_size=24),
            Button(t['back'], cx, 460, 220, 50, text_size=22),
        ]

        # ── ДОПОМОГА ──
        self._buttons[ST_HELP] = [
            Button(t['back'], cx, 620, 240, 50, text_size=22),
        ]

        # ── РОЗМІЩЕННЯ ──
        btn_w, btn_h = 240, 50
        right_panel_cx = GRID_OX_PLACE + BOARD_W + 50 + 130  # Центр правої панелі
        self._buttons[ST_PLACEMENT] = [
            Button(t['rotate'], right_panel_cx, 180, btn_w, btn_h, text_size=20),
            Button(t['auto'], right_panel_cx, 260, btn_w, btn_h, text_size=20),
            Button(t['clear'], right_panel_cx, 380, btn_w, btn_h, color=C['btn_danger'], hover_color=C['btn_danger_h'],
                   text_size=20),
            Button(t['confirm'], right_panel_cx, 500, btn_w, btn_h + 8, color=C['btn_ok'], hover_color=C['btn_ok_h'],
                   text_size=22),
            Button(t['menu_btn'], 230, 60, 140, 44, text_size=18, color=C['btn_danger']),  # Кнопка над лівою панеллю
        ]
        self._buttons[ST_PLACEMENT][3].enabled = False

        # ── ПЕРЕХОДИ ──
        self._buttons[ST_TRANSITION] = [
            Button(t['continue'], cx, 480, 280, 60, color=C['btn_ok'], hover_color=C['btn_ok_h'], text_size=24),
        ]
        self._buttons[ST_TURN_TRANSITION] = [
            Button(t['turn_pass'], cx, 480, 280, 60, color=C['btn_ok'], hover_color=C['btn_ok_h'], text_size=24),
        ]

        # ── ГРА ──
        sy = GRID_OY_PLAY + BOARD_H + 30
        self._buttons[ST_PLAYING] = [
            Button(t['menu_btn'], GRID_OX_RIGHT + BOARD_W - 90, sy + 50, 160, 50, text_size=20, color=C['btn_danger']),
        ]

        # ── КІНЕЦЬ ГРИ ──
        self._buttons[ST_GAME_OVER] = [
            Button(t['play_again'], cx, 480, 280, 60, color=C['btn_ok'], hover_color=C['btn_ok_h'], text_size=24),
            Button(t['menu_btn'], cx, 560, 280, 50, text_size=22),
        ]

    def _placement_confirm_btn(self) -> Button:
        return self._buttons[ST_PLACEMENT][3]

    def handle_event(self, event: pygame.event.Event):
        handlers = {
            ST_MENU: self._evt_menu, ST_SETTINGS: self._evt_settings,
            ST_AI_SETUP: self._evt_ai_setup, ST_HELP: self._evt_help,
            ST_PLACEMENT: self._evt_placement, ST_TRANSITION: self._evt_transition,
            ST_TURN_TRANSITION: self._evt_turn_transition, ST_PLAYING: self._evt_playing,
            ST_GAME_OVER: self._evt_game_over,
        }
        handlers.get(self.state, lambda e: None)(event)

    def update(self, dt: float):
        mpos = pygame.mouse.get_pos()
        for btn in self._buttons.get(self.state, []):
            btn.update_hover(mpos)

        if self.state == ST_PLAYING:
            self._update_playing(dt)

        if self.flash_timer > 0:
            self.flash_timer -= dt
            if self.flash_timer <= 0:
                self.flash_cell = None

    def draw(self):
        self.screen.fill(C['bg'])
        drawers = {
            ST_MENU: self._draw_menu, ST_SETTINGS: self._draw_settings,
            ST_AI_SETUP: self._draw_ai_setup, ST_HELP: self._draw_help,
            ST_PLACEMENT: self._draw_placement, ST_TRANSITION: self._draw_transition,
            ST_TURN_TRANSITION: self._draw_turn_transition, ST_PLAYING: self._draw_playing,
            ST_GAME_OVER: self._draw_game_over,
        }
        drawers.get(self.state, lambda: None)()

    def _draw_themed_bg(self, img, darken_alpha=160):
        if img:
            self.screen.blit(img, (0, 0))
            overlay = pygame.Surface((SCREEN_WIDTH, SCREEN_HEIGHT), pygame.SRCALPHA)
            overlay.fill((10, 10, 15, darken_alpha))
            self.screen.blit(overlay, (0, 0))
        else:
            self.screen.fill(C['bg'])

    def _draw_panel(self, x, y, w, h, alpha=230):
        surf = pygame.Surface((w, h), pygame.SRCALPHA)
        pygame.draw.rect(surf, (*C['panel'], alpha), surf.get_rect(), border_radius=8)
        pygame.draw.rect(surf, C['grid_line'], surf.get_rect(), width=2, border_radius=8)
        self.screen.blit(surf, (x, y))

    def _start_game_setup(self, mode: str):
        self.mode = mode
        t = LANG_DICT[self.lang]
        self.player_names = [t['pl_1'], t['pl_2']]
        self.players = [
            Player(self.player_names[0], is_human=True),
            Player('AI' if mode == MODE_VS_AI else self.player_names[1], is_human=(mode == MODE_VS_HUMAN)),
        ]
        self.ai_engine = AIPlayer(self.ai_difficulty) if mode == MODE_VS_AI else None
        self._begin_placement(0)

    def _begin_placement(self, player_idx: int):
        self.placement_player_idx = player_idx
        self.players[player_idx].reset()
        self.placement_queue = _build_queue()
        self.placement_idx = 0
        self.ghost_ori = HORIZONTAL
        self.hover_cell = None
        self._build_all_buttons()
        self.state = ST_PLACEMENT

    def _finish_placement(self):
        if self.mode == MODE_VS_AI:
            self.players[1].auto_place()
            self.ai_engine.reset()
            self._start_battle()
        else:
            if self.placement_player_idx == 0:
                self.state = ST_TRANSITION
            else:
                self._start_battle()

    def _start_battle(self):
        self.current = 0
        self.last_result = None
        self.result_msg = ''
        self.log = []
        self.ai_thinking = False
        self.ai_timer = 0.0
        self.turn_time = TURN_TIME_LIMIT
        self.game_over_winner = None
        self._build_all_buttons()
        self.state = ST_PLAYING

    def _evt_menu(self, event):
        btns = self._buttons[ST_MENU]
        if btns[0].handle_event(event):
            self.snd.play('click');
            self.state = ST_AI_SETUP
        elif btns[1].handle_event(event):
            self.snd.play('click');
            self._start_game_setup(MODE_VS_HUMAN)
        elif btns[2].handle_event(event):
            self.snd.play('click');
            self.state = ST_SETTINGS
        elif btns[3].handle_event(event):
            self.snd.play('click');
            self.state = ST_HELP
        elif btns[4].handle_event(event):
            pygame.event.post(pygame.event.Event(pygame.QUIT))

    def _draw_menu(self):
        self._draw_themed_bg(self.bg_pirate, 150)
        surf = self.screen
        cx = SCREEN_WIDTH // 2

        # Коричнева панель під заголовок
        self._draw_panel(cx - 250, 60, 500, 140)

        # Текст (без символу якоря, який малювався як жовтий квадрат)
        txt(surf, 'МОРСЬКИЙ БІЙ', 56, C['white'], cx, 110, bold=True)
        txt(surf, 'Pirate Edition', 24, C['text_dim'], cx, 160)

        for btn in self._buttons[ST_MENU]:
            btn.draw(surf)

    def _evt_ai_setup(self, event):
        btns = self._buttons[ST_AI_SETUP]
        diffs = [AI_EASY, AI_MEDIUM, AI_HARD]
        for i, btn in enumerate(btns[:3]):
            if btn.handle_event(event):
                self.snd.play('click');
                self.ai_difficulty = diffs[i]
        if btns[3].handle_event(event):
            self.snd.play('click');
            self._start_game_setup(MODE_VS_AI)
        if btns[4].handle_event(event):
            self.snd.play('click');
            self.state = ST_MENU

    def _draw_ai_setup(self):
        self._draw_themed_bg(self.bg_pirate, 180)
        surf = self.screen
        t = LANG_DICT[self.lang]
        cx = SCREEN_WIDTH // 2

        self._draw_panel(cx - 360, 80, 720, 500)
        txt(surf, t['ai_setup_title'], 42, C['accent'], cx, 140, bold=True)
        txt(surf, t['ai_setup_subtitle'], 26, C['text'], cx, 200)
        diffs = [AI_EASY, AI_MEDIUM, AI_HARD]
        for i, btn in enumerate(self._buttons[ST_AI_SETUP][:3]):
            btn.color = C['btn_ok'] if diffs[i] == self.ai_difficulty else C['btn']
            btn.draw(surf)
        self._buttons[ST_AI_SETUP][3].draw(surf)
        self._buttons[ST_AI_SETUP][4].draw(surf)

    def _evt_settings(self, event):
        btns = self._buttons[ST_SETTINGS]
        if btns[0].handle_event(event):
            self.snd.play('click');
            self.lang = 'en' if self.lang == 'ua' else 'ua';
            self._build_all_buttons()
        if btns[1].handle_event(event):
            self.snd.play('click');
            self.timer_enabled = not self.timer_enabled;
            self._build_all_buttons()
        if btns[2].handle_event(event):
            self.snd.play('click');
            self.state = ST_MENU

    def _draw_settings(self):
        self._draw_themed_bg(self.bg_pirate, 180)
        surf = self.screen
        t = LANG_DICT[self.lang]
        cx = SCREEN_WIDTH // 2

        self._draw_panel(cx - 260, 100, 520, 420)
        txt(surf, t['settings'], 42, C['accent'], cx, 160, bold=True)
        for btn in self._buttons[ST_SETTINGS]: btn.draw(surf)

    def _evt_help(self, event):
        if self._buttons[ST_HELP][0].handle_event(event):
            self.snd.play('click');
            self.state = ST_MENU

    def _draw_help(self):
        self._draw_themed_bg(self.bg_pirate, 200)
        surf = self.screen
        t = LANG_DICT[self.lang]
        cx = SCREEN_WIDTH // 2

        self._draw_panel(cx - 420, 40, 840, 640)
        txt(surf, t['help'], 42, C['accent'], cx, 90, bold=True)

        lines = [
            ('Мета гри', True), ('Знищіть усі кораблі суперника.', False), ('', False),
            ('Флот:', True), ('Лінкор (4) × 1 | Крейсер (3) × 2 | Есмінець (2) × 3 | Катер (1) × 4', False),
            ('', False),
            ('Правила:', True), ('Кораблі ставляться горизонтально/вертикально. Відстань ≥ 1 клітина.', False),
            ('', False),
            ('Процес:', True), ('Влучення → додатковий хід. Промах → хід суперника.', False)
        ] if self.lang == 'ua' else [
            ('Goal', True), ('Destroy all enemy ships.', False), ('', False),
            ('Fleet:', True), ('Battleship (4) × 1 | Cruiser (3) × 2 | Destroyer (2) × 3 | Sub (1) × 4', False),
            ('', False),
            ('Rules:', True), ('Place horizontally/vertically. Distance ≥ 1 cell.', False), ('', False),
            ('Gameplay:', True), ('Hit → extra turn. Miss → enemy turn.', False)
        ]
        y = 150
        for line, bold in lines:
            if line:
                txt(surf, line, 20, C['accent'] if bold else C['text'], cx, y, bold=bold)
            y += 32 if line else 16
        self._buttons[ST_HELP][0].draw(surf)

    def _evt_placement(self, event):
        btns = self._buttons[ST_PLACEMENT]
        board = self.players[self.placement_player_idx].board

        if btns[4].handle_event(event):
            self.snd.play('click');
            self.state = ST_MENU;
            return
        if event.type == pygame.KEYDOWN and event.key == pygame.K_r:
            self.ghost_ori = VERTICAL if self.ghost_ori == HORIZONTAL else HORIZONTAL
        if event.type == pygame.MOUSEMOTION:
            self.hover_cell = pixel_to_cell(GRID_OX_PLACE, GRID_OY_PLACE, event.pos[0], event.pos[1])
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            cell = pixel_to_cell(GRID_OX_PLACE, GRID_OY_PLACE, event.pos[0], event.pos[1])
            if cell and self.placement_idx < len(self.placement_queue):
                r, c = cell
                spec = self.placement_queue[self.placement_idx]
                if board.place_ship(Ship(spec['size'], spec['name'], r, c, self.ghost_ori)):
                    self.snd.play('click')
                    self.placement_idx += 1
                    if self.placement_idx >= len(self.placement_queue):
                        self._placement_confirm_btn().enabled = True

        if btns[0].handle_event(event):
            self.snd.play('click');
            self.ghost_ori = VERTICAL if self.ghost_ori == HORIZONTAL else HORIZONTAL
        if btns[1].handle_event(event):
            self.snd.play('click');
            board.auto_place();
            self.placement_idx = len(self.placement_queue);
            self._placement_confirm_btn().enabled = True
        if btns[2].handle_event(event):
            self.snd.play('click');
            board.grid = [[EMPTY] * board.size for _ in range(board.size)];
            board.ships = [];
            self.placement_idx = 0;
            self._placement_confirm_btn().enabled = False
        if btns[3].handle_event(event) and btns[3].enabled:
            self.snd.play('click');
            self._finish_placement()

    def _draw_placement(self):
        self._draw_themed_bg(self.bg_game, 150)
        surf = self.screen
        cx = SCREEN_WIDTH // 2
        pidx = self.placement_player_idx
        board = self.players[pidx].board
        name = self.players[pidx].name

        # Центральна панель
        self._draw_panel(GRID_OX_PLACE - 20, 40, BOARD_W + 40, BOARD_H + 110)
        title_t = f'Розміщення флоту: {name}' if self.lang == 'ua' else f'Fleet Setup: {name}'
        txt(surf, title_t, 32, C['white'], cx, 80, bold=True)
        draw_grid(surf, board.grid, GRID_OX_PLACE, GRID_OY_PLACE, grid_size=board.size, label="")

        if self.hover_cell and self.placement_idx < len(self.placement_queue):
            r, c = self.hover_cell
            spec = self.placement_queue[self.placement_idx]
            ghost = Ship(spec['size'], spec['name'], r, c, self.ghost_ori)
            draw_ship_preview(surf, ghost, GRID_OX_PLACE, GRID_OY_PLACE, board.can_place(ghost))

        # Ліва панель
        left_px = 100
        self._draw_panel(left_px, GRID_OY_PLACE, 260, BOARD_H, alpha=180)
        txt(surf, 'Флот:' if self.lang == 'ua' else 'Fleet:', 22, C['accent'], left_px + 20, GRID_OY_PLACE + 30,
            bold=True, anchor='topleft')

        y = GRID_OY_PLACE + 80
        i_place = 0
        for cfg in DEFAULT_FLEET:
            for j in range(cfg['count']):
                placed = i_place < self.placement_idx
                color = C['text_dim']
                mark = '•'
                if placed:
                    color = C['green']; mark = '+'
                elif i_place == self.placement_idx:
                    color = C['yellow']; mark = '>'

                txt(surf, f"{mark} {cfg['name']} ({cfg['size']})", 18, color, left_px + 20, y, anchor='topleft')
                y += 28
                i_place += 1

        # Права панель
        right_px = GRID_OX_PLACE + BOARD_W + 50
        self._draw_panel(right_px, GRID_OY_PLACE, 260, BOARD_H)
        for btn in self._buttons[ST_PLACEMENT]: btn.draw(surf)

    def _evt_transition(self, event):
        if self._buttons[ST_TRANSITION][0].handle_event(event) or (
                event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE)):
            self.snd.play('click');
            self._begin_placement(1)

    def _draw_transition(self):
        self._draw_themed_bg(self.bg_pirate, 220)
        surf = self.screen
        t = LANG_DICT[self.lang]
        cx = SCREEN_WIDTH // 2

        self._draw_panel(cx - 320, 160, 640, 400)
        txt(surf, f"{self.players[0].name} {t['ready']}", 36, C['white'], cx, 240, bold=True)
        alpha = int(127 * math.sin(pygame.time.get_ticks() / 300.0) + 128)
        pulse_surf = get_font(26, False).render(f"{t['pass_device']}{self.players[1].name}", True, C['accent'])
        pulse_surf.set_alpha(alpha)
        surf.blit(pulse_surf, pulse_surf.get_rect(center=(cx, 320)))
        txt(surf, t['no_peek'], 20, C['red'], cx, 380, bold=True)
        self._buttons[ST_TRANSITION][0].draw(surf)

    def _evt_turn_transition(self, event):
        if self._buttons[ST_TURN_TRANSITION][0].handle_event(event) or (
                event.type == pygame.KEYDOWN and event.key in (pygame.K_RETURN, pygame.K_SPACE)):
            self.snd.play('click');
            self._switch_turn();
            self.state = ST_PLAYING

    def _draw_turn_transition(self):
        self._draw_themed_bg(self.bg_game, 230)
        surf = self.screen
        next_idx = 1 - self.current
        t = LANG_DICT[self.lang]
        cx = SCREEN_WIDTH // 2

        self._draw_panel(cx - 320, 160, 640, 400)
        txt(surf, t['miss'], 42, C['white'], cx, 240, bold=True)
        alpha = int(127 * math.sin(pygame.time.get_ticks() / 300.0) + 128)
        pulse_surf = get_font(26, False).render(f"{t['pass_device']}{self.players[next_idx].name}", True, C['accent'])
        pulse_surf.set_alpha(alpha)
        surf.blit(pulse_surf, pulse_surf.get_rect(center=(cx, 320)))
        self._buttons[ST_TURN_TRANSITION][0].draw(surf)

    def _update_playing(self, dt: float):
        if self.game_over_winner is not None: return

        if self.timer_enabled and self.players[self.current].is_human and not self.ai_thinking:
            self.turn_time -= dt
            if self.turn_time <= 0:
                self.snd.play('miss')
                self.result_msg = LANG_DICT[self.lang]['time_out']
                self.log.append(self.result_msg)
                if self.mode == MODE_VS_HUMAN:
                    self.state = ST_TURN_TRANSITION
                else:
                    self._switch_turn()
                return

        if self.ai_thinking:
            self.ai_timer -= dt
            if self.ai_timer <= 0:
                self.ai_thinking = False
                self._ai_take_turn()

    def _evt_playing(self, event):
        if self._buttons[ST_PLAYING][0].handle_event(event):
            self.snd.play('click');
            self.state = ST_MENU;
            return

        if self.game_over_winner is not None or self.ai_thinking or not self.players[self.current].is_human: return

        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            cell = pixel_to_cell(GRID_OX_RIGHT, GRID_OY_PLAY, event.pos[0], event.pos[1])
            if cell:
                r, c = cell
                defender = self.players[1 - self.current]
                if defender.board.already_shot(r, c):
                    self.result_msg = 'Вже обстріляно!' if self.lang == 'ua' else 'Already shot!'
                    return
                self._process_shot(r, c)

    def _process_shot(self, row: int, col: int):
        attacker = self.players[self.current]
        defender = self.players[1 - self.current]
        result = defender.board.fire(row, col)
        attacker.turns += 1

        if not attacker.is_human and self.ai_engine:
            s_sz = 0
            if result == SUNK:
                for s in defender.board.ships:
                    if s.is_sunk and (row, col) in s.cells: s_sz = s.size; break
            self.ai_engine.notify_result(row, col, result, s_sz)

        self.flash_cell = (row, col)
        self.flash_timer = 0.6
        coord = f'{COL_LETTERS[col]}{row + 1}'
        name = attacker.name
        ua = (self.lang == 'ua')

        if result == HIT:
            self.snd.play('hit')
            self.result_msg = f'{name}: Влучення ({coord})!' if ua else f'{name}: Hit ({coord})!'
            self.log.append(self.result_msg)
            self.turn_time = TURN_TIME_LIMIT
        elif result == SUNK:
            self.snd.play('sunk')
            ship_name = next((s.name for s in defender.board.ships if s.is_sunk and (row, col) in s.cells), "")
            self.result_msg = f'{name}: Знищено {ship_name} ({coord})!' if ua else f'{name}: Sunk {ship_name} ({coord})!'
            self.log.append(self.result_msg)
            self.turn_time = TURN_TIME_LIMIT
            if defender.board.all_sunk():
                self.snd.play('win')
                self.game_over_winner = self.current
                self.state = ST_GAME_OVER
                return
        elif result == MISS:
            self.snd.play('miss')
            self.result_msg = f'{name}: Промах ({coord}).' if ua else f'{name}: Miss ({coord}).'
            self.log.append(self.result_msg)
            if self.mode == MODE_VS_HUMAN:
                self.state = ST_TURN_TRANSITION
            else:
                self._switch_turn()
            return

        if not self.players[self.current].is_human and self.ai_engine:
            self._queue_ai_turn()

    def _switch_turn(self):
        self.current = 1 - self.current
        self.turn_time = TURN_TIME_LIMIT
        if not self.players[self.current].is_human and self.ai_engine:
            self._queue_ai_turn()

    def _queue_ai_turn(self):
        self.ai_thinking = True
        self.ai_timer = AI_DELAY

    def _ai_take_turn(self):
        r, c = self.ai_engine.choose_shot(self.players[1 - self.current].board)
        self._process_shot(r, c)

    def _draw_playing(self):
        self._draw_themed_bg(self.bg_game, 150)
        surf = self.screen
        cx = SCREEN_WIDTH // 2
        cur = self.current
        attacker = self.players[cur]
        defender = self.players[1 - cur]
        ua = (self.lang == 'ua')

        self._draw_panel(GRID_OX_LEFT - 20, GRID_OY_PLAY - 40, BOARD_W + 40, BOARD_H + 60)
        self._draw_panel(GRID_OX_RIGHT - 20, GRID_OY_PLAY - 40, BOARD_W + 40, BOARD_H + 60)

        txt(surf, f'Ваш флот: {attacker.name}' if ua else f'Your Fleet: {attacker.name}', 24, C['white'],
            GRID_OX_LEFT + BOARD_W // 2, GRID_OY_PLAY - 15, bold=True)
        txt(surf, f'Ворожі води: {defender.name}' if ua else f'Enemy Waters: {defender.name}', 24, C['red'],
            GRID_OX_RIGHT + BOARD_W // 2, GRID_OY_PLAY - 15, bold=True)

        draw_grid(surf, attacker.board.grid, GRID_OX_LEFT, GRID_OY_PLAY, grid_size=attacker.board.size, label="")

        hover = None
        if attacker.is_human and not self.ai_thinking:
            mpos = pygame.mouse.get_pos()
            hover = pixel_to_cell(GRID_OX_RIGHT, GRID_OY_PLAY, mpos[0], mpos[1])
            if hover and defender.board.already_shot(*hover): hover = None

        fog_grid = defender.board.visible_grid(reveal_ships=False)
        draw_grid(surf, fog_grid, GRID_OX_RIGHT, GRID_OY_PLAY, highlight=hover, grid_size=defender.board.size, label="")

        if self.flash_cell and self.flash_timer > 0:
            fr, fc = self.flash_cell
            state = defender.board.grid[fr][fc]
            flash_col = C['hit'] if state == HIT else (C['sunk'] if state == SUNK else C['miss'])
            fx, fy = grid_pixel(GRID_OX_RIGHT, GRID_OY_PLAY, fr, fc)
            s = pygame.Surface((CELL_SIZE, CELL_SIZE), pygame.SRCALPHA)
            s.fill((*flash_col, int(180 * (self.flash_timer / 0.6))))
            surf.blit(s, (fx, fy))

        if self.timer_enabled and attacker.is_human and not self.ai_thinking:
            self._draw_panel(cx - 60, GRID_OY_PLAY + BOARD_H // 2 - 30, 120, 60, alpha=230)
            t_color = C['white'] if self.turn_time > 10 else C['red']
            txt(surf, f"⏳ {int(self.turn_time)}", 32, t_color, cx, GRID_OY_PLAY + BOARD_H // 2, bold=True)

        sy = GRID_OY_PLAY + BOARD_H + 30
        self._draw_panel(GRID_OX_LEFT - 20, sy, TOTAL_PLAY_W + 40, 100, alpha=200)

        if self.ai_thinking:
            ai_msg = 'Ворог планує атаку...' if ua else 'Enemy is planning...'
            alpha = int(127 * math.sin(pygame.time.get_ticks() / 200.0) + 128)
            pulse_surf = get_font(24, True).render(ai_msg, True, C['accent'])
            pulse_surf.set_alpha(alpha)
            surf.blit(pulse_surf, pulse_surf.get_rect(center=(cx, sy + 30)))
        elif self.result_msg:
            txt(surf, self.result_msg, 24, C['white'], cx, sy + 30, bold=True)

        txt(surf, f"Зараз ходить: {attacker.name}" if ua else f"Current turn: {attacker.name}", 22, C['accent'], cx,
            sy + 75, bold=True)

        a_rem, d_rem = attacker.board.remaining_ships(), defender.board.remaining_ships()
        txt(surf, f'Залишилось: {a_rem}' if ua else f'Remaining: {a_rem}', 20, C['text'], GRID_OX_LEFT + 20, sy + 75,
            anchor='topleft')
        txt(surf, f'Залишилось: {d_rem}' if ua else f'Remaining: {d_rem}', 20, C['text'], GRID_OX_RIGHT + BOARD_W - 20,
            sy + 75, anchor='topright')

        self._buttons[ST_PLAYING][0].draw(surf)

    def _evt_game_over(self, event):
        btns = self._buttons[ST_GAME_OVER]
        if btns[0].handle_event(event):
            self.snd.play('click');
            self._start_game_setup(self.mode)
        elif btns[1].handle_event(event):
            self.snd.play('click');
            self.state = ST_MENU

    def _draw_game_over(self):
        self._draw_themed_bg(self.bg_pirate, 200)
        surf = self.screen
        cx = SCREEN_WIDTH // 2
        wi = self.game_over_winner
        if wi is None: return
        winner, loser = self.players[wi], self.players[1 - wi]
        ua = (self.lang == 'ua')

        self._draw_panel(cx - 350, 80, 700, 560)
        txt(surf, 'ПЕРЕМОГА!' if ua else 'VICTORY!', 56, C['accent'], cx, 150, bold=True)
        txt(surf, f"Капітан {winner.name} здобув славу!" if ua else f"Captain {winner.name} wins!", 28, C['white'], cx,
            210)

        pygame.draw.line(surf, C['grid_line'], (cx - 250, 250), (cx + 250, 250), 2)

        def stat_row(y, label, v1, v2):
            txt(surf, label, 20, C['text'], cx, y)
            txt(surf, str(v1), 20, C['accent'], cx - 180, y, bold=True)
            txt(surf, str(v2), 20, C['red'], cx + 180, y, bold=True)

        ys = 300
        txt(surf, winner.name, 22, C['accent'], cx - 180, ys - 30, bold=True)
        txt(surf, loser.name, 22, C['red'], cx + 180, ys - 30, bold=True)

        p1s, p2s = loser.board.stats(), winner.board.stats()
        stat_row(ys + 10, 'Пострілів' if ua else 'Shots', p1s['shots'], p2s['shots'])
        stat_row(ys + 45, 'Влучень' if ua else 'Hits', p1s['hits'], p2s['hits'])
        stat_row(ys + 80, 'Промахів' if ua else 'Misses', p1s['misses'], p2s['misses'])
        stat_row(ys + 115, 'Точність' if ua else 'Accuracy', f"{p1s['accuracy']:.0f}%", f"{p2s['accuracy']:.0f}%")

        pygame.draw.line(surf, C['grid_line'], (cx - 250, ys + 160), (cx + 250, ys + 160), 2)
        for btn in self._buttons[ST_GAME_OVER]: btn.draw(surf)