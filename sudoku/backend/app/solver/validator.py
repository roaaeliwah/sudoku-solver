"""
Board validation helpers.
Used by the API routes (/validate, /check-move) and by the generator.
"""

from app.solver.board import Board, Cell, SIZE, EMPTY
from app.solver.backtracking import NEIGHBORS, BacktrackingSolver


def is_valid_shape(grid: list[list[int]]) -> bool:
    if len(grid) != SIZE:
        return False

    for row in grid:
        if len(row) != SIZE:
            return False
        for value in row:
            if not isinstance(value, int) or value < 0 or value > 9:
                return False

    return True


def find_conflicts(board: Board, row: int, col: int, value: int) -> list[Cell]:
    if value == EMPTY:
        return []

    conflicts = []
    for n_row, n_col in NEIGHBORS[(row, col)]:
        if board.grid[n_row][n_col] == value:
            conflicts.append((n_row, n_col))
    return conflicts


def is_consistent(board: Board) -> bool:
    """No repeated value in any row, column or box."""
    for row in range(SIZE):
        for col in range(SIZE):
            value = board.grid[row][col]
            if value != EMPTY and find_conflicts(board, row, col, value):
                return False
    return True


def is_solvable(board: Board) -> bool:
    # Reject clashing cells before backtracking
    if not is_valid_shape(board.grid):
        return False
    if not is_consistent(board):
        return False
    return BacktrackingSolver(board).solve() is not None
