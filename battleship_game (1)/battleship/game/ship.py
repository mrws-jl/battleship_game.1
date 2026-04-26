# game/ship.py — Ship model

from config.settings import HORIZONTAL, VERTICAL


class Ship:
    """Represents a single ship on the board."""

    def __init__(self, size: int, name: str, row: int, col: int,
                 orientation: str = HORIZONTAL):
        self.size        = size
        self.name        = name
        self.row         = row
        self.col         = col
        self.orientation = orientation
        self._hits: set  = set()

    # ── Geometry ──────────────────────────────────────────────────────────────

    @property
    def cells(self) -> list[tuple[int, int]]:
        """Return list of (row, col) occupied by the ship."""
        if self.orientation == HORIZONTAL:
            return [(self.row, self.col + i) for i in range(self.size)]
        return [(self.row + i, self.col) for i in range(self.size)]

    def rotate(self):
        self.orientation = VERTICAL if self.orientation == HORIZONTAL else HORIZONTAL

    def move(self, dr: int, dc: int):
        self.row += dr
        self.col += dc

    # ── Combat ────────────────────────────────────────────────────────────────

    def receive_hit(self, row: int, col: int) -> bool:
        """Register a hit. Returns True if this ship was hit."""
        if (row, col) in self.cells:
            self._hits.add((row, col))
            return True
        return False

    @property
    def is_sunk(self) -> bool:
        return len(self._hits) >= self.size

    @property
    def hits(self) -> set:
        return self._hits

    # ── Helpers ───────────────────────────────────────────────────────────────

    def copy(self) -> 'Ship':
        s = Ship(self.size, self.name, self.row, self.col, self.orientation)
        s._hits = set(self._hits)
        return s

    def __repr__(self):
        return (f"Ship({self.name!r}, size={self.size}, "
                f"row={self.row}, col={self.col}, ori={self.orientation})")
