"""Plain backtracking search (Lecture 7, slide 16), with MRV.

Used to validate that a puzzle is solvable and to generate random solvable puzzles.
It is NOT the solver shown to the user; that is ArcConsistencySolver.
No LCV here: with randomize=True the value order must be random (generator).
"""

from app.solver.board import Board, Cell


class BacktrackingSolver:
    def __init__(self, board: Board, randomize: bool = False):
        self.board = board
        self.randomize = randomize  # shuffle candidate values (used by generator)

    def solve(self) -> Board | None:
        """Return a solved board, or None if unsolvable."""
        raise NotImplementedError

    def count_solutions(self, limit: int = 2) -> int:
        """Count solutions up to `limit` (used to check uniqueness)."""
        raise NotImplementedError

    def _backtrack(self) -> bool:
        raise NotImplementedError

    def _select_unassigned(self) -> Cell | None:
        """MRV: the empty cell with the fewest legal values. None if the board is full."""
        raise NotImplementedError

    def _legal_values(self, row: int, col: int) -> list[int]:
        """Values 1..9 not already used in the cell's row, column or box."""
        raise NotImplementedError

    def _is_valid(self, row: int, col: int, value: int) -> bool:
        """Check row, column and box constraints for placing value."""
        raise NotImplementedError
