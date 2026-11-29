"""Sudoku represented as a Constraint Satisfaction Problem.

Variables  : each cell (row, col)
Domains    : possible values {1..9} for each cell
Constraints: all-different on each row, column and 3x3 box (as binary arcs)
"""

from app.solver.board import Board, Cell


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
        raise NotImplementedError

    def _init_neighbors(self) -> None:
        """Link each cell to every other cell in its row, column and box."""
        raise NotImplementedError

    def _init_domains(self) -> None:
        """Initial domain reduction: pre-filled -> {value}, empty -> {1..9}."""
        raise NotImplementedError

    def get_arcs(self) -> list[tuple[Cell, Cell]]:
        """Return all directed arcs (Xi, Xj) between connected variables."""
        raise NotImplementedError

    def is_consistent(self, xi_value: int, xj_value: int) -> bool:
        """Binary constraint: two connected cells must differ."""
        raise NotImplementedError

    def singleton_cells(self) -> dict[Cell, int]:
        """Cells whose domain has exactly one value."""
        raise NotImplementedError
