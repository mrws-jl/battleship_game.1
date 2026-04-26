# ui/widgets.py — Reusable Pygame widgets

import pygame
from config.settings import C, EMPTY, SHIP, MISS, HIT, SUNK, CELL_SIZE, CELL_PAD

# ── Fonts (lazy-loaded) ───────────────────────────────────────────────────────
_font_cache: dict = {}


def get_font(size: int, bold: bool = False) -> pygame.font.Font:
    key = (size, bold)
    if key not in _font_cache:
        for name in ['Arial', 'Tahoma', 'DejaVu Sans', 'freesansbold', None]:
            try:
                if name:
                    f = pygame.font.SysFont(name, size, bold=bold)
                else:
                    f = pygame.font.Font(None, size)
                _font_cache[key] = f
                break
            except Exception:
                continue
    return _font_cache[key]


def txt(surface: pygame.Surface, text: str, size: int,
        color, x: int, y: int, bold: bool = False,
        anchor: str = 'center'):
    """Render text anchored at (x, y). anchor ∈ {'center','topleft','topright'}."""
    font = get_font(size, bold)
    surf = font.render(text, True, color)
    rect = surf.get_rect()
    setattr(rect, anchor, (x, y))
    surface.blit(surf, rect)
    return rect


# ── Button ────────────────────────────────────────────────────────────────────
class Button:
    def __init__(self, text: str, x: int, y: int,
                 width: int = 220, height: int = 48,
                 color=None, hover_color=None,
                 text_size: int = 22, bold: bool = True,
                 text_color=None, border_radius: int = 10,
                 anchor: str = 'center'):
        self.text = text
        self.width = width
        self.height = height
        self.color = color or C['btn']
        self.hover_color = hover_color or C['btn_hover']
        self.text_size = text_size
        self.bold = bold
        self.text_color = text_color or C['text']
        self.border_radius = border_radius
        self.enabled = True
        self.hovered = False

        self.rect = pygame.Rect(0, 0, width, height)
        setattr(self.rect, anchor, (x, y))

    def handle_event(self, event: pygame.event.Event) -> bool:
        if not self.enabled:
            return False
        if event.type == pygame.MOUSEMOTION:
            self.hovered = self.rect.collidepoint(event.pos)
        if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            if self.rect.collidepoint(event.pos):
                return True
        return False

    def update_hover(self, pos):
        self.hovered = self.rect.collidepoint(pos)

    def draw(self, surface: pygame.Surface):
        color = self.hover_color if (self.hovered and self.enabled) else self.color
        if not self.enabled:
            color = tuple(max(0, v - 60) for v in color)
        pygame.draw.rect(surface, color, self.rect, border_radius=self.border_radius)
        border_col = tuple(min(255, v + 40) for v in color)
        pygame.draw.rect(surface, border_col, self.rect, width=2, border_radius=self.border_radius)
        txt(surface, self.text, self.text_size, self.text_color,
            self.rect.centerx, self.rect.centery, bold=self.bold)


# ── Grid renderer ─────────────────────────────────────────────────────────────
COL_LETTERS = 'ABCDEFGHIJ'
CELL_COLORS = {
    EMPTY: C['water'],
    SHIP: C['ship'],
    MISS: C['water'],  # Змінено на воду, щоб промах виглядав як вода з білою точкою
    HIT: C['hit'],
    SUNK: C['sunk'],
}


def grid_pixel(origin_x: int, origin_y: int,
               row: int, col: int, cell: int = CELL_SIZE) -> tuple[int, int]:
    label_off = 26
    x = origin_x + label_off + col * (cell + CELL_PAD)
    y = origin_y + label_off + row * (cell + CELL_PAD)
    return x, y


def pixel_to_cell(origin_x: int, origin_y: int,
                  px: int, py: int, cell: int = CELL_SIZE,
                  grid_size: int = 10) -> tuple[int, int] | None:
    label_off = 26
    cx = px - (origin_x + label_off)
    cy = py - (origin_y + label_off)
    col = cx // (cell + CELL_PAD)
    row = cy // (cell + CELL_PAD)
    if 0 <= row < grid_size and 0 <= col < grid_size:
        lx = cx % (cell + CELL_PAD)
        ly = cy % (cell + CELL_PAD)
        if lx < cell and ly < cell:
            return row, col
    return None


def draw_grid(surface: pygame.Surface,
              grid: list[list[int]],
              origin_x: int, origin_y: int,
              highlight: tuple[int, int] | None = None,
              highlight_color=None,
              cell: int = CELL_SIZE,
              grid_size: int = 10,
              label: str = ''):
    label_off = 26
    hs = highlight_color or C['highlight']
    total_w = label_off + grid_size * (cell + CELL_PAD)

    # 1. Стовпці (A–J)
    for c in range(grid_size):
        cx = origin_x + label_off + c * (cell + CELL_PAD) + cell // 2
        cy = origin_y + 10
        txt(surface, COL_LETTERS[c], 16, C['label'], cx, cy)

    # 2. Рядки (1–10)
    for r in range(grid_size):
        rx = origin_x + 12
        ry = origin_y + label_off + r * (cell + CELL_PAD) + cell // 2
        txt(surface, str(r + 1), 16, C['label'], rx, ry)

    # 3. Клітинки поля
    for r in range(grid_size):
        for c in range(grid_size):
            state = grid[r][c]
            color = CELL_COLORS.get(state, C['water'])
            cx, cy = grid_pixel(origin_x, origin_y, r, c, cell)
            rect = pygame.Rect(cx, cy, cell, cell)

            # Малюємо саму клітинку
            pygame.draw.rect(surface, color, rect, border_radius=3)

            # Підсвітка ховера
            if highlight == (r, c):
                hl_surf = pygame.Surface((cell, cell), pygame.SRCALPHA)
                hl_surf.fill((*hs, 120))
                surface.blit(hl_surf, rect)

            # Іконки всередині клітинки
            if state == MISS:
                # Біла точка
                cx2, cy2 = rect.center
                pygame.draw.circle(surface, C['white'], (cx2, cy2), 5)
            elif state in (HIT, SUNK):
                # Червоний хрест (влучання/знищено)
                cx2, cy2 = rect.center
                d = cell // 3
                cross_color = C['white'] if state == HIT else (255, 200, 200)
                pygame.draw.line(surface, cross_color, (cx2 - d, cy2 - d), (cx2 + d, cy2 + d), 3)
                pygame.draw.line(surface, cross_color, (cx2 + d, cy2 - d), (cx2 - d, cy2 + d), 3)

            # Легка обводка клітинки
            pygame.draw.rect(surface, C['grid_line'], rect, width=1, border_radius=3)

    if label:
        txt(surface, label, 20, C['accent'], origin_x + total_w // 2, origin_y - 25)


def draw_ship_preview(surface: pygame.Surface,
                      ship,
                      origin_x: int, origin_y: int,
                      valid: bool,
                      cell: int = CELL_SIZE):
    color = C['placement_ok'] if valid else C['placement_bad']
    for r, c in ship.cells:
        cx, cy = grid_pixel(origin_x, origin_y, r, c, cell)
        rect = pygame.Rect(cx, cy, cell, cell)
        s = pygame.Surface((cell, cell), pygame.SRCALPHA)
        s.fill((*color, 150))
        surface.blit(s, rect)
        pygame.draw.rect(surface, color, rect, width=2, border_radius=3)