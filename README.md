# TaskFlow

A small Kanban-style task board: React (Vite) frontend, Python (Flask) backend, SQLite database with raw SQL (no ORM).

## Stack
- Frontend: React + Vite, `@hello-pangea/dnd` for drag-and-drop, axios for API calls
- Backend: Flask, raw `sqlite3` (no ORM) so queries are explicit and easy to inspect
- Database: SQLite

## Folder structure

```
task-board/
├── backend/
│   ├── app.py
│   ├── database.py
│   ├── seed.py
│   ├── schema.sql
│   ├── requirements.txt
│   └── tests/
│       └── test_app.py
├── frontend/
│   ├── src/
│   │   ├── main.jsx
│   │   ├── App.jsx
│   │   ├── api.js
│   │   ├── index.css
│   │   └── components/
│   │       ├── Board.jsx
│   │       ├── Column.jsx
│   │       ├── TaskCard.jsx
│   │       ├── TaskModal.jsx
│   │       ├── FilterBar.jsx
│   │       ├── ConfirmDialog.jsx
│   │       └── ErrorBanner.jsx
│   └── package.json
└── README.md
```

## Setup

### Backend
```bash
cd backend
python3 -m venv venv
source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
python seed.py                # creates tasks.db with schema + sample data
python app.py                 # runs on http://localhost:5000
```

The backend also auto-seeds itself: on startup, `app.py` checks whether the `boards` table is empty and, if so, runs the seed automatically. Running `python seed.py` manually is only needed if you want to reset the database back to the sample data (it drops and recreates `tasks.db`).

Run tests:
```bash
pytest
```

### Frontend
```bash
cd frontend
npm install
npm install @hello-pangea/dnd axios
npm run dev                   # runs on http://localhost:5173
```

Both servers need to be running at the same time.

### Database file only (no seed data)
If you just want the empty schema, using the SQLite CLI:
```bash
sqlite3 tasks.db < schema.sql
```

## Deployment
- **Backend**: deployed on Render, served via `gunicorn` (included in `requirements.txt`) rather than the Flask dev server.
- **Frontend**: deployed on Vercel.
- On Render, the database auto-seeds on first boot. Render's free tier uses an **ephemeral filesystem** — the SQLite file is wiped on every redeploy or restart, so any tasks created through the live UI won't persist across deploys. For real persistence, we'll need to attach a Render persistent disk or migrate to a managed Postgres database.

## Features
- View a board with its columns and tasks
- Create / edit / delete tasks (empty titles are rejected on both frontend and backend)
- Deleting a task requires confirmation via a custom modal dialog (replaces the native browser `confirm()`)
- Move tasks between columns two ways: drag-and-drop, or the per-card dropdown (always visible, not just a fallback)
- Custom drag cursor (a hand icon) shown while hovering/dragging a task card
- Columns lazy-load tasks in pages of 10 — more load automatically as you scroll near the bottom, via a manual "Load more" button, or automatically when a column is under-filled after tasks are dragged out of it
- Filter visible tasks by priority
- Priority shown as a colored dot next to each task title: red = High, orange = Medium, green = Low
- Failed requests show a dismissible error banner instead of a blank screen or console error

## Database
Schema is in `backend/schema.sql`: three tables (`boards`, `columns`, `tasks`) with primary keys, foreign keys (`columns.board_id → boards.id`, `tasks.column_id → columns.id`), and `NOT NULL` on required fields like `title`.

Two required non-trivial queries, both in `backend/database.py`:
- `get_column_task_counts` — count of tasks per column on a board (`GROUP BY` + `LEFT JOIN`)
- `get_tasks_by_priority` — tasks with a given priority, newest first (`JOIN` + `ORDER BY created_at DESC`)

Both are used directly by API routes (`/api/boards/<id>/columns/stats` and `/api/boards/<id>/tasks?priority=High`), not filtered in Python after fetching everything.

Tasks are also paginated per column via `get_column_tasks_page` (`LIMIT`/`OFFSET`, newest first), used by `GET /api/columns/<id>/tasks?offset=&limit=` for lazy loading.

## Tests
`backend/tests/test_app.py` covers:
1. Creating a task with an empty title fails (400)
2. Moving a task updates its column
3. A test that hits the database layer directly and checks the two required queries against known seed data

## Assumptions & trade-offs
- Single board, hardcoded as `board_id = 1` on the frontend — multi-board support wasn't in scope, so I didn't build a board switcher.
- Move-via-dropdown is shown on every card at all times rather than only as a fallback, since it's a cheap, always-reliable way to move a task and works well alongside drag-and-drop.
- No task ordering within a column beyond "newest first" — the spec didn't call for manual re-ordering within a column, only between columns.
- Used raw `sqlite3` instead of an ORM specifically so the two required queries are visible, real SQL rather than ORM-generated calls.
- Skipped text search and the per-column task count badge in the UI (both stretch goals) to keep focus on a solid, fully working core.
- SQLite on Render's free tier is not persistent across deploys; acceptable for a demo, but noted as a known limitation rather than a bug.

## Time spent
Approximately 3 hours (initial build), plus follow-up work on pagination, deployment, and UI polish.