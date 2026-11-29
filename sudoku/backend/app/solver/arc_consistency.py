"""Arc Consistency solver for Sudoku (Lecture 7, slides 32 and 34).

Flow:
    1. AC-3 once on the initial puzzle (preprocessing). Often solves easy puzzles alone.
    2. If cells still have >1 value: backtracking search with inference (slide 34):
         var   = MRV cell
         for value in LCV order:
             save domains, assign var = value
             run AC-3 starting from arcs (Xk, var)      <- INFERENCE
             if no domain is empty: recurse
             restore domains                             <- undo assignment + inferences

Every revision and every assign/backtrack is logged, so the GUI and the report
can draw the AC tree.
"""

from collections import deque
from dataclasses import dataclass, field

from app.solver.board import Board, Cell
from app.solver.csp import SudokuCSP

Domains = dict[Cell, set[int]]
Arc = tuple[Cell, Cell]


@dataclass
class ArcStep:
    """One REVISE(Xi, Xj) that removed at least one value from Di."""
    xi: Cell
    xj: Cell
    removed: list[int] = field(default_factory=list)
    domain_after: list[int] = field(default_factory=list)
    depth: int = 0  # search depth when it happened (0 = preprocessing)


@dataclass
class SearchStep:
    """One node in the search part of the tree."""
    action: str  # "assign" | "backtrack"
    cell: Cell
    value: int
    depth: int


@dataclass
class ACResult:
    solved: bool
    board: Board
    steps: list[ArcStep]
    search_steps: list[SearchStep]
    time_ms: float


class ArcConsistencySolver:
    def __init__(self, board: Board):
        self.csp = SudokuCSP(board)
        self.steps: list[ArcStep] = []
        self.search_steps: list[SearchStep] = []
        self.depth = 0

    # ---------- Arc consistency (slide 32) ----------

    def revise(self, xi: Cell, xj: Cell) -> bool:
        """Remove each x in Di that has no y in Dj with x != y.

        Returns True if Di was changed. Logs an ArcStep when it does.
        """
        raise NotImplementedError

    def ac3(self, queue: deque[Arc] | None = None) -> bool:
        """AC-3 with a queue of arcs.

        queue=None -> start with all arcs (preprocessing).
        When REVISE(Xi, Xj) changes Di, add (Xk, Xi) for every neighbor Xk != Xj.
        Returns False if some domain becomes empty (inconsistent).
        """
        raise NotImplementedError

    # ---------- Search with inference (slide 34) ----------

    def _select_mrv(self) -> Cell | None:
        """SELECT-UNASSIGNED-VARIABLE: unassigned cell with the smallest domain (MRV).

        Returns None when every domain is a singleton (solved).
        """
        raise NotImplementedError

    def _order_lcv(self, cell: Cell) -> list[int]:
        """ORDER-DOMAIN-VALUES: values of `cell` sorted by how few values they
        remove from neighbors' domains (LCV), least constraining first.
        """
        raise NotImplementedError

    def _backtrack(self) -> bool:
        """BACKTRACK with AC-3 as the INFERENCE step. Returns True if solved."""
        raise NotImplementedError

    def _snapshot(self) -> Domains:
        """Copy of all domains, taken before an assignment."""
        raise NotImplementedError

    def _restore(self, saved: Domains) -> None:
        """Undo an assignment and its inferences."""
        raise NotImplementedError

    # ---------- Driver ----------

    def update_grid(self) -> bool:
        """Write every singleton domain into the grid. Returns True if any cell changed."""
        raise NotImplementedError

    def solve(self) -> ACResult:
        """AC-3 preprocessing, then search with inference if needed. Times the whole run."""
        raise NotImplementedError
