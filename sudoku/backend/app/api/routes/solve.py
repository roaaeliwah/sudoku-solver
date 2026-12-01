"""Solve endpoints (Mode 1: AI solves generated board, Mode 2: AI solves user board)."""

from fastapi import APIRouter, HTTPException, Response

from app.models.schemas import (
    ACRunModel,
    ArcStepModel,
    SearchStepModel,
    SolveRequest,
    SolveResponse,
    TraceEventModel,
)
from app.solver.arc_consistency import ArcStep, ArcConsistencySolver, SearchStep
from app.solver.board import Board
from app.solver.validator import is_solvable

router = APIRouter()


@router.post("/solve", response_model=SolveResponse)
def solve_board(request: SolveRequest) -> Response:
    """Solve the given board using arc consistency.

    Returns the solved board, the AC log (for the tree view) and the time taken.
    """
    if len(request.board) != 9 or any(len(row) != 9 for row in request.board):
        raise HTTPException(status_code=422, detail="Board must be a 9x9 grid")
    if any(value < 0 or value > 9 for row in request.board for value in row):
        raise HTTPException(status_code=422, detail="Board values must be between 0 and 9")

    # Validate the input with backtracking
    if not is_solvable(Board([row[:] for row in request.board])):
        return SolveResponse(solved=False, board=request.board, time_ms=0)

    # Run 1 (timed): no logging, so time_ms measures only the algorithm.
    # Run 2: same algorithm with logging, to build the log for the tree view.
    timed = ArcConsistencySolver(Board([row[:] for row in request.board]), record_trace=False).solve()
    result = ArcConsistencySolver(Board([row[:] for row in request.board])).solve()

    def arc_model(step: ArcStep) -> ArcStepModel:
        return ArcStepModel.model_construct(
            id=step.id,
            sequence=step.sequence,
            run_id=step.run_id,
            xi=step.xi,
            xj=step.xj,
            domain_before=step.domain_before,
            removed=step.removed,
            domain_after=step.domain_after,
            queue_added=step.queue_added,
            parent_step_id=step.parent_step_id,
            contradiction=step.contradiction,
            depth=step.depth,
            unchanged=step.unchanged,
        )

    def search_model(step: SearchStep) -> SearchStepModel:
        return SearchStepModel.model_construct(
            action=step.action,
            sequence=step.sequence,
            run_id=step.run_id,
            cell=step.cell,
            value=step.value,
            depth=step.depth,
        )

    trace = []
    for event in result.trace:
        if isinstance(event, ArcStep):
            trace.append(
                TraceEventModel.model_construct(
                    sequence=event.sequence,
                    type="arc_check",
                    run_id=event.run_id,
                    arc=arc_model(event),
                    search=None,
                )
            )
        else:
            trace.append(
                TraceEventModel.model_construct(
                    sequence=event.sequence,
                    type=event.action,
                    run_id=event.run_id,
                    arc=None,
                    search=search_model(event),
                )
            )

    response = SolveResponse.model_construct(
        solved=result.solved,
        board=result.board.grid,
        trace=trace,
        runs=[
            ACRunModel.model_construct(
                run_id=run.run_id,
                queue_size=run.queue_size,
                unchanged=run.unchanged,
                stopped=run.stopped,
            )
            for run in result.runs
        ],
        time_ms=timed.time_ms,
    )
    return Response(content=response.model_dump_json(), media_type="application/json")
