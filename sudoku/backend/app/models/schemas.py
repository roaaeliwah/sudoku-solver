"""Pydantic request/response models shared between the API and the Angular client."""

from enum import Enum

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
    """One revision of an arc (Xi, Xj) during AC-3, used to draw the AC tree."""
    xi: tuple[int, int]
    xj: tuple[int, int]
    removed: list[int]
    domain_after: list[int]
    depth: int = 0  # 0 = AC-3 preprocessing, >0 = inside the search


class SearchStepModel(BaseModel):
    """An assign/backtrack node from the search with inference."""
    action: str  # "assign" | "backtrack"
    cell: tuple[int, int]
    value: int
    depth: int


class SolveResponse(BaseModel):
    solved: bool
    board: Grid
    steps: list[ArcStepModel] = []
    search_steps: list[SearchStepModel] = []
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
