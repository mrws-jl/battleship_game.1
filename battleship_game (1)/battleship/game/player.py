# game/player.py — Player model

from game.board import Board
from config.settings import DEFAULT_FLEET


class Player:
    """Represents one participant (human or AI wrapper)."""

    def __init__(self, name: str, is_human: bool = True):
        self.name     = name
        self.is_human = is_human
        self.board    = Board()
        self.fleet    = list(DEFAULT_FLEET)   # ship config used at setup

        # Stats for the end-game screen
        self.turns    = 0   # number of shots fired

    def reset(self):
        self.board = Board()
        self.turns = 0

    def auto_place(self) -> bool:
        return self.board.auto_place(self.fleet)

    # Convenience delegation
    def fire_at(self, opponent: 'Player', row: int, col: int):
        self.turns += 1
        return opponent.board.fire(row, col)

    def has_lost(self) -> bool:
        return self.board.all_sunk()

    def __repr__(self):
        return f"Player({self.name!r}, human={self.is_human})"
