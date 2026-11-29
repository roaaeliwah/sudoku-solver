"""Board validation helpers."""

from app.solver.board import Board, Cell


def is_valid_shape(grid: list[list[int]]) -> bool:
    """Grid is 9x9 with values in 0..9."""
    raise NotImplementedError


def find_conflicts(board: Board, row: int, col: int, value: int) -> list[Cell]:
    """Cells in the same row/column/box that already contain `value`."""
    raise NotImplementedError


def is_consistent(board: Board) -> bool:
    """No repeated value in any row, column or box."""
    raise NotImplementedError


def is_solvable(board: Board) -> bool:
    """Consistent and solvable by backtracking."""
    raise NotImplementedError
