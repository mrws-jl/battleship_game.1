# config/settings.py — Battleship game configuration

SCREEN_WIDTH = 1280
SCREEN_HEIGHT = 720
FPS = 60
TITLE = "Морський Бій  /  Battleship"

# ── Зображення (поклади їх у головну папку або в папку assets) ──────────────
BG_GAME_IMG = '5435867183310378106.jpg'
BG_PIRATE_IMG = '5435867183310378114.jpg'

# Grid
GRID_SIZE = 10
CELL_SIZE = 42  # px per cell
CELL_PAD = 2  # gap between cells

# ── Піратська / Дерев'яна палітра кольорів ────────────────────────────────────
C = {
    'bg': (15, 15, 20),
    'panel': (30, 20, 15),  # Темне дерево (для підкладок)
    'water': (25, 85, 130),
    'water_dark': (15, 55, 85),
    'grid_line': (200, 160, 100),  # Піщаний/пергаментний колір ліній
    'label': (230, 210, 160),
    'white': (245, 245, 235),
    'black': (10, 5, 5),
    'gray': (110, 100, 90),
    'light_gray': (180, 170, 150),
    'red': (200, 40, 40),
    'green': (60, 160, 60),
    'yellow': (255, 190, 40),
    'cyan': (70, 200, 220),
    'orange': (230, 110, 30),

    # Кольори кораблів та попадань
    'ship': (80, 60, 45),  # Колір дерева для кораблів
    'ship_hover': (110, 85, 65),
    'miss': (60, 120, 180),  # Світліша вода
    'hit': (220, 80, 30),  # Вогонь
    'sunk': (150, 20, 20),  # Темно-червоний
    'highlight': (255, 220, 100),

    # Кнопки (під колір наданих іконок дерева)
    'btn': (110, 70, 40),  # Основний дерев'яний
    'btn_hover': (140, 95, 55),  # Світліше дерево
    'btn_press': (70, 45, 25),  # Темне дерево
    'btn_danger': (160, 45, 35),
    'btn_danger_h': (200, 65, 55),
    'btn_ok': (50, 130, 50),
    'btn_ok_h': (70, 160, 70),

    # Текст
    'text': (240, 230, 200),  # Пергаментний білий
    'text_dim': (180, 160, 130),
    'accent': (255, 200, 50),  # Золото
    'placement_ok': (60, 180, 60),
    'placement_bad': (220, 50, 50),

    # Індикатори гравців
    'turn_p1': (70, 190, 255),
    'turn_p2': (255, 100, 60),
    'overlay': (0, 0, 0),
}

# ── Cell states ───────────────────────────────────────────────────────────────
EMPTY = 0
SHIP = 1
MISS = 2
HIT = 3
SUNK = 4

# Orientation
HORIZONTAL = 'H'
VERTICAL = 'V'

# Game modes
MODE_VS_AI = 'ai'
MODE_VS_HUMAN = 'human'

# AI levels
AI_EASY = 'easy'
AI_MEDIUM = 'medium'
AI_HARD = 'hard'

AI_NAMES = {
    AI_EASY: 'Легкий',
    AI_MEDIUM: 'Середній',
    AI_HARD: 'Складний',
}

# Fleet definition
DEFAULT_FLEET = [
    {'name': 'Лінкор', 'size': 4, 'count': 1, 'symbol': '■■■■'},
    {'name': 'Крейсер', 'size': 3, 'count': 2, 'symbol': '■■■'},
    {'name': 'Есмінець', 'size': 2, 'count': 3, 'symbol': '■■'},
    {'name': 'Катер', 'size': 1, 'count': 4, 'symbol': '■'},
]

# Game states
ST_MENU = 'menu'
ST_SETTINGS = 'settings'
ST_HELP = 'help'
ST_AI_SETUP = 'ai_setup'
ST_PLACEMENT = 'placement'
ST_TRANSITION = 'transition'
ST_TURN_TRANSITION = 'turn_transition'
ST_PLAYING = 'playing'
ST_GAME_OVER = 'game_over'