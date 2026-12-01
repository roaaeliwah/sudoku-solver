"""Timing comparison for the report: easy / intermediate / hard boards.

Run from backend/:   py benchmark.py

For each fixed benchmark board it reports the median solve time of the AC solver
(AC-3 preprocessing + search with AC-3 inference, logging disabled, as shown in the
GUI), the search statistics, and plain backtracking (MRV) for comparison.
It then measures generated puzzles of each difficulty.
"""

import statistics
import time

from app.models.schemas import Difficulty
from app.solver.arc_consistency import ArcConsistencySolver
from app.solver.backtracking import BacktrackingSolver
from app.solver.board import Board
from app.solver.generator import CLUES_BY_DIFFICULTY, PuzzleGenerator

RUNS = 7

# Fixed boards, row by row (0 = empty).
BENCHMARKS = {
    "easy": "003020600900305001001806400008102900700000008006708200002609500800203009005010300",
    "intermediate": "200080300060070084030500209000105408000000000402706000301007040720040060004010003",
    "hard": "800000000003600000070090200050007000000045700000100030001000068008500010090000400",
}


def parse(text: str) -> list[list[int]]:
    return [[int(text[r * 9 + c]) for c in range(9)] for r in range(9)]


def ac_time_ms(grid: list[list[int]]) -> float:
    board = Board([row[:] for row in grid])
    return ArcConsistencySolver(board, record_trace=False).solve().time_ms


def bt_time_ms(grid: list[list[int]]) -> float:
    started = time.perf_counter()
    BacktrackingSolver(Board([row[:] for row in grid])).solve()
    return (time.perf_counter() - started) * 1000


def stats(grid: list[list[int]]) -> dict:
    """Search statistics from one logged run."""
    result = ArcConsistencySolver(Board([row[:] for row in grid])).solve()
    checks = (len(result.steps)
              + sum(len(step.unchanged) for step in result.steps)
              + sum(len(run.unchanged) for run in result.runs))
    assigns = sum(1 for s in result.search_steps if s.action == "assign")
    backtracks = sum(1 for s in result.search_steps if s.action == "backtrack")
    return {"solved": result.solved, "checks": checks, "revisions": len(result.steps),
            "runs": len(result.runs), "assigns": assigns, "backtracks": backtracks}


def main() -> None:
    print(f"Fixed benchmark boards (median of {RUNS} runs)")
    print(f"{'board':13}{'clues':>6}{'AC ms':>10}{'BT ms':>10}{'checks':>9}"
          f"{'revis.':>8}{'guesses':>9}{'backtr.':>9}{'sols':>6}")
    for name, text in BENCHMARKS.items():
        grid = parse(text)
        clues = sum(v != 0 for row in grid for v in row)
        ac = statistics.median(ac_time_ms(grid) for _ in range(RUNS))
        bt = statistics.median(bt_time_ms(grid) for _ in range(RUNS))
        s = stats(grid)
        sols = BacktrackingSolver(Board([row[:] for row in grid])).count_solutions(2)
        print(f"{name:13}{clues:>6}{ac:>10.1f}{bt:>10.1f}{s['checks']:>9}"
              f"{s['revisions']:>8}{s['assigns']:>9}{s['backtracks']:>9}{sols:>6}")

    print("\nGenerated puzzles (10 per difficulty)")
    print(f"{'difficulty':13}{'clues':>6}{'AC ms median':>14}{'AC ms max':>11}"
          f"{'guesses median':>16}{'AC-3 alone':>12}")
    generator = PuzzleGenerator()
    for difficulty in Difficulty:
        times, guesses, clues = [], [], []
        for _ in range(10):
            grid = generator.generate(difficulty).grid
            clues.append(sum(v != 0 for row in grid for v in row))
            times.append(statistics.median(ac_time_ms(grid) for _ in range(3)))
            guesses.append(stats(grid)["assigns"])
        alone = sum(1 for g in guesses if g == 0)
        print(f"{difficulty.value:13}{statistics.median(clues):>6.0f}"
              f"{statistics.median(times):>14.1f}{max(times):>11.1f}"
              f"{statistics.median(guesses):>16.0f}{alone:>9}/10")
    print("\nTarget clues:", {d.value: n for d, n in CLUES_BY_DIFFICULTY.items()})


if __name__ == "__main__":
    main()
