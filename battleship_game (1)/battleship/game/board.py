# game/board.py — Board / game grid logic

import random
from config.settings import (EMPTY, SHIP, MISS, HIT, SUNK,
                              HORIZONTAL, VERTICAL, DEFAULT_FLEET)
from game.ship import Ship


class Board:
    """10×10 (or N×N) game board."""

    def __init__(self, size: int = 10):
        self.size  = size
        self.grid: list[list[int]] = [[EMPTY] * size for _ in range(size)]
        self.ships: list[Ship]     = []
        self.shots: set            = set()   # (row, col) already fired

    # ── Placement validation ──────────────────────────────────────────────────

    def in_bounds(self, row: int, col: int) -> bool:
        return 0 <= row < self.size and 0 <= col < self.size

    def can_place(self, ship: Ship) -> bool:
        for r, c in ship.cells:
            if not self.in_bounds(r, c):
                return False
            # Check the cell and all 8 neighbours for existing ships
            for dr in range(-1, 2):
                for dc in range(-1, 2):
                    nr, nc = r + dr, c + dc
                    if self.in_bounds(nr, nc) and self.grid[nr][nc] == SHIP:
                        return False
        return True

    def place_ship(self, ship: Ship) -> bool:
        """Try to place ship. Returns True on success."""
        if not self.can_place(ship):
            return False
        for r, c in ship.cells:
            self.grid[r][c] = SHIP
        self.ships.append(ship)
        return True

    def remove_ship(self, ship: Ship):
        """Remove a placed ship (for re-placement)."""
        if ship in self.ships:
            for r, c in ship.cells:
                self.grid[r][c] = EMPTY
            self.ships.remove(ship)

    # ── Auto-placement ────────────────────────────────────────────────────────

    def auto_place(self, fleet=None) -> bool:
        """Randomly place the full fleet. Returns True on success."""
        if fleet is None:
            fleet = DEFAULT_FLEET
        self.grid  = [[EMPTY] * self.size for _ in range(self.size)]
        self.ships = []

        for cfg in fleet:
            for _ in range(cfg['count']):
                placed = False
                for _ in range(2000):
                    r   = random.randint(0, self.size - 1)
                    c   = random.randint(0, self.size - 1)
                    ori = random.choice([HORIZONTAL, VERTICAL])
                    ship = Ship(cfg['size'], cfg['name'], r, c, ori)
                    if self.place_ship(ship):
                        placed = True
                        break
                if not placed:
                    return False
        return True

    # ── Combat ────────────────────────────────────────────────────────────────

    def fire(self, row: int, col: int) -> int | None:
        """
        Fire at (row, col).
        Returns: HIT / SUNK / MISS, or None if already shot.
        """
        if (row, col) in self.shots:
            return None
        self.shots.add((row, col))

        for ship in self.ships:
            if ship.receive_hit(row, col):
                if ship.is_sunk:
                    # Mark all ship cells as SUNK on the grid
                    for r, c in ship.cells:
                        self.grid[r][c] = SUNK
                    # Auto-mark surroundings as MISS (QoL)
                    self._mark_around_sunk(ship)
                    return SUNK
                else:
                    self.grid[row][col] = HIT
                    return HIT

        self.grid[row][col] = MISS
        return MISS

    def _mark_around_sunk(self, ship: Ship):
        for r, c in ship.cells:
            for dr in range(-1, 2):
                for dc in range(-1, 2):
                    nr, nc = r + dr, c + dc
                    if self.in_bounds(nr, nc):
                        if self.grid[nr][nc] == EMPTY:
                            self.grid[nr][nc] = MISS
                            self.shots.add((nr, nc))

    # ── Queries ───────────────────────────────────────────────────────────────

    def all_sunk(self) -> bool:
        return all(s.is_sunk for s in self.ships)

    def remaining_ships(self) -> int:
        return sum(1 for s in self.ships if not s.is_sunk)

    def ship_at(self, row: int, col: int) -> Ship | None:
        for ship in self.ships:
            if (row, col) in ship.cells:
                return ship
        return None

    def already_shot(self, row: int, col: int) -> bool:
        return (row, col) in self.shots

    # ── Snapshot for rendering (opponent's view) ──────────────────────────────

    def visible_grid(self, reveal_ships: bool = False) -> list[list[int]]:
        """
        Return grid suitable for rendering.
        If reveal_ships=False, SHIP cells appear as EMPTY (fog of war).
        """
        result = []
        for r in range(self.size):
            row_data = []
            for c in range(self.size):
                val = self.grid[r][c]
                if val == SHIP and not reveal_ships:
                    row_data.append(EMPTY)
                else:
                    row_data.append(val)
            result.append(row_data)
        return result

    # ── Stats ─────────────────────────────────────────────────────────────────

    def stats(self) -> dict:
        total_shots  = len(self.shots)
        hits         = sum(1 for s in self.ships for h in s.hits)
        misses       = total_shots - hits
        sunk_count   = sum(1 for s in self.ships if s.is_sunk)
        accuracy     = (hits / total_shots * 100) if total_shots else 0
        return {
            'shots':    total_shots,
            'hits':     hits,
            'misses':   misses,
            'sunk':     sunk_count,
            'accuracy': accuracy,
        }
