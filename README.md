# Pixel Sudoku AI

Pixel Sudoku AI is a Sudoku game and solver built around a constraint satisfaction problem (CSP). A Python FastAPI backend handles puzzle generation, validation, move checks, and solving. An Angular frontend provides three modes and visualizes the solver's decisions.

![AI solve mode showing the preview puzzle partway through playback](sudoku/docs/images/ai-solve-puzzle.png)

*Mode 1: the preview board midway through the solver's 51-step trace.*

![AI solve mode showing the completed board](sudoku/docs/images/ai-solve-complete.png)

*The same board after solving completes, with the agent's entries highlighted.*

## GUI overview

The interface has three modes, selected from the tabs at the top:

| Mode | Route | What it does |
| --- | --- | --- |
| **AI solve** | `/solve` | Generate a puzzle at easy, medium, or hard difficulty, solve it, and step through the solver trace. |
| **Custom board** | `/custom` | Enter clues with the mouse or keyboard, check whether the board is valid and solvable, then ask the agent to solve it. Boards with multiple solutions are accepted and one solution is shown. |
| **Play** | `/play` | Fill a generated puzzle yourself. Live checking can flag rule conflicts and incorrect values; undo restores the previous move. |

![Custom board mode showing validation feedback](sudoku/docs/images/custom-board-validation.png)

*Mode 2: the custom board screen displays validation feedback for entered clues.*

The central 9×9 grid distinguishes original clues, user entries, selected cells, and conflicts by color. The left status panel shows the solve time, filled-cell count, and digit counts. The right panel contains the mode's actions. In solver modes it also provides play, pause, step, reset, speed, and scrub controls for the trace. After solving, the **Arc Consistency Log** below the board expands into AC-3 runs and their queued arcs; green marks the solution path and red marks contradictions or failed search branches.

Arrow keys move between cells, number keys `1`–`9` enter a digit, and `Delete` clears an editable cell. Original clues are locked.

## Application architecture

```mermaid
flowchart LR
    User[User] --> UI[Angular GUI<br/>sudoku/frontend]
    UI -->|HTTP /api requests<br/>dev proxy on port 4200| API[FastAPI routes<br/>sudoku/backend/app/api/routes]
    API --> Solver[Solver services]
    Solver --> CSP[Sudoku CSP model<br/>domains and neighbors]
    Solver --> AC[AC-3 solver<br/>MRV + LCV search]
    Solver --> BT[Backtracking solver<br/>validation and generation]
    API -->|board, result, trace| UI
    UI -->|render board, playback, AC tree| User
```

### Main components

- **Angular frontend** (`sudoku/frontend/src/app`): the routed workspace draws the board, manages the three modes, handles input and playback, and renders the arc-consistency tree. `services/sudoku-api.service.ts` sends requests to `/api`.
- **FastAPI application** (`sudoku/backend/app/main.py`): registers the solve, generation, and validation routers. During local development, Angular's `proxy.conf.json` forwards `/api` to `http://127.0.0.1:8000`.
- **CSP model** (`sudoku/backend/app/solver/csp.py`): represents each cell, its candidate domain, and its peer cells.
- **Algorithms** (`sudoku/backend/app/solver`): `arc_consistency.py` solves with AC-3 and search; `backtracking.py` provides the separate search used for validation and generation; `generator.py` creates unique puzzles; `validator.py` checks board consistency and conflicts.
- **API routes** (`sudoku/backend/app/api/routes`): `/solve`, `/generate`, `/validate`, and `/check-move` connect the frontend actions to the backend.

## Solver algorithms

The explanations and benchmark figures in this section are based on [`AI_sudoku_Report.pdf`](sudoku/report/AI_sudoku_Report.pdf).

### Sudoku as a constraint satisfaction problem

The 81 cells are variables. A clue starts with a one-value domain; an empty cell starts with `{1, 2, …, 9}`. Every row, column, and 3×3 box imposes an all-different rule. The implementation expresses those rules as binary constraints between peer cells: two peers must have different values. Each cell has 20 distinct peers, giving 1,620 directed arcs across the grid.

### AC-3 and domain revision

AC-3 processes directed arcs from a queue. For an arc `(Xi, Xj)`, `REVISE` removes a candidate from `Xi` when it has no supporting value in `Xj`. With Sudoku's “not equal” constraint, that happens when `Xj` is fixed to the same value. If a domain changes, arcs from the affected cell's other peers are added to the queue. A pending-arc set prevents duplicate queue entries.

![Arc consistency log showing a failed search branch](sudoku/docs/images/arc-search-branches.png)

*The AC-3 tree shows domain revisions, guesses, and failed branches in their search context.*

AC-3 first runs over the full grid. It can solve some boards by itself, but it may stop at a fixed point while cells still have several candidates. The solver therefore uses AC-3 as inference inside a search:

1. Choose an unresolved cell with **minimum remaining values (MRV)**, the fewest candidates.
2. Try candidates in **least-constraining-value (LCV)** order, favoring the value that removes the fewest candidates from peers.
3. Assign a candidate and run AC-3 on the arcs pointing to that cell.
4. Continue recursively if no domain is empty; otherwise restore the saved domains and try the next candidate.

The report gives a worst-case AC-3 complexity of `O(e d³)`, where `e` is the number of arcs and `d ≤ 9` is the largest domain. Search can still be exponential in the number of empty cells; MRV, LCV, and inference reduce the explored search tree.

### Validation and puzzle generation

Validation uses a separate backtracking solver with MRV. It checks the 9×9 shape and values, rejects row, column, or box conflicts, then counts solutions up to two. This is enough to report whether a board has no solution, one solution, or multiple solutions.

Generation first fills an empty board using backtracking with randomized candidate order. It then visits cells in random order and removes a clue only when a search capped at two solutions confirms that the remaining puzzle still has exactly one solution. The target clue counts are 40 for easy, 32 for intermediate (shown as **medium** in the GUI), and 26 for hard. If uniqueness prevents reaching the target, the generated puzzle can retain extra clues.

### Interactive play

In live-check mode, each move is sent to `/check-move`, which checks the row, column, and box rules and returns conflicting cells. For generated puzzles, the frontend also checks a move against the puzzle's stored solution. A conflicting or incorrect move pauses input until it is undone. When live checking is off, the completed board can be submitted to `/validate`.

### Benchmark results in the report

The report compares the AC-3 solver (preprocessing and search with inference) with plain MRV backtracking on three fixed, uniquely solvable boards. Times are the median of seven runs; AC solver timing excludes trace logging.

| Board | Clues | AC solver | Arc checks | Guesses | Plain backtracking |
| --- | ---: | ---: | ---: | ---: | ---: |
| Easy | 32 | 10.2 ms | 3,591 | 0 | 6.4 ms |
| Intermediate | 30 | 16.0 ms | 5,750 | 6 | 8.1 ms |
| Hard | 21 | 1,371.1 ms | 425,750 | 1,828 | 1,901.0 ms |

These measurements show that domain propagation helps substantially on the hard benchmark, while plain backtracking is faster on the easy and intermediate examples. Difficulty is not determined by clue count alone, so the report uses fixed boards for repeatable comparisons.

## Run locally

Start the backend in one terminal:

```bash
cd sudoku/backend
python -m pip install fastapi uvicorn
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Start the frontend in another terminal:

```bash
cd sudoku/frontend
npm install
npm start
```

Open [http://localhost:4200](http://localhost:4200). The Angular development server proxies API calls to the backend on port `8000`. The backend health endpoint is [http://127.0.0.1:8000/](http://127.0.0.1:8000/).

## Project structure

```text
sudoku/
├── backend/
│   ├── app/
│   │   ├── api/routes/       # Solve, generate, validate, and move-check endpoints
│   │   ├── models/           # API schemas
│   │   └── solver/           # CSP, AC-3, backtracking, validation, generation
│   └── benchmark.py
├── frontend/
│   └── src/app/              # Angular UI, workspace, routes, API service
├── docs/images/              # Screenshots used above
└── report/AI_sudoku_Report.pdf
```
