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
        cells = []
        for row in range(SIZE):
            for col in range(SIZE):
                if self.grid[row][col] == EMPTY:
                    cells.append((row, col))
        return cells

    def is_complete(self) -> bool:
        for row in range(SIZE):
            for col in range(SIZE):
                if self.grid[row][col] == EMPTY:
                    return False
        return True

    def copy(self) -> Board:
        copied_grid = []
        for row in self.grid:
            copied_grid.append(row.copy())
        return Board(copied_grid)

    def __str__(self) -> str:
        lines = []
        for row_index in range(SIZE):
            if row_index > 0 and row_index % BOX_SIZE == 0:
                lines.append("------+-------+------")

            row_values = []
            for col_index in range(SIZE):
                value = self.grid[row_index][col_index]
                if value == EMPTY:
                    row_values.append(".")
                else:
                    row_values.append(str(value))

            line = " ".join(row_values[0:3])
            line += " | " + " ".join(row_values[3:6])
            line += " | " + " ".join(row_values[6:9])
            lines.append(line)

        return "\n".join(lines)
