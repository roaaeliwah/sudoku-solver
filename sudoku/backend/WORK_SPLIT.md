# Backend Work Split

Each person owns a separate set of files, so you can work on two branches
without merge conflicts.

## Step 0 — together (~20 min, before splitting)

Implement **`app/solver/board.py`** together. It's small, and both sides depend on it.
Once it's merged to `main`, branch off.

## Person A — Arc Consistency (CSP)

Branch: `feature/arc-consistency`

| File | Task |
|------|------|
| `app/solver/csp.py` | variables, neighbors (row/col/box), initial domains, arcs |
| `app/solver/arc_consistency.py` | queue-based `ac3` (slide 32), then search with AC-3 inference (slide 34) using MRV + LCV; log revisions that remove values + assign/backtrack steps |
| `app/api/routes/solve.py` | `POST /api/solve` |
| `tests/test_arc_consistency.py` | tests using `easy_grid` / `intermediate_grid` / `hard_grid` fixtures |

Report parts: AC trees for the sample runs, and the easy/intermediate/hard timing comparison.

## Person B — Backtracking, Generation, Validation

Branch: `feature/backtracking`

| File | Task |
|------|------|
| `app/solver/backtracking.py` | plain backtracking (slide 16) with MRV: `solve`, `count_solutions`, `randomize` option |
| `app/solver/validator.py` | `is_valid_shape`, `find_conflicts`, `is_consistent`, `is_solvable` |
| `app/solver/generator.py` | full-board fill + cell removal, clue counts per difficulty |
| `app/api/routes/generate.py` | `GET /api/generate` |
| `app/api/routes/validate.py` | `POST /api/validate`, `POST /api/check-move` (bonus) |
| `tests/test_backtracking.py`, `tests/test_generator.py` | tests using the shared fixtures |

Report parts: the backtracking and generation algorithms, plus the interactive mode (bonus).

## Shared contract (frozen — change only after you both agree)

- `app/models/schemas.py`: the API request/response shapes, which the Angular side relies on
- `app/main.py`, `app/core/config.py`
- `app/solver/board.py` (after step 0)
- `tests/conftest.py`: shared test puzzles

Keep the method signatures in the stubs as they are. If you need extra helpers, add
private methods (`_name`) inside **your own** files.

## Why there's no blocking

- A tests the solver on the puzzles in `conftest.py`, so A doesn't need B's generator.
- B checks solvability with backtracking, so B doesn't need A's AC-3.
- The only cross-call is `solve.py` → `validator.is_solvable()`. A adds that one line
  when you integrate.

## Integration

1. Merge B first (it has no dependency on A), then A.
2. Add the `is_solvable` check to `solve.py`.
3. Run `pytest`. Then `uvicorn app.main:app --reload` and test from `/docs`.
