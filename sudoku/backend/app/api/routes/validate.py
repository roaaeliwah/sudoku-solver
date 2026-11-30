"""Validation endpoints (input solvability + interactive move checking)."""

from fastapi import APIRouter, HTTPException

from app.models.schemas import (
    ValidateRequest,
    ValidateResponse,
    MoveCheckRequest,
    MoveCheckResponse,
)
from app.solver.board import Board, SIZE
from app.solver.validator import find_conflicts, is_consistent, is_solvable, is_valid_shape

router = APIRouter()


@router.post("/validate", response_model=ValidateResponse)
def validate_board(request: ValidateRequest) -> ValidateResponse:
    """Check that the board is consistent and solvable (via backtracking)."""
    if not is_valid_shape(request.board):
        return ValidateResponse(valid=False, solvable=False, message="Board must be a 9x9 grid with values from 0 to 9")

    board = Board([row[:] for row in request.board])
    if not is_consistent(board):
        return ValidateResponse(valid=False, solvable=False, message="Board has duplicate values in a row, column, or box")
    if not is_solvable(board):
        return ValidateResponse(valid=True, solvable=False, message="Board is consistent but has no solution")
    return ValidateResponse(valid=True, solvable=True, message="Board is valid and solvable")


@router.post("/check-move", response_model=MoveCheckResponse)
def check_move(request: MoveCheckRequest) -> MoveCheckResponse:
    """Check whether placing a number violates row/column/box constraints (bonus)."""
    if not is_valid_shape(request.board):
        raise HTTPException(status_code=422, detail="Board must be a 9x9 grid with values from 0 to 9")
    if not (0 <= request.row < SIZE and 0 <= request.col < SIZE):
        raise HTTPException(status_code=422, detail="row and col must be between 0 and 8")
    if not 1 <= request.value <= SIZE:
        raise HTTPException(status_code=422, detail="value must be between 1 and 9")

    conflicts = find_conflicts(Board(request.board), request.row, request.col, request.value)
    return MoveCheckResponse(valid=not conflicts, conflicts=conflicts)
