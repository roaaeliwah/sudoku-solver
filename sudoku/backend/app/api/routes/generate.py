"""Puzzle generation endpoints."""

from fastapi import APIRouter

from app.models.schemas import Difficulty, GenerateResponse

router = APIRouter()


@router.get("/generate", response_model=GenerateResponse)
def generate_puzzle(difficulty: Difficulty = Difficulty.EASY) -> GenerateResponse:
    """Generate a random solvable puzzle of the given difficulty."""
    # TODO: call PuzzleGenerator and return the board
    raise NotImplementedError
