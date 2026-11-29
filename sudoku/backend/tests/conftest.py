"""Shared test puzzles (verified to have exactly one solution).

Both teammates use these instead of depending on the generator,
so the arc-consistency and backtracking work can be tested independently.
"""

import pytest


def _parse(s: str) -> list[list[int]]:
    """81-char string (0 = empty) -> 9x9 grid."""
    return [[int(s[r * 9 + c]) for c in range(9)] for r in range(9)]


EASY = _parse(
    "003020600900305001001806400008102900700000008006708200002609500800203009005010300"
)
INTERMEDIATE = _parse(
    "200080300060070084030500209000105408000000000402706000301007040720040060004010003"
)
HARD = _parse(  # Arto Inkala's "world's hardest sudoku"
    "800000000003600000070090200050007000000045700000100030001000068008500010090000400"
)
INVALID = _parse(  # two 5s in the first row -> violates constraints
    "550000000000000000000000000000000000000000000000000000000000000000000000000000000"
)


@pytest.fixture
def easy_grid():
    return [row[:] for row in EASY]


@pytest.fixture
def intermediate_grid():
    return [row[:] for row in INTERMEDIATE]


@pytest.fixture
def hard_grid():
    return [row[:] for row in HARD]


@pytest.fixture
def invalid_grid():
    return [row[:] for row in INVALID]
