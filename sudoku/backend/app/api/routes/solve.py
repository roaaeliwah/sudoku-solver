"""Solve endpoints (Mode 1: AI solves generated board, Mode 2: AI solves user board)."""

from fastapi import APIRouter

from app.models.schemas import SolveRequest, SolveResponse

router = APIRouter()


@router.post("/solve", response_model=SolveResponse)
def solve_board(request: SolveRequest) -> SolveResponse:
    """Solve the given board using arc consistency.

    Returns the solved board, the arc consistency steps (for the tree view)
    and the time taken.
    """
    # TODO (A): run ArcConsistencySolver, build response
    # TODO (integration): call validator.is_solvable() first, once B finishes it
    raise NotImplementedError
