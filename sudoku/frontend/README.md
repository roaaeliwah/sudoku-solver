# Gridline Sudoku Frontend

Angular standalone app with routes for AI solve, custom input, and interactive play.

## Run

```powershell
npm install
npm start
```

Open `http://localhost:4200`. The development server proxies `/api` to FastAPI at
`http://127.0.0.1:8000` (configure `proxy.conf.json` if FastAPI uses another port).

The API service calls the routes currently declared by the backend: `/api/generate`,
`/api/check-move`, `/api/solve`, and `/api/validate`. The backend routes are still
stubs, so the interface displays a local preview board and reports an API error
until those routes return responses. No solver logic is duplicated in the frontend.
