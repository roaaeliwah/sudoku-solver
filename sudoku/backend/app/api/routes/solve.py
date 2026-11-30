"""Solve endpoints (Mode 1: AI solves generated board, Mode 2: AI solves user board)."""

from fastapi import APIRouter, HTTPException

from app.models.schemas import (
    ArcStepModel,
    SearchStepModel,
    SolveRequest,
    SolveResponse,
    TraceEventModel,
)
from app.solver.arc_consistency import ArcStep, ArcConsistencySolver, SearchStep
from app.solver.board import Board

router = APIRouter()


@router.post("/solve", response_model=SolveResponse)
def solve_board(request: SolveRequest) -> SolveResponse:
    """Solve the given board using arc consistency.

    Returns the solved board, the arc consistency steps (for the tree view)
    and the time taken.
    """
    if len(request.board) != 9 or any(len(row) != 9 for row in request.board):
        raise HTTPException(status_code=422, detail="Board must be a 9x9 grid")
    if any(value < 0 or value > 9 for row in request.board for value in row):
        raise HTTPException(status_code=422, detail="Board values must be between 0 and 9")

    # Run 1 (timed): no logging, so time_ms measures only the algorithm.
    # Run 2: same algorithm with logging, to build the trace for the tree view.
    timed = ArcConsistencySolver(Board([row[:] for row in request.board]), record_trace=False).solve()
    result = ArcConsistencySolver(Board([row[:] for row in request.board])).solve()

    def arc_model(step: ArcStep) -> ArcStepModel:
        return ArcStepModel(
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
            changed=step.changed,
            contradiction=step.contradiction,
            depth=step.depth,
        )

    def search_model(step: SearchStep) -> SearchStepModel:
        return SearchStepModel(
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
                TraceEventModel(
                    sequence=event.sequence,
                    type="arc_check",
                    run_id=event.run_id,
                    arc=arc_model(event),
                )
            )
        else:
            trace.append(
                TraceEventModel(
                    sequence=event.sequence,
                    type=event.action,
                    run_id=event.run_id,
                    search=search_model(event),
                )
            )

    return SolveResponse(
        solved=result.solved,
        board=result.board.grid,
        # Arc steps are sent only inside `trace`; a separate `steps` list
        # would repeat every one of them.
        search_steps=[search_model(step) for step in result.search_steps],
        trace=trace,
        time_ms=timed.time_ms,
    )
