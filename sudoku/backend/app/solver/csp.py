"""Sudoku represented as a Constraint Satisfaction Problem.

Variables  : each cell (row, col)
Domains    : possible values {1..9} for each cell
Constraints: all-different on each row, column and 3x3 box (as binary arcs)
"""

from app.solver.board import Board, Cell, EMPTY, SIZE, BOX_SIZE


class SudokuCSP:
    def __init__(self, board: Board):
        self.board = board
        self.variables: list[Cell] = []
        self.domains: dict[Cell, set[int]] = {}
        self.neighbors: dict[Cell, set[Cell]] = {}

        self._init_variables()
        self._init_neighbors()
        self._init_domains()

    def _init_variables(self) -> None:
        """Create one variable per cell."""
        for i in range(SIZE):
            for j in range(SIZE):
                self.variables.append((i, j))

    def _init_neighbors(self) -> None:
        """Link each cell to every other cell in its row, column and box."""
        for row, col in self.variables:
            neighbors = set()

            # same row and same column
            for i in range(SIZE):
                neighbors.add((row, i))
                neighbors.add((i, col))

            # same 3x3 box
            box_row = (row // BOX_SIZE) * BOX_SIZE   # top-left corner of the box
            box_col = (col // BOX_SIZE) * BOX_SIZE
            for r in range(box_row, box_row + BOX_SIZE):
                for c in range(box_col, box_col + BOX_SIZE):
                    neighbors.add((r, c))

            # discard the cell itself
            neighbors.discard((row, col))
            self.neighbors[(row, col)] = neighbors

            

    def _init_domains(self) -> None:
        """Initial domain reduction: pre-filled -> {value}, empty -> {1..9}."""
        for r, c in self.variables:
            value = self.board.grid[r][c]
            if value != EMPTY:
                self.domains[(r, c)] = {value}
            else:
                self.domains[(r, c)] = set(range(1, 10))


    def get_arcs(self) -> list[tuple[Cell, Cell]]:
        """Return all directed arcs (Xi, Xj) between connected variables."""
        arcs = []
        for xi in self.variables:
            for xj in self.neighbors[xi]:
                arcs.append((xi, xj))
        return arcs

    def is_consistent(self, xi_value: int, xj_value: int) -> bool:
        """Binary constraint: two connected cells must differ."""
        return xi_value != xj_value
