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
from time import perf_counter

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
        di = self.csp.domains[xi]
        dj = self.csp.domains[xj]

        # Collect values first so we don't change the set while iterating.
        removed = []
        for value in di:
            has_support = False
            for other in dj:
                if self.csp.is_consistent(value, other):
                    has_support = True
                    break
            if not has_support:
                removed.append(value)

        if not removed:
            return False

        for value in removed:
            di.remove(value)

        self.steps.append(
            ArcStep(
                xi=xi,
                xj=xj,
                removed=sorted(removed),
                domain_after=sorted(di),
                depth=self.depth,
            )
        )
        return True

    def ac3(self, queue: deque[Arc] | None = None) -> bool:
        """AC-3 with a queue of arcs.

        queue=None -> start with all arcs (preprocessing).
        When REVISE(Xi, Xj) changes Di, add (Xk, Xi) for every neighbor Xk != Xj.
        Returns False if some domain becomes empty (inconsistent).
        """
        if queue is None:
            pending = deque(self.csp.get_arcs())
        else:
            pending = queue

        while pending:
            xi, xj = pending.popleft()
            if self.revise(xi, xj):
                if not self.csp.domains[xi]:
                    return False

                # A smaller Di can affect every neighbor except the cell that
                # was just used to revise it.
                for neighbor in self.csp.neighbors[xi]:
                    if neighbor != xj:
                        pending.append((neighbor, xi))

        for cell in self.csp.variables:
            if not self.csp.domains[cell]:
                return False
        return True

    # ---------- Search with inference (slide 34) ----------

    def _select_mrv(self) -> Cell | None:
        """SELECT-UNASSIGNED-VARIABLE: unassigned cell with the smallest domain (MRV).

        Returns None when every domain is a singleton (solved).
        """
        best_cell = None
        smallest_domain = 10  # Sudoku domains contain at most 9 values.

        for cell in self.csp.variables:
            domain_size = len(self.csp.domains[cell])
            if domain_size > 1 and domain_size < smallest_domain:
                best_cell = cell
                smallest_domain = domain_size

        return best_cell

    def _order_lcv(self, cell: Cell) -> list[int]:
        """ORDER-DOMAIN-VALUES: values of `cell` sorted by how few values they
        remove from neighbors' domains (LCV), least constraining first.
        """
        scored_values = []
        for value in sorted(self.csp.domains[cell]):
            values_removed = 0
            for neighbor in self.csp.neighbors[cell]:
                for neighbor_value in self.csp.domains[neighbor]:
                    if not self.csp.is_consistent(value, neighbor_value):
                        values_removed += 1
            scored_values.append((values_removed, value))

        scored_values.sort()
        ordered_values = []
        for score, value in scored_values:
            ordered_values.append(value)
        return ordered_values

    def _backtrack(self) -> bool:
        """BACKTRACK with AC-3 as the INFERENCE step. Returns True if solved."""
        # An empty domain means an earlier inference made this branch
        # inconsistent. Check this before interpreting no MRV cell as solved.
        for domain in self.csp.domains.values():
            if not domain:
                return False

        cell = self._select_mrv()
        if cell is None:
            return True

        for value in self._order_lcv(cell):
            saved = self._snapshot()
            self.depth += 1
            self.csp.domains[cell] = {value}
            self.search_steps.append(
                SearchStep(action="assign", cell=cell, value=value, depth=self.depth)
            )

            # The new assignment can constrain every neighbor of this cell.
            queue = deque()
            for neighbor in self.csp.neighbors[cell]:
                queue.append((neighbor, cell))

            if self.ac3(queue) and self._backtrack():
                return True

            self.search_steps.append(
                SearchStep(action="backtrack", cell=cell, value=value, depth=self.depth)
            )
            self._restore(saved)
            self.depth -= 1

        return False

    def _snapshot(self) -> Domains:
        """Copy of all domains, taken before an assignment."""
        saved = {}
        for cell, domain in self.csp.domains.items():
            saved[cell] = set(domain)
        return saved

    def _restore(self, saved: Domains) -> None:
        """Undo an assignment and its inferences."""
        for cell, domain in saved.items():
            self.csp.domains[cell] = set(domain)

    # ---------- Driver ----------

    def update_grid(self) -> bool:
        """Write every singleton domain into the grid. Returns True if any cell changed."""
        changed = False
        for cell, domain in self.csp.domains.items():
            if len(domain) == 1:
                value = list(domain)[0]
                row = cell[0]
                col = cell[1]
                if self.csp.board.grid[row][col] != value:
                    self.csp.board.grid[row][col] = value
                    changed = True
        return changed

    def solve(self) -> ACResult:
        """AC-3 preprocessing, then search with inference if needed. Times the whole run."""
        started = perf_counter()
        consistent = self.ac3()
        solved = False

        if consistent:
            self.update_grid()
            solved = self._backtrack()
            if solved:
                self.update_grid()

        elapsed_ms = (perf_counter() - started) * 1000
        return ACResult(
            solved=solved,
            board=self.csp.board,
            steps=self.steps,
            search_steps=self.search_steps,
            time_ms=elapsed_ms,
        )
