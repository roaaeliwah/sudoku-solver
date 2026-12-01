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

Every arc AC-3 processes is logged, so the GUI and the report can show the AC tree:
    - an arc that removed values -> a full ArcStep (domain before/after, removed values,
      arcs it added to the queue)
    - an arc that changed nothing -> just its (Xi, Xj) pair, stored under the step that
      queued it (or under its ACRun if it was in the run's starting queue)
Assign/backtrack decisions are logged as SearchSteps.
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
    """One processed AC-3 arc that removed values from Di (a revision)."""
    xi: Cell
    xj: Cell
    removed: list[int] = field(default_factory=list)
    domain_after: list[int] = field(default_factory=list)
    depth: int = 0
    id: str = ""
    sequence: int = 0
    run_id: int = 0
    domain_before: list[int] = field(default_factory=list)
    queue_added: list[Arc] = field(default_factory=list)
    parent_step_id: str | None = None
    contradiction: bool = False
    # Arcs this step added to the queue that were later checked and changed nothing.
    unchanged: list[Arc] = field(default_factory=list)


@dataclass
class ACRun:
    """One call of AC-3: the preprocessing run, or the inference after an assignment."""
    run_id: int
    queue_size: int  # arcs in the starting queue
    # Starting-queue arcs that were checked and changed nothing.
    unchanged: list[Arc] = field(default_factory=list)
    stopped: bool = False  # True if a contradiction ended the run early


@dataclass
class SearchStep:
    """One assignment or backtrack, ordered with the arc-check trace."""
    action: str  # "assign" | "backtrack"
    cell: Cell
    value: int
    depth: int
    sequence: int = 0
    run_id: int | None = None


@dataclass
class ACResult:
    solved: bool
    board: Board
    steps: list[ArcStep]
    search_steps: list[SearchStep]
    time_ms: float
    trace: list[ArcStep | SearchStep] = field(default_factory=list)
    runs: list[ACRun] = field(default_factory=list)


class ArcConsistencySolver:
    def __init__(self, board: Board, record_trace: bool = True):
        self.csp = SudokuCSP(board)
        # False -> solve without building steps/trace, so time_ms measures only
        # the algorithm (used for the easy/intermediate/hard timing comparison).
        self.record_trace = record_trace
        self.steps: list[ArcStep] = []
        self.search_steps: list[SearchStep] = []
        self.trace: list[ArcStep | SearchStep] = []
        self.runs: list[ACRun] = []
        self._steps_by_id: dict[str, ArcStep] = {}
        self.depth = 0
        self._sequence = 0
        self._next_run_id = 1

    # Arc consistency

    def revise(self, xi: Cell, xj: Cell) -> bool:
        """Remove each x in Di that has no y in Dj with x != y.

        Returns True if Di was changed. The caller records every checked arc.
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

        for value in removed:
            di.remove(value)
        return bool(removed)

    def ac3(self, queue: deque[Arc] | None = None) -> bool:
        """AC-3 with a queue of arcs.
        """
        run_id = self._next_run_id
        self._next_run_id += 1
        initial_arcs = self.csp.get_arcs() if queue is None else list(queue)
        
        pending: deque[tuple[Arc, str | None]] = deque(
            (arc, None) for arc in initial_arcs
        )

        # a set to avoid adding duplicate arcs
        queued: set[Arc] = set(initial_arcs)

        run = ACRun(run_id=run_id, queue_size=len(initial_arcs))
        if self.record_trace:
            self.runs.append(run)

        while pending:
            (xi, xj), parent_step_id = pending.popleft()

            queued.discard((xi, xj))
            
            if not self.record_trace:
                # Same algorithm as below, without building ArcStep records.
                if self.revise(xi, xj):
                    if not self.csp.domains[xi]:
                        return False
                    for neighbor in sorted(self.csp.neighbors[xi]):
                        arc = (neighbor, xi)

                        if neighbor != xj and arc not in queued:
                            pending.append((arc, None))
                            queued.add(arc)
                continue

            before = set(self.csp.domains[xi])
            if not self.revise(xi, xj):
                # Checked, no change: log only the arc, under whoever queued it.
                # (Most checks are like this, so a full record each would be huge.)
                if parent_step_id is None:
                    run.unchanged.append((xi, xj))
                else:
                    self._steps_by_id[parent_step_id].unchanged.append((xi, xj))
                continue

            # Di changed: build the full record (sorted only here, not on every check).
            domain_before = sorted(before)
            domain_after = sorted(self.csp.domains[xi])
            removed = sorted(before - self.csp.domains[xi])
            contradiction = not domain_after

            self._sequence += 1
            step_id = f"arc-{self._sequence}"
            queue_added: list[Arc] = []
            if not contradiction:
                # A smaller Di can affect every neighbor except the cell that
                # was just used to revise it.
                queue_added = [
                    (neighbor, xi)
                    for neighbor in sorted(self.csp.neighbors[xi])
                    if neighbor != xj and (neighbor, xi) not in queued
                ]

            step = ArcStep(
                id=step_id,
                sequence=self._sequence,
                run_id=run_id,
                xi=xi,
                xj=xj,
                domain_before=domain_before,
                removed=removed,
                domain_after=domain_after,
                queue_added=queue_added,
                parent_step_id=parent_step_id,
                contradiction=contradiction,
                depth=self.depth,
            )
            self.steps.append(step)
            self.trace.append(step)
            self._steps_by_id[step_id] = step

            if contradiction:
                run.stopped = True
                return False

            for arc in queue_added:
                pending.append((arc, step_id))
                queued.add(arc)

        for cell in self.csp.variables:
            if not self.csp.domains[cell]:
                return False
        return True

    # Search with inference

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
            inference_run_id = self._next_run_id
            self._record_search("assign", cell, value, inference_run_id)

            # The new assignment can constrain every neighbor of this cell.
            queue = deque()
            for neighbor in self.csp.neighbors[cell]:
                queue.append((neighbor, cell))

            if self.ac3(queue) and self._backtrack():
                return True

            self._record_search("backtrack", cell, value, inference_run_id)
            self._restore(saved)
            self.depth -= 1

        return False

    def _record_search(self, action: str, cell: Cell, value: int, run_id: int) -> None:
        """Log an assign/backtrack node (skipped when record_trace is False)."""
        if not self.record_trace:
            return
        self._sequence += 1
        step = SearchStep(
            sequence=self._sequence,
            action=action,
            cell=cell,
            value=value,
            depth=self.depth,
            run_id=run_id,
        )
        self.search_steps.append(step)
        self.trace.append(step)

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

    # Driver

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
            trace=self.trace,
            runs=self.runs,
            time_ms=elapsed_ms,
        )
