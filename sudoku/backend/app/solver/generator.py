"""Random solvable puzzle generator."""

from app.models.schemas import Difficulty
from app.solver.board import Board

# Number of given (pre-filled) cells per difficulty
CLUES_BY_DIFFICULTY: dict[Difficulty, int] = {
    Difficulty.EASY: 0,          # TODO: choose values
    Difficulty.INTERMEDIATE: 0,
    Difficulty.HARD: 0,
}


class PuzzleGenerator:
    def generate(self, difficulty: Difficulty) -> Board:
        """Generate a puzzle guaranteed to be solvable."""
        raise NotImplementedError

    def _fill_full_board(self) -> Board:
        """Create a complete valid board using randomized backtracking."""
        raise NotImplementedError

    def _remove_cells(self, board: Board, clues: int) -> Board:
        """Blank out cells while keeping the puzzle solvable."""
        raise NotImplementedError
