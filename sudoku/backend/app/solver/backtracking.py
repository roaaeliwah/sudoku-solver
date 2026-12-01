"""Plain backtracking search, with MRV.
Used to validate that a puzzle is solvable and to generate random solvable puzzles.
"""
import random

from app.solver.board import Board, Cell, EMPTY
from app.solver.csp import SudokuCSP

NEIGHBORS = SudokuCSP(Board()).neighbors

class BacktrackingSolver:
    def __init__(self, board: Board, randomize: bool = False):
        self.board = board.copy()
        self.randomize = randomize  # shuffle values (used by generator)

    # PUBLIC API
    def solve(self) -> Board | None:
        """Return a solved board, or None if unsolvable."""
        if self._backtrack():
            return self.board 
        else:
            return None

    def count_solutions(self, limit: int = 2) -> int:
        """Count solutions up to `limit` (used to check uniqueness)."""
        return self._search(limit)


    # BACTRACKING
    
    def _backtrack(self) -> bool:
        """stop at the first solution and keep it on the board."""
        return self._search(1) == 1

    def _search(self, limit: int) -> int:
        """Backtracking search that stops after `limit` solutions.

        Returns how many solutions were found (at most `limit`). When it reaches
        `limit` it returns without undoing, so the board holds the last solution.
        """
        cell = self._select_unassigned()
        if cell is None:
            # complete assignment
            return 1

        row, col = cell
        found = 0
        for value in self._legal_values(row, col):
            self.board.grid[row][col] = value
            found += self._search(limit - found)
            if found >= limit:
                return found
            self.board.grid[row][col] = EMPTY
        return found


    # HELPERS
    
    def _select_unassigned(self) -> Cell | None:
        """MRV: the empty cell with the fewest legal values. None if the board is full."""
        best_cell = None

        # one more than max num of values
        fewest = 10

        for cell in self.board.empty_cells():
            options = len(self._legal_values(cell[0], cell[1]))
            if options < fewest:
                best_cell = cell
                fewest = options
                if options == 0:
                    # dead end: fail on it immediately
                    return cell

        return best_cell

    def _legal_values(self, row: int, col: int) -> list[int]:
        """Values 1 to 9 not already used in the cell's row, column or box."""
        # Collect the neighbours values once
        used = set()
        for n_row, n_col in NEIGHBORS[(row, col)]:
            used.add(self.board.grid[n_row][n_col])

        values = []
        for value in range(1, 10):
            if value not in used:
                values.append(value)

        if self.randomize:
            random.shuffle(values)
        return values
