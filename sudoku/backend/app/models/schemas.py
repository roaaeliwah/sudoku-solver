"""Pydantic request/response models shared between the API and the Angular client."""

from enum import Enum
from typing import Literal

from pydantic import BaseModel

# 9x9 grid, 0 = empty cell
Grid = list[list[int]]


class Difficulty(str, Enum):
    EASY = "easy"
    INTERMEDIATE = "intermediate"
    HARD = "hard"


# ---------- Solve ----------

class SolveRequest(BaseModel):
    board: Grid


ArcModel = tuple[tuple[int, int], tuple[int, int]]  # (Xi, Xj)


class ArcStepModel(BaseModel):
    """One arc that removed values, and its effect on the CSP queue/domains."""
    id: str
    sequence: int
    run_id: int
    xi: tuple[int, int]
    xj: tuple[int, int]
    domain_before: list[int]
    removed: list[int]
    domain_after: list[int]
    queue_added: list[ArcModel]
    parent_step_id: str | None
    contradiction: bool
    depth: int
    unchanged: list[ArcModel] = []  # queued by this step, checked later, no change


class ACRunModel(BaseModel):
    """One AC-3 call: its starting queue size and the starting arcs that changed nothing."""
    run_id: int
    queue_size: int
    unchanged: list[ArcModel] = []
    stopped: bool = False


class SearchStepModel(BaseModel):
    """An assign/backtrack node from the search with inference."""
    action: str  # "assign" | "backtrack"
    sequence: int
    run_id: int | None
    cell: tuple[int, int]
    value: int
    depth: int


class TraceEventModel(BaseModel):
    """A single chronologically ordered arc check or search action."""
    sequence: int
    type: Literal["arc_check", "assign", "backtrack"]
    run_id: int | None = None
    arc: ArcStepModel | None = None
    search: SearchStepModel | None = None


class SolveResponse(BaseModel):
    solved: bool
    board: Grid
    trace: list[TraceEventModel] = []  # arc revisions + assign/backtrack steps, in order
    runs: list[ACRunModel] = []
    time_ms: float


# ---------- Generate ----------

class GenerateResponse(BaseModel):
    board: Grid
    solution: Grid  # the puzzle's unique solution (play mode checks moves against it)
    difficulty: Difficulty


# ---------- Validate ----------

class ValidateRequest(BaseModel):
    board: Grid


class ValidateResponse(BaseModel):
    valid: bool
    solvable: bool
    unique: bool = False  # exactly one solution
    message: str = ""


class MoveCheckRequest(BaseModel):
    board: Grid
    row: int
    col: int
    value: int


class MoveCheckResponse(BaseModel):
    valid: bool
    conflicts: list[tuple[int, int]] = []
