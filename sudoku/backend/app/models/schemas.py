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


class ArcStepModel(BaseModel):
    """One processed arc and its effect on the CSP queue/domains."""
    id: str
    sequence: int
    run_id: int
    xi: tuple[int, int]
    xj: tuple[int, int]
    domain_before: list[int]
    removed: list[int]
    domain_after: list[int]
    queue_added: list[tuple[tuple[int, int], tuple[int, int]]]
    parent_step_id: str | None
    changed: bool
    contradiction: bool
    depth: int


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
    steps: list[ArcStepModel] = []
    search_steps: list[SearchStepModel] = []
    trace: list[TraceEventModel] = []
    time_ms: float


# ---------- Generate ----------

class GenerateResponse(BaseModel):
    board: Grid
    difficulty: Difficulty


# ---------- Validate ----------

class ValidateRequest(BaseModel):
    board: Grid


class ValidateResponse(BaseModel):
    valid: bool
    solvable: bool
    message: str = ""


class MoveCheckRequest(BaseModel):
    board: Grid
    row: int
    col: int
    value: int


class MoveCheckResponse(BaseModel):
    valid: bool
    conflicts: list[tuple[int, int]] = []
