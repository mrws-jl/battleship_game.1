# game/ai.py — AI opponent logic

import random
from config.settings import (EMPTY, SHIP, MISS, HIT, SUNK,
                              HORIZONTAL, VERTICAL,
                              AI_EASY, AI_MEDIUM, AI_HARD,
                              GRID_SIZE, DEFAULT_FLEET)
from game.board import Board


class AIPlayer:
    """
    AI that fires at the opponent's board.

    Easy   – pure random (no memory)
    Medium – random + hunt mode (finish off a hit ship)
    Hard   – probability-density map + hunt mode
    """

    def __init__(self, difficulty: str = AI_MEDIUM, grid_size: int = GRID_SIZE):
        self.difficulty  = difficulty
        self.grid_size   = grid_size
        self.reset()

    # ── Public API ────────────────────────────────────────────────────────────

    def reset(self):
        self._remaining  = set(
            (r, c)
            for r in range(self.grid_size)
            for c in range(self.grid_size)
        )                        # cells not yet shot
        self._hits       = set() # confirmed hit but not sunk
        self._hunt_queue = []    # ordered list of high-priority cells
        self._last_hit   = None
        self._hunt_dir   = None  # direction being pursued
        self._sunk_sizes = []    # sizes of already-sunk enemy ships

    def choose_shot(self, opponent_board: Board) -> tuple[int, int]:
        """Return (row, col) to fire at, based on difficulty."""
        # Sync _remaining with board (e.g. auto-marked cells around sunk ships)
        self._remaining -= opponent_board.shots

        if self.difficulty == AI_EASY:
            return self._random_shot()
        elif self.difficulty == AI_MEDIUM:
            return self._medium_shot()
        else:
            return self._hard_shot(opponent_board)

    def notify_result(self, row: int, col: int, result: int,
                      sunk_ship_size: int = 0):
        """
        Inform the AI of the shot result so it can update its internal state.
        Call AFTER opponent_board.fire() returns.
        """
        self._remaining.discard((row, col))

        if result == HIT:
            self._hits.add((row, col))
            self._last_hit = (row, col)
            self._enqueue_neighbours(row, col)

        elif result == SUNK:
            # Clear all hits (the whole ship is gone)
            self._hits.clear()
            self._hunt_queue.clear()
            self._last_hit   = None
            self._hunt_dir   = None
            if sunk_ship_size:
                self._sunk_sizes.append(sunk_ship_size)

    # ── Strategies ────────────────────────────────────────────────────────────

    def _random_shot(self) -> tuple[int, int]:
        return random.choice(list(self._remaining)) if self._remaining else (0, 0)

    def _medium_shot(self) -> tuple[int, int]:
        # If there are queued high-priority cells, shoot them
        while self._hunt_queue:
            cell = self._hunt_queue.pop(0)
            if cell in self._remaining:
                return cell
        return self._random_shot()

    def _hard_shot(self, opponent_board: Board) -> tuple[int, int]:
        # Phase 1: if we have active hits, finish the ship
        if self._hits:
            return self._directional_hunt()

        # Phase 2: probability-density map over remaining cells
        prob = self._build_prob_map(opponent_board)
        best = max(self._remaining, key=lambda rc: prob[rc[0]][rc[1]])
        return best

    # ── Hunt helpers ──────────────────────────────────────────────────────────

    def _enqueue_neighbours(self, row: int, col: int):
        """Add the 4 orthogonal neighbours to hunt queue (if available)."""
        for dr, dc in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            nr, nc = row + dr, col + dc
            cell = (nr, nc)
            if (0 <= nr < self.grid_size and 0 <= nc < self.grid_size
                    and cell in self._remaining
                    and cell not in self._hunt_queue):
                self._hunt_queue.append(cell)

    def _directional_hunt(self) -> tuple[int, int]:
        """
        If 2+ hits are aligned, continue in that direction;
        otherwise, pick any queued neighbour.
        """
        if len(self._hits) >= 2:
            hits = sorted(self._hits)
            rows = [h[0] for h in hits]
            cols = [h[1] for h in hits]
            # Determine axis
            if len(set(rows)) == 1:          # horizontal line
                r = rows[0]
                min_c, max_c = min(cols), max(cols)
                # Try extending in both directions
                for nc in [min_c - 1, max_c + 1]:
                    if (r, nc) in self._remaining:
                        return (r, nc)
            elif len(set(cols)) == 1:        # vertical line
                c = cols[0]
                min_r, max_r = min(rows), max(rows)
                for nr in [min_r - 1, max_r + 1]:
                    if (nr, c) in self._remaining:
                        return (nr, c)

        # Fall back to queued neighbour
        while self._hunt_queue:
            cell = self._hunt_queue.pop(0)
            if cell in self._remaining:
                return cell

        # Emergency: random
        return self._random_shot()

    # ── Probability density ───────────────────────────────────────────────────

    def _build_prob_map(self, board: Board) -> list[list[float]]:
        """
        Count how many valid placements of each remaining ship type
        cover each cell. Higher count → higher priority.
        """
        prob = [[0.0] * self.grid_size for _ in range(self.grid_size)]

        # Remaining ship sizes (approximate; we don't track individually)
        remaining_sizes = self._remaining_ship_sizes(board)

        for size in remaining_sizes:
            for r in range(self.grid_size):
                for c in range(self.grid_size):
                    for ori in [HORIZONTAL, VERTICAL]:
                        cells = (
                            [(r, c + i) for i in range(size)]
                            if ori == HORIZONTAL
                            else [(r + i, c) for i in range(size)]
                        )
                        # Valid if all cells are still shootable (in _remaining)
                        if all(
                            0 <= cr < self.grid_size
                            and 0 <= cc < self.grid_size
                            and (cr, cc) in self._remaining
                            for cr, cc in cells
                        ):
                            for cr, cc in cells:
                                prob[cr][cc] += 1

        return prob

    def _remaining_ship_sizes(self, board: Board) -> list[int]:
        """Estimate sizes of ships not yet sunk."""
        total = []
        for cfg in DEFAULT_FLEET:
            total.extend([cfg['size']] * cfg['count'])
        for s in self._sunk_sizes:
            if s in total:
                total.remove(s)
        return total
