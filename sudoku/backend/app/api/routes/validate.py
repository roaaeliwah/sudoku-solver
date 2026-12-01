"""Validation endpoints (input solvability + interactive move checking)."""

from fastapi import APIRouter

from app.models.schemas import (
    ValidateRequest,
    ValidateResponse,
    MoveCheckRequest,
    MoveCheckResponse,
)

router = APIRouter()


@router.post("/validate", response_model=ValidateResponse)
def validate_board(request: ValidateRequest) -> ValidateResponse:
    """Check that the board is consistent and solvable (via backtracking)."""
    # TODO: check constraint violations, then solvability
    raise NotImplementedError


@router.post("/check-move", response_model=MoveCheckResponse)
def check_move(request: MoveCheckRequest) -> MoveCheckResponse:
    """Check whether placing a number violates row/column/box constraints (bonus)."""
    # TODO: find conflicting cells for the placed value
    raise NotImplementedError
