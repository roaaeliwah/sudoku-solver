"""Puzzle generation endpoints."""

from fastapi import APIRouter

from app.models.schemas import Difficulty, GenerateResponse
from app.solver.generator import PuzzleGenerator

router = APIRouter()


@router.get("/generate", response_model=GenerateResponse)
def generate_puzzle(difficulty: Difficulty = Difficulty.EASY) -> GenerateResponse:
    board, solution = PuzzleGenerator().generate_with_solution(difficulty)
    return GenerateResponse(board=board.grid, solution=solution.grid, difficulty=difficulty)
