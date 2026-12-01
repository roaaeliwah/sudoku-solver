"""Validation endpoints (input solvability + interactive move checking)."""

from fastapi import APIRouter, HTTPException

from app.models.schemas import (
    ValidateRequest,
    ValidateResponse,
    MoveCheckRequest,
    MoveCheckResponse,
)
from app.solver.backtracking import BacktrackingSolver
from app.solver.board import Board
from app.solver.validator import find_conflicts, is_consistent, is_valid_shape

router = APIRouter()


@router.post("/validate", response_model=ValidateResponse)
def validate_board(request: ValidateRequest) -> ValidateResponse:
    if not is_valid_shape(request.board):
        return ValidateResponse(valid=False, solvable=False, message="Board must be 9x9 with values 0-9")

    board = Board(request.board)
    if not is_consistent(board):
        return ValidateResponse(valid=False, solvable=False, message="Some cells break a row, column or box rule")

    count = BacktrackingSolver(board).count_solutions(2)
    if count == 0:
        return ValidateResponse(valid=True, solvable=False, message="No solution exists for this board")
    if count == 1:
        return ValidateResponse(valid=True, solvable=True, unique=True, message="Valid puzzle with a unique solution")
    return ValidateResponse(valid=True, solvable=True, message="Solvable, but has more than one solution")


@router.post("/check-move", response_model=MoveCheckResponse)
def check_move(request: MoveCheckRequest) -> MoveCheckResponse:
    if not is_valid_shape(request.board):
        raise HTTPException(status_code=422, detail="Board must be 9x9 with values 0-9")
    if not (0 <= request.row < 9 and 0 <= request.col < 9 and 0 <= request.value <= 9):
        raise HTTPException(status_code=422, detail="row/col must be 0-8 and value 0-9")

    conflicts = find_conflicts(Board(request.board), request.row, request.col, request.value)
    return MoveCheckResponse(valid=not conflicts, conflicts=conflicts)
