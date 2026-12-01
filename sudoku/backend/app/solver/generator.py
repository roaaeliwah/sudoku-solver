"""Random solvable puzzle generator."""

import random

from app.models.schemas import Difficulty
from app.solver.board import Board, SIZE, EMPTY
from app.solver.backtracking import BacktrackingSolver

# Number of pre-filled cells per difficulty
CLUES_BY_DIFFICULTY: dict[Difficulty, int] = {
    Difficulty.EASY: 40,
    Difficulty.INTERMEDIATE: 32,
    Difficulty.HARD: 26,
}


class PuzzleGenerator:
    def generate(self, difficulty: Difficulty) -> Board:
        """Generate a solvable puzzle, unique"""
        puzzle, _ = self.generate_with_solution(difficulty)
        return puzzle

    def generate_with_solution(self, difficulty: Difficulty) -> tuple[Board, Board]:
        """Generate a puzzle and also return its (unique) solution.

        The solution is the full board the cells were removed from; play mode
        compares the player's moves against it.
        """
        full_board = self._fill_full_board()
        puzzle = self._remove_cells(full_board, CLUES_BY_DIFFICULTY[difficulty])
        return puzzle, full_board

    def _fill_full_board(self) -> Board:
        """Create a complete valid board using randomized backtracking."""
        # An empty board is always solvable, shuffled value order
        # makes the search end on different full boards
        return BacktrackingSolver(Board(), randomize=True).solve()

    def _remove_cells(self, board: Board, clues: int) -> Board:
        puzzle = board.copy()

        # Try cells in random order so the blanks are spread differently each time.
        cells = []
        for row in range(SIZE):
            for col in range(SIZE):
                cells.append((row, col))
        random.shuffle(cells)

        filled = SIZE * SIZE
        for row, col in cells:
            # reached the target number of clues
            if filled <= clues:
                break

            value = puzzle.grid[row][col]
            puzzle.grid[row][col] = EMPTY

            # still exactly one solution, keep the blank, otherwise put it back
            if BacktrackingSolver(puzzle).count_solutions(2) == 1:
                filled -= 1
            else:
                puzzle.grid[row][col] = value

        return puzzle
