# Sudoku CSP Backend

FastAPI backend for the Sudoku CSP assignment (Arc Consistency + Backtracking).

## Setup

```bash
cd backend
python -m venv venv
venv\Scripts\activate        # Windows
pip install -r requirements.txt
```

## Run

```bash
uvicorn app.main:app --reload
```

API docs: http://localhost:8000/docs

## Tests

```bash
pytest
```
