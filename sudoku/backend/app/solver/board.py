"""Sudoku board representation and helpers."""

from __future__ import annotations

SIZE = 9
BOX_SIZE = 3
EMPTY = 0

Cell = tuple[int, int]  # (row, col)


class Board:
    """Wrapper around a 9x9 grid where 0 represents an empty cell."""

    def __init__(self, grid: list[list[int]] | None = None):
        self.grid: list[list[int]] = grid or [[EMPTY] * SIZE for _ in range(SIZE)]

    def empty_cells(self) -> list[Cell]:
        raise NotImplementedError

    def is_complete(self) -> bool:
        raise NotImplementedError

    def copy(self) -> Board:
        raise NotImplementedError

    def __str__(self) -> str:
        raise NotImplementedError
